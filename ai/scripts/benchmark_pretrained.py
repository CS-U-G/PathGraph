"""Compare local pretrained skill retrieval models on one fixed ESCO catalog."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import sys
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from statistics import mean
from time import perf_counter

import numpy as np

from pathgraph_ai.embeddings.text_serializer import ESCOTextSerializer
from pathgraph_ai.evaluation.metrics import mean_reciprocal_rank, precision_at_k, recall_at_k
from pathgraph_ai.pipelines.data_loader import ESCODataLoader
from pathgraph_ai.settings import settings


ROOT = Path(__file__).resolve().parents[1]
MINILM = ("sentence-transformers/all-MiniLM-L6-v2", "1110a243fdf4706b3f48f1d95db1a4f5529b4d41")
EMBEDDERS = {
    "minilm-fp32": MINILM,
    "minilm-int8": MINILM,
    "bge-m3": ("BAAI/bge-m3", "5617a9f61b028005a4858fdac845db406aefb181"),
    "qwen3-embedding": ("Qwen/Qwen3-Embedding-0.6B", "97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3"),
}
RERANKERS = {
    "bge": ("BAAI/bge-reranker-v2-m3", "953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e"),
    "qwen3": ("Qwen/Qwen3-Reranker-0.6B", "e61197ed45024b0ed8a2d74b80b4d909f1255473"),
}
MINILM_FILES = {
    "minilm-fp32": "model.onnx",
    "minilm-int8": "model_quint8_avx2.onnx",
}
MINILM_HASHES = {
    "tokenizer.json": "be50c3628f2bf5bb5e3a7f17b1f74611b2561a3a27eeab05e5aa30f411572037",
    "model.onnx": "6fd5d72fe4589f189f8ebc006442dbb529bb7ce38f8082112682524616046452",
    "model_quint8_avx2.onnx": "b941bf19f1f1283680f449fa6a7336bb5600bdcd5f84d10ddc5cd72218a0fd21",
}
INSTRUCTION = "Find the taxonomy concept equivalent to the competency mentioned in the query."
MINILM_CONTEXT_LIMIT = 256


def sha256(path: Path) -> str:
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def local_snapshot(cache: Path, model: tuple[str, str]) -> Path:
    name, revision = model
    path = cache / f"models--{name.replace('/', '--')}" / "snapshots" / revision
    if not (path / "config.json").is_file():
        raise FileNotFoundError(f"Pinned local snapshot missing: {name}@{revision}")
    return path


def load_embedder(args: argparse.Namespace):
    if args.model in MINILM_FILES:
        from onnxruntime import InferenceSession, SessionOptions
        from tokenizers import Tokenizer

        if args.minilm_dir is None:
            raise ValueError("--minilm-dir is required for MiniLM")
        tokenizer_path = args.minilm_dir / "tokenizer.json"
        weights_path = args.minilm_dir / MINILM_FILES[args.model]
        files = {p.name: sha256(p) for p in (tokenizer_path, weights_path)}
        for name, digest in files.items():
            if digest != MINILM_HASHES[name]:
                raise ValueError(f"{name} differs from the pinned MiniLM release")
        tokenizer = Tokenizer.from_file(str(tokenizer_path))
        tokenizer.enable_truncation(max_length=args.max_tokens)
        pad_id = tokenizer.token_to_id("[PAD]")
        options = SessionOptions()
        options.intra_op_num_threads = args.threads
        options.inter_op_num_threads = 1
        session = InferenceSession(str(weights_path), sess_options=options, providers=["CPUExecutionProvider"])
        input_names = {item.name for item in session.get_inputs()}

        def encode(texts: list[str], *, query: bool = False) -> np.ndarray:
            # A fixed indexing shape lets ONNX Runtime reuse allocations across batches.
            tokenizer.enable_padding(pad_id=pad_id, length=None if query else args.max_tokens)
            tokens = tokenizer.encode_batch(texts)
            mask = np.asarray([token.attention_mask for token in tokens], dtype=np.int64)
            inputs = {
                "input_ids": np.asarray([token.ids for token in tokens], dtype=np.int64),
                "attention_mask": mask,
                "token_type_ids": np.asarray([token.type_ids for token in tokens], dtype=np.int64),
            }
            hidden = session.run(["last_hidden_state"], {key: inputs[key] for key in input_names})[0]
            return np.einsum("bld,bl->bd", hidden, mask.astype(np.float32)) / mask.sum(axis=1, keepdims=True)

        return encode, files

    import torch
    from sentence_transformers import SentenceTransformer

    torch.set_num_threads(args.threads)
    model = SentenceTransformer(str(local_snapshot(args.hf_cache, EMBEDDERS[args.model])),
                                device="cpu", local_files_only=True, trust_remote_code=False)
    model.max_seq_length = args.max_tokens

    def encode(texts: list[str], *, query: bool = False) -> np.ndarray:
        prompt = f"Instruct: {INSTRUCTION}\nQuery: " if query and args.model == "qwen3-embedding" else ""
        return model.encode(texts, prompt=prompt, batch_size=args.batch_size, show_progress_bar=False)

    return encode, None


def load_reranker(args: argparse.Namespace):
    import torch
    from sentence_transformers import CrossEncoder

    torch.set_num_threads(args.threads)
    options = {}
    if args.reranker == "qwen3":
        options = {"prompts": {"query": INSTRUCTION}, "default_prompt_name": "query"}
    model = CrossEncoder(str(local_snapshot(args.hf_cache, RERANKERS[args.reranker])),
                         device="cpu", max_length=args.max_tokens, local_files_only=True,
                         trust_remote_code=False, **options)
    return model


def unit_vectors(matrix: np.ndarray) -> np.ndarray:
    matrix = np.asarray(matrix, dtype=np.float32)
    norms = np.linalg.norm(matrix, axis=1, keepdims=True)
    if not np.isfinite(norms).all() or np.any(norms == 0):
        raise ValueError("Encoder returned invalid vectors")
    return matrix / norms


def load_legacy_index(path: Path, uris: tuple[str, ...], texts: tuple[str, ...], encode):
    from pathgraph_ai.embeddings.artifact import load_embeddings_artifact

    archive = load_embeddings_artifact(path)
    positions = {uri: i for i, uri in enumerate(archive.uris)}
    if archive.shape != (len(uris), 384) or positions.keys() != set(uris):
        raise ValueError("Legacy index must contain exactly the benchmark catalog and 384 dimensions")
    if archive.metadata.get("model_name") != MINILM[0]:
        raise ValueError("Legacy index metadata must name the MiniLM encoder")
    index = unit_vectors(archive.embeddings[[positions[uri] for uri in uris]])
    sample = np.linspace(0, len(uris) - 1, min(28, len(uris)), dtype=int)
    probe = np.vstack([unit_vectors(encode([texts[i]], query=True))[0] for i in sample])
    similarities = (index[sample] * probe).sum(axis=1)
    evidence = {
        "sha256": sha256(path),
        "recorded_metadata": archive.metadata,
        "paired_document_cosine": {"count": len(sample), "min": float(similarities.min()),
                                   "median": float(np.median(similarities))},
    }
    return index, evidence


def build_index(texts: tuple[str, ...], encode, batch_size: int) -> np.ndarray:
    # Process similar lengths together for embedders with dynamic padding.
    order = sorted(range(len(texts)), key=lambda i: len(texts[i]))
    first_rows = order[:batch_size]
    first_embeddings = unit_vectors(encode([texts[i] for i in first_rows]))
    index = np.empty((len(texts), first_embeddings.shape[1]), dtype=np.float32)
    index[first_rows] = first_embeddings
    for start in range(batch_size, len(order), batch_size):
        rows = order[start:start + batch_size]
        index[rows] = unit_vectors(encode([texts[i] for i in rows]))
        if start % (100 * batch_size) == 0:
            print(f"Encoded {start}/{len(texts)} ESCO concepts (peak {peak_rss_mib():.0f} MiB)",
                  file=sys.stderr, flush=True)
    return index


def metrics(queries: list[dict], predictions: list[dict]) -> dict:
    positives = [(set(query["relevant_uris"]), [item["uri"] for item in row["candidates"]])
                 for query, row in zip(queries, predictions, strict=True) if query["relevant_uris"]]
    unknown = [row for query, row in zip(queries, predictions, strict=True) if not query["relevant_uris"]]
    return {
        "queries_with_relevant_concept": len(positives),
        "precision_at_1": mean(precision_at_k(ranks, gold, 1) for gold, ranks in positives) if positives else None,
        "precision_at_5": mean(precision_at_k(ranks, gold, 5) for gold, ranks in positives) if positives else None,
        "recall_at_5": mean(recall_at_k(ranks, gold, 5) for gold, ranks in positives) if positives else None,
        "mrr_at_5": mean_reciprocal_rank([ranks[:5] for _, ranks in positives], [gold for gold, _ in positives])
        if positives else None,
        "expected_abstentions": len(unknown),
        "unknowns_with_returned_candidate": sum(bool(row["candidates"]) for row in unknown),
    }


def peak_rss_mib() -> float:
    if sys.platform == "win32":
        import ctypes
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (name, ctypes.c_size_t) for name in (
                    "PeakWorkingSetSize", "WorkingSetSize", "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                    "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage", "PagefileUsage", "PeakPagefileUsage",
                )
            ]

        counters = Counters(cb=ctypes.sizeof(Counters))
        get_current_process = ctypes.windll.kernel32.GetCurrentProcess
        get_current_process.restype = wintypes.HANDLE
        get_process_memory = ctypes.windll.psapi.GetProcessMemoryInfo
        get_process_memory.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        get_process_memory.restype = wintypes.BOOL
        if not get_process_memory(get_current_process(), ctypes.byref(counters), counters.cb):
            raise OSError("Could not read Windows process memory")
        return counters.PeakWorkingSetSize / 2**20

    import resource

    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return value / (2**20 if sys.platform == "darwin" else 2**10)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=EMBEDDERS, default="minilm-fp32")
    parser.add_argument("--minilm-dir", type=Path, help="Pinned ONNX file(s) and tokenizer.json")
    parser.add_argument("--hf-cache", type=Path, default=Path.home() / ".cache/huggingface/hub")
    parser.add_argument("--reranker", choices=RERANKERS)
    parser.add_argument("--catalog-dir", type=Path, default=settings.raw_data_dir)
    parser.add_argument("--dataset", type=Path, default=ROOT / "tests/fixtures/engineering_upgrade/matching.json")
    parser.add_argument("--legacy-minilm-index", type=Path,
                        help="Diagnostic against a revision-unpinned MiniLM NPZ instead of rebuilding")
    parser.add_argument("--shortlist-from", type=Path, action="append", default=[],
                        help="Fresh sensitivity run over candidates from one or more earlier reports plus gold concepts")
    parser.add_argument("--threads", type=int, default=4)
    parser.add_argument("--batch-size", type=int, default=16)
    parser.add_argument("--max-tokens", type=int, default=64)
    args = parser.parse_args()
    if args.threads < 1 or args.batch_size < 1:
        parser.error("--threads and --batch-size must be positive")
    if not 32 <= args.max_tokens <= MINILM_CONTEXT_LIMIT:
        parser.error("--max-tokens must be between 32 and 256 for a comparable experiment")
    if args.legacy_minilm_index is not None and args.model not in MINILM_FILES:
        parser.error("--legacy-minilm-index can only be used with a MiniLM variant")
    if args.legacy_minilm_index is not None and args.shortlist_from:
        parser.error("--shortlist-from requires fresh indexing")

    from unicodedata import normalize

    queries = json.loads(args.dataset.read_text(encoding="utf-8"))["queries"]
    query_texts = [normalize("NFKC", query["text"]).strip() for query in queries]
    if not query_texts or not all(query_texts) or len({query["id"] for query in queries}) != len(queries):
        parser.error("Dataset requires unique IDs and non-empty query texts")
    records = ESCODataLoader(args.catalog_dir).load_skills()
    catalog = sorted(ESCOTextSerializer().serialize_dataset(records, entity_type="skill"))
    full_catalog_size = len(catalog)
    catalog_digest = sha256(args.catalog_dir / "skills_en.csv")
    dataset_digest = sha256(args.dataset)
    gold_uris = {uri for query in queries for uri in query["relevant_uris"]}
    missing = gold_uris - {uri for uri, _ in catalog}
    if missing:
        parser.error(f"Labeled concepts missing from catalog: {sorted(missing)}")
    if args.shortlist_from:
        shortlist = set(gold_uris)
        for path in args.shortlist_from:
            source = json.loads(path.read_text(encoding="utf-8-sig"))
            if source["catalog_sha256"] != catalog_digest or source["dataset_sha256"] != dataset_digest:
                parser.error(f"Shortlist source uses different data: {path}")
            shortlist.update(candidate["uri"] for row in source["predictions"] for candidate in row["candidates"])
        catalog = [row for row in catalog if row[0] in shortlist]
    uris, texts = zip(*catalog, strict=True)

    started = perf_counter()
    encode, files = load_embedder(args)
    embedder_load_s = perf_counter() - started
    started = perf_counter()
    legacy = None
    if args.legacy_minilm_index is not None:
        index, legacy = load_legacy_index(args.legacy_minilm_index, uris, texts, encode)
    else:
        index = build_index(texts, encode, args.batch_size)
    index_s = perf_counter() - started
    print(f"Prepared index of {len(uris)} ESCO concepts in {index_s:.1f}s", file=sys.stderr)

    started = perf_counter()
    reranker = load_reranker(args) if args.reranker else None
    reranker_load_s = perf_counter() - started if reranker is not None else None
    top_n = 20 if reranker is not None else 5

    def rank(text: str, vector: np.ndarray) -> tuple[list[dict], list[dict]]:
        scores = index @ vector
        order = np.argsort(-scores, kind="stable")[:top_n]
        retrieval = [{"uri": uris[i], "score": float(scores[i])} for i in order]
        if reranker is None:
            return retrieval, retrieval
        pairs = [(text, texts[i]) for i in order]
        reranked = reranker.predict(pairs, batch_size=args.batch_size, show_progress_bar=False)
        if reranked.shape != (len(order),) or not np.isfinite(reranked).all():
            raise ValueError("Reranker must return one finite score per pair")
        final = np.argsort(-reranked, kind="stable")[:5]
        return retrieval, [{"uri": uris[order[j]], "score": float(reranked[j])} for j in final]

    rank(query_texts[0], unit_vectors(encode([query_texts[0]], query=True))[0])
    timings = []
    first, repeated, retrieval_only = [], [], []
    for repeat in range(2):
        for query, query_text in zip(queries, query_texts, strict=True):
            started = perf_counter()
            vector = unit_vectors(encode([query_text], query=True))[0]
            retrieval, final = rank(query_text, vector)
            timings.append(perf_counter() - started)
            (first if repeat == 0 else repeated).append({"id": query["id"], "candidates": final})
            if repeat == 0:
                retrieval_only.append({"id": query["id"], "candidates": retrieval[:5]})

    started = perf_counter()
    batch = unit_vectors(encode(query_texts, query=True))
    for query_text, vector in zip(query_texts, batch, strict=True):
        rank(query_text, vector)
    batch_s = perf_counter() - started
    paraphrase_indices = [i for i, query in enumerate(queries) if query["id"].startswith("phrase-")]
    versions = {}
    for package in ("numpy", "onnxruntime", "tokenizers", "sentence-transformers", "torch", "transformers"):
        try:
            versions[package] = version(package)
        except PackageNotFoundError:
            continue
    result = {
        "model": dict(zip(("name", "revision"), EMBEDDERS[args.model], strict=True)),
        "variant": args.model,
        "model_file_sha256": files,
        "reranker": dict(zip(("name", "revision"), RERANKERS[args.reranker], strict=True)) if args.reranker else None,
        "dataset_sha256": dataset_digest,
        "catalog_sha256": catalog_digest,
        "catalog_size": len(uris),
        "full_catalog_size": full_catalog_size,
        "shortlist_source_sha256": [sha256(path) for path in args.shortlist_from],
        "index_bytes": index.nbytes,
        "legacy_index_diagnostic": legacy,
        "environment": {"python": platform.python_version(), "system": platform.system(),
                        "processor": platform.processor(), "logical_cpus": os.cpu_count(), "packages": versions},
        "config": {"model_threads": args.threads, "batch_size": args.batch_size, "max_tokens": args.max_tokens,
                   "reranker_shortlist": top_n if reranker is not None else None,
                   "openblas_threads": os.environ.get("OPENBLAS_NUM_THREADS")},
        "performance": {"embedder_load_seconds": embedder_load_s, "index_prepare_seconds": index_s,
                        "reranker_load_seconds": reranker_load_s,
                        "warm_p50_ms": float(np.percentile(timings, 50) * 1000),
                        "warm_p95_ms": float(np.percentile(timings, 95) * 1000),
                        "warm_requests_per_s": len(timings) / sum(timings),
                        "batch_queries_per_s": len(queries) / batch_s, "process_peak_rss_mib": peak_rss_mib()},
        "exact_repeat_agreement": first == repeated,
        "metrics": metrics(queries, first),
        "retrieval_only_metrics": metrics(queries, retrieval_only) if reranker is not None else None,
        "paraphrase_metrics": metrics([queries[i] for i in paraphrase_indices], [first[i] for i in paraphrase_indices]),
        "predictions": first,
    }
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
