"""Score declared phrases and CV extraction separately on frozen examples."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
from time import perf_counter
from math import ceil
import re

from fastapi.testclient import TestClient

from pathgraph_ai.adapters.lexical_resolver import normalize_text
from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import AI_ENGINEER, FULL_STACK
from pathgraph_ai.settings import settings
from tests.golden.two_track import plan
from pathgraph_ai.embeddings.local_minilm import ExperimentalSkillLinker, load_local_minilm

ROOT = Path(__file__).parent


def categorize(resolver, query, expected, match):
    skill = resolver.skills.get(expected, {})
    catalogue_terms = skill.get("computing_terms", ())
    if not catalogue_terms:
        return "outside_overlay"
    if match.status == "AMBIGUOUS" or (match.can_carry_proficiency and match.skill_uri != expected):
        return "ambiguity"
    query_term = normalize_text(query)
    for original in catalogue_terms:
        term = normalize_text(original)
        if re.search(rf"(?<!\w){re.escape(term)}(?!\w)", query_term):
            return "normalisation"
        if len(term) >= 3 and (
            query_term.replace(" ", "").startswith(term.replace(" ", ""))
            or term.replace(" ", "").startswith(query_term.replace(" ", ""))
        ):
            return "normalisation"
    return "missing_alias"


def phrase_scores(resolver, path):
    counts = Counter()
    misses = []
    cases = json.loads(path.read_bytes())["cases"]
    for case in cases:
        query, expected = case["text"], case["canonical_id"]
        match = resolver.resolve(query)
        actual = match.skill_uri if match.can_carry_proficiency else None
        if expected is None:
            counts["negatives"] += 1
            counts["false_accepts"] += actual is not None
        else:
            counts["positives"] += 1
            counts["correct"] += actual == expected
            counts["wrong_ids"] += actual is not None and actual != expected
            if actual != expected:
                misses.append({**case, "predicted": actual, "status": match.status,
                               "cause": categorize(resolver, query, expected, match)})
    return {
        **dict(counts),
        "recall": counts["correct"] / counts["positives"],
        "misses_by_cause": dict(Counter(row["cause"] for row in misses)),
    }, misses


def excerpt_scores(client):
    counts = Counter()
    for path in sorted((ROOT / "real_text").glob("*.json")):
        sample = json.loads(path.read_bytes())
        reply = client.post("/api/v1/skills/extract", json={"context": "cv", "text": sample["text"]})
        reply.raise_for_status()
        actual = {row["uri"] for row in reply.json()["extracted_skills"]}
        expected = set(sample["expected_ids"])
        counts["excerpts"] += 1
        counts["exact_excerpts"] += actual == expected
        counts["correct"] += len(actual & expected)
        counts["expected"] += len(expected)
        counts["unexpected"] += len(actual - expected)
    return dict(counts)


def score_two_track(client, compare_local):
    resolver = client.app.state.resolver
    dense = getattr(client.app.state, "skill_suggester", None)
    if compare_local and dense is None:
        encoder = load_local_minilm()
        dense = ExperimentalSkillLinker(resolver, encoder) if encoder is not None else None
    cases = json.loads((ROOT / "two_track_held_out.json").read_bytes())["cases"]
    lexical_counts, dense_counts, times = Counter(), Counter(), []
    for row in cases:
        query, expected = row["text"], row["canonical_id"]
        start = perf_counter()
        match, proposed = dense.resolve(query) if dense else (resolver.resolve(query), None)
        times.append(1000 * (perf_counter() - start))
        predicted = match.skill_uri if match.can_carry_proficiency else None
        candidates = (predicted, proposed.uri if proposed else predicted)
        for actual, counts in zip(candidates, (lexical_counts, dense_counts), strict=True):
            if expected is None:
                counts["negatives"] += 1
                counts["false_accepts"] += actual is not None
            else:
                counts["positives"] += 1
                counts["correct"] += actual == expected
                counts["wrong_ids"] += actual is not None and actual != expected
    for counts in (lexical_counts, dense_counts):
        assert (counts["positives"], counts["negatives"]) == (200, 40)
    return {
        "lexical": {**lexical_counts, "recall": lexical_counts["correct"] / 200},
        "dense_candidate": {**dense_counts, "recall": dense_counts["correct"] / 200,
                            "warm_p95_ms": round(sorted(times)[ceil(0.95 * len(times)) - 1], 3)}
        if dense is not None else None,
        "excerpts": excerpt_scores(client),
    }


def measure_serving_suggestions(client):
    cases = json.loads((ROOT / "two_track_held_out.json").read_bytes())["cases"]

    def request(row):
        target = FULL_STACK if row.get("track") == "full-stack" else AI_ENGINEER
        return plan(client, target, [{"label": row["text"]}])["curriculum"]["meta"]["skill_suggestions"]

    for row in cases[:8]:
        request(row)
    timings = []
    suggestions = 0
    for row in cases:
        start = perf_counter()
        suggestions += len(request(row))
        timings.append(1000 * (perf_counter() - start))
    return {"requests": len(cases), "suggestions": suggestions,
            "warm_p95_ms": round(sorted(timings)[ceil(0.95 * len(timings)) - 1], 3)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("development", "held-out", "two-track"))
    parser.add_argument("--misses", type=Path, help="Write the development descriptions for diagnosis.")
    parser.add_argument("--compare-local", action="store_true")
    parser.add_argument("--measure-serving", action="store_true")
    args = parser.parse_args()
    if args.split != "development" and args.misses:
        parser.error("Per-example diagnostics are reserved for the development set.")
    name = "blind_skill_phrases.json" if args.split == "development" else "held_out_skill_phrases.json"
    if args.measure_serving and (args.split != "two-track" or not args.compare_local):
        parser.error("--measure-serving requires two-track --compare-local.")
    if args.measure_serving:
        settings.local_minilm_enabled = True
    with TestClient(create_app()) as client:
        if args.split == "two-track":
            result = score_two_track(client, args.compare_local)
            if args.measure_serving and client.app.state.skill_suggester is not None:
                result["serving"] = measure_serving_suggestions(client)
            print(json.dumps(result, indent=2))
            return
        scores, misses = phrase_scores(client.app.state.resolver, ROOT / name)
        if args.split == "held-out":
            scores.pop("misses_by_cause")
            scores["excerpts"] = excerpt_scores(client)
    if args.misses:
        args.misses.parent.mkdir(parents=True, exist_ok=True)
        args.misses.write_text(json.dumps(misses, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(scores, indent=2))


if __name__ == "__main__":
    main()
