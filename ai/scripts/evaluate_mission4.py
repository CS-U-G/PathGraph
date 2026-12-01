"""Replay the frozen synthetic or authored regression panel through FastAPI."""

from __future__ import annotations

import argparse
import json
from collections import defaultdict
from dataclasses import asdict, replace
from hashlib import sha256
from itertools import combinations
from pathlib import Path
from random import Random
from statistics import mean
from time import perf_counter

import numpy as np
from fastapi.testclient import TestClient

from scripts.evaluate_next_steps import AI_DIR, load_cases, measure, percentile, reported_proficiencies
from pathgraph_ai.api.schemas import RecommendationPlan, RecommendationRequest
from pathgraph_ai.api.service import create_app
from pathgraph_ai.benchmarks.metrics import ndcg_at_k, precision_at_k, recall_at_k
from pathgraph_ai.domain.validation import GraphValidator
from pathgraph_ai.recommenders.next_steps import PROGRESSION_SIGNALS, RankingSignals, content_terms
from pathgraph_ai.settings import settings

PANEL = AI_DIR / "reports" / "mission-4-panel.json"
CANDIDATE = "progression-v1"
SEMANTIC = "minilm-only"
BASELINES = ("serving-v1", "alphabetical-v1", "gap-only", SEMANTIC, "occupation-text-gap-v1")


def panel_cases(graph, partition):
    if partition == "regression":
        return {
            key: (request, relevant, essentials, "authored")
            for key, (request, relevant, essentials) in load_cases(None).items()
        }
    panel = json.loads(PANEL.read_bytes())
    occupations = {value["preferredLabel"]: uri for uri, value in graph.occupations.items()}
    cases = {}
    for role, labels in panel["partitions"][partition].items():
        occupation = occupations[role]
        required = {
            graph.skills[req.skill_uri]["preferredLabel"]: req.skill_uri
            for req in graph.get_occupation_requirements(occupation) if req.relation_type == "essential"
        }
        focus = [required[label] for label in labels]
        for profile, config in panel["profiles"].items():
            skills = []
            for uri, evidence in zip(focus, config["levels"]):
                for value in evidence if isinstance(evidence, list) else [evidence]:
                    skills.append({"skill_id": uri, "label": graph.skills[uri]["preferredLabel"], "proficiency": value})
            if config["mask_non_focus_essentials"]:
                skills.extend(
                    {"skill_id": uri, "label": label, "proficiency": 0.85}
                    for label, uri in sorted(required.items()) if uri not in focus
                )
            if profile == "incomplete":
                skills.append({"label": "qxv_unknown_course_credential_373"})
            request = RecommendationRequest.model_validate(
                {"learner": {"target": {"occupation_id": occupation}, "skills": skills}}
            )
            known = reported_proficiencies(request)
            relevant = {uri for uri in focus if known.get(uri, 0.0) < 0.75}
            case = f"{role}/{profile}"
            cases[case] = (request, relevant, set(), profile)
    return cases


def read_embeddings(path):
    with np.load(path, allow_pickle=False) as data:
        vectors = data["embeddings"]
        uris = data["uris"].tolist()
        metadata = json.loads(data["metadata"].item())
    if len(uris) != len(vectors) or len(set(uris)) != len(uris) or not np.isfinite(vectors).all():
        raise ValueError(f"Invalid vectors in {path}")
    norms = np.linalg.norm(vectors, axis=1)
    if np.any(norms == 0):
        raise ValueError(f"Zero-norm vector in {path}")
    return metadata["model_name"], dict(zip(uris, vectors / norms[:, None], strict=True))


def semantic_rank(plan, occupation_vector, skills):
    eligible = [
        step.skill_id for step in plan.curriculum.learning_path
        if step.skill_id not in plan.blocked_by
    ]
    return sorted(eligible, key=lambda uri: (-float(skills[uri] @ occupation_vector), uri))[:5]


def ranking_metrics(ranked, relevant, graph):
    tokens = [content_terms(graph.skills[uri]["preferredLabel"]) for uri in ranked]
    overlap = [len(a & b) / max(1, len(a | b)) for a, b in combinations(tokens, 2)]
    return {
        "precision_at_5": precision_at_k(ranked, relevant, 5),
        "recall_at_5": recall_at_k(ranked, relevant, 5),
        "ndcg_at_5": ndcg_at_k(ranked, relevant, 5),
        "mrr_at_5": next((1 / position for position, uri in enumerate(ranked, 1) if uri in relevant), 0),
        "lexical_overlap": mean(overlap) if overlap else None,
        "next_hit": int(bool(ranked and ranked[0] in relevant)),
        "ranking": [graph.skills[uri]["preferredLabel"] for uri in ranked],
    }


def aggregate(rows):
    names = ("precision_at_5", "recall_at_5", "ndcg_at_5", "mrr_at_5", "next_hit", "lexical_overlap")
    averages = {}
    for name in names:
        samples = [row[name] for row in rows if row[name] is not None]
        averages[name] = round(mean(samples), 4) if samples else None
    times = [sample for row in rows for sample in row["latency_ms"]]
    checks = sum(row["edges_checked"] for row in rows)
    violations = sum(row["edge_violations"] for row in rows)
    return {
        **averages,
        "cases": len(rows),
        "zero_hit_cases": sum(row["precision_at_5"] == 0 for row in rows),
        "essential_covered": sum(row["essential_covered"] for row in rows),
        "essential_total": sum(row["essential_total"] for row in rows),
        "edges_checked": checks,
        "edge_violations": violations,
        "edge_violation_rate": violations / checks if checks else None,
        "ready_steps": sum(row["top_count"] for row in rows),
        "ready_violations": sum(row["ready_violations"] for row in rows),
        "p50_ms": percentile(times, 0.50),
        "p95_ms": percentile(times, 0.95),
    }


def assess(client, cases, variants, repeats):
    graph = client.app.state.graph
    engine = client.app.state.path_engine
    skill_model, skill_vectors = read_embeddings(settings.skills_embeddings_path)
    occupation_model, occupation_vectors = read_embeddings(settings.occupations_embeddings_path)
    if skill_model != occupation_model:
        raise ValueError("Skill and occupation vectors come from different models")
    results = defaultdict(dict)
    for case, (request, relevant, essentials, group) in cases.items():
        occupation = request.learner.target.occupation_id
        payload = request.model_dump(mode="json")
        times = defaultdict(list)
        observed = {}
        for repeat in range(-1, repeats):
            order = list(variants)
            Random(repeat).shuffle(order)
            for variant in order:
                engine.next_step_policy = (
                    CANDIDATE if variant.startswith(("progression-", "without-"))
                    else "serving-v1" if variant == SEMANTIC else variant
                )
                engine.ranking_signals = variants[variant]
                started = perf_counter()
                response = client.post("/v1/recommendation-plan", json=payload)
                response.raise_for_status()
                plan = RecommendationPlan.model_validate(response.json())
                ranked = (
                    semantic_rank(plan, occupation_vectors[occupation], skill_vectors)
                    if variant == SEMANTIC else [item.skill_id for item in plan.next_steps]
                )
                elapsed = (perf_counter() - started) * 1000
                if repeat >= 0:
                    times[variant].append(elapsed)
                previous = observed.get(variant)
                if previous and previous[1] != ranked:
                    raise ValueError(f"Unstable ranking for {case} / {variant}")
                observed[variant] = plan, ranked
        for variant, (plan, ranked) in observed.items():
            row = measure(plan, graph, request, relevant, essentials, times[variant], engine.prereq_satisfaction_threshold)
            known = reported_proficiencies(request)
            mastered = {uri for uri, level in known.items() if level >= engine.prereq_satisfaction_threshold}
            scheduled = {item.skill_id for item in plan.curriculum.learning_path}
            results[variant][case] = {
                **row,
                **ranking_metrics(ranked, relevant, graph),
                "group": group,
                "occupation": graph.occupations[occupation]["preferredLabel"],
                "top_count": len(ranked),
                "ready_violations": sum(not graph.get_prerequisites(uri) <= mastered for uri in ranked),
                "relevant_count": len(relevant),
                "eligible_relevant": len(relevant & (scheduled - plan.blocked_by.keys())),
                "unresolved": len(plan.curriculum.meta.unresolved_skills),
                "distinct_edges": sorted(
                    (start, end) for end in scheduled for start in graph.get_prerequisites(end)
                ),
            }
    return results


def paired_interval(candidate, baseline):
    by_role = defaultdict(list)
    for case, row in candidate.items():
        by_role[row["occupation"]].append(row["ndcg_at_5"] - baseline[case]["ndcg_at_5"])
    rng = Random(4004)
    differences = list(by_role.values())
    draws = [
        mean(mean(rng.choices(group, k=len(group))) for group in rng.choices(differences, k=len(differences)))
        for _ in range(2000)
    ]
    return [percentile(draws, 0.025), percentile(draws, 0.975)]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("partition", choices=("regression", "development", "holdout"))
    parser.add_argument("--output", required=True, type=Path)
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--historical-graph", action="store_true")
    parser.add_argument("--inferred", action="store_true")
    parser.add_argument("--hybrid", action="store_true", help="Compare the research-bridge hybrid policies.")
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    settings.include_curriculum_prerequisites = not args.historical_graph
    settings.include_inferred_prerequisites = args.inferred
    signals = RankingSignals()
    variants = {name: signals for name in (*BASELINES, CANDIDATE)}
    variants[CANDIDATE] = PROGRESSION_SIGNALS
    if args.hybrid:
        variants.update({
            name: signals for name in ("hybrid-rrf-v1", "hybrid-lexical-only", "hybrid-semantic-only", "hybrid-without-readiness")
        })
    elif args.partition == "development":
        variants.update({
            f"without-{field}": replace(PROGRESSION_SIGNALS, **{field: 0.0})
            for field in ("text", "progression", "unlock", "diversity")
        })
        variants["progression-initial"] = signals
        variants["progression-more-gap"] = replace(signals, gap=0.30)

    with TestClient(create_app()) as client:
        graph = client.app.state.graph
        cases = panel_cases(graph, args.partition)
        results = assess(client, cases, variants, args.repeats)
        validation = GraphValidator(graph).run_all()
    path = Path(__file__)
    output = {
        "partition": args.partition,
        "repeats": args.repeats,
        "coefficients": {name: asdict(signals) for name, signals in variants.items()},
        "hashes": {
            **graph.input_sha256,
            **{file.name: sha256(file.read_bytes()).hexdigest() for file in (
                PANEL, path, AI_DIR / "src/pathgraph_ai/recommenders/next_steps.py",
                AI_DIR / "src/pathgraph_ai/recommenders/hybrid_rank.py",
                settings.skills_embeddings_path, settings.occupations_embeddings_path,
            )},
        },
        "graph": {
            "strict": graph.prerequisite_graph.number_of_edges(),
            "advisory": graph.advisory_prerequisites.number_of_edges(),
            "inferred": args.inferred,
            "occupations": len(graph.occupations),
            "skills": len(graph.skills),
            "requirement_edges": graph.requirement_graph.number_of_edges(),
            "taxonomy_edges": graph.taxonomy_graph.number_of_edges(),
            "association_edges": graph.association_graph.number_of_edges(),
            "isolated_in_prerequisites": len(graph.unknown_prerequisite_skills),
            "checks": {
                key: {"passed": check.passed, "violations": check.violations_count}
                for key, check in validation.checks.items()
            },
        },
        "overall": {variant: aggregate(list(rows.values())) for variant, rows in results.items()},
        "by_group": {
            variant: {
                group: aggregate([row for row in rows.values() if row["group"] == group])
                for group in sorted({row["group"] for row in rows.values()})
            }
            for variant, rows in results.items()
        },
        "paired_bootstrap_candidate_vs_serving_ndcg_at_5": paired_interval(results[CANDIDATE], results["serving-v1"]),
        "cases": results,
    }
    if args.hybrid:
        output["hybrid_vs_progression_ndcg_95pct_interval"] = paired_interval(results["hybrid-rrf-v1"], results[CANDIDATE])
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    for variant, summary in output["overall"].items():
        print(variant, summary["precision_at_5"], summary["ndcg_at_5"], summary["zero_hit_cases"])


if __name__ == "__main__":
    main()
