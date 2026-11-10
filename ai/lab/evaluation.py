"""Read-only evaluation of PathGraph using the repository's cases and metrics."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from collections.abc import Callable
from functools import partial
from importlib.util import find_spec
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory
from time import perf_counter
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from lab.pipeline import Runtime

AI_DIR = Path(__file__).resolve().parents[1]
FIXTURE_DIR = AI_DIR / "tests" / "fixtures" / "engineering_upgrade"

RECOMMENDATIONS = "Recommendation benchmark"
EXTRACTION = "Competency extraction"
MATCHING = "Competency matching"
CORE_TESTS = "Core test cases"
SUITES = (RECOMMENDATIONS, EXTRACTION, MATCHING, CORE_TESTS)

CORE_CASES = (
    "tests/unit/test_skill_extractor.py",
    "tests/unit/test_lexical_resolver.py",
    "tests/unit/test_path_safety.py",
    "tests/unit/test_candidate_generator.py",
    "tests/unit/test_scorer_pareto.py",
    "tests/unit/test_benchmark_metrics.py",
    "tests/integration/test_benchmark_runner.py",
)

LIMITATIONS = {
    RECOMMENDATIONS: (
        "Relevance and missing-essential metrics measure agreement with five curated computing personas. "
        "Population accuracy, learner outcomes, and career ranking quality are unavailable.",
        "Labelled prerequisite ordering counts only pairs whose two skills are scheduled. "
        "The graph sequencing check separately uses prerequisite flags from the engine and reports how many steps had graph prerequisites.",
        "The existing BenchmarkRunner uses its default 50-step cap. Prerequisite edges follow the benchmark's selected policy.",
    ),
    EXTRACTION: (
        "These labelled repository examples measure agreement on English lexical extraction. "
        "Accuracy on real CVs is unavailable.",
    ),
    MATCHING: (
        "The current resolver returns one accepted URI or abstains. Results measure agreement on the labelled repository queries "
        "using the default lexical cascade, including fuzzy matching.",
    ),
}

TEXT_FIXTURES = {EXTRACTION: ("extraction.json", "examples"), MATCHING: ("matching.json", "queries")}


def _measure_case(
    case_id: str,
    run: Callable[[], tuple[list[str], dict[str, Any]]],
    repeats: int,
) -> dict[str, Any]:
    durations = []
    outputs: list[list[str]] = []
    errors = []
    metrics: dict[str, Any] = {}
    for attempt in range(1, repeats + 1):
        started = perf_counter()
        try:
            output, measured = run()
        except Exception as exc:
            errors.append({"attempt": attempt, "error_type": type(exc).__name__})
        else:
            durations.append(round((perf_counter() - started) * 1000, 3))
            if not outputs:
                metrics = measured
            outputs.append(output)

    comparable = len(outputs) == repeats and repeats > 1
    return {
        "id": case_id,
        "predicted_uris": outputs[0] if outputs else None,
        "metrics": metrics,
        "successful_attempt_latency_ms": durations,
        "reproducible": all(output == outputs[0] for output in outputs) if comparable else None,
        "errors": errors,
    }


def _recommendation_cases(runtime: Runtime, repeats: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    from pathgraph_ai.api.schemas import RecommendationRequest, RecommendationResponse
    from pathgraph_ai.benchmarks.personas import ALL_BENCHMARK_PERSONAS
    from pathgraph_ai.benchmarks.runner import BenchmarkRunner
    from pathgraph_ai.benchmarks.schemas import BenchmarkPersona
    from pathgraph_ai.recommenders.path_engine import OrderingStrategy, PathEngine

    class ObservedEngine(PathEngine):
        """Retain the response already used by the benchmark's metric calculations."""

        response: RecommendationResponse

        def recommend(
            self,
            request: RecommendationRequest,
            unresolved_skills: list[str] | None = None,
            strategy: OrderingStrategy | None = None,
        ) -> RecommendationResponse:
            self.response = super().recommend(request, unresolved_skills, strategy)
            return self.response

    with TemporaryDirectory(prefix="pathgraph-lab-benchmark-") as tmp:
        runner = BenchmarkRunner(graph=runtime.graph, output_dir=tmp)
        engine = ObservedEngine(runtime.graph)
        runner.path_engine = engine

        def run(persona: BenchmarkPersona) -> tuple[list[str], dict[str, Any]]:
            metrics = runner.evaluate_persona(persona).model_dump(mode="json")
            path = engine.response.learning_path
            sequence = [step.skill_id for step in path]
            graph_checks = sum(bool(runtime.graph.get_prerequisites(uri, transitive=False)) for uri in sequence)
            graph_violations = sum(not step.prerequisite_satisfied for step in path)
            if not metrics["prerequisites_checked_count"]:
                metrics["prerequisite_violation_rate"] = None
            metrics.update(
                label_provenance=persona.provenance_and_limitations,
                graph_steps_with_prerequisites=graph_checks,
                graph_prerequisite_violations=graph_violations,
                graph_sequence_valid=graph_violations == 0 if graph_checks else None,
                duplicate_steps=len(sequence) - len(set(sequence)),
            )
            return sequence, metrics

        cases = [_measure_case(persona.persona_id, partial(run, persona), repeats) for persona in ALL_BENCHMARK_PERSONAS]

    def observed(metric: str) -> list[float]:
        return [case["metrics"][metric] for case in cases if case["metrics"].get(metric) is not None]

    summary = {}
    for metric in (
        "precision_at_5", "recall_at_5", "ndcg_at_5", "map_score", "essential_curriculum_coverage",
        "prerequisite_violation_rate", "curriculum_bloat_ratio", "leakage_rate",
    ):
        values = observed(metric)
        summary[f"mean_{metric}"] = round(mean(values), 4) if values else None
    for metric in ("prerequisites_checked_count", "prerequisite_violations_count", "graph_steps_with_prerequisites", "graph_prerequisite_violations"):
        summary[metric] = sum(observed(metric))
    summary["engine"] = {
        "ordering_strategy": engine.default_strategy.value,
        "max_path_length": engine.max_path_length,
        "max_optional_skills": engine.max_optional_skills,
        "essential_first": engine.essential_first,
    }
    return cases, summary


def _text_cases(runtime: Runtime, suite: str, repeats: int) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    filename, collection = TEXT_FIXTURES[suite]
    if suite == EXTRACTION:
        def predict(text: str) -> list[str]:
            return [result.skill_uri for result in runtime.extractor.extract(text) if result.skill_uri]
    else:
        def predict(text: str) -> list[str]:
            result = runtime.resolver.resolve(text)
            return [result.skill_uri] if result.skill_uri else []

    fixtures = json.loads((FIXTURE_DIR / filename).read_text(encoding="utf-8"))[collection]
    if not fixtures:
        raise ValueError("Empty evaluation fixtures")

    def run(example: dict[str, Any]) -> tuple[list[str], dict[str, Any]]:
        sequence = predict(example["text"])
        expected = set(example["relevant_uris"])
        predictions = set(sequence)
        return sequence, {
            "expected_uris": sorted(expected),
            "missing_uris": sorted(expected - predictions),
            "unexpected_uris": sorted(predictions - expected),
            "correct_uris": sorted(expected & predictions),
            "exact_label_match": expected == predictions,
        }

    cases = [_measure_case(example["id"], partial(run, example), repeats) for example in fixtures]
    evaluated = [case["metrics"] for case in cases if case["metrics"]]
    correct = sum(len(case["correct_uris"]) for case in evaluated)
    missed = sum(len(case["missing_uris"]) for case in evaluated)
    unexpected = sum(len(case["unexpected_uris"]) for case in evaluated)
    negatives = [case for case in evaluated if not case["expected_uris"]]
    return cases, {
        "fixture": f"tests/fixtures/engineering_upgrade/{filename}",
        "labelled_uris": correct + missed,
        "predicted_uris": correct + unexpected,
        "micro_precision": round(correct / (correct + unexpected), 4) if correct + unexpected else None,
        "micro_recall": round(correct / (correct + missed), 4) if correct + missed else None,
        "exact_matches": sum(case["exact_label_match"] for case in evaluated),
        "negative_cases": len(negatives),
        "negative_cases_with_predictions": sum(bool(case["unexpected_uris"]) for case in negatives),
    }


def _run_core_tests(report: dict[str, Any]) -> dict[str, Any]:
    report["limitations"] = ["Runs a fixed selection of existing tests once in a fresh Python process."]
    if find_spec("pytest") is None:
        return {**report, "status": "unavailable", "message": "Install the AI project's dev extras to run core tests."}

    env = dict(os.environ, PYTEST_DISABLE_PLUGIN_AUTOLOAD="1", PYTEST_ADDOPTS="", PYTHONUTF8="1")
    started = perf_counter()
    with TemporaryDirectory(prefix="pathgraph-lab-pytest-") as tmp:
        try:
            result = subprocess.run(
                [sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "--tb=short",
                 "--basetemp", str(Path(tmp) / "pytest"), *CORE_CASES],
                cwd=AI_DIR, env=env, capture_output=True, encoding="utf-8", errors="replace", timeout=90, check=False,
            )
        except subprocess.TimeoutExpired:
            return {**report, "status": "failed", "message": "The core test process exceeded 90 seconds."}
        except OSError:
            return {**report, "status": "unavailable", "message": "The core test process could not start."}
    return {
        **report,
        "status": "passed" if result.returncode == 0 else "failed",
        "summary": {"exit_code": result.returncode, "elapsed_ms": round((perf_counter() - started) * 1000, 3)},
        "test_files": list(CORE_CASES),
        "test_output": (result.stdout + "\n" + result.stderr).strip()[-8000:],
    }


def evaluate(suite: str, repeats: int = 2, *, include_inferred: bool | None = None) -> dict[str, Any]:
    """Run a bounded built-in suite and report observed metrics, errors, and scope."""
    report: dict[str, Any] = {"suite": suite, "summary": {}, "cases": [], "limitations": []}
    if suite not in SUITES or type(repeats) is not int or not 1 <= repeats <= 5:
        return {**report, "status": "invalid_input", "message": "Choose a built-in suite and 1–5 repeats."}
    if suite == CORE_TESTS:
        return _run_core_tests(report)

    report["limitations"] = list(LIMITATIONS[suite])
    if suite in TEXT_FIXTURES:
        filename, _ = TEXT_FIXTURES[suite]
        if not (FIXTURE_DIR / filename).is_file():
            return {**report, "status": "unavailable", "message": f"Missing labelled fixture {filename} in {FIXTURE_DIR}."}
    try:
        from lab.pipeline import LabError, load_runtime
    except ModuleNotFoundError as exc:
        return {**report, "status": "unavailable", "message": f"Missing Python dependency ({exc.name}). Install the lab requirements."}

    try:
        runtime = load_runtime(include_inferred if suite == RECOMMENDATIONS else None)
        if suite == RECOMMENDATIONS:
            cases, summary = _recommendation_cases(runtime, repeats)
        else:
            cases, summary = _text_cases(runtime, suite, repeats)
    except LabError as exc:
        return {**report, "status": "unavailable", "message": str(exc), "error_code": exc.code}
    except ModuleNotFoundError as exc:
        return {**report, "status": "unavailable", "message": f"Missing Python dependency ({exc.name}). Install the lab requirements."}
    except (OSError, ValueError, KeyError, TypeError) as exc:
        return {**report, "status": "unavailable", "message": "Could not load the suite's local inputs.", "error_type": type(exc).__name__}

    failures = sum(len(case["errors"]) for case in cases)
    latencies = [duration for case in cases for duration in case["successful_attempt_latency_ms"]]
    attempts = len(cases) * repeats
    summary.update(
        attempts=attempts,
        failed_attempts=failures,
        failure_rate=failures / attempts if attempts else None,
        median_case_ms=median(latencies) if latencies else None,
        cases_compared=sum(case["reproducible"] is not None for case in cases),
        reproducible_cases=sum(case["reproducible"] is True for case in cases),
        graph_prerequisite_edges=runtime.graph.prerequisite_graph.number_of_edges(),
        prerequisite_policy="strict including inferred" if runtime.include_inferred else "reviewed strict only",
        prerequisite_source_available=runtime.prerequisites_path.is_file(),
    )
    return {
        **report,
        "status": "failed" if not latencies else "partial" if failures else "completed",
        "summary": summary,
        "cases": cases,
        "repeats": repeats,
        "method": "Timings are for successful cases after graph loading, including metric calculation. "
        "Repeatability compares ordered URI output within one process. Metrics use the first successful attempt per case.",
    }
