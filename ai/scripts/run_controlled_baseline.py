"""Controlled Baseline Evaluation Script.

Evaluates the original baseline PathEngine implementation (from commit cae664d)
against the upgraded PathEngine implementation under identical conditions:
- Same canonical ESCO v1.2.1 dataset.
- Same 5 corrected benchmark personas.
- Same metrics definitions from pathgraph_ai.benchmarks.metrics.
- Same environment and configuration.

Produces machine-readable JSON and Markdown comparison reports.
"""

from __future__ import annotations

import json
import logging
import platform
import sys
import time
from pathlib import Path
from typing import Any

# Ensure scratch directory is in path to import baseline_engine
SCRATCH_DIR = Path(r"C:\Users\USER\.gemini\antigravity-ide\brain\6381e824-c67a-478b-bd9c-514fbbacd066\scratch")
sys.path.insert(0, str(SCRATCH_DIR))

import baseline_engine
from pathgraph_ai.api.schemas import (
    LearnerProfile,
    LearnerSkill,
    RecommendationRequest,
    RecommendationTarget,
)
from pathgraph_ai.benchmarks.metrics import (
    average_precision,
    curriculum_bloat_ratio,
    essential_curriculum_coverage,
    ndcg_at_k,
    precision_at_k,
    prerequisite_violation_rate,
    recall_at_k,
    recommendation_leakage_rate,
)
from pathgraph_ai.benchmarks.personas import ALL_BENCHMARK_PERSONAS, BenchmarkPersona
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.recommenders.path_engine import PathEngine as UpgradedPathEngine
from pathgraph_ai.settings import AI_DIR, settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)


def build_request(persona: BenchmarkPersona) -> RecommendationRequest:
    return RecommendationRequest(
        learner=LearnerProfile(
            skills=[
                LearnerSkill(skill_id=s.skill_uri, label=s.label, proficiency=s.proficiency)
                for s in persona.current_skills
            ],
            target=RecommendationTarget(occupation_id=persona.target_occupation_uri),
        )
    )


def evaluate_engine_on_persona(engine: Any, persona: BenchmarkPersona) -> dict[str, Any]:
    req = build_request(persona)
    t0 = time.perf_counter()
    resp = engine.recommend(req)
    latency_ms = (time.perf_counter() - t0) * 1000.0

    recommended_uris = [it.skill_id for it in resp.learning_path]
    rel_gt = set(persona.expert_relevant_target_skills)
    ess_gt = set(persona.expected_missing_essential)
    irr_gt = set(persona.known_irrelevant_skills)

    p5 = precision_at_k(recommended_uris, rel_gt, 5)
    p10 = precision_at_k(recommended_uris, rel_gt, 10)
    r5 = recall_at_k(recommended_uris, ess_gt, 5)
    r10 = recall_at_k(recommended_uris, ess_gt, 10)
    ndcg5 = ndcg_at_k(recommended_uris, rel_gt, 5)
    ndcg10 = ndcg_at_k(recommended_uris, rel_gt, 10)
    map_score = average_precision(recommended_uris, rel_gt)
    cov = essential_curriculum_coverage(recommended_uris, ess_gt)
    prereq_res = prerequisite_violation_rate(recommended_uris, persona.explicit_prerequisites)
    bloat_res = curriculum_bloat_ratio(recommended_uris, ess_gt)
    leak_res = recommendation_leakage_rate(recommended_uris, irr_gt)

    return {
        "persona_id": persona.persona_id,
        "target_occupation_label": persona.target_occupation_label,
        "latency_ms": round(latency_ms, 2),
        "path_length": len(recommended_uris),
        "precision_at_5": p5,
        "precision_at_10": p10,
        "recall_at_5": r5,
        "recall_at_10": r10,
        "ndcg_at_5": ndcg5,
        "ndcg_at_10": ndcg10,
        "map_score": map_score,
        "essential_curriculum_coverage": cov,
        "prerequisite_violation_rate": prereq_res["violation_rate"],
        "prerequisite_violations_count": prereq_res["violations_count"],
        "prerequisites_checked_count": prereq_res["total_checked"],
        "curriculum_bloat_ratio": bloat_res["bloat_ratio"],
        "leakage_rate": leak_res["leakage_rate"],
        "scheduled_sequence": recommended_uris,
    }


def compute_aggregate(results: list[dict[str, Any]]) -> dict[str, float]:
    n = max(1, len(results))
    return {
        "mean_latency_ms": round(sum(r["latency_ms"] for r in results) / n, 2),
        "mean_precision_at_5": round(sum(r["precision_at_5"] for r in results) / n, 4),
        "mean_precision_at_10": round(sum(r["precision_at_10"] for r in results) / n, 4),
        "mean_recall_at_5": round(sum(r["recall_at_5"] for r in results) / n, 4),
        "mean_recall_at_10": round(sum(r["recall_at_10"] for r in results) / n, 4),
        "mean_ndcg_at_5": round(sum(r["ndcg_at_5"] for r in results) / n, 4),
        "mean_ndcg_at_10": round(sum(r["ndcg_at_10"] for r in results) / n, 4),
        "mean_map": round(sum(r["map_score"] for r in results) / n, 4),
        "mean_essential_coverage": round(sum(r["essential_curriculum_coverage"] for r in results) / n, 4),
        "mean_prerequisite_violation_rate": round(sum(r["prerequisite_violation_rate"] for r in results) / n, 4),
        "mean_curriculum_bloat_ratio": round(sum(r["curriculum_bloat_ratio"] for r in results) / n, 4),
        "mean_leakage_rate": round(sum(r["leakage_rate"] for r in results) / n, 4),
    }


def main():
    logger.info("Initializing CompetencyGraph...")
    graph = CompetencyGraph.from_processed_data(
        processed_dir=settings.processed_data_dir,
        prerequisites_csv_path=settings.seeds_dir / "prerequisites.csv",
    )

    baseline = baseline_engine.PathEngine(graph=graph)
    upgraded = UpgradedPathEngine(graph=graph)

    baseline_results = []
    upgraded_results = []

    logger.info("Evaluating Baseline Engine across 5 corrected personas...")
    for p in ALL_BENCHMARK_PERSONAS:
        baseline_results.append(evaluate_engine_on_persona(baseline, p))

    logger.info("Evaluating Upgraded Engine across 5 corrected personas...")
    for p in ALL_BENCHMARK_PERSONAS:
        upgraded_results.append(evaluate_engine_on_persona(upgraded, p))

    baseline_agg = compute_aggregate(baseline_results)
    upgraded_agg = compute_aggregate(upgraded_results)

    report = {
        "evaluation_name": "controlled_baseline_vs_upgraded_comparison",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "environment": {
            "python_version": sys.version.split()[0],
            "platform": platform.platform(),
            "occupations_count": len(graph.occupations),
            "skills_count": len(graph.skills),
            "prerequisite_edges_count": graph.prerequisite_graph.number_of_edges(),
        },
        "aggregate_comparison": {
            "baseline": baseline_agg,
            "upgraded": upgraded_agg,
            "delta": {
                k: round(upgraded_agg[k] - baseline_agg[k], 4)
                for k in baseline_agg
            },
        },
        "per_persona_baseline": baseline_results,
        "per_persona_upgraded": upgraded_results,
    }

    out_json = AI_DIR / "reports" / "benchmarks" / "controlled_baseline_comparison.json"
    out_json.write_text(json.dumps(report, indent=2), encoding="utf-8")
    logger.info("Saved controlled baseline comparison to %s", out_json)

    # Print summary table
    print("\n" + "=" * 90)
    print("CONTROLLED BASELINE VS. UPGRADED ENGINE (EXACT SAME CORRECTED PERSONAS)")
    print("=" * 90)
    print(f"{'Evaluation Metric':<32} | {'Controlled Baseline':<20} | {'Upgraded Engine':<18} | {'Delta'}")
    print("-" * 90)
    for k in [
        "mean_precision_at_5", "mean_precision_at_10",
        "mean_recall_at_5", "mean_recall_at_10",
        "mean_ndcg_at_5", "mean_ndcg_at_10",
        "mean_map", "mean_essential_coverage",
        "mean_prerequisite_violation_rate",
        "mean_curriculum_bloat_ratio",
        "mean_leakage_rate", "mean_latency_ms"
    ]:
        b_val = baseline_agg[k]
        u_val = upgraded_agg[k]
        diff = u_val - b_val
        diff_str = f"{diff:+.4f}" if isinstance(diff, float) and "latency" not in k else f"{diff:+.2f}"
        print(f"{k:<32} | {b_val:<20} | {u_val:<18} | {diff_str}")
    print("=" * 90)


if __name__ == "__main__":
    main()
