from fastapi.testclient import TestClient

from pathgraph_ai.api import service
from pathgraph_ai.domain.computing import AI_ENGINEER
from pathgraph_ai.embeddings.local_minilm import DenseCandidate
from pathgraph_ai.settings import settings
from tests.golden.two_track import collect, plan


def test_two_track_golden_invariants():
    with TestClient(service.create_app()) as client:
        journeys, _, sheet, _ = collect(client)
    assert len(journeys) == 12
    assert len(sheet) == 300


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


def test_featured_hard_prerequisites_require_evidence_and_exclude_products():
    from pathgraph_ai.domain.computing import RELEASE_TRACKS, product_prerequisite
    from pathgraph_ai.domain.prerequisite_review import has_independent_signals
    from tests.golden.two_track import hard_edge_signals

    with TestClient(service.create_app()) as client:
        graph = client.app.state.graph
        for track in RELEASE_TRACKS:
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

    lesson = {"basis": "instructional_logic", "citation_verified": "false"}
    citation = {"basis": "external_citation", "citation_verified": "false"}
    verified = {**citation, "citation_verified": "true"}
    assert not has_independent_signals([lesson, lesson, citation])
    assert not has_independent_signals([verified, verified])
    assert has_independent_signals([lesson, verified])
    assert has_independent_signals([lesson, {"basis": "definition", "citation_verified": "false"}])
