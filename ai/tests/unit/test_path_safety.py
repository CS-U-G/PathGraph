"""Regression cases for prerequisite admission and deterministic path ordering."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from pathgraph_ai.api.schemas import (
    LearnerProfile,
    LearnerSkill,
    RecommendationRequest,
    RecommendationTarget,
)
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.domain.prerequisites import PrerequisiteValidationError, load_prerequisites_csv
from pathgraph_ai.recommenders.path_engine import OrderingStrategy, PathEngine, PrerequisiteCycleError
from pathgraph_ai.recommenders.path_generator import LearningPathGenerator, PrerequisiteGraph


def _graph(*skills: str, required: tuple[str, ...]) -> CompetencyGraph:
    graph = CompetencyGraph()
    graph.occupations["occupation"] = {"preferredLabel": "Occupation"}
    graph.skills.update({uri: {"preferredLabel": uri} for uri in skills})
    for uri in required:
        graph.requirement_graph.add_edge("occupation", uri, relation_type="essential")
    return graph


def _recommend(engine: PathEngine, *skills: tuple[str, float], **kwargs):
    request = RecommendationRequest(
        learner=LearnerProfile(
            target=RecommendationTarget(occupation_id="occupation"),
            skills=[LearnerSkill(skill_id=uri, label=uri, proficiency=p) for uri, p in skills],
        )
    )
    return engine.recommend(request, **kwargs).learning_path


def test_mastered_intermediate_cuts_off_its_prerequisites():
    graph = _graph("foundation", "intermediate", "goal", required=("goal",))
    graph.prerequisite_graph.add_edges_from([("foundation", "intermediate"), ("intermediate", "goal")])
    steps = _recommend(PathEngine(graph), ("intermediate", 0.8))
    assert [step.skill_id for step in steps] == ["goal"]
    assert steps[0].prerequisite_satisfied


def test_duplicate_proficiency_is_conservative_and_order_independent():
    graph = _graph("foundation", "goal", required=("goal",))
    graph.prerequisite_graph.add_edge("foundation", "goal")
    engine = PathEngine(graph)
    first = _recommend(engine, ("goal", 0.2), ("goal", 0.9))
    second = _recommend(engine, ("goal", 0.9), ("goal", 0.2))
    assert first == second
    assert [step.skill_id for step in first] == ["foundation", "goal"]
    assert first[-1].gap == pytest.approx(0.55)


def test_prerequisite_gap_accounts_for_existing_proficiency():
    graph = _graph("foundation", "goal", required=("goal",))
    graph.prerequisite_graph.add_edge("foundation", "goal")
    steps = _recommend(PathEngine(graph), ("foundation", 0.3))
    assert steps[0].skill_id == "foundation"
    assert steps[0].gap == pytest.approx(0.2)


@pytest.mark.parametrize(
    ("strategy", "b_cluster", "c_cluster"),
    [(OrderingStrategy.BLOCKING, "cluster-b", "cluster-a"), (OrderingStrategy.INTERLEAVED, "cluster-a", "cluster-b")],
)
def test_cluster_priority_is_recalculated_for_skills_already_ready(strategy, b_cluster, c_cluster):
    graph = _graph("a", "b", "c", required=("a", "b", "c"))
    graph.taxonomy_graph.add_edges_from([("a", "cluster-a"), ("b", b_cluster), ("c", c_cluster)])
    steps = _recommend(PathEngine(graph), strategy=strategy)
    assert [step.skill_id for step in steps] == ["a", "c", "b"]


def test_unknown_prerequisite_is_rejected_instead_of_recommended():
    graph = _graph("goal", required=("goal",))
    graph.prerequisite_graph.add_edge("unknown", "goal")
    with pytest.raises(PrerequisiteValidationError, match="unknown"):
        _recommend(PathEngine(graph))


def test_path_engine_rejects_self_loop_on_an_unmet_skill():
    graph = _graph("goal", required=("goal",))
    graph.prerequisite_graph.add_edge("goal", "goal")
    with pytest.raises(PrerequisiteCycleError, match=r"\['goal'\]"):
        _recommend(PathEngine(graph))


def test_uncapped_path_keeps_essential_skills_beyond_the_legacy_limit():
    essentials = tuple(f"skill-{i:02d}" for i in range(51))
    graph = _graph(*essentials, required=essentials)
    assert len(_recommend(PathEngine(graph))) == 50
    assert {step.skill_id for step in _recommend(PathEngine(graph, max_path_length=None))} == set(essentials)


def test_soft_clustering_preserves_the_essential_tier():
    graph = _graph("foundation", "goal", "elective", required=("goal",))
    graph.prerequisite_graph.add_edge("foundation", "goal")
    graph.requirement_graph.add_edge("occupation", "elective", relation_type="optional")
    steps = _recommend(PathEngine(graph, enable_soft_fallback=True, essential_first=True))
    assert [step.skill_id for step in steps] == ["foundation", "goal", "elective"]


def test_legacy_generator_prioritizes_essential_when_newly_ready():
    graph = PrerequisiteGraph()
    graph.add_prerequisite("a", "b")
    missing = [
        {"skillUri": "a", "relationType": "essential"},
        {"skillUri": "b", "relationType": "essential"},
        {"skillUri": "c", "relationType": "optional"},
    ]
    path = LearningPathGenerator(graph).generate_path("occ", "Occupation", missing)
    assert [step.skill_uri for step in path.steps] == ["a", "b", "c"]


@pytest.fixture
def processed(tmp_path: Path) -> Path:
    for filename, data in {
        "occupations.json": [{"conceptUri": "occupation"}],
        "skills.json": [{"conceptUri": uri} for uri in "abcde"],
        "occupation_skill_edges.json": [],
    }.items():
        (tmp_path / filename).write_text(json.dumps(data), encoding="utf-8")
    return tmp_path


_CSV_HEADER = "prerequisite_skill_uri,target_skill_uri,relation_type,provenance,confidence,evidence_source,reviewer\n"


def test_only_reviewed_strict_edges_are_enforced_in_reviewed_mode(processed: Path):
    seeds = processed / "prerequisites.csv"
    seeds.write_text(
        _CSV_HEADER
        + "a,b,strict,manual,0.9,course-curriculum,Reviewer\n"
        + "b,c,recommended,manual,0.9,course-curriculum,Reviewer\n"
        + "a,c,strict,inferred,0.9,proposal,\n"
        + "b,d,strict,manual,0.9,course-curriculum,\n"
        + "d,e,strict,validated,0.9,,Reviewer\n",
        encoding="utf-8",
    )
    reviewed = CompetencyGraph.from_processed_data(processed, seeds, include_inferred_prerequisites=False)
    research = CompetencyGraph.from_processed_data(processed, seeds)
    assert set(reviewed.prerequisite_graph.edges) == {("a", "b")}
    assert set(research.prerequisite_graph.edges) == {("a", "b"), ("a", "c")}


def test_reviewed_prerequisite_cycle_is_rejected_when_loading_graph(processed: Path):
    seeds = processed / "prerequisites.csv"
    seeds.write_text(
        _CSV_HEADER
        + "a,b,strict,manual,0.9,curriculum,Reviewer\n"
        + "b,c,strict,manual,0.9,curriculum,Reviewer\n"
        + "c,a,strict,manual,0.9,curriculum,Reviewer\n",
        encoding="utf-8",
    )
    with pytest.raises(PrerequisiteValidationError, match="cycle"):
        CompetencyGraph.from_processed_data(processed, seeds, include_inferred_prerequisites=False)


def test_truncated_prerequisite_row_is_a_validation_error(tmp_path: Path):
    seeds = tmp_path / "prerequisites.csv"
    seeds.write_text(_CSV_HEADER + "a,b,strict,manual,0.9\n", encoding="utf-8")
    with pytest.raises(PrerequisiteValidationError, match="Line 2"):
        load_prerequisites_csv(seeds, {"a", "b"})
