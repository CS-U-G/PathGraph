"""Integration tests for BenchmarkRunner against the production recommendation engine."""

import tempfile
from pathlib import Path
from urllib.parse import urlsplit

from pathgraph_ai.benchmarks.personas import PERSONA_FRONTEND_TO_FULLSTACK
from pathgraph_ai.benchmarks.runner import BenchmarkRunner
from pathgraph_ai.benchmarks.schemas import BenchmarkSkill
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.recommenders.resource_catalog import RESOURCES


def test_benchmark_runner_evaluates_persona_and_writes_reports():
    """Verifies that BenchmarkRunner evaluates a persona and exports valid JSON and Markdown."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        runner = BenchmarkRunner(
            personas=[PERSONA_FRONTEND_TO_FULLSTACK],
            output_dir=Path(tmp_dir),
        )

        report = runner.run_all()

        assert report.configuration["mode"] == "serving"
        assert report.configuration["max_path_length"] is None
        assert report.environment_info["input_sha256"] == runner.graph.input_sha256

        assert RESOURCES.keys() <= runner.graph.skills.keys()
        for title, url, publisher in RESOURCES.values():
            parsed_url = urlsplit(url)
            assert parsed_url.scheme == "https" and parsed_url.hostname
            assert title.strip() and publisher.strip()

        assert len(report.personas_evaluated) == 1
        res = report.personas_evaluated[0]
        assert res.persona_id == "persona_frontend_to_fullstack"
        assert res.generated_path_length > 0
        assert res.prerequisite_violation_rate == 0.0
        assert res.leakage_rate == 0.0

        json_file = Path(tmp_dir) / "recommendation_quality_report.json"
        md_file = Path(tmp_dir) / "recommendation_quality_report.md"

        assert json_file.exists()
        assert md_file.exists()
        assert json_file.stat().st_size > 0
        assert md_file.stat().st_size > 0

        # Verify Markdown content
        md_text = md_file.read_text(encoding="utf-8")
        assert "PathGraph Recommendation Quality Benchmark Report" in md_text
        assert "persona_frontend_to_fullstack" in md_text

        legacy_report = report.model_copy(update={
            "mean_relevant_recall_at_5": None, "mean_relevant_recall_at_10": None,
        })
        legacy_markdown = runner.save_markdown_report(legacy_report).read_text(encoding="utf-8")
        assert "| **Relevant-skill recall@5 / @10** | UNMEASURED |" in legacy_markdown


def test_benchmark_checks_active_edges_even_when_a_prerequisite_is_missing(tmp_path):
    graph = CompetencyGraph()
    graph.occupations["role"] = {"preferredLabel": "Role"}
    graph.skills.update({uri: {"preferredLabel": uri} for uri in ("foundation", "goal", "elective")})
    graph.requirement_graph.add_edge("role", "goal", relation_type="essential")
    graph.prerequisite_graph.add_edge("foundation", "goal")
    persona = PERSONA_FRONTEND_TO_FULLSTACK.model_copy(update={
        "target_occupation_uri": "role",
        "current_skills": [],
        "expected_missing_essential": ["goal"],
        "expert_relevant_target_skills": ["goal", "elective"],
        "explicit_prerequisites": [],
    })
    runner = BenchmarkRunner(graph=graph, personas=[persona], output_dir=tmp_path)
    response = runner.path_engine.recommend(runner.request_for_persona(persona))
    assert [step.skill_id for step in response.learning_path] == ["foundation", "goal"]
    assert runner.measure_response(persona, response).graph_prerequisites_checked_count == 1

    # Preserve the original true response flag so the test catches trusting that flag.
    goal_only = response.model_copy(update={"learning_path": response.learning_path[1:]})
    bad = runner.measure_response(persona, goal_only)
    assert bad.graph_prerequisite_violations_count == 1
    assert bad.prerequisites_checked_count == 0
    assert bad.relevant_recall_at_5 == 0.5
    assert bad.recall_at_5 == 1.0  # Historical missing-essential recall

    proficient = persona.model_copy(update={
        "current_skills": [BenchmarkSkill(skill_uri="foundation", label="Foundation", proficiency=0.8)]
    })
    measured = runner.measure_response(proficient, goal_only)
    assert measured.graph_prerequisites_checked_count == 1
    assert measured.graph_prerequisite_violations_count == 0
