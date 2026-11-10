"""Compare the current CV and skill resolver against a captured local source tree."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import sys
import time
import tracemalloc
from collections.abc import Callable
from pathlib import Path

AI_DIR = Path(__file__).resolve().parents[1]
FIXTURES = AI_DIR / "tests" / "fixtures" / "engineering_upgrade"


def evaluate(cases: list[dict], predict: Callable[[str], list[str]], rounds: int) -> dict:
    expected = [set(case["relevant_uris"]) for case in cases]
    predicted = [predict(case["text"]) for case in cases]
    true = sum(len(set(p) & t) for p, t in zip(predicted, expected))
    returned = sum(len(p) for p in predicted)
    relevant = sum(len(t) for t in expected)
    precision = true / returned if returned else 0.0
    recall = true / relevant if relevant else 0.0
    rank_hits = [
        next((1 / rank for rank, uri in enumerate(p, 1) if uri in t), 0.0)
        for p, t in zip(predicted, expected) if t
    ]
    latencies = []
    repeatable = True
    for _ in range(rounds):
        for case, first in zip(cases, predicted):
            start = time.perf_counter_ns()
            again = predict(case["text"])
            latencies.append((time.perf_counter_ns() - start) / 1_000_000)
            repeatable = repeatable and again == first

    tracemalloc.start()
    for case in cases:
        predict(case["text"])
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    latencies.sort()
    details = [
        {"id": case["id"], "expected": case["relevant_uris"], "returned": p}
        for case, p in zip(cases, predicted)
    ]
    return {
        "cases": len(cases),
        "true_positive": true,
        "false_positive": returned - true,
        "false_negative": relevant - true,
        "micro_precision": precision,
        "micro_recall": recall,
        "micro_f1": 2 * precision * recall / (precision + recall) if precision + recall else 0.0,
        "precision_at_1_all_queries": sum(bool(p and p[0] in t) for p, t in zip(predicted, expected)) / len(cases),
        "recall_at_1_positive_queries": statistics.mean(bool(p and p[0] in t) for p, t in zip(predicted, expected) if t),
        "mrr_positive_queries": statistics.mean(rank_hits),
        "false_accepts_on_empty": sum(bool(p) for p, t in zip(predicted, expected) if not t),
        "empty_ground_truth_cases": sum(not t for t in expected),
        "deterministic_over_repetitions": repeatable,
        "p50_ms": statistics.median(latencies),
        "p95_ms": latencies[(95 * len(latencies) + 99) // 100 - 1],
        "serial_predictions_per_second": 1000 * len(latencies) / sum(latencies),
        "peak_incremental_python_bytes": peak,
        "cases_detail": details,
    }


def run(rounds: int) -> dict:
    from pathgraph_ai.adapters.lexical_resolver import LexicalResolver
    from pathgraph_ai.api.service import create_app
    from pathgraph_ai.domain.competency_graph import CompetencyGraph
    from pathgraph_ai.settings import settings

    graph = CompetencyGraph.from_processed_data(
        settings.processed_data_dir, settings.seeds_dir / "prerequisites.csv"
    )
    resolver = LexicalResolver(graph.skills)
    queries = json.loads((FIXTURES / "matching.json").read_text(encoding="utf-8"))["queries"]
    examples = json.loads((FIXTURES / "extraction.json").read_text(encoding="utf-8"))["examples"]

    def match(text: str, **options: bool) -> list[str]:
        uri = resolver.resolve(text, **options).skill_uri
        return [uri] if uri else []

    result = {
        "source_file": str(Path(sys.modules[LexicalResolver.__module__].__file__)),
        "skill_count": len(graph.skills),
        "matching": evaluate(queries, match, rounds),
        "resource_route_present": "/api/v1/resources/recommendations" in create_app().openapi()["paths"],
    }
    try:
        from pathgraph_ai.adapters.skill_extractor import SkillExtractor
    except ModuleNotFoundError as error:
        if error.name != "pathgraph_ai.adapters.skill_extractor":
            raise
        result["extraction"] = {
            "status": "unimplemented in baseline",
            "cases": len(examples),
            "ground_truth_mentions": sum(len(case["relevant_uris"]) for case in examples),
        }
    else:
        extractor = SkillExtractor(resolver)
        result["extraction"] = evaluate(
            examples, lambda text: [hit.skill_uri for hit in extractor.extract(text)], rounds
        )
        result["matching_exact_only"] = evaluate(
            queries, lambda text: match(text, allow_fuzzy=False), rounds
        )
    return result


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-src", type=Path, help="src directory captured before changes")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--rounds", type=int, default=5)
    parser.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.rounds < 1:
        parser.error("--rounds must be positive")
    if args.worker:
        print(json.dumps(run(args.rounds)))
        return
    if args.baseline_src and not (args.baseline_src / "pathgraph_ai").is_dir():
        parser.error("--baseline-src must contain the captured pathgraph_ai package")

    sources = {"upgraded": AI_DIR / "src"}
    if args.baseline_src:
        sources = {"local_baseline": args.baseline_src.resolve(), **sources}
    results = {}
    for name, source in sources.items():
        env = {
            **os.environ,
            "PYTHONPATH": str(source),
            "PYTHONDONTWRITEBYTECODE": "1",
            "PATHGRAPH_AI_USE_EMBEDDINGS": "false",
            "PATHGRAPH_AI_PROCESSED_DATA_DIR": os.environ.get(
                "PATHGRAPH_AI_PROCESSED_DATA_DIR", str(AI_DIR / "data" / "processed")
            ),
            "PATHGRAPH_AI_SEEDS_DIR": os.environ.get("PATHGRAPH_AI_SEEDS_DIR", str(AI_DIR.parent / "knowledge" / "seeds")),
        }
        process = subprocess.run(
            [sys.executable, __file__, "--worker", "--rounds", str(args.rounds)],
            env=env, check=True, capture_output=True, text=True, encoding="utf-8",
        )
        results[name] = json.loads(process.stdout)
        results[name]["resolver_source_sha256"] = hashlib.sha256(
            (source / "pathgraph_ai" / "adapters" / "lexical_resolver.py").read_bytes()
        ).hexdigest()
        del results[name]["source_file"]

    payload = {
        "python": platform.python_version(),
        "platform": platform.system(),
        "warm_rounds": args.rounds,
        "fixture_sha256": {
            name: hashlib.sha256((FIXTURES / name).read_bytes()).hexdigest()
            for name in ("matching.json", "extraction.json")
        },
        "results": results,
    }
    rendered = json.dumps(payload, indent=2) + "\n"
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    else:
        print(rendered, end="")


if __name__ == "__main__":
    main()
