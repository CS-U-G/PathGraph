"""Measure safety, coverage and personalization on machine-authored profiles."""

from collections import Counter
from itertools import product
import json
from time import perf_counter

from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import AI_ENGINEER, MOBILE_DEVELOPER, SOFTWARE_DEVELOPER, SPECIALIZATIONS
from pathgraph_ai.settings import settings

from compare_baselines import check_plan_dependencies
from evaluate_next_steps import percentile


TOPICS = {
    AI_ENGINEER: (
        ("computer programming", "Python", "Git"), ("Linear algebra", "Probability", "statistics"),
        ("SQL", "pandas", "Data validation"), ("machine learning", "Model evaluation", "Feature engineering"),
        ("Neural networks", "deep learning", "PyTorch"), ("Software testing", "Model deployment", "HTTP"),
    ),
    MOBILE_DEVELOPER: (
        ("computer programming", "Variables", "Functions"), ("Java", "Data structures", "debug software"),
        ("mobile operating systems", "design user interface", "Mobile app lifecycle"),
        ("Mobile app lifecycle", "Mobile app state management", "Mobile app navigation"),
        ("HTTP", "Mobile app data persistence", "API security"), ("Flutter", "Software testing", "Mobile app release"),
    ),
    SOFTWARE_DEVELOPER: (
        ("computer programming", "Variables", "Control flow"), ("Python", "Data structures", "algorithms"),
        ("debug software", "Git", "Software testing"), ("Java", "Object-oriented programming", "Design patterns"),
        ("Code review", "Integration testing", "Refactoring"), ("Requirements analysis", "SQL", "Git"),
    ),
}

EVIDENCE = {
    "cv-only": (("cv_mention", None),),
    "ungraded": (("declared", None),),
    "novice": (("declared", 0.2),),
    "experienced": (("declared", 0.95),),
    "contradictory": (("declared", 0.95), ("declared", 0.2)),
}


def request_plan(client, occupation, claims):
    response = client.post("/v1/recommendation-plan", json={"learner": {
        "target": {"occupation_id": occupation}, "skills": claims,
    }})
    response.raise_for_status()
    return response.json()


def measure(client, occupation, track):
    graph = client.app.state.graph
    engine = client.app.state.path_engine
    resolver = client.app.state.resolver
    requirements = {row.skill_uri: row for row in graph.get_occupation_requirements(occupation)}
    essential = {uri for uri, row in requirements.items() if row.relation_type == "essential"}
    beginner = request_plan(client, occupation, [])
    beginner_next = [step["skill_id"] for step in beginner["next_steps"]]
    source = Counter(edge.get("esco_relation") for edge in graph.requirement_graph[occupation].values())
    counts = Counter(cases=0, violations=0, blocker_mismatches=0, next_step_violations=0, omitted_essential=0,
                     mastered_steps=0, changed_experienced_rankings=0, hard_edges_checked=0,
                     confirmation_study_overlap=0)
    samples = []
    for labels, (mode, evidence) in product(TOPICS[occupation], EVIDENCE.items()):
        skill_ids = [resolver.resolve(label, allow_fuzzy=False).skill_uri for label in labels]
        if None in skill_ids or len(set(skill_ids)) != len(labels):
            raise ValueError(f"Diagnostic skills do not resolve uniquely: {labels!r} -> {skill_ids!r}")
        claims = [{"skill_id": uri, "label": label, "source": origin, "proficiency": proficiency}
                  for label, uri in zip(labels, skill_ids, strict=True) for origin, proficiency in evidence]
        start = perf_counter()
        plan = request_plan(client, occupation, claims)
        samples.append(1000 * (perf_counter() - start))
        curriculum = plan["curriculum"]
        rank = {step["skill_id"]: i for i, step in enumerate(curriculum["learning_path"])}
        confirmed = set(skill_ids) if mode == "experienced" else set()
        assumed = (set(skill_ids) if mode == "ungraded"
                   and settings.provisional_proficiency >= engine.prereq_satisfaction_threshold else set())
        mastered = {uri for uri in confirmed if uri not in requirements or requirements[uri].target_proficiency <= 0.95}
        counts.update(check_plan_dependencies(graph, track, rank, confirmed | assumed, plan["blocked_by"]))
        next_ids = [step["skill_id"] for step in plan["next_steps"]]
        awaiting_confirmation = {check["skill_id"] for check in curriculum["meta"]["quick_checks"]}
        counts.update({
            "cases": 1,
            "hard_edges_checked": plan["prerequisite_edges_checked"],
            "next_step_violations": sum(bool(graph.effective_prerequisites(uri, confirmed, track) - confirmed)
                                        for uri in next_ids),
            "omitted_essential": len(essential - rank.keys() - mastered),
            "mastered_steps": len(mastered & rank.keys()),
            "confirmation_study_overlap": len(awaiting_confirmation.intersection(next_ids)),
            "changed_experienced_rankings": int(mode == "experienced" and next_ids != beginner_next),
        })
    return {
        "esco_essential": source["essential"], "esco_optional": source["optional"],
        "profile_competencies": len(graph.computing_profiles[occupation]),
        "beginner_steps": len(beginner["curriculum"]["learning_path"]),
        "beginner_first_five": [step["label"] for step in beginner["curriculum"]["learning_path"][:5]],
        "beginner_hard_checks": beginner["prerequisite_edges_checked"],
        **counts, "warm_p50_ms": round(percentile(samples, 0.50), 2), "warm_p95_ms": round(percentile(samples, 0.95), 2),
    }


def main():
    start = perf_counter()
    with TestClient(create_app()) as client:
        startup = 1000 * (perf_counter() - start)
        measurements = {label: measure(client, uri, track) for uri, (label, _, track) in SPECIALIZATIONS.items()}
    print(json.dumps({"evidence": "machine-authored engineering diagnostics", "startup_ms": round(startup, 2),
                      "careers": measurements}, indent=2))
    failures = ("violations", "blocker_mismatches", "next_step_violations", "omitted_essential", "mastered_steps",
                "confirmation_study_overlap")
    return int(any(row[name] for row in measurements.values() for name in failures))


if __name__ == "__main__":
    raise SystemExit(main())
