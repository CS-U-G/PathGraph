"""Replay two-track learner journeys and check visible order and graph invariants."""
from __future__ import annotations

import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
from statistics import quantiles
from time import perf_counter

from fastapi.testclient import TestClient
import networkx as nx

from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import AI_ENGINEER, FULL_STACK, RELEASE_CAREERS, advisory_only_relationship
from pathgraph_ai.domain.prerequisite_review import CITATION_FIELDS, has_independent_signals
from pathgraph_ai.recommenders.resource_csv import load_resources
from pathgraph_ai.settings import settings
from tests.golden.check_round3 import LOW_VALUE

PROFILES = {
    AI_ENGINEER: ("Python", "statistics", "linear algebra"),
    FULL_STACK: ("JavaScript", "HTTP", "React"),
}
EXCERPTS = {AI_ENGINEER: "sample_02.json", FULL_STACK: "sample_01.json"}
FOUNDATIONS = ("computer programming", "Linear algebra", "Probability", "statistics")
LANGUAGES = {"Python (computer programming)", "JavaScript", "Java"}


def plan(client, uri, claims=(), stack=None):
    target = {"occupation_id": uri, "stack": stack}
    response = client.post("/v1/recommendation-plan", json={"learner": {"target": target, "skills": list(claims)}})
    response.raise_for_status()
    return response.json()


def claims_for_cv(client, uri):
    file = Path(__file__).with_name("real_text") / EXCERPTS[uri]
    response = client.post("/api/v1/skills/extract", json={
        "context": "cv", "text": json.loads(file.read_bytes())["text"],
    })
    response.raise_for_status()
    return [
        {"skill_id": row["uri"], "label": row["label"], "source": "cv_mention"}
        for row in response.json()["extracted_skills"]
    ]


def audited_edges(graph, uri, plan_body):
    track = graph.occupation_tracks[uri]
    direct = set(graph.computing_profiles[uri]) | graph.source_track_skills[track]
    supporting = {"software", "data", "ai"} if uri == AI_ENGINEER else {"software", "data", "web", "full-stack"}
    scoped = direct | {
        sid for sid, row in graph.skills.items()
        if supporting.intersection(row.get("computing_tracks", ()))
    }
    exclusions_file = settings.computing_data_dir / "review_sheet_exclusions.csv"
    exclusions = set()
    if exclusions_file.is_file():
        with exclusions_file.open(encoding="utf-8", newline="") as stream:
            exclusions = {(row["prerequisite_id"], row["dependent_id"])
                          for row in csv.DictReader(stream)}
    ranked = {}
    displayed = {row["skill_id"] for row in plan_body["curriculum"]["learning_path"]}
    graphs = [graph.prerequisite_graph, graph.advisory_prerequisites]
    if track in graph.scoped_prerequisites:
        graphs.append(graph.scoped_prerequisites[track])
    if track in graph.scoped_advisory:
        graphs.append(graph.scoped_advisory[track])
    for relation_graph in graphs:
        for u, v, edge in relation_graph.subgraph(scoped).edges(data=True):
            if (u, v) in graph.scoped_demotions.get(track, ()) and relation_graph is graph.prerequisite_graph:
                continue
            tier, rationale = edge.get("edge_tier"), edge.get("notes") or ""
            source = edge.get("evidence_source", "")
            if tier not in {"T0", "T1", "T2"} or not 0 < len(rationale) <= 140 or not edge.get("provenance") or not source:
                continue
            # Broad ESCO group membership alone supplies neither instructional direction nor a specific rationale.
            if source.startswith("esco_taxonomy_group:"):
                continue
            key = (u, v)
            if (key in exclusions or advisory_only_relationship(graph.skills[u], graph.skills[v])
                    or any(key in pairs for pairs in graph.scoped_exclusions.values())):
                continue
            entry = (tier, -(u in displayed) - (v in displayed), -(u in direct) - (v in direct),
                     -graph.transitive_descendant_counts.get(v, 0), u, v, rationale)
            if key not in ranked or entry < ranked[key]:
                ranked[key] = entry
    assert len(ranked) >= 150, (track, len(ranked))
    accepted = nx.DiGraph()
    review_rows = []
    for tier, _, _, _, u, v, rationale in sorted(ranked.values()):
        if v in accepted and u in accepted and nx.has_path(accepted, v, u):
            assert tier == "T2", (u, v)
            continue
        accepted.add_edge(u, v)
        if len(review_rows) < 150:
            review_rows.append((u, v, tier, rationale, ""))
    assert len(review_rows) == 150 and nx.is_directed_acyclic_graph(accepted)
    if track == "ai":
        preferred = ("pg:skill/embeddings", "pg:skill/vector-search")
        if preferred in ranked and all(row[:2] != preferred for row in review_rows):
            tier, _, _, _, u, v, rationale = ranked[preferred]
            trial = nx.DiGraph(row[:2] for row in review_rows)
            trial.add_edge(u, v)
            if nx.is_directed_acyclic_graph(trial):
                review_rows[-1] = (u, v, tier, rationale, "")
    resource_rows = load_resources(settings.resources_dir / "candidates.csv", "unverified")
    assert len([row for row in resource_rows if row["skill_id"] in scoped]) >= 200
    return review_rows, accepted.number_of_edges(), sum(row["skill_id"] in scoped for row in resource_rows)


def collect(client):
    graph = client.app.state.graph
    result, metrics, sheet, timings = {}, {}, [], []
    assert len(set.union(*graph.source_track_skills.values())) == 157
    health = client.get("/health").json()
    assert [(row["label"], row["id"]) for row in health["featured_careers"]] == list(RELEASE_CAREERS.items())
    for title, uri in RELEASE_CAREERS.items():
        cv = claims_for_cv(client, uri)
        assert cv
        scenarios = {
            "beginner": [],
            "declared": [{"label": name} for name in PROFILES[uri]],
            "cv": cv,
            "confirmed-cv": [{**row, "source": "declared", "proficiency": 0.85} for row in cv],
            "career-switcher": [{"label": name, "proficiency": 0.8} for name in
                                PROFILES[FULL_STACK if uri == AI_ENGINEER else AI_ENGINEER]],
            "advanced": [{"label": name, "proficiency": 0.9} for name in PROFILES[uri]],
        }
        all_outputs = {}
        for scenario, claims in scenarios.items():
            start = perf_counter()
            reply = plan(client, uri, claims)
            timings.append(1000 * (perf_counter() - start))
            all_outputs[scenario] = reply
            curriculum = reply["curriculum"]
            source = curriculum["learning_path"]
            assert curriculum["meta"]["roadmap_stages"] == [
                {"label": "Confirm first", "skill_ids": [check["skill_id"] for check in curriculum["meta"]["quick_checks"]]},
                {"label": "Core path", "skill_ids": [row["skill_id"] for row in source if not row["extra"]]},
                {"label": "Additional ESCO requirements", "skill_ids": [row["skill_id"] for row in source if row["extra"]]},
            ]
            hard = {}
            for edge in sorted(reply["prerequisite_edges"], key=lambda row: row["prerequisite_skill_id"]):
                if edge["hard"] and (not edge["group_id"] or edge["selected"]):
                    hard.setdefault(edge["target_skill_id"], (edge["prerequisite_label"], edge["evidence_label"]))
            for row in source:
                prerequisite, provenance = hard.get(row["skill_id"], (None, "machine_authored"))
                assert row["why_now"] == (f"Builds on {prerequisite}." if prerequisite else "Foundation.")
                assert row["evidence_label"] == provenance
            positions = {row["skill_id"]: index for index, row in enumerate(source)}
            assert len(positions) == len(source)
            assert not curriculum["meta"]["omitted_essential_skill_ids"]
            assert not set(reply["blocked_by"]) & {row["skill_id"] for row in reply["next_steps"]}
            assert all(positions[u] < positions[v] for v, blockers in reply["blocked_by"].items() for u in blockers)
            taxonomy = graph.taxonomy_graph
            inversions = [(parent, child) for child in positions if child in taxonomy
                          for parent in nx.descendants(taxonomy, child) & positions.keys()
                          if positions[parent] > positions[child]
                          and not (source[positions[parent]]["extra"] and not source[positions[child]]["extra"])]
            assert not inversions, (title, scenario, inversions)
            result[f"{title}/{scenario}"] = {
                "quick_checks": curriculum["meta"]["quick_checks"],
                "steps": [[row["skill_id"], row["label"]] for row in source],
                "next_steps": [row["skill_id"] for row in reply["next_steps"]],
                "blocked_by": reply["blocked_by"],
            }

        beginner = all_outputs["beginner"]
        steps = beginner["curriculum"]["learning_path"]
        positions = {row["label"]: index for index, row in enumerate(steps, 1)}
        first_twenty = {row["label"] for row in steps[:20]}
        assert not first_twenty & LOW_VALUE
        assert positions["computer programming"] < min(positions[lang] for lang in LANGUAGES & positions.keys())
        alternatives = [edge for edge in beginner["prerequisite_edges"]
                        if (edge["group_id"] or "").startswith("first-language-")]
        assert alternatives and all(not edge["hard"] for edge in alternatives)
        programming, = [row["skill_id"] for row in steps if row["label"] == "computer programming"]
        for target in ("pg:skill/data-structures", "pg:skill/object-oriented-programming"):
            assert programming in graph.hard_predecessors(target, graph.occupation_tracks[uri])
        assert {edge["prerequisite_label"] for edge in alternatives} == LANGUAGES
        default = "Python (computer programming)" if uri == AI_ENGINEER else "JavaScript"
        assert {edge["prerequisite_label"] for edge in alternatives if edge["selected"]} == {default}
        if uri == AI_ENGINEER:
            assert all(skill in positions for skill in (*FOUNDATIONS, "pandas", "machine learning",
                                                        "Model evaluation", "deep learning", "Model deployment"))
        else:
            prerequisites = ("HTTP", "Server-side development")
            assert all(positions[label] < positions["Authentication"] for label in prerequisites)
            auth_id = next(row["skill_id"] for row in steps if row["label"] == "Authentication")
            assert {graph.skills[skill]["preferredLabel"] for skill in beginner["blocked_by"][auth_id]} >= set(prerequisites)
            alternate = plan(client, uri, stack="python-django")
            alternate_steps = [row["label"] for row in alternate["curriculum"]["learning_path"]]
            assert alternate_steps.index("Python (computer programming)") < alternate_steps.index("JavaScript")
            assert "Django" in alternate_steps and "Django" not in positions

        declared = all_outputs["declared"]["curriculum"]["meta"]["quick_checks"]
        exposed = all_outputs["cv"]["curriculum"]["meta"]["quick_checks"]
        confirmed = all_outputs["confirmed-cv"]["curriculum"]
        assert declared and all(row["action"] == "confirm_first" for row in declared)
        assert len(exposed) == len(cv) and all(row["action"] == "verify_cv" for row in exposed)
        cv_output = all_outputs["cv"]
        for check in exposed:
            expected = {target for target, prerequisites in cv_output["blocked_by"].items()
                        if check["skill_id"] in prerequisites}
            assert set(check["dependent_skill_ids"]) == expected
        assert not confirmed["meta"]["quick_checks"]
        remaining = {row["skill_id"] for row in confirmed["learning_path"]}
        removed = [label for sid, label in result[f"{title}/cv"]["steps"] if sid not in remaining]
        assert removed

        ids = {row["skill_id"] for row in steps}
        roots = [row for row in steps if row["root_foundation"]]
        hard, advisory = set(), set()
        hard_edges = set()
        topology = nx.DiGraph()
        topology.add_nodes_from(ids)
        for edge in beginner["prerequisite_edges"]:
            if edge["group_id"] and not edge["selected"]:
                continue
            pair = edge["prerequisite_skill_id"], edge["target_skill_id"]
            if edge["hard"]:
                topology.add_edge(*pair)
                hard_edges.add(pair)
                hard.update(pair)
            else:
                advisory.update(pair)
        assert nx.is_directed_acyclic_graph(topology)
        for row in roots:
            assert row["level"] == "foundation"
            skill = row["skill_id"]
            assert not graph.effective_prerequisites(skill, set(), graph.occupation_tracks[uri])
            assert not graph.advisory_predecessors(skill, graph.occupation_tracks[uri])
            assert skill not in graph.foundation_predecessors or (uri == FULL_STACK and skill == "pg:skill/git")
        root_ids = {row["skill_id"] for row in roots}
        no_edge = [{"id": row["skill_id"], "label": row["label"], "step": index}
                   for index, row in enumerate(steps, 1)
                   if row["skill_id"] not in hard | advisory | root_ids]
        if uri == AI_ENGINEER:
            assert not [row for row in no_edge if row["step"] <= 40], no_edge
            assert len(hard_edges) >= 25
            extra_flags = [row["extra"] for row in steps]
            assert any(extra_flags) and extra_flags == sorted(extra_flags)
            assert all(row["stage"] == "Additional ESCO requirements" for row in steps if row["extra"])
        else:
            assert not no_edge, no_edge
            assert any(row["label"] == "Git" for row in roots)
        review, candidates, resource_count = audited_edges(graph, uri, beginner)
        sheet.extend(review)
        metrics[title] = {
            "steps": len(steps), "extra": sum(step["extra"] for step in steps),
            "core": sum(not step["extra"] for step in steps), "hard_incident": len(ids & hard), "advisory_only": len((ids & advisory) - hard),
            "hard_edges_exercised": len(hard_edges), "no_edge": no_edge,
            "root_foundation": [{"id": row["skill_id"], "label": row["label"]} for row in roots],
            "eligible_review_edges": candidates, "unverified_resource_candidates": resource_count,
            "order": {label: positions[label] for label in sorted(positions) if label in
                      set(FOUNDATIONS) | LANGUAGES | {"HTTP", "Server-side development", "Authentication", "Django"}},
            "cv_removed_after_confirmation": removed,
        }
    return result, metrics, sheet, timings


def ordering_checks(graph, journeys):
    """Count comparable curriculum-order pairs and keep any reversals for diagnosis."""
    preferred_labels = {
        "Python (computer programming)": ("pandas", "NumPy", "scikit-learn", "PyTorch"),
        "JavaScript": ("React", "Node.js"),
        "Neural networks": ("Keras",),
        "HTML": ("Responsive web design",),
        "CSS": ("Responsive web design",),
    }
    labels = {row["preferredLabel"]: uri for uri, row in graph.skills.items()}
    pairs = {(labels[u], labels[v]) for u, targets in preferred_labels.items() for v in targets}
    pairs.update(graph.r6a_demotions)
    results = {}
    for scenario, journey in journeys.items():
        positions = {uri: rank for rank, (uri, _) in enumerate(journey["steps"])}
        comparable = sorted((u, v) for u, v in pairs if u in positions and v in positions)
        failures = [(graph.skills[u]["preferredLabel"], graph.skills[v]["preferredLabel"])
                    for u, v in comparable if positions[u] >= positions[v]]
        results[scenario] = len(comparable), failures
    return results


def hard_edge_signals(client):
    graph = client.app.state.graph
    records = []
    for uri in RELEASE_CAREERS.values():
        track = graph.occupation_tracks[uri]
        for edge in plan(client, uri)["prerequisite_edges"]:
            if not edge["hard"] or edge["group_id"] and not edge["selected"]:
                continue
            u, v = edge["prerequisite_skill_id"], edge["target_skill_id"]
            signals = graph.hard_edge_signals.get((track, u, v), ())
            assert has_independent_signals(signals), (track, u, v)
            records.extend((track, u, v, graph.skills[u]["preferredLabel"], graph.skills[v]["preferredLabel"],
                            row["basis"], row["rationale"], row["citation"], row["citation_verified"],
                            *(row[field] for field in CITATION_FIELDS))
                           for row in signals)
    return records


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", type=Path, required=True)
    parser.add_argument("--audit", type=Path)
    parser.add_argument("--review-sheet", type=Path)
    parser.add_argument("--expected", type=Path)
    parser.add_argument("--hard-edge-signals", type=Path)
    args = parser.parse_args()
    reference = args.expected and args.expected.resolve() == Path(__file__).with_name("two_track_snapshot.json").resolve()
    expected_result = None
    with TestClient(create_app()) as client:
        result, metrics, sheet, timings = collect(client)
        order = ordering_checks(client.app.state.graph, result)
        assert all(not failures for _, failures in order.values()), order
        signals = hard_edge_signals(client)
        assert len({row[:3] for row in signals}) == sum(row["hard_edges_exercised"] for row in metrics.values())
        if reference and client.app.state.path_engine.next_step_policy != "serving-v1":
            # Preserve the old end-to-end baseline while validating the new serving policy.
            client.app.state.path_engine.next_step_policy = "serving-v1"
            expected_result, _, _, _ = collect(client)
            assert result.keys() == expected_result.keys()
            for case, journey in result.items():
                for field in ("steps", "quick_checks", "blocked_by"):
                    assert journey[field] == expected_result[case][field], (case, field)
    if args.hard_edge_signals:
        with args.hard_edge_signals.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(("track", "prerequisite_id", "dependent_id", "learn_FIRST", "THEN_learn",
                             "basis", "rationale", "citation", "citation_verified", *CITATION_FIELDS))
            writer.writerows(signals)
    snapshot = (json.dumps(result, ensure_ascii=False, sort_keys=True, indent=2) + "\n").encode("utf-8")
    if args.expected:
        comparison = (json.dumps(expected_result, ensure_ascii=False, sort_keys=True, indent=2) + "\n"
                      if expected_result is not None else snapshot.decode("utf-8"))
        assert comparison == args.expected.read_text(encoding="utf-8")
    args.write.write_bytes(snapshot)
    print(f"journeys={len(result)} sha256={sha256(snapshot).hexdigest()} p95_ms={quantiles(timings, n=100)[94]:.2f}")
    print(json.dumps(metrics, indent=2))
    if args.audit:
        args.audit.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf-8")
    if args.review_sheet:
        with args.review_sheet.open("w", encoding="utf-8", newline="") as stream:
            writer = csv.writer(stream, lineterminator="\n")
            writer.writerow(("prerequisite", "dependent", "tier", "rationale", "reviewer_verdict"))
            writer.writerows(sheet)


if __name__ == "__main__":
    main()
