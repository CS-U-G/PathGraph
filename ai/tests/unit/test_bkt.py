"""Unit tests for Bayesian Knowledge Tracing (BKT) and Learner Mastery Service."""
from unittest.mock import Mock

import pytest

from pathgraph_ai.domain.learner import LearnerProfile, SkillMasteryState
from pathgraph_ai.learner.bkt import BKTModel, BKTParameters
from pathgraph_ai.learner.mastery_service import LearnerMasteryService
from pathgraph_ai.learner.pfa import PFAModel
from pathgraph_ai.recommenders.interfaces import BKTProficiencyUpdater


@pytest.mark.unit
def test_bkt_initial_update_success():
    bkt = BKTModel(BKTParameters(p_l0=0.10, p_t=0.15, p_g=0.20, p_s=0.10))
    # Starting from prior 0.10, correct answer should increase mastery
    new_mastery, conf = bkt.update(current_mastery=0.10, evidence=True, evidence_count=0)
    assert new_mastery > 0.10
    assert 0.0 <= new_mastery <= 1.0
    assert conf > 0.0


@pytest.mark.unit
def test_bkt_initial_update_failure():
    bkt = BKTModel(BKTParameters(p_l0=0.50, p_t=0.10, p_g=0.20, p_s=0.10))
    # Answering incorrectly should decrease belief in mastery
    new_mastery, conf = bkt.update(current_mastery=0.50, evidence=False, evidence_count=0)
    assert new_mastery < 0.50
    assert 0.0 <= new_mastery <= 1.0


@pytest.mark.unit
def test_bkt_repeated_successes_converge_towards_mastery():
    bkt = BKTModel()
    mastery = 0.10
    conf = 0.2
    for count in range(6):
        mastery, conf = bkt.update(mastery, evidence=True, evidence_count=count)

    assert mastery > 0.85
    assert conf > 0.70


@pytest.mark.unit
def test_bkt_continuous_score():
    bkt = BKTModel()
    # High score should yield higher posterior than low score
    m_high, _ = bkt.update(0.3, evidence=0.95, evidence_count=1)
    m_low, _ = bkt.update(0.3, evidence=0.10, evidence_count=1)
    assert m_high > m_low


@pytest.mark.unit
def test_bkt_predict_correctness():
    bkt = BKTModel(BKTParameters(p_g=0.2, p_s=0.1))
    p_unmastered = bkt.predict_correctness(mastery=0.0)
    p_mastered = bkt.predict_correctness(mastery=1.0)
    assert p_unmastered == 0.20
    assert p_mastered == 0.90


@pytest.mark.unit
def test_bkt_from_calibrated_file():
    bkt = BKTModel.from_calibrated_file()
    assert bkt.params.p_l0 == 0.2462
    assert bkt.params.p_t == 0.40
    assert bkt.params.p_g == 0.18
    assert bkt.params.p_s == 0.04


@pytest.mark.unit
def test_bkt_from_calibrated_file_fails_if_artifact_is_missing(tmp_path):
    missing = tmp_path / "missing-calibration.json"
    with pytest.raises(FileNotFoundError, match="BKT calibration artifact not found"):
        BKTModel.from_calibrated_file(missing)


@pytest.mark.unit
def test_bkt_from_calibrated_file_rejects_incomplete_artifact(tmp_path):
    incomplete = tmp_path / "incomplete-calibration.json"
    incomplete.write_text('{"p_l0": 0.2462}', encoding="utf-8")
    with pytest.raises(ValueError, match="missing parameters"):
        BKTModel.from_calibrated_file(incomplete)


@pytest.mark.unit
def test_bkt_proficiency_updater_integration():
    updater = BKTProficiencyUpdater(p_transit=0.15, p_guess=0.20, p_slip=0.10)
    current = {"skill-1": 0.10}

    # Success increases proficiency
    updated_success = updater.update(current, "skill-1", True)
    assert updated_success["skill-1"] > 0.10

    # Failure decreases proficiency
    current_high = {"skill-1": 0.50}
    updated_failure = updater.update(current_high, "skill-1", False)
    assert updated_failure["skill-1"] < 0.50


@pytest.mark.unit
def test_learner_mastery_service_lifecycle():
    service = LearnerMasteryService()
    profile = service.get_or_create_profile("learner-99", confirmed_skills=["html5"])
    assert profile.is_mastered("html5")
    assert profile.get_mastery("html5") == 1.0

    # Record quiz on new skill
    state = service.record_evidence("learner-99", "python_basics", evidence=True, difficulty=2)
    assert state.estimated_mastery > 0.10
    assert state.evidence_count == 1
    assert state.difficulty_history == [2]

    # Another success
    state2 = service.record_evidence("learner-99", "python_basics", evidence=True, difficulty=2)
    assert state2.estimated_mastery > state.estimated_mastery
    assert state2.evidence_count == 2


@pytest.mark.parametrize("evidence", [float("nan"), float("inf"), -0.01, 1.01])
def test_invalid_assessment_is_rejected_before_state_or_persistence(evidence):
    interactions = Mock()
    interactions.record_interaction.return_value = ("test-event", True)
    service = LearnerMasteryService(interaction_repo=interactions)
    profile = service.get_or_create_profile("learner")
    state = SkillMasteryState(skill_id="a", estimated_mastery=0.4)

    with pytest.raises(ValueError, match="Evidence score"):
        service.record_evidence("learner", "a", evidence)
    interactions.record_interaction.assert_not_called()
    assert not profile.mastery_states

    with pytest.raises(ValueError, match="Evidence score"):
        BKTModel().update(0.4, evidence, evidence_count=0)
    with pytest.raises(ValueError, match="Evidence score"):
        PFAModel().update_state(state, evidence)
    assert state.evidence_count == 0
