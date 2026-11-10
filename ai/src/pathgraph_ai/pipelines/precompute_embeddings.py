"""Offline Embedding Precomputation Module for PathGraph.

Precomputes dense vector embeddings for ESCO skills and occupations using
SkillEmbeddingModel and ESCOTextSerializer. Saves embeddings, stable ESCO URI
mappings, and metadata into compressed NumPy (.npz) artifacts with exact row-to-vector
alignment.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import logging
import re
import sys
import zipfile
from datetime import datetime, timezone
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from typing import Any
from time import perf_counter

from pathgraph_ai.embeddings.artifact import (
    EmbeddingArtifact,
    load_embeddings_artifact,
    save_embeddings_artifact,
)
from pathgraph_ai.embeddings.model import SkillEmbeddingModel
from pathgraph_ai.embeddings.text_serializer import ESCOTextSerializer
from pathgraph_ai.pipelines.data_loader import ESCODataLoader
from pathgraph_ai.settings import settings

try:
    import numpy as np
except ImportError:
    np = None

logger = logging.getLogger(__name__)
_COMMIT_REVISION = re.compile(r"^(?:[0-9a-f]{40}|[0-9a-f]{64})$", re.IGNORECASE)


def _runtime_versions() -> dict[str, str]:
    versions = {}
    for distribution in ("numpy", "sentence-transformers", "transformers", "torch", "tokenizers"):
        try:
            versions[distribution] = version(distribution)
        except PackageNotFoundError:
            versions[distribution] = "not-installed"
    return versions


class OfflineEmbeddingPrecomputer:
    """Orchestrates batch text serialization and vector precomputation for ESCO."""

    def __init__(
        self,
        model: SkillEmbeddingModel | None = None,
        model_name: str | None = None,
        serializer: ESCOTextSerializer | None = None,
        batch_size: int = 128,
        data_loader: ESCODataLoader | None = None,
        output_dir: str | Path | None = None,
        model_revision: str | None = None,
    ) -> None:
        """Initializes the precomputer without loading model weights into memory.

        Args:
            model: Optional pre-configured SkillEmbeddingModel instance.
            model_name: Model name if creating a new SkillEmbeddingModel.
            serializer: Optional ESCOTextSerializer instance.
            batch_size: Number of entity texts per model inference batch.
            data_loader: Optional ESCODataLoader instance.
            output_dir: Directory where precomputed artifacts are stored.
                        Defaults to settings.processed_data_dir.
            model_revision: Immutable model revision for safe artifact reuse.
        """
        if batch_size <= 0:
            raise ValueError(f"batch_size must be a positive integer, got {batch_size}.")

        self.model_revision = model_revision or getattr(model, "model_revision", None)
        self.model = model or SkillEmbeddingModel(
            model_name=model_name or settings.model_name,
            model_revision=self.model_revision,
        )
        self.serializer = serializer or ESCOTextSerializer()
        self.batch_size = batch_size
        self.cache_hits = 0
        self.cache_misses = 0
        self.data_loader = data_loader or ESCODataLoader(raw_data_dir=settings.raw_data_dir)

        if output_dir is None:
            self.output_dir = settings.processed_data_dir
        else:
            self.output_dir = Path(output_dir)

    def compute_embeddings(
        self,
        texts: list[str],
        show_progress: bool = True,
    ) -> Any:
        """Encodes texts in configurable batches using the underlying SkillEmbeddingModel.

        Ensures the model is loaded only upon explicit invocation. Validates batch
        shapes and detects non-finite vector values.

        Args:
            texts: List of non-empty text strings to encode.
            show_progress: Whether to log batch encoding progress.

        Returns:
            2D numpy array of shape (len(texts), D) with float32 values.
        """
        if np is None:
            raise ImportError("NumPy is required to compute and store embedding matrices.")

        if not texts:
            raise ValueError("Input text list for embedding computation cannot be empty.")

        if not self.model.is_loaded:
            logger.info("Loading sentence transformer model '%s'...", self.model.model_name)
            self.model.load_model()

        embeddings_list: list[Any] = []
        total_texts = len(texts)
        total_batches = (total_texts + self.batch_size - 1) // self.batch_size
        expected_dim: int | None = None

        for b_idx in range(total_batches):
            start = b_idx * self.batch_size
            end = min(start + self.batch_size, total_texts)
            batch = texts[start:end]

            if show_progress and total_batches > 1:
                logger.info(
                    "Encoding batch %d/%d (items %d-%d)...",
                    b_idx + 1,
                    total_batches,
                    start,
                    end,
                )

            batch_embs = self.model.encode(batch)
            if not isinstance(batch_embs, np.ndarray):
                batch_embs = np.asarray(batch_embs, dtype=np.float32)

            if batch_embs.ndim != 2:
                raise ValueError(
                    f"Model encode returned array with shape {batch_embs.shape}; expected 2D matrix."
                )

            if batch_embs.shape[0] != len(batch):
                raise ValueError(
                    f"Batch size mismatch: encoded {len(batch)} texts but received {batch_embs.shape[0]} rows."
                )

            if expected_dim is None:
                expected_dim = batch_embs.shape[1]
            elif batch_embs.shape[1] != expected_dim:
                raise ValueError(
                    f"Dimension mismatch in batch {b_idx}: expected {expected_dim}, got {batch_embs.shape[1]}."
                )

            if not np.all(np.isfinite(batch_embs)):
                raise ValueError(
                    f"Batch {b_idx} contains non-finite values (NaN or Inf)."
                )

            embeddings_list.append(batch_embs)

        full_matrix = np.vstack(embeddings_list).astype(np.float32, copy=False)
        return full_matrix

    def precompute(
        self,
        records: Any,
        entity_type: str,
        output_path: str | Path | None = None,
        source_file: str | None = None,
        save_artifact: bool = True,
        reuse_existing: bool = False,
        limit: int | None = None,
        show_progress: bool = False,
    ) -> EmbeddingArtifact:
        """Precomputes embeddings for an in-memory list of records and writes artifact to disk."""
        if not records:
            raise ValueError(f"Cannot precompute embeddings for empty {entity_type} dataset.")
        if reuse_existing and not save_artifact:
            raise ValueError("Artifact reuse requires save_artifact=True.")
        clean_etype = entity_type.strip().lower()
        if clean_etype not in ("skill", "occupation"):
            raise ValueError(f"entity_type must be 'skill' or 'occupation', got {entity_type!r}.")

        serialized_pairs = self.serializer.serialize_dataset(
            records=records,
            entity_type=clean_etype,
            strict_unique_keys=True,
        )
        uris = [p[0] for p in serialized_pairs]
        texts = [p[1] for p in serialized_pairs]

        target_path = Path(output_path) if output_path else self.output_dir / f"{clean_etype}s_embeddings.npz"
        cache_key = self._cache_key(clean_etype, serialized_pairs)
        if reuse_existing:
            if not self.model_revision or not _COMMIT_REVISION.fullmatch(self.model_revision):
                raise ValueError("Safe embedding reuse requires a full immutable --model-revision commit SHA.")
            if getattr(self.model, "model_revision", None) != self.model_revision:
                raise ValueError("The embedding model instance is not pinned to the requested model revision.")
            if target_path.is_file():
                try:
                    cached = load_embeddings_artifact(target_path)
                except (OSError, ValueError, EOFError, zipfile.BadZipFile) as exc:
                    logger.warning("Ignoring invalid embedding artifact %s (%s)", target_path, type(exc).__name__)
                else:
                    if cached.metadata.get("cache_key") == cache_key and cached.uris == uris:
                        self.cache_hits += 1
                        logger.info("embedding_artifact_cache_hit", extra={"path": str(target_path)})
                        return cached
                    logger.info("embedding_artifact_cache_miss", extra={"path": str(target_path), "reason": "dependencies_changed"})
                self.cache_misses += 1
            else:
                self.cache_misses += 1
                logger.info("embedding_artifact_cache_miss", extra={"path": str(target_path), "reason": "not_found"})

        started = perf_counter()
        emb_matrix = self.compute_embeddings(texts, show_progress=show_progress)
        elapsed = perf_counter() - started
        if emb_matrix.shape[0] != len(uris):
            raise ValueError(f"Alignment error: {emb_matrix.shape[0]} embeddings produced for {len(uris)} URIs.")
        logger.info(
            "Computed %dx%d embeddings in %.2fs (%.1f items/sec).",
            emb_matrix.shape[0], emb_matrix.shape[1], elapsed, len(texts) / max(elapsed, 0.001),
        )

        # Unit-normalize vectors
        norms = np.linalg.norm(emb_matrix, axis=1, keepdims=True)
        norms[norms == 0.0] = 1.0
        normalized_matrix = (emb_matrix / norms).astype(np.float32)

        metadata = {
            "model_name": self.model.model_name,
            "model_revision": self.model_revision,
            "entity_type": clean_etype,
            "embedding_dimension": int(normalized_matrix.shape[1]),
            "entity_count": int(normalized_matrix.shape[0]),
            "batch_size": self.batch_size,
            "created_at": datetime.now(timezone.utc).isoformat(),
            "format_version": "2.0",
            "source_file": source_file or f"{clean_etype}s_en.csv",
            "source_content_sha256": self._source_digest(serialized_pairs),
            "runtime_versions": _runtime_versions(),
            "cache_key": cache_key,
            "limit": limit,
        }

        artifact = EmbeddingArtifact(embeddings=normalized_matrix, uris=uris, metadata=metadata)
        if save_artifact:
            saved_path = save_embeddings_artifact(
                output_path=target_path,
                embeddings=normalized_matrix,
                uris=uris,
                metadata=metadata,
                save_metadata_json=True,
            )
            return load_embeddings_artifact(saved_path)
        return artifact

    @staticmethod
    def _source_digest(serialized_pairs: list[tuple[str, str]]) -> str:
        payload = json.dumps(serialized_pairs, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
        return hashlib.sha256(payload).hexdigest()

    def _cache_key(self, entity_type: str, serialized_pairs: list[tuple[str, str]]) -> str:
        """Fingerprint every input that can change the catalog vector values."""
        if not self.model_revision or not _COMMIT_REVISION.fullmatch(self.model_revision):
            return ""
        dependencies = {
            "artifact_schema": "2.0",
            "entity_type": entity_type,
            "model_name": self.model.model_name,
            "model_revision": self.model_revision,
            "source_content_sha256": self._source_digest(serialized_pairs),
            "runtime_versions": _runtime_versions(),
            "serializer": {
                "separator": self.serializer.separator,
                "include_alt_prefix": self.serializer.include_alt_prefix,
                "alt_prefix": self.serializer.alt_prefix,
            },
            "batch_size": self.batch_size,
        }
        payload = json.dumps(dependencies, sort_keys=True, ensure_ascii=False, separators=(",", ":"))
        return hashlib.sha256(payload.encode("utf-8")).hexdigest()

    def precompute_skills(
        self,
        records: Any = None,
        limit: int | None = None,
        output_path: str | Path | None = None,
        reuse_existing: bool = False,
    ) -> EmbeddingArtifact:
        if records is None:
            return self.precompute_entity_type("skills", limit=limit, reuse_existing=reuse_existing)
        return self.precompute(
            records=records, entity_type="skill", output_path=output_path, reuse_existing=reuse_existing,
        )

    def precompute_occupations(
        self,
        records: Any = None,
        limit: int | None = None,
        output_path: str | Path | None = None,
        reuse_existing: bool = False,
    ) -> EmbeddingArtifact:
        if records is None:
            return self.precompute_entity_type("occupations", limit=limit, reuse_existing=reuse_existing)
        return self.precompute(
            records=records, entity_type="occupation", output_path=output_path, reuse_existing=reuse_existing,
        )

    def precompute_entity_type(
        self,
        entity_type: str,
        limit: int | None = None,
        save_artifact: bool = True,
        filename_prefix: str | None = None,
        reuse_existing: bool = False,
    ) -> EmbeddingArtifact:
        """Precomputes and optionally saves embeddings for a single ESCO entity type.

        Args:
            entity_type: 'skills' (or 'skill') or 'occupations' (or 'occupation').
            limit: Optional maximum number of entity records to process.
            save_artifact: Whether to write the resulting matrix to .npz on disk.
            filename_prefix: Optional filename stem (defaults to entity_type).

        Returns:
            EmbeddingArtifact containing normalized embeddings, URIs, and metadata.
        """
        etype = entity_type.strip().lower()
        if "skill" in etype:
            logger.info("Loading skills dataset via ESCODataLoader...")
            records = self.data_loader.load_skills(limit=limit, deduplicate=True)
            default_prefix = "skills_embeddings"
            source_file = "skills_en.csv"
            kind = "skill"
        elif "occ" in etype:
            logger.info("Loading occupations dataset via ESCODataLoader...")
            records = self.data_loader.load_occupations(limit=limit, deduplicate=True)
            default_prefix = "occupations_embeddings"
            source_file = "occupations_en.csv"
            kind = "occupation"
        else:
            raise ValueError(
                f"Unknown entity_type '{entity_type}'. Expected 'skills' or 'occupations'."
            )

        if not records:
            raise ValueError(f"No records found for entity type '{entity_type}'.")

        prefix = filename_prefix or default_prefix
        out_path = self.output_dir / f"{prefix}.npz" if save_artifact else None
        logger.info("Preparing %d %s records for embedding...", len(records), kind)
        return self.precompute(
            records=records,
            entity_type=kind,
            output_path=out_path,
            source_file=source_file,
            save_artifact=save_artifact,
            reuse_existing=reuse_existing,
            limit=limit,
            show_progress=True,
        )

    def precompute_all(
        self,
        limit: int | None = None,
        save_artifact: bool = True,
        reuse_existing: bool = False,
    ) -> dict[str, EmbeddingArtifact]:
        """Precomputes embeddings for both skills and occupations."""
        results: dict[str, EmbeddingArtifact] = {}
        logger.info("=== Precomputing Skills Embeddings ===")
        results["skills"] = self.precompute_entity_type(
            entity_type="skills", limit=limit, save_artifact=save_artifact, reuse_existing=reuse_existing
        )
        logger.info("=== Precomputing Occupations Embeddings ===")
        results["occupations"] = self.precompute_entity_type(
            entity_type="occupations", limit=limit, save_artifact=save_artifact, reuse_existing=reuse_existing
        )
        return results


def main(args: Any = None) -> int:
    """CLI entrypoint for batch embedding precomputation."""
    parser = argparse.ArgumentParser(
        description="PathGraph ESCO Embedding Precomputation CLI"
    )
    parser.add_argument(
        "--entity-type",
        choices=["skills", "occupations", "all"],
        default="all",
        help="Entity type to encode into vector embeddings.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=128,
        help="Inference batch size.",
    )
    parser.add_argument(
        "--limit",
        type=int,
        default=None,
        help="Optional limit on records for test/verification runs.",
    )
    parser.add_argument(
        "--model-name",
        type=str,
        default="sentence-transformers/all-MiniLM-L6-v2",
        help="HuggingFace model identifier.",
    )
    parser.add_argument(
        "--model-revision",
        type=str,
        default=None,
        help="Full 40- or 64-character Hugging Face commit SHA; required with --reuse-existing.",
    )
    parser.add_argument(
        "--reuse-existing",
        action="store_true",
        help="Reuse an artifact only when its model revision, source text, serializer, and batch size match.",
    )
    parser.add_argument(
        "--output-dir",
        type=str,
        default=None,
        help="Output directory for .npz artifacts. Defaults to data/processed/.",
    )

    parsed_args = parser.parse_args(args)
    if parsed_args.reuse_existing and (
        not parsed_args.model_revision or not _COMMIT_REVISION.fullmatch(parsed_args.model_revision)
    ):
        parser.error("--reuse-existing requires a full immutable --model-revision commit SHA.")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    try:
        precomputer = OfflineEmbeddingPrecomputer(
            model_name=parsed_args.model_name,
            model_revision=parsed_args.model_revision,
            batch_size=parsed_args.batch_size,
            output_dir=parsed_args.output_dir,
        )

        if parsed_args.entity_type == "all":
            precomputer.precompute_all(limit=parsed_args.limit, reuse_existing=parsed_args.reuse_existing)
        else:
            precomputer.precompute_entity_type(
                entity_type=parsed_args.entity_type,
                limit=parsed_args.limit,
                reuse_existing=parsed_args.reuse_existing,
            )

        print("All requested precomputation tasks finished successfully.")
        return 0
    except ImportError as e:
        print(f"[ERROR] Required ML package is unavailable: {e}")
        print("Install required dependencies using: pip install torch sentence-transformers")
        return 1


if __name__ == "__main__":
    sys.exit(main())
