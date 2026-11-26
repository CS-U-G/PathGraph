"""Read-only audit probes for production entry points and existing split inputs."""
import json
from pathlib import Path
import sys
from zipfile import ZipFile

from fastapi.testclient import TestClient
from pathgraph_ai.api.service import create_app
from pathgraph_ai.recommenders.resource_catalog import RESOURCES
from pathgraph_ai.settings import settings

sys.path.insert(0, "scripts")
from evaluate_external_skills import FILES, load_rows
from evaluate_mission4 import panel_cases

with TestClient(create_app()) as client:
    graph = client.app.state.graph
    engine = client.app.state.path_engine
    totals = dict(occupations=len(graph.occupations), scheduled=0, next_steps=0,
                  essential_expected=0, essential_covered=0, curriculum_edge_occurrences=0,
                  curriculum_edge_violations=0, ready_edge_occurrences=0, ready_edge_violations=0,
                  blocked_steps=0, roles_with_strict_checks=0, scheduled_catalogue_hits=0, next_catalogue_hits=0)
    per_role = {}
    strict_edges = set()
    for occupation in sorted(graph.occupations):
        payload = {"learner": {"skills": [], "target": {"occupation_id": occupation}}}
        response = client.post("/v1/recommendation-plan", json=payload)
        response.raise_for_status()
        body = response.json()
        curriculum = body["curriculum"]["learning_path"]
        scheduled = {step["skill_id"] for step in curriculum}
        now = {step["skill_id"] for step in body["next_steps"]}
        required = {req.skill_uri for req in graph.get_occupation_requirements(occupation)
                    if req.relation_type == "essential"}
        previous = set()
        occurrences = violations = 0
        for row in curriculum:
            target = row["skill_id"]
            prereqs = graph.get_prerequisites(target)
            occurrences += len(prereqs)
            violations += len(prereqs - previous)
            strict_edges.update((first, target) for first in prereqs)
            previous.add(target)
        totals["scheduled"] += len(curriculum)
        totals["next_steps"] += len(body["next_steps"])
        totals["essential_expected"] += len(required)
        totals["essential_covered"] += len(required & scheduled)
        totals["curriculum_edge_occurrences"] += occurrences
        totals["curriculum_edge_violations"] += violations
        totals["ready_edge_occurrences"] += sum(len(graph.get_prerequisites(uri)) for uri in now)
        totals["ready_edge_violations"] += sum(bool(graph.get_prerequisites(uri)) for uri in now)
        totals["blocked_steps"] += len(body["blocked_by"])
        totals["roles_with_strict_checks"] += bool(occurrences)
        totals["scheduled_catalogue_hits"] += len(scheduled & RESOURCES.keys())
        totals["next_catalogue_hits"] += len(now & RESOURCES.keys())
        if occurrences:
            per_role[graph.occupations[occupation]["preferredLabel"]] = occurrences
        if body["prerequisite_edges_checked"] != occurrences:
            raise RuntimeError("Response edge count differs from recomputed count")

    limit = settings.max_skills_per_request
    skills = [{"skill_id": uri, "label": graph.skills[uri]["preferredLabel"], "proficiency": 0.5} for uri in sorted(graph.skills)[:limit + 1]]
    response = client.post("/v1/recommendation-plan", json={"learner": {
        "skills": skills, "target": {"occupation_id": next(iter(graph.occupations))}}})
    limit_check = {"configured": limit, "distinct_submitted": len(skills), "status_code": response.status_code}

    partitions = {part: panel_cases(graph, part) for part in ("regression", "development", "holdout")}
    roles = {part: {row[0].learner.target.occupation_id for row in cases.values()}
             for part, cases in partitions.items()}
    labels = {part: set().union(*(row[1] for row in cases.values())) for part, cases in partitions.items()}
    split_pairs = [("development", "holdout"), ("regression", "development"), ("regression", "holdout")]
    overlap = {"/".join(pair): {"shared_occupations": len(roles[pair[0]] & roles[pair[1]]),
                               "shared_relevant_skill_ids": len(labels[pair[0]] & labels[pair[1]])}
               for pair in split_pairs}
    scope = {"strict_edges": graph.prerequisite_graph.number_of_edges(),
             "advisory_edges": graph.advisory_prerequisites.number_of_edges(),
             "graph_isolated_skills": len(graph.unknown_prerequisite_skills),
             "catalogue_entries": len(RESOURCES), "policy": engine.next_step_policy,
             "distinct_strict_edges_exercised": len(strict_edges), "roles_with_checks": per_role}

with ZipFile("references/archives/Skill-Extraction-benchmark-main.zip") as archive:
    subsets = {name: {" ".join(row["sentence"].casefold().split()) for row in load_rows(archive, name)}
               for group in FILES.values() for name in group}
    val = set().union(*(subsets[key] for key in FILES["validation"]))
    test = set().union(*(subsets[key] for key in FILES["test"]))
    external = {"normalization": "casefold, collapse whitespace", "validation_distinct_sentences": len(val),
                "test_distinct_sentences": len(test), "shared_validation_test_sentences": len(val & test),
                "within_source_shared_sentences": {name: len(subsets[name + "_validation"] & subsets[name + "_test"])
                                                   for name in ("tech", "house")}}

output = {"api_cold_starts": totals, "scope": scope, "request_limit_probe": limit_check,
          "ranking_partition_overlap": overlap, "external_split_overlap": external}
with Path(sys.argv[1]).open("x", encoding="utf-8") as handle:
    json.dump(output, handle, indent=2)
    handle.write("\n")
print(json.dumps(output, indent=2))


