# PathGraph AI readiness hardening

**23 November 2026** · `feat/ai-final-review` · starting HEAD `df7a7e70cc2d0eff03e5b12ddd631af6b8d76097`

**Production verdict: gates unmet.** The serving planner and benchmark now agree. Unscored mentions stay unknown, the service requires its prerequisite seed, and pilot resource coverage rose from **1/160 to 14/160** scheduled steps. No reviewed strict prerequisites were admitted under the default policy. Assessment-based personalisation, an integrated learner client, independent validation and deployment verification remain open.

## Changes and baseline

| Area | Starting behaviour | Verified change |
|---|---|---|
| Benchmark | Standalone runner included inferred edges and stopped at 50 steps. Lab evaluation used reviewed edges and a 50-step cap. | API, lab evaluation and CLI serving mode use the uncapped planner. CLI retains the original settings under `legacy_experiment` and supports explicit ordering comparisons. Reports record the effective graph policy, settings and resource counts. |
| Proficiency | Omitted or null input became 0.5, including CV mentions. | Omitted and null are unknown. A recognised but unassessed skill stays eligible for a learning step. Supplied levels and conservative duplicate handling are preserved. Step reasons identify unknown or self-reported proficiency. |
| Unresolved input | An unknown ID with a whitespace-only label disappeared from diagnostics. | The API and engine preserve the ID when the trimmed label is empty. |
| Prerequisite data | A missing seed could produce an unconstrained graph. | Graph loading fails on a missing seed. The lab reports a targeted error and `/health` exposes the count and policy of admitted edges. |
| Lab | Smoke assertions depended on old tab names. Empty plans gave little direction. | Smoke checks stable tab IDs and registered handlers. The lab explains unknown proficiency and distinguishes missing requirements, met targets and gaps excluded from the plan. |
| Resources | Five resources were keyed to canonical skills. | Nine links were added to the same API and lab catalogue. Catalogue entries were checked for canonical IDs and HTTPS URLs. The comparison reports coverage per persona. |

The FastAPI schema and `ai/scripts/generate_contract_yaml.py` now specify unknown proficiency. The checked-in `contracts/ai.openapi.yaml` sits outside the writable `ai/` scope and still advertises 0.5. Clients that previously materialised that default must send `null` or omit the field when they lack a score. Existing explicit `0.5` values remain valid. [Verified two-line OpenAPI patch](openapi-proficiency.patch)

### Files edited in this pass

| Component | Paths relative to `ai/` |
|---|---|
| Serving | `src/pathgraph_ai/api/{schemas.py,service.py,routes/health.py,routes/recommendations.py}` |
| Graph and planner | `src/pathgraph_ai/{domain/competency_graph.py,settings.py,recommenders/path_engine.py,explain/reasoning.py}` |
| Benchmarks and catalogue | `src/pathgraph_ai/{benchmarks/runner.py,benchmarks/schemas.py,recommenders/resource_catalog.py}`, `run_benchmarks.py` |
| Lab | `lab/{app.py,evaluation.py,pipeline.py,README.md,tests/test_pipeline.py}` |
| Scripts and documentation | `scripts/{generate_docs.py,generate_contract_yaml.py,smoke_services.py}`, `README.md` |
| Regression tests | `tests/{unit/test_contract.py,unit/test_path_safety.py,graph/test_graph_validation.py,integration/test_benchmark_runner.py,integration/test_service_endpoints.py}` |

## Benchmark comparison

The five personas and their labels are repository-authored. The earlier serving-aligned audit and this run produced the same P@5, recall@5, nDCG@5 and MAP. The standalone legacy configuration also reproduced its before-change scores. Its different graph and cap make it unsuitable as a like-for-like estimate of ranking improvement.

| Configuration | P@5 | Recall@5 | nDCG@5 | MAP | Essential coverage | Mean path length |
|---|---:|---:|---:|---:|---:|---:|
| Serving, gap-first | 0.2800 | 0.2671 | 0.2581 | 0.2736 | 100% | 32.0 |
| Same graph and budgets, unlock-first | 0.2800 | 0.2671 | 0.2581 | 0.2736 | 100% | 32.0 |
| Same graph and budgets, versatility-first | 0.2800 | 0.2671 | 0.2581 | 0.2709 | 100% | 32.0 |
| Legacy experiment, inferred edges and 50-step cap | 0.2000 | 0.1886 | 0.2000 | 0.2416 | 93.33% | 35.2 |

Serving had 0 ordering violations across 5 authored pairs with both skills scheduled. The active graph supplied zero prerequisite checks. The legacy experiment had 48 scheduled steps with active prerequisites and zero unsatisfied prerequisite flags. Authentic ordering coverage still requires reviewed dependency data. The data scientist and cloud DevOps personas both had zero relevant skills in the first five steps. The alternative orderings supplied no evidence for changing the serving default.

| Role | Catalogue matches before | Catalogue matches after | Scheduled steps |
|---|---:|---:|---:|
| Software developer | 0 | 2 | 25 |
| Software tester | 0 | 4 | 11 |
| Data scientist | 0 | 1 | 63 |
| Cloud DevOps engineer | 1 | 4 | 25 |
| ICT security technician | 0 | 3 | 36 |
| **Total** | **1** | **14** | **160** |

The comparison measures exact canonical catalogue matches. Publisher pages were inspected for their subject matter. Independent suitability ratings, accessibility testing and coverage by proficiency level are pending. The evidence also records input SHA-256 hashes, raw per-role metrics and single warm in-process timings. Those timings are insufficient for a latency comparison or a service-level claim. The authored personas do not support population confidence intervals. [Benchmark evidence](benchmark-comparison.json)

## Verification and reproducibility

- **451 passed, 2 deselected** in the socket-independent run. The HTTP integration module was excluded from that run. The two deselected lab tests initialise a Windows asyncio loop through Starlette or Gradio.
- **Nine in-process ASGI checks passed** with FastAPI worker-thread dispatch replaced by inline dispatch for the check. They exercised health, all five persona plans, whitespace diagnostic preservation, structured validation errors and resource lookup. Gradio tab IDs and handlers were checked in process with inactive lock and event stubs.
- **Localhost smoke blocked.** The standalone service smoke timed out on WinError 10013. Starlette and Gradio stalled in Python’s Windows socket-pair creation. The standard HTTP suite, browser operation and concurrency remain unverified.
- **Container blocked.** Docker Desktop denied access to its Linux engine pipe. Image build, hosted startup, deployed security, resource budgets and load behaviour were not verified.
- **Environment.** Windows, Python 3.13.7, FastAPI 0.158.2, Starlette 1.9.0, Gradio 6.31.0, pytest 9.1.1, Pydantic 2.13.5, NetworkX 3.7. The local Git ref and the local origin-tracking ref matched the starting HEAD. A full worktree status was blocked because Git could not change into the parent repository. No commit was created.

PowerShell from `ai/`:

```powershell
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:HF_HUB_OFFLINE = '1'
$env:GRADIO_ANALYTICS_ENABLED = 'False'
$python = '.\.venv\Scripts\python.exe'
& $python -m pytest tests lab/tests --ignore=tests/integration/test_service_endpoints.py -k 'not test_download_middleware_preserves_uploads and not test_gradio_builds_all_workspaces' -q -p no:cacheprovider
& $python run_benchmarks.py --output-dir "$env:TEMP\pathgraph-serving"
& $python run_benchmarks.py --strategy unlock_first --output-dir "$env:TEMP\pathgraph-unlock-first"
& $python run_benchmarks.py --strategy versatility_first --output-dir "$env:TEMP\pathgraph-versatility-first"
& $python run_benchmarks.py --mode legacy_experiment --output-dir "$env:TEMP\pathgraph-legacy"
```

On a host that allows loopback, run `python -m pytest tests lab/tests -q` followed by `python scripts/smoke_services.py`. From the repository root, build with `docker build -f ai/Dockerfile -t pathgraph-ai .` and start with `docker run --rm -p 127.0.0.1:10000:10000 pathgraph-ai`. In a second shell, check `Invoke-RestMethod http://127.0.0.1:10000/health` and submit a recommendation through port 10000.

## Updated scores

| Audit dimension | Before | Now | Basis |
|---|---:|---:|---|
| Architecture and completeness | 6 | 6 | Shared planner defaults. Conventional learner integration remains open. |
| Data quality and provenance | 7 | 7 | Input hashes recorded. Taxonomy and prerequisite source data retain their previous coverage. |
| Extraction and matching | 6 | 6 | Existing offline extraction checks pass. No independent CV corpus. |
| Learner modelling | 3 | 3 | Recognition is distinct from proficiency. Served assessment history and BKT integration are pending. |
| Gap analysis | 6 | 7 | Regression tests demonstrate that unknown levels cannot satisfy an optional target or skip a prerequisite. |
| Prerequisite graph and ordering | 4 | 4 | Missing inputs fail explicitly. Reviewed coverage is still zero. |
| Path generation and ranking | 5 | 5 | Measured variants show no top-five gain. |
| Learning resources | 2 | 3 | Exact catalogue matches rose to 14/160 on the five pilot plans. |
| Scientific evaluation | 4 | 5 | Configurations, inputs and matched comparisons are reproducible within the authored benchmark. Independent data remain pending. |
| Robustness | 6 | 7 | Graph startup and unknown-ID handling have explicit regression coverage. |
| Performance | 6 | 6 | No comparable cold-start, memory or concurrent workload measurements. |
| Code, tests and reproducibility | 7 | 7 | Expanded coverage and recorded settings. Full HTTP and static contract synchronisation remain pending. |
| Security, privacy and dependencies | 5 | 5 | Deployed access controls, retention policy and exact image dependencies remain unverified. |
| Deployment and observability | 5 | 5 | Health reports admitted prerequisites. Container and hosted verification remain blocked. |
| Usability and explanations | 6 | 6 | Lab wording and empty states improved. User comprehension and accessibility remain untested. |

Using the original audit's groupings and rounding, research prototype **6/10**, team demonstration **6/10** and production engineering **5/10 provisional**. The score is an engineering judgement. All mandatory release gates remain unmet or blocked. [Machine-readable gate matrix](readiness-matrix.json)

## Remaining work in priority order

1. Sync the backend OpenAPI file and validate one authenticated learner journey from the conventional frontend to the AI service. Verify empty-plan, unknown-input and unavailable-service flows with the real client.
2. Build an approved assessment-item-to-ESCO mapping and an authenticated evidence path. Replay opposite histories through BKT and the served planner. Evaluate held-out correctness predictions and calibration by learner and skill family before relying on the estimates.
3. Review the existing prerequisite candidates for the pilot roles. Capture sources, reviewer decisions and disagreements. Publish per-role denominators and validate nontrivial prerequisite chains with reproducible fixtures.
4. Collect consented, blinded CV annotations and next-step rankings. Freeze datasets with hashes, split by learner and concept family, record reviewer agreement and compare extraction, ranking and gaps against simple baselines before changing serving defaults.
5. Expand learning resources with difficulty, language and effort where the publisher documents them. Record review status and per-role coverage. Validate resources and observed learner comprehension on actual pilot paths.
6. Complete a clean container build, load test and staged deployment. Verify ingress and access controls, CV retention, dependencies, cold-start memory, latency, failure rates and readiness against an agreed workload.
7. Evaluate candidate external datasets only after provenance, licences, canonical ID mappings and disjoint evaluation are in place. Use locked comparisons to justify feature selection, embedding changes or task-trained rankers.
