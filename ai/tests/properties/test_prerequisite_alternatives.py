from fastapi.testclient import TestClient

from pathgraph_ai.api.schemas import (
    LearnerProfile, LearnerSkill, RecommendationRequest, RecommendationTarget,
)
from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.recommenders.path_engine import PathEngine
from tests.golden.run import request_plan


def test_hard_group_schedules_one_member_and_either_can_unlock_target():
    graph = CompetencyGraph()
    graph.occupations["occupation"] = {"preferredLabel": "Occupation"}
    graph.skills.update({uri: {"preferredLabel": uri} for uri in ("a", "b", "goal")})
    graph.prerequisite_graph.add_nodes_from(graph.skills)
    graph.requirement_graph.add_edge("occupation", "goal", relation_type="essential")
    graph.alternative_prerequisites["goal"] = {"one-of": {
        uri: {"edge_tier": "T1", "provenance": "machine_authored", "notes": "A test option."}
        for uri in ("a", "b")
    }}
    engine = PathEngine(graph)

    def recommend(*known):
        return engine.recommend_plan(RecommendationRequest(learner=LearnerProfile(
            target=RecommendationTarget(occupation_id="occupation"),
            skills=[LearnerSkill(skill_id=u, label=u, proficiency=1) for u in known],
        )))

    beginner = recommend()
    assert [step.skill_id for step in beginner.curriculum.learning_path] == ["a", "goal"]
    assert beginner.blocked_by == {"goal": ["a"]}
    assert beginner.prerequisite_edges_checked == 1
    assert [step.skill_uri for step in engine.sequence_explicit("occupation", {"goal"}, set()).steps] == ["a", "goal"]
    for known in ("a", "b"):
        proficient = recommend(known)
        assert [step.skill_id for step in proficient.curriculum.learning_path] == ["goal"]
        assert [step.skill_id for step in proficient.next_steps] == ["goal"]
        assert not proficient.blocked_by
        assert all(edge.group_satisfied for edge in proficient.prerequisite_edges)
        assert [edge.prerequisite_skill_id for edge in proficient.prerequisite_edges if edge.selected] == [known]


def test_serving_groups_are_advisory_and_accept_either_platform():
    with TestClient(create_app()) as client:
        graph = client.app.state.graph
        uri = next(u for u, row in graph.occupations.items() if row["preferredLabel"] == "ICT system administrator")
        for platform in ("Linux", "Windows Server"):
            plan = request_plan(client, uri, [{"label": platform, "proficiency": 0.9}])
            edges = [row for row in plan["prerequisite_edges"] if row["group_id"] == "logging-platform"]
            assert len(edges) == 2
            assert all(row["group_satisfied"] and not row["hard"] for row in edges)
            assert sum(row["selected"] for row in edges) == 1
