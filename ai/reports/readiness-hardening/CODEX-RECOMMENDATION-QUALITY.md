# PathGraph recommendation quality · Mission 3

**Decision on 25 November 2026:** retain `serving-v1` as the default. The strongest reviewed-graph experiment, `occupation-text-gap-v1`, raised first-step agreement from 0/5 to 2/5, Precision@5 from 0.2800 to 0.3200, and nDCG@5 from 0.2581 to 0.3434. It preserved all 145 graph-derived essential gaps. The result earns **6/10 for recommendation quality** and **5/10 for production readiness**.

## Frozen evaluation protocol

Recorded before ranking changes on 25 November 2026. The five existing personas are a regression panel. Their labels remain outside serving and are excluded from feature construction and coefficient selection.

- Compare the historical curriculum prefix, the serving order restricted to currently eligible skills, an essential-first alphabetical baseline, and the experimental ranking on the same requests. Keep the reviewed-only graph, uncapped curriculum, three optional targets, and a prerequisite proficiency threshold of 0.50. Repeat next-step comparisons with the existing inferred graph as a separate stress test.
- Candidate coefficients are fixed before evaluation. Compare the full policy with one-at-a-time removal of text relevance, ESCO specificity, gap and unlock impact. Use equal persona weighting, binary first-step agreement, fixed-denominator P@5 and binary nDCG@5. Report all ablations regardless of outcome.
- Measure scheduled ESCO essential gaps and authored essential gaps separately. Count every direct active edge entering a scheduled step, including edges satisfied by prior mastery, and independently check every displayed starter. Report zero denominators as untested. Measure catalogue hits for first steps, top five and the whole curriculum. Record per-role length and warm serial ASGI latency.
- Promotion and the 8/10 quality gate require an independent, blinded holdout spanning at least five occupations with at least five new learner cases each. Candidate must gain at least 0.10 absolute macro nDCG@5 over both serving and alphabetical on the same eligibility graph, with paired 95% bootstrap lower bounds above zero, no macro P@5 or first-step drop, and no per-occupation nDCG@5 loss exceeding 0.10. Require full essential coverage, zero active-edge and starter violations, checked edges across every evaluated occupation, and warm p95 no higher than the larger of 1.25× serving or serving + 5 ms. Hosted performance, identity and persistence are assessed separately.

| Frozen input | SHA-256 |
| --- | --- |
| Authored personas source | a4b8c43ea5c401e0c9c11627da862da2cb2d1eab73e67d4bb24f4e06666c0d77 |
| Prerequisite seed | e2b453b8a98616e43409c4bbb4f38ecf7440efd7300bb02f60f1ebc907b38b58 |
| Processed dataset manifest | 0f381c36ae5f6c531bbfe3ef03c48085a43a14726568779b3f104372e855fd5f |
| Pre-change planner file | 89138369bb521941ff8266c4e000fd87fbe040060e4d11413c4fd88817c944f1 |

## Baseline and root causes

The original serving benchmark reproduced Precision@5 **0.2800**, nDCG@5 **0.2581**, MAP **0.2736**, and **0/0** active-edge violations/checks. The five curricula covered 145/145 graph-derived essential gaps and 22/22 authored essential gaps. The worktree already included Mission 2 assessment and API changes. The starting Git HEAD was `df7a7e70cc2d0eff03e5b12ddd631af6b8d76097` on `feat/ai-final-review`.

| Type | Observed cause and consequence |
| --- | --- |
| Ranking policy | Missing essential skills generally have identical gap and evidence weights. With no active edges, global ESCO versatility settles many ties. Software Developer led with “perform scientific research” and Software Tester with “address problems critically.” |
| Ranking policy | Data Scientist led with “speak different languages,” followed by project management and scientific research. Mathematical modelling and data mining missed the first five. Cloud DevOps Engineer led with “JavaScript,” which ESCO treats as essential and links to 40 computing occupations. The persona’s cloud monitoring and cloud security skills missed the first five. Both personas scored zero top-five hits. |
| Implementation | The Gradio summary took the first curriculum item as the immediate recommendation. Extending that approach to the first five can include steps made eligible by earlier scheduled work. The existing prerequisite flag describes curriculum order, so the plan needed a separate current-readiness check. |
| Data and labels | The reviewed-only graph admitted no strict edges. The inferred seed has an unreviewed provenance trail. The authored labels capture particular transitions and are sparse, especially against the 63-step Data Scientist plan. They cannot settle which of all ESCO essentials is best for a real learner. |
| Data | Only 14/160 curriculum steps had catalogue links. Presence of a link measures coverage, with educational usefulness still requiring validation. |

## Implementation

- `PathEngine.recommend_plan` evaluates learner evidence and gaps once, builds the essential closure and budgeted optional curriculum, then separately ranks up to five scheduled skills whose active direct prerequisites are satisfied by current evidence. The full plan reports every scheduled skill's currently unmet direct prerequisites. A starter reports skills for which it is the last unmet direct prerequisite. Curriculum and starter rankings have deterministic URI tie-breaking.
- `POST /v1/recommendation-plan` exposes both decisions. `POST /v1/recommendations` retains the existing strict response schema and curriculum ordering. `POST /api/v1/learning-path/generate` remains the separate direct sequencer for a supplied skill list. Gradio's registered recommendation and assessment events share the planner. “Study now” shows ranked eligible options and resource availability, and the full plan names the prerequisites still to complete.
- Public estimates remain self-reported. Unknown CV matches keep a separate source and cannot satisfy a prerequisite. Conflicting numeric reports use the lower level. An assessment estimate in the Gradio session takes precedence over a self-report on the same skill. The reason includes the evidence type and gap, and the assessment callback compares the immediate recommendation before and after scoring.
- `serving-v1` filters the existing curriculum order for readiness. `alphabetical-v1` is the offline essential-first baseline. `occupation-gap-v1` ranks within the essential/prerequisite tier first, then uses 0.60 ESCO occupation/skill text overlap, 0.20 ESCO reuse and occupation-link frequency, 0.15 proficiency gap and 0.05 effect on immediately unlockable essential work. These coefficients were fixed before the comparison. The `occupation-text-gap-v1` experiment exposes the pre-specified specificity ablation without renormalising or adjusting the other coefficients. It has the strongest reviewed-graph authored results of the pre-specified variants. This is a regression-panel observation.
- Prerequisite admission is independent of ranker choice. Existing inferred edges retain their original flags and reviewer gaps. ESCO taxonomy and association links do not establish strict instructional prerequisites. The response carries a path-level check count and Gradio reports a zero count explicitly.
- Added five exact-ID catalogue mappings after verifying publisher scopes. The links are introductions or references. Their inclusion does not certify complete coverage of an ESCO competency or suitability for a learner's level. [Mathematical modelling](https://www.siam.org/publications/reports/guidelines-for-assessment-and-instruction-in-mathematical-modeling-education/) · [Machine learning](https://scikit-learn.org/stable/getting_started.html) · [Cloud security and compliance](https://aws.amazon.com/compliance/shared-responsibility-model/) · [Cloud monitoring and reporting](https://docs.cloud.google.com/monitoring/docs/monitoring-overview) · [ICT security standards](https://www.iso.org/standard/27000)

## Matched application results

Each rank cell shows **first-step hit rate / Precision@5 / nDCG@5**. A hit is agreement with an authored relevance label. Individual cases have one learner per occupation. The five top-five denominators are fixed at five. The curriculum metrics count ESCO essential gaps and every incoming active edge on a scheduled skill. Authored essentials were 22/22 in every policy and graph mode.

### Reviewed-only graph

| Occupation | Serving | Alphabetical | Full candidate | Text and gap candidate |
| --- | --- | --- | --- | --- |
| Software Developer | 0.00 / 0.40 / 0.3836 | 0.00 / 0.20 / 0.1696 | 0.00 / 0.20 / 0.2140 | 0.00 / 0.40 / 0.3452 |
| Software Tester | 0.00 / 0.80 / 0.6608 | 0.00 / 0.40 / 0.3601 | 0.00 / 0.80 / 0.6608 | 1.00 / 0.80 / 0.7860 |
| Data Scientist | 0.00 / 0.00 / 0.0000 | 0.00 / 0.00 / 0.0000 | 0.00 / 0.00 / 0.0000 | 0.00 / 0.20 / 0.1952 |
| Cloud DevOps Engineer | 0.00 / 0.00 / 0.0000 | 0.00 / 0.40 / 0.5307 | 0.00 / 0.00 / 0.0000 | 0.00 / 0.00 / 0.0000 |
| ICT Security Technician | 0.00 / 0.20 / 0.2463 | 0.00 / 0.20 / 0.1952 | 1.00 / 0.20 / 0.3904 | 1.00 / 0.20 / 0.3904 |
| **Macro mean** | 0.00 / 0.28 / 0.2581 | 0.00 / 0.24 / 0.2511 | 0.20 / 0.24 / 0.2530 | 0.40 / 0.32 / 0.3434 |

Each policy cell below shows **first / top-five resource matches · p95 ms**. First-step match counts are out of one per role and five overall. Top-five match counts are out of five per role and 25 overall. The four policies return identical curricula for each case.

| Occupation | Essentials covered | Violations / checked edges | Curriculum resource links / steps | Serving | Alphabetical | Full candidate | Text and gap candidate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Software Developer | 22/22 | 0/0 | 2/25 | 0 / 0 · 11.63 | 0 / 1 · 10.60 | 0 / 0 · 12.17 | 0 / 1 · 11.76 |
| Software Tester | 8/8 | 0/0 | 4/11 | 0 / 1 · 9.71 | 0 / 2 · 9.91 | 1 / 2 · 10.71 | 1 / 2 · 10.27 |
| Data Scientist | 60/60 | 0/0 | 2/63 | 0 / 0 · 13.38 | 0 / 0 · 13.76 | 0 / 0 · 16.72 | 0 / 0 · 15.37 |
| Cloud DevOps Engineer | 22/22 | 0/0 | 6/25 | 1 / 3 · 9.32 | 0 / 3 · 12.71 | 1 / 1 · 10.76 | 1 / 2 · 12.19 |
| ICT Security Technician | 33/33 | 0/0 | 4/36 | 0 / 0 · 13.80 | 0 / 0 · 13.27 | 1 / 1 · 12.74 | 1 / 1 · 13.27 |
| **Overall** | 145/145 | 0/0 | 18/160 | 1 / 4 · 12.71 | 0 / 6 · 13.27 | 3 / 4 · 14.79 | 3 / 6 · 14.01 |

Warm aggregate p50 / p95 in milliseconds were serving 9.18 / 12.71, alphabetical 9.50 / 13.27, full candidate 10.08 / 14.79, text and gap candidate 9.87 / 14.01.

The reviewed graph returned zero active checks for all five curricula. Matched resource coverage increased from 14/160 (8.75%) before the changes to 18/160 (11.25%). Five links were added, and four of those skills occurred in these reviewed-graph curricula.

### Inferred graph stress test

| Occupation | Serving | Alphabetical | Full candidate | Text and gap candidate |
| --- | --- | --- | --- | --- |
| Software Developer | 1.00 / 0.20 / 0.3392 | 0.00 / 0.40 / 0.3836 | 0.00 / 0.20 / 0.1696 | 0.00 / 0.20 / 0.1696 |
| Software Tester | 0.00 / 0.80 / 0.6608 | 0.00 / 0.40 / 0.3601 | 0.00 / 0.80 / 0.6608 | 1.00 / 0.80 / 0.7860 |
| Data Scientist | 0.00 / 0.00 / 0.0000 | 0.00 / 0.00 / 0.0000 | 0.00 / 0.00 / 0.0000 | 0.00 / 0.20 / 0.1681 |
| Cloud DevOps Engineer | 0.00 / 0.00 / 0.0000 | 0.00 / 0.40 / 0.5307 | 0.00 / 0.00 / 0.0000 | 0.00 / 0.00 / 0.0000 |
| ICT Security Technician | 0.00 / 0.00 / 0.0000 | 0.00 / 0.20 / 0.1952 | 0.00 / 0.00 / 0.0000 | 0.00 / 0.00 / 0.0000 |
| **Macro mean** | 0.20 / 0.20 / 0.2000 | 0.00 / 0.28 / 0.2939 | 0.00 / 0.20 / 0.1661 | 0.20 / 0.24 / 0.2247 |

Each policy cell below shows **first / top-five resource matches · p95 ms**. First-step match counts are out of one per role and five overall. Top-five match counts are out of five per role and 25 overall. The four policies return identical curricula for each case.

| Occupation | Essentials covered | Violations / checked edges | Curriculum resource links / steps | Serving | Alphabetical | Full candidate | Text and gap candidate |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Software Developer | 22/22 | 0/35 | 2/33 | 0 / 0 · 12.38 | 0 / 0 · 13.50 | 0 / 0 · 12.21 | 0 / 0 · 16.09 |
| Software Tester | 8/8 | 0/3 | 2/13 | 0 / 1 · 13.24 | 0 / 2 · 9.75 | 1 / 2 · 10.89 | 1 / 2 · 10.55 |
| Data Scientist | 60/60 | 0/15 | 2/68 | 0 / 0 · 14.50 | 0 / 0 · 14.16 | 0 / 0 · 15.95 | 0 / 0 · 19.19 |
| Cloud DevOps Engineer | 22/22 | 0/12 | 6/35 | 0 / 2 · 10.57 | 0 / 3 · 13.08 | 1 / 1 · 13.54 | 1 / 2 · 12.89 |
| ICT Security Technician | 33/33 | 0/26 | 4/45 | 0 / 0 · 16.49 | 0 / 0 · 14.43 | 0 / 0 · 13.06 | 0 / 0 · 15.94 |
| **Overall** | 145/145 | 0/91 | 16/194 | 0 / 3 · 13.74 | 0 / 5 · 14.05 | 2 / 3 · 14.25 | 2 / 4 · 16.72 |

Warm aggregate p50 / p95 in milliseconds were serving 10.10 / 13.74, alphabetical 10.11 / 14.05, full candidate 10.90 / 14.25, text and gap candidate 10.55 / 16.72.

Mean curriculum length rose from 32.0 to 38.8 when inferred constraints added prerequisites or changed optional selection. All study-now policies had zero starter violations in 25 suggestions each. Treating the historical curriculum prefix as current study options surfaced seven blocked suggestions out of 25. The stress run checks enforcement of the inferred graph and leaves its instructional accuracy open.

### Signal ablations

| Policy change from the full candidate | Reviewed first / P@5 / nDCG@5 | Inferred first / P@5 / nDCG@5 |
| --- | --- | --- |
| Full candidate | 0.20 / 0.24 / 0.2530 | 0.00 / 0.20 / 0.1661 |
| Remove text overlap | 0.40 / 0.24 / 0.3015 | 0.40 / 0.20 / 0.2676 |
| Remove ESCO frequency and reuse | 0.40 / 0.32 / 0.3434 | 0.20 / 0.24 / 0.2247 |
| Remove learner gap | 0.20 / 0.24 / 0.2530 | 0.00 / 0.20 / 0.1661 |
| Remove immediate unlock impact | 0.20 / 0.24 / 0.2530 | 0.00 / 0.20 / 0.1614 |

Specificity reduced macro nDCG@5 in both graph modes when added to the text and gap candidate. Removing text from the full candidate also improved scores on both graphs. The ablations leave the independent contribution of text in the reduced policy unresolved. Removing gap did not move the five-persona top fives under the full candidate. Assessment regression tests exercise larger proficiency changes. Unlock impact had no opportunity to act on the reviewed-only graph and a small nDCG effect in the inferred stress run.

The text and gap candidate moved Software Tester from “address problems critically” to “levels of software testing,” put Data Engineering third for Data Scientist, and put ICT security standards first for ICT Security Technician on the reviewed graph. Software Developer lost 0.0384 nDCG@5 versus serving. Cloud DevOps still had zero top-five hits, while the alphabetical comparator surfaced cloud monitoring and cloud security. With inferred constraints, the candidate lost to alphabetical in macro nDCG@5 and had zero Security Technician hits.

Local latency was measured on Windows 11 with CPython 3.13.7 across 25 warm serial requests per persona and policy. Policy order was interleaved. The workload ran through FastAPI parsing, resolution, planning and serialization with an in-process ASGI client. The legacy-prefix metrics reuse the serving request and clock. CI, live transport and deployed latency remain unmeasured for this revision.

## Reproducibility

The data inputs are ESCO v1.2.1 English and graph 1.0.0. The processed build's files match the dataset manifest. The evaluator records policy and source digests, graph hashes, the pinned settings below, and a separate fingerprint for the authored judgement sets.

| Artifact | SHA-256 |
| --- | --- |
| occupations.json | `af38fc44aa72cea2e64ce529a9d2060dfbe72ae12dd9ae96e4152c0d9f1b8759` |
| skills.json | `d91ec75d8f6d34e5821c7d2e6614e6f42847d368047c40c3bebdcad93e27cc4d` |
| occupation_skill_edges.json | `fecdc04c68de78983a81b4971f13e824a49fb8f138a6597a20771dcbe8dbdf12` |
| skill_hierarchy.json | `11901c85b58a7e3c0bda9c2cc448c99837dc8474a9ea0484c888c2fd87cd5d4f` |
| skill_associations.json | `1472b1b2dda23f186f516244864a195453b9ddc693d72cbe807d7cfe22cc8e1e` |
| prerequisites.csv | `e2b453b8a98616e43409c4bbb4f38ecf7440efd7300bb02f60f1ebc907b38b58` |
| Canonical authored requests | `43f19831ea544e8109b38d07e96b88d34cd51be273deb553717f81c57834ab24` |
| Authored binary and essential labels | `2220f7c7dbc15f2e424f83593c2eccd4b43510cf42167ac98f80d9d6ff8b3992` |
| Next-step policy source | `ab9bf3ac2a000fa3a6ae9eea3a79a4ee83583c7b16591d3fbdc5bbea8074049e` |
| Evaluation source | `236e0cde88d29800963ef0a7ccd7e2e5e11060de0fea36c8450d3d667cd149a1` |
| Resource catalogue source | `fd3a09148f6c20b8a9011e335bcd2fecc8b0b454eae31de5cbfbb7cd0facaf28` |


The replay used essential and optional targets of 0.75 and 0.50, requirement weights of 1.0 and 0.4, and assumed and self-reported confidence of 0.3 and 0.5. It used essential-first sequencing, a three-skill optional target budget and no curriculum length cap. The prerequisite mastery threshold was 0.50. No model weights, benchmark labels, dependency pins or graph source files were changed. The service and evaluator use the installed CPU dependencies. FastAPI 0.158.2, Gradio 6.31.0, Pydantic 2.13.5, NetworkX 3.7 and HTTPX 0.28.1 were used. `pip check` reported no broken requirements. A deployment advisory scan and base-image digest verification remain open.

Run from `ai/` with the existing environment and pinned dependencies. On a socket-enabled runner, the same application checks use the normal commands below.

```powershell
.venv/Scripts/python.exe -B run_benchmarks.py --mode serving --output-dir .pytest_cache/mission3/before
.venv/Scripts/python.exe -B scripts/evaluate_next_steps.py --output .pytest_cache/mission3/reviewed-final.json --repeats 25 --candidate occupation-text-gap-v1
.venv/Scripts/python.exe -B scripts/evaluate_next_steps.py --output .pytest_cache/mission3/inferred-final.json --inferred --repeats 25 --candidate occupation-text-gap-v1
.venv/Scripts/python.exe -B -m pytest tests/unit tests/graph tests/integration lab/tests -q --basetemp .pytest_cache/mission3/verified -o faulthandler_timeout=35
.venv/Scripts/python.exe -B scripts/smoke_services.py
.venv/Scripts/python.exe -B -m pip check
```

The local ASGI measurements and full test run used `$env:PYTHONPATH='src;.'`, D: for `TEMP` and `TMP`, and `NO_PROXY=localhost,127.0.0.1`. The exact local commands prefixed the evaluator arguments with `.venv/Scripts/python.exe -B .pytest_cache/mission3/in_process.py scripts/evaluate_next_steps.py` and the test arguments with `.venv/Scripts/python.exe -B .pytest_cache/mission3/in_process.py pytest`. The temporary launcher provided a thread-event-backed, in-process asyncio wake-up for this restricted runner. It retained actual FastAPI lifespan, request validation, routing, worker dispatch and response serialization, and actual Gradio event preprocessing and postprocessing. It used no transport or app stubs and made no product configuration changes.

**496 tests passed in 61.55 seconds** across unit, graph, integration and lab suites. The service regression exercises the real ESCO prerequisite graph with missing, unknown and conflicting learner evidence. It checks plan ordering, essential retention, candidate eligibility and parity with the legacy response. The Gradio regression runs the role-load and recommendation events through native Blocks processing. Assessment tests replay opposite score histories and check duplicate attempts, session boundaries, reset and CV evidence retention.

A separate replay through the Gradio pipeline used the five demo questions for Software Developer with `occupation-text-gap-v1`. Engineering Principles proficiency and gap moved from unknown and 0.7500 to 0.4333 and 0.3167 after five correct answers, and to 0.1616 and 0.5884 after five incorrect answers. The curriculum changed across the two histories. All three runs returned the same first five eligible skills, led by Develop Software Prototype. These histories demonstrate evidence propagation. They provide no evidence of improved immediate recommendation adaptation under the candidate.

## Independent evaluation workflow

Prepare new de-identified learner requests keyed by case ID in `cases.json`, each using the same structure as the public recommendation request. Use canonical ESCO skill IDs and labels only, include the transition-relevant known levels, and use case IDs that identify no learner. Before review, select one fixed policy for the promotion gate. A separate reviewer marks each shuffled eligible skill `true` if it is a good immediate next step for the given learner and `false` otherwise. The packet exposes no policy outputs, rank positions or scores. Keep independent reviewers separate from policy development and record inter-rater agreement if multiple reviewers are available.

```powershell
.venv/Scripts/python.exe -B scripts/evaluate_next_steps.py --candidate occupation-text-gap-v1 --cases cases.json --prepare-blind --output blind.json
.venv/Scripts/python.exe -B scripts/evaluate_next_steps.py --candidate occupation-text-gap-v1 --cases cases.json --review reviewed.json --output held-out-result.json --repeats 25
```

The scorer binds reviews to the graph, policy and case fingerprints, and rejects duplicate profiles, authored cases, incomplete judgements and changed eligible sets. It evaluates the pre-registered policy against both controls with occupation-stratified paired resampling. Relevance judgements are only used by the evaluator, and the independence field records reviewer attestation. The published regression panel was available during development. It supplies no independent promotion evidence.

A one-case synthetic workflow run verified packet creation, full-pool scoring, and rejection at the panel-size and prerequisite gates. Independent judgements were unavailable for this report.

## Operational verdict and rollback

The candidate's authored macro nDCG@5 gains were **+0.0853 vs serving** and **+0.0923 vs alphabetical** on the reviewed graph. Both fall below the predeclared +0.10 promotion threshold. Matched local p95 was 14.01 ms versus 12.71 ms for serving, within the 17.71 ms local allowance. The 6/10 quality score reflects complete curricula, clearer start eligibility and a measured first-step gain with modest top-five agreement. Cloud DevOps still has no relevant top-five hit, the inference stress result loses to a simple baseline, and reviewed prerequisite coverage and independent holdout evidence are missing. Those deficits prevent 8/10.

The 5/10 production-readiness score reflects verified software paths with the following deployment gates still open.

| Area | Evidence and remaining gate |
| --- | --- |
| Learner identity and persistence | Gradio keeps assessment state per session. Public API calls remain anonymous and accept self-reports. Durable assessment storage, authenticated ownership and transaction semantics across workers require an integrated deployment. |
| Privacy and logs | The planner keeps learner evidence local to the call. Gradio retains recognised canonical skill IDs across a refresh and consumes the uploaded text file. The API emits policy version and aggregate counts for submitted skills, unresolved skills, curriculum steps, starters and checked edges. It does not log CV text, skill claims or assessment answers in those events. Hosted access and retention settings remain unverified. |
| Live smoke | `scripts/smoke_services.py` reached its FastAPI readiness timeout because Windows denied the loopback connection with WinError 10013. A direct probe reproduced the denial after bind and listen succeeded. The environment prevented testing live Gradio transport in that command. |
| CI and container | The root verification workflow invokes the Python suites and the updated live smoke script. `gh run list --repo CS-U-G/PathGraph --branch feat/ai-final-review --limit 3 --json status,conclusion,headSha,url` could not connect to the GitHub API. `docker build -f Dockerfile -t pathgraph-ai:mission3 ..` hit Docker buildx permissions, and `docker version` showed daemon access denied. Neither CI execution nor an image smoke was verified for this revision. |
| Hosted verification | Hosted identity, deployment artifact, performance and load capacity remain unverified for this revision. |

For an experimental release, set `PATHGRAPH_AI_NEXT_STEP_POLICY=occupation-text-gap-v1` and restart the target process. Roll back with `PATHGRAPH_AI_NEXT_STEP_POLICY=serving-v1` or by clearing the variable and restarting. The existing v1 curriculum response is stable across both settings. Keep inferred prerequisite admission separate. Git HEAD and the index were preserved. No push, pull request or merge was performed.
