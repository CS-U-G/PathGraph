"""Capture deterministic learner output through FastAPI and compare snapshots."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from statistics import quantiles
from time import perf_counter
from unittest.mock import patch

from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import FULL_STACK
from pathgraph_ai.recommenders.resource_catalog import RESOURCES

TRACKS = {
    "software developer": ["computer programming", "Git", "data structures"],
    "web developer": ["HTML", "CSS", "JavaScript"],
    "data engineer": ["SQL", "Python", "ETL"], 
    "ethical hacker": ["Linux", "TCP/IP", "network security"],
    "ICT system administrator": ["Linux", "computer networking", "cloud computing"],
}
CVS = {
    "web developer": "Skills: JavaScript, HTML, React\nExperience: Built dashboards with CSS.\nCurrently learning Kubernetes.",
    "data engineer": "Skills: Python, SQL, pandas\nExperience: Designed a batch ETL pipeline.\nWant to learn Apache Kafka.",
}


def request_plan(client, occupation_id, claims, *, stack=None):
    target = {"occupation_id": occupation_id, "stack": stack}
    with patch.object(client.app.state.path_engine, "allow_retired", occupation_id == FULL_STACK):
        response = client.post("/v1/recommendation-plan", json={"learner": {"target": target, "skills": claims}})
    response.raise_for_status()
    return response.json()


def summarize_steps(steps):
    return [{
        "id": step.get("skill_id", step.get("skill_uri")),
        "label": step["label"],
        "stage": step.get("stage"),
        "resource": step.get("resource") or (
            RESOURCES.get(step.get("skill_id", step.get("skill_uri")), (None, None))[1]
        ),
    } for step in steps]


def snapshot():
    result = {}
    timings = []
    start = perf_counter()
    with TestClient(create_app()) as client:
        startup = perf_counter() - start
        graph = client.app.state.graph
        occupations = {row["preferredLabel"].casefold(): uri for uri, row in graph.occupations.items()}
        for role, labels in TRACKS.items():
            profiles = {"beginner": [], "declared": [{"label": label} for label in labels]}
            extracted = []
            if role in CVS:
                extraction_schema = client.app.openapi()["components"]["schemas"]["SkillExtractionRequest"]
                extraction_request = {"text": CVS[role]}
                if "context" in extraction_schema["properties"]:
                    extraction_request["context"] = "cv"
                response = client.post("/api/v1/skills/extract", json=extraction_request)
                response.raise_for_status()
                extracted = response.json()["extracted_skills"]
                profiles["cv"] = [
                    {"skill_id": match["uri"], "label": match["label"], "source": "cv_mention"}
                    for match in extracted
                ]
                claim_schema = client.app.openapi()["components"]["schemas"]["LearnerSkill"]
                if "source" not in claim_schema["properties"]:
                    for claim in profiles["cv"]:
                        del claim["source"]
                elif role == "data engineer":
                    profiles["cv-confirmed"] = [
                        {**claim, "source": "declared", "proficiency": 0.85}
                        for claim in profiles["cv"]
                    ]
            for profile, claims in profiles.items():
                start = perf_counter()
                plan = request_plan(client, occupations[role.casefold()], claims)
                timings.append((perf_counter() - start) * 1000)
                path = summarize_steps(plan["curriculum"]["learning_path"])
                options = summarize_steps(plan["next_steps"])
                result[f"{role}/{profile}"] = {
                    "first_12": path[:12],
                    "first_20": path[:20],
                    "next_5": options,
                    "step_count": len(path),
                    "curriculum_with_resource": sum(bool(step["resource"]) for step in path),
                    "next_with_resource": sum(bool(step["resource"]) for step in options),
                    "steps_with_incident_edge": sum(
                        graph.prerequisite_graph.in_degree(step["id"]) > 0
                        or graph.prerequisite_graph.out_degree(step["id"]) > 0 for step in path
                    ),
                    "unresolved": plan["curriculum"]["meta"]["unresolved_skills"],
                    "edges_checked": plan["prerequisite_edges_checked"],
                    "cv_links": [match["label"] for match in extracted] if profile.startswith("cv") else [],
                    "quick_checks": plan["curriculum"]["meta"].get("quick_checks", []),
                    "assumed_known_confirm": plan["curriculum"]["meta"].get("assumed_known_confirm", []),
                }
    return result, startup, quantiles(timings, n=100, method="inclusive")[94]


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--write", type=Path)
    parser.add_argument("--instructor-review", action="store_true")
    parser.add_argument("--baseline", type=Path, default=Path(__file__).with_name("baseline.json"))
    args = parser.parse_args()
    journeys, startup, p95 = snapshot()
    print(f"startup_s={startup:.3f} warm_plan_p95_ms={p95:.1f}")
    if args.write:
        args.write.parent.mkdir(parents=True, exist_ok=True)
        args.write.write_text(json.dumps(journeys, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.instructor_review:
        examples = {"web developer/declared", "data engineer/cv"}
        for name, journey in journeys.items():
            if name.endswith("/beginner") or name in examples or name.endswith("/cv-confirmed"):
                print(f"\n{name}")
                for check in journey["quick_checks"]:
                    print(f"    {check['action']}: {check['label']}")
                for i, step in enumerate(journey["first_20"], 1):
                    print(f"{i:2}. {step['label']} [{step['stage']}]")
        return
    if args.baseline.exists():
        baseline = json.loads(args.baseline.read_text(encoding="utf-8"))
        for name, after in journeys.items():
            before = baseline.get(name)
            if before is None:
                print(f"{name}: new journey, {after['step_count']} steps")
                continue
            print(f"{name}: steps {before['step_count']} -> {after['step_count']}, "
                  f"edges {before['edges_checked']} -> {after['edges_checked']}")
            for key in ("first_12", "next_5"):
                before_labels = ", ".join(step["label"] for step in before[key])
                after_labels = ", ".join(step["label"] for step in after[key])
                if before[key] != after[key]:
                    print(f"  {key} before: {before_labels}\n  {key} after:  {after_labels}")
            if before["unresolved"] != after["unresolved"]:
                print(f"  unresolved: {before['unresolved']} -> {after['unresolved']}")
        print(f"journeys_changed={sum(baseline.get(name) != value for name, value in journeys.items())}/{len(journeys)}")


if __name__ == "__main__":
    main()
