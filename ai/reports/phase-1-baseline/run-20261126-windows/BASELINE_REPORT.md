# PathGraph AI Phase 1 baseline

**Verdict.** The current Windows checkout supports a reproducible local demonstration. Independent study-now quality and pilot readiness remain unestablished. Default serving returns full computed essential curricula on the exercised workloads. The evidence for prerequisite safety covers only a small published graph, and the ranking panels are exposed.

The actual repository is `D:/Center/Github_Profile/PathGraph`, branch `feat/ai-final-review`, HEAD `df7a7e70cc2d0eff03e5b12ddd631af6b8d76097`. The baseline is the working tree at capture. It contained 152 status entries, with 361 files checksummed across source, config, datasets, labels, artifacts and visible dirty files. A credential-related configuration path is redacted. No source, settings, ground truth or historical report was edited. The canonical AI docs handoff was absent and is now a pointer to this audit. The other five context files listed in the project instructions were also absent under ai/docs. Available research, validation and implementation records supplied the context. [Manifest](manifest.json) · [Integrity verification](raw/integrity-check.json)

## Current measurements

| Check | Result |
| --- | --- |
| Unit, graph, integration and Gradio suites | **509 passed** in 93.84 s reported by pytest. Dependency consistency check passed. [Pytest log](raw/pytest.log) · [Dependency check](raw/pip-check.log) |
| Native localhost | FastAPI health, extraction, curriculum and next steps passed. Gradio started, exposed the five workspaces and registered handlers. The test suite separately exercised Gradio behavior. [Smoke log](raw/native-smoke.log) |
| Five-persona curriculum, default | P@5 **0.2800**, nDCG@5 **0.2581**, MAP **0.2736**. All **22/22** authored missing-essential IDs, no violations in **one** active graph occurrence, 160 total scheduled items. The 8.82 mean bloat ratio uses a selected authored denominator. [Curriculum report](raw/serving/recommendation_quality_report.json) |
| Five-persona ready-now, default | P@5 **0.2800**, nDCG@5 **0.2581**, **2/5** zero hits. Computed ESCO coverage **145/145**. The equal headline values do not make the curriculum-prefix and immediate ranking benchmarks interchangeable. [FastAPI replay](raw/ranking-regression.json) |
| Full cold-start sweep, default API | **2,226/2,226** computed essential gaps covered across **96** occupations. **0/5** sequence violations in curricula, testing both strict edges. The five blocked steps stayed out of ready results. The 480 returned ready options contained zero incoming strict edges in this specific cold-start workload. [Coverage probe](raw/api-split-probe-corrected.json) |
| Graph control and inferred stress | Overlay-off development control checked **0** edges. Default development checked **4** occurrences and exposed replay checked **5**, with no violations. Inferred stress exercised **91** occurrences over five profiles, with zero ordering violations. The mode admits **125** total hard edges; the test evaluates algorithm behavior under added constraints. [No-overlay control](raw/graph-control.json) · [Inferred stress](raw/graph-inferred-stress.json) |
| Legacy and cap comparison | Legacy curriculum P@5 / nDCG@5 **0.2000 / 0.2000**, coverage mean **0.9333**, **0/79** violations. Legacy changes graph and cap jointly. The existing engineering harness isolates the cap within its inferred or reviewed seed-only graph arms. Removing the 50-step cap restores complete computed essential coverage in both arms. Step sequence hashes agree across two hash seeds for all four arms. [Legacy replay](raw/legacy/recommendation_quality_report.json) · [Engineering path replay](raw/engineering-path.json) |
| Local timing | Default five-persona ASGI p50/p95 **10.68/20.30 ms** over **60** measured requests, after one warmup per case. Progression **12.16/20.41 ms**, hybrid **12.41/18.73 ms** on the same workload. All tested variants had stable ranked IDs across repeats. These short local samples do not establish a speed advantage or production SLO. [Timing details](raw/ranking-regression.json) |
| Resource coverage | **157/2,513** curriculum items and **38/480** ready options mapped to the **24**-entry catalogue. Resource editorial quality, availability and learning impact were outside this check. [Coverage probe](raw/api-split-probe-corrected.json) |
| Request limit | Observed HTTP 200 with 51 valid distinct claims and default configured max 50. An initial malformed request omitted the required label and returned 422. The corrected request isolates the count behavior. [Initial](raw/api-split-probe.json) · [Corrected](raw/api-split-probe-corrected.json) |

## Ranking comparison

Within each column, all policies use the same cases, current graph and eligible curriculum. Cells show P@5 / binary nDCG@5.

| Policy | Authored regression (5) | Synthetic development (36) | Exposed occupation replay (24) |
| --- | ---: | ---: | ---: |
| Default serving | 0.2800 / 0.2581 | 0.2278 / 0.4184 | 0.1500 / 0.3593 |
| Alphabetical | 0.2400 / 0.2511 | 0.2278 / 0.3855 | 0.1750 / 0.3317 |
| Gap-only | 0.4000 / 0.4419 | 0.1944 / 0.3007 | 0.1083 / 0.2413 |
| Progression | 0.3200 / 0.3552 | 0.4500 / 0.6432 | 0.4083 / 0.5657 |
| Hybrid RRF | 0.2000 / 0.2323 | 0.4444 / 0.6524 | 0.3083 / 0.4342 |

The exposed replay progression gain over default was 0.2064 nDCG, with a paired 95% interval **[-0.0699, 0.5214]**. The hybrid-versus-progression interval was **[-0.2949, 0.0360]**. The synthetic case construction shares the catalogue and gap conventions with serving. The panel cannot carry a promotion decision. The existing gate correctly reports that the authored regression is ineligible. [Development](raw/ranking-development.json) · [Exposed replay](raw/ranking-exposed-replay.json) · [Gate replay](raw/promotion-regression.json)

The default Data Scientist list began with statistics, speaking different languages and project management. It had three authored relevant options eligible out of four labels. The Cloud DevOps list began with JavaScript, cloud technologies and cloud data/storage management, with all three authored relevant options eligible. Both were zero-hit lists on these labels. These examples show why examining eligibility and ranking separately matters. [Per-case results](raw/ranking-regression.json)

## Extraction and linking

| External subset | Mapped spans | Exact precision / recall | Fuzzy precision / recall | Partial sentence ID F1 |
| --- | ---: | ---: | ---: | ---: |
| TECH validation | 124 | 0.8571 / 0.2419 | 0.8000 / 0.2581 | 0.4476 |
| HOUSE validation | 133 | 0.9615 / 0.1880 | 0.8750 / 0.2105 | 0.3548 |
| TECH test | 601 | 0.8865 / 0.2080 | 0.8466 / 0.2296 | 0.3636 |
| HOUSE test | 558 | 0.8630 / 0.1129 | 0.7788 / 0.1452 | 0.2351 |
| TECHWOLF test | Sentence only | — | — | 0.2134 |

The test crosswalk left **165** annotation rows unresolved. Fuzzy linked **15** TECH and **6** HOUSE NIL-only test spans, versus **11** and **4** with exact-only. The ZIP contains **nine** overlapping normalized annotated sentences across validation and test, all in TECH. Both partitions were historically replayed. The repository-authored regressions still returned **21/21** positive IDs across 14 excerpts and correctly linked **19/24** answerable title queries with no false link in eight abstention cases. The contrast reflects different populations and scoring, with independent CV accuracy still unavailable. [External validation](raw/external-validation.json) · [External test](raw/external-test.json) · [Internal regressions](raw/engineering-skills.json)

## Readiness and boundaries

- **Measured** Default core behavior, source and configuration identities, authored/synthetic regression scores, job-text linkage, structural graph checks, warm in-process timing and native smoke. The prerequisite graph has **two strict and four advisory edges**. Most possible teaching dependencies were outside measured coverage.
- **Historical** Prior research-bridge reports provide provenance and exposure history. Their ranking scores reproduced on the current arrays, but previous runs used different graphs or conditions in several comparisons. Historical measurements are linked separately in the [evaluation audit](EVALUATION_AUDIT.md).
- **Unavailable** Independent next-step judgments, independently annotated CV spans or outcome calibration, measured learner gains, verified resource pedagogy and explanation usefulness, hosted/production load, and container smoke. The Docker CLI could not connect to the local Linux engine named pipe. The live encoder/reranker experiments were not rerun. This checkout supplied archived vectors, with exact bytes identified in the manifest, rather than a fully pinned numerical rebuild setup. [Structured results](BASELINE_RESULTS.json) · [Docker log](raw/docker-server.log)
- **Phase 2 starting point** Freeze an independent ready-now annotation protocol and a narrow prerequisite pilot before changing the default ranker. Validate the configured request limit as a separate API contract issue. [Priority register](GAP_REGISTER.md) · [Handoff](HANDOFF.md)


