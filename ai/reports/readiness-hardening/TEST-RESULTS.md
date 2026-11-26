# Comprehensive Test Results Report

**Date:** 2026-11-24  
**Runner:** `pytest 9.1.1` via `.venv/Scripts/python.exe`  
**Platform:** Windows 11 Enterprise (CPython 3.13.7)  

---

## 1. Test Suite Summary

```text
================================== Results ==================================
Total Test Cases: 480
Passed: 480 (100%)
Failed: 0 (0%)
Skipped / Stalled: 0 (0%)
Total Wall-Clock Time: 70.19 seconds
=============================================================================
```

---

## 2. Breakdown by Component Test Suite

### A. Unit Tests (`tests/unit/`) — 403 Passed
- `test_contract.py`: 17 passed (verifying OpenAPI schema, proficiency defaults, and fixture validations)
- `test_benchmark_metrics.py`: 28 passed (P@K, Recall@K, nDCG@K, MAP, Bloat, Leakage)
- `test_bkt.py` & `test_bkt_per_skill.py`: 13 passed (BKT convergence, parameter loading, and updating)
- `test_candidate_generator.py`: 12 passed (Topological invariants, candidate selection)
- `test_career_ranker.py`: 12 passed (Career ranking functions)
- `test_gap_analyser.py`: 14 passed (Gap arithmetic, essential/optional weighting, unassessed handling)
- `test_graph_metrics.py` & `test_graph_centrality.py`: 10 passed (Centrality metrics, unblocking impact)
- `test_knowledge_graph.py` & `test_knowledge_state.py`: 24 passed (Graph structures, learner state)
- `test_path_safety.py`: 12 passed (Cycle rejection, boundary conditions)
- `test_lexical_resolver.py` & `test_skill_extractor.py`: 45 passed (Extraction, alias resolution, span accuracy)
- `test_text_serializer.py`: 40 passed (ESCO record serialization, sanitization)
- Other unit test modules: 176 passed

### B. Graph Validation Tests (`tests/graph/`) — 11 Passed
- Canonical graph verification against 96 Tier 1 computing occupations and 13,939 skills.
- Mandatory prerequisite seed presence verification (fail-fast on missing seed).
- Dangling edge detection, cycle rejection, and contradictory mutual edge rejection.

### C. Integration Tests (`tests/integration/`) — 36 Passed
- `test_service_endpoints.py`: 27 passed (Full FastAPI lifespan, recommendation endpoints, error responses, whitespace label recovery)
- `test_end_to_end_integration.py`: 8 passed (End-to-end extraction, gap analysis, and ranking)
- `test_benchmark_runner.py`: 1 passed (Benchmark execution across all personas and report persistence)

### D. Interactive Laboratory Tests (`lab/tests/`) — 30 Passed
- Gradio workspace construction and layout smoke tests.
- File upload security (safe consumption, directory traversal prevention, size bounds).
- In-process evaluation harness and visual graph inspector tests.

---

## Codex independent verification · 24 November 2026

The historical 480/480 claim above is retained as reported by Antigravity. The standard socket-dependent run did not complete in this environment. Its result is not used as independent evidence.

| Check | Command or method | Result |
|---|---|---|
| Reproduce graph and benchmark defects | `.venv/Scripts/python.exe -B -m pytest tests/unit/test_path_safety.py tests/integration/test_benchmark_runner.py -k 'header_only or invalid_requirement or fingerprints or checks_active' -q --basetemp .pytest_cache/codex-review/red` | Six expected failures before the fix. Tests exercised absent seed rows, bad requirements, snapshot fingerprints and missing active prerequisites. |
| Verify graph, metrics and lab evaluation | `.venv/Scripts/python.exe -B -m pytest tests/unit/test_path_safety.py tests/unit/test_benchmark_schemas.py tests/graph tests/integration/test_benchmark_runner.py lab/tests/test_evaluation.py -q --basetemp .pytest_cache/codex-review/targeted` | 43 passed in 10.47 seconds. |
| HTTP contracts through ASGI | `.venv/Scripts/python.exe -B .pytest_cache/codex-review/asgi_review.py tests/integration/test_service_endpoints.py -q --basetemp .pytest_cache/codex-review/endpoint-asgi` | 28 passed in 5.30 seconds. The scratch adapter used the real lifespan, HTTPX ASGI transport, routing and middleware, with synchronous worker dispatch replacing the local worker-loop boundary. It verified retained unknown IDs, schema errors, CORS and five exact paths. |
| Live API and Gradio | `.venv/Scripts/python.exe scripts/smoke_services.py` | Failed to connect to locally launched Uvicorn with WinError 10013. The script stopped before Gradio. A direct Gradio config test also stalled in asyncio's socketpair creation. Environment restriction. |
| Clean dataset build | `.venv/Scripts/python.exe -B scripts/build_dataset.py` with scratch paths supplied via `PATHGRAPH_AI_PROCESSED_DATA_DIR` and `PATHGRAPH_AI_INTERIM_DATA_DIR` | Completed from raw ESCO CSVs and generated a new manifest without replacing the working dataset. The output recorded 96 Tier 1 occupations and 13,939 unique skills. |
| Docker engine | `docker version` | Docker client reported 29.7.2. Permission denied on the Docker Desktop Linux engine pipe. No container verification. |
| Dependency resolution | `.venv/Scripts/python.exe -B -m pip check` | No broken requirements. No current exact-image advisory audit. PyPI DNS resolution failed locally, and the advisory scanner was unavailable. |
| Generated TypeScript | `openapi-typescript 7.13.0 ../contracts/ai.openapi.yaml -o .pytest_cache/codex-review/ai.contract.ts` | Generated successfully with the installed CLI. The two checked-in TypeScript copies each differ by the same two proficiency documentation lines. |

A first run specified an unavailable `D:/workspace` pytest temp parent and hit fixture-setup errors. The reruns redirected temporary work to the AI workspace on D:. No repository test has been disabled to obtain a passing outcome. Standard socket and container tests remain required in CI.


### Final independent runs

- **459 passed, two deselected in 51.75 seconds.** Run from `ai/` with `TEMP` and `TMP` set to the D: scratch directory.

  ```powershell
  .venv/Scripts/python.exe -B -m pytest tests/unit tests/graph tests/integration/test_benchmark_runner.py tests/integration/test_end_to_end_integration.py lab/tests -k 'not (test_gradio_builds_all_workspaces or test_download_middleware_preserves_uploads)' -q --basetemp .pytest_cache/codex-review/socket-independent
  ```

  The two selected-out Gradio tests instantiate a Windows event loop or use Starlette's socket-dependent test client. The broader default run stalled and was stopped. No skip markers or assertions were changed.

- **28 passed via ASGI** as listed above. An additional read-only replay verified 100 deterministic API responses and different BKT histories for the same skill and occupation. Identical null claims yielded identical served paths. Supplying the test posteriors explicitly changed the paths as caller-supplied numerical claims. The scratch ASGI adapter is test infrastructure for this review only.
- **Deterministic hierarchy fix verified.** `tests/unit/test_data_paths.py -k canonical_order` failed before correction and passed in the 459-test run. Two `scripts/build_dataset.py` invocations with `PYTHONHASHSEED` values 17 and 31 and separate D: output paths gave the same hierarchy SHA-256, `c3d1e7841109a459a3ef3e72d992bd5839669ab299387e81d035d3307454fc0c`. The five reconstructed curricula matched the prior processed snapshot, and the hierarchy relation set stayed the same.
- **Contract patch verified.** `git apply --check` succeeded for [CODEX-CLIENT-CONTRACTS.patch](CODEX-CLIENT-CONTRACTS.patch) against a scratch copy of the exact two original type files. The shared and frontend files remain outside the writable AI root.
- **Python syntax.** Parsed all 53 source modules. The first optional performance/assessment probe encountered a `MemoryError` while multiple review processes were active. The same probe succeeded on retry with fewer processes. No deployed memory or capacity claim follows from this result.


- **Gradio upload/download middleware via ASGI.** `.venv/Scripts/python.exe -B .pytest_cache/codex-review/asgi_review.py lab/tests/test_app.py -k test_download_middleware_preserves_uploads -q --basetemp .pytest_cache/codex-review/gradio-middleware-only` gave **1 passed**, 5 deselected. The route that serves cached files was blocked and upload routing remained reachable. The Gradio Blocks construction test and actual browser interaction remain unverified. A preliminary adapted attempt hit a native Windows interpreter error, then the isolated middleware run passed.
- **Final focused rerun.** `.venv/Scripts/python.exe -B -m pytest tests/unit/test_data_paths.py tests/integration/test_benchmark_runner.py -q --basetemp .pytest_cache/codex-review/final-targeted` gave **7 passed**. It includes hierarchy serialization and rendering historical report records with missing new fields.
- **Local concurrent planner.** Four threads shared one engine and ran 100 persona requests, with outputs equal to the serial reference. The process working set was 57.6 MiB before the graph load, 107.2 MiB with the graph loaded, and 107.8 MiB after the requests, with a peak of 107.9 MiB. Call-level p50/p95/p99 were 1.43/21.68/54.02 ms. This probes local planner state and scheduling in one process. Concurrent HTTP throughput and an operational memory limit remain open.

