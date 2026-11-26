# PathGraph AI handoff

## 26 November 2026 · Phase 1 baseline

Start with the [verified baseline](../reports/phase-1-baseline/run-20261126-windows/BASELINE_REPORT.md) and [Phase 2 handoff](../reports/phase-1-baseline/run-20261126-windows/HANDOFF.md).

Freeze an independently judged study-now benchmark before ranking changes. The existing five personas and occupation replay are regression evidence. Scope a source-reviewed prerequisite pilot, then verify eligibility and curriculum coverage separately from ranking. Track the request-limit contract defect, independent CV evaluation and deployment verification in the [gap register](../reports/phase-1-baseline/run-20261126-windows/GAP_REGISTER.md).


## 26 November 2026 · Phase 2 foundations

The [Phase 2 report](../reports/phase-2-foundations/run-20261126-windows/PHASE_2_REPORT.md) records the verified replay, frozen study-now annotation package, external overlap view and source-reviewed prerequisite candidate ledger. The original serving ranker and graph are the baselines. Independent career and prerequisite review is pending.

Use the [next phase handoff](../reports/phase-2-foundations/run-20261126-windows/HANDOFF.md) to assign reviewers and a test custodian, collect a fresh grouped panel, adjudicate candidate scope and freeze accepted judgments. Keep the separate API request-limit defect outside that evaluation.

## 26 November 2026 · Phase 3 review preparation

The [Phase 3 package](../reports/phase-3-review-preparation/run-20261126-windows/PHASE_3_REPORT.md) verifies the frozen Phase 2 material and supplies fresh-case collection, independent judgment validation and prerequisite review forms. The [evaluation gate](../reports/phase-3-review-preparation/run-20261126-windows/EVALUATION_READINESS.md) remains pending.

Use the [human review handoff](../reports/phase-3-review-preparation/run-20261126-windows/HANDOFF.md) to confirm a custodian, assign qualified reviewers, calibrate, and collect and adjudicate fresh cases under separate split custody.

## 26 November 2026 · API skill-claim limit

`PATHGRAPH_AI_MAX_SKILLS_PER_REQUEST` configures `settings.max_skills_per_request` and defaults to 50. The setting previously had no consumer. FastAPI validated each `LearnerSkill` and then both public recommendation routes proceeded to resolve and plan any list length. The shared HTTP route now counts all entries in `learner.skills` after schema parsing and before normalization, lexical resolution, deduplication, filtering or planning. Duplicate and unresolved entries count individually. Invalid items still receive their existing indexed field errors. The modular extraction, gap, sequencing and resource endpoints use different schemas and retain their existing rules.

`POST /v1/recommendations` and `POST /v1/recommendation-plan` return HTTP 422 with `VALIDATION_ERROR` on `learner.skills` when the list exceeds the configured maximum. The issue gives the allowed count. The check runs after JSON and model parsing, so it bounds recommendation processing. The existing error schema accommodates the new field issue. The README documents the deployment setting. [Shared route](../src/pathgraph_ai/api/routes/recommendations.py) · [Regression cases](../tests/integration/test_service_endpoints.py) · [API usage](../README.md)

From `ai/`:

```powershell
.venv/Scripts/python.exe -B -m pytest tests/integration/test_service_endpoints.py -q -p no:cacheprovider -k recommendation_claim_limit
.venv/Scripts/python.exe -B -m pytest tests/unit/test_contract.py tests/unit/test_data_paths.py tests/integration/test_service_endpoints.py tests/integration/test_source_backed_curriculum.py -q -p no:cacheprovider
```

Before the fix the focused run produced five expected failures and two passes. Both routes accepted 51 valid distinct claims with the default maximum of 50. After the fix the combined run passed 68 tests. A separate FastAPI TestClient probe in fresh processes accepted 49 and 50 claims and rejected 51 and 200 on both routes under defaults. With `PATHGRAPH_AI_MAX_SKILLS_PER_REQUEST=3`, both accepted two and three and rejected four and 200. Regression tests confirmed the planner is never called for over-limit input. No ranking experiments were run. The [independent evaluation gate](../reports/phase-3-review-preparation/run-20261126-windows/EVALUATION_READINESS.md) remains pending.

## 26 November 2026 · Mission continuation

Use the [R0–R8 mission ledger](../reports/mission-control/LEDGER.md) for the current implementation, validation, serving status and reproduction commands. The active branch is `feat/ai-final-review` at `df7a7e70cc2d0eff03e5b12ddd631af6b8d76097` with preserved uncommitted work. This continuation added graph input integrity checks and API regression coverage for changing and reverting the target and learner evidence. The full suite passed 543 tests before the final API regression was added. The subsequent contract and integration run passed 69 tests including that case. Native FastAPI and Gradio smoke passed. The 96-occupation default sweep preserved all 2,226 computed essential gaps and checked five hard-prerequisite occurrences with zero violations. Ordered curriculum and study-now IDs, blockers and graph inputs match the prior sweep. The exposed extraction reports reproduced the Phase 1 metrics exactly.

The user confirmed that no custodian or reviewers are appointed. The prospective test has zero cases, and independent study-now and prerequisite decisions are still absent. Keep the ranking gate closed and the six new pilot pairs outside serving. On appointment, the custodian should set up the private intake and exposure registers in the [review handoff](../reports/phase-3-review-preparation/run-20261126-windows/HANDOFF.md) and use the [ingestion commands](../reports/phase-3-review-preparation/run-20261126-windows/JUDGMENT_INGESTION.md) for real submissions. The Docker Desktop Linux named pipe was unavailable. Once the engine is running, execute the existing [Docker build and HTTP smoke commands](../ci.workflow.yml) from the repository root.
