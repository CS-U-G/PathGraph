"""Review decisions and the independent comparison of scoped blockers."""
from pathlib import Path
from shutil import copytree

import pytest
from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import AI_ENGINEER
from pathgraph_ai.settings import settings
from scripts.compare_baselines import check_plan_dependencies
from scripts.ingest_review_verdicts import SHEET_FIELDS, ingest, validate_and_resolve, write_csv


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
    reverse = (src+"model-monitoring", src+"mlflow")
    remove = (src+"data-validation", src+"train-validation-test-split")
    write_sheet(sheet, [(*accept, "OK"), (*reverse, "WRONG_DIRECTION"), (*remove, "NOT_NEEDED")])
    assert ingest(sheet, "supervisor", directory) == 3
    graph = validate_and_resolve(directory)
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
