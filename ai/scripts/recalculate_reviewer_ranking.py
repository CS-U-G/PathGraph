"""Recalculate Study Now scores using separately submitted human ratings."""

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
import csv
from dataclasses import asdict, dataclass
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
from statistics import mean

from scripts.evaluate_study_ranking import ranking_metrics


@dataclass(frozen=True)
class Rating:
    grade: int
    defer: bool
    rationale: str

    @property
    def assessment(self):
        return self.grade, self.defer


def rows(path):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        for row in csv.DictReader(stream):
            yield (row["case_id"].strip(), row["candidate_skill_id"].strip()), row


def load_ratings(path, candidates):
    accepted = {}
    for key, row in rows(path):
        if key not in candidates or key in accepted:
            raise ValueError(f"Unknown or duplicate candidate in {path}: {key}")
        grade = row["relevance_0_to_2"].strip()
        defer = row["would_defer"].strip().casefold()
        rationale = row["reviewer_notes"].strip()
        if grade not in {"0", "1", "2"} or defer not in {"yes", "no"} or not rationale:
            raise ValueError(f"Expected grade 0–2, yes/no and rationale in {path} for {key}")
        accepted[key] = Rating(int(grade), defer == "yes", rationale)
    if not accepted:
        raise ValueError(f"Submission is empty: {path}")
    return accepted


def agreement(first, second):
    common = sorted(first.keys() & second.keys())
    if not common:
        return {"overlap": 0}
    pairs = [(first[key], second[key]) for key in common]
    left = Counter(a.grade for a, _ in pairs)
    right = Counter(b.grade for _, b in pairs)
    observed = mean((a.grade - b.grade) ** 2 for a, b in pairs)
    expected = sum((a - b) ** 2 * n * m for a, n in left.items() for b, m in right.items()) / len(pairs) ** 2
    return {"overlap": len(pairs), "grade_agreement": mean(a.grade == b.grade for a, b in pairs),
            "defer_agreement": mean(a.defer == b.defer for a, b in pairs),
            "quadratic_weighted_kappa": 1 - observed / expected if len(pairs) > 1 and expected else None}


def recalculate(replay, decisions):
    by_case = defaultdict(dict)
    for (case, skill), rating in decisions.items():
        by_case[case][skill] = rating
    output, cases_by_policy = {}, {}
    for policy, data in replay.items():
        scores = {}
        evaluated = suggested = deferred = 0
        for case, details in data["cases"].items():
            case_id = sha256(case.encode()).hexdigest()[:12]
            labels = by_case.get(case_id, {})
            ranked = [row["skill_id"] for row in details["next_steps"]]
            suggested += len(ranked)
            evaluated += sum(uri in labels for uri in ranked)
            # An unjudged top-five list is excluded from model comparison.
            if not ranked or not all(uri in labels for uri in ranked):
                continue
            deferred += sum(labels[uri].defer for uri in ranked)
            grades = {uri: rating.grade for uri, rating in labels.items() if not rating.defer and rating.grade}
            scores[case] = ranking_metrics(ranked, grades)
        cases_by_policy[policy] = scores
        output[policy] = {"judged_suggestions": evaluated, "suggestions": suggested,
                          "complete_top_five_cases": len(scores), "deferred_in_complete_cases": deferred,
                          "means_on_complete_cases": score_means(scores.values())}
    common = set.intersection(*(set(scores) for scores in cases_by_policy.values()))
    for policy, scores in cases_by_policy.items():
        output[policy]["common_complete_cases"] = len(common)
        output[policy]["means_on_common_cases"] = score_means(scores[case] for case in sorted(common))
    return output


def score_means(scores):
    scores = list(scores)
    return {metric: mean(score[metric] for score in scores) for metric in scores[0]} if scores else {}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", type=Path, help="Original blinded CSV")
    parser.add_argument("replay", type=Path, help="Machine replay used to export the panel")
    parser.add_argument("--review", action="append", nargs=2, metavar=("REVIEWER", "CSV"), required=True)
    parser.add_argument("--adjudicate", nargs=2, metavar=("ADJUDICATOR", "CSV"))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    candidates = {key for key, _ in rows(args.panel)}
    replay = json.loads(args.replay.read_bytes())
    if not replay:
        parser.error("The replay contains no policies")
    for policy in replay.values():
        for case, details in policy["cases"].items():
            case_id = sha256(case.encode()).hexdigest()[:12]
            if any((case_id, entry["skill_id"]) not in candidates for entry in details["next_steps"]):
                parser.error("A policy returned skills outside the blinded panel")
    submissions = {}
    for name, path in args.review:
        name = name.strip()
        if not name or name in submissions:
            parser.error("Use a distinct reviewer pseudonym for each submission")
        submissions[name] = load_ratings(Path(path), candidates)
    observed = defaultdict(dict)
    for name, ratings in submissions.items():
        for key, rating in ratings.items():
            observed[key][name] = rating
    decided, disputed = {}, {}
    for key, ratings in observed.items():
        if len(ratings) >= 2:
            if len({rating.assessment for rating in ratings.values()}) == 1:
                decided[key] = next(iter(ratings.values()))
            else:
                disputed[key] = ratings
    adjudicator, adjudicated = None, {}
    if args.adjudicate:
        adjudicator, path = args.adjudicate
        adjudicator = adjudicator.strip()
        if not adjudicator or adjudicator in submissions:
            parser.error("Use a distinct adjudicator pseudonym")
        adjudicated = load_ratings(Path(path), disputed.keys())
        decided.update(adjudicated)
    output = {
        "label_source": "human submissions identified by the caller",
        "panel_sha256": sha256(args.panel.read_bytes()).hexdigest(),
        "replay_sha256": sha256(args.replay.read_bytes()).hexdigest(),
        "reviewers": {name: len(ratings) for name, ratings in submissions.items()},
        "agreement": [{"reviewers": [a, b], **agreement(submissions[a], submissions[b])}
                      for a, b in combinations(submissions, 2)],
        "candidate_reviews": [{"case_id": case, "skill_id": skill,
                               "ratings": {name: asdict(rating) for name, rating in ratings.items()},
                               "disagreed": (case, skill) in disputed,
                               "adjudication": {"reviewer": adjudicator, **asdict(adjudicated[case, skill])}
                               if (case, skill) in adjudicated else None}
                              for (case, skill), ratings in sorted(observed.items())],
        "policy_scores": recalculate(replay, decided),
    }
    with args.output.open("x", encoding="utf-8") as stream:
        json.dump(output, stream, ensure_ascii=False, indent=2)
        stream.write("\n")


if __name__ == "__main__":
    main()
