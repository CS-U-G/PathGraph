from csv import DictReader

import pytest
from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import FULL_STACK, MOBILE_DEVELOPER, SOFTWARE_DEVELOPER, SPECIALIZATIONS, WEB_DEVELOPER
from pathgraph_ai.settings import settings


@pytest.fixture(scope="module")
def client():
    with TestClient(create_app()) as service:
        yield service


def test_featured_paths_preserve_raw_esco_requirements(client):
    graph = client.app.state.graph
    with (settings.raw_data_dir / "occupations_en.csv").open(encoding="utf-8-sig", newline="") as stream:
        raw_labels = {row["conceptUri"]: row["preferredLabel"] for row in DictReader(stream)}
    with (settings.raw_data_dir / "occupationSkillRelations_en.csv").open(encoding="utf-8-sig", newline="") as stream:
        raw_links = {(row["occupationUri"], row["skillUri"]): row["relationType"] for row in DictReader(stream)
                     if row["occupationUri"] in SPECIALIZATIONS}
    assert client.get("/health").json()["featured_careers"] == [
        {"id": uri, "label": label} for uri, (label, _, _) in SPECIALIZATIONS.items()
    ]
    for uri, (_, label, track) in SPECIALIZATIONS.items():
        assert raw_labels[uri] == label
        assert graph.source_track_skills[track] == {skill for role, skill in raw_links if role == uri}
        for skill, edge in graph.requirement_graph[uri].items():
            assert edge.get("esco_relation") == raw_links.get((uri, skill))
        response = client.post("/v1/recommendation-plan", json={"learner": {"target": {"occupation_id": uri}}})
        response.raise_for_status()
        steps = response.json()["curriculum"]["learning_path"]
        assert {skill for (role, skill), relation in raw_links.items() if role == uri and relation == "essential"} <= {
            step["skill_id"] for step in steps
        }


def test_retired_saved_target_on_each_endpoint(client):
    base = {"target_occupation_uri": FULL_STACK}
    payload = {"learner": {"target": {"occupation_id": FULL_STACK, "stack": "python-django"}}}
    for path, body in (
        ("/v1/recommendation-plan", payload), ("/v1/recommendations", payload),
        ("/api/v1/skills/gap-analysis", base),
        ("/api/v1/learning-path/generate", {**base, "missing_skill_uris": ["pg:skill/git"]}),
    ):
        response = client.post(path, json=body)
        assert response.status_code == 400
        assert response.json()["code"] == "INVALID_TARGET_OCCUPATION"
        assert "Full-Stack Developer has been retired" in response.json()["message"]
    response = client.post("/v1/recommendation-plan", json={"learner": {"target": {"occupation_id": WEB_DEVELOPER}}})
    assert response.status_code == 200


def test_mobile_curriculum_adapts_to_verified_programming(client):
    target = {"occupation_id": MOBILE_DEVELOPER}
    beginner = client.post("/v1/recommendation-plan", json={"learner": {"target": target}}).json()
    steps = beginner["curriculum"]["learning_path"]
    positions = {step["label"]: i for i, step in enumerate(steps)}
    assert "HTML" not in positions and "CSS" not in positions
    assert positions["Dart"] < positions["Flutter"] and "JavaScript" not in positions
    assert positions["mobile operating systems"] < positions["Mobile app lifecycle"] < positions["Mobile app state management"]
    state = steps[positions["Mobile app state management"]]
    assert state["why_now"] == "Suggested after Mobile app lifecycle."
    assert "pg:skill/mobile-app-lifecycle" not in beginner["blocked_by"].get(state["skill_id"], [])
    resources = client.post("/api/v1/resources/recommendations", json={"skill_uris": [state["skill_id"]]})
    resources.raise_for_status()
    assert resources.json()["resources"][0]["url"] == "https://docs.flutter.dev/data-and-backend/state-mgmt"
    release = steps[positions["Mobile app release"]]
    assert positions["Software testing"] < positions["Mobile app release"]
    assert release["why_now"] == "Suggested after Software testing."
    assert any(edge["prerequisite_skill_id"] == "pg:skill/software-testing"
               and edge["target_skill_id"] == release["skill_id"] and not edge["hard"]
               for edge in beginner["prerequisite_edges"])
    experienced = client.post("/v1/recommendation-plan", json={"learner": {"target": target, "skills": [
        {"label": label, "proficiency": 0.9} for label in ("computer programming", "Variables", "Control flow", "Functions", "Dart")
    ]}}).json()
    assert not {"computer programming", "Dart"} & {step["label"] for step in experienced["curriculum"]["learning_path"]}
    assert "Data structures" in {step["label"] for step in experienced["next_steps"]}


@pytest.mark.parametrize(("profile", "included", "excluded"), [
    ("I know Python but have never implemented a machine learning model.", "Python (computer programming)", "machine learning"),
    ("I used Flutter in two university projects, but I struggle with state management.", "Flutter", "Mobile app state management"),
    ("I know Java and SQL, although I have little experience with unit testing.", "Java", "perform software unit testing"),
])
def test_cv_extracts_positive_claim_and_abstains_on_negative_mention(client, profile, included, excluded):
    response = client.post("/api/v1/skills/extract", json={"context": "cv", "text": profile})
    response.raise_for_status()
    labels = {row["label"] for row in response.json()["extracted_skills"]}
    assert included in labels
    assert excluded not in labels


@pytest.mark.parametrize(("profile", "expected"), [
    ("I know SQL, though I've never written unit tests.", {"SQL"}),
    ("I haven't written unit tests, and I know SQL.", {"SQL"}),
    ("My teammate handled state management, and I built screens with Flutter.", {"Flutter"}),
    ("My teammate handled state management, I built screens with Flutter.", {"Flutter"}),
    ("I understand neural networks theoretically but cannot train a deep learning model.", {"Neural networks"}),
    ("I can explain neural networks, but I haven't trained a deep learning model.", {"Neural networks"}),
    ("I built a React Native app but have never used Flutter.", {"React Native"}),
    ("I used SQL two years ago, and I would need a refresher.", {"SQL"}),
    ("I know not only Java but also JavaScript.", {"Java", "JavaScript"}),
    ("I watched a tutorial on Flutter while I built an API in Python.", {"Python (computer programming)"}),
    ("My team handled state management, while I used Flutter.", {"Flutter"}),
    ("I intend to try Flutter, and I used SQL last year.", {"SQL"}),
])
def test_cv_mentions_respect_attribution_and_technology_identity(client, profile, expected):
    response = client.post("/api/v1/skills/extract", json={"context": "cv", "text": profile})
    response.raise_for_status()
    assert {row["label"] for row in response.json()["extracted_skills"]} == expected


@pytest.mark.parametrize("low", [0.2, 0.6])
def test_conflicting_scores_request_confirmation_without_unlocking_dependents(client, low):
    def plan(levels):
        response = client.post("/v1/recommendation-plan", json={"learner": {
            "target": {"occupation_id": MOBILE_DEVELOPER},
            "skills": [{"label": "computer programming", "proficiency": level} for level in levels],
        }})
        response.raise_for_status()
        return response.json()

    before, reversed_order, confirmed = plan([0.9, low]), plan([low, 0.9]), plan([0.9])
    check, = before["curriculum"]["meta"]["quick_checks"]
    assert check["instruction"].startswith("You entered conflicting levels")
    assert check["skill_id"] in before["blocked_by"]["pg:skill/data-structures"]
    assert check["skill_id"] in {step["skill_id"] for step in before["curriculum"]["learning_path"]}
    assert check["skill_id"] not in {step["skill_id"] for step in before["next_steps"]}
    assert before["blocked_by"] == reversed_order["blocked_by"]
    assert before["next_steps"] == reversed_order["next_steps"]
    assert before["curriculum"]["meta"]["quick_checks"] == reversed_order["curriculum"]["meta"]["quick_checks"]
    assert not confirmed["curriculum"]["meta"]["quick_checks"]
    assert "pg:skill/data-structures" not in confirmed["blocked_by"]


def test_switching_to_mobile_keeps_distinct_platform_skills(client):
    graph = client.app.state.graph
    sql = graph.computing_aliases["pg:skill/sql"]
    persistence = "pg:skill/mobile-app-persistence"
    testing = "pg:skill/software-testing"
    programming = graph.computing_aliases["pg:skill/computer-programming"]

    def plan(occupation, sql_source):
        response = client.post("/v1/recommendation-plan", json={"learner": {
            "target": {"occupation_id": occupation}, "skills": [
                {"label": "computer programming", "skill_id": programming, "proficiency": 0.95},
                {"label": "Software testing", "skill_id": testing, "proficiency": 0.95},
                {"label": "SQL", "skill_id": sql, "proficiency": 0.95, "source": sql_source},
            ],
        }})
        response.raise_for_status()
        return response.json()

    before = plan(SOFTWARE_DEVELOPER, "declared")
    transfer = plan(MOBILE_DEVELOPER, "declared")
    exposure = plan(MOBILE_DEVELOPER, "cv_mention")
    for result in (before, transfer):
        assert not {programming, testing} & {step["skill_id"] for step in result["curriculum"]["learning_path"]}
    transfer_steps = {step["skill_id"]: step for step in transfer["curriculum"]["learning_path"]}
    exposure_steps = {step["skill_id"]: step for step in exposure["curriculum"]["learning_path"]}
    assert "Apply your SQL knowledge" in transfer_steps[persistence]["why_now"]
    assert "Apply your SQL knowledge" not in exposure_steps[persistence]["why_now"]
    assert sql not in transfer["blocked_by"].get(persistence, [])


def test_software_only_blocks_study_on_scoped_prerequisites(client):
    graph = client.app.state.graph
    sql = graph.computing_aliases["pg:skill/sql"]
    programming = graph.computing_aliases["pg:skill/computer-programming"]
    testing = graph.computing_aliases["pg:skill/unit-testing"]
    relational = "pg:skill/relational-databases"
    response = client.post("/v1/recommendation-plan", json={"learner": {
        "target": {"occupation_id": SOFTWARE_DEVELOPER},
        "skills": [{"label": "C#", "proficiency": 0.9}],
    }})
    response.raise_for_status()
    plan = response.json()
    assert sql in {step["skill_id"] for step in plan["curriculum"]["learning_path"]}
    assert relational not in plan["blocked_by"].get(sql, [])
    assert graph.advisory_predecessors(sql, "software")[relational]["edge_tier"] == "T2"
    assert programming in plan["blocked_by"][testing]
    selected, = [edge for edge in plan["prerequisite_edges"]
                 if edge["group_id"] == "first-language-data-structures" and edge["selected"]]
    assert selected["prerequisite_label"] == "C#"
    assert selected["hard"] and selected["group_satisfied"]


@pytest.mark.parametrize(("occupation", "earlier", "later"), [
    (MOBILE_DEVELOPER, "pg:skill/http", "pg:skill/api-security"),
    (SOFTWARE_DEVELOPER, "pg:skill/unit-testing", "pg:skill/integration-testing"),
])
def test_published_preparation_guides_order_without_blocking(client, occupation, earlier, later):
    response = client.post("/v1/recommendation-plan", json={"learner": {"target": {"occupation_id": occupation}}})
    response.raise_for_status()
    plan = response.json()
    order = [step["skill_id"] for step in plan["curriculum"]["learning_path"]]
    graph = client.app.state.graph
    earlier, later = (graph.computing_aliases.get(uri, uri) for uri in (earlier, later))
    edge, = [row for row in plan["prerequisite_edges"]
             if row["prerequisite_skill_id"] == earlier and row["target_skill_id"] == later]
    assert not edge["hard"] and edge["evidence_label"] == "machine_authored"
    assert order.index(earlier) < order.index(later)
    assert earlier not in plan["blocked_by"].get(later, [])
