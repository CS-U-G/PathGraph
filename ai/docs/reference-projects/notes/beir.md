# beir

[Reference index](../INDEX.md) | [Transfer map](../TRANSFER_MAP.md)

**Purpose:** Retrieval benchmarking and consistent relevance metrics.

**Upstream:** [https://github.com/beir-cellar/beir](https://github.com/beir-cellar/beir).

**Snapshot:** supplied ZIP `beir-main.zip`; reported GitHub archive commit `ef83d29307061c65d04b035b4f4e7c18bd8374af`. No upstream refresh performed. See [manifest](../manifest.json) for checksums and exact archive-to-Windows filename mapping.

## What is available

GenericDataLoader provides corpus/query/qrels loading; EvaluateRetrieval provides common retrieval and custom-metric entry points. Use this as an offline evaluator pattern for lexical, dense and reranked results.

## Start with these files

- [beir/datasets/data_loader.py](../../../references/projects/beir/beir/datasets/data_loader.py)
- [beir/retrieval/evaluation.py](../../../references/projects/beir/beir/retrieval/evaluation.py)
- [beir/retrieval/search/dense/exact_search.py](../../../references/projects/beir/beir/retrieval/search/dense/exact_search.py)
- [examples/retrieval/evaluation/custom/evaluate_custom_dataset.py](../../../references/projects/beir/examples/retrieval/evaluation/custom/evaluate_custom_dataset.py)

## Proposed PathGraph bridge

Define PathGraph queries, skill/resource documents and independent relevance judgments; adapt IDs and metric definitions before comparing systems. BEIR retrieval relevance does not establish prerequisite readiness.

Targets:

- [ai/src/pathgraph_ai/benchmarks/runner.py](../../../../ai/src/pathgraph_ai/benchmarks/runner.py)
- [ai/src/pathgraph_ai/benchmarks/metrics.py](../../../../ai/src/pathgraph_ai/benchmarks/metrics.py)
- [ai/src/pathgraph_ai/recommenders/hybrid_rank.py](../../../../ai/src/pathgraph_ai/recommenders/hybrid_rank.py)

## Limitations found during inspection

External model/data downloads and optional engines are referenced by examples. No packages were installed or examples executed.

## License and provenance

**Observed:** Apache-2.0. Preserve the supplied LICENSE and relevant notices when adapting code. The README points to beir-cellar; archive identity is recorded without assuming it is the latest upstream version.

- [LICENSE](../../../references/projects/beir/LICENSE)

**Status:** inspected for discovery and potential adaptation; not integrated, executed or performance-validated. Read relevant source before transfer; record selected files, changes, attribution and tests with any future implementation.
