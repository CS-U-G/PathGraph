import json

import numpy as np

from pathgraph_ai.adapters.lexical_resolver import LexicalResolver
from pathgraph_ai.embeddings.local_minilm import ExperimentalSkillLinker, load_local_minilm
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
