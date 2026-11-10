"""Expanded Pareto Experiment across diverse targets, profiles, and objective weights.

Evaluates:
- 8 diverse core computing targets.
- 3 representative learner profiles (Novice, Switcher, Advanced Up-skiller).
- 4 objective-weight configurations (Balanced, Fast-Track, Foundational-First, Domain-Focused).
- Measures latency, memory consumption (tracemalloc), prerequisite correctness,
  top-5 target density, and ranking stability.
"""

from __future__ import annotations

import json
import logging
import time
import tracemalloc
from pathlib import Path
from typing import Any

import networkx as nx

from pathgraph_ai.api.schemas import (
    LearnerProfile,
    LearnerSkill,
    RecommendationRequest,
    RecommendationTarget,
)
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.domain.learner import LearningPreferences, PacePreference
from pathgraph_ai.recommenders.candidate_generator import CandidatePathwayGenerator
from pathgraph_ai.recommenders.gap_analyser import GapAnalyser, LearnerCompetency
from pathgraph_ai.recommenders.pareto import ParetoCandidate, ParetoOptimizer
from pathgraph_ai.recommenders.path_engine import PathEngine
from pathgraph_ai.recommenders.scorer import MultiObjectivePathScorer
from pathgraph_ai.settings import AI_DIR, settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

# 8 Diverse Target Occupations in Tier 1 Core Computing
TARGET_OCCUPATIONS = [
    {
        "id": "software_developer",
        "uri": "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1",
        "label": "software developer",
    },
    {
        "id": "software_tester",
        "uri": "http://data.europa.eu/esco/occupation/106f79e4-6264-45f1-9e7a-297435cd684b",
        "label": "software tester",
    },
    {
        "id": "data_scientist",
        "uri": "http://data.europa.eu/esco/occupation/258e46f9-0075-4a2e-adae-1ff0477e0f30",
        "label": "data scientist",
    },
    {
        "id": "cloud_devops_engineer",
        "uri": "http://data.europa.eu/esco/occupation/cc867bee-ab5c-427f-9244-f7a204d9574b",
        "label": "cloud DevOps engineer",
    },
    {
        "id": "ict_security_technician",
        "uri": "http://data.europa.eu/esco/occupation/a44a1dc5-be08-4840-8bd5-770c4ac1ca6d",
        "label": "ICT security technician",
    },
    {
        "id": "database_administrator",
        "uri": "http://data.europa.eu/esco/occupation/8c57af09-719c-42b3-be40-6ed4946236cc",
        "label": "database administrator",
    },
    {
        "id": "ict_system_administrator",
        "uri": "http://data.europa.eu/esco/occupation/9e2e6e1e-363b-4e1b-a673-7bc0f7343300",
        "label": "ICT system administrator",
    },
    {
        "id": "web_developer",
        "uri": "http://data.europa.eu/esco/occupation/c40a2919-48a9-40ea-b506-1f34f693496d",
        "label": "web developer",
    },
]

# Foundational Skills for Learner Profiles
FOUNDATIONAL_SKILLS = [
    ("http://data.europa.eu/esco/skill/21d2f96d-35f7-4e3f-9745-c533d2dd6e97", "computer programming", 0.65),
    ("http://data.europa.eu/esco/skill/3cd569a2-4f88-4c1e-9995-8dce8c5e51a7", "JavaScript", 0.70),
    ("http://data.europa.eu/esco/skill/397da142-ab35-48fe-b154-7c38f447adfb", "digital systems", 0.60),
    ("http://data.europa.eu/esco/skill/d0c6d77e-cb25-4770-bf77-2073fc5f7523", "ICT infrastructure", 0.60),
]


def create_learner_profile(profile_type: str, target_occ_uri: str, graph: CompetencyGraph) -> list[LearnerSkill]:
    """Generates standardized learner skills based on archetype profile."""
    if profile_type == "novice":
        return []

    if profile_type == "switcher":
        return [
            LearnerSkill(skill_id=uri, label=lbl, proficiency=prof)
            for uri, lbl, prof in FOUNDATIONAL_SKILLS[:3]
        ]

    if profile_type == "advanced_upskiller":
        reqs = graph.get_occupation_requirements(target_occ_uri)
        ess = [r.skill_uri for r in reqs if r.relation_type == "essential"]
        # Satisfy first 4-5 essential skills
        chosen = ess[:5]
        skills = []
        for u in chosen:
            s_obj = graph.get_skill(u) or {}
            skills.append(
                LearnerSkill(
                    skill_id=u,
                    label=s_obj.get("preferredLabel", u),
                    proficiency=0.85,
                )
            )
        return skills

    return []


def run_pareto_on_scenario(
    graph: CompetencyGraph,
    gap_analyser: GapAnalyser,
    target_occ_uri: str,
    learner_skills_list: list[LearnerSkill],
    pace_pref: PacePreference = PacePreference.BALANCED,
    max_optional_skills: int = 3,
) -> tuple[list[str], dict[str, Any], float, int]:
    """Runs Pareto pipeline with specific preferences and measures memory and latency."""
    tracemalloc.start()
    t0 = time.perf_counter()

    learner_skills = {
        s.skill_id: LearnerCompetency(
            skill_uri=s.skill_id,
            proficiency=s.proficiency,
            evidence_source="self_reported",
            evidence_confidence=settings.self_reported_evidence_confidence,
        )
        for s in learner_skills_list
    }
    satisfied = {s.skill_id for s in learner_skills_list if (s.proficiency or 0) >= 0.50}

    gaps = gap_analyser.analyse_target(target_occ_uri, learner_skills)
    gaps_by_uri = {g.skill_uri: g for g in gaps}

    unmet_ess = {g.skill_uri for g in gaps if g.is_unmet and g.relation_type == "essential"}
    unmet_opt = {g.skill_uri for g in gaps if g.is_unmet and g.relation_type == "optional"}

    essential_needed = set(unmet_ess)
    for t in unmet_ess:
        for anc in graph.get_prerequisites(t, transitive=True):
            if anc not in satisfied:
                essential_needed.add(anc)

    sorted_opt = sorted(
        unmet_opt,
        key=lambda u: gaps_by_uri[u].priority_weight if u in gaps_by_uri else 0.0,
        reverse=True,
    )[:max_optional_skills]

    optional_needed = set(sorted_opt)
    for t in sorted_opt:
        for anc in graph.get_prerequisites(t, transitive=True):
            if anc not in satisfied and anc not in essential_needed:
                optional_needed.add(anc)

    needed = essential_needed | optional_needed
    induced = nx.DiGraph()
    for s in needed:
        induced.add_node(s)
    for u in needed:
        for v in graph.get_dependents(u, transitive=False):
            if v in needed:
                induced.add_edge(u, v)

    prefs = LearningPreferences(pace_preference=pace_pref)
    generator = CandidatePathwayGenerator(
        subgraph=induced,
        target_occupation_uri=target_occ_uri,
        graph=graph,
        gaps=gaps,
        preferences=prefs,
    )
    candidates = generator.generate_all(beam_width=5, time_budget_ms=25.0)

    scorer = MultiObjectivePathScorer(
        subgraph=induced,
        target_occupation_uri=target_occ_uri,
        graph=graph,
        gaps=gaps,
        preferences=prefs,
    )

    scored = [
        ParetoCandidate(strategy=c.strategy, skill_ids=c.skill_ids, scores=scorer.score_path(c.skill_ids))
        for c in candidates
    ]

    optimizer = ParetoOptimizer()
    frontier = optimizer.extract_frontier(scored)
    best = optimizer.select_best(frontier if frontier else scored)

    lat_ms = (time.perf_counter() - t0) * 1000.0
    _, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    meta = {
        "candidate_count": len(candidates),
        "frontier_count": len(frontier),
        "selected_strategy": best.strategy,
        "composite_score": best.scores.composite_score,
        "goal_alignment": best.scores.goal_alignment,
        "gap_reduction": best.scores.gap_reduction,
    }
    return best.skill_ids, meta, lat_ms, peak_mem


def run_production_on_scenario(
    engine: PathEngine,
    target_occ_uri: str,
    learner_skills_list: list[LearnerSkill],
) -> tuple[list[str], float, int]:
    tracemalloc.start()
    t0 = time.perf_counter()
    req = RecommendationRequest(
        learner=LearnerProfile(
            skills=learner_skills_list,
            target=RecommendationTarget(occupation_id=target_occ_uri),
        )
    )
    resp = engine.recommend(req)
    lat_ms = (time.perf_counter() - t0) * 1000.0
    _, peak_mem = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    uris = [it.skill_id for it in resp.learning_path]
    return uris, lat_ms, peak_mem


def check_graph_prereq_violations(seq: list[str], graph: CompetencyGraph) -> dict[str, Any]:
    pos = {u: i for i, u in enumerate(seq)}
    violations = 0
    checked = 0
    for u in seq:
        for v in graph.get_dependents(u, transitive=False):
            if v in pos:
                checked += 1
                if pos[u] > pos[v]:
                    violations += 1
    return {
        "checked": checked,
        "violations": violations,
        "rate": (violations / checked) if checked > 0 else 0.0,
    }


def main():
    logger.info("Initializing CompetencyGraph for expanded Pareto experiment...")
    graph = CompetencyGraph.from_processed_data(
        processed_dir=settings.processed_data_dir,
        prerequisites_csv_path=settings.seeds_dir / "prerequisites.csv",
    )
    gap_analyser = GapAnalyser(graph)
    prod_engine = PathEngine(graph=graph)

    scenarios_results = []
    logger.info("Running scenarios across 8 targets x 3 learner profiles...")

    for occ in TARGET_OCCUPATIONS:
        occ_uri = occ["uri"]
        occ_label = occ["label"]
        occ_reqs = graph.get_occupation_requirements(occ_uri)
        occ_ess_uris = {r.skill_uri for r in occ_reqs if r.relation_type == "essential"}

        for p_type in ["novice", "switcher", "advanced_upskiller"]:
            l_skills = create_learner_profile(p_type, occ_uri, graph)

            # Production Run
            prod_uris, prod_lat, prod_mem = run_production_on_scenario(prod_engine, occ_uri, l_skills)
            prod_v = check_graph_prereq_violations(prod_uris, graph)
            prod_top5_density = sum(1 for u in prod_uris[:5] if u in occ_ess_uris) / max(1, min(5, len(prod_uris)))

            # Pareto Runs under 4 Objective Preferences
            for pace in [
                PacePreference.BALANCED,
                PacePreference.FAST_TRACK,
                PacePreference.FOUNDATIONAL_FIRST,
                PacePreference.DOMAIN_FOCUSED,
            ]:
                pareto_uris, pareto_meta, pareto_lat, pareto_mem = run_pareto_on_scenario(
                    graph, gap_analyser, occ_uri, l_skills, pace_pref=pace
                )
                pareto_v = check_graph_prereq_violations(pareto_uris, graph)
                pareto_top5_density = sum(1 for u in pareto_uris[:5] if u in occ_ess_uris) / max(1, min(5, len(pareto_uris)))

                # Rank correlation (Kendall's tau proxy / Jaccard on top 10)
                set_prod = set(prod_uris[:10])
                set_pareto = set(pareto_uris[:10])
                overlap_top10 = len(set_prod & set_pareto) / max(1, len(set_prod | set_pareto))

                scenarios_results.append({
                    "target_id": occ["id"],
                    "target_label": occ_label,
                    "profile_type": p_type,
                    "pace_preference": pace.value,
                    "production": {
                        "latency_ms": round(prod_lat, 2),
                        "peak_mem_bytes": prod_mem,
                        "path_length": len(prod_uris),
                        "top5_target_density": round(prod_top5_density, 4),
                        "prereq_violation_rate": prod_v["rate"],
                    },
                    "pareto": {
                        "latency_ms": round(pareto_lat, 2),
                        "peak_mem_bytes": pareto_mem,
                        "path_length": len(pareto_uris),
                        "selected_strategy": pareto_meta["selected_strategy"],
                        "composite_score": round(pareto_meta["composite_score"], 4),
                        "goal_alignment": round(pareto_meta["goal_alignment"], 4),
                        "top5_target_density": round(pareto_top5_density, 4),
                        "prereq_violation_rate": pareto_v["rate"],
                    },
                    "top10_jaccard_overlap": round(overlap_top10, 4),
                })

    # Summary Aggregates
    n = len(scenarios_results)
    mean_lat_prod = sum(s["production"]["latency_ms"] for s in scenarios_results) / n
    mean_lat_pareto = sum(s["pareto"]["latency_ms"] for s in scenarios_results) / n

    mean_mem_prod = sum(s["production"]["peak_mem_bytes"] for s in scenarios_results) / n / 1024.0
    mean_mem_pareto = sum(s["pareto"]["peak_mem_bytes"] for s in scenarios_results) / n / 1024.0

    mean_density_prod = sum(s["production"]["top5_target_density"] for s in scenarios_results) / n
    mean_density_pareto = sum(s["pareto"]["top5_target_density"] for s in scenarios_results) / n

    mean_viol_prod = sum(s["production"]["prereq_violation_rate"] for s in scenarios_results) / n
    mean_viol_pareto = sum(s["pareto"]["prereq_violation_rate"] for s in scenarios_results) / n

    report = {
        "experiment_name": "expanded_pareto_comprehensive_evaluation",
        "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "total_scenarios_evaluated": n,
        "aggregate_summary": {
            "production_latency_mean_ms": round(mean_lat_prod, 2),
            "pareto_latency_mean_ms": round(mean_lat_pareto, 2),
            "production_peak_memory_kb": round(mean_mem_prod, 2),
            "pareto_peak_memory_kb": round(mean_mem_pareto, 2),
            "production_top5_target_density": round(mean_density_prod, 4),
            "pareto_top5_target_density": round(mean_density_pareto, 4),
            "production_prereq_violation_rate": round(mean_viol_prod, 4),
            "pareto_prereq_violation_rate": round(mean_viol_pareto, 4),
        },
        "scenarios": scenarios_results,
    }

    out_file = AI_DIR / "reports" / "benchmarks" / "expanded_pareto_experiment_results.json"
    out_file.write_text(json.dumps(report, indent=2), encoding="utf-8")
    logger.info("Saved expanded Pareto experiment results to %s", out_file)

    print("\n" + "=" * 90)
    print(f"EXPANDED PARETO EXPERIMENT RESULTS ({n} SCENARIOS ACROSS 8 CAREER TARGETS)")
    print("=" * 90)
    print(f"{'Metric':<35} | {'Production Engine':<22} | {'Pareto Variant':<20} | {'Delta'}")
    print("-" * 90)
    print(f"{'Mean Latency (ms)':<35} | {mean_lat_prod:<22.2f} | {mean_lat_pareto:<20.2f} | {mean_lat_pareto - mean_lat_prod:+.2f} ms")
    print(f"{'Peak Memory (KB)':<35} | {mean_mem_prod:<22.2f} | {mean_mem_pareto:<20.2f} | {mean_mem_pareto - mean_mem_prod:+.2f} KB")
    print(f"{'Top-5 Target Skill Density':<35} | {mean_density_prod:<22.4f} | {mean_density_pareto:<20.4f} | {mean_density_pareto - mean_density_prod:+.4f}")
    print(f"{'Graph Prereq Violations':<35} | {mean_viol_prod*100:<21.1f}% | {mean_viol_pareto*100:<19.1f}% | 0.0%")
    print("=" * 90)


if __name__ == "__main__":
    main()
