from hashlib import sha256
from math import log2

import pytest

from scripts.recalculate_reviewer_ranking import Rating, recalculate


CASE = "software/learner"
RANKED = [f"skill-{i}" for i in range(1, 12)]


def replay_policy(ranked, *, include_full=True):
    details = {"next_steps": [{"skill_id": uri} for uri in ranked[:5]]}
    if include_full:
        details.update(ranked_skill_ids=ranked, candidate_pool=sorted(ranked))
    return {"cases": {CASE: details}}


def judgments(ids):
    case_id = sha256(CASE.encode()).hexdigest()[:12]
    return {(case_id, uri): Rating(2 if uri == "skill-6" else 0, False, "reviewed") for uri in ids}


def test_scores_a_judged_relevant_candidate_after_rank_five():
    result = recalculate({"policy": replay_policy(RANKED)}, judgments(RANKED))["policy"]
    assert result["means_on_common_cases"]["mrr@5"] == 0
    assert result["means_on_common_cases"]["pooled_ndcg@5"] == 0
    assert result["common_full_ranking_cases"] == 1
    full = result["means_on_common_full_ranking_cases"]
    assert full["mrr"] == pytest.approx(1 / 6)
    assert full["ndcg@10"] == pytest.approx(1 / log2(7))


@pytest.mark.parametrize("include_full", [False, True])
def test_does_not_report_full_metrics_without_the_order_or_all_judgments(include_full):
    rated = RANKED if not include_full else RANKED[:5]
    result = recalculate({"policy": replay_policy(RANKED, include_full=include_full)}, judgments(rated))["policy"]
    assert result["common_complete_cases"] == 1
    assert set(result["means_on_common_cases"]) == {
        "precision@3", "precision@5", "pooled_ndcg@3", "pooled_ndcg@5", "mrr@5",
    }
    assert result["common_full_ranking_cases"] == 0
    assert not result["means_on_common_full_ranking_cases"]


def test_partial_judgments_at_displayed_ranks_exclude_case_from_policy_comparison():
    second = [RANKED[5], *RANKED[:5], *RANKED[6:]]
    result = recalculate({"first": replay_policy(RANKED), "second": replay_policy(second)}, judgments(RANKED[:5]))
    assert result["first"]["complete_top_five_cases"] == 1
    assert result["second"]["judged_suggestions"] == 4
    assert result["second"]["complete_top_five_cases"] == 0
    assert all(row["common_complete_cases"] == 0 and not row["means_on_common_cases"] for row in result.values())


def test_rejects_an_ordered_replay_that_disagrees_with_displayed_ranks():
    policy = replay_policy(RANKED)
    policy["cases"][CASE]["ranked_skill_ids"] = list(reversed(RANKED))
    with pytest.raises(ValueError, match="displayed prefix"):
        recalculate({"policy": policy}, judgments(RANKED))
