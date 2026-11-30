"""Audit default-plan invariants on the loaded catalogue without scoring relevance."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
import platform
from time import perf_counter
from urllib.parse import urlsplit

from starlette.testclient import TestClient

from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.validation import GraphValidator
from pathgraph_ai.explain.reasoning import verify_explanation_fidelity
from pathgraph_ai.recommenders.resource_catalog import RESOURCES
from pathgraph_ai.settings import settings


def audit():
    stats = Counter(occupations=0, scheduled=0, next_steps=0, essential_expected=0, essential_covered=0,
                    curriculum_edge_occurrences=0, curriculum_edge_violations=0, roles_with_strict_checks=0,
                    ready_edge_violations=0, blocked_steps=0, scheduled_catalogue_hits=0, next_catalogue_hits=0)
    explanation_issues = 0
    timings = []
    workloads = {}
    with TestClient(create_app()) as client:
        graph = client.app.state.graph
        health = client.get("/health").json()
        report = GraphValidator(graph).run_all(settings.graph_version, settings.esco_version)
        catalogue_issues = sorted(uri for uri, (title, url, publisher) in RESOURCES.items()
                                  if uri not in graph.skills or not title.strip() or not publisher.strip()
                                  or urlsplit(url).scheme != "https" or not urlsplit(url).hostname)
        for uri in sorted(graph.occupations):
            started = perf_counter()
            response = client.post("/v1/recommendation-plan", json={"learner": {"target": {"occupation_id": uri}}})
            timings.append((perf_counter() - started) * 1000)
            response.raise_for_status()
            plan = response.json()
            curriculum = plan["curriculum"]["learning_path"]
            explanation_issues += sum(not verify_explanation_fidelity(step, graph, uri)[0] for step in curriculum)
            order = [step["skill_id"] for step in curriculum]
            ready = [step["skill_id"] for step in plan["next_steps"]]
            assert len(order) == len(set(order))
            assert set(order) <= graph.skills.keys() and set(ready) <= set(order)
            assert set(plan["blocked_by"]) <= set(order)
            previous = set()
            missing = {}
            occurrences = violations = 0
            for skill in order:
                prereqs = graph.get_prerequisites(skill)
                occurrences += len(prereqs)
                violations += len(prereqs - previous)
                if prereqs:
                    missing[skill] = sorted(prereqs)
                previous.add(skill)
            assert plan["blocked_by"] == missing
            assert plan["prerequisite_edges_checked"] == occurrences
            assert not set(ready) & missing.keys()
            required = {r.skill_uri for r in graph.get_occupation_requirements(uri) if r.relation_type == "essential"}
            stats.update(occupations=1, scheduled=len(order), next_steps=len(ready),
                         essential_expected=len(required), essential_covered=len(required & previous),
                         curriculum_edge_occurrences=occurrences, curriculum_edge_violations=violations,
                         roles_with_strict_checks=int(occurrences > 0), blocked_steps=len(missing),
                         ready_edge_violations=sum(bool(graph.get_prerequisites(skill)) for skill in ready),
                         scheduled_catalogue_hits=sum(skill in RESOURCES for skill in order),
                         next_catalogue_hits=sum(step["resource"] is not None for step in plan["next_steps"]))
            workloads[uri] = {"curriculum": order, "next": ready, "blocked": missing}
    timing = sorted(timings)
    return {
        "scope": "one in-process HTTP request per catalogue occupation, empty learner, default config; no relevance labels",
        "environment": {"python": platform.python_version(), "platform": platform.platform()},
        "graph_inputs": health["graph_input_sha256"],
        "configuration": {"graph_version": settings.graph_version, "taxonomy_version": settings.esco_version,
                          "include_curriculum_prerequisites": settings.include_curriculum_prerequisites,
                          "include_inferred_prerequisites": settings.include_inferred_prerequisites,
                          "next_step_policy": settings.next_step_policy},
        "checks": {name: {"passed": item.passed, "violations": item.violations_count}
                   for name, item in report.checks.items()},
        "graph_counts": {**report.graph_metrics, "advisory_edges_count": graph.advisory_prerequisites.number_of_edges()},
        "catalogue": {"entries": len(RESOURCES), "canonical_url_or_metadata_issues": catalogue_issues},
        "plans": dict(stats),
        "explanation_checks": {"items": stats["scheduled"], "failed_graph_role_or_field_checks": explanation_issues},
        "structural_output_sha256": sha256(json.dumps(workloads, sort_keys=True).encode()).hexdigest(),
        "latency_ms": {"n": len(timing), "p50_nearest_rank": round(timing[ceil(0.5 * len(timing)) - 1], 3),
                       "p95_nearest_rank": round(timing[ceil(0.95 * len(timing)) - 1], 3)},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = audit()
    with args.output.open("x", encoding="utf-8") as out:
        json.dump(result, out, indent=2)
        out.write("\n")
    print(json.dumps(result, indent=2))
    if (result["catalogue"]["canonical_url_or_metadata_issues"] or result["plans"]["curriculum_edge_violations"]
            or result["explanation_checks"]["failed_graph_role_or_field_checks"]
            or result["plans"]["ready_edge_violations"]
            or result["plans"]["essential_covered"] != result["plans"]["essential_expected"]
            or not all(check["passed"] for check in result["checks"].values())):
        raise SystemExit(1)


if __name__ == "__main__":
    main()

