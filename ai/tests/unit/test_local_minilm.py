import json

import numpy as np
import pytest

from pathgraph_ai.adapters.lexical_resolver import LexicalResolver
from pathgraph_ai.embeddings.artifact import load_embeddings_artifact
from pathgraph_ai.embeddings.local_minilm import ExperimentalSkillLinker, LocalMiniLM, load_local_minilm
from pathgraph_ai.settings import settings


class FakeEncoder:
    def encode(self, texts):
        vectors = {"Vue": [1.0, 0.0], "Postgres": [0.0, 1.0], "UI components": [1.0, 0.0],
                   "uncertain": [0.6, 0.6]}
        return np.asarray([vectors[text] for text in texts])


def test_pinned_loader_and_lexical_fallback(tmp_path):
    config = {"model": "sentence-transformers/all-MiniLM-L6-v2", "revision": settings.local_model_revision,
              "onnx": "onnx/model.onnx", "tokenizer": "tokenizer.json", "max_tokens": 256, "dimension": 384}
    (tmp_path / "pathgraph-model.json").write_text(json.dumps(config), encoding="utf-8")
    fake = FakeEncoder()
    called = []

    def factory(*args):
        called.append(args)
        return fake

    assert load_local_minilm(tmp_path, factory) is None
    assert not called
    (tmp_path / "onnx").mkdir()
    (tmp_path / config["onnx"]).touch()
    (tmp_path / config["tokenizer"]).touch()
    assert load_local_minilm(tmp_path, factory) is fake
    assert called[0][-2:] == (256, 384)

    lexical = LexicalResolver({
        "ui": {"preferredLabel": "Vue", "computing_terms": ["Vue"]},
        "db": {"preferredLabel": "Postgres", "computing_terms": ["Postgres"]},
    })
    assert ExperimentalSkillLinker(lexical, None).resolve("UI components") == (lexical.resolve("UI components"), None)
    experimental = ExperimentalSkillLinker(lexical, fake)
    match, candidate = experimental.resolve("UI components")
    assert not match.can_carry_proficiency
    assert candidate is not None and candidate.uri == "ui"
    assert experimental.resolve("uncertain")[1] is None
    assert experimental.resolve("Vue")[1] is None


def test_index_reuses_embeddings_and_invalidates_changed_labels(tmp_path):
    encoder = object.__new__(LocalMiniLM)
    cache = tmp_path / "computing_embeddings.npz"
    encoder.index_cache = (cache, "pinned-configuration")
    encoder.dimension = 2
    calls = []

    def encode(texts):
        calls.append(list(texts))
        return FakeEncoder().encode(texts)

    encoder.encode = encode
    lexical = LexicalResolver({"ui": {"preferredLabel": "Vue", "computing_terms": ["Vue"]}})
    cold = ExperimentalSkillLinker(lexical, encoder)
    warm = ExperimentalSkillLinker(lexical, encoder)
    assert cache.is_file() and calls == [["Vue"]]
    np.testing.assert_array_equal(cold.embeddings, warm.embeddings)

    renamed = LexicalResolver({"ui": {"preferredLabel": "Postgres", "computing_terms": ["Postgres"]}})
    renewed = ExperimentalSkillLinker(renamed, encoder)
    assert calls == [["Vue"], ["Postgres"]]
    np.testing.assert_array_equal(renewed.embeddings, [[0.0, 1.0]])


@pytest.mark.parametrize(("overrides", "error"), [
    ({"uris": "ui"}, "one-dimensional"),
    ({"uris": [["ui"]]}, "one-dimensional"),
    ({"uris": ["ui", "extra"]}, "embeddings rows"),
    ({"metadata": "[]"}, "JSON object"),
    ({"metadata": ["{}"]}, "scalar JSON object"),
    ({"embeddings": [1.0, 0.0]}, "invalid ndim"),
    ({"embeddings": [[1.0]]}, None),
])
def test_index_rebuilds_malformed_cache_and_reuses_replacement(tmp_path, overrides, error):
    cache = tmp_path / "computing_embeddings.npz"
    encoder = object.__new__(LocalMiniLM)
    encoder.index_cache = (cache, "pinned-configuration")
    encoder.dimension = 2
    lexical = LexicalResolver({"ui": {"preferredLabel": "Vue", "computing_terms": ["Vue"]}})
    encoder.encode = FakeEncoder().encode
    ExperimentalSkillLinker(lexical, encoder)
    with np.load(cache, allow_pickle=False) as archive:
        metadata = archive["metadata"]
    np.savez(cache, **{"embeddings": [[0.0, 1.0]], "uris": ["ui"], "metadata": metadata, **overrides})
    if error:
        with pytest.raises(ValueError, match=error):
            load_embeddings_artifact(cache)

    rebuilt = ExperimentalSkillLinker(lexical, encoder)
    np.testing.assert_array_equal(rebuilt.embeddings, [[1.0, 0.0]])

    def unexpected_encode(_):
        pytest.fail("The replacement cache should be reused without encoding")

    encoder.encode = unexpected_encode
    reused = ExperimentalSkillLinker(lexical, encoder)
    np.testing.assert_array_equal(reused.embeddings, rebuilt.embeddings)
