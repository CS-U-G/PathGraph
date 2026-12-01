"""Compare the ESCO baseline and serving extractor against the same ESCO targets."""
from __future__ import annotations

import argparse
from collections import defaultdict
import json
from pathlib import Path
from hashlib import sha256
from zipfile import ZipFile

import numpy as np

from evaluate_external_skills import FILES, NIL_LABELS, load_rows
from pathgraph_ai.adapters.lexical_resolver import LexicalResolver, normalize_text
from pathgraph_ai.adapters.skill_extractor import MAX_EXTRACTION_TEXT_LENGTH, SkillExtractor
from pathgraph_ai.domain.computing import esco_extraction_view, merge_computing_skills
from pathgraph_ai.settings import REPO_ROOT, settings


def observations(rows, baseline, candidate, *, context="generic", inflected_terms=False, flexible_phrases=False):
    expected = defaultdict(set)
    span_to_labels = defaultdict(set)
    nil_spans = set()
    unmapped_sentences = set()
    for row in rows:
        sentence = row["sentence"].strip()
        span = (row.get("sub_span") or row.get("span") or "").strip()
        label = normalize_text(row["label"])
        if not label or label in NIL_LABELS:
            if span:
                nil_spans.add((sentence, span))
            continue
        uri = baseline.resolve(row["label"], allow_fuzzy=False).skill_uri
        if uri is None:
            unmapped_sentences.add(sentence)
        else:
            expected[sentence].add(uri)
        if span:
            span_to_labels[sentence, span].add(uri)

    baseline_extractor = SkillExtractor(baseline)
    is_cv = context == "cv"
    candidate_extractor = SkillExtractor(
        candidate, learner_claims=is_cv, max_text_length=settings.max_cv_chars if is_cv else MAX_EXTRACTION_TEXT_LENGTH,
        inflected_terms=inflected_terms, flexible_phrases=flexible_phrases,
    )
    counts = []
    for sentence in sorted(expected.keys() - unmapped_sentences):
        try:
            before = {r.skill_uri for r in baseline_extractor.extract(sentence)}
            after = {r.skill_uri for r in candidate_extractor.extract(sentence)}
        except ValueError:
            continue
        gold = expected[sentence]
        counts.append((len(before & gold), len(before) + len(gold),
                       len(after & gold), len(after) + len(gold)))
    nil_only = sorted(nil_spans - span_to_labels.keys())
    accepts = [
        sum(resolver.resolve(span, allow_fuzzy=False).skill_uri is not None for _, span in nil_only)
        for resolver in (baseline, candidate)
    ]
    return counts, accepts


def estimate(counts, replicates=2000):
    values = np.asarray(counts, dtype=np.int64)
    totals = values.sum(axis=0)
    before = 2 * totals[0] / max(1, totals[1])
    after = 2 * totals[2] / max(1, totals[3])
    random = np.random.default_rng(37)
    deltas = []
    for _ in range(replicates):
        a, b, c, d = values[random.integers(0, len(values), size=len(values))].sum(axis=0)
        deltas.append(2 * c / max(1, d) - 2 * a / max(1, b))
    return {"scored_sentences": len(counts), "f1_before": before, "f1_after": after,
            "delta_ci95": np.quantile(deltas, [0.025, 0.975]).tolist()}


F1_FLOOR = 0.2717


def verify_test_members(archive, subset):
    manifest = REPO_ROOT / "ai" / "docs" / "reference-projects" / "manifest.json"
    sources = json.loads(manifest.read_bytes())
    benchmark = next(project for project in sources["projects"] if project["name"] == "skill-extraction-benchmark")
    path = f"data/{subset}_annotations.csv"
    expected = next(entry["sha256"] for entry in benchmark["files"] if entry["path"] == path)
    names = [name for name in archive.namelist() if name.endswith("/" + path)]
    if len(names) != 1 or sha256(archive.read(names[0])).hexdigest() != expected:
        raise ValueError(f"The external regression data does not match the pinned subset: {subset}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("partition", choices=tuple(FILES))
    parser.add_argument("--context", choices=("generic", "cv"), default="generic")
    parser.add_argument("--match", choices=("exact", "inflected", "flexible"), default="exact")
    args = parser.parse_args()
    data = (settings.processed_data_dir / "skills.json").read_bytes()
    baseline = LexicalResolver({row["conceptUri"]: row for row in json.loads(data)})
    merged = json.loads(data)
    merge_computing_skills(merged, settings.computing_data_dir, {})
    catalogue = {row["conceptUri"]: row for row in merged}
    candidate = LexicalResolver(catalogue if args.context == "cv" else esco_extraction_view(catalogue))
    aggregate = []
    results = {}
    with ZipFile(args.archive) as archive:
        for subset in FILES[args.partition]:
            if args.partition == "test":
                verify_test_members(archive, subset)
            counts, nil = observations(load_rows(archive, subset), baseline, candidate, context=args.context,
                                       inflected_terms=args.match != "exact", flexible_phrases=args.match == "flexible")
            aggregate.extend(counts)
            results[subset] = {**estimate(counts), "nil_exact_accepts_before_after": nil}
    overall = estimate(aggregate)
    print(json.dumps({**results, "aggregate": overall}, indent=2))
    if args.partition == "test" and args.context == "generic" and overall["f1_after"] < F1_FLOOR:
        raise SystemExit(f"External test F1 {overall['f1_after']:.6f} is below {F1_FLOOR:.4f}.")


if __name__ == "__main__":
    main()
