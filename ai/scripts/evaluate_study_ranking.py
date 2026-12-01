"""Replay the live API against frozen cases and separate unlabelled career diagnostics."""

from __future__ import annotations

import argparse
import json
import sys
from contextlib import ExitStack
from dataclasses import replace
from pathlib import Path
from statistics import mean
from time import perf_counter
from unittest.mock import patch

from fastapi.testclient import TestClient

from evaluate_mission4 import panel_cases
from evaluate_next_steps import percentile
from pathgraph_ai.api.schemas import RecommendationRequest
from pathgraph_ai.api.service import create_app
from pathgraph_ai.benchmarks.metrics import ndcg_at_k, precision_at_k
from pathgraph_ai.domain.computing import AI_ENGINEER, FULL_STACK
from pathgraph_ai.recommenders import path_engine
from pathgraph_ai.recommenders.next_steps import CONFIRMATION_SOURCES, eligible_study_options, rank_next_steps
from pathgraph_ai.settings import settings


DIAGNOSTICS = {
    "AI beginner": (AI_ENGINEER, {}),
    "AI Python developer": (AI_ENGINEER, {"computer programming": .9, "Python": .9, "Git": .8}),
    "AI data analyst": (AI_ENGINEER, {"SQL": .9, "statistics": .85, "Python": .65, "pandas": .8}),
    "AI mathematics learner": (AI_ENGINEER, {"linear algebra": .85, "statistics": .85, "calculus": .85}),
    "Full-Stack beginner": (FULL_STACK, {}),
    "Full-Stack frontend developer": (FULL_STACK, {"HTML": .9, "CSS": .9, "JavaScript": .9, "React": .85, "Git": .85}),
    "Full-Stack backend developer": (FULL_STACK, {"computer programming": .9, "Node.js": .85, "SQL": .9, "REST API": .85}),
    "Full-Stack experienced": (FULL_STACK, {"HTML": .9, "CSS": .9, "JavaScript": .9, "SQL": .9, "Docker": None}),
}


def diagnostics(resolver):
    cases = {}
    for name, (occupation, profile) in DIAGNOSTICS.items():
        skills = []
        for label, level in profile.items():
            resolved = resolver.resolve(label)
            if not resolved.can_carry_proficiency:
                raise ValueError(f"Diagnostic competency does not resolve exactly: {label}")
            skills.append({"label": label, "skill_id": resolved.skill_uri, "proficiency": level,
                           "source": "cv_mention" if level is None else "declared"})
        request = RecommendationRequest.model_validate({"learner": {
            "target": {"occupation_id": occupation}, "skills": skills,
        }})
        cases[name] = (request, None, set(), "unlabelled diagnostic")
    return cases


def ranking_metrics(ids, relevant):
    if relevant is None:
        return {}
    return {
        **{f"precision@{k}": precision_at_k(ids, relevant, k) for k in (3, 5, 10)},
        **{f"ndcg@{k}": ndcg_at_k(ids, relevant, k) for k in (5, 10)},
        "mrr": next((1 / rank for rank, uri in enumerate(ids, 1) if uri in relevant), 0),
    }


def measure(plan, request, relevant, engine, samples, rank_call, *, detailed):
    args, kwargs = rank_call
    graph, _, curriculum, study_prerequisites, study_blockers, _, learner, policy, _ = args
    occupation = request.learner.target.occupation_id
    numeric = {uri: competency.proficiency for uri, competency in learner.items()
               if competency.proficiency is not None and competency.evidence_source not in CONFIRMATION_SOURCES}
    known = {uri for uri, score in numeric.items() if score >= engine.prereq_satisfaction_threshold}
    conditional = known | {uri for uri, competency in learner.items()
                           if competency.evidence_source == "assumed_known_confirm"
                           and competency.proficiency >= engine.prereq_satisfaction_threshold}
    gaps = engine.gap_analyser.analyse_target(occupation, {})
    thresholds = {gap.skill_uri: gap.target_proficiency for gap in gaps}
    essential = {gap.skill_uri for gap in gaps if gap.relation_type == "essential"
                 and numeric.get(gap.skill_uri, -1) < gap.target_proficiency - 1e-4}
    path = [step["skill_id"] for step in plan["curriculum"]["learning_path"]]
    ranked = [step["skill_id"] for step in plan["next_steps"]]
    prerequisites = {uri: set() for uri in path}
    for edge in plan["prerequisite_edges"]:
        if edge["hard"] and (edge["group_id"] is None or edge["selected"]):
            prerequisites[edge["target_skill_id"]].add(edge["prerequisite_skill_id"])
    edges_checked = sum(len(items) for items in prerequisites.values())
    seen = set(conditional)
    violations = 0
    for uri in path:
        violations += len(prerequisites[uri] - seen)
        seen.add(uri)
    immediately_feasible = [uri for uri in ranked if study_prerequisites[uri] <= known]
    candidate_pool = {step.skill_id for step in eligible_study_options(curriculum, study_blockers, learner, policy)}
    full_ranking = [step.skill_id for step in rank_next_steps(*args, **kwargs, limit=len(candidate_pool))]
    assert ranked == full_ranking[:5]
    row = {
        "curriculum": ranking_metrics(path, relevant),
        "study_now": ranking_metrics(full_ranking, relevant),
        "essential_covered": len(essential.intersection(path)), "essential_total": len(essential),
        "hard_edges_checked": edges_checked, "hard_violations": violations,
        "immediately_feasible": len(immediately_feasible), "immediate_returned": len(ranked),
        "mastered_returned": sum(numeric.get(uri, -1) >= thresholds.get(uri, engine.prereq_satisfaction_threshold)
                                for uri in ranked),
        "candidate_pool": sorted(candidate_pool),
        "judged_relevant_ready": len(candidate_pool & relevant) if relevant is not None else None,
        "relevance_labels": len(relevant) if relevant is not None else None,
        "latency_ms": samples,
    }
    if detailed:
        def label(uri):
            return graph.skills[uri]["preferredLabel"]

        row.update({
            "evidence": [claim.model_dump() for claim in request.learner.skills],
            "missing_essential": sorted(map(label, essential)),
            "next_steps": [{"skill": item["label"], "reason": item["reason"],
                            "satisfied_prerequisites": sorted(map(label, study_prerequisites[item["skill_id"]] & known))}
                           for item in plan["next_steps"]],
            "roadmap_first_ten": list(map(label, path[:10])),
            "blocked": {label(uri): sorted(map(label, items - known))
                        for uri, items in study_prerequisites.items() if items - known},
            "confirm": plan["curriculum"]["meta"]["quick_checks"],
        })
    return row


def summary(rows):
    first = next(iter(rows.values()))
    output = {tier: {name: round(mean(row[tier][name] for row in rows.values()), 4) for name in first[tier]}
              for tier in ("curriculum", "study_now")}
    total_fields = ("essential_covered", "essential_total", "hard_edges_checked", "hard_violations",
                    "immediately_feasible", "immediate_returned", "mastered_returned")
    output.update({name: sum(row[name] for row in rows.values()) for name in total_fields})
    times = [time for row in rows.values() for time in row["latency_ms"]]
    output.update(p50_ms=percentile(times, .5), p95_ms=percentile(times, .95))
    return output


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("partition", choices=("regression", "development", "holdout", "diagnostics"))
    parser.add_argument("--policies", nargs="+", default=["serving-v1"])
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    results = {policy: {} for policy in args.policies}
    rank_call = None

    def capture(*rank_args, **rank_kwargs):
        nonlocal rank_call
        rank_call = (rank_args, rank_kwargs)
        return rank_next_steps(*rank_args, **rank_kwargs)

    with ExitStack() as stack:
        stack.enter_context(patch.object(path_engine, "rank_next_steps", capture))
        client = stack.enter_context(TestClient(create_app()))
        state = client.app.state
        cases = (diagnostics(state.resolver) if args.partition == "diagnostics"
                 else panel_cases(state.graph, args.partition))
        width = max(len(request.learner.skills) for request, _, _, _ in cases.values())
        if width > settings.max_skills_per_request:
            # Preserve every frozen claim in the replay without changing the service default.
            print(f"Frozen panel needs {width} claims. Increasing the limit only in this replay.", file=sys.stderr)
            stack.enter_context(patch.object(settings, "max_skills_per_request", width))
        engine = state.path_engine
        default_weights = getattr(engine, "study_ranking_weights", None)
        for case, (request, relevant, _, _) in cases.items():
            observed = {}
            samples = {policy: [] for policy in args.policies}
            for _ in range(4):
                for policy in args.policies:
                    engine.next_step_policy = policy.split(":")[0]
                    if default_weights is not None:
                        weights = default_weights
                        if ":" in policy:
                            weights = replace(weights, **{policy.split(":", 1)[1]: 0.0})
                        engine.study_ranking_weights = weights
                    start = perf_counter()
                    response = client.post("/v1/recommendation-plan", json=request.model_dump(mode="json"))
                    response.raise_for_status()
                    now = (perf_counter() - start) * 1000
                    plan = response.json()
                    if policy in observed:
                        assert plan["next_steps"] == observed[policy][0]["next_steps"], (case, policy)
                        samples[policy].append(now)
                    observed[policy] = plan, rank_call
            for policy, (plan, inputs) in observed.items():
                results[policy][case] = measure(plan, request, relevant, engine, samples[policy], inputs,
                                               detailed=args.partition == "diagnostics")
    reference = results.get("curriculum-ready-v2", results[args.policies[0]])
    output = {}
    for policy, rows in results.items():
        metrics = summary(rows)
        metrics["same_eligible_pool_as_reference"] = sum(row["candidate_pool"] == reference[case]["candidate_pool"]
                                                       for case, row in rows.items())
        output[policy] = {"summary": metrics, "cases": rows}
    if args.output:
        args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({policy: result["summary"] for policy, result in output.items()}, indent=2))


if __name__ == "__main__":
    main()
