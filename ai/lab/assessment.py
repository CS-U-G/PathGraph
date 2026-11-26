"""Session-scoped scoring and mastery evidence for the lab's demo quiz."""

from dataclasses import dataclass
from typing import Any

from pathgraph_ai.learner.assessment import get_assessment_items_for_occupation, score_assessment_submission
from pathgraph_ai.learner.mastery_service import LearnerMasteryService
from pathgraph_ai.recommenders.gap_analyser import LearnerCompetency


@dataclass(frozen=True)
class AssessmentState:
    answers: dict[str, str]
    competencies: dict[str, LearnerCompetency]


def submit_assessment(
    occupation: str | None, answers: dict[str, str], previous: AssessmentState | None,
) -> tuple[AssessmentState, list[dict[str, Any]], int]:
    """Record each item once per session attempt and replay the small scored history."""
    items = get_assessment_items_for_occupation(occupation or "")
    if not items:
        raise ValueError("The demo assessment is available for Software Developer.")
    if not answers:
        raise ValueError("Select an answer to at least one question.")

    submitted = score_assessment_submission(answers, items)
    recorded = previous.answers.copy() if previous is not None else {}
    for item_id, result in submitted.items():
        key = result["selected_key"]
        if item_id in recorded and recorded[item_id] != key:
            raise ValueError("This question was already scored. Reset the assessment to change an answer.")
        recorded.setdefault(item_id, key)

    # The ledger contains one answer per item and is bounded by the demo bank.
    # Replay into a fresh service so Gradio state contains only session data.
    service = LearnerMasteryService()
    learner_id = "lab_attempt"
    profile = service.get_or_create_profile(learner_id)
    rows = []
    for item_id, result in score_assessment_submission(recorded, items).items():
        skill_id = result["skill_id"]
        previous_mastery = profile.mastery_states.get(skill_id)
        prior = (
            previous_mastery.estimated_mastery if previous_mastery is not None
            else service.bkt.get_params_for_skill(skill_id).p_l0
        )
        updated = service.record_evidence(
            learner_id, skill_id, result["correct"], evidence_id=item_id, difficulty=result["difficulty"],
        )
        rows.append({
            **result,
            "result": "Correct" if result["correct"] else "Incorrect",
            "prior_mastery": round(prior, 3),
            "updated_mastery": round(updated.estimated_mastery, 3),
            "confidence": round(updated.confidence, 3),
        })
    competencies = {
        uri: LearnerCompetency(uri, state.estimated_mastery, "assessment", state.confidence)
        for uri, state in profile.mastery_states.items()
    }
    previous_count = len(previous.answers) if previous is not None else 0
    return AssessmentState(recorded, competencies), rows, len(recorded) - previous_count
