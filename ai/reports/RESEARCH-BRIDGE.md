# PathGraph research bridge

26 November 2026

## Assessment

This pass strengthens evidence handling and changes what the default planner will treat as ready to study. Graph release 1.2.0 adds statistics as a prerequisite for statistical modeling, carries cloud familiarity as advisory preparation for cloud deployment, and adds learning resources for both areas. FastAPI and Gradio now withhold proficiency from fuzzy matches until a learner supplies an exact skill label or canonical ID.

The new reciprocal rank fusion policy is available for local experiments. It improves on the serving baseline on the 24-case synthetic replay, but loses to the Mission 4 progression candidate and regresses on the five original personas. Keep `serving-v1` as the default. Overall quality remains **6/10**. Local demonstration is ready. Pilot and production readiness still require external learner judgments and broader graph coverage.

## What the research changed

| Source | Finding and PathGraph decision |
| --- | --- |
| [LIGHT](https://chatgpt.com/library?file_id=libfile_9bf475acca008191b087062e9a591076&account_id=personal) | Separates topology-informed candidate generation from learning-path optimization. Experiments estimate learning gain with trained simulators. PathGraph ranks after mandatory eligibility checks and reports agreement with relevance labels. |
| [Exploiting Cognitive Structure for Adaptive Learning](https://chatgpt.com/library?file_id=libfile_b644705b4ed88191830a6f79950311dc&account_id=personal) and [preprint](https://chatgpt.com/library?file_id=libfile_9bf90c238f248191976e77c4ea50f723&account_id=personal) | The two files describe the same CSEAL work. Cognitive structure combines knowledge state with a concept graph. Its sequential policy depends on response trajectories and learner environments. Current partial mastery remains an interpretable scoring signal, with longitudinal learning gain unevaluated. |
| [Set-to-Sequence Ranking-Based Concept-Aware Learning Path Recommendation](https://chatgpt.com/library?file_id=libfile_6f4d37ce01048191af75a58ebd46f127&account_id=personal) | Learner history, goal and candidate concepts jointly inform ordering. Feedback comes from knowledge tracing and simulated learning. PathGraph can test candidate ordering today and needs assessed learner trajectories to evaluate knowledge-tracing-driven sequencing. |
| [LectureBank](https://chatgpt.com/library?file_id=libfile_e4821b7639048191bd2d0c6c154eaeca&account_id=personal) | Directional prerequisite annotations from two domain annotators represent evidence about course topics. Its NLP curriculum does not supply general ESCO career dependencies. PathGraph uses publisher syllabi and exact concept mappings for graph admission. |
| [Heterogeneous Graph Neural Networks for Concept Prerequisite Relation Learning](https://chatgpt.com/library?file_id=libfile_4366059138c08191836d5a77cb47dd18&account_id=personal) | Graph relations among learning objects supply evidence beyond concept similarity. Domain transfer performance varies. PathGraph can use educational document links for candidate discovery while retaining individual provenance and direction checks. |
| [Predicting Prerequisite Relations for Unseen Concepts](https://chatgpt.com/library?file_id=libfile_00ca86a5b8c48191b2361c4fb115ab2a&account_id=personal) | Concept-held-out evaluation tests transfer more rigorously than random splits of graph edges that share nodes. Text and graph signals complement one another. Future dependency prediction should hold out whole concept clusters. |
| [LECDPR](https://chatgpt.com/library?file_id=libfile_26c401ef15848191979397bd0681114e&account_id=personal) | Concept descriptions and directed document relations can complement one another in candidate prediction. Reported accuracy, F1 and AUC characterize benchmark classification. No predicted edge entered the mandatory graph. |
| [BEIR](https://chatgpt.com/library?file_id=libfile_875a7c0c82bc81918701e955b37d02af&account_id=personal) and [BEIR code](https://chatgpt.com/library?file_id=libfile_a8efafa94414819194db2410d1020fc4&account_id=personal) | BM25 is a meaningful baseline for cross-domain retrieval and dense models vary by dataset. The ZIP supplies the framework and example evaluation code. Added role BM25 and tiered MiniLM comparisons using the same ready candidates and explicitly tracked relevance sets. |
| [Reciprocal Rank Fusion](https://chatgpt.com/library?file_id=libfile_ff86b82343648191a29ff7503348650d&account_id=personal) | Combining ranks avoids treating unlike raw scores as comparable. Tested lexical and semantic rank fusion with a smaller third vote from prior learning and prerequisite unblocking. |
| [RankNet, LambdaRank and LambdaMART](https://chatgpt.com/library?file_id=libfile_9492930522bc8191a2e04cf28b84e5a8&account_id=personal) | Learning-to-rank can optimize useful pair ordering within a query group using judgments. The current pilot has no independent rank labels to train and evaluate such a model. |
| [Are We Really Making Much Progress?](https://chatgpt.com/library?file_id=libfile_1a0850000eec8191908f8c3ec7d2489b&account_id=personal) | Reproduction showed that strong simple baselines often beat elaborate recommenders. Retained gap-only, lexical-only, cosine-only, default and progression comparisons. Gap-only still wins the five authored regression cases. |
| [SkillSpan](https://chatgpt.com/library?file_id=libfile_3c230b3600088191900b1ba702392f43&account_id=personal) and [Entity Linking in the Job Market Domain](https://chatgpt.com/library?file_id=libfile_dcd778aadf088191b572d46c9c984eb6&account_id=personal) | Span detection and canonical linking have separate error modes. Explicit NIL labels distinguish unsupported links. The new harness reports annotated-span linking and sentence-level agreement separately, with crosswalk failures separate from NIL. |
| [Extreme Multi-Label Skill Extraction](https://chatgpt.com/library?file_id=libfile_88a1e78cae588191a069180c2243df6e&account_id=personal) and [benchmark ZIP](https://chatgpt.com/library?file_id=libfile_67781ebddf2c8191a0c79334730ba80f&account_id=personal) | Contrastive encoders trained on synthetic job-ad paraphrases can improve linking of implicit skills. The test files provide human-labeled external checks for job text. We used both provided partitions and did not train a model with the labels. |
| [JobEd](https://chatgpt.com/library?file_id=libfile_7e2abe49c6d88191b445c1cd72b7e701&account_id=personal) | The notebooks construct an uncertain education and labor-market graph. The archive includes 123,991 extracted job-skill entries and three extraction passes over 10,180 course IDs. Extracted co-occurrence can support resource-retrieval experiments. It does not provide directional learner prerequisites or judged next steps. |
| [PathGraph project draft](https://chatgpt.com/library?file_id=libfile_33b84c033548819180b2004519a5da93&account_id=personal) | Objectives O3–O7 call for gap analysis, prerequisite ordering, similarity-ranked candidates, resources and evaluation. This patch expands graph and resource coverage and trials hybrid scoring for immediate study options. Full similarity-ranked candidate paths and learner-outcome evaluation remain distinct deliverables. |

## Recommender experiment

`hybrid-rrf-v1` runs on ready skills within the essential and optional tiers. It ranks existing ESCO labels and descriptions by BM25, scores compatible archived MiniLM vectors by cosine, and fuses ranks with offset 10. The title contributes additional lexical weight. The readiness vote has weight 0.25 and uses confidence-weighted partial proficiency and mandatory downstream work. Prerequisite checks and curriculum coverage stay in the planner. The configured policy validates its embedding pair at startup. The bundled historical vectors share model name and dimensions but do not record an immutable model revision. Replay hashes identify the exact assets used.

| Policy | Development P@5 / nDCG@5 | 24-case replay P@5 / nDCG@5 | Original personas P@5 / nDCG@5 |
| --- | ---: | ---: | ---: |
| Serving | 0.2278 / 0.4184 | 0.1500 / 0.3593 | 0.2800 / 0.2581 |
| BM25 over ready tiers | 0.3222 / 0.4978 | 0.1583 / 0.2798 | 0.2400 / 0.2439 |
| MiniLM over ready tiers | 0.4556 / 0.6663 | 0.2667 / 0.4143 | 0.2000 / 0.1997 |
| Fusion without readiness vote | 0.4222 / 0.6177 | 0.2500 / 0.3518 | 0.2000 / 0.2323 |
| Full fusion | 0.4444 / 0.6524 | 0.3083 / 0.4342 | 0.2000 / 0.2323 |
| Mission 4 progression | 0.4500 / 0.6432 | 0.4083 / 0.5657 | 0.3200 / 0.3552 |
| Gap-only | 0.1944 / 0.3007 | 0.1083 / 0.2413 | 0.4000 / 0.4419 |

The 24-case panel was already examined in Mission 4. Its results are an occupation replay using the existing provisional synthetic judgments. It is not a new independent holdout. The fusion-to-progression paired nDCG difference interval was **[-0.2949, 0.0360]**. The readiness vote raised replay nDCG@5 from 0.3518 to 0.4342, while fusion remained below progression. Full fusion had six zero-hit replay cases, compared with two for progression. It missed the original Cloud DevOps and Data Scientist personas. The ranker preserved all 733 essential gaps and had zero hard-prerequisite violations on the replay's five checks. Local ASGI p95 was 46.98 ms for serving, 48.83 ms for progression and 46.70 ms for fusion. Runs overlapped with local verification, which limits latency conclusions.

The Data Scientist miss begins with establishing data processes, presenting data visually, and general data science. The learner's ML transition needs specific modelling and analytical work. The Cloud DevOps miss begins with generic DevOps, cloud deployment, and developing with cloud services. The authored learner's next tasks focus on monitoring and compliance. Both failures illustrate how a role description can retrieve valid curriculum topics while omitting the learner's intended track.

## External evaluation and evidence integrity

The reproducible external evaluator reads the supplied dataset ZIP in place. It exact-maps ESCO 1.1.0 annotations to the current 1.2.1 preferred names or unambiguous aliases and counts missing crosswalks. Gold-span linking evaluates the same mentions with exact-only and fuzzy-enabled resolution. Sentence evaluation compares extracted canonical IDs against the available mapped labels and records sentences rejected by production text validation. An unannotated prediction may be valid, so sentence agreement gives a limited result.

| Test subset | Mapped positive spans | Exact link precision / recall | Fuzzy link precision / recall | Sentence label F1 |
| --- | ---: | ---: | ---: | ---: |
| TECH | 601 | 0.8865 / 0.2080 | 0.8466 / 0.2296 | 0.3636 |
| HOUSE | 558 | 0.8630 / 0.1129 | 0.7788 / 0.1452 | 0.2351 |
| TECHWOLF | Sentence labels only | — | — | 0.2134 |

The test sets include 165 positive annotation rows without an exact release crosswalk across the three subsets. The external data are job postings. These results quantify job-text linking and cannot establish CV extraction accuracy or learner mastery. The fuzzy resolver raises recall slightly while lowering precision. For example, the fuzzy link for `statstics | 0.80` now leaves proficiency unknown and statistical modeling blocked. An exact `statistics | 0.80` claim clears that gate. The approximate concept remains a suggestion, and plan metadata records the pending proficiency claim.

## Graph and resource coverage

Georgia Tech's statistical modeling and regression syllabus explicitly requires grounding in statistics and probability. PathGraph's source mapping links the ESCO statistics competency to statistical modeling techniques. This edge applies to study readiness in the packaged curriculum. The numeric proficiency threshold remains a PathGraph convention. Microsoft Learn's Azure deployment path recommends resource-management familiarity. It is narrower than the general ESCO cloud competency, so that mapping is advisory. Added publisher resources for statistics, regression techniques, and cloud deployment. [Georgia Tech syllabus](https://syllabus.gatech.edu/sites/default/files/2026-03/ISyE%206414%20Syllabus%20Fall%202026_0.pdf) · [Microsoft Learn prerequisite](https://learn.microsoft.com/en-us/training/paths/deploy-manage-resource-manager-templates) · [Penn State Statistics](https://online.stat.psu.edu/stat500/) · [Penn State Regression](https://online.stat.psu.edu/stat501/) · [Azure deployment tutorial](https://learn.microsoft.com/en-us/training/modules/create-azure-resource-manager-template-vs-code/)

There are now **two strict and four advisory edges**. Cold starts across all 96 occupations produced 2,513 scheduled steps and 480 ready options. Five occupations exercised a hard edge, compared with four in Mission 4. There were zero triggered prerequisite violations and full essential coverage. Catalogue matches rose from 144 to 157 scheduled steps and from 35 to 38 immediate options. The default Data Scientist replay mean nDCG@5 rose from 0.3363 to 0.4284 after the graph change. This panel has six variants of one provisional Data Scientist task, so the gain provides limited evidence of better ordering.

## Verification and reproduction

- **509 tests passed** across unit, graph, integration, and Gradio suites. New cases exercise expert-sourced statistics, unconfirmed fuzzy mastery, BM25, equal-rank voting, vector compatibility and hybrid HTTP/Gradio parity.
- Native FastAPI and Gradio socket smoke passed with both default and hybrid policies. Process-local proxy bypass was required because the environment's inherited SOCKS configuration could not load in Gradio. `pip check` found no broken requirements.
- No new model, learned coefficients, or dataset copies are required to run the default service. The hybrid configuration uses the bundled MiniLM archives.

From `ai/`, with the processed ESCO files present, set `$env:PYTHONPATH='src'` for the scripts and use `$env:NO_PROXY='*'` for local smoke and tests if needed. Replace `$archive` with the path to the downloaded benchmark archive.

```powershell
.venv/Scripts/python.exe -B scripts/evaluate_external_skills.py $archive validation --output .pytest_cache/external-validation.json
.venv/Scripts/python.exe -B scripts/evaluate_external_skills.py $archive test --output .pytest_cache/external-test.json
.venv/Scripts/python.exe -B scripts/evaluate_mission4.py development --hybrid --output .pytest_cache/hybrid-development.json
.venv/Scripts/python.exe -B scripts/evaluate_mission4.py holdout --hybrid --output .pytest_cache/hybrid-replay.json
.venv/Scripts/python.exe -B scripts/evaluate_mission4.py regression --hybrid --output .pytest_cache/hybrid-regression.json
.venv/Scripts/python.exe -B -m pytest tests/unit tests/graph tests/integration lab/tests -q
$env:PATHGRAPH_AI_NEXT_STEP_POLICY='hybrid-rrf-v1'
.venv/Scripts/python.exe -B scripts/smoke_services.py
```

## Remaining barriers to 8/10

1. Collect blinded, independently rated next steps on fresh learner profiles. Include alternate Cloud DevOps and Data Scientist tracks and distinguish suitable options from must-study-now choices.
2. Measure extraction with independently annotated CV text and report role-specific precision, recall, and abstention. Trial a contextual linker with an explicit unknown threshold once a compatible encoder and validation set are available.
3. Expand provenance-reviewed prerequisites for chosen pilot careers. Validate prospective edges with directional review, unseen-concept tests and learner progression evidence before promoting them.
