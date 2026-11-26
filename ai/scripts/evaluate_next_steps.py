"""Replay authored personas or prepare and score a blinded independent panel."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from dataclasses import asdict, replace
from hashlib import sha256
from importlib.metadata import version
import json
from math import ceil
from pathlib import Path
import platform
from random import Random
from statistics import mean
from time import perf_counter

from fastapi.testclient import TestClient

from pathgraph_ai.api.schemas import RecommendationPlan, RecommendationRequest
from pathgraph_ai.api.service import create_app
from pathgraph_ai.benchmarks.metrics import ndcg_at_k, precision_at_k
from pathgraph_ai.benchmarks.personas import ALL_BENCHMARK_PERSONAS
from pathgraph_ai.benchmarks.runner import BenchmarkRunner
from pathgraph_ai.recommenders.next_steps import PROGRESSION_SIGNALS, RankingSignals
from pathgraph_ai.recommenders.resource_catalog import RESOURCES
from pathgraph_ai.settings import settings

AI_DIR = Path(__file__).resolve().parents[1]
SERVING = "serving-v1"
BASELINE = "alphabetical-v1"
CANDIDATE = "occupation-gap-v1"
TEXT_CANDIDATE = "occupation-text-gap-v1"
PROGRESSION = "progression-v1"
COEFFICIENTS = RankingSignals()
ABLATIONS = {
    f"without_{signal}": replace(COEFFICIENTS, **{signal: 0.0})
    for signal in ("text", "gap", "unlock")
}


def fingerprint(value: object) -> str:
    return sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def reported_proficiencies(request: RecommendationRequest) -> dict[str, float]:
    proficiencies: dict[str, float] = {}
    for claim in request.learner.skills:
        if claim.skill_id and claim.proficiency is not None:
            uri = claim.skill_id.strip()
            proficiencies[uri] = min(claim.proficiency, proficiencies.get(uri, 1.0))
    return proficiencies


def measure(plan, graph, request, relevant, labelled_essential, times, threshold, *, prefix=False):
    path = [item.skill_id for item in plan.curriculum.learning_path]
    ready = [step.skill_id for step in plan.next_steps]
    ranked = path[:5] if prefix else ready
    occupation = request.learner.target.occupation_id
    reported = reported_proficiencies(request)
    previous = {uri for uri, level in reported.items() if level >= threshold}
    ready_violations = sum(not graph.get_prerequisites(uri) <= previous for uri in ranked)
    violations = edges = 0
    for uri in path:
        edges_for_skill = graph.get_prerequisites(uri)
        edges += len(edges_for_skill)
        violations += len(edges_for_skill - previous)
        previous.add(uri)
    assert edges == plan.prerequisite_edges_checked
    essential = {
        req.skill_uri for req in graph.get_occupation_requirements(occupation)
        if req.relation_type == "essential"
        and reported.get(req.skill_uri, 0.0) < req.target_proficiency - 1e-4
    }
    return {
        "next_hit": int(bool(ranked and ranked[0] in relevant)),
        "precision_at_5": precision_at_k(ranked, relevant, 5),
        "ndcg_at_5": ndcg_at_k(ranked, relevant, 5),
        "essential_covered": len(essential.intersection(path)),
        "essential_total": len(essential),
        "authored_essential_covered": len(labelled_essential.intersection(path)),
        "authored_essential_total": len(labelled_essential),
        "ready_violations": ready_violations,
        "edges_checked": edges,
        "edge_violations": violations,
        "length": len(path),
        "next_resource": int(bool(ranked and ranked[0] in RESOURCES)),
        "top_resources": sum(uri in RESOURCES for uri in ranked),
        "top_count": len(ranked),
        "curriculum_resources": sum(uri in RESOURCES for uri in path),
        "ranking": [graph.skills[uri]["preferredLabel"] for uri in ranked],
        "latency_ms": times,
    }


def percentile(samples, p):
    return round(sorted(samples)[ceil(p * len(samples)) - 1], 4)


def summarise(rows):
    averages = ("next_hit", "precision_at_5", "ndcg_at_5", "length")
    totals = (
        "essential_covered", "essential_total", "authored_essential_covered", "authored_essential_total",
        "ready_violations", "edges_checked", "edge_violations",
        "next_resource", "top_resources", "top_count", "curriculum_resources",
    )
    samples = [sample for row in rows for sample in row["latency_ms"]]
    return {
        **{name: round(mean(row[name] for row in rows), 4) for name in averages},
        **{name: sum(row[name] for row in rows) for name in totals},
        "p50_ms": percentile(samples, 0.50),
        "p95_ms": percentile(samples, 0.95),
    }


def load_cases(path):
    if path is None:
        return {
            persona.persona_id: (BenchmarkRunner.request_for_persona(persona),
                                set(persona.expert_relevant_target_skills),
                                set(persona.expected_missing_essential))
            for persona in ALL_BENCHMARK_PERSONAS
        }
    inputs = json.loads(path.read_bytes())
    if not isinstance(inputs, dict) or not inputs:
        raise ValueError("Expected a non-empty mapping of anonymised case IDs to recommendation requests.")
    cases = {case: (RecommendationRequest.model_validate(payload), set(), set()) for case, payload in inputs.items()}
    def signature(request):
        return (
            request.learner.target.occupation_id,
            tuple(sorted(reported_proficiencies(request).items())),
        )
    authored = {signature(BenchmarkRunner.request_for_persona(persona)) for persona in ALL_BENCHMARK_PERSONAS}
    signatures = {signature(request) for request, _, _ in cases.values()}
    if len(signatures) != len(cases) or signatures & authored:
        raise ValueError("Independent cases must have distinct learner profiles and exclude the authored personas.")
    return cases


def blind_packet(cases, graph, engine, configuration):
    packet = {"version": "blinded-next-step-v1", "configuration": fingerprint(configuration),
              "reviewer": "", "independent": False, "cases": {}}
    for case, (request, _, _) in cases.items():
        # Keep packets free of free-text claims, CVs, and personal identifiers.
        for claim in request.learner.skills:
            if claim.skill_id not in graph.skills or claim.label != graph.skills[claim.skill_id]["preferredLabel"]:
                raise ValueError(f"{case}: use canonical skill IDs and ESCO labels for blind review.")
        plan = engine.recommend_plan(request)
        eligible = sorted(
            (step for step in plan.curriculum.learning_path if step.skill_id not in plan.blocked_by),
            key=lambda step: step.skill_id,
        )
        Random(case).shuffle(eligible)
        packet["cases"][case] = {
            "request": request.model_dump(mode="json"),
            "role": graph.occupations[request.learner.target.occupation_id]["preferredLabel"],
            "skills": {
                step.skill_id: {"label": step.label, "relevant": None} for step in eligible
            },
        }
    return packet


def review_labels(packet, expected, cases):
    if packet.get("independent") is not True or not str(packet.get("reviewer", "")).strip():
        raise ValueError("Require identification and independence attestation from the blinded reviewer.")
    if packet.get("version") != expected["version"] or packet.get("configuration") != expected["configuration"]:
        raise ValueError("The version or frozen evaluation configuration changed after review.")
    if set(packet["cases"]) != set(cases):
        raise ValueError("The reviewed cases must match the frozen cases.")
    for case, (request, _, _) in cases.items():
        reviewed = packet["cases"][case]
        original = expected["cases"][case]
        scores = reviewed["skills"]
        if reviewed["request"] != original["request"] or set(scores) != set(original["skills"]):
            raise ValueError(f"{case}: request or eligible skill set changed after review.")
        if any(type(entry["relevant"]) is not bool for entry in scores.values()):
            raise ValueError(f"{case}: supply a binary judgement for every eligible skill.")
        if any(entry["label"] != original["skills"][uri]["label"] for uri, entry in scores.items()):
            raise ValueError(f"{case}: canonical skill labels changed after review.")
        cases[case] = (request, {uri for uri, entry in scores.items() if entry["relevant"]}, set())


def promotion(results, roles, policy):
    grouped = defaultdict(list)
    for case, role in roles.items():
        grouped[role].append(case)
    sufficient = len(grouped) >= 5 and all(len(cases) >= 5 for cases in grouped.values())
    candidate = results[policy]
    comparisons = {}
    references = (SERVING, BASELINE, "gap-only") if policy == PROGRESSION else (SERVING, BASELINE)
    for reference in references:
        comparator = results[reference]
        rng = Random(3103)
        differences = {
            case: candidate[case]["ndcg_at_5"] - comparator[case]["ndcg_at_5"] for case in roles
        }
        # Resample paired cases within each occupation, with equal occupation weights.
        draws = [
            mean(mean(differences[rng.choice(cases)] for _ in cases) for cases in grouped.values())
            for _ in range(2000)
        ]
        role_gains = [mean(differences[case] for case in cases) for cases in grouped.values()]
        gains = {
            name: mean(mean(candidate[case][name] - comparator[case][name] for case in cases)
                       for cases in grouped.values())
            for name in ("precision_at_5", "next_hit")
        }
        n = round(mean(role_gains), 8)
        lower = percentile(draws, 0.025)
        comparisons[reference] = {
            "ndcg_gain": n, "paired_95pct_lower": lower, "worst_role_gain": round(min(role_gains), 8),
            **gains,
            "pass": n >= 0.10 and lower > 0 and min(role_gains) >= -0.10 and min(gains.values()) >= 0,
        }
    overall = summarise(list(candidate.values()))
    serving_p95 = summarise(list(results[SERVING].values()))["p95_ms"]
    gates = {
        "panel_size": sufficient,
        "ranking": all(comparison["pass"] for comparison in comparisons.values()),
        "essential_coverage": overall["essential_covered"] == overall["essential_total"],
        "prerequisites": not (overall["edge_violations"] or overall["ready_violations"])
        and all(sum(candidate[case]["edges_checked"] for case in cases) > 0 for cases in grouped.values()),
        "latency": overall["p95_ms"] <= max(serving_p95 * 1.25, serving_p95 + 5),
    }
    return {"pass": all(gates.values()), "gates": gates, "comparisons": comparisons}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cases", type=Path, help="Anonymised independent learner requests keyed by case ID")
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--prepare-blind", action="store_true")
    modes.add_argument("--review", type=Path, help="Completed blind review packet")
    parser.add_argument("--inferred", action="store_true", help="Stress test with the existing inferred graph")
    parser.add_argument("--candidate", choices=(CANDIDATE, TEXT_CANDIDATE, PROGRESSION), default=CANDIDATE,
                        help="Pre-register one policy for promotion before blinded review")
    parser.add_argument("--repeats", type=int, default=20)
    args = parser.parse_args()
    if args.repeats < 1 or bool(args.prepare_blind or args.review) != bool(args.cases):
        parser.error("Use positive repeats and pass --cases together with --prepare-blind or --review.")
    if args.inferred and args.cases:
        parser.error("Prepare and score promotion cases only on the reviewed-only graph.")

    cases = load_cases(args.cases)
    settings.include_inferred_prerequisites = args.inferred
    roles = {case: request.learner.target.occupation_id for case, (request, _, _) in cases.items()}
    app = create_app()
    with TestClient(app) as client:
        graph, engine = app.state.graph, app.state.path_engine
        configuration = {
            "protocol": "next-steps-v2",
            "promotion_candidate": args.candidate,
            "promotion_coefficients": asdict(PROGRESSION_SIGNALS if args.candidate == PROGRESSION else COEFFICIENTS),
            "esco_version": settings.esco_version, "graph_version": settings.graph_version,
            "inferred": args.inferred, "graph_sha256": graph.input_sha256,
            "max_optional_skills": engine.max_optional_skills, "essential_first": engine.essential_first,
            "prerequisite_threshold": engine.prereq_satisfaction_threshold,
            "settings": {name: getattr(settings, name) for name in (
                "essential_target_proficiency", "optional_target_proficiency", "essential_requirement_weight",
                "optional_requirement_weight", "assumed_evidence_confidence", "self_reported_evidence_confidence",
            )},
            "cases_sha256": fingerprint({case: request.model_dump(mode="json") for case, (request, _, _) in cases.items()}),
            "code_sha256": {
                path: sha256((AI_DIR / path).read_bytes()).hexdigest()
                for path in (
                    "scripts/evaluate_next_steps.py", "src/pathgraph_ai/benchmarks/metrics.py",
                    "src/pathgraph_ai/domain/competency_graph.py", "src/pathgraph_ai/recommenders/gap_analyser.py",
                    "src/pathgraph_ai/recommenders/path_engine.py", "src/pathgraph_ai/recommenders/next_steps.py",
                    "src/pathgraph_ai/recommenders/resource_catalog.py", "src/pathgraph_ai/api/routes/recommendations.py",
                )
            },
        }
        if args.cases:
            packet = blind_packet(cases, graph, engine, configuration)
        if args.prepare_blind:
            result = packet
        else:
            if args.review:
                review_labels(json.loads(args.review.read_bytes()), packet, cases)
            else:
                configuration["authored_labels_sha256"] = fingerprint({
                    case: [sorted(relevant), sorted(essentials)] for case, (_, relevant, essentials) in cases.items()
                })
            results = defaultdict(dict)
            variants = {policy: COEFFICIENTS for policy in (SERVING, BASELINE, CANDIDATE, TEXT_CANDIDATE)}
            if args.candidate == PROGRESSION:
                variants.update({PROGRESSION: PROGRESSION_SIGNALS, "gap-only": COEFFICIENTS})
            variants.update(ABLATIONS)
            for case, (request, relevant, essentials) in cases.items():
                payload = request.model_dump(mode="json")
                responses = {}
                times = defaultdict(list)
                for repetition in range(-1, args.repeats):
                    order = list(variants)
                    Random(repetition).shuffle(order)
                    for variant in order:
                        engine.next_step_policy = CANDIDATE if variant in ABLATIONS else variant
                        engine.ranking_signals = variants[variant]
                        started = perf_counter()
                        response = client.post("/v1/recommendation-plan", json=payload)
                        elapsed = (perf_counter() - started) * 1000
                        response.raise_for_status()
                        plan = RecommendationPlan.model_validate(response.json())
                        if variant in responses:
                            assert plan.model_dump(exclude={"curriculum": {"meta"}}) == responses[variant].model_dump(
                                exclude={"curriculum": {"meta"}}
                            )
                        responses[variant] = plan
                        if repetition >= 0:
                            times[variant].append(elapsed)
                for variant, plan in responses.items():
                    results[variant][case] = measure(
                        plan, graph, request, relevant, essentials, times[variant], engine.prereq_satisfaction_threshold,
                    )
                if not args.review:
                    results["curriculum_prefix"][case] = measure(
                        responses[SERVING], graph, request, relevant, essentials, times[SERVING],
                        engine.prereq_satisfaction_threshold, prefix=True,
                    )
            result = {
                "configuration": configuration, "platform": platform.platform(), "python": platform.python_version(),
                "packages": {name: version(name) for name in ("fastapi", "gradio", "networkx", "pydantic", "httpx")},
                "repeats": args.repeats, "cases_per_occupation": Counter(roles.values()), "results": results,
                "overall": {name: summarise(list(rows.values())) for name, rows in results.items()},
                "promotion": promotion(results, roles, args.candidate) if args.review else {
                    "pass": False, "reason": "Authored regression labels",
                },
            }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    if "overall" in result:
        print(json.dumps(result["overall"], indent=2))


if __name__ == "__main__":
    main()
