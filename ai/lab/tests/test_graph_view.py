"""Checks the inspector against the real competency graph and path engine."""

from dataclasses import asdict

from lab.graph_view import build_graph_view
from pathgraph_ai.api.schemas import (
    LearnerProfile,
    LearnerSkill,
    RecommendationRequest,
    RecommendationTarget,
)
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.recommenders.gap_analyser import GapAnalyser, LearnerCompetency
from pathgraph_ai.recommenders.path_engine import PathEngine


def _scenario() -> tuple[CompetencyGraph, list[dict], list[dict], list[str]]:
    graph = CompetencyGraph()
    graph.occupations["role"] = {"preferredLabel": "Role"}
    graph.skills.update({uri: {"preferredLabel": uri.title()} for uri in (
        "foundation", "known", "bridge", "goal", "elective",
    )})
    graph.requirement_graph.add_edge("role", "goal", relation_type="essential")
    graph.requirement_graph.add_edge("role", "elective", relation_type="optional")
    graph.prerequisite_graph.add_edges_from([
        ("foundation", "known"), ("known", "bridge"), ("bridge", "goal"),
    ], provenance="validated", relation_type="strict", confidence=0.9)
    gaps = GapAnalyser(graph).analyse_target("role", {"known": LearnerCompetency("known", 0.8)})
    request = RecommendationRequest(learner=LearnerProfile(
        target=RecommendationTarget(occupation_id="role"),
        skills=[LearnerSkill(skill_id="known", label="Known", proficiency=0.8)],
    ))
    path = PathEngine(graph, max_optional_skills=0).recommend(request).learning_path
    learner = [{"skill_id": "known", "proficiency": 0.8, "prerequisite_satisfied": True}]
    return graph, [asdict(gap) for gap in gaps], learner, [step.skill_id for step in path]


def test_displays_real_edge_directions_and_respects_satisfied_prerequisite_cutoff():
    graph, gaps, learner, sequence = _scenario()
    figure, report = build_graph_view(graph, gaps, learner, sequence)

    assert sequence == ["bridge", "goal"]
    assert report["strict_graph_edges"] == 3
    assert report["visible_edges"] == 2
    assert report["visible_is_dag"] is True
    assert report["topological_order"] == ["known", "bridge", "goal"]
    assert report["missing_prerequisites_by_skill"] == {"goal": ["bridge"]}
    assert report["sequence_steps_with_prerequisites"] == 2
    assert report["sequence_prerequisites_compliant"] is True
    assert report["sequence_prerequisite_violations"] == []
    assert {(edge["prerequisite_id"], edge["dependent_id"], edge["provenance"])
            for edge in report["edges"]} == {
                ("known", "bridge", "validated"), ("bridge", "goal", "validated"),
            }
    assert {row["skill_id"] for row in report["nodes"]} == {"known", "bridge", "goal"}
    assert len(figure.layout.annotations) == report["visible_edges"]


def test_target_scope_and_sequence_violation_are_explicit():
    graph, gaps, learner, sequence = _scenario()
    _, report = build_graph_view(graph, gaps, learner, sequence[::-1], scope="target")

    nodes = {row["skill_id"]: row for row in report["nodes"]}
    assert nodes["elective"]["requirement"] == "optional"
    assert nodes["goal"]["selected_step"] == 1
    assert nodes["bridge"]["missing_prerequisite"] is True
    assert nodes["known"]["existing_competency"] is True
    assert report["sequence_prerequisites_compliant"] is False
    assert report["sequence_prerequisite_violations"] == [
        {"step": 1, "prerequisite": "bridge", "dependent": "goal", "reason": "late"},
    ]


def test_cycle_is_reported_from_edges_and_suppresses_topological_order():
    graph, gaps, learner, sequence = _scenario()
    graph.prerequisite_graph.add_edge("goal", "bridge", relation_type="strict")
    _, report = build_graph_view(graph, gaps, learner, sequence)

    assert report["strict_graph_is_dag"] is False
    assert report["visible_is_dag"] is False
    assert report["cycle_components"] == [["bridge", "goal"]]
    assert report["topological_order"] is None


def test_no_documented_edges_reports_a_data_limitation():
    graph, gaps, learner, _ = _scenario()
    graph.prerequisite_graph.clear_edges()
    figure, report = build_graph_view(graph, gaps, learner, ["goal"])

    assert report["strict_graph_is_dag"] is True
    assert report["strict_graph_edges"] == 0
    assert report["sequence_prerequisites_compliant"] is None
    assert not figure.layout.annotations
    assert report["warnings"]
