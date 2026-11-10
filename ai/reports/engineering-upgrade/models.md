# Pretrained models and taxonomy audit

PathGraph’s original serving resolver used exact, alias, and fuzzy matching. The repository’s separate semantic utilities used `all-MiniLM-L6-v2` to embed English ESCO skills and occupations. The supplied skill matrix has 13,939 rows and 384 dimensions. Its metadata records the model name and source filename but omits the model revision and serializer fingerprint. The serving settings reference `e4ce9877abf3ed59ced85d2278e763d47d74e44a`, which differs from the locally cached MiniLM revision used for this experiment. The archived-index test includes a numerical alignment check because artifact metadata alone cannot establish compatibility. `build_embeddings.py` and `export_onnx.py` are placeholders. The offline builder lives in `pathgraph_ai.pipelines.precompute_embeddings`.

## Candidate comparison

| Candidate | Local integration and cost | Decision and source |
| --- | --- | --- |
| MiniLM-L6-v2 | English bi-encoder, 384-dimensional mean-pooled vectors, 256-token limit. CPU ONNX files are 90.4 MB FP32 and 23.0 MB AVX2 UINT8. Apache 2.0. | Run offline as a retrieval experiment using the pinned publisher export. [Model card](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41) · [ONNX files](https://huggingface.co/sentence-transformers/all-MiniLM-L6-v2/tree/1110a243fdf4706b3f48f1d95db1a4f5529b4d41/onnx) |
| BGE-M3 | Multilingual model with dense, sparse and multi-vector retrieval. Dense output is 1,024-dimensional. Publisher checkpoint is 2.27 GB. MIT. | Dense retrieval is available in the offline harness. Additional modes change the retrieval architecture and require their own experiment. No local effectiveness or timing result for this model. [Model card and files](https://huggingface.co/BAAI/bge-m3/tree/5617a9f61b028005a4858fdac845db406aefb181) |
| Qwen3-Embedding-0.6B | Multilingual instruction-aware model with up to 1,024 dimensions. Publisher weights are 1.19 GB. Apache 2.0. | The offline harness includes a task instruction for queries and uses the same concept texts as MiniLM. No local effectiveness or timing result. [Model card and files](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B/tree/97b0c614be4d77ee51c0cef4e5f07c00f9eb65b3) |
| BGE reranker v2 M3 | Multilingual cross-encoder scores each query and candidate jointly. Publisher weights are 2.27 GB. Apache 2.0. | Optional top-20 reranking. Compare against the same initial retrieval and report added latency. No local effectiveness or timing result. [Model card and files](https://huggingface.co/BAAI/bge-reranker-v2-m3/tree/953dc6f6f85a1b2dbfca4c34a2796e7dde08d41e) |
| Qwen3-Reranker-0.6B | Instruction-aware paired scorer derived from the model’s yes/no logits. Publisher weights are 1.19 GB. Apache 2.0. | Optional top-20 reranking with the published Sentence Transformers integration. No local effectiveness or timing result. [Model card and files](https://huggingface.co/Qwen/Qwen3-Reranker-0.6B/tree/e61197ed45024b0ed8a2d74b80b4d909f1255473) |
| ESCO 1.2.1 | The existing English catalog provides stable skill URIs, alternative labels, descriptions, and occupation requirements. ESCO is available in 28 languages. Commission reuse terms require acknowledgement. | Retain the taxonomy and its identifiers. Its hierarchy and associations have separate semantics from validated teaching prerequisites. This publication uses the ESCO classification of the European Commission. [ESCO download](https://esco.ec.europa.eu/en/use-esco/download) · [Reuse terms](https://esco.ec.europa.eu/en/about-esco/faq?page=1) |
| O*NET 31.0 | U.S. occupational data includes worker skills, knowledge, technology examples and occupation ratings. Most content is CC BY 4.0 with exceptions. | Potential independent source for occupation demand and technology coverage. Evaluating a joint catalog would require a versioned, reviewed ESCO crosswalk with unresolved mappings retained and measured. [Database and license](https://www.onetcenter.org/database.html) |
| SkillNER | spaCy-based skill extractor with MIT-licensed software and a separate skills inventory drawn from EMSI. The software license does not establish the data’s redistribution terms. | Potential span-only comparator. Its inventory identifiers need reviewed ESCO mappings for entity-link evaluation. [Repository](https://github.com/AnasAito/SkillNER) · [Inventory provenance](https://github.com/AnasAito/SkillNER/discussions/43) |
| SkillSpan | Expert annotations for hard and soft skill spans in English job postings. The authors compare token-classification models on their corpus. | Useful extraction baseline or annotation guide. CV evidence, negation, and ESCO identity still need their own labels. No local extraction score for these models. [NAACL paper](https://aclanthology.org/2022.naacl-main.366/) |

Weight-file sizes are download sizes. Inference memory is measured separately. The BGE and Qwen checkpoints and PyTorch runtime were absent from this environment. The observed MiniLM transfer speed and the multi-gigabyte downloads put full-catalog CPU experiments for those checkpoints outside this run. Their optional harness code is unverified against real weights. Publisher scores on generic retrieval tasks do not measure skill equivalence or CV extraction.

## Experiment protocol

The fixture supplies 32 authored query labels, including 24 with a relevant concept and eight requiring abstention. The benchmark uses the full deduplicated English ESCO catalog. Queries receive NFKC normalization and whitespace trimming. Fresh indexing uses identical preferred labels, aliases and descriptions for each encoder. A 64-token cap is the default, consistent with the repository’s existing setting. The archived-index experiment uses the historical 256-token MiniLM limit and supplies the same catalog vectors to both query encoders. Scores are cosine similarities between normalized vectors, with URI order breaking score ties. Reranking, when enabled, scores only the top 20 retrieved texts. The harness reports the same candidate run before and after reranking.

Precision@1, precision@5, recall@5 and MRR@5 average over answerable queries. Precision divides by the requested cutoff, even for a short list. The paraphrase slice covers five queries. The eight abstention cases are tallied separately because a ranker alone always emits a top result. Some abstention labels are valid skills outside the benchmark’s ESCO mapping policy. A score is an uncalibrated ranking signal. Use this small fixture as a regression test, since it contains deliberately selected examples and limited concept diversity.

For an independent effectiveness study, collect consented and de-identified CV excerpts with English and any other supported languages evaluated separately. Have two reviewers label skill spans, negation or intent, concept equivalence, related-but-distinct concepts, and unresolved text. Resolve disagreements before model evaluation. Split by CV and competency family, use development data for thresholds, then report locked held-out scores and bootstrap intervals clustered by CV. Compare the lexical resolver, dense retrieval, a lexical-first candidate cascade, and fixed-shortlist rerankers on the same vocabulary. Report unknown false-accept rate at the chosen confidence policy, alongside answerable coverage and accuracy. In extraction, score both strict span and canonical ID F1. Use the reviewed graph and resource fixture independently to test whether matching changes improve path quality.

## Measured comparison on the archived catalog index

| Method | P@1 on 24 positives | P@5 | R@5 | MRR@5 | Paraphrase top 1 | Returned on 8 abstentions |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Original lexical resolver | 0.7083 | 0.1417 | 0.7083 | 0.7083 | 0/5 | 3/8 |
| Upgraded lexical resolver | 0.7917 | 0.1583 | 0.7917 | 0.7917 | 0/5 | 0/8 |
| Pinned MiniLM FP32 query encoder | 0.9167 | 0.2000 | 1.0000 | 0.9514 | 4/5 | 8/8 |
| Pinned MiniLM INT8 query encoder | 0.9167 | 0.2000 | 1.0000 | 0.9514 | 4/5 | 8/8 |

The lexical resolver emits at most one accepted concept. Its @5 metrics are calculated from that result and use the same definitions as the dense retrieval rows. The MiniLM comparisons hold the document vectors constant and vary the query encoder. The legacy artifact is checksummed and re-encoding 28 evenly spaced concepts from sorted URIs gave minimum paired cosine 0.99999994 for FP32 and 0.99018 for INT8. The probes measure numerical alignment on a sample, with limited evidence about the historical build of the full matrix.

| Query encoder | Warm p50 | Warm p95 | Serial queries/s | Batch queries/s | Peak RSS |
| --- | ---: | ---: | ---: | ---: | ---: |
| FP32 | 9.40 ms | 12.73 ms | 107.2 | 105.5 | 274.2 MiB |
| INT8 | 9.49 ms | 12.56 ms | 104.5 | 94.8 | 213.1 MiB |

Both variants returned identical predictions and scores across two sequential passes within each run. Warm timings include tokenization, encoding, catalog scoring and sorting. Peak RSS covers the Python process, including model load and artifact preparation. The shared machine had another indexing job active, so the small latency differences do not establish a speed advantage. The weight files and process RSS were smaller for INT8. [FP32 result](minilm-fp32-legacy-index.json) · [INT8 result](minilm-int8-legacy-index.json) · [Lexical comparison](skill_ablation.json)

Both neural variants improved shortlist recall on this fixture and returned a candidate for every abstention. At the repository’s configured 0.82 similarity threshold, neither archived-index run would have accepted a single query. The experiment supports a candidate retrieval hypothesis for paraphrases. It provides no calibrated acceptance policy, and the default serving path uses deterministic lexical decisions.

## Sensitivity to freshly encoded catalog vectors

Both variants re-encoded a fixed pool of 107 concepts, the sorted union of each archived-index run’s top five results per query and all labeled concepts. FP32 had 22/24 correct at rank one and MRR@5 of 0.9514. INT8 had 21/24 and MRR@5 of 0.9236. The INT8 run ranked the broader concept “style sheet languages” ahead of CSS for “Cascading Style Sheets.” Both variants had recall@5 of 1.0000 and the same rank-one count of four out of five on paraphrases. Every abstention still received a candidate. The pool includes all labeled concepts by construction and measures sensitivity to changing how documents are encoded. Its results apply to the fixed shortlist. [FP32 fresh shortlist](minilm-fp32-fresh-shortlist.json) · [INT8 fresh shortlist](minilm-int8-fresh-shortlist.json)

The first full catalog rebuild with dynamic padding encountered an ONNX Runtime allocation failure. Fixed-shape indexing reached 6,400 of 13,939 INT8 documents at 208 MiB peak RSS before interruption so final integration tests could run. Full fresh-index timing and quality remain unmeasured. Shortlist index preparation took 12.7 seconds for FP32 and 12.0 seconds for INT8 on this host.

## Reproduction

Run the benchmark from `ai/` in a Python environment with the AI package and its ONNX runtime dependencies. Download `tokenizer.json` and the desired ONNX file from the pinned MiniLM revision, then place them in the same local directory. The command validates SHA-256 digests and rebuilds a fresh catalog index in memory. Its stdout is JSON, with stage timing on stderr. The run environment was Python 3.13.7, NumPy 2.5.4, ONNX Runtime 1.31.0, and Tokenizers 0.23.3.

```powershell
$env:OPENBLAS_NUM_THREADS = '1'
$env:TOKENIZERS_PARALLELISM = 'false'
python scripts/benchmark_pretrained.py --model minilm-int8 --minilm-dir <local-model-directory> --threads 2 --batch-size 16 --max-tokens 64
python scripts/benchmark_pretrained.py --model minilm-fp32 --minilm-dir <local-model-directory> --threads 2 --batch-size 16 --max-tokens 64
```

To reproduce the archived-index query-encoder comparison, append `--legacy-minilm-index data/processed/skills_embeddings.npz --max-tokens 256` to each command, replacing the 64-token argument. The JSON includes the exact fixture, archive and catalog checksums, raw predictions, paired-document probe and process measurements.

To reproduce the fresh shortlist experiment, run each variant without the legacy-index switch and add `--max-tokens 256 --batch-size 8 --shortlist-from reports/engineering-upgrade/minilm-int8-legacy-index.json --shortlist-from reports/engineering-upgrade/minilm-fp32-legacy-index.json`. The harness checks that the shortlist reports used the same fixture and catalog.

BGE and Qwen experiments use an isolated CPU research environment with PyTorch and Sentence Transformers 5.4 or later for the pinned Qwen reranker. Provision the model snapshots explicitly into a Hugging Face cache using the full revisions in the script, then record the complete dependency freeze with each run. The harness loads files locally and disables remote model code. Repeat a retrieval run with `--reranker bge` and `--reranker qwen3` while keeping the encoder and catalog constant.

```powershell
python scripts/benchmark_pretrained.py --model bge-m3 --hf-cache <local-hf-cache>
python scripts/benchmark_pretrained.py --model qwen3-embedding --hf-cache <local-hf-cache>
python scripts/benchmark_pretrained.py --model minilm-int8 --minilm-dir <local-model-directory> --hf-cache <local-hf-cache> --reranker bge
```
