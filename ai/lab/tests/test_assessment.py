from dataclasses import replace

import pytest

from lab.assessment import submit_assessment
from lab.pipeline import load_runtime, run_pipeline
from pathgraph_ai.learner.assessment import (
    DEMO_ASSESSMENT_ITEMS,
    SOFTWARE_DEVELOPER_OCCUPATION_URI,
    score_assessment_submission,
)
from pathgraph_ai.settings import settings


def test_scoring_keeps_distinct_questions_for_the_same_skill():
    first = DEMO_ASSESSMENT_ITEMS[0]
    second = replace(first, item_id="second")
    results = score_assessment_submission(
        {first.item_id: first.correct_key, second.item_id: "A"}, [first, second],
    )
    assert [row["correct"] for row in results.values()] == [True, False]
    assert {row["skill_id"] for row in results.values()} == {first.skill_uri}
    with pytest.raises(ValueError, match="Unknown assessment item"):
        score_assessment_submission({first.item_id: first.correct_key}, [])
    with pytest.raises(ValueError, match="valid answer"):
        score_assessment_submission({first.item_id: first.correct_key + " invalid"})


def test_session_attempt_is_idempotent_and_isolated():
    first, second, *_ = DEMO_ASSESSMENT_ITEMS
    role = SOFTWARE_DEVELOPER_OCCUPATION_URI
    answers = {first.item_id: first.correct_key}
    mastered, rows, added = submit_assessment(role, answers, None)
    assert added == 1
    assert rows[0]["result"] == "Correct"

    repeated, repeat_rows, added = submit_assessment(role, answers, mastered)
    assert added == 0
    assert repeated == mastered and repeat_rows == rows
    expanded, expanded_rows, added = submit_assessment(role, {second.item_id: second.correct_key}, mastered)
    assert added == 1 and len(expanded_rows) == 2
    assert set(expanded.competencies) == {first.skill_uri, second.skill_uri}
    assert mastered.answers == answers

    with pytest.raises(ValueError, match="already scored"):
        submit_assessment(role, {first.item_id: "A"}, mastered)
    with pytest.raises(ValueError, match="available for Software Developer"):
        submit_assessment("another occupation", answers, None)
    failed, _, _ = submit_assessment(role, {first.item_id: "A"}, None)
    assert failed.competencies[first.skill_uri].proficiency < mastered.competencies[first.skill_uri].proficiency


@pytest.mark.parametrize("policy", ["serving-v1", "occupation-gap-v1"])
def test_assessment_changes_real_plan_and_reset_preserves_cv_evidence(monkeypatch, policy):
    monkeypatch.setattr(settings, "next_step_policy", policy)
    role = SOFTWARE_DEVELOPER_OCCUPATION_URI
    graph = load_runtime().graph
    for item in DEMO_ASSESSMENT_ITEMS:
        assert graph.skills[item.skill_uri]["preferredLabel"] == item.skill_label
        assert item.occupation_uri in graph.occupations

    correct = {item.item_id: item.correct_key for item in DEMO_ASSESSMENT_ITEMS}
    wrong = {
        item.item_id: next(option.key for option in item.options if option.key != item.correct_key)
        for item in DEMO_ASSESSMENT_ITEMS
    }
    good, _, _ = submit_assessment(role, correct, None)
    poor, _, _ = submit_assessment(role, wrong, None)
    manual = "engineering principles | 0.95"
    baseline = run_pipeline(role, manual, b"Skills: Python")
    assert baseline["error"] is None
    saved_cv = baseline["extraction"]["cv_skill_ids"]
    assert saved_cv

    def plan(state):
        result = run_pipeline(
            role, manual, learner_competencies_override=state.competencies if state else None,
            remembered_cv_skill_ids=saved_cv,
        )
        assert result["error"] is None
        return result

    good_plan, poor_plan, reset_plan = plan(good), plan(poor), plan(None)
    target_skill = DEMO_ASSESSMENT_ITEMS[0].skill_uri
    by_uri = lambda report: {row["skill_id"]: row for row in report["learner"]}
    assert by_uri(good_plan)[target_skill]["source"] == "assessment"
    assert by_uri(good_plan)[target_skill]["proficiency"] < 0.95
    assert by_uri(reset_plan)[target_skill]["proficiency"] == 0.95
    assert by_uri(reset_plan)[target_skill]["source"] == "manual"
    assert by_uri(reset_plan)[saved_cv[0]]["source"] == "cv"
    assert by_uri(reset_plan)[saved_cv[0]]["proficiency"] is None
    good_gaps = {gap["skill_uri"]: gap for gap in good_plan["gaps"]}
    poor_gaps = {gap["skill_uri"]: gap for gap in poor_plan["gaps"]}
    assert good_gaps[target_skill]["gap"] < poor_gaps[target_skill]["gap"]
    assert good_plan["recommendation"]["learning_path"] != poor_plan["recommendation"]["learning_path"]
    assert reset_plan["recommendation"]["learning_path"] == baseline["recommendation"]["learning_path"]
    assert good_plan["study_options"]["policy"] == poor_plan["study_options"]["policy"] == policy
    assert reset_plan["study_options"] == baseline["study_options"]
