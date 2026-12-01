"""Compare exact extraction with local dense retrieval on job-text validation only."""

from __future__ import annotations

import argparse
from collections import defaultdict
from hashlib import sha256
import json
from pathlib import Path
import re
from time import perf_counter
from zipfile import ZipFile

import numpy as np

from evaluate_external_skills import FILES, NIL_LABELS, load_rows, summarise_predictions
from pathgraph_ai.adapters.lexical_resolver import LexicalResolver, SKILL_TOKEN, normalize_text
from pathgraph_ai.adapters.skill_extractor import SkillExtractor, validate_extraction_text
from pathgraph_ai.embeddings.artifact import load_embeddings_artifact
from pathgraph_ai.embeddings.local_minilm import load_local_minilm
from pathgraph_ai.settings import settings


_CHUNK = re.compile(r"[,;:!?/]|\.(?=\s|$)|\b(?:and|or|with|in|including|such as)\b", re.I)
_FILLER = frozenset("a an are as be for from have is of on our that the to we will you your".split())


def phrases(sentence):
    for chunk in _CHUNK.split(sentence):
        words = SKILL_TOKEN.findall(chunk)
        for start, word in enumerate(words):
            if word.casefold() in _FILLER:
                continue
            for end in range(start + 2, min(start + 5, len(words)) + 1):
                if words[end - 1].casefold() not in _FILLER:
                    yield " ".join(words[start:end])


def nearest(texts, encoder, artifact):
    vectors = artifact.embeddings
    normalized = vectors / np.linalg.norm(vectors, axis=1, keepdims=True).clip(min=1e-9)
    output = {}
    for offset in range(0, len(texts), 64):
        batch = texts[offset:offset + 64]
        encoded = encoder.encode(batch)
        similarity = (encoded / np.linalg.norm(encoded, axis=1, keepdims=True).clip(min=1e-9)) @ normalized.T
        top = np.argpartition(similarity, -5, axis=1)[:, -5:]
        for text, scores, indices in zip(batch, similarity, top, strict=True):
            indices = sorted(indices, key=lambda index: (-scores[index], artifact.uris[index]))
            output[text] = [(artifact.uris[i], float(scores[i])) for i in indices]
    return output


def evaluate(rows, resolver, encoder, artifact):
    expected, gold_spans = defaultdict(set), defaultdict(set)
    unmapped, nil = set(), set()
    for row in rows:
        sentence = row["sentence"].strip()
        span = (row.get("sub_span") or row.get("span") or "").strip()
        if normalize_text(row["label"]) in NIL_LABELS | {""}:
            if span:
                nil.add(span)
            continue
        uri = resolver.resolve(row["label"], allow_fuzzy=False).skill_uri
        if uri is None:
            unmapped.add(sentence)
            continue
        expected[sentence].add(uri)
        if span:
            gold_spans[span].add(uri)
    extractor = SkillExtractor(resolver, inflected_terms=True)
    eligible = {}
    for sentence in sorted(expected.keys() - unmapped):
        try:
            validate_extraction_text(sentence, extractor.max_text_length)
        except ValueError:
            continue
        eligible[sentence] = sorted(set(phrases(sentence)))
    texts = sorted(set(eligible) | set(gold_spans) | nil | {phrase for items in eligible.values() for phrase in items})
    start = perf_counter()
    dense = nearest(texts, encoder, artifact)
    elapsed = perf_counter() - start
    baseline = {sentence: {hit.skill_uri for hit in extractor.extract(sentence)} for sentence in eligible}
    comparisons = {"inflected": baseline}
    for score, margin in ((0.72, 0.06), (0.82, 0.08)):
        for name, queries in (("sentence", {s: [s] for s in eligible}), ("chunks", eligible)):
            predictions = {}
            for sentence, items in queries.items():
                additions = {}
                for text in items:
                    (uri, best), (_, runner_up), *_ = dense[text]
                    if best >= score and best - runner_up >= margin and uri not in baseline[sentence]:
                        additions[uri] = max(best, additions.get(uri, 0.0))
                selected = sorted(additions, key=lambda uri: (-additions[uri], uri))[:2]
                predictions[sentence] = baseline[sentence] | set(selected)
            comparisons[f"{name}_{score}_{margin}"] = predictions
    return {
        "scored_sentences": len(eligible), "queries": len(texts), "dense_seconds": round(elapsed, 3),
        "matrix_bytes": artifact.embeddings.nbytes,
        "gold_span_recall_at_1": sum(dense[span][0][0] in ids for span, ids in gold_spans.items()) / len(gold_spans),
        "gold_span_recall_at_5": sum(any(uri in ids for uri, _ in dense[span]) for span, ids in gold_spans.items())
        / len(gold_spans),
        "nil_span_threshold_accepts": sum(dense[s][0][1] >= 0.82 and dense[s][0][1] - dense[s][1][1] >= 0.08
                                          for s in nil - gold_spans.keys()),
        "comparisons": {name: summarise_predictions(sum(len(ids & expected[s]) for s, ids in predictions.items()),
                                                      sum(map(len, predictions.values())),
                                                      sum(len(expected[s]) for s in eligible))
                        for name, predictions in comparisons.items()},
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    source = (settings.processed_data_dir / "skills.json").read_bytes()
    resolver = LexicalResolver({row["conceptUri"]: row for row in json.loads(source)})
    artifact = load_embeddings_artifact(settings.skills_embeddings_path)
    encoder = load_local_minilm()
    if encoder is None or artifact.dimension != encoder.dimension or set(artifact.uris) != resolver.skills.keys():
        raise SystemExit("The local encoder and aligned ESCO catalogue embeddings are required.")
    if artifact.metadata.get("model_name") != "sentence-transformers/all-MiniLM-L6-v2":
        raise SystemExit("The ESCO catalogue embedding family does not match the local encoder.")
    with ZipFile(args.archive) as archive:
        rows = [row for subset in FILES["validation"] for row in load_rows(archive, subset)]
    print(json.dumps({"archive_sha256": sha256(args.archive.read_bytes()).hexdigest(),
                      "matrix_metadata": artifact.metadata, **evaluate(rows, resolver, encoder, artifact)}, indent=2))


if __name__ == "__main__":
    main()
