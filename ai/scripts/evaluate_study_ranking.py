"""Replay the live API against frozen cases and separate unlabelled career diagnostics."""

from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import sys
from contextlib import ExitStack
from dataclasses import replace
from itertools import combinations
from math import log2
from pathlib import Path
from statistics import mean
from time import perf_counter
from unittest.mock import patch

from fastapi.testclient import TestClient
import numpy as np

from scripts.evaluate_mission4 import panel_cases
from scripts.evaluate_next_steps import percentile
from pathgraph_ai.api.schemas import RecommendationRequest
from pathgraph_ai.api.service import create_app
from pathgraph_ai.benchmarks.metrics import ndcg_at_k, precision_at_k
from pathgraph_ai.domain.computing import AI_ENGINEER, FULL_STACK, SPECIALIZATIONS
from pathgraph_ai.recommenders import path_engine
from pathgraph_ai.recommenders.next_steps import CONFIRMATION_SOURCES, content_terms, eligible_study_options, rank_next_steps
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

THREE_TRACK_PANEL = Path(__file__).resolve().parents[1] / "tests" / "fixtures" / "three_track_relevance.tsv"
THREE_TRACK_PARTITIONS = ("three-track-development", "three-track-validation", "three-track-frozen")


def three_track_cases(resolver, partition, panel=THREE_TRACK_PANEL):
    """Resolve the authored labels once and reject overlapping learner profiles across splits."""
    data = panel.read_bytes()
    tracks = {track: (uri, label) for uri, (label, _, track) in SPECIALIZATIONS.items()}
    cases, profiles = {}, []
    similarity = []

    def ids(value):
        result = set()
        for label in filter(None, value.split("|")):
            match = resolver.resolve(label, allow_fuzzy=False)
            if not match.can_carry_proficiency or match.skill_uri in result:
                raise ValueError(f"Unresolved or repeated panel skill: {label}")
            result.add(match.skill_uri)
        return result

    for row in csv.DictReader(io.StringIO(data.decode("utf-8")), delimiter="\t"):
        occupation, title = tracks[row["track"]]
        split = row["partition"]
        confirmed, uncertain = map(ids, (row["confirmed"], row["unconfirmed"]))
        evidence = frozenset((source, uri) for source, uris in (("declared", confirmed), ("cv_mention", uncertain))
                             for uri in uris)
        for prior_role, prior_split, prior_evidence in profiles:
            if occupation == prior_role and split != prior_split:
                overlap = len(evidence & prior_evidence) / max(1, len(evidence | prior_evidence))
                if evidence == prior_evidence or overlap >= 0.85:
                    raise ValueError(f"Cross-partition overlap around {title}/{row['id']}")
                similarity.append(overlap)
        profiles.append((occupation, split, evidence))
        if split != partition.removeprefix("three-track-"):
            continue
        preferred, acceptable, inappropriate = map(ids, (row["preferred"], row["acceptable"], row["inappropriate"]))
        if not preferred or preferred & acceptable or (preferred | acceptable) & (inappropriate | confirmed):
            raise ValueError(f"Inconsistent relevance labels: {title}/{row['id']}")
        claims = [{"skill_id": uri, "label": resolver.skills[uri]["preferredLabel"], "source": source,
                   "proficiency": 0.9 if source == "declared" else None} for source, uri in sorted(evidence)]
        request = RecommendationRequest.model_validate({"learner": {
            "target": {"occupation_id": occupation}, "skills": claims,
        }})
        name = f"{title}/{row['stage']}/{row['id']}"
        if name in cases:
            raise ValueError(f"Duplicate learner case: {name}")
        cases[name] = (request, {**dict.fromkeys(preferred, 2), **dict.fromkeys(acceptable, 1)}, inappropriate, row["stage"])
    return cases, {"annotation": "provisional, machine-authored", "sha256": hashlib.sha256(data).hexdigest(),
                   "fixture": panel.name, "total_cases": len(profiles), "partition_cases": len(cases),
                   "max_cross_partition_evidence_jaccard": round(max(similarity, default=0), 4)}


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


def ranking_metrics(ids, relevant, cutoffs=(3, 5, 10)):
    if relevant is None:
        return {}
    def discounted_gain(grades):
        return sum((2 ** grade - 1) / log2(position + 2) for position, grade in enumerate(grades))

    def ndcg(k):
        if isinstance(relevant, dict):
            ideal = discounted_gain(sorted(relevant.values(), reverse=True)[:k])
            return discounted_gain(relevant.get(uri, 0) for uri in ids[:k]) / ideal if ideal else 0.0
        return ndcg_at_k(ids, relevant, k)

    return {
        **{f"precision@{k}": precision_at_k(ids, set(relevant), k) for k in cutoffs},
        **{f"ndcg@{k}": ndcg(k) for k in cutoffs},
        "mrr": next((1 / rank for rank, uri in enumerate(ids, 1) if uri in relevant), 0),
    }


def measure(plan, request, relevant, engine, samples, rank_call, *, detailed, inappropriate=None):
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
    candidate_pool = {step.skill_id for step in eligible_study_options(
        curriculum, study_blockers, learner, policy,
        pending_confirmation=kwargs.get("pending_confirmation", frozenset()),
    )}
    score_trace = {} if detailed else None
    full_ranking = [step.skill_id for step in rank_next_steps(*args, **kwargs, limit=len(candidate_pool),
                                                             score_trace=score_trace)]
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
        "judged_relevant_ready": len(candidate_pool & set(relevant)) if relevant is not None else None,
        "relevance_labels": len(relevant) if relevant is not None else None,
        "latency_ms": samples,
    }
    if inappropriate is not None:
        row["study_now"]["inappropriate@5"] = len(set(ranked) & inappropriate) / max(1, len(ranked))
        terms = [content_terms(graph.skills[uri]["preferredLabel"]) for uri in ranked]
        pairs = list(combinations(terms, 2))
        row["study_now"]["lexical_redundancy@5"] = sum(len(a & b) / max(1, len(a | b)) >= 0.5
                                                      for a, b in pairs) / max(1, len(pairs))
        ideal_eligible = sorted(candidate_pool & relevant.keys(), key=lambda uri: (-relevant[uri], uri))
        row["study_now"]["eligibility_ceiling_ndcg@5"] = ranking_metrics(ideal_eligible, relevant)["ndcg@5"]
    if detailed:
        def label(uri):
            return graph.skills[uri]["preferredLabel"]

        row.update({
            "evidence": [claim.model_dump() for claim in request.learner.skills],
            "missing_essential": sorted(map(label, essential)),
            "next_steps": [{"skill_id": item["skill_id"], "skill": item["label"], "reason": item["reason"],
                            "satisfied_prerequisites": sorted(map(label, study_prerequisites[item["skill_id"]] & known))}
                           for item in plan["next_steps"]],
            "roadmap_first_ten": list(map(label, path[:10])),
            "roadmap": [{key: step[key] for key in ("skill_id", "label", "stage", "why_now", "evidence_label")}
                        for step in plan["curriculum"]["learning_path"]],
            "prerequisite_decisions": plan["prerequisite_edges"],
            "blocked": {label(uri): sorted(map(label, items - known))
                        for uri, items in study_prerequisites.items() if items - known},
            "confirm": plan["curriculum"]["meta"]["quick_checks"],
            "ranked_skill_ids": full_ranking,
            "ranked_top_ten": [label(uri) for uri in full_ranking[:10]],
            "judged_candidates": [{"skill": label(uri), "grade": grade, "eligible": uri in candidate_pool,
                                    "rank": full_ranking.index(uri) + 1 if uri in candidate_pool else None,
                                    "score": score_trace.get(uri)} for uri, grade in sorted((relevant or {}).items())],
            "top_five_scores": {label(uri): score_trace[uri] for uri in ranked if uri in score_trace},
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


def paired_comparison(rows, reference):
    deltas = np.asarray([rows[case]["study_now"]["ndcg@5"] - reference[case]["study_now"]["ndcg@5"]
                         for case in sorted(rows)])
    rng = np.random.default_rng(13)
    draws = rng.choice(deltas, size=(2000, len(deltas)), replace=True).mean(axis=1)
    unchanged = int((np.abs(deltas) < 1e-9).sum())
    return {"delta_ndcg@5": round(float(deltas.mean()), 4),
            "descriptive_ci95": np.quantile(draws, [0.025, 0.975]).round(4).tolist(),
            "improved": int((deltas > 1e-9).sum()), "tied": unchanged,
            "worse": int((deltas < -1e-9).sum())}


def write_review_panel(output_path, results):
    """Expose comparable, deduplicated suggestions with the judgments and policy orders withheld."""
    first = next(iter(results.values()))
    fields = ("case_id", "career", "learner_skill_claims", "candidate_skill_id", "candidate_skill",
              "confirmed_prerequisites", "relevance_0_to_2", "would_defer", "reviewer_notes")
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", encoding="utf-8-sig", newline="") as destination:
        writer = csv.DictWriter(destination, fieldnames=fields)
        writer.writeheader()
        for case, baseline in sorted(first.items()):
            case_id = hashlib.sha256(case.encode("utf-8")).hexdigest()[:12]
            claims = [f"{claim['label']} ({claim['proficiency']:.2f} self-reported)"
                      if claim["proficiency"] is not None else f"{claim['label']} (unconfirmed)"
                      for claim in baseline["evidence"]]
            candidates = {step["skill_id"]: step for policy in results.values() for step in policy[case]["next_steps"]}
            order = sorted(candidates, key=lambda uri: hashlib.sha256(f"{case_id}\0{uri}".encode("utf-8")).digest())
            for uri in order:
                step = candidates[uri]
                writer.writerow({"case_id": case_id, "career": case.split("/", 1)[0],
                                 "learner_skill_claims": " | ".join(claims), "candidate_skill_id": uri,
                                 "candidate_skill": step["skill"],
                                 "confirmed_prerequisites": " | ".join(step["satisfied_prerequisites"])})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("partition", choices=("regression", "development", "holdout", "diagnostics", *THREE_TRACK_PARTITIONS))
    parser.add_argument("--policies", nargs="+", default=["serving-v1"])
    parser.add_argument("--output", type=Path)
    parser.add_argument("--panel", type=Path, default=THREE_TRACK_PANEL)
    parser.add_argument("--repeats", type=int, default=4)
    parser.add_argument("--review-output", type=Path, help="Write a three-career review CSV with judgments blank.")
    args = parser.parse_args()
    if args.repeats < 2:
        parser.error("--repeats must be at least two to compare deterministic responses")
    if args.review_output and args.partition not in THREE_TRACK_PARTITIONS:
        parser.error("--review-output requires a three-track partition")
    if args.review_output and args.output and args.review_output.resolve() == args.output.resolve():
        parser.error("The machine-scored output and review CSV require distinct paths")
    results = {policy: {} for policy in args.policies}
    rank_call = None
    panel_metadata = None

    def capture(*rank_args, **rank_kwargs):
        nonlocal rank_call
        rank_call = (rank_args, rank_kwargs)
        return rank_next_steps(*rank_args, **rank_kwargs)

    with ExitStack() as stack:
        stack.enter_context(patch.object(path_engine, "rank_next_steps", capture))
        client = stack.enter_context(TestClient(create_app()))
        state = client.app.state
        if args.partition in THREE_TRACK_PARTITIONS:
            cases, panel_metadata = three_track_cases(state.resolver, args.partition, args.panel)
        else:
            cases = (diagnostics(state.resolver) if args.partition == "diagnostics"
                     else panel_cases(state.graph, args.partition))
        width = max(len(request.learner.skills) for request, _, _, _ in cases.values())
        if width > settings.max_skills_per_request:
            # Preserve every frozen claim in the replay without changing the service default.
            print(f"Frozen panel needs {width} claims. Increasing the limit only in this replay.", file=sys.stderr)
            stack.enter_context(patch.object(settings, "max_skills_per_request", width))
        engine = state.path_engine
        # This replay still includes the archived Full-Stack diagnostic profiles.
        if args.partition == "diagnostics":
            stack.enter_context(patch.object(engine, "allow_retired", True))
        default_weights = getattr(engine, "study_ranking_weights", None)
        for case, (request, relevant, labels, _) in cases.items():
            observed = {}
            samples = {policy: [] for policy in args.policies}
            for _ in range(args.repeats):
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
                                               detailed=args.partition == "diagnostics" or panel_metadata is not None,
                                               inappropriate=labels if panel_metadata is not None else None)
    reference = results.get("curriculum-ready-v2", results[args.policies[0]])
    output = {}
    for policy, rows in results.items():
        metrics = summary(rows)
        metrics["same_eligible_pool_as_reference"] = sum(row["candidate_pool"] == reference[case]["candidate_pool"]
                                                       for case, row in rows.items())
        if panel_metadata is not None:
            metrics["panel"] = panel_metadata
            metrics["paired_vs_reference"] = paired_comparison(rows, reference)
            for index, axis in enumerate(("by_career", "by_stage")):
                groups = {case.split("/")[index] for case in rows}
                metrics[axis] = {group: summary({case: row for case, row in rows.items()
                                                 if case.split("/")[index] == group})["study_now"]
                                 for group in sorted(groups)}
        output[policy] = {"summary": metrics, "cases": rows}
    if args.output:
        args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    if args.review_output:
        write_review_panel(args.review_output, results)
    print(json.dumps({policy: result["summary"] for policy, result in output.items()}, indent=2))


if __name__ == "__main__":
    main()
