"""Measure ESCO span linking and sentence extraction on the supplied benchmark ZIP."""

from __future__ import annotations

import argparse
import csv
import io
import json
from collections import Counter, defaultdict
from functools import cache
from hashlib import sha256
from pathlib import Path
from zipfile import ZipFile

from pathgraph_ai.adapters.lexical_resolver import LexicalResolver, normalize_text
from pathgraph_ai.adapters.skill_extractor import SkillExtractor, validate_extraction_text
from pathgraph_ai.settings import settings

FILES = {
    "validation": ("tech_validation", "house_validation"),
    "test": ("tech_test", "house_test", "techwolf_test"),
}
NIL_LABELS = {"label not present", "label not found", "unk"}


def load_rows(archive: ZipFile, subset: str) -> list[dict[str, str]]:
    suffix = f"/data/{subset}_annotations.csv"
    members = [name for name in archive.namelist() if name.endswith(suffix)]
    if len(members) != 1:
        raise ValueError(f"Expected one {suffix} member")
    with archive.open(members[0]) as member:
        return list(csv.DictReader(io.TextIOWrapper(member, encoding="utf-8-sig")))


def summarise_predictions(correct: int, predicted: int, expected: int) -> dict:
    ratio = lambda x, total: round(x / total, 4) if total else None
    return {
        "true_positives": correct, "predictions": predicted, "expected": expected,
        "precision": ratio(correct, predicted), "recall": ratio(correct, expected),
        "f1": ratio(2 * correct, predicted + expected),
    }


def evaluate(rows: list[dict[str, str]], resolver: LexicalResolver) -> dict:
    extractor = SkillExtractor(resolver)
    spans: dict[tuple[str, str], set[str]] = defaultdict(set)
    sentences: dict[str, set[str]] = defaultdict(set)
    nil_spans = set()
    unmapped_spans = set()
    unknown_sentences = set()
    labels = Counter()
    for row in rows:
        sentence = row["sentence"].strip()
        span = (row.get("sub_span") or row.get("span") or "").strip()
        label = normalize_text(row["label"])
        span_key = (sentence, span)
        if not label or label in NIL_LABELS:
            labels["no_esco_label"] += 1
            if span:
                nil_spans.add(span_key)
            continue
        # Comparing different taxonomy releases requires an auditable, exact crosswalk.
        # An alias is counted separately and never accepted through fuzzy matching.
        link = resolver.resolve(row["label"], allow_fuzzy=False)
        labels[link.status] += 1
        if link.skill_uri is None:
            unknown_sentences.add(sentence)
            if span:
                unmapped_spans.add(span_key)
            continue
        sentences[sentence].add(link.skill_uri)
        if span:
            spans[span_key].add(link.skill_uri)

    @cache
    def resolve(span: str, fuzzy: bool) -> str | None:
        return resolver.resolve(span, allow_fuzzy=fuzzy).skill_uri

    nil_only = nil_spans - spans.keys() - unmapped_spans
    unmapped_only = unmapped_spans - spans.keys()
    linking = {}
    for name, fuzzy in (("exact_only", False), ("configured_fuzzy", True)):
        predictions = [(resolve(span, fuzzy), expected) for (_, span), expected in spans.items()]
        correct = sum(uri in expected for uri, expected in predictions)
        attempted = sum(uri is not None for uri, _ in predictions)
        linking[name] = {
            **summarise_predictions(correct, attempted, len(predictions)),
            "additional_canonical_labels_per_span": sum(len(expected) - 1 for expected in spans.values()),
            "linked_on_nil_spans": sum(resolve(span, fuzzy) is not None for _, span in nil_only),
            "linked_on_unmapped_spans": sum(resolve(span, fuzzy) is not None for _, span in unmapped_only),
        }

    correct = predicted = expected = invalid = 0
    eligible_sentences = sentences.keys() - unknown_sentences
    for sentence in eligible_sentences:
        gold = sentences[sentence]
        try:
            validate_extraction_text(sentence, extractor.max_text_length)
        except ValueError:
            invalid += 1
            continue
        found = {result.skill_uri for result in extractor.extract(sentence)}
        correct += len(found & gold)
        predicted += len(found)
        expected += len(gold)
    return {
        "annotation_rows": len(rows),
        "distinct_sentences": len({row["sentence"].strip() for row in rows}),
        "label_crosswalk_rows": dict(labels),
        "mapped_positive_spans": len(spans),
        "nil_only_spans": len(nil_only),
        "unmapped_only_spans": len(unmapped_only),
        "gold_span_linking": linking if spans else None,
        "partial_sentence_label_agreement": {
            "scored_sentences": len(eligible_sentences) - invalid,
            "skipped_invalid_sentences": invalid,
            "skipped_sentences_with_crosswalk_failures": len(unknown_sentences),
            **summarise_predictions(correct, predicted, expected),
        },
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("partition", choices=tuple(FILES))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    skills_file = settings.processed_data_dir / "skills.json"
    source = skills_file.read_bytes()
    resolver = LexicalResolver({skill["conceptUri"]: skill for skill in json.loads(source)})
    with ZipFile(args.archive) as archive:
        results = {subset: evaluate(load_rows(archive, subset), resolver) for subset in FILES[args.partition]}
    output = {
        "partition": args.partition,
        "dataset_esco_release": "1.1.0",
        "pathgraph_esco_release": settings.esco_version,
        "dataset_sha256": sha256(args.archive.read_bytes()).hexdigest(),
        "pathgraph_skill_catalog_sha256": sha256(source).hexdigest(),
        "scores": results,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(output, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
