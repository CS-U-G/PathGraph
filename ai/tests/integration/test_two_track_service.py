from fastapi.testclient import TestClient

from pathgraph_ai.api import service
from pathgraph_ai.domain.computing import AI_ENGINEER, FULL_STACK
from pathgraph_ai.embeddings.local_minilm import DenseCandidate
from pathgraph_ai.settings import settings
from tests.golden.two_track import collect, ordering_checks, plan


def test_two_track_golden_invariants():
    with TestClient(service.create_app()) as client:
        journeys, _, sheet, _ = collect(client)
        graph = client.app.state.graph

    assert len(journeys) == 12
    assert len(sheet) == 300
    assert len(graph.r6a_demotions) == 23
    checks = ordering_checks(graph, journeys)
    assert all(not failures for _, failures in checks.values()), checks
    assert all(count > 0 for count, _ in checks.values())
    step_labels = [{label for _, label in journey["steps"]} for journey in journeys.values()]
    assert any({"HTML", "Responsive web design"} <= labels for labels in step_labels)
    assert any({"pandas", "Data validation"} <= labels for labels in step_labels)


def test_dense_suggestion_needs_confirmation(monkeypatch):
    label = "custom-statistical-toolkit-name"
    expected_skill = "pg:skill/model-evaluation"

    class StubLinker:
        def __init__(self, resolver, encoder):
            pass

        def suggest(self, query, lexical):
            assert query == label and not lexical.can_carry_proficiency
            return DenseCandidate(expected_skill, "Model evaluation", 0.87)

    monkeypatch.setattr(settings, "local_minilm_enabled", True)
    monkeypatch.setattr(service, "load_local_minilm", object)
    monkeypatch.setattr(service, "ExperimentalSkillLinker", StubLinker)
    with TestClient(service.create_app()) as client:
        request = [{"label": label, "proficiency": 0.9}]
        response = plan(client, AI_ENGINEER, request)["curriculum"]
        assert response["meta"]["unresolved_skills"] == [label]
        assert response["meta"]["skill_suggestions"][0]["skill_id"] == expected_skill
        assert expected_skill in {step["skill_id"] for step in response["learning_path"]}
        confirmed = plan(client, AI_ENGINEER, [{"label": "Model evaluation", "skill_id": expected_skill,
                                              "proficiency": 0.9}])["curriculum"]
        assert not confirmed["meta"]["skill_suggestions"]
        assert expected_skill not in {step["skill_id"] for step in confirmed["learning_path"]}


def test_study_now_uses_different_ready_work_for_frontend_and_backend_learners(monkeypatch):
    monkeypatch.setattr(settings, "next_step_policy", "prerequisite-v2")
    with TestClient(service.create_app()) as client:
        frontend = plan(client, FULL_STACK, [{"label": label, "proficiency": 0.9}
                                             for label in ("HTML", "CSS", "JavaScript", "React")])
        backend = plan(client, FULL_STACK, [{"label": label, "proficiency": 0.9}
                                            for label in ("computer programming", "Node.js", "SQL", "REST API")])
    frontend_labels = {step["label"] for step in frontend["next_steps"]}
    backend_labels = {step["label"] for step in backend["next_steps"]}
    assert not frontend_labels.intersection({"HTML", "CSS", "JavaScript", "React"})
    assert "HTML" in backend_labels
    assert len(frontend_labels ^ backend_labels) >= 4
    for response in (frontend, backend):
        assert response["policy"] == "prerequisite-v2"
        assert not response["curriculum"]["meta"]["omitted_essential_skill_ids"]
        assert all("Prioritized for study now because" in step["reason"] for step in response["next_steps"])


def test_featured_hard_prerequisites_require_evidence_and_exclude_products():
    from pathgraph_ai.domain.computing import RELEASE_TRACKS, SCOPED_TRACKS, product_prerequisite
    from pathgraph_ai.domain.prerequisite_review import has_independent_signals
    from tests.golden.two_track import hard_edge_signals

    assert RELEASE_TRACKS <= SCOPED_TRACKS
    with TestClient(service.create_app()) as client:
        graph = client.app.state.graph
        for track in SCOPED_TRACKS:
            for dependent in graph.skills:
                hard = set(graph.hard_predecessors(dependent, track))
                for group in graph.alternative_prerequisites.get(dependent, {}):
                    members = graph.alternative_members(dependent, group, track)
                    hard.update(u for u, edge in members.items() if edge["edge_tier"] <= settings.edge_min_tier)
                for prerequisite in hard:
                    skill = graph.skills[prerequisite]
                    assert skill.get("computing_type") not in {"tool", "framework", "library"}
                    assert not product_prerequisite(skill)
                    key = (graph._scope(track), prerequisite, dependent)
                    assert has_independent_signals(graph.hard_edge_signals.get(key, ())), key
        assert {row[0] for row in hard_edge_signals(client)} == {"ai", "full-stack"}


def test_unverified_citations_and_repeated_bases_do_not_corroborate():
    from pathgraph_ai.domain.prerequisite_review import has_independent_signals

    lesson = {"basis": "machine_authored_instructional_logic", "citation_verified": "false"}
    citation = {"basis": "external_citation", "citation_verified": "false"}
    unproven = {**citation, "citation_verified": "true", "citation": "https://example.org"}
    verified = {**unproven, "fetched_at": "2026-11-28T12:00:00+00:00",
                "http_status": "200", "page_title": "Test page"}
    for field in ("fetched_at", "http_status", "page_title"):
        assert not has_independent_signals([lesson, {**verified, field: ""}])
    assert not has_independent_signals([lesson, unproven])
    assert not has_independent_signals([lesson, lesson, citation])
    assert not has_independent_signals([verified, verified])
    assert has_independent_signals([lesson, verified])
    assert has_independent_signals([lesson, {"basis": "machine_authored_definition", "citation_verified": "false"}])
