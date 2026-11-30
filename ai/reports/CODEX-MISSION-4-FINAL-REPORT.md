# PathGraph AI Mission 4

## Executive summary

PathGraph now ships one source-backed prerequisite and three advisory relationships. FastAPI and Gradio use the same graph release. Mission 4 also implemented and tested `progression-v1` as a configurable recommendation policy. It separates current eligibility from the complete curriculum and ranks eligible skills by career relevance, learner evidence, downstream value, and lexical redundancy.

On 24 held-out synthetic cases, the candidate lifted Precision@5 from **0.1333 to 0.4083** and nDCG@5 from **0.3363 to 0.5657**. Zero-hit cases fell from eight to two. The paired nDCG interval included zero, the development targets were missed, and the original Cloud DevOps persona still had zero hits. **The default remains `serving-v1`.** Mission 4 earns **6/10 for recommendation intelligence** and **6/10 overall**. These are engineering assessments, with no independent learner-outcome evidence.

| Readiness | Verdict | Basis |
| --- | --- | --- |
| Graduation project demonstration | Ready locally | Verified live application, explainable paths, exercised prerequisite checks, reproducible benchmarks |
| Controlled pilot deployment | Not yet ready | Independent relevance review, broader prerequisite coverage, and deployment validation remain open |
| Production | Not ready | Pilot criteria plus reliability, access control and operational evidence are outstanding |

## Original system and root causes

The starting checkout was `df7a7e7` on `feat/ai-final-review` and already held Mission 2 and Mission 3 changes. The baseline used the actual worktree. The standalone historical benchmark reproduced P@5 **0.2800**, nDCG@5 **0.2581**, MAP **0.2736**, and **0 checked strict edges**. The FastAPI study-now baseline matched those ranking values. The previous experimental text-and-gap policy reproduced P@5 **0.3200** and nDCG@5 **0.3434**. The original five scenarios retained 145 graph-derived essential gaps and 22/22 authored required skills.

The current-state audit and Mission 2, Mission 3, and readiness reports establish the prior integration and evidence gaps. The older validation reports include Pareto sweeps and controlled baselines under different objective weights, skill budgets, inferred graph settings, and proxy labels. Their headline scores cannot be compared directly with the current study-now panels. The architecture contract describes separate backend-client integration outside this AI-only mission.

FastAPI resolves canonical IDs and free-text claims using the lexical resolver. Gradio can additionally extract mentions and apply session assessment evidence. The two surfaces call `PathEngine.for_serving`. The engine merges contradictory self-reports using the lower numeric estimate, gives assessed evidence precedence, and leaves proficiency unknown for unconfirmed mentions. Gap analysis compares mastery with ESCO targets, expands mandatory prerequisite closure, and schedules it with a deterministic topological queue. The learning plan separately filters immediate options using the learner's current evidence. Standalone Pareto scoring, semantic diagnostics, and BKT experiment results do not establish the behavior of the default serving ranker.

Many unassessed essential requirements tie on gap priority. With zero active edges, global reuse and URI tie-breaking can displace role-specific skills. The baseline led Data Scientist with “speak different languages,” project management, and research, while Cloud DevOps led with JavaScript. A term-frequency heuristic also confused narrower disciplines with generic role-title matches. The previous full candidate lost to its text-and-gap variant, and embedding similarity alone still produced two zero-hit cases on the original personas. Programmatic coverage of an ESCO curriculum measures completeness, while authored top-five judgments measure agreement about immediate work.

## Implementation and release

- Added the configurable `progression-v1` ranker. It uses occupation title and description overlap against skill labels and descriptions, keeps technical abbreviations, favors credible partial mastery, and accounts for missing prerequisites on essential downstream skills. Advisory relationships contribute a bounded preparation signal. A small lexical diversity penalty reduces near-duplicate options. Essential prerequisites and targets retain priority. Learning path coverage and eligibility are measured independently of the ranking.
- Removed the raw-gap term from the candidate after development experiments. Mastery still determines gaps, curriculum inclusion, readiness, and the progression signal. The initial 0.15 and sensitivity 0.30 raw-gap weights remain reproducible comparisons. The selected score uses text 0.60, progression 0.15, downstream 0.05, and diversity penalty 0.10.
- Released graph 1.1.0 with one hard edge from document markup to style sheet languages. MDN's CSS curriculum explicitly assumes HTML familiarity. The ESCO mapping and the planner's 0.50 proficiency convention are PathGraph judgments. Three advisory mappings capture Python module preparation, statistical foundations for machine learning, and cloud familiarity for VM monitoring. Their broader ESCO concepts lack evidence for mandatory blocking. No edge was inferred from an ESCO association or similarity. The catalogue now maps both ends of the mandatory edge to MDN learning modules. [MDN CSS](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Styling_basics) · [MDN HTML](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content) · [Python tutorial](https://docs.python.org/3/tutorial/modules.html) · [Google ML prerequisites](https://developers.google.com/machine-learning/crash-course/prereqs-and-prework) · [Microsoft Learn VM monitoring](https://learn.microsoft.com/en-us/training/modules/monitor-azure-vm-using-diagnostic-data/)
- The packaged release hashes the source alongside the ESCO artifacts and the original seed. Graph loading rejects invalid endpoints, contradictory active directions, self-loops and cycles. Explicit external seed decisions take precedence over bundled definitions for matching pairs. The 125 inferred legacy rows remain available for historical stress tests. The `PATHGRAPH_AI_INCLUDE_CURRICULUM_PREREQUISITES=false` setting reproduces the seed-only branch or supports a vocabulary that omits the bundled ESCO IDs.

### Graph and prerequisite evidence

| Measure | Original | Mission 4 default |
| --- | ---: | ---: |
| Occupations / skills | 96 / 13,939 | 96 / 13,939 |
| Occupation requirements / taxonomy edges / associations | 5,976 / 2,017 / 493 | 5,976 / 2,017 / 493 |
| Strict / advisory dependency edges | 0 / 0 | 1 / 3 |
| Skills touched by a mandatory edge | 0 | 2 |
| Cold-start roles with a mandatory edge checked | 0 of 96 | 4 of 96 |
| Development strict edge checks / violations | 0 / unmeasured | 4 / 0 |
| Development immediate steps / violations | 174 / 0 | 174 / 0 |
| Original personas strict edge checks | 0 | 0 |
| Held-out panel strict edge checks | 0 | 0 |

The 96-role cold-start sweep checked 2,513 curriculum steps and 480 immediate options, with full essential retention and zero mandatory violations. Only 1,008 ESCO skills link directly to the Tier 1 occupations, and 13,937 have no incident strict prerequisite edge. The four development checks exercise the same distinct mandatory edge. With the packaged graph toggled off, candidate development nDCG@5 was **0.6424** versus **0.6432** with it enabled. The original ranker changed from **0.4126 to 0.4184** on development under the same switch. This measures the limited scope of the packaged graph.

The inferred stress configuration exercised **91 edge checks across five personas with zero sequence violations**. Candidate nDCG@5 dropped to **0.2289**, below alphabetical **0.2939** and gap-only **0.4496**. This tests traversal behavior under more constraints. The experiment provides no approval for the inferred edges. Targeted public API tests cover missing evidence, unassessed claims, 0.49 / 0.50 threshold behavior, conflicting evidence, and insertion of a prerequisite by the direct path endpoint. All eight existing graph validation checks passed on the serving release.

## Evaluation design and results

The original five project-authored personas remain a regression benchmark. The synthetic panel was frozen before candidate ranking experiments and contains 36 development and 24 holdout cases. The holdout uses four occupations excluded from development. Two of those occupations also appear in the historical persona benchmark, so the split provides a limited occupation transfer test. Each occupation reuses six profile templates covering cold starts, incomplete evidence with an unresolved credential, career transition, contradictory self-reports, advanced progress, and near completion. The synthetic relevance sets are explicitly AI-authored provisional judgments. Publisher-backed prerequisites are exercised by separate structural tests. There was no independent human panel. Malformed and adversarial inputs are exercised in the automated API and workbench tests.

All candidate comparisons use the same graph, curriculum budget and eligibility checks per run. The MiniLM comparator uses cosine between precomputed occupation and skill vectors from the same archived model, with no candidate-specific label input. It reranks eligible curriculum items offline after the API response. P@5 uses a fixed denominator, including near-completion cases with fewer than five relevant skills. The measured average eligible-label ceiling was 0.80 for both synthetic partitions. Recall uses the full provisional relevant set. MRR is truncated at five. Lexical overlap is mean pairwise label-token Jaccard and measures vocabulary redundancy. Between-policy intervals resample occupations and learner cases in pairs and are descriptive for this small synthetic design.

| Policy | Development P@5 / nDCG@5 | Holdout P@5 / nDCG@5 | Original five P@5 / nDCG@5 |
| --- | ---: | ---: | ---: |
| Serving | 0.2278 / 0.4184 | 0.1333 / 0.3363 | 0.2800 / 0.2581 |
| Alphabetical | 0.2278 / 0.3855 | 0.1750 / 0.3317 | 0.2400 / 0.2511 |
| Gap-only | 0.1944 / 0.3007 | 0.1083 / 0.2413 | 0.4000 / 0.4419 |
| MiniLM cosine | 0.4556 / 0.6402 | 0.2667 / 0.3883 | 0.2000 / 0.1997 |
| Mission 3 text and gap | 0.3611 / 0.5250 | 0.3250 / 0.4869 | 0.3200 / 0.3434 |
| Progression candidate | **0.4500 / 0.6432** | **0.4083 / 0.5657** | **0.3200 / 0.3552** |

| Candidate metric | Development | Holdout | Original five |
| --- | ---: | ---: | ---: |
| Recall@5 | 0.5741 | 0.5278 | 0.2733 |
| MRR@5 | 0.8704 | 0.6944 | 0.5667 |
| Essential gaps scheduled | 727/727 | 733/733 | 145/145 |
| Zero-hit cases | 1/36 | 2/24 | 1/5 |
| Paired nDCG gain vs serving, 95% interval | [0.102, 0.356] | [-0.006, 0.530] | [0.0194, 0.1747] |

### Original persona review

| Transition | Serving P@5 / nDCG@5 | Candidate P@5 / nDCG@5 | Observed outcome |
| --- | ---: | ---: | --- |
| Frontend to full-stack | 0.40 / 0.3836 | 0.40 / 0.3601 | More software-specific recommendations, with relevant hits appearing slightly later |
| Manual QA to SDET | 0.80 / 0.6608 | 0.80 / 0.8304 | Testing documentation moves to the first position |
| Data analyst to ML | 0.00 / 0.0000 | 0.20 / 0.1952 | Data engineering enters the top five, mathematical modelling still misses |
| System administrator to DevOps | 0.00 / 0.0000 | 0.00 / 0.0000 | General DevOps, cloud services and deployment outrank monitoring and compliance |
| Help desk to ICT security | 0.20 / 0.2463 | 0.20 / 0.3904 | ICT security standards move to the first position |

Gap-only removed all five original zero-hit failures but performed poorly on the synthetic partitions. Candidate development still missed the advanced Data Engineer, where broad data management and architecture outranked specific processing and warehousing tasks. Both candidate holdout misses were Data Scientist, on cold-start and advanced profiles. Repeated use of broad “data” terminology ranked data models, visualisation, and data engineering above the authored statistics and modelling focus. Data Scientist mean nDCG@5 dropped from **0.3363 to 0.2663**. The other holdout occupation means improved to 0.4236 for Database Administrator, 0.5731 for ICT Network Administrator and 1.0000 for Software Developer, from 0.3363 each. Candidate holdout nDCG@5 was 0.4465 for cold starts, 0.4985 incomplete, 0.5096 transition, 0.5572 contradictory, 0.3827 advanced, and 1.0000 near completion.

### Ablation and sensitivity

| Development variant | P@5 | nDCG@5 | Observation |
| --- | ---: | ---: | --- |
| Frozen candidate | 0.4500 | 0.6432 | Best development candidate by nDCG |
| Remove role text | 0.3111 | 0.5571 | Largest loss |
| Remove partial mastery progression | 0.4278 | 0.6074 | Evidence helps learning-stage ordering |
| Remove downstream and advisory contribution | 0.4500 | 0.6424 | Very small effect with sparse graph |
| Remove diversity penalty | 0.4500 | 0.6432 | Mean token overlap rises from 0.2110 to 0.2271 |
| Restore initial raw-gap weight 0.15 | 0.4222 | 0.6033 | Unassessed gaps move ahead of current work |
| Increase raw-gap weight to 0.30 | 0.3889 | 0.5645 | Larger regression |

Between 0.0533 and 0.2110 lexical overlap on development, the candidate favors a more role-specific vocabulary than serving. The candidate's own penalty reduces that overlap modestly. Human assessment is needed to determine functional redundancy. Offline cosine had slightly higher development precision and zero-hit coverage than the candidate but underperformed it on the holdout. A trained ranker, difficulty model, or repeated holdout tuning would require additional trustworthy learner labels.

## Serving, runtime, and critical review

The API and Gradio integration test switched to the candidate through `PATHGRAPH_AI_NEXT_STEP_POLICY` and compared exact next steps and blocked skill maps. Live FastAPI and Gradio smoke exercised startup, extraction, plan retrieval, serialized policy, and registered Gradio handlers. Existing Gradio tests cover real registered recommendation and assessment callback processing. The default retains the strict legacy curriculum response shape and surfaces provenance hashes through `/health`. The original persona curricula retain their prior ranking and coverage under default settings. The 96-role sweep found resource links for 144/2,513 curriculum steps and 35/480 immediate options.

The complete unit, graph, integration and Gradio test run finished with **504 passes in 62.14 seconds**, including the eight new prerequisite and cross-interface cases. The local baseline's default discovery found 460 tests, and explicitly including the Gradio suite found 496 tests before adding the eight cases. Live FastAPI and Gradio smoke passed for the existing default and for the configured candidate. `pip check` reported no broken requirements.

The holdout serial request samples within each process measured serving p50 / p95 **15.24 / 46.21 ms** and candidate **16.54 / 48.25 ms**. The measurements include FastAPI parsing, resolution, generation, response validation, and the in-process client. Trials were interleaved with other local work, which affects the tails. A separate 60-request-per-policy regression timing run after the suite measured **12.97 / 19.60 ms** serving and **14.85 / 24.22 ms** candidate. Native socket smoke establishes connectivity and application behavior. Hosted latency, multitenant load and cold-start budgets remain open.

The critical review kept the gaps visible. Synthetic positives were authored against a small list of ESCO core tasks per role, so the label design can favor matching role terminology. Profiles reuse templates and share source vocabulary. The serving ranker consumes no persona labels or case identifiers. The panel was partitioned before experimentation, and the selected weights were frozen before holdout scoring. Canonical sort before blind-packet shuffling removes curriculum order from the review packet. Future blinded promotion checks compare serving, alphabetical, and gap-only on the same graph and require reviewer attestation. An authored dry run correctly leaves promotion false. An automated self-review does not constitute independent external validation.

The MDN mapping uses a concept narrower than the full ESCO domain. The hard edge is justified for PathGraph's markup-and-styling curriculum and lacks evidence across all styling environments. The remaining publisher-backed mappings stay advisory. The strict graph is too sparse to certify comprehensive learning readiness. The current serving estimate also depends on self-report and unknown proficiency from CV mentions. Assessment and BKT components have functional tests, with no longitudinal evidence of mastery prediction or improved outcomes in this mission.

## Scorecard and promotion decision

Rubric: 0–2 absent or failing, 3–4 limited prototype, 5–6 verified local functionality with important coverage or evidence gaps, 7 validated across diverse scenarios with bounded gaps, 8 independently validated for a controlled pilot, 9–10 demonstrated production quality with monitored outcomes and reliability. Overall is a holistic, evidence-limited score with ranking, prerequisite coverage, and evaluation carrying greatest weight.

| Dimension | Score | Evidence |
| --- | ---: | --- |
| Recommendation intelligence | 6/10 | Promising matched candidate gains, but misses targets and retains zero-hit failures. Default ranking remains in service. |
| Knowledge graph quality | 5/10 | ESCO layers are structurally valid. Only one evidenced edge is mandatory and most occupations have zero active checks. |
| Scientific evaluation | 6/10 | Frozen grouped split, baselines, ablations, uncertainty and raw cases. Synthetic labels and four holdout occupations limit inference. |
| Competency extraction | 6/10 | Lexical and CV paths pass functional checks. Extraction bias, corpus-level accuracy and ambiguous aliases require external validation. |
| Adaptive learning | 5/10 | Assessed evidence updates the immediate plan in Gradio. Repeated learner calibration and persistence remain unverified. |
| Learning path quality | 7/10 | Essential coverage and correct ordering across 96 cold-start roles, with sparse prerequisite and resource coverage. |
| Software engineering | 7/10 | Deterministic shared planner, typed settings, input hashes, and cross-interface regression tests. Existing contract and build verification need clean CI. |
| Runtime reliability | 7/10 | Full local tests, native socket smoke and dependency checks succeeded. Docker and hosted workload characteristics remain unverified. |
| Production readiness | 5/10 | Local release and rollback controls exist. Independent data, operational access controls, deployment and load evidence are incomplete. |
| Overall AI module | **6/10** | Verified demonstration-level implementation with unresolved ranking, graph, and independently validated pilot requirements. |

The candidate missed the development targets of 0.60 P@5 and 0.65 nDCG@5. The holdout gain is meaningful on the authored simulation but uncertain across occupations. The original DevOps zero-hit failure and the independent promotion gate remain open. Keep the existing serving policy and use the candidate for supervised comparison. No policy was promoted to the default.

## Files and reproduction

| Files | Change |
| --- | --- |
| `src/pathgraph_ai/recommenders/{next_steps,path_engine,resource_catalog}.py` | Candidate, default coefficient selection, and HTML/CSS resources |
| `src/pathgraph_ai/data/curriculum_prerequisites.csv`, `src/pathgraph_ai/domain/competency_graph.py`, `pyproject.toml` | Packaged source evidence, graph admission, validation and hashes |
| `src/pathgraph_ai/settings.py`, `src/pathgraph_ai/api/{service.py,routes/health.py}`, `src/pathgraph_ai/benchmarks/runner.py`, `lab/pipeline.py` | Consistent release and policy configuration for serving, Gradio, and benchmarking |
| `scripts/evaluate_mission4.py`, `scripts/evaluate_next_steps.py` | Synthetic replay and candidate support for blinded review |
| `tests/integration/test_source_backed_curriculum.py` | Public entry points, evidence thresholds, parity and all-role ordering |
| `reports/mission-4-*.json`, `reports/MISSION-4-EXECUTION-LOG.md` | Frozen panel, raw per-case results and execution decisions |

Run from `ai/` with the documented pinned environment, built ESCO data and the two archived MiniLM vector files present. The JSON outputs include the panel, source and vector SHA-256 digests. Run the historical baseline under the same configuration for both controls.

```powershell
$env:PYTHONPATH = 'src'
$env:PATHGRAPH_AI_INCLUDE_CURRICULUM_PREREQUISITES = 'false'
.venv/Scripts/python.exe -B run_benchmarks.py --mode serving --output-dir .pytest_cache/mission4/original
Remove-Item Env:PATHGRAPH_AI_INCLUDE_CURRICULUM_PREREQUISITES
.venv/Scripts/python.exe -B scripts/evaluate_mission4.py regression --output .pytest_cache/mission4/regression.json
.venv/Scripts/python.exe -B scripts/evaluate_mission4.py development --output .pytest_cache/mission4/development.json
.venv/Scripts/python.exe -B scripts/evaluate_mission4.py development --historical-graph --output .pytest_cache/mission4/graph-control.json
.venv/Scripts/python.exe -B scripts/evaluate_mission4.py holdout --repeats 5 --output .pytest_cache/mission4/holdout.json
.venv/Scripts/python.exe -B scripts/evaluate_mission4.py regression --inferred --historical-graph --output .pytest_cache/mission4/inferred.json
.venv/Scripts/python.exe -B scripts/evaluate_next_steps.py --candidate progression-v1 --repeats 12 --output .pytest_cache/mission4/timing.json
.venv/Scripts/python.exe -B -m pytest tests/unit tests/graph tests/integration lab/tests -q
.venv/Scripts/python.exe -B scripts/smoke_services.py
$env:PATHGRAPH_AI_NEXT_STEP_POLICY = 'progression-v1'
.venv/Scripts/python.exe -B scripts/smoke_services.py
Remove-Item Env:PATHGRAPH_AI_NEXT_STEP_POLICY
.venv/Scripts/python.exe -B -m pip check
```

The container build from the repository root hit access denied on the Docker Buildx lock. The direct engine retry found the `dockerDesktopLinuxEngine` named pipe missing. Image build and container smoke remain unverified. Render configuration and package-data inclusion were checked in source. The worktree had pre-existing trailing whitespace in a historical benchmark report. Mission 4's tracked-file changes passed `git diff --check` within the changed paths. No changes were pushed or deployed.

Autonomous decisions were to freeze the synthetic split by occupation, distinguish the fixed-five ceiling from relative rank quality, use one mandatory source mapping and three advisory mappings, add a capped text-diversity penalty, remove raw gap from the candidate after development, and retain the default policy. Existing code, data and unrelated working-tree changes were preserved.

## Next actions

1. Collect independently graded, blinded next-study judgments across career transitions and learner levels. Include Data Scientist and Cloud DevOps failures and record the intended practical track. Use `scripts/evaluate_next_steps.py --candidate progression-v1 --prepare-blind --cases <requests.json> --output <packet.json>` to freeze the real panel before scoring.
2. Expand reviewable prerequisites and resources per occupation, especially cloud and data, with domain reviewers validating ESCO concept granularity and threshold assumptions. Measure learner progression after the selected next step.
3. Run the Docker build and smoke on a runner with an active engine. Validate hosted latency, operational monitoring, and data and access controls before exposing a pilot.
