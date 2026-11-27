"""Score declared phrases and CV extraction separately on frozen examples."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import re

from fastapi.testclient import TestClient

from pathgraph_ai.adapters.lexical_resolver import normalize_text
from pathgraph_ai.api.service import create_app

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=("development", "held-out"))
    parser.add_argument("--misses", type=Path, help="Write the development descriptions for diagnosis.")
    args = parser.parse_args()
    if args.split == "held-out" and args.misses:
        parser.error("Per-example diagnostics are reserved for the development set.")
    name = "blind_skill_phrases.json" if args.split == "development" else "held_out_skill_phrases.json"
    with TestClient(create_app()) as client:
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
