"""Hybrid relevance over an already eligible set of study options."""

from __future__ import annotations

from collections import Counter
from collections.abc import Mapping, Sequence
from functools import lru_cache
from math import log1p
from pathlib import Path
from statistics import mean

import numpy as np

from pathgraph_ai.adapters.lexical_resolver import normalize_text
from pathgraph_ai.embeddings.artifact import EmbeddingArtifact, load_embeddings_artifact


class CareerSimilarity:
    """Cosine scores for ESCO skills and occupations in one embedding space."""

    def __init__(self, skills: EmbeddingArtifact, occupations: EmbeddingArtifact) -> None:
        if skills.dimension == 0 or skills.dimension != occupations.dimension:
            raise ValueError("Hybrid ranking requires equal nonzero embedding dimensions.")
        for field in ("model_name", "model_revision"):
            if skills.metadata.get(field) != occupations.metadata.get(field):
                raise ValueError(f"Hybrid ranking requires matching embedding {field}.")
        if not skills.metadata.get("model_name"):
            raise ValueError("Hybrid ranking requires the embedding model name.")
        if skills.metadata.get("entity_type") != "skill" or occupations.metadata.get("entity_type") != "occupation":
            raise ValueError("Hybrid ranking requires separate skill and occupation artifacts.")
        self.skills = self._normalised(skills)
        self.occupations = self._normalised(occupations)

    @staticmethod
    def _normalised(artifact: EmbeddingArtifact) -> dict[str, np.ndarray]:
        vectors = artifact.embeddings
        norms = np.linalg.norm(vectors, axis=1)
        if not artifact.uris or len(artifact.uris) != len(set(artifact.uris)):
            raise ValueError("Hybrid ranking requires unique, nonempty embedding URI mappings.")
        if not np.isfinite(norms).all() or np.any(norms == 0):
            raise ValueError("Hybrid ranking requires finite, nonzero vectors.")
        return dict(zip(artifact.uris, vectors / norms[:, None], strict=True))

    def scores(self, occupation: str, candidates: Sequence[str]) -> dict[str, float]:
        if occupation not in self.occupations:
            raise ValueError("Hybrid ranking has no embedding for the requested occupation.")
        query = self.occupations[occupation]
        return {
            uri: float(self.skills[uri] @ query)
            for uri in candidates if uri in self.skills
        }


@lru_cache(maxsize=2)
def load_career_similarity(skill_path: Path, occupation_path: Path) -> CareerSimilarity:
    """Load a precomputed pair once per process. Paths identify the graph release."""
    return CareerSimilarity(load_embeddings_artifact(skill_path), load_embeddings_artifact(occupation_path))


@lru_cache(maxsize=16_384)
def _tokens(text: str) -> tuple[str, ...]:
    return tuple(token for token in normalize_text(text).split() if len(token) > 1 and not token.isdecimal())


def bm25_scores(
    title: str, description: str, documents: Mapping[str, tuple[str, str]],
) -> dict[str, float]:
    """BM25 over skill descriptions with an extra copy of each skill's title."""
    if not documents:
        return {}
    query_terms = set(_tokens(description)) | set(_tokens(title))
    title_terms = set(_tokens(title))
    counts = {
        uri: Counter(_tokens(label) * 2 + _tokens(details))
        for uri, (label, details) in documents.items()
    }
    lengths = {uri: sum(tokens.values()) for uri, tokens in counts.items()}
    average = mean(lengths.values()) or 1.0
    frequency = Counter(term for tokens in counts.values() for term in tokens.keys() & query_terms)
    weights = {
        term: log1p((len(counts) - df + 0.5) / (df + 0.5)) * (2.0 if term in title_terms else 1.0)
        for term, df in frequency.items()
    }
    scores = {}
    for uri, tokens in counts.items():
        length_factor = 1.2 * (0.25 + 0.75 * lengths[uri] / average)
        scores[uri] = sum(
            weights[term] * value * 2.2 / (value + length_factor)
            for term, value in sorted(tokens.items()) if term in weights
        )
    return scores


def reciprocal_rank_scores(
    sources: Sequence[tuple[Mapping[str, float], float]], *, offset: int = 10,
) -> dict[str, float]:
    """Fuse ordinal signals. Equal scores share a rank, absent items receive no vote."""
    combined: Counter[str] = Counter()
    for scores, weight in sources:
        previous = None
        rank = 0
        for index, (uri, score) in enumerate(sorted(scores.items(), key=lambda item: (-item[1], item[0])), 1):
            if score != previous:
                rank = index
            combined[uri] += weight / (offset + rank)
            previous = score
    return dict(combined)
