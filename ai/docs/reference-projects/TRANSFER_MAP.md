# Reference solution transfer map

[Reference index](INDEX.md) | [Research gaps](../research/RESEARCH_GAPS.md)

Every row is a proposed transfer candidate, not an implemented improvement. Existing code targets were checked on 2026-11-26. Preserve current functionality, uncommitted work and benchmark ground truth.

| PathGraph gap / investigation | Reference solution | Actual PathGraph targets | Adaptation and validation | Status |
|---|---|---|---|---|
| Retrieval benchmarking and consistent relevance metrics | [beir](notes/beir.md) | [runner.py](../../../ai/src/pathgraph_ai/benchmarks/runner.py); [metrics.py](../../../ai/src/pathgraph_ai/benchmarks/metrics.py); [hybrid_rank.py](../../../ai/src/pathgraph_ai/recommenders/hybrid_rank.py) | Define PathGraph queries, skill/resource documents and independent relevance judgments; adapt IDs and metric definitions before comparing systems. BEIR retrieval relevance does not establish prerequisite readiness. | Candidate; not integrated |
| Job-course-skill graph construction and uncertain KG modelling | [jobed](notes/jobed.md) | [build_dataset.py](../../../ai/src/pathgraph_ai/pipelines/build_dataset.py); [knowledge_graph.py](../../../ai/src/pathgraph_ai/domain/knowledge_graph.py); [resource_catalog.py](../../../ai/src/pathgraph_ai/recommenders/resource_catalog.py) | Map its entity types and uncertain relation scores to PathGraph IDs and explicit provenance; test on a separate graph. Candidate associations must not become hard prerequisites without validation. | Candidate; not integrated |
| Reproducible recommenders, tuned baselines and holdout evaluation | [recsys2019-evaluation](notes/recsys2019-evaluation.md) | [runner.py](../../../ai/src/pathgraph_ai/benchmarks/runner.py); [metrics.py](../../../ai/src/pathgraph_ai/benchmarks/metrics.py); [evaluate_next_steps.py](../../../ai/scripts/evaluate_next_steps.py) | Compare evaluation definitions and split discipline first; isolate any baseline experiment. Collaborative user-item assumptions differ from career-directed prerequisite-constrained planning. Do not substitute their labels for existing PathGraph ground truth. | Candidate; not integrated |
| Independent ESCO skill-linking evaluation data | [skill-extraction-benchmark](notes/skill-extraction-benchmark.md) | [evaluate_external_skills.py](../../../ai/scripts/evaluate_external_skills.py); [skill_extractor.py](../../../ai/src/pathgraph_ai/adapters/skill_extractor.py); [lexical_resolver.py](../../../ai/src/pathgraph_ai/adapters/lexical_resolver.py) | Build a version-aware mapping to PathGraph ESCO IDs, retain the original partitions and distinguish skill-span detection from skill linking. Audit prior usage before treating any supplied test partition as untouched. | Candidate; not integrated |

## Transfer record for future implementations

Record the selected project/commit and exact source files, observed license and attribution, PathGraph destination, behavior being adapted, dependency differences, evaluation split, validation commands and measured outcomes. Keep a failed or rejected adaptation documented so later agents do not repeat it.

Start with evaluation comparability (BEIR and RecSys), skill-linking data compatibility (skill benchmark), then graph construction patterns (JobEd). These priorities are engineering judgments from the inspected files, not measured performance rankings. Reference code is a starting point for review, not a guarantee of correctness or drop-in compatibility.
