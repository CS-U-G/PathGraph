from pathlib import Path

import pytest

from lab import pipeline
from lab.graph_view import build_graph_view
from pathgraph_ai.api.schemas import (
    LearnerProfile,
    LearnerSkill,
    RecommendationRequest,
    RecommendationTarget,
)
from pathgraph_ai.domain.computing import AI_ENGINEER, MOBILE_DEVELOPER, SOFTWARE_DEVELOPER
from pathgraph_ai.recommenders.path_engine import PathEngine
from pathgraph_ai.settings import settings


@pytest.fixture(scope="module")
def runtime() -> pipeline.Runtime:
    if not (settings.processed_data_dir / "occupations.json").is_file():
        pytest.skip("The checkout has no processed ESCO dataset")
    return pipeline.load_runtime()


def test_path_matches_the_service_engine(runtime: pipeline.Runtime) -> None:
    target = next(uri for label, uri in pipeline.occupation_choices() if label == "web developer")
    result = pipeline.run_pipeline(target, "Python|0.7\nPython|0.4\nthis input will not match")
    assert result["error"] is None
    python = runtime.resolver.resolve("Python")
    assert result["learner"][0]["proficiency"] == 0.4
    assert result["extraction"]["manual"][-1]["status"] == "UNRESOLVED"
    request = RecommendationRequest(learner=LearnerProfile(
        target=RecommendationTarget(occupation_id=target),
        skills=[LearnerSkill(skill_id=python.skill_uri, label="Python", proficiency=0.4)],
    ))
    expected = PathEngine(runtime.graph, max_path_length=None).recommend(request)
    assert expected.model_dump(mode="json")["learning_path"] == result["recommendation"]["learning_path"]
    assert result["gaps"]
    assert any(row["name"] == "Gap analysis" and row["status"] == "complete" for row in result["stages"])


def test_ranked_candidates_respect_the_graph(runtime: pipeline.Runtime) -> None:
    if not runtime.prerequisites_path.is_file():
        pytest.skip("The checkout has no PathGraph prerequisite seed file")
    target = next(uri for label, uri in pipeline.occupation_choices() if label == "web developer")
    result = pipeline.run_pipeline(target, include_inferred=True)
    assert result["error"] is None
    assert result["configuration"]["prerequisite_edge_count"] > 0
    assert result["path_metrics"]["prerequisite_checks"] > 0
    assert result["candidates"] and result["candidates"][0]["selected"]
    scheduled = {row["skill_id"] for row in result["recommendation"]["learning_path"]}
    for candidate in result["candidates"]:
        assert set(candidate["skill_ids"]) == scheduled
        assert candidate["prerequisite_violations"] == []
        assert set(candidate["scores"]) == {
            "goal_alignment", "gap_reduction", "difficulty_smoothness",
            "time_budget_fit", "category_continuity", "composite_score",
        }
    assert pipeline.run_pipeline(target, include_inferred=True)["candidates"] == result["candidates"]


@pytest.mark.parametrize(("occupation", "before", "after"), [
    (AI_ENGINEER, "pg:skill/data-validation", "pg:skill/feature-engineering"),
    (MOBILE_DEVELOPER, "pg:skill/computer-programming", "pg:skill/data-structures"),
    (SOFTWARE_DEVELOPER, "pg:skill/python", "pg:skill/data-structures"),
], ids=["ai", "mobile", "software"])
def test_featured_lab_metrics_follow_planner_prerequisites(runtime, occupation, before, after):
    graph = runtime.graph
    track = graph.occupation_tracks[occupation]
    before, after = (graph.computing_aliases[uri] for uri in (before, after))
    result = pipeline.run_pipeline(occupation)
    assert result["error"] is None
    metrics = result["path_metrics"]
    assert metrics["prerequisite_checks"] == result["study_options"]["prerequisite_edges_checked"] > 0
    assert metrics["prerequisite_violations"] == []
    assert result["candidates"]
    assert all(candidate["prerequisite_checks"] == metrics["prerequisite_checks"]
               and not candidate["prerequisite_violations"] for candidate in result["candidates"])

    for sequence, reason in (([after], "absent"), ([after, before], "late")):
        violations = pipeline.check_sequence_prerequisites(graph, sequence, set(), track)
        assert {"step": 1, "prerequisite": before, "dependent": after, "reason": reason} in violations
        _, report = build_graph_view(graph, [], [], sequence, track=track)
        assert report["sequence_prerequisite_violations"] == violations
    if occupation == SOFTWARE_DEVELOPER:
        sql = graph.computing_aliases["pg:skill/sql"]
        assert "pg:skill/relational-databases" in graph.advisory_predecessors(sql, track)
        assert pipeline.check_sequence_prerequisites(graph, [sql], set(), track) == []


def test_software_diagnostics_honor_a_confirmed_language_alternative(runtime):
    result = pipeline.run_pipeline(SOFTWARE_DEVELOPER, "C#|0.9")
    assert result["error"] is None
    confirmed, = result["learner"]
    assert confirmed["prerequisite_satisfied"] is True
    graph = runtime.graph
    _, report = build_graph_view(graph, [], [confirmed], ["pg:skill/data-structures"], track="software")
    edge, = report["edges"]
    assert edge["prerequisite_id"] == graph.computing_aliases["pg:skill/c-sharp"]
    assert report["sequence_prerequisite_violations"] == []


def test_disputed_level_above_prerequisite_threshold_remains_unconfirmed(runtime):
    result = pipeline.run_pipeline(MOBILE_DEVELOPER, "computer programming|0.9\ncomputer programming|0.6")
    assert result["error"] is None
    learner, = result["learner"]
    assert learner["prerequisite_satisfied"] is False
    assert learner["skill_id"] in result["study_options"]["blocked_by"]["pg:skill/data-structures"]


def test_cv_extracts_mentions_without_retaining_document(runtime: pipeline.Runtime) -> None:
    result = pipeline.inspect_skills("Python|0.2", b"Skills: Python, Java\nContact: name@example.com")
    assert result["error"] is None
    assert {row["query"] for row in result["cv"]} == {"Python", "Java"}
    assert "name@example.com" not in str(result)
    target = pipeline.occupation_choices()[0][1]
    run = pipeline.run_pipeline(target, "Python|0.2", b"Skills: Python, Java")
    by_uri = {row["skill_id"]: row for row in run["learner"]}
    assert by_uri[runtime.resolver.resolve("Python").skill_uri]["proficiency"] == 0.2
    assert by_uri[runtime.resolver.resolve("Java").skill_uri]["proficiency"] is None


@pytest.mark.parametrize("cv_bytes", [b"\xff\xfe\0", b"text\x00with\0nul", b"\n ", b"\xef\xbb\xbf"])
def test_bad_cv_returns_structured_error(runtime: pipeline.Runtime, cv_bytes: bytes) -> None:
    result = pipeline.inspect_skills(cv_bytes=cv_bytes)
    assert result["error"]["code"] == "INVALID_CV"
    assert result["cv"] == []


def test_invalid_competency_returns_actionable_error(runtime: pipeline.Runtime) -> None:
    result = pipeline.inspect_skills("private learner input|1.5")
    assert result["error"]["code"] == "INVALID_COMPETENCIES"
    assert "Line 1" in result["error"]["message"]
    assert "private learner input" not in str(result)


def test_missing_processed_files_returns_structured_error(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.setattr(settings, "processed_data_dir", tmp_path)
    result = pipeline.run_pipeline("missing")
    assert result["error"]["code"] == "DATASET_MISSING"
    assert "occupations.json" in result["error"]["message"]


@pytest.mark.parametrize("payload", [None, b"PK\x03\x04invalid archive"])
def test_unusable_embedding_does_not_block_paths(
    runtime: pipeline.Runtime, monkeypatch: pytest.MonkeyPatch, tmp_path: Path, payload: bytes | None,
) -> None:
    path = tmp_path / "skills.npz"
    if payload is not None:
        path.write_bytes(payload)
    monkeypatch.setattr(settings, "skills_embeddings_path", path)
    result = pipeline.run_pipeline(pipeline.occupation_choices()[0][1], "Python", semantic_review=True)
    assert result["error"] is None
    assert result["semantic"]["status"] == "unavailable"
    assert result["recommendation"] is not None


def test_precomputed_similarity_is_measured_without_changing_path(runtime: pipeline.Runtime) -> None:
    if not settings.skills_embeddings_path.is_file():
        pytest.skip("The checkout has no precomputed skill embeddings")
    target = next(uri for label, uri in pipeline.occupation_choices() if label == "web developer")
    plain = pipeline.run_pipeline(target, "Python | 0.75\nJavaScript | 0.8", include_inferred=True)
    reviewed = pipeline.run_pipeline(
        target, "Python | 0.75\nJavaScript | 0.8", include_inferred=True,
        semantic_review=True, similarity_threshold=0.4,
    )
    assert reviewed["error"] is None
    assert reviewed["semantic"]["artifact"]["unit_normalized"] is True
    assert reviewed["semantic"]["candidates"]
    assert all(0.4 <= candidate["similarity_score"] <= 1 for candidate in reviewed["semantic"]["candidates"])
    assert reviewed["recommendation"]["learning_path"] == plain["recommendation"]["learning_path"]


def test_catalog_uses_exact_scheduled_skill_ids(runtime: pipeline.Runtime, monkeypatch: pytest.MonkeyPatch) -> None:
    resources_module = pytest.importorskip("pathgraph_ai.recommenders.resource_catalog")
    python = "http://data.europa.eu/esco/skill/ccd0a1d9-afda-43d9-b901-96344886e14d"
    catalog = {python: resources_module.RESOURCES[python]}
    monkeypatch.setattr(resources_module, "VERIFIED_RESOURCES", {python: [catalog[python]]})
    target = next(uri for label, uri in pipeline.occupation_choices() if label == "artificial intelligence engineer")
    result = pipeline.run_pipeline(target, include_inferred=True)
    path = [step["skill_id"] for step in result["recommendation"]["learning_path"]]
    resources = result["resources"]
    assert resources["status"] == "complete"
    assert resources["uncovered_skill_ids"] == [uri for uri in path if uri not in catalog]
    assert resources["rows"] and resources["rows"] == [
        {"skill_id": uri, "title": catalog[uri][0], "url": catalog[uri][1], "publisher": catalog[uri][2]}
        for uri in path if uri in catalog
    ]

    monkeypatch.setattr(pipeline, "_resources_for", None)
    without_catalog = pipeline.run_pipeline(target, include_inferred=True)
    assert without_catalog["error"] is None
    assert without_catalog["resources"]["status"] == "unavailable"


def test_capped_curriculum_explains_incomplete_essential_coverage(runtime: pipeline.Runtime):
    target = next(uri for label, uri in pipeline.occupation_choices() if label == "web developer")
    result = pipeline.run_pipeline(target, max_path_length=1)

    assert result["error"] is None
    assert len(result["recommendation"]["learning_path"]) == 1
    coverage = result["path_metrics"]["coverage"]
    assert coverage["essential_covered"] < coverage["essential_total"]
    assert any(
        "step limit" in warning and f"{coverage['essential_covered']} of {coverage['essential_total']}" in warning
        for warning in result["warnings"]
    )
