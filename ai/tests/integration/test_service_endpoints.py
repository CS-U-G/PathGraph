"""Integration tests for PathGraph AI Recommendation Service HTTP endpoints."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any
from unittest.mock import Mock

import pytest
from starlette.testclient import TestClient

from pathgraph_ai.api.schemas import ErrorResponse, RecommendationPlan, RecommendationResponse
from pathgraph_ai.api.service import create_app
from pathgraph_ai.benchmarks.personas import PERSONA_FRONTEND_TO_FULLSTACK
from pathgraph_ai.benchmarks.runner import BenchmarkRunner
from pathgraph_ai.settings import Settings, settings

FIXTURES_DIR = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"


def load_fixture(filename: str) -> dict[str, Any]:
    with open(FIXTURES_DIR / filename, "r", encoding="utf-8") as f:
        return json.load(f)


@pytest.fixture(scope="module")
def client() -> TestClient:
    """Creates a shared TestClient with full knowledge graph loaded in lifespan."""
    app = create_app()
    with TestClient(app) as test_client:
        yield test_client


@pytest.fixture
def recommendation_claims(client: TestClient) -> list[dict[str, Any]]:
    """Use distinct canonical claims so lexical or claim validation cannot mask a limit failure."""
    skills = client.app.state.graph.skills
    return [
        {"skill_id": uri, "label": skills[uri]["preferredLabel"], "proficiency": 0.5}
        for uri in sorted(skills)[:200]
    ]


@pytest.mark.parametrize("path", ("/v1/recommendations", "/v1/recommendation-plan"))
@pytest.mark.parametrize("configured_maximum", (None, 3), ids=("default", "environment"))
def test_recommendation_claim_limit(
    client: TestClient, path: str, configured_maximum: int | None,
    recommendation_claims: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch,
) -> None:
    if configured_maximum is None:
        monkeypatch.delenv("PATHGRAPH_AI_MAX_SKILLS_PER_REQUEST", raising=False)
    else:
        monkeypatch.setenv("PATHGRAPH_AI_MAX_SKILLS_PER_REQUEST", str(configured_maximum))
    maximum = Settings(_env_file=None).max_skills_per_request
    assert maximum == (50 if configured_maximum is None else configured_maximum)
    monkeypatch.setattr(settings, "max_skills_per_request", maximum)
    engine = client.app.state.path_engine
    recommend = Mock(wraps=engine.recommend_plan)
    monkeypatch.setattr(engine, "recommend_plan", recommend)
    payload = {"learner": {"target": {"occupation_id": PERSONA_FRONTEND_TO_FULLSTACK.target_occupation_uri}}}

    for count in (maximum - 1, maximum):
        payload["learner"]["skills"] = recommendation_claims[:count]
        assert client.post(path, json=payload).status_code == 200
    assert recommend.call_count == 2

    for count in (maximum + 1, 200):
        payload["learner"]["skills"] = recommendation_claims[:count]
        response = client.post(path, json=payload)
        assert response.status_code == 422, f"{path} accepted {count} claims with maximum {maximum}"
        error = ErrorResponse.model_validate(response.json())
        assert error.code == "VALIDATION_ERROR"
        assert error.details is not None
        assert [(detail.field, detail.issue) for detail in error.details] == [
            ("learner.skills", f"Submit at most {maximum} skill claims.")
        ]
    assert recommend.call_count == 2


def test_recommendation_claim_limit_counts_duplicate_and_unresolved_entries(
    client: TestClient, recommendation_claims: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "max_skills_per_request", 3)
    known = recommendation_claims[0]
    unknown = {"skill_id": "http://data.europa.eu/esco/skill/unknown", "label": "   "}
    skills = [known, known, unknown]
    payload = {
        "learner": {
            "skills": skills,
            "target": {"occupation_id": PERSONA_FRONTEND_TO_FULLSTACK.target_occupation_uri},
        },
    }

    response = client.post("/v1/recommendations", json=payload)
    assert response.status_code == 200
    assert response.json()["meta"]["unresolved_skills"] == [unknown["skill_id"]]

    for extra in (known, unknown):
        skills.append(extra)
        response = client.post("/v1/recommendations", json=payload)
        skills.pop()
        assert response.status_code == 422
        assert response.json()["details"][0]["field"] == "learner.skills"


@pytest.mark.parametrize("path", ("/v1/recommendations", "/v1/recommendation-plan"))
def test_recommendation_claim_limit_preserves_item_validation(
    client: TestClient, path: str, recommendation_claims: list[dict[str, Any]], monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(settings, "max_skills_per_request", 1)
    known = recommendation_claims[0]
    payload = {
        "learner": {
            "skills": [known, {**known, "label": ""}],
            "target": {"occupation_id": PERSONA_FRONTEND_TO_FULLSTACK.target_occupation_uri},
        },
    }

    response = client.post(path, json=payload)
    assert response.status_code == 422
    error = ErrorResponse.model_validate(response.json())
    assert error.code == "VALIDATION_ERROR"
    assert error.details is not None
    assert [detail.field for detail in error.details] == ["learner.skills[1].label"]


def test_experimental_plan_route_keeps_curriculum_contract_and_filters_blocked_steps(monkeypatch):
    monkeypatch.setattr(settings, "next_step_policy", "occupation-gap-v1")
    monkeypatch.setattr(settings, "include_inferred_prerequisites", True)
    request = BenchmarkRunner.request_for_persona(PERSONA_FRONTEND_TO_FULLSTACK)
    payload = request.model_dump(mode="json")
    with TestClient(create_app()) as client:
        legacy = client.post("/v1/recommendations", json=payload)
        response = client.post("/v1/recommendation-plan", json=payload)
        assert legacy.status_code == response.status_code == 200
        assert set(legacy.json()) == {"learning_path", "meta"}
        plan = RecommendationPlan.model_validate(response.json())
        assert plan.policy == "occupation-gap-v1"
        assert plan.prerequisite_edges_checked > 0
        assert plan.curriculum.model_dump(mode="json")["learning_path"] == legacy.json()["learning_path"]
        assert plan.blocked_by and plan.next_steps
        assert all(step.skill_id not in plan.blocked_by for step in plan.next_steps)
        graph = client.app.state.graph
        scheduled = {step.skill_id for step in plan.curriculum.learning_path}
        assert set(plan.blocked_by) <= scheduled
        assert all(set(prerequisites) <= scheduled for prerequisites in plan.blocked_by.values())
        assert all(step.prerequisite_satisfied for step in plan.curriculum.learning_path)
        analyser = client.app.state.path_engine.gap_analyser
        essentials = {req.skill_uri for req in graph.get_occupation_requirements(
            PERSONA_FRONTEND_TO_FULLSTACK.target_occupation_uri
        ) if req.relation_type == "essential"}
        already_mastered = {skill.skill_id for skill in request.learner.skills
                            if skill.proficiency >= analyser.essential_target}
        assert essentials - already_mastered <= scheduled

        # Unknown claims and conflicting reports cannot unlock a prerequisite.
        dependent, prerequisites = next(iter(plan.blocked_by.items()))
        uri = prerequisites[0]
        claims = [{"skill_id": uri, "label": graph.skills[uri]["preferredLabel"], "proficiency": level}
                  for level in (None, 0.95, 0.10)]
        payload["learner"]["skills"].extend(claims)
        conflicting = client.post("/v1/recommendation-plan", json=payload).json()
        assert uri in conflicting["blocked_by"][dependent]
        payload["learner"]["skills"][-3:] = claims[:2]
        known = client.post("/v1/recommendation-plan", json=payload).json()
        assert uri not in known["blocked_by"].get(dependent, [])


class TestServiceEndpoints:
    """Verifies HTTP endpoints against OpenAPI 3.1 contract specifications."""

    def test_wildcard_cors_is_for_anonymous_requests(self, client: TestClient) -> None:
        response = client.options("/v1/recommendations", headers={
            "Origin": "https://example.org",
            "Access-Control-Request-Method": "POST",
        })
        assert response.status_code == 200
        assert response.headers["access-control-allow-origin"] == "*"
        assert "access-control-allow-credentials" not in response.headers

    def test_serving_benchmark_matches_api_for_each_persona(self, client: TestClient, tmp_path) -> None:
        runner = BenchmarkRunner(output_dir=tmp_path)
        assert client.get("/health").json()["graph_input_sha256"] == runner.graph.input_sha256
        for persona in runner.personas:
            request = runner.request_for_persona(persona)
            benchmark = runner.path_engine.recommend(request)
            response = client.post("/v1/recommendations", json=request.model_dump(mode="json"))
            assert response.status_code == 200, persona.persona_id
            assert response.json()["learning_path"] == benchmark.model_dump(mode="json")["learning_path"], persona.persona_id

    def test_reports_unresolved_id_when_label_is_whitespace(self, client: TestClient) -> None:
        skill_id = "http://data.europa.eu/esco/skill/unknown"
        payload = load_fixture("valid_request_minimal.json")
        payload["learner"]["target"]["occupation_id"] = "http://data.europa.eu/esco/occupation/c40a2919-48a9-40ea-b506-1f34f693496d"
        payload["learner"]["skills"] = [{"skill_id": skill_id, "label": "   "}]

        response = client.post("/v1/recommendations", json=payload)

        assert response.status_code == 200
        assert response.json()["meta"]["unresolved_skills"] == [skill_id]

    def test_health_endpoint(self, client: TestClient) -> None:
        """GET /health must return 200 with service health and graph metadata."""
        resp = client.get("/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["service"] == "PathGraph AI Recommendation Service"
        assert data["occupations_count"] == 96
        assert data["skills_count"] == len(client.app.state.graph.skills)
        assert data["skills_count"] >= 14626
        assert "concepts.csv" in data["graph_input_sha256"]

    def test_recommendations_valid_full_fixture(self, client: TestClient) -> None:
        """POST /v1/recommendations with valid full fixture and real ESCO target must return 200."""
        payload = load_fixture("valid_request_full.json")
        # Ground to canonical Software Developer occupation
        payload["learner"]["target"]["occupation_id"] = "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1"
        resp = client.post("/v1/recommendations", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        res_model = RecommendationResponse.model_validate(data)
        assert len(res_model.learning_path) > 0
        assert res_model.meta.target_occupation_id == payload["learner"]["target"]["occupation_id"]

        # Check priorities are 1-indexed and contiguous
        for idx, item in enumerate(res_model.learning_path, start=1):
            assert item.priority == idx
            assert 0.0 <= item.gap <= 1.0
            assert 0.0 <= item.relevance <= 1.0
            assert len(item.reason_codes) >= 1
            assert len(item.reason) > 0

    def test_recommendations_valid_minimal_fixture(self, client: TestClient) -> None:
        """POST /v1/recommendations with minimal payload and real ESCO target must return 200."""
        payload = load_fixture("valid_request_minimal.json")
        # Ground to canonical Web Developer occupation
        payload["learner"]["target"]["occupation_id"] = "http://data.europa.eu/esco/occupation/c40a2919-48a9-40ea-b506-1f34f693496d"
        resp = client.post("/v1/recommendations", json=payload)
        assert resp.status_code == 200

        data = resp.json()
        res_model = RecommendationResponse.model_validate(data)
        assert len(res_model.learning_path) > 0

    def test_recommendations_raw_fixture_dummy_uri_returns_400(self, client: TestClient) -> None:
        """POST /v1/recommendations with raw valid_request_full.json (which contains placeholder URI 2512.1) returns 400."""
        payload = load_fixture("valid_request_full.json")
        resp = client.post("/v1/recommendations", json=payload)
        assert resp.status_code == 400
        err = ErrorResponse.model_validate(resp.json())
        assert err.code == "INVALID_TARGET_OCCUPATION"

    def test_recommendations_invalid_target_occupation_returns_400(self, client: TestClient) -> None:
        """POST /v1/recommendations with unknown occupation must return HTTP 400 with INVALID_TARGET_OCCUPATION."""
        payload = {
            "learner": {
                "skills": [],
                "target": {
                    "occupation_id": "http://data.europa.eu/esco/occupation/invalid_target_99999",
                },
            }
        }
        resp = client.post("/v1/recommendations", json=payload)
        assert resp.status_code == 400

        err = ErrorResponse.model_validate(resp.json())
        assert err.code == "INVALID_TARGET_OCCUPATION"
        assert "invalid_target_99999" not in err.message
        assert len(err.correlation_id) == 32

    def test_recommendations_unsupported_target_type_returns_400(self, client: TestClient) -> None:
        """POST /v1/recommendations with custom_goal target_type must return HTTP 400."""
        payload = {
            "learner": {
                "skills": [],
                "target": {
                    "occupation_id": "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1",
                    "target_type": "custom_goal",
                    "custom_goal": "Senior AI Architect",
                },
            }
        }
        resp = client.post("/v1/recommendations", json=payload)
        assert resp.status_code == 400

        err = ErrorResponse.model_validate(resp.json())
        assert err.code == "UNSUPPORTED_TARGET_TYPE"

    def test_recommendations_bad_proficiency_returns_422(self, client: TestClient) -> None:
        """POST /v1/recommendations with proficiency > 1.0 must return HTTP 422 with VALIDATION_ERROR."""
        payload = load_fixture("invalid_request_bad_proficiency.json")
        resp = client.post("/v1/recommendations", json=payload)
        assert resp.status_code == 422

        err = ErrorResponse.model_validate(resp.json())
        assert err.code == "VALIDATION_ERROR"
        assert err.details is not None
        assert len(err.details) >= 1
        assert "proficiency" in err.details[0].field

    def test_recommendations_missing_target_returns_422(self, client: TestClient) -> None:
        """POST /v1/recommendations with missing target must return HTTP 422 with VALIDATION_ERROR."""
        payload = load_fixture("invalid_request_missing_target.json")
        resp = client.post("/v1/recommendations", json=payload)
        assert resp.status_code == 422

        err = ErrorResponse.model_validate(resp.json())
        assert err.code == "VALIDATION_ERROR"
        assert err.details is not None
        assert len(err.details) >= 1
        assert "target" in err.details[0].field

    def test_v1_health_endpoint(self, client: TestClient) -> None:
        """GET /api/v1/health returns status, version, and component status."""
        resp = client.get("/api/v1/health")
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "healthy"
        assert data["app_name"] == "PathGraph AI Service"
        assert data["esco_data_available"] is True

    def test_v1_skills_extract_endpoint(self, client: TestClient) -> None:
        """CV text returns canonical skill identifiers without duplicate hits."""
        payload = {
            "text": "Technical skills: Python, SQL, Python",
        }
        resp = client.post("/api/v1/skills/extract", json=payload)
        assert resp.status_code == 200
        body = resp.json()
        assert body["total_extracted"] == 2
        assert [skill["uri"].split("/")[-1] for skill in body["extracted_skills"]] == [
            "ccd0a1d9-afda-43d9-b901-96344886e14d",
            "598de5b0-5b58-4ea7-8058-a4bc4d18c742",
        ]

    @pytest.mark.parametrize(
        "text", ["   \n", "Python\u0000SQL", "\ud800", "A" * 100_001, []],
        ids=["blank", "null-byte", "surrogate", "over-limit", "non-text"],
    )
    def test_v1_skills_extract_rejects_invalid_text(self, client: TestClient, text: Any) -> None:
        response = client.post(
            "/api/v1/skills/extract",
            content=json.dumps({"text": text}),
            headers={"Content-Type": "application/json"},
        )
        assert response.status_code == 422
        assert response.json()["code"] == "VALIDATION_ERROR"

    @pytest.mark.parametrize("proficiency", [[], {}, True, "unknown"])
    def test_recommendations_malformed_proficiency_is_validation_error(
        self, client: TestClient, proficiency: Any
    ) -> None:
        payload = load_fixture("valid_request_full.json")
        payload["learner"]["skills"][0]["proficiency"] = proficiency
        response = client.post("/v1/recommendations", json=payload)
        assert response.status_code == 422
        assert response.json()["details"][0]["field"] == "learner.skills[0].proficiency"

    def test_v1_skill_gap_analysis_endpoint(self, client: TestClient) -> None:
        """POST /api/v1/skills/gap-analysis performs gap analysis for an occupation."""
        payload = {
            "target_occupation_uri": "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1",
            "user_skill_uris": [
                "http://data.europa.eu/esco/skill/21d2f96d-35f7-4e3f-9745-c533d2dd6e97",
            ],
        }
        resp = client.post("/api/v1/skills/gap-analysis", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["target_occupation_uri"] == payload["target_occupation_uri"]
        assert len(data["matched_essential_skills"]) == 1
        missing = {row["skill_uri"] for row in data["missing_essential_skills"]}
        assert len(missing) == 41
        required = {"pg:skill/git", "pg:skill/data-structures", "pg:skill/refactoring",
                    "pg:skill/test-driven-development", "pg:skill/requirements-analysis"}
        aliases = client.app.state.graph.computing_aliases
        assert {aliases.get(skill, skill) for skill in required} <= missing

    def test_v1_learning_path_generate_endpoint(self, client: TestClient) -> None:
        """POST /api/v1/learning-path/generate orders missing skills topologically."""
        payload = {
            "target_occupation_uri": "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1",
            "missing_skill_uris": [
                "http://data.europa.eu/esco/skill/925463a7-d51f-4d5b-9f79-4d28cf30acde",
                "http://data.europa.eu/esco/skill/19a8293b-8e95-4de3-983f-77484079c389",
            ],
        }
        resp = client.post("/api/v1/learning-path/generate", json=payload)
        assert resp.status_code == 200
        data = resp.json()
        assert data["total_steps"] == 2
        assert len(data["steps"]) == 2

    def test_v1_learning_path_rejects_unknown_skill(self, client: TestClient) -> None:
        response = client.post("/api/v1/learning-path/generate", json={
            "target_occupation_uri": "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1",
            "missing_skill_uris": ["unknown-skill"],
        })
        assert response.status_code == 422

    def test_v1_learning_path_deduplicates_and_excludes_possessed(self, client: TestClient) -> None:
        java = "http://data.europa.eu/esco/skill/19a8293b-8e95-4de3-983f-77484079c389"
        sql = "http://data.europa.eu/esco/skill/598de5b0-5b58-4ea7-8058-a4bc4d18c742"
        response = client.post("/api/v1/learning-path/generate", json={
            "target_occupation_uri": "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1",
            "missing_skill_uris": [java, java, sql],
            "user_skill_uris": [sql],
        })
        assert response.status_code == 200
        assert [step["skill_uri"] for step in response.json()["steps"]] == [java]

    def test_v1_resources_return_exact_catalog_entries_in_path_order(self, client: TestClient) -> None:
        sql = "http://data.europa.eu/esco/skill/598de5b0-5b58-4ea7-8058-a4bc4d18c742"
        python = "http://data.europa.eu/esco/skill/ccd0a1d9-afda-43d9-b901-96344886e14d"
        uncovered = "http://data.europa.eu/esco/skill/21d2f96d-35f7-4e3f-9745-c533d2dd6e97"
        response = client.post("/api/v1/resources/recommendations", json={
            "skill_uris": [sql, uncovered, python, sql],
        })
        assert response.status_code == 200
        body = response.json()
        assert [item["skill_uri"] for item in body["resources"]] == [sql, python]
        assert all(item["url"].startswith("https://") for item in body["resources"])
        assert body["uncovered_skill_uris"] == [uncovered]

    def test_confirmed_cv_skill_flows_into_gap_and_recommendation(self, client: TestClient) -> None:
        occupation = "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1"
        extracted = client.post("/api/v1/skills/extract", json={"text": "Skills: computer programming"})
        assert extracted.status_code == 200
        skill, = extracted.json()["extracted_skills"]
        uri = skill["uri"]
        gaps = client.post("/api/v1/skills/gap-analysis", json={
            "target_occupation_uri": occupation,
            "user_skill_uris": [uri],
        })
        assert gaps.status_code == 200
        assert [match["skill_uri"] for match in gaps.json()["matched_essential_skills"]] == [uri]

        plan = client.post("/v1/recommendations", json={
            "learner": {
                "target": {"occupation_id": occupation},
                "skills": [{"skill_id": uri, "label": skill["label"], "proficiency": 0.9}],
            },
        })
        assert plan.status_code == 200
        assert uri not in {step["skill_id"] for step in plan.json()["learning_path"]}

