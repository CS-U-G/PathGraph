# recsys2019-evaluation

[Reference index](../INDEX.md) | [Transfer map](../TRANSFER_MAP.md)

**Purpose:** Reproducible recommenders, tuned baselines and holdout evaluation.

**Upstream:** [https://github.com/MaurizioFD/RecSys2019_DeepLearning_Evaluation](https://github.com/MaurizioFD/RecSys2019_DeepLearning_Evaluation).

**Snapshot:** supplied ZIP `RecSys2019_DeepLearning_Evaluation-master.zip`; reported GitHub archive commit `0fb6b7f5c396f8525316ed66cf9c9fdb03a5fa9b`. No upstream refresh performed. See [manifest](../manifest.json) for checksums and exact archive-to-Windows filename mapping.

## What is available

EvaluatorHoldout and EvaluatorNegativeItemSample distinguish evaluation regimes; parameter-search routines provide baseline tuning patterns. KNN, GraphBased and EASE_R contain useful baseline implementations.

## Start with these files

- [Base/Evaluation/Evaluator.py](../../../references/projects/recsys2019-evaluation/Base/Evaluation/Evaluator.py)
- [Base/Evaluation/metrics.py](../../../references/projects/recsys2019-evaluation/Base/Evaluation/metrics.py)
- [ParameterTuning/run_parameter_search.py](../../../references/projects/recsys2019-evaluation/ParameterTuning/run_parameter_search.py)
- [run_example_usage.py](../../../references/projects/recsys2019-evaluation/run_example_usage.py)

## Proposed PathGraph bridge

Compare evaluation definitions and split discipline first; isolate any baseline experiment. Collaborative user-item assumptions differ from career-directed prerequisite-constrained planning. Do not substitute their labels for existing PathGraph ground truth.

Targets:

- [ai/src/pathgraph_ai/benchmarks/runner.py](../../../../ai/src/pathgraph_ai/benchmarks/runner.py)
- [ai/src/pathgraph_ai/benchmarks/metrics.py](../../../../ai/src/pathgraph_ai/benchmarks/metrics.py)
- [ai/scripts/evaluate_next_steps.py](../../../../ai/scripts/evaluate_next_steps.py)

## Limitations found during inspection

The supplied requirements pin TensorFlow 1.13.1, NumPy 1.16.2 and other old libraries. Do not install these into PathGraph. This archive includes substantial data and bundled implementations with their own licenses.

## License and provenance

**Observed:** AGPL-3.0; bundled components vary. The root LICENSE is GNU Affero General Public License version 3. Bundled NeuRec includes GPL v3, CollaborativeVAE MIT, and MultiVAE/NeuMF Apache notices. Preserve component notices and assess compatibility before direct code transfer; public availability is not unrestricted reuse.

- [Conferences/IJCAI/NeuRec_github/LICENSE](../../../references/projects/recsys2019-evaluation/Conferences/IJCAI/NeuRec_github/LICENSE)
- [Conferences/KDD/CollaborativeVAE_github/LICENSE](../../../references/projects/recsys2019-evaluation/Conferences/KDD/CollaborativeVAE_github/LICENSE)
- [Conferences/WWW/MultiVAE_github/LICENSE](../../../references/projects/recsys2019-evaluation/Conferences/WWW/MultiVAE_github/LICENSE)
- [Conferences/WWW/NeuMF_github/LICENSE](../../../references/projects/recsys2019-evaluation/Conferences/WWW/NeuMF_github/LICENSE)
- [LICENSE](../../../references/projects/recsys2019-evaluation/LICENSE)

**Status:** inspected for discovery and potential adaptation; not integrated, executed or performance-validated. Read relevant source before transfer; record selected files, changes, attribution and tests with any future implementation.
