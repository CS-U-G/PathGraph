"""Compare local baseline and upgraded path planning under matched inputs.

Pass the original working tree's ai/src to --baseline-src. Workers import the
selected implementation in separate processes and share the same ESCO artifacts.
"""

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
from collections import defaultdict
from pathlib import Path


AI_DIR = Path(__file__).resolve().parents[1]
VARIANTS = {
    "baseline_inferred_cap50": (True, 50),
    "upgrade_inferred_cap50": (True, 50),
    "upgrade_inferred_uncapped": (True, None),
    "upgrade_reviewed_cap50": (False, 50),
    "upgrade_reviewed_uncapped": (False, None),
}
ARTIFACT_NAMES = (
    "occupations.json",
    "skills.json",
    "occupation_skill_edges.json",
    "skill_hierarchy.json",
    "skill_associations.json",
)
REPEATS = 5
HASH_SEEDS = ("1", "113")


def _hash_file(path: Path) -> str:
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def _hash_json(value) -> str:
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def _source_hash(source_dir: Path) -> str:
    return _hash_json({
        path.relative_to(source_dir).as_posix(): _hash_file(path)
        for path in sorted((source_dir / "pathgraph_ai").rglob("*.py"))
    })


def _evaluate_worker(args: argparse.Namespace) -> dict:
    from pathgraph_ai.api.schemas import LearnerProfile, LearnerSkill, RecommendationRequest, RecommendationTarget
    from pathgraph_ai.benchmarks.metrics import essential_curriculum_coverage, ndcg_at_k, precision_at_k, recall_at_k
    from pathgraph_ai.benchmarks.personas import ALL_BENCHMARK_PERSONAS
    from pathgraph_ai.domain.competency_graph import CompetencyGraph
    from pathgraph_ai.recommenders.path_engine import PathEngine

    inferred, cap = VARIANTS[args.worker]
    baseline = args.worker.startswith("baseline")
    if baseline:
        resource_uris = set()
    else:
        from pathgraph_ai.recommenders.resource_catalog import RESOURCES

        resource_uris = set(RESOURCES)
    graph_options = {} if baseline else {"include_inferred_prerequisites": inferred}
    graph = CompetencyGraph.from_processed_data(args.processed_dir, args.seeds, **graph_options)
    engine = PathEngine(graph, max_path_length=cap)

    def request(occupation: str, skills: list[LearnerSkill]) -> RecommendationRequest:
        return RecommendationRequest(
            learner=LearnerProfile(skills=skills, target=RecommendationTarget(occupation_id=occupation))
        )

    cases = [
        ("empty_profiles", uri, request(uri, []))
        for uri in sorted(graph.occupations)
    ]
    cases += [
        (
            "personas",
            p.persona_id,
            request(
                p.target_occupation_uri,
                [LearnerSkill(skill_id=s.skill_uri, label=s.label, proficiency=s.proficiency) for s in p.current_skills],
            ),
        )
        for p in ALL_BENCHMARK_PERSONAS
    ]
    scenario_hash = _hash_json([(group, case_id, payload.model_dump(mode="json")) for group, case_id, payload in cases])

    path_hash_data: list[tuple] = []
    groups: dict[str, list[dict]] = defaultdict(list)
    for group, case_id, payload in cases:
        response = engine.recommend(payload)
        steps = [step.skill_id for step in response.learning_path]
        occ = payload.learner.target.occupation_id
        proficiency = {s.skill_id: s.proficiency or 0.0 for s in payload.learner.skills}
        requirements = graph.get_occupation_requirements(occ)
        gaps = {
            r.skill_uri: 1.0 if r.relation_type == "essential" else 0.4
            for r in requirements
            if proficiency.get(r.skill_uri, 0.0) < r.target_proficiency - 1e-4
        }
        essential = {uri for uri, relevance in gaps.items() if relevance == 1.0}
        satisfied = {uri for uri, p in proficiency.items() if p >= engine.prereq_satisfaction_threshold}
        checks = violations = flag_mismatches = 0
        for step in response.learning_path:
            prerequisites = graph.get_prerequisites(step.skill_id)
            missing = prerequisites - satisfied
            checks += len(prerequisites)
            violations += len(missing)
            flag_mismatches += step.prerequisite_satisfied != (not missing)
            satisfied.add(step.skill_id)
        coverage = essential_curriculum_coverage(steps, essential)
        groups[group].append({
            "case": case_id,
            "coverage": coverage,
            "essential_recall_at_10": recall_at_k(steps, essential, 10),
            "taxonomy_precision_at_10": precision_at_k(steps, gaps.keys(), 10),
            "taxonomy_ndcg_at_10": ndcg_at_k(steps, gaps.keys(), 10, gaps),
            "prerequisite_edges_checked": checks,
            "prerequisite_violations": violations,
            "prerequisite_flag_mismatches": flag_mismatches,
            "unknown_skills": sum(uri not in graph.skills for uri in steps),
            "duplicate_steps": len(steps) - len(set(steps)),
            "path_length": len(steps),
            "catalogued_steps": sum(uri in resource_uris for uri in steps),
        })
        path_hash_data.append((group, case_id, [s.model_dump(mode="json") for s in response.learning_path]))

    summary = {}
    for group, rows in groups.items():
        checks = sum(row["prerequisite_edges_checked"] for row in rows)
        violations = sum(row["prerequisite_violations"] for row in rows)
        total_steps = sum(row["path_length"] for row in rows)
        catalogued_steps = sum(row["catalogued_steps"] for row in rows)
        summary[group] = {
            "scenarios": len(rows),
            "mean_essential_coverage": round(statistics.mean(row["coverage"] for row in rows), 4),
            "essential_coverage_below_one": {row["case"]: row["coverage"] for row in rows if row["coverage"] < 1.0},
            "mean_essential_recall_at_10": round(statistics.mean(row["essential_recall_at_10"] for row in rows), 4),
            "mean_taxonomy_precision_at_10": round(statistics.mean(row["taxonomy_precision_at_10"] for row in rows), 4),
            "mean_taxonomy_ndcg_at_10": round(statistics.mean(row["taxonomy_ndcg_at_10"] for row in rows), 4),
            "prerequisite_edges_checked": checks,
            "prerequisite_violations": violations,
            "prerequisite_violation_rate": violations / checks if checks else None,
            "prerequisite_flag_mismatches": sum(row["prerequisite_flag_mismatches"] for row in rows),
            "unknown_skills": sum(row["unknown_skills"] for row in rows),
            "duplicate_steps": sum(row["duplicate_steps"] for row in rows),
            "mean_path_length": round(statistics.mean(row["path_length"] for row in rows), 2),
            "max_path_length": max(row["path_length"] for row in rows),
            "catalogued_steps": catalogued_steps,
            "total_steps": total_steps,
            "resource_step_coverage": catalogued_steps / total_steps if total_steps and not baseline else None,
        }

    result = {
        "scenario_sha256": scenario_hash,
        "steps_sha256": _hash_json(path_hash_data),
        "admitted_prerequisite_edges": graph.prerequisite_graph.number_of_edges(),
        "quality": summary,
    }
    if args.quality_only:
        return result

    # Quality pass above warms the engine. Time only planner calls, separately from memory tracing.
    elapsed_ns = []
    for _ in range(REPEATS):
        for _, _, payload in cases:
            start = time.perf_counter_ns()
            engine.recommend(payload)
            elapsed_ns.append(time.perf_counter_ns() - start)
    tracemalloc.start()
    for _, _, payload in cases:
        engine.recommend(payload)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    result["performance"] = {
        "calls": len(elapsed_ns),
        "p50_ms": round(statistics.median(elapsed_ns) / 1e6, 3),
        "p95_ms": round(statistics.quantiles(elapsed_ns, n=100, method="inclusive")[94] / 1e6, 3),
        "serial_calls_per_second": round(len(elapsed_ns) * 1e9 / sum(elapsed_ns), 1),
        "python_peak_kib_above_loaded_graph": round(peak / 1024, 1),
    }
    return result


def _run_worker(args: argparse.Namespace, source: Path, variant: str, hash_seed: str) -> dict:
    command = [
        sys.executable, str(Path(__file__).resolve()),
        "--processed-dir", str(args.processed_dir.resolve()),
        "--seeds", str(args.seeds.resolve()),
        "--worker", variant,
    ]
    if hash_seed != HASH_SEEDS[0]:
        command.append("--quality-only")
    worker_env = {**os.environ, "PYTHONPATH": str(source.resolve()), "PYTHONHASHSEED": hash_seed}
    process = subprocess.run(command, env=worker_env, capture_output=True, text=True, encoding="utf-8")
    if process.returncode:
        raise RuntimeError(f"{variant} failed at PYTHONHASHSEED={hash_seed}\n{process.stderr}")
    return json.loads(process.stdout)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--baseline-src", type=Path, help="Original local snapshot's ai/src")
    parser.add_argument("--processed-dir", type=Path, default=AI_DIR / "data" / "processed")
    parser.add_argument("--seeds", type=Path, default=AI_DIR.parent / "knowledge" / "seeds" / "prerequisites.csv")
    parser.add_argument("--out", type=Path, help="Write JSON to this path instead of stdout")
    parser.add_argument("--worker", choices=VARIANTS, help=argparse.SUPPRESS)
    parser.add_argument("--quality-only", action="store_true", help=argparse.SUPPRESS)
    args = parser.parse_args()
    if args.worker:
        print(json.dumps(_evaluate_worker(args)))
        return

    if args.baseline_src is not None and not (args.baseline_src / "pathgraph_ai").is_dir():
        parser.error("--baseline-src must contain the original pathgraph_ai package")
    upgraded_src = AI_DIR / "src"
    variants = {}
    for variant in VARIANTS:
        source = args.baseline_src if variant.startswith("baseline") else upgraded_src
        if source is None:
            continue
        first, second = [_run_worker(args, source, variant, seed) for seed in HASH_SEEDS]
        variants[variant] = {
            **first,
            "alternate_steps_sha256": second["steps_sha256"],
            "reproducible_across_hash_seeds": first["steps_sha256"] == second["steps_sha256"],
        }
    scenario_hashes = {v["scenario_sha256"] for v in variants.values()}
    if len(scenario_hashes) != 1:
        raise RuntimeError("Implementations produced different evaluation requests")

    report = {
        "protocol": (
            "96 empty learner profiles and five repository personas. Relevance is ESCO gap alignment, "
            "with gain 1.0 for essential and 0.4 for optional direct gaps, zero for other skills. "
            "This proxy penalizes legitimate stepping stones. Prerequisite checks use the admitted "
            "graph for each arm. A null violation rate means no edges were evaluated. "
            "Memory is incremental traced Python allocations, excluding loaded graph and native memory."
        ),
        "python": platform.python_version(),
        "platform": platform.platform(),
        "hash_seeds": HASH_SEEDS,
        "processed_artifacts_sha256": {
            name: _hash_file(args.processed_dir / name)
            for name in ARTIFACT_NAMES if (args.processed_dir / name).is_file()
        },
        "prerequisite_csv_sha256": _hash_file(args.seeds),
        "source_sha256": {
            "baseline": _source_hash(args.baseline_src) if args.baseline_src is not None else None,
            "upgrade": _source_hash(upgraded_src),
        },
        "variants": variants,
    }
    output = json.dumps(report, indent=2) + "\n"
    if args.out is None:
        print(output, end="")
    else:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output, encoding="utf-8")


if __name__ == "__main__":
    main()
