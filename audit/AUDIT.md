# PathGraph implementation audit — 4 November 2026

## Executive summary

**The current checkout is a working AI prototype, not a production-ready integrated application.** No Critical exploit was confirmed. Five High findings affect availability, curriculum correctness, startup integrity, and deployability. Passing component tests do not establish safe system behavior: all **386 existing tests passed**, while bounded audit probes reproduced malformed-input 500s, arbitrary skill acceptance, missing prerequisites, silent essential-skill omissions, incorrect lexical resolution, and retained graph objects.

The strongest systemic concern is divergence between the public workflows and their validation. `/v1/recommendations` uses `PathEngine`; `/api/v1/learning-path/generate` uses a separate subset-only generator. The former silently truncates curricula; the latter omits prerequisite closure and accepts unknown skills. Data preparation, runtime startup, benchmark validation, and the shared contracts do not enforce one common set of invariants.

Authentication, password hashing, token issuance, sessions, user authorization, and database access are **not implemented in this checkout**. The .NET API serves the template weather endpoint; frontend, Compose, Docker, and CI files are placeholders. There is therefore no evidence of an implemented password/token vulnerability, IDOR, SQL injection, or database transaction vulnerability in a live API. The AI service accepts anonymous requests; exposure to untrusted networks would require a gateway or service authentication and abuse controls. No deployed gateway or network policy was available for inspection.

## Scope, evidence, and limits

- Reviewed the application source, graph and dataset pipeline, learner models, recommendation engines, scoring and benchmark code, contracts, scripts, tests, dependency declarations, and tracked deployment scaffolding. Office project documentation was not used as evidence of implemented behavior.
- Audited the **working tree**, including pre-existing user modifications. Application source files were not edited. Audit deliverables were added under `audit/`. The baseline integration suite invokes benchmark reporting and can refresh the existing `ai/reports/benchmarks/recommendation_quality_report.json` and `.md`; those reports were already modified before the audit, and their pre-run contents were not snapshotted. A Git commit is not a sufficient reproduction identifier because the checkout was already dirty.
- Baseline: `ai/.venv/Scripts/python.exe -m pytest ai/tests -q -p no:cacheprovider` → **386 passed in 16.08s**. The system Python lacked pytest; verification used the existing project virtual environment.
- `reproduce.py` and `evidence.json` contain bounded local reproductions. They use in-process HTTP clients, synthetic graphs, and existing local ESCO data, not a deployed target. They deliberately demonstrate defects and are not passing regression assertions.
- `suggested-fixes.patch` is a reviewable patch against this working tree; **it is not applied**. `build_patch.py` regenerates it. `verify_patch.py` tests it in a temporary source copy; see `patch-verification.txt` for exact results and skips. Regression assertions are in `test_suggested_fixes.py`.
- Final isolated patch verification: **387 passed in 19.76s, no skips**. This includes the selected existing unit/graph/HTTP tests and ten new regression cases; it excludes the report-producing end-to-end and benchmark integration workflows. `git apply --check audit/suggested-fixes.patch` succeeded. The new regression file opts out unless invoked through the isolated verifier, because the application fixes remain unapplied.
- `dependencies.json` records an online OSV inventory scan of 47 installed public Python packages. `pip check` reported no broken requirements. Advisory identifiers may alias the same vulnerability; do not count all returned identifiers as independent vulnerabilities.
- There was no production access, load test, container image, database, real repository adapter, production secret store, or authenticated cross-service integration to test. .NET restore/build, npm install/build, cloud permissions, branch protection, and deployed TLS were not verified. No claim of complete exploit coverage is made.
- File locations below refer to pre-patch source lines. Empty files have **0 lines**, so a fabricated line number is deliberately not supplied.

## Prioritized findings

| ID | Severity | Confirmed defect | Fix bundle |
|---|---|---|---|
| F01 | High | Unbounded expensive inputs execute on the event loop | Partial: sync handlers |
| F02 | High | Legacy path endpoint fabricates unknown skills and omits foundations | Yes: route and integration test |
| F03 | High | 50-step cap silently omits essential skills | Contract-aware implementation below |
| F04 | High | Startup silently accepts missing prerequisite data and does not gate graph validity | Implementation below |
| F05 | High | Documented product/deployment/CI workflow is not implemented | Release work required |
| F06 | Medium | Vulnerable installed build tooling and incomplete dependency reproducibility | Bootstrap/lock changes required |
| F07 | Medium | Malformed proficiency raises uncaught TypeError | Yes |
| F08 | Medium | Internal exception contents returned to clients | Yes |
| F09 | Medium | Duplicate skills produce inconsistent mastery and prerequisite decisions | Yes |
| F10 | Medium | Destructive normalization and fuzzy collisions assign the wrong skill | Yes, principal collisions |
| F11 | Medium | Process-global graph metrics cache leaks graphs and goes stale | Yes |
| F12 | Medium | Recommended edges become mandatory prerequisites | Implementation below |
| F13 | Medium | Unknown prerequisite coverage is presented as satisfied | Joint contract change required |
| F14 | Medium | Dataset publication is neither atomic nor checked against its manifest | Publication design below |
| F15 | Medium | Evidence persistence can permanently lose mastery updates | Dormant adapter path; joint transaction required |
| F16 | Medium | Taxonomy cluster selection and tied priorities depend on set order | Implementation below |
| F17 | Medium | Source contract, runtime schemas, errors, and fixtures disagree | Contract integration work |
| F18 | Medium | Configured neural inference and model revision do not control execution | Build/serve workflow correction |
| F19 | Low | Experimental DAG strategy selection silently runs baseline updates | Reject unsupported strategy |
| F20 | Low | Updating mastery silently clears accumulated state | Preserve existing fields |

### F01 — Unbounded work blocks the request worker

**Location:** `ai/src/pathgraph_ai/api/schemas.py`: `LearnerProfile.skills` 109–112, `LearnerSkill.label` 49–57, extended request models 317–363; `api/routes/recommendations.py`: `generate_recommendations` 31–101; `api/routes/v1_endpoints.py`: `analyze_skill_gap` 75–163 and `generate_learning_path` 173–248; `adapters/lexical_resolver.py`: `resolve` 169–175; `settings.py` 31–32.

**Root cause:** All relevant collections and most strings have no upper bounds. `max_skills_per_request=50` and `request_timeout_seconds=5` are unused. The async handlers perform synchronous fuzzy scans and graph traversal with no yielding. Target validation occurs after resolving all submitted skills.

**Impact/scenario:** A request containing many unmatched labels performs repeated vocabulary scans and delays unrelated requests, including health probes, in the same worker. Oversized JSON also costs memory before schema validation. The probe confirmed acceptance of 51 skills; it intentionally did not attempt resource exhaustion. Anonymous service access compounds this risk if reachable by untrusted callers.

**Recommended fix/implementation:** The patch converts compute handlers to `def`, allowing FastAPI to dispatch them to its worker thread pool. This improves event-loop responsiveness; it does not bound CPU or prevent thread-pool exhaustion. Also add `max_length=settings.max_skills_per_request` to learner and URI-list fields, bounded reusable string types, and validate target existence before resolution. For example:

```python
from typing import Annotated
from pydantic import StringConstraints
from pathgraph_ai.settings import settings

SkillLabel = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=256)]
SkillUri = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=256)]
# In LearnerProfile:
skills: list[LearnerSkill] = Field(default_factory=list, max_length=settings.max_skills_per_request)
# In LearningPathRequest:
missing_skill_uris: list[SkillUri] = Field(min_length=1, max_length=settings.max_skills_per_request)
```

Apply corresponding limits to gap-analysis IDs, occupation IDs, custom goals, and extraction text. Set an ingress request-body cap enforced while reading chunked requests, bounded concurrency/queueing, and per-client quotas at the future gateway. A coroutine timeout does not cancel arbitrary CPU work; use bounded process jobs if hard deadlines are required. Update OpenAPI `maxItems`/`maxLength`, clients, and settings validation together. Limit changes deliberately reject formerly accepted oversized requests.

**Verification:** boundary 50/51, long label and whitespace-only input; streamed bodies without Content-Length; invalid targets with expensive labels; concurrent health and recommendation requests; bounded RSS and queue depth at saturation; cancellation and worker recovery. [FastAPI documents the sync-handler dispatch behavior](https://fastapi.tiangolo.com/async/).

### F02 — The legacy path route violates curriculum integrity

**Location:** `api/routes/v1_endpoints.py`: `generate_learning_path` 173–248, particularly missing-skill construction 196–208 and prerequisite assembly 211–217; `recommenders/path_generator.py`: `LearningPathGenerator.generate_path` 69–145, particularly subset filtering 99–106 and cycle fallback 128–132.

**Root cause:** No vocabulary validation; missing labels fall back to submitted identifiers. Only submitted skill IDs enter the generated path. Prerequisites outside that subset are discarded from ordering and response prerequisite lists. The generic generator appends cyclic residual nodes rather than failing closed.

**Impact/scenario:** The probe returned HTTP 200 and a milestone for `unknown:skill`. Submitting only `web services` returned one step and no prerequisites, despite ten graph ancestors. A caller receives a plausible, unusable curriculum. In cyclic inputs the generic generator can return an impossible sequence with a boolean warning.

**Fix/implementation:** The patch validates vocabulary, expands full prerequisite closure, rejects cyclic closure, and iterates over the expanded set. It updates the existing integration test: its two requested milestones now require five total steps. This API has no known/mastered-skills field, so the patch conservatively includes all foundations. If clients need to exclude mastered prerequisites, introduce an explicit validated field/version rather than infer mastery from omitted skills. Ultimately make both routes adapters around one shared curriculum service. The generic `LearningPathGenerator` cycle fallback should independently raise a domain cycle exception for non-HTTP consumers; the delivered route patch prevents that branch from being reached by this endpoint.

**Verification:** unknown IDs → 422; dependent-only input expands transitively; every required ancestor precedes its dependent; duplicates do not duplicate milestones; three-node cycles fail; empty-list validation; existing HTTP integration regression. Returned step counts intentionally change; notify consumers.

### F03 — Essential curriculum requirements silently disappear at the cap

**Location:** `recommenders/path_engine.py`: constructor 78–90, scheduling loop 275, response construction 359–368; `api/schemas.py`: `RecommendationMetadata` 213–235; `contracts/ai.openapi.yaml`: response metadata schema.

**Root cause:** Scheduling stops at 50 but metadata provides no completeness, omitted-skill, or continuation signal.

**Impact/scenario:** Of 96 occupations with empty learner profiles, six omitted essential requirements. `data scientist` returned 50 steps while omitting **14 essential skills**; `chief ICT security officer` omitted three. The response is indistinguishable from a complete curriculum. This is incomplete coverage, not evidence that the returned prefix violates topological order.

**Fix/implementation:** Retain the workload bound but explicitly represent a curriculum prefix. After scheduling:

```python
remaining_essential = sorted(unmet_essential_uris - set(scheduled_sequence))
truncated = len(scheduled_sequence) < len(needed_skills)
# Add to RecommendationMetadata, then supply at construction:
# truncated: bool = False
# remaining_essential_skill_ids: list[str] = Field(default_factory=list)
# total_required_steps: int = Field(default=0, ge=0)
# meta = RecommendationMetadata(..., truncated=truncated,
#     remaining_essential_skill_ids=remaining_essential,
#     total_required_steps=len(needed_skills))
```

Update YAML, both TypeScript contracts, fixtures, tests, and future UI rendering together. The existing response schema forbids extras, so this is **not safely deployable as a server-only additive change** for strict older consumers: coordinate a versioned contract rollout. If requirements mandate one complete path, bound input and return the complete closure, or return a documented size error; do not simply increase the cap and assume coverage is solved. Continuation must carry a graph version and learner-state fingerprint.

**Verification:** evaluate all 96 occupations and large synthetic DAGs; each unmet essential is returned or explicitly reported remaining; no omitted prerequisite is falsely treated as completed on continuation; compare capped and complete schedules. Avoid hard-coded tests only for the five benchmark personas.

### F04 — Startup fails open on prerequisite omissions and invalid graph releases

**Location:** `domain/competency_graph.py`: `from_processed_data` 200–214 (optional seed), 228–236 (cycle merely skips depth computation), 254–255 (ready flag); `api/service.py`: `lifespan` 53–78; `api/routes/health.py` 21–39 and `v1_endpoints.py` 36–46.

**Root cause:** Missing prerequisite seed is silently accepted. Runtime does not run `GraphValidator` before publishing app state. Cycles are detected only for an affected request subgraph. Health endpoints always report healthy, regardless of missing prerequisite coverage or graph validity.

**Impact/scenario:** A packaging error omits `knowledge/seeds/prerequisites.csv`: startup succeeds with no prerequisite edges and all skills become immediately schedulable. A longer cycle accepted by the seed loader can instead cause target-specific 500s after readiness succeeds.

**Fix/implementation:** In `lifespan`, require the configured seed before constructing the graph and validate the entire release before assigning `app.state.*`:

```python
if not prereqs_path.is_file():
    raise RuntimeError("Required prerequisite seed is missing")
graph = CompetencyGraph.from_processed_data(...)
is_dag, _ = graph.check_prerequisite_acyclicity()
if not graph.occupations or not graph.skills or not is_dag:
    raise RuntimeError("Invalid competency graph release")
```

Then run the existing validator with explicitly defined fatal checks, enforce expected seed presence/count from release metadata, validate referential integrity and score bounds, and require the manifest checks in F14. Separate liveness from readiness; return 503 when a required dependency/release is not usable. Do not require every skill to have documented prerequisites; unknown coverage is represented separately in F13. No database migration is needed.

**Verification:** absent/empty seed; malformed seed; three-node cycle; dangling requirement; out-of-range demand; empty graph; partial JSON; failed startup must never pass readiness. Test a valid graph release and rollback.

### F05 — The complete application and release workflow cannot execute

**Location:** `backend/src/PathGraph.Api/Program.cs` 1–41 (only `/weatherforecast`); frontend `package.json`, Dockerfiles in all three services, `compose.yaml`, `compose.override.yaml`, `.github/workflows/ci.yml`, root `Makefile` and `.env.example` (all **empty**); frontend route/config files (empty).

**Root cause:** Repository structure and documentation describe components and quality gates that are still placeholders. No backend-to-AI client, persistence adapter, UI journey, container definition, or CI command implements the advertised flow.

**Impact/scenario:** A clean deployment cannot build the empty Dockerfiles or frontend manifest. A browser cannot submit through the backend to the AI service. No repository CI tests contract changes or prevents the confirmed defects from merging. These are confirmed implementation gaps, not proof of a deployed outage or missing GitHub-hosted branch protection.

**Fix/implementation:** Mark the present release explicitly as AI-only. Implement an AI container that installs `.[serve]`, builds or packages verified processed JSON and seed data, runs as a non-root user, and launches `uvicorn pathgraph_ai.api.service:app`. Add a CI job that installs `.[serve,dev]`, runs `python scripts/build_dataset.py`, then `python -m pytest tests -q` from `ai/`, validates generated contracts, and scans the resolved dependency lock. Pin action commits and grant `contents: read`. Do not declare full-stack readiness until the backend has a bounded `HttpClient` integration with cancellation, response validation and stable error mapping, and an actual UI and persistence workflow exist. Do not retry future non-idempotent evidence writes without an idempotency contract. Concrete backend/database patches cannot responsibly be manufactured against nonexistent entities or a nonexistent schema.

**Verification:** fresh clone build without local processed JSON; real container boot and readiness; malformed AI response, AI timeout and outage through backend; browser-to-backend-to-AI journey; CI executes on PRs; contract drift fails CI; rollback smoke test. Implement authentication before adding private learner persistence, rather than attach accounts to the current anonymous prototype.

### F06 — Build-tool vulnerabilities and irreproducible dependency environments

**Location:** installed `ai/.venv/Lib/site-packages/pip-25.2.dist-info/METADATA` (environment inventory, not tracked source); `ai/pyproject.toml` dependencies 13–48; `ai/requirements.txt` 1–22; `contracts/package.json` development dependency. No serving/build lock or npm lock is tracked.

**Root cause:** The local venv contains pip 25.2. OSV reports six distinct GHSA advisories, plus aliases. The requirements file omits core runtime NumPy/NetworkX and serving dependencies, while `pyproject.toml` has open lower bounds. The actual working environment is not reproducible from `requirements.txt` alone.

**Impact/scenario:** A developer installing requirements and then starting the service gets import failures; separate builds resolve different dependency graphs. Malicious package archives or indexes can exercise vulnerable installer behavior during dependency installation. These pip issues are **build/developer exposure**, not demonstrated HTTP remote code execution. Runtime dependency scan found no OSV matches for the other installed public packages; this is not a clean bill of security for future resolves or binaries.

**Fix/implementation:** Bootstrap an approved pip release **at least 26.2.0** (covers the returned fixed versions), pin it in the build toolchain, and generate a hash-locked serving/dev environment from `.[serve,dev]` plus a separate CPU build environment. Install release dependencies with hashes and an approved index. Replace or clearly scope the incomplete requirements file; lock the contracts toolchain and use `npm ci`. Do not upgrade the user's venv implicitly as part of an audit. Track installer version and source in CI. Primary advisory examples: [tar extraction](https://github.com/advisories/GHSA-4xh5-x5gv-qwph), [entry-point path traversal](https://github.com/advisories/GHSA-wf93-45jw-7689), [encoded index URLs](https://github.com/advisories/GHSA-qwm4-qh6w-59xr). All returned IDs and affected ranges are saved in `dependencies.json`.

**Verification:** rebuild in empty venv from the lock, import/start API, run full tests and `pip check`, rescan lock plus build tools, compare SBOMs. Scan actual container OS packages and .NET/npm resolved packages when those builds exist. Advisory exploitation was not attempted.

### F07 — Type validation becomes an internal server error

**Location:** `api/schemas.py`: `LearnerSkill.default_proficiency_if_none` 69–75.

**Root cause:** `float(v)` in a before-validator raises TypeError for JSON arrays/objects. Pydantic v2 intentionally does not wrap that TypeError as a field validation error.

**Impact/scenario:** `proficiency: []` produces HTTP 500 instead of 422; repeated invalid client input pollutes operational error logs. This is reproduced.

**Fix/implementation:** The patch returns `0.5` only for `None` and otherwise returns the original value for native float validation. Preserve existing nullable/default semantics. Whether to reject numeric strings and booleans strictly is a separate contract decision; the delivered change does not silently change that policy.

**Verification:** arrays, objects, invalid strings, NaN/Infinity, out-of-range numbers; valid 0/1, omitted and null. [Pydantic explains validator TypeError handling](https://docs.pydantic.dev/latest/migration/#typeerror-is-no-longer-converted-to-validationerror-in-validators).

### F08 — Error responses disclose exception contents

**Location:** `api/service.py`: `generic_exception_handler` 180–194; `prerequisite_cycle_handler` 164–177.

**Root cause:** Raw exception text is interpolated into public errors; cycle errors include internal graph details.

**Impact/scenario:** The malformed proficiency probe disclosed the internal conversion exception. Future filesystem/model errors can expose absolute paths and configuration. Secret disclosure is a plausible consequence of particular exception contents, not demonstrated here.

**Fix/implementation:** The patch uses stable public messages while retaining server-side exception logging. Add generated request correlation IDs and avoid logging whole request bodies/CVs. Keep appropriate domain codes. Do not expose exception text to make client debugging easier.

**Verification:** inject an exception containing a fake secret/path; assert neither appears in response and correlation remains available in restricted logs. Verify 400 and 422 clients continue receiving actionable field information.

### F09 — Duplicate URI handling disagrees with prerequisite satisfaction

**Location:** `recommenders/path_engine.py`: `recommend` 123–143; `api/routes/recommendations.py` 41–94.

**Root cause:** The proficiency dictionary uses last-write-wins, but `satisfied_skill_uris` only adds and never removes IDs. Different labels can resolve to the same canonical URI even if submitted labels differ.

**Impact/scenario:** Submit the same prerequisite at 0.9 followed by 0.1: the gap record uses 0.1 while the prerequisite is still treated as mastered. The synthetic reproduction omits the foundation and returns only the dependent.

**Fix/implementation:** The patch merges duplicates conservatively with minimum proficiency, then derives the satisfaction set from the resulting canonical map. This policy is order-independent and preserves one record per skill. If rejection is the chosen business rule instead, reject after lexical resolution and return a field-level 422; apply the same rule in direct engine consumers.

**Verification:** both duplicate orders; raw aliases resolving to one URI; duplicates below/above threshold; gap calculation and prerequisite closure agree. No database migration.

### F10 — Skill normalization silently merges distinct concepts

**Location:** `adapters/lexical_resolver.py`: index construction 55–74; `resolve` 129–141 and 177–211.

**Root cause:** Punctuation is erased, the normalized preferred-label index holds only one URI, exact-label indexes are not used during resolution, and the fuzzy winner can contain multiple URIs but is selected with `[0]`.

**Impact/scenario:** Synthetic valid skill records for `C++` and `C#` normalize to `c`; asking for `C++` returns the `C#` URI at confidence 0.98. This demonstrates the algorithmic defect; it is not a claim those exact preferred labels exist in the current ESCO release. Wrong mapping can transfer a self-reported proficiency to another requirement and suppress necessary learning.

**Fix/implementation:** Patch checks original spelling first, stores normalized collisions as sets, returns ambiguity for multi-concept normalized matches, and rejects fuzzy winners shared by multiple concepts. A further hardening is to index exact preferred labels as sets too if future releases allow duplicate preferred labels. Do not auto-promote an ambiguous or semantic candidate to verified mastery.

**Verification:** punctuation-sensitive language names, same-name concepts, alias collisions and ambiguous fuzzy winner; reversed source ordering yields the same decision. Existing exact/fuzzy resolution tests must remain valid.

### F11 — Metrics cache retains every graph and ignores mutations

**Location:** `domain/graph_metrics.py`: `_METRICS_CACHE` and `get_graph_metrics` 82–90; `PrerequisiteGraphMetrics.__init__` 15–21; candidate generator construction 59–65.

**Root cause:** A process-global dictionary keyed by object ID stores metrics that strongly reference the graph. Entries are never evicted or invalidated after topology changes.

**Impact/scenario:** Twenty transient graphs produced twenty permanent entries after garbage collection. Repeated candidate generation over per-request subgraphs grows memory; a mutated graph reuses stale depths and closures. This path is used by offline/candidate consumers, not the current main HTTP `PathEngine`.

**Fix/implementation:** Patch stores a topology-keyed cache on the graph itself. The graph/metrics cycle is garbage collectable, identity reuse is safe, and changed nodes/edges trigger recomputation. Its topology signature costs O(V+E) per lookup; callers needing tighter performance should own metrics explicitly for immutable graph releases. A WeakKeyDictionary alone is insufficient if values strongly reference their keys.

**Verification:** weak-reference collection after deleting transient graph/metrics; repeated same graph returns same metrics; edge addition/removal refreshes depths; repeated candidate requests stabilize RSS.

### F12 — Advisory edges are enforced as strict dependencies

**Location:** `domain/prerequisites.py`: `load_prerequisites_csv` 350–356 accepts `recommended`; `domain/competency_graph.py` 200–213 adds every accepted edge to the strict prerequisite graph; `path_engine.py` 169–195 computes closure without relation filtering.

**Root cause:** The loader distinguishes strict and recommended relations, but graph construction collapses both into the graph used for mandatory closure and DAG constraints.

**Impact/scenario:** A future supported `recommended` CSV row becomes a compulsory stepping stone, potentially creating false cycle failures. Current seed data contains 125 strict edges and **zero recommended edges**, so no current output was attributed to this defect.

**Fix/implementation:** Keep advisory edges in a separate recommendation graph or collection. Minimal strict-graph construction must use `if e.relation_type != 'strict': continue` before `add_edge`; never silently relabel advisory data as strict. Update validation/statistics to report both layers separately. Ship graph construction and advisory consumer updates together.

**Verification:** one recommended edge adds no mandatory ancestor; the same strict edge does; advisory cycles do not fail strict DAG validation; strict cycle does. Compare current all-strict outputs unchanged.

### F13 — Unknown prerequisites become affirmative satisfaction claims

**Location:** `domain/competency_graph.py`: unknown tracking 215–226 and `is_prerequisites_unknown` 352–354; `path_engine.py`: `ScheduledStep.prerequisites_unknown` 65 (unused), satisfaction 326–340; `explain/reasoning.py` 37–38.

**Root cause:** Unknown coverage is tracked but discarded before output. Empty prerequisite sets pass `issubset`, producing `prerequisite_satisfied=true` and `PREREQ_SATISFIED` for skills with undocumented dependencies.

**Impact/scenario:** A learner sees a readiness badge that consumers can interpret as verified pedagogical readiness, although the engine only knows there are no documented edges. This compounds F04 when all seed data is omitted. It does not establish that any particular unknown skill truly has missing foundations.

**Fix/implementation:** Add versioned `prerequisite_status: Literal['satisfied','blocked','unknown']` and document the existing boolean as “all documented prerequisites satisfied” during migration. Use `graph.is_prerequisites_unknown(s_uri)` to populate status, suppress affirmative readiness badges for unknown, and distinguish reviewed roots from unreviewed skills in seed coverage metadata. Update schemas, YAML, both TS outputs, explanations, UI, and fidelity checks together. Do not block all unreviewed skills or invent prerequisites automatically.

**Verification:** reviewed root, documented ready/blocked skill, unknown skill, and missing-release seed; explanations and UI distinguish all states. Strict old response consumers require coordinated version rollout.

### F14 — Non-atomic artifact publication can produce mixed releases

**Location:** `pipelines/build_dataset.py`: `ESCODatasetBuilder.run` 65–198; `embeddings/artifact.py`: `save_embeddings_artifact` 141–166; `domain/competency_graph.py` 75–214; `api/service.py` 60–63.

**Root cause:** Multiple JSON files and the final manifest are overwritten in place. Runtime never verifies manifest checksums or binds all files to a single generation. Embedding save and companion metadata save are also separate writes.

**Impact/scenario:** A build is interrupted after new occupations but before skills/edges; startup loads a mixed release or fails on partial JSON. Unknown references are silently dropped in requirement/association ingestion, so some mixed releases can still boot with lost requirements. Running workers keep their old in-memory graph; this is a restart/publication hazard, not live mutation of their loaded graph.

**Fix/implementation:** Build into a new immutable version directory on the same filesystem, validate the complete release, write a manifest including all graph/seed/model inputs and hashes, then atomically replace a small `CURRENT` pointer file using `os.replace`. At startup read `CURRENT` once, validate all hashes and invariants, then load only that immutable directory. Keep the prior release for rollback. Atomic renaming of each individual JSON file is insufficient for a multi-file release. Restrict writers; hashes detect inconsistency, not malicious replacement of both files and manifest. Sign release manifests if artifacts cross a trust boundary.

**Verification:** kill builds between every write; concurrent build/start; tampered hash, seed, and malformed relation; no mixed release passes readiness; rollback restores one consistent release. Platform-test atomic pointer replacement on the deployment filesystem.

### F15 — Evidence event and mastery update are not one transaction

**Location:** `learner/mastery_service.py`: `record_evidence` 78–156, interaction insert 90–107, state write 142–154; `get_or_create_profile` 31–76 caches state.

**Root cause:** Event insertion precedes mastery persistence with no shared transaction or optimistic version. On retry, a duplicate event returns cached pre-update state when present. Multi-instance caches are never refreshed. Repository interfaces are `Any`, so required atomicity and idempotency guarantees are not expressed.

**Impact/scenario:** With repository adapters supplied, record event E, fail `upsert_skill_state`, retry E: the event is already recorded and the prior cached skill state is returned without applying E. Two workers can also overwrite each other's evidence counts. **No adapter or HTTP exposure exists here**, so this is a confirmed failure ordering in a dormant integration path, not a demonstrated database outage.

**Fix/implementation:** Introduce a repository operation such as `apply_evidence_atomic(learner_id, skill_id, evidence_id, update_fn)` that, in one database transaction, enforces a unique scoped event key, locks or version-checks the skill state, inserts the event and writes the new state, and returns the committed result. The service updates its cache only after commit. A duplicate must return the committed event result or reload durable state, never assume “event exists” means projection succeeded. Add a projection-status/outbox recovery path if events and state must be separate stores. Required migration: scoped unique idempotency key plus state version and foreign keys; repair/replay existing orphan events before enabling dedupe. Concrete SQL depends on the nonexistent schema and adapter and is deliberately not invented.

**Verification:** failure injection before/after event insert and state write, lost commit acknowledgement, restart/retry, concurrent evidence for one skill across processes, duplicate events with conflicting payloads, durable replay. This fix must precede exposing learner state over the backend.

### F16 — “Deterministic” clustering and tied ranking depend on hash order

**Location:** `domain/competency_graph.py`: `get_taxonomy_cluster` 318–325 returns `list(nx.descendants(...))`; `path_engine.py` 163–167, 181–185, 370–373; `recommenders/scorer.py` category lookup 171–176; `candidate_generator.py` 156–162.

**Root cause:** An unordered ancestor set is converted to a list and index zero is treated as the primary cluster. Priority ties are sorted from sets without a final URI key. The top-three optional selection can vary on a tied boundary.

**Impact/scenario:** Identical data and learner inputs can produce different optional choices and domain continuity scores between interpreter hash seeds. Stored benchmark comparisons and cached responses become unreliable. It is not evidence of random model inference.

**Fix/implementation:** Define a primary-cluster rule (for example nearest ancestor of a selected taxonomy level, shortest distance then URI). At minimum return sorted ancestors for deterministic behavior; that alone does not define pedagogically correct clustering. Sort priority candidates with `key=lambda u: (-gaps_by_uri[u].priority_weight, u)` without `reverse=True`. Update shared cluster consumers together and version the ranking behavior.

**Verification:** run recommendations, candidate generation and scores in fresh processes under several `PYTHONHASHSEED` values; ignore generated timestamps; assert identical chosen skills and ordering. Include equal-priority optional skills at the budget boundary and multi-parent taxonomy cases.

### F17 — Contracts do not describe the actual public surface consistently

**Location:** `contracts/ai.openapi.yaml` `LearnerProfile` required fields (around 128–145); `api/schemas.py` 104–112; `api/service.py` 196–199; `api/routes/v1_endpoints.py` HTTPException branches; `contracts/fixtures/valid_request_full.json` and `valid_request_minimal.json`; `ai/tests/integration/test_service_endpoints.py` 53–100.

**Root cause:** YAML requires `skills`, runtime defaults it to `[]`; runtime forbids extra fields while contract objects do not consistently declare `additionalProperties: false`. The extended `/api/v1` routes are absent from the shared YAML and their HTTPException errors use `detail` instead of the advertised universal ErrorResponse. “Valid” fixtures contain placeholder occupation IDs that tests replace before success assertions.

**Impact/scenario:** A generated or strict client and server disagree on valid input/error decoding; shared success fixtures fail against a real service unchanged. Passing patched-fixture tests conceal integration defects.

**Fix/implementation:** Choose one schema owner and generate the other artifacts. Preserve current optional-skills behavior by removing `skills` from YAML required fields, or version a required-field change intentionally. Declare extra-field policy explicitly, include every public route, and register an HTTPException handler that maps known status codes to ErrorResponse while preserving headers. Replace success fixture targets with actual canonical IDs; keep placeholders only in named negative fixtures. Regenerate both TS copies with the locked contracts toolchain and add semantic OpenAPI parity checks, including failure schemas. Coordinate F01/F03/F13 changes in the same version migration.

**Verification:** every success fixture posts unchanged; generated client calls every advertised route; 404/405/413/422/501/500 parse into their declared schemas; unknown properties have matching runtime and schema behavior; generated files are clean after regeneration.

### F18 — Embedding controls and pinned revision are not wired to execution

**Location:** `settings.py`: embedding flags/revision 126 onward; `api/service.py` 65–67 initializes only `LexicalResolver`; `embeddings/model.py`: `SkillEmbeddingModel.load_model` 183–198; `pipelines/precompute_embeddings.py` model construction 62; `ai/scripts/export_onnx.py` 1–12.

**Root cause:** `use_embeddings`, lazy/thread settings and `model_revision` do not influence service resolution. Offline `SentenceTransformer(self.model_name)` does not pass revision or CPU device. The ONNX export command is a stub that exits zero without producing a model. The serving extra does not include sentence-transformers, correctly avoiding heavy build dependencies, but no ONNX inference adapter implements the advertised alternative.

**Impact/scenario:** Enabling neural retrieval changes nothing; an export automation step reports success with no output; rebuilding embeddings may use a newer upstream model revision or an available GPU despite CPU-only documentation. No model supply-chain exploit was demonstrated.

**Fix/implementation:** Until implemented, reject enabled neural retrieval in startup and make the export stub fail explicitly. In the build model wrapper accept revision and device and construct `SentenceTransformer(model_name, revision=revision, device='cpu')`; record actual model revision, tokenizer, serialization version and dataset digest in the artifact. A real ONNX adapter must be wired by the app factory before enabling the flag. Validate model/artifact compatibility at load. Ship exporter, serving adapter, configuration, and compatibility checks together; do not install PyTorch into serving as a workaround.

**Verification:** enabled unsupported mode fails clearly; disabled lexical mode has no neural downloads; export success requires validated output; reproducible rebuild uses the configured immutable revision; CPU device is explicit; incompatible artifact dimension/revision fails before readiness.

### F19 — Unsupported experimental DAG strategies silently behave as baseline

**Location:** `learner/dag_bkt.py`: `BKTStrategy` 15–20, `get_conditioned_prior` 40–59, `update_state` 61–80.

**Root cause:** Every strategy delegates to baseline update; `learner_masteries` is ignored in updates. DAG prior modulation is only exposed as a helper, and DAG propagation is not implemented.

**Impact/scenario:** An experiment selects DAG_PROPAGATION and reports baseline results under a different strategy label. Current default production behavior is baseline and is unaffected.

**Fix/implementation:** Until the experimental update semantics and initial-prior workflow exist, raise `NotImplementedError` for DAG_PROPAGATION in construction/update, and document that DAG_PRIOR requires explicitly initializing an unseen skill with `get_conditioned_prior`. Alternatively reject both experimental update strategies while keeping the prior helper independently callable. Do not present new formulas as established BKT without calibration.

**Verification:** baseline and per-skill invariants stay unchanged; unsupported strategy fails; a future DAG-prior integration actually changes the first observation posterior for different parent mastery, without resetting a learned skill on every event.

### F20 — Mastery update clears counts and history

**Location:** `domain/learner.py`: `LearnerProfile.update_skill_mastery` 87–106; `confirmed_skill_ids` 58–65 and `get_mastery` 67–73.

**Root cause:** `update_skill_mastery` reconstructs SkillMasteryState with only five fields, resetting success/failure counts, difficulty history, timestamp and predicted performance. `evidence_count or 1` also converts an explicit zero into one. A confirmed binary skill can remain in `confirmed_skill_ids` even when its newer probabilistic state is below the mastery threshold, whereas `is_mastered` consumes the lower state.

**Impact/scenario:** A consumer updates an assessed skill's mastery and unintentionally erases practice history used by PFA. Different “mastered skills” accessors disagree after a confirmed learner fails an assessment. The current service does not expose this helper over HTTP.

**Fix/implementation:** Preserve an existing state via `model_copy(update=...)` after validating the full merged payload, or use `SkillMasteryState.model_validate({**existing.model_dump(), **changes})`. Distinguish `None` from zero for counters and evidence IDs. Define whether new assessment evidence overrides binary confirmation and have `confirmed_skill_ids` use the same canonical `get_mastery` decision as `is_mastered`; retain confirmation as provenance rather than an unrevokable mastery override if assessments are authoritative.

**Verification:** update a state with counts/history/timestamp and assert retention; zero-count input; confirmed skill followed by below-threshold assessment; PFA prediction remains consistent with retained practice counts.

## Root-cause analysis and interconnected risk

1. **Multiple planners, multiple meanings of readiness.** Legacy subset sequencing, the main closure planner, candidate generators, mastery helpers and explanation checks do not share one invariant boundary. F02, F03, F09, F12, F13 and F20 are manifestations. Consolidation should reuse validation and closure rather than mechanically rewrite all algorithms.
2. **Validation is offline or component-local.** The dataset has reports and a validator, but startup, health, contracts and release publication do not consume them as gates (F04, F14, F17). A valid test dataset does not prove a valid deployed artifact release.
3. **Configuration and documentation outrun implementation.** Empty deployment/CI files, inactive inference settings, a successful no-op exporter, and experimental strategy names create false expectations (F05, F18, F19). Treat capability flags as enforceable contracts.
4. **State ownership is implicit.** Global caches retain graphs, learner caches compete with prospective durable repositories, and event/state writes lack a transaction owner (F11, F15). Explicit lifecycle and transactional interfaces are more valuable than extra layering.
5. **Tests favor nominal paths.** A green suite includes modified success fixtures and historical subset-only expectations, while missing-schema-type, duplicate-alias, release interruption, all-occupation coverage, and multi-worker failure cases are absent. Benchmark prerequisite-order metrics only inspect pairs where both endpoints are present; zero ordering violations do not prove closure, coverage, or learner mastery. Benchmark results also bypass HTTP lexical resolution by feeding canonical profiles directly.

## Ordered remediation and deployment dependencies

1. **Before exposing the prototype:** restrict AI network reachability to trusted callers; decide gateway/service authentication; add request size/count/concurrency limits and fix malformed-input 500s/error disclosure. Apply the handler/error portions of the patch and F01 bounds together.
2. **Make curriculum truth explicit:** apply legacy closure and duplicate/resolver fixes; implement explicit truncated/unknown metadata and contract version migration. Update clients, success fixtures and validation tests together. Preserve the existing 50-step limit until the response can correctly describe a prefix.
3. **Gate the data release:** require seed presence, strict/advisory separation and graph validation, then implement immutable artifact publication with readiness bound to verified release identity. Deploy a verified baseline release before switching artifact layout; retain rollback release.
4. **Repair lifecycle and reproducibility:** apply the graph-owned metrics cache; define deterministic cluster selection; lock installer and runtime/build toolchains and rescan. Upgrade pip in build/bootstrap environments, not via an implicit audit mutation.
5. **Enable a real integration pipeline:** implement the AI-only container/CI first; then backend client, schemas, auth and UI. Add cross-service timeout/failure tests before advertising full-stack readiness. Do not include a database migration until the schema exists and F15's atomic/idempotent interface is designed.
6. **Only then expose persistent adaptation and neural modes:** implement transactional evidence processing/replay and reconcile existing state; wire or reject experimental modes; validate model export provenance. Calibrate semantic/BKT decisions with external data instead of relying on synthetic benchmarks alone.

The provided patch addresses focused confirmed defects; it does **not** constitute the entire release remediation. Bounds, startup gates, metadata/client migration, authentication/network configuration, immutable publication, and transaction adapters require the coordinated changes described above.

## Regression and release checklist

- [ ] Preserve baseline unit/graph/API coverage; keep success fixtures canonical and unchanged during HTTP tests.
- [ ] Reject malformed, oversized, deeply nested and chunked requests with documented errors; no exception or request-body disclosure.
- [ ] Concurrent recommendation/health traffic remains responsive under bounded load; queue rejection is intentional and monitored.
- [ ] Both path APIs validate all identifiers, compute complete unmet prerequisite closure, and reject strict cycles; recommended relations remain advisory.
- [ ] All 96 occupations satisfy essential coverage or return explicit remaining-work metadata; continuation never treats omitted work as mastered.
- [ ] Duplicate IDs/aliases produce one consistent proficiency and prerequisite decision independent of input order.
- [ ] Punctuation-sensitive and ambiguous labels cannot silently transfer proficiency; unknown labels remain reported.
- [ ] Unknown prerequisite coverage, reviewed roots, blocked and ready skills have distinct consumer-visible semantics.
- [ ] Multiple hash seeds yield identical curricula and scores; generated timestamps are excluded from comparison.
- [ ] Repeated transient candidate graphs are collected and topology mutations invalidate metrics.
- [ ] Startup fails on missing/corrupt/mixed artifacts, seed omissions and strict cycles; readiness returns 503; rollback uses one complete release.
- [ ] Evidence writes survive injected failures, duplicates, retries, concurrent writers and restarts; caches reflect committed state only.
- [ ] Mastery updates preserve practice history; binary and probabilistic mastery accessors agree under the chosen evidence policy.
- [ ] Shared YAML, runtime schemas, TS outputs and all status-code payloads agree; strict old clients are tested through metadata migration.
- [ ] Fresh environment/container builds from locked dependencies, scans installer/runtime/OS packages, and passes startup without local ignored JSON files.
- [ ] Unsupported inference/export/experimental settings fail explicitly; supported neural modes use pinned model revision, CPU policy and validated artifacts.
- [ ] Logs carry correlation and artifact version, not CVs/secrets; monitor latency, queue depth, validation failures, 5xx, coverage truncation and readiness failures.
- [ ] Actual browser/backend/AI integration passes success, timeout, outage and malformed-response cases before production release.

## Remaining risks and unverified areas

- Anonymous API access and permissive credentialed CORS are confirmed configuration facts (`api/service.py` 99–106; probe reflects an arbitrary origin), but private-cookie theft/authorization bypass is **not confirmed** because no accounts or sessions exist. Set explicit origins and disable credentials for a service-to-service API; CORS is not authentication. [Starlette documents the relevant settings](https://www.starlette.io/middleware/).
- A production gateway, TLS termination, secret handling, persistence permissions, tenant boundaries, external repositories and deployment policies were unavailable; do not infer either presence or absence from this audit.
- Runtime artifacts currently load from trusted local paths. NumPy loading uses `allow_pickle=False`, a positive control. No attacker-supplied artifact upload, SQL execution, shell execution, or HTML rendering sink was found in the implemented HTTP path. Corrupt/malicious build artifacts still require independent trust and provenance controls.
- Prerequisite seeds are curated candidates with limited coverage, not externally validated teaching dependencies. Synthetic personas and self-reported proficiency do not establish learning effectiveness or employability. Self-reported mastery must not later become a credential/authorization claim.
- External source-data quality, artifact/model licensing and provenance, calibration validity, large-scale inference cost, and behavior on real learner distributions require domain and empirical review. The local scan covers installed Python packages only, not all potential resolutions of open dependency ranges.
- The patch changes legacy path counts and rejects unknown IDs; these are deliberate behavior changes requiring release notes. Its sync handlers still need bounded admission. The patch was generated against existing user modifications and must be regenerated if those lines change before application.

## Reproduction commands

From repository root in PowerShell:

```powershell
& ai/.venv/Scripts/python.exe -m pytest ai/tests -q -p no:cacheprovider
& ai/.venv/Scripts/python.exe audit/reproduce.py
& ai/.venv/Scripts/python.exe audit/dependencies.py
& ai/.venv/Scripts/python.exe audit/verify_patch.py
git apply --check audit/suggested-fixes.patch
```

Review the diff and coordinated changes before applying. The dependency query sends only installed public package names and versions to OSV. The isolated verification excludes report-producing benchmark integration workflows and uses the existing local dataset; its results are not a clean-clone/container verification.
