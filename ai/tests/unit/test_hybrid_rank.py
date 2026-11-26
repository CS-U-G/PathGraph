import numpy as np
import pytest

from pathgraph_ai.embeddings.artifact import EmbeddingArtifact
from pathgraph_ai.recommenders.hybrid_rank import CareerSimilarity, bm25_scores, reciprocal_rank_scores


def test_bm25_prefers_matching_glossary_terms():
    scores = bm25_scores("cloud monitoring", "track system health", {
        "cloud": ("cloud monitoring", "measure system health"),
        "generic": ("health", "health and fitness"),
        "unrelated": ("soil", "plants and soil"),
    })
    assert scores["cloud"] > scores["generic"] > scores["unrelated"] == 0


def test_fusion_gives_ties_one_rank_and_ignores_absent_candidates():
    result = reciprocal_rank_scores([({"b": 3, "a": 3, "c": 1}, 1), ({"c": 2}, 1)])
    assert result == {"a": 1 / 11, "b": 1 / 11, "c": 1 / 13 + 1 / 11}


def test_similarity_requires_a_compatible_embedding_pair():
    skill = EmbeddingArtifact(np.array([[1, 0], [0, 5]]), ["data", "web"],
                              {"model_name": "test", "model_revision": "one", "entity_type": "skill"})
    occupation = EmbeddingArtifact(np.array([[4, 0]]), ["analyst"],
                                   {"model_name": "test", "model_revision": "two", "entity_type": "occupation"})
    with pytest.raises(ValueError, match="model_revision"):
        CareerSimilarity(skill, occupation)
    occupation.metadata["model_revision"] = "one"
    assert CareerSimilarity(skill, occupation).scores("analyst", ["data", "web", "missing"]) == {
        "data": 1.0, "web": 0.0,
    }
