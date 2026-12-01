"""Exercise source-backed graph admission through both recommendation entry points."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from lab.pipeline import run_pipeline
from pathgraph_ai.api.service import create_app
from pathgraph_ai.settings import settings

WEB = "http://data.europa.eu/esco/occupation/c40a2919-48a9-40ea-b506-1f34f693496d"
SKILL = "http://data.europa.eu/esco/skill/"
MARKUP = SKILL + "0af062de-eb43-41e9-9b96-249e2cd22d26"
STYLE = SKILL + "c2999f0c-eb37-4cdf-b9b0-82107b628794"
PROGRAMMING = SKILL + "21d2f96d-35f7-4e3f-9745-c533d2dd6e97"
LIBRARIES = SKILL + "8b94aa1e-89c9-459d-b3b4-1dfab8dec2df"


@pytest.fixture(scope="module")
def app_client():
    with TestClient(create_app()) as client:
        yield client


@pytest.mark.parametrize(("levels", "blocked"), [
    ([], True), ([None], False), ([0.49], True), ([0.50], False), ([0.95, 0.10], True),
])
def test_packaged_prerequisite_uses_provisional_or_numeric_evidence(app_client, levels, blocked):
    request = {"learner": {
        "target": {"occupation_id": WEB},
        "skills": [
            {"skill_id": MARKUP, "label": "use markup languages", "proficiency": level}
            for level in levels
        ],
    }}
    response = app_client.post("/v1/recommendation-plan", json=request)
    assert response.status_code == 200
    plan = response.json()
    assert plan["prerequisite_edges_checked"] >= 1
    graph = app_client.app.state.graph
    assert graph.prerequisite_graph[MARKUP][STYLE]["evidence_source"].startswith("https://developer.mozilla.org/")
    assert graph.advisory_prerequisites.has_edge(PROGRAMMING, LIBRARIES)
    assert PROGRAMMING not in plan["blocked_by"].get(LIBRARIES, [])
    path = [step["skill_id"] for step in plan["curriculum"]["learning_path"]]
    assert STYLE in path
    assert (MARKUP in plan["blocked_by"].get(STYLE, [])) == blocked
    if blocked:
        assert path.index(MARKUP) < path.index(STYLE)
        assert STYLE not in {step["skill_id"] for step in plan["next_steps"]}
    assert "curriculum_prerequisites.csv" in app_client.get("/health").json()["graph_input_sha256"]


@pytest.mark.parametrize("policy", ["progression-v1", "hybrid-rrf-v1"])
def test_candidate_matches_workbench_and_http(monkeypatch, policy):
    monkeypatch.setattr(settings, "next_step_policy", policy)
    with TestClient(create_app()) as client:
        response = client.post("/v1/recommendation-plan", json={"learner": {"target": {"occupation_id": WEB}}})
        assert response.status_code == 200
        plan = response.json()
        lab = run_pipeline(WEB)
        assert lab["error"] is None
        assert lab["study_options"]["policy"] == plan["policy"] == policy
        assert lab["study_options"]["next_steps"] == plan["next_steps"]
        assert lab["study_options"]["blocked_by"] == plan["blocked_by"]
        assert STYLE not in {step["skill_id"] for step in plan["next_steps"]}


def test_fuzzy_statistics_claim_needs_confirmation_before_unlocking(app_client):
    graph = app_client.app.state.graph
    data_scientist = next(
        uri for uri, role in graph.occupations.items() if role["preferredLabel"] == "data scientist"
    )
    statistics = SKILL + "7ee4c2ea-b349-4bd2-81a3-ec31475d4833"
    modeling = SKILL + "68ef0e4d-5542-4e64-84f4-752cce5a3c22"
    for label, blocked in (("statstics", True), ("statistics", False)):
        request = {"learner": {
            "target": {"occupation_id": data_scientist},
            "skills": [{"label": label, "proficiency": 0.80}],
        }}
        response = app_client.post("/v1/recommendation-plan", json=request)
        assert response.status_code == 200
        plan = response.json()
        assert modeling in {step["skill_id"] for step in plan["curriculum"]["learning_path"]}
        assert (label in plan["curriculum"]["meta"]["unresolved_skills"]) == blocked
        assert (statistics in plan["blocked_by"].get(modeling, [])) == blocked
        lab = run_pipeline(data_scientist, f"{label}|0.8")
        assert lab["error"] is None
        assert lab["study_options"]["blocked_by"] == plan["blocked_by"]
        assert lab["extraction"]["manual"][0]["confirmation_required"] == blocked


def test_explicit_path_api_inserts_missing_prerequisite(app_client):
    response = app_client.post("/api/v1/learning-path/generate", json={
        "target_occupation_uri": WEB, "missing_skill_uris": [STYLE],
    })
    assert response.status_code == 200
    assert [step["skill_uri"] for step in response.json()["steps"]] == [MARKUP, STYLE]


def test_resubmitting_goal_and_evidence_recalculates_readiness(app_client):
    graph = app_client.app.state.graph
    data_scientist = next(
        uri for uri, role in graph.occupations.items() if role["preferredLabel"] == "data scientist"
    )

    def submit(occupation, skills):
        response = app_client.post("/v1/recommendation-plan", json={"learner": {
            "target": {"occupation_id": occupation}, "skills": skills,
        }})
        assert response.status_code == 200
        plan = response.json()
        assert plan["curriculum"]["meta"]["target_occupation_id"] == occupation
        return plan

    initial = submit(WEB, [])
    assert MARKUP in initial["blocked_by"][STYLE]
    evidence = [{"skill_id": MARKUP, "label": "use markup languages", "proficiency": 0.80}]
    assert MARKUP not in submit(WEB, evidence)["blocked_by"].get(STYLE, [])
    changed_goal = submit(data_scientist, evidence)
    assert changed_goal["curriculum"]["learning_path"] != initial["curriculum"]["learning_path"]
    restored = submit(WEB, [])
    assert restored["blocked_by"] == initial["blocked_by"]
    assert restored["next_steps"] == initial["next_steps"]


def test_default_graph_checks_cold_start_paths_across_all_occupations(app_client):
    graph = app_client.app.state.graph
    roles_with_checks = 0
    for occupation, row in graph.occupations.items():
        response = app_client.post("/v1/recommendation-plan", json={"learner": {
            "target": {"occupation_id": occupation},
        }})
        if row.get("retired"):
            assert response.status_code == 400, occupation
            assert response.json()["code"] == "INVALID_TARGET_OCCUPATION"
            continue
        assert response.status_code == 200, occupation
        plan = response.json()
        roles_with_checks += bool(plan["prerequisite_edges_checked"])
        track = graph.occupation_tracks.get(occupation, "")
        seen = set()
        for step in plan["curriculum"]["learning_path"]:
            uri = step["skill_id"]
            assert graph.effective_prerequisites(uri, set(), track) <= seen
            seen.add(uri)
        for step in plan["next_steps"]:
            assert not graph.effective_prerequisites(step["skill_id"], set(), track)
        assert all(req.skill_uri in seen for req in graph.get_occupation_requirements(occupation)
                   if req.relation_type == "essential")
    assert roles_with_checks > 0
