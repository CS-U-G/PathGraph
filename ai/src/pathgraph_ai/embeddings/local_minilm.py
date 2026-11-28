"""Optional, offline-only MiniLM retrieval for linking experiments."""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import file_digest
import json
import logging
from pathlib import Path
from typing import Callable, Protocol

import numpy as np

from pathgraph_ai.adapters.lexical_resolver import LexicalResolver, ResolutionResult
from pathgraph_ai.settings import AI_DIR, settings

logger = logging.getLogger(__name__)


class Encoder(Protocol):
    def encode(self, texts: list[str]) -> np.ndarray: ...


class LocalMiniLM:
    def __init__(self, model: Path, tokenizer: Path, max_tokens: int, dimension: int):
        from onnxruntime import InferenceSession
        from tokenizers import Tokenizer

        self.session = InferenceSession(str(model), providers=["CPUExecutionProvider"])
        self.tokenizer = Tokenizer.from_file(str(tokenizer))
        self.tokenizer.enable_truncation(max_length=max_tokens)
        self.tokenizer.enable_padding()
        self.inputs = {item.name for item in self.session.get_inputs()}
        self.output = next(
            (item.name for item in self.session.get_outputs()
             if item.name in {"sentence_embedding", "last_hidden_state"}),
            None,
        )
        if self.output is None or not {"input_ids", "attention_mask"} <= self.inputs:
            raise ValueError("Unexpected MiniLM ONNX input or output signature.")
        self.dimension = dimension

    def encode(self, texts: list[str]) -> np.ndarray:
        if not texts:
            return np.empty((0, self.dimension), dtype=np.float32)
        tokens = self.tokenizer.encode_batch(texts)
        masks = np.asarray([item.attention_mask for item in tokens], dtype=np.int64)
        values = {
            "input_ids": np.asarray([item.ids for item in tokens], dtype=np.int64),
            "attention_mask": masks,
            "token_type_ids": np.asarray([item.type_ids for item in tokens], dtype=np.int64),
        }
        result, = self.session.run([self.output], {name: values[name] for name in self.inputs})
        if result.ndim == 3:
            result = (result * masks[..., None]).sum(axis=1) / masks.sum(axis=1).clip(min=1)[:, None]
        if result.shape != (len(texts), self.dimension) or not np.isfinite(result).all():
            raise ValueError("MiniLM produced an invalid embedding batch.")
        return result.astype(np.float32)


def load_local_minilm(
    directory: Path = AI_DIR / "models" / "all-MiniLM-L6-v2",
    factory: Callable[[Path, Path, int, int], Encoder] = LocalMiniLM,
) -> Encoder | None:
    config = directory / "pathgraph-model.json"
    if not config.is_file():
        return None
    settings_file = json.loads(config.read_bytes())
    if (settings_file["model"], settings_file["revision"]) != (
        "sentence-transformers/all-MiniLM-L6-v2", settings.local_model_revision,
    ):
        raise ValueError("The local model configuration does not match the pinned MiniLM revision.")
    model, tokenizer = (directory / settings_file[key] for key in ("onnx", "tokenizer"))
    if not model.is_file() or not tokenizer.is_file():
        return None
    checksums = settings_file.get("sha256", {})
    for key, path in (("onnx", model), ("tokenizer", tokenizer)):
        if key in checksums:
            with path.open("rb") as stream:
                if file_digest(stream, "sha256").hexdigest() != checksums[key]:
                    logger.warning("Local MiniLM %s checksum mismatch; using lexical resolution.", key)
                    return None
    try:
        return factory(model, tokenizer, settings_file["max_tokens"], settings_file["dimension"])
    except ImportError:
        logger.info("MiniLM runtime dependencies unavailable; using lexical resolution.")
        return None


@dataclass(frozen=True)
class DenseCandidate:
    uri: str
    label: str
    score: float


class ExperimentalSkillLinker:
    """Offer dense candidates for lexical abstentions without transferring proficiency."""

    def __init__(self, lexical: LexicalResolver, encoder: Encoder | None):
        self.lexical = lexical
        self.encoder = encoder
        self.ids = sorted(uri for uri, skill in lexical.skills.items() if skill.get("computing_terms"))
        self.labels = [lexical.skills[uri]["preferredLabel"] for uri in self.ids]
        self.embeddings = None
        if encoder is not None and self.labels:
            batches = [encoder.encode(self.labels[i:i+64]) for i in range(0, len(self.labels), 64)]
            vectors = np.vstack(batches)
            self.embeddings = vectors / np.linalg.norm(vectors, axis=1, keepdims=True).clip(min=1e-9)

    def resolve(
        self, query: str, *, minimum_score: float = 0.82, minimum_margin: float = 0.08,
    ) -> tuple[ResolutionResult, DenseCandidate | None]:
        lexical = self.lexical.resolve(query)
        return lexical, self.suggest(query, lexical, minimum_score=minimum_score, minimum_margin=minimum_margin)

    def suggest(
        self, query: str, lexical: ResolutionResult, *, minimum_score: float = 0.82, minimum_margin: float = 0.08,
    ) -> DenseCandidate | None:
        if (
            lexical.can_carry_proficiency or lexical.status == "AMBIGUOUS"
            or self.encoder is None or self.embeddings is None or not query.strip()
        ):
            return None
        vector = self.encoder.encode([query])[0]
        norm = np.linalg.norm(vector)
        if not norm:
            return None
        scores = self.embeddings @ (vector / norm)
        ordered = sorted(range(len(scores)), key=lambda i: (-float(scores[i]), self.ids[i]))
        idx = ordered[0]
        score = float(scores[idx])
        if score < minimum_score or (len(ordered) > 1 and score - scores[ordered[1]] < minimum_margin):
            return None
        return DenseCandidate(self.ids[idx], self.labels[idx], score)
