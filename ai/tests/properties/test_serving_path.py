"""Metamorphic checks on the serving claim and recommendation contracts."""
from itertools import permutations

from fastapi.testclient import TestClient
import pytest

from pathgraph_ai.api.service import create_app
from tests.golden.run import TRACKS, request_plan


@pytest.fixture(scope="module")
def client():
    with TestClient(create_app()) as client:
        yield client


@pytest.mark.parametrize("role", TRACKS)
def test_adding_known_skills_cannot_increase_curriculum(client, role):
    graph = client.app.state.graph
    occupation = next(uri for uri, row in graph.occupations.items() if row["preferredLabel"] == role)
    original = request_plan(client, occupation, [])
    claims = [{"label": label, "proficiency": 0.95} for label in TRACKS[role]]
    result = request_plan(client, occupation, claims)
    steps = result["curriculum"]["learning_path"]
    assert len(steps) <= len(original["curriculum"]["learning_path"])
    positions = {step["skill_id"]: idx for idx, step in enumerate(steps)}
    assert all(
        u in positions and positions[u] < positions[v]
        for v, prerequisites in result["blocked_by"].items() for u in prerequisites
    )


def test_claim_permutations_preserve_plan_and_conservative_evidence(client):
    web = next(uri for uri, row in client.app.state.graph.occupations.items() if row["preferredLabel"] == "web developer")
    skills = [
        {"label": "HTML"},
        {"label": "HTML", "proficiency": 0.2},
        {"label": "CSS", "source": "cv_mention", "proficiency": 1.0},
    ]
    plans = []
    for claims in permutations(skills):
        result = request_plan(client, web, list(claims))
        result["curriculum"]["meta"].pop("generated_at")
        plans.append(result)
    assert all(plan == plans[0] for plan in plans)
    assert not plans[0]["curriculum"]["meta"]["assumed_known_confirm"]
    assert "pg:skill/html" in plans[0]["blocked_by"].get("http://data.europa.eu/esco/skill/e5d1f825-60ed-4bdd-872a-e748c387f777", [])
