"""Review decisions and the independent comparison of scoped blockers."""
from pathlib import Path
from shutil import copytree

import pytest
from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import AI_ENGINEER, FULL_STACK, advisory_only_relationship
from pathgraph_ai.settings import settings
from scripts.compare_baselines import check_plan_dependencies
from scripts.ingest_review_verdicts import READABLE_FIELDS, SHEET_FIELDS, ingest, validate_and_resolve, write_csv


def test_comparator_detects_a_missing_scoped_prerequisite():
    with TestClient(create_app()) as client:
        response = client.post("/v1/recommendation-plan", json={"learner": {
            "skills": [], "target": {"occupation_id": AI_ENGINEER},
        }})
        response.raise_for_status()
        plan = response.json()
        graph = client.app.state.graph
        u, v = ("pg:skill/model-evaluation", "pg:skill/model-deployment")
        assert graph.scoped_prerequisites["ai"].has_edge(u, v)
        assert not graph.prerequisite_graph.has_edge(u, v)
        rank = {step["skill_id"]: i for i, step in enumerate(plan["curriculum"]["learning_path"])}
        assert not any(check_plan_dependencies(graph, "ai", rank, set(), plan["blocked_by"]).values())
        plan["blocked_by"][v].remove(u)
        assert check_plan_dependencies(graph, "ai", rank, set(), plan["blocked_by"])["blocker_mismatches"] == 1
        rank[u] = rank[v] + 1
        assert check_plan_dependencies(graph, "ai", rank, set(), plan["blocked_by"])["violations"] >= 1


def write_sheet(path: Path, decisions):
    write_csv(path, (*SHEET_FIELDS, "track"), [
        dict(learn_FIRST=u, THEN_learn=v, verdict=verdict, prerequisite_id=u, dependent_id=v, track="ai")
        for u, v, verdict in decisions
    ], bom=True)


def test_fake_review_sheet_applies_all_verdicts_and_rejects_cycles(tmp_path):
    directory = tmp_path / "computing"
    copytree(settings.computing_data_dir, directory)
    sheet = tmp_path / "review.csv"
    src = "pg:skill/"
    accept = (src+"linear-algebra", src+"neural-networks")
    reverse = (src+"train-validation-test-split", src+"cross-validation")
    remove = (src+"data-validation", src+"train-validation-test-split")
    esco = "http://data.europa.eu/esco/skill/"
    shared = (esco+"21d2f96d-35f7-4e3f-9745-c533d2dd6e97", esco+"7961413f-61d0-4722-9cd9-20a050a29899")
    decisions = [(*accept, "OK", "ai"), (*reverse, "WRONG_DIRECTION", "ai"),
                 (*remove, "NOT_NEEDED", "ai"), (*shared, "OK", "ai|full-stack")]
    write_csv(sheet, READABLE_FIELDS, [
        dict(row=i, tracks=tracks, learn_FIRST=u, THEN_learn=v, tier="T1", why="Test evidence",
             verdict=verdict, prerequisite_id=u, dependent_id=v)
        for i, (u, v, verdict, tracks) in enumerate(decisions, 1)
    ], bom=True)
    signals = directory / "hard-edge-signals.csv"
    with pytest.raises(ValueError, match="requires independent signals for its direction"):
        ingest(sheet, "supervisor", directory)
    assert not (directory / "review_verdicts.csv").exists()

    # Synthetic corroboration in the test copy lets the ingestion test exercise reversal and cycle detection.
    cycle = (src+"model-monitoring", src+"model-evaluation")
    with signals.open("a", encoding="utf-8") as stream:
        for u, v in (reverse[::-1], cycle):
            for basis in ("definition", "instructional_logic"):
                stream.write(f"ai,{u},{v},Test prerequisite,Test dependent,{basis},Test evidence.,,false\n")
    assert ingest(sheet, "supervisor", directory) == 5
    graph = validate_and_resolve(directory)
    assert all(graph.hard_predecessors(shared[1], track)[shared[0]]["reviewer"] == "supervisor"
               for track in ("ai", "full-stack"))
    for u, v in (accept, reverse[::-1]):
        edge = graph.hard_predecessors(v, "ai")[u]
        assert edge["edge_tier"] == "T0" and edge["reviewer"] == "supervisor"
        assert graph.hard_predecessors(v, "full-stack").get(u, {}).get("reviewer") != "supervisor"
    for u, v in (reverse, remove):
        assert u not in graph.hard_predecessors(v, "ai")
        assert u not in graph.advisory_predecessors(v, "ai")
    target = directory / "review_verdicts.csv"
    before = target.read_bytes()
    write_sheet(sheet, [(src+"model-evaluation", src+"model-monitoring", "WRONG_DIRECTION")])
    with pytest.raises(ValueError, match="cycle"):
        ingest(sheet, "supervisor", directory)
    assert target.read_bytes() == before


def test_candidate_catalogue_limits_each_url_to_four_skills():
    from collections import Counter

    from pathgraph_ai.recommenders.resource_csv import load_resources

    candidates = load_resources(settings.resources_dir / "candidates.csv", "unverified")
    assert max(Counter(row["url"] for row in candidates).values()) <= 4


def test_exclusions_and_blockers_are_scoped_per_track():
    import csv

    from tests.golden.two_track import plan

    with TestClient(create_app()) as client:
        graph = client.app.state.graph
        with (settings.computing_data_dir / "review_sheet_exclusions.csv").open(
            encoding="utf-8", newline="",
        ) as stream:
            exclusions = list(csv.DictReader(stream))
        for row in exclusions:
            track, u, v = (row[key] for key in ("track", "prerequisite_id", "dependent_id"))
            assert (u, v) in graph.scoped_exclusions[track]
            assert u not in graph.hard_predecessors(v, track)
            assert u not in graph.advisory_predecessors(v, track)
        for uri, track, stack in ((AI_ENGINEER, "ai", None),
                                  (FULL_STACK, "full-stack", None),
                                  (FULL_STACK, "full-stack-django", "python-django")):
            result = plan(client, uri, stack=stack)
            rank = {step["skill_id"]: i for i, step in enumerate(result["curriculum"]["learning_path"])}
            assert not any(check_plan_dependencies(graph, track, rank, set(), result["blocked_by"]).values())
        # An AI-only exclusion is not a global deletion.
        u, v = ("pg:skill/embeddings", "pg:skill/vectors")
        assert (u, v) in graph.scoped_exclusions["ai"]
        assert (u, v) not in graph.scoped_exclusions["full-stack"]


def test_readable_sheet_deduplicates_pairs_and_keeps_vector_search():
    from scripts.ingest_review_verdicts import read_sheet

    sheet = settings.computing_data_dir / "REVIEW_SHEET_readable.csv"
    rows = read_sheet(sheet)
    assert tuple(rows[0]) == READABLE_FIELDS
    assert [int(row["row"]) for row in rows] == list(range(1, len(rows) + 1))
    pairs = {(row["prerequisite_id"], row["dependent_id"]) for row in rows}
    assert len(pairs) == len(rows)
    assert ("pg:skill/embeddings", "pg:skill/vector-search") in pairs
    assert any(row["tracks"] == "ai|full-stack" for row in rows)
    with TestClient(create_app()) as client:
        graph = client.app.state.graph
        excluded = set().union(*graph.scoped_exclusions.values())
        assert not pairs & excluded
        assert not any(advisory_only_relationship(graph.skills[u], graph.skills[v]) for u, v in pairs)
