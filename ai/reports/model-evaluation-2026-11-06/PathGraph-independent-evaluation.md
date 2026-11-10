# PathGraph — Independent multidimensional evaluation

**Date:** 6 November 2026. **Scope:** present repository and available evidence, scored as implemented. **Verdict:** **4.14/10** weighted. This is an evidence based assessment with judgmental scores, not a calibrated scientific measurement of software quality. The theory is promising; the delivered application and educational validation remain immature.

**Evidence classes:** V = directly verified from code/data or a fresh probe; H = historical repository experiment, inspected but not rerun here; D = project documentation; R = cited research within its own setting; P = proposed change. The prior [comprehensive audit](D:/Center/Github_Profile/PathGraph/ai/reports/model-audit-2026-11-06/PathGraph-comprehensive-audit.md) was used as a finding list, then principal claims were checked against code, seeds and probe output. No source, dataset or configuration was changed. The eight supplied PDFs were reviewed in the prior audit; this evaluation checked its research interpretations against the papers' described tasks and limitations. Comparisons below are qualitative because the studies do not share tasks and datasets.

## 1. Executive evaluation

PathGraph addresses a real planning problem: a learner chooses a computing career, declares or demonstrates current competencies, and receives a sequence of unmet competencies with reasons and resources. A typed graph and deterministic ordering are a defensible technical basis. They do not by themselves establish good teaching order, learner proficiency, or learning gain.

The present Python prototype has useful modules and 386 passing tests in the prior fresh run. This evaluation independently confirmed key source paths: the main planner takes transitive ancestors then filters known skills, limits output to 50 steps, and accepts a fixed self reported evidence policy; the legacy extraction route returns 501; global DAG validity is checked during depth computation but not enforced as a publication gate. The [fresh probe record](D:/Center/Github_Profile/PathGraph/ai/reports/model-audit-2026-11-06/reproduction.json) shows an unknown skill accepted by the legacy API, a malformed proficiency returning 500, and essential skills omitted under the 50 step cap. The [seed inventory](D:/Center/Github_Profile/PathGraph/ai/reports/model-audit-2026-11-06/inventory.json) confirms 125 inferred prerequisite edges, 89 participating skills, and no populated reviewers. These findings are more consequential than the test count.

The score is low because it rates the current artifact and its evidence. A conceptually excellent design can coexist with an incomplete application. PathGraph can become a credible graduation project by narrowing its domain, validating its graph and learner evidence, making plan completeness explicit, integrating the application, and evaluating against independent judgments.

![Radar chart of twenty scores](D:/Center/Github_Profile/PathGraph/ai/reports/model-evaluation-2026-11-06/pathgraph-radar.svg)

## 2. Twenty dimension scoring table

Scores follow the requested 0–10 rubric. A proposed feature earns no present credit. Confidence reflects how well the inspected evidence supports the judgment, not score precision.

| # | Dimension | Weight | Score | Weighted points | Confidence |
|---:|---|---:|---:|---:|---|
| 1 | Conceptual soundness | 7% | 7 | 0.49 | High |
| 2 | Scientific foundations | 6% | 6 | 0.36 | Medium |
| 3 | Research originality | 5% | 4 | 0.20 | Medium |
| 4 | Knowledge graph architecture | 5% | 6 | 0.30 | High |
| 5 | Knowledge graph quality | 6% | 3 | 0.18 | High |
| 6 | Prerequisite modelling | 6% | 4 | 0.24 | High |
| 7 | Learner modelling | 5% | 4 | 0.20 | High |
| 8 | Competency gap analysis | 5% | 5 | 0.25 | High |
| 9 | CV intelligence | 4% | 1 | 0.04 | High |
| 10 | Semantic matching | 4% | 4 | 0.16 | High |
| 11 | Graph algorithms | 6% | 5 | 0.30 | High |
| 12 | Learning path generation | 7% | 3 | 0.21 | High |
| 13 | Recommendation methodology | 5% | 3 | 0.15 | Medium |
| 14 | Explainability | 4% | 4 | 0.16 | Medium |
| 15 | Evaluation methodology | 7% | 3 | 0.21 | High |
| 16 | Software architecture | 4% | 4 | 0.16 | High |
| 17 | Engineering quality | 4% | 4 | 0.16 | High |
| 18 | Security and privacy | 3% | 2 | 0.06 | High for exposed API; Low for unbuilt CV storage |
| 19 | Scalability and extensibility | 3% | 5 | 0.15 | Medium |
| 20 | Graduation project readiness | 4% | 4 | 0.16 | Medium |
| | **Total** | **100%** | | **4.14/10** | |

## 3. Evidence and justification for every score

Each entry states strength, weakness, relevant comparison, and the work required for a 10. “Reach 10” denotes exceptionally strong implementation and independent evidence, not an expectation for a graduation project.

1. **Conceptual soundness — 7, High.** D: a career first, competency first plan is coherent and avoids reducing a learning path to a course list. V: graph and planner code embody much of this. Weakness: the meaning of “competency,” “sufficient” and “learning plan” shifts across modules. Traditional prerequisite planners share the logical core. **Reach 10:** formal semantics, reviewed use cases, edge cases and demonstrated educational usefulness across populations.
2. **Scientific foundations — 6, Medium.** R: supplied studies support graph based representation, semantic retrieval and prior learner modelling. D: the thesis cites relevant work. Weakness: research on exercise histories, course clicks or job matching does not validate cold start computing proficiency. Existing surveys emphasize graph quality and evaluation limits. **Reach 10:** precise transfer arguments, systematic comparison and direct evidence for each modelling assumption.
3. **Originality — 4, Medium.** Strength: career requirements plus explicit prerequisites plus learner evidence could be a useful integration. R: CareerCoach, career motivated course graphs, CareerBERT and Career-gAIde cover neighboring ground. No demonstrated new algorithm or dataset contribution yet. **Reach 10:** clearly delimited novel method or public reviewed dataset, independently reproduced gains, and strong prior art comparison.
4. **KG architecture — 6, High.** V: separate requirement, taxonomy, association and prerequisite layers in [competency_graph.py](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/domain/competency_graph.py:41). Weakness: strict and recommended edges enter one scheduling graph; review status is not modeled adequately. Typed heterogeneous systems separate relation semantics. **Reach 10:** formal ontology, validated mappings, immutable releases, typed projections and external interoperability evidence.
5. **KG quality — 3, High.** V: 96 occupations, 13,939 skills and 5,976 occupation skill edges, but only 125 inferred prerequisites over 89 skills, with no reviewer fields populated. Coverage and educational correctness are unestablished. ESCO supplies occupational vocabulary, not a teaching graph. **Reach 10:** representative domain coverage, multiple expert labels, documented disagreement, provenance, held out edge accuracy and maintained releases.
6. **Prerequisite modelling — 4, High.** Strength: directed prerequisite edges and cycle diagnostics. V: the current seed is acyclic; loaded graph validity is not enforced before planning, and relation types are not isolated. A DAG is an appropriate AND dependency approximation only for reviewed, scoped units. **Reach 10:** validated edge semantics, OR/co requisite support where needed, cycle governance, coverage audits and empirical study of pedagogical validity.
7. **Learner modelling — 4, High.** Strength: source and mastery structures exist. V: the main planner hardcodes self reported confidence 0.5; accessors use conflicting mastery criteria; state update drops history fields. BKT/PFA need actual item histories and calibration. **Reach 10:** event level evidence, reconciled uncertainty, validated assessments, calibrated predictions, longitudinal outcome evidence.
8. **Gap analysis — 5, High.** Strength: direct requirements and level deficits are computed in [gap_analyser.py](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/recommenders/gap_analyser.py). Weakness: target levels/weights are uncalibrated conventions; multiplying need by evidence confidence can suppress uncertain gaps. Set difference is a valid simple baseline. **Reach 10:** reviewed requirement levels, uncertainty aware gaps and independently judged precision/recall against expert cases.
9. **CV intelligence — 1, High.** V: the extraction route returns 501 in [v1_endpoints.py](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/api/routes/v1_endpoints.py:51). The planned extraction and confirmation process earns no current points. CareerBERT demonstrates a different resume to occupation task. **Reach 10:** robust multilingual/layout extraction, provenance spans, calibrated linking/abstention, privacy controls and independent CV benchmarks.
10. **Semantic matching — 4, High.** Strength: exact/alias/fuzzy resolver and embedding utilities exist. V: punctuation normalization conflates C/C++/C#; the reproduced C++ query mapped to C# at 0.98 nominal confidence. SBERT shows sentence retrieval feasibility, not concept identity. **Reach 10:** held out bilingual linking results, calibrated thresholds, collision handling, versioned artifacts and strong baselines.
11. **Graph algorithms — 5, High.** Strength: NetworkX closure and Kahn ordering are suitable at current scale. V: expansion collects all ancestors before filtering known boundaries; candidate heuristics are more elaborate than their objective warrants. Standard DFS/Kahn methods are sufficient for the core problem. **Reach 10:** proof of invariants, complete correctness tests, robust dynamic updates and workload based scalability evidence.
12. **Path generation — 3, High.** Strength: main path engine returns readable steps. V: 50 step cap silently omits essentials, legacy route accepts unknown nodes and can omit prerequisites, and present path is a single linearization. A conventional constrained planner would reject or explicitly report incomplete outputs. **Reach 10:** no hidden omissions, reviewed pedagogical order, transparent alternatives and demonstrated learner benefit.
13. **Recommendation methodology — 3, Medium.** Strength: essential/optional priorities and exploratory candidate/Pareto modules. V: order score includes arbitrary proxies; fixed 15 hour per unit cannot distinguish permutations; “optimal” is too strong for finite heuristic candidates. Career course rankers evaluate relevance, a different target. **Reach 10:** justified objective, measured resource coverage, valid multi objective tradeoffs and human outcome comparisons.
14. **Explainability — 4, Medium.** Strength: graph reasons and prerequisite fields make some decisions traceable. Weakness: scheduled prerequisites may be called satisfied; first encountered target can become the explanation for a shared ancestor; missing review and evidence limits are hidden. Path based explanation studies require fidelity to actual graph edges. **Reach 10:** faithful provenance for every claim, user comprehension study and failure explanation audits.
15. **Evaluation methodology — 3, High.** Strength: synthetic regression benchmarks, five persona comparison, expanded 96 scenario artifact and 386 passed tests. H: 96 means 8 careers × 3 profiles × 4 preferences, not 96 independent learners; labels substantially reflect ESCO requirements used by the model. Missing full independent expert/learner evaluation and CV/resource metrics. **Reach 10:** preregistered independent labels, fair baselines, uncertainty, ablations, external replication and prospective learning outcomes.
16. **Software architecture — 4, High.** Strength: modular Python domain/API code and a plausible React/.NET/Python/PostgreSQL intent. V: inspected .NET entry remains a weather template and frontend core files are empty. A single private modelling service is feasible. **Reach 10:** fully integrated ownership boundaries, persistence, versioned contracts, operational monitoring and change safety under load.
17. **Engineering quality — 4, High.** Strength: broad Python test coverage and typed interfaces. V: malformed proficiency produces 500 and internal error text, request size limit is unenforced, graph freeze is advisory, two planners disagree on semantics. Passing tests do not establish model correctness. **Reach 10:** contract tests, invariant tests, reproducible builds, fault handling, maintainable single path and production observability.
18. **Security/privacy — 2, mixed confidence.** V: unauthenticated recommendation API, credentialed wildcard CORS and detailed 500 error in the [service](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/api/service.py:99). CV storage is unbuilt, so its privacy cannot be awarded or fully faulted. Conventional applications isolate private model APIs and restrict personal data. **Reach 10:** threat model, auth/authorization, secure upload/retention/deletion, privacy testing and independent security assessment.
19. **Scalability/extensibility — 5, Medium.** Strength: graph layers, indexed URIs, precomputed artifacts and fast local prototype timings. Weakness: repeated transitive searches, mutable snapshots, small validated prerequisite scope and untested multilingual/large user workloads. Learned methods may be costlier without benefit. **Reach 10:** measured end to end load, bounded memory, update/version strategy and quality retained across careers/languages.
20. **Graduation readiness — 4, Medium.** Strength: meaningful research question, working Python baseline and substantive literature review. Weakness: unvalidated prerequisites, CV 501, incomplete app and no independent educational study. Similar published systems show the problem is research worthy; they also raise the comparison standard. **Reach 10:** complete scoped artifact, independently validated contribution, reproducible study and defensible thesis claims.

## 4. Weighted overall score

The specified weights sum to **100%**. The formula is `Σ(scoreᵢ × weightᵢ/100)`, giving **4.14/10**. This is a weighted judgment of current quality; it is not a confidence interval or a direct measurement of learning efficacy. Scores are intentionally conservative where a capability exists only in documentation or a historical report without independent ground truth.

## 5. Separate aggregate scores

To avoid overlapping categories, these aggregates use disjoint subsets of the supplied dimensions and renormalize their supplied weights within each subset:

| Aggregate | Included dimensions | Formula | Score |
|---|---|---|---:|
| Theoretical model | 1–6: problem, science, novelty and knowledge model | `Σ(score×weight)/35` | **5.06/10** |
| Algorithmic model | 7–14: learner, gap, CV, matching, graph, paths, ranking, explanations | `Σ(score×weight)/40` | **3.68/10** |
| Implementation | 16–20: architecture, engineering, security, scale and readiness | `Σ(score×weight)/18` | **3.83/10** |
| Evaluation methodology | 15 alone, kept visible | direct | **3/10** |

Theoretical quality is higher than the observed algorithmic and implementation scores. This is the central distinction in this evaluation.

## 6. Comparative research benchmarking

| Approach | Actual task and strengths | Limits and PathGraph status | Meaningful same task experiment |
|---|---|---|---|
| Traditional prerequisite planner | Reviewed AND dependencies, closure and topological sorting; transparent and cheap | Baseline PathGraph conceptually matches it, but present closure/cap defects make implementation weaker | Same reviewed career graph and learner states; compare complete feasible coverage, redundant steps and expert rated order. |
| Liu et al. KG learning path | High school chapter graph, manual relation work, optimization and teacher feedback; curriculum specific | Different learners/domain; PathGraph has broader career ambition, no demonstrated superiority | Recreate a shared curriculum subset, compare path quality and cost with a deterministic planner. [Paper](https://doi.org/10.4018/IJICTE.319962) |
| KnowLP / GraphRAG plus RL | Dual prerequisite/similarity graph and adaptive policy over large learner logs; reports dataset gains | Its simulator/log task differs; PathGraph is simpler and not competitively evaluated | Shared concept dataset, identical split/metrics, prerequisite truth labels and real learner outcome pilot. [Paper](https://doi.org/10.1609/aaai.v40i17.38479) |
| CareerCoach / Weichselbraun | Career and continuing education suggestions from a large provider KG; source aware extraction | Close application precedent; its prerequisites were not used for ordering. PathGraph proposes that addition but has not validated it | Same career transitions and courses; judge necessity, sequence, coverage and time, including reviewer agreement. [Paper](https://doi.org/10.3390/info13110510) |
| Striebel et al. career course KG | Jobs to skills to courses with explainable probability propagation; relevance evidence | Its subclass/superclass links are not strict teaching prerequisites; PathGraph's concept is a different planning task, present resource evidence weaker | Shared job/course set with separately annotated teaches and prerequisite relations; compare relevance and sequence judgments. [Paper](https://doi.org/10.3390/knowledge6010005) |
| ESCO occupation matching / CareerBERT | Resume to ESCO occupation retrieval, expert checked on its own data | PathGraph fixes the career and plans skill acquisition. It has not shown better skill linking or CV extraction | Common annotated resumes and ESCO skill statements; evaluate skill assertions/linking, not job MRR alone. [Author paper](https://epub.uni-regensburg.de/75178/1/1-s2.0-S0957417425006657-main.pdf) |
| Sentence BERT retrieval | Dense sentence similarity useful for candidate search | PathGraph has utilities but main path is lexical; similarity does not establish equivalent skill or mastery | Exact/alias versus BM25 versus MiniLM on independent equivalence/relatedness/unknown labels. [Original](https://aclanthology.org/D19-1410/) |
| BKT/PFA/DKT | Predict responses or knowledge state from sequential item evidence; useful when well calibrated | PathGraph's available learner data do not establish transfer; DKT's published AUC is not a PathGraph benchmark | Held out item responses, calibration/Brier/log loss and longitudinal validation; compare simple rates, BKT, PFA and DKT. [DKT](https://arxiv.org/abs/1506.05908) |
| KG/RL explainable recommendation | Graph paths and learned policies can improve course ranking in interaction datasets | Afreen et al. found mixed beyond relevance tradeoffs; PathGraph has no same task advantage | Common interaction data, valid graph paths, relevance, coverage, novelty and explanation fidelity. [Afreen et al.](https://doi.org/10.1145/3699682.3728323) |
| roadmap.sh and similar roadmaps | Curated content, usable navigation and visible progress; good product baseline | PathGraph proposes individual gaps and prerequisite rationale, but delivered end to end experience is weaker | User study: same career, compare correct next step, redundant study, comprehension, effort and satisfaction; do not invent platform performance numbers. |

There are no directly comparable numerical scores among these systems. Course recommendation, occupation retrieval, answer prediction and competency planning have different targets, labels and user populations. The two supplied surveys document this methodological heterogeneity: [Qu et al.](https://doi.org/10.3390/electronics13132537), [Li et al.](https://doi.org/10.3390/electronics15010238).

## 7. Experimental evaluation audit

**Current support** means code or an existing artifact calculates the metric, not that labels are independent or its interpretation is validated. Define gold sets per task before computing anything. For ranking, `Rᵤ` is the independently judged relevant set for a learner and career, `Lᵤ` the ranked list, and `Lᵤ[:k]` its first k entries. A prerequisite step may be relevant to a plan even if ESCO does not list it as a direct career requirement.

| Metric | Meaning, calculation, meaningful improvement | Current support and limit |
|---|---|---|
| Precision / recall / F1 | For extracted/linkable skills: `TP/(TP+FP)`, `TP/(TP+FN)`, harmonic mean; define empty denominator policy. Improvement means higher held out precision without unacceptable recall loss. | Gap/benchmark code calculates related set metrics; no independently labelled CV/skill-linking corpus. |
| Precision@K / Recall@K | `|L[:k]∩R|/k` and `|L[:k]∩R|/|R|`. Better only when gold includes necessary prerequisites and comparable candidate scope. | H: persona and 96 scenario reports; labels largely derive from ESCO essentials, causing circularity for essential prioritization. |
| MRR | Mean `1/rank(first relevant)` over cases, zero if none. Useful for first useful resource or matching candidate, not whole path completeness. | Some ranking reports use MAP rather than MRR; no validated resource candidate study. Do not infer MRR from MAP. |
| NDCG@K | `DCG/IDCG`, with `DCG=Σ(2^relᵢ−1)/log₂(i+1)` and expert graded relevance where possible. Meaningful if grade rubric and held out judges are fixed. | H: NDCG@5/10; current labels/goal formulation limit scientific interpretation. |
| Prerequisite violation rate | Count mandatory released edges whose target appears before unmet source, divided by **all applicable edges**, including missing endpoint defects reported separately; no 0/0 success. | H: zero reported; inspected metrics check edges with both endpoints present. Silent omissions can evade this rate. |
| Mandatory competency coverage | `mandatory targets already supported or included / all mandatory targets`, plus learner supported versus merely planned split. Must reach 100% for a claimed complete plan. | H: coverage metrics; V: 50 step cap omits 14 data scientist essentials, so complete claim fails. |
| Redundant competency rate | Expert judged unnecessary scheduled steps divided by scheduled steps, conditional on learner evidence and graph scope. Lower with unchanged coverage is meaningful. | Existing “bloat” proxy is a ratio to a small focus set or direct essentials; not expert redundancy. |
| Path completeness | Fraction of cases where all mandatory targets and unmet strict ancestors are present, or correctly returned unresolved. Report by career. A complete result cannot omit goals. | Not a reliable current acceptance gate; fresh probe shows silent truncation. |
| Resource relevance | Expert graded whether resource teaches a specified competency at a useful level, plus access/availability; precision@k/NDCG with independent labels. | No credible end to end resource benchmark established. |
| Semantic entity linking accuracy | Exact canonical URI correctness, Recall@k candidates, auto accept precision and abstention coverage on ambiguous/unknown cases. | Resolver tests exist; no independent gold corpus; C++→C# reproduced. |
| CV extraction quality | Span/assertion precision, recall and F1; separate normalization accuracy; harmful false accepted skill count. | 501 extraction endpoint; cannot calculate product performance. |
| Reproducibility | Same canonical input and pinned graph/model/policy yields same plan content across order/hash seed and machines; report variance if stochastic. | Some deterministic tests/config exist; set derived choices, wall clock beam and incomplete manifests remain. |
| Runtime / memory | End to end p50/p95/p99 latency, peak and steady memory under defined workload/hardware, including startup/model loading. Improvement only at equal quality and workload. | H: local engine timings and tracemalloc style heap figures; not full service capacity or SLA. |
| Expert evaluation | Blinded rubric for necessity, ordering, explanations, resource coverage; inter rater agreement and adjudication. Better scores with acceptable agreement and uncertainty. | No independent PathGraph expert panel established; seed reviewer fields blank. |
| Learner usability / comprehension | Task success, correct interpretation of “planned” vs “mastered,” next step choice, time, SUS or focused usability measure, qualitative problems. | No integrated product or user study evidence. |

**Historical experiments:** five curated personas report P@5 from 0 to 0.2 and unchanged 93.33% essential coverage; the 96 runs are repeated combinations of eight occupations, three profiles and four preferences. The historical report states Pareto P@5 rose 0.7583→0.9021, a **0.1438 absolute / 14.38 percentage point** gain on its labels, while essential coverage fell 97.50%→96.63%. It also reports 5.5× latency and 4.2× peak heap overhead. These are artifacts of the repository's benchmark design, not independently verified educational gains. The labels' overlap with ESCO essential requirements favors scoring policies built from the same source. Synthetic learners in [evaluate.py](D:/Center/Github_Profile/PathGraph/ai/scripts/evaluate.py:135) encode assumptions being tested; the script itself cautions against treating simulator outcomes as real learner outcomes.

**Required protocol:** freeze a reviewed graph and expert rubric; split by learner/document and time where applicable; evaluate plan feasibility against all strict edges; include expert judged order, necessity and resource coverage; compare fixed baselines under equal scope and budgets; report confidence intervals across independent learners/careers rather than treating preference variants as new people; record all exclusions. Predefine a minimally important difference in expert ratings or task success. A statistically significant proxy metric alone is insufficient. No prospective learning improvement can be claimed without an appropriate pre/post comparison, consent and study design.

## 8. Scientific assumption examination

| Assumption | Classification | Reason and consequence |
|---|---|---|
| A directed DAG can represent reviewed strict prerequisite constraints within a scoped domain | **Reasonable engineering assumption** | Works for conjunctive dependencies; alternatives, co requisites, levels and changing contexts need richer semantics. |
| Every educational dependency naturally forms a single global DAG | **Unsupported assumption** | Some ties are soft, alternative or mutually reinforcing; forcing them into strict edges misrepresents learning. |
| Topological order respects edges of a DAG | **Established principle** | Mathematical correctness if the graph and output set are valid. It says nothing about optimal teaching. |
| A topological order is pedagogically useful for each learner | **Research hypothesis** | Expert/user and learning evidence are needed. Independent nodes can be ordered many ways. |
| Closure is sufficient for the stated path problem | **Reasonable engineering assumption, narrowly** | Sufficient for complete AND prerequisite feasibility under fixed goals and accepted knowledge; insufficient for resource choice, time constraints and learning effectiveness. |
| Current learner 0–1 proficiency/confidence values are calibrated probabilities | **Unsupported assumption** | Settings are conventions and BKT lineage is unproven for this domain. |
| A CV mention proves proficiency | **Demonstrably incorrect assumption** | A mention may describe aspiration or exposure; verification needs assessment or other evidence. The current endpoint does not implement it. |
| Semantic similarity reliably means competency equivalence | **Demonstrably incorrect assumption** | C++→C# probe and broader/related concept examples refute blanket equivalence. Use retrieval and confirmation. |
| ESCO supplies occupational vocabulary and requirements | **Established documented fact** | It supports identifiers and role relevance; this does not include a reviewed teaching prerequisite graph or competency level rubric. |
| Graph centrality/versatility measures educational importance | **Unsupported assumption** | Connectivity depends on curation and catalog structure. It may be a tested heuristic, not a learning value. |
| Present ranking weights estimate learning gain or global optimality | **Unsupported assumption** | Arbitrary proxies and invariant cost terms lack outcome calibration. Pareto only compares generated candidates. |
| The system personalizes learning now | **Reasonable engineering assumption, limited** | Different declared skills and career targets change the output; current behavior is primarily filtered graph ordering, without validated adaptation to learning progress. |

## 9. Fifteen highest priority weaknesses

Rank reflects consequence for the current claim, not ease of repair. “Expected improvement” names a measurable result to seek, not a promised gain.

| Rank | Severity / status | Component and consequence | Remedy, expected improvement, dependency/priority |
|---:|---|---|---|
| 1 | Critical / V | Main path 50 step cap silently omits mandatory goals; complete career claim invalid. | Expose complete/staged/unresolved state; **100% accounting** of mandatory goals. First, before ranking changes. |
| 2 | Critical / V | Legacy planner accepts unknown skills and omits prerequisites; product contracts disagree. | One canonical planner and strict input/closure validation; **zero false complete paths**. First, after scope contract. |
| 3 | Critical / V | All 125 prerequisite seeds inferred with no reviewer; pedagogical graph unverified. | Expert review, evidence and release gates; **reviewed edge coverage**. Requires domain reviewers, starts immediately. |
| 4 | High / V | Ancestor expansion crosses known intermediate nodes; needless steps. | Stop aware backward traversal; **lower expert judged redundancy** without lost requirements. Core algorithm repair. |
| 5 | High / V | CV extraction 501 despite central project claim. | Source span extraction, canonical candidates and confirmation; **measured extraction/linking accuracy**. Requires consented labels. |
| 6 | High / V | Learner thresholds/accessors and evidence history disagree. | One evidence event policy and consistent derivation; **same readiness result across APIs**, preserved events. Prerequisite for valid gaps. |
| 7 | High / V | No independent graph/plan/resource evaluation; 96 synthetic variants over eight careers. | Held out expert labels and user study; **valid external evidence and uncertainty**. Requires reviewed scope. |
| 8 | High / V | C++ normalization selects C# with false confidence. | Preserve punctuation, collision checks and abstention; **higher held out linking precision**. Before CV auto acceptance. |
| 9 | High / V | Public service accepts unauthenticated calls, wildcard credentialed CORS, bad input produces revealing 500. | Private boundary, auth, explicit origins, validation; **bounded authorized API behavior**. Before deployment. |
| 10 | High / V | Frontend/.NET integration is scaffolded; no end to end learner journey. | Build one supported flow and persistence; **task completion under real user interaction**. After core model contract. |
| 11 | High / V | Strict and recommended relations share scheduling projection; global DAG not enforced on release. | Typed projection and immutable graph publication checks; **no soft edge as hard constraint, zero invalid released graph**. Before data expansion. |
| 12 | Medium / V | Scores and “optimal” language overinterpret centrality, fixed time and finite Pareto candidates. | Define measurable objective and ablate proxies; **honest, order sensitive ranking**. After correct baseline. |
| 13 | Medium / V | Explanation says scheduled prerequisites satisfied and may attribute shared ancestor to first target. | Evidence/source distinction and all supported targets; **faithful explanations in expert review**. With core plan repair. |
| 14 | Medium / V | Semantic artifacts/model revisions and graph snapshots lack complete load/reproducibility checks. | Content hashes, manifest checks, deterministic ties; **identical plan content across reruns**. Before comparative experiments. |
| 15 | Medium / H/V | Runtime/memory figures concern local code, while graph cache growth and mutation risks remain. | Full service profiling, immutable snapshots, cache bounds; **measured p95 and steady memory**. After integration. |

Ranks 1–3 and 6–7 invalidate the current claim that PathGraph already delivers a validated career learning path. Ranks 12–15 primarily improve precision, transparency and operational maturity after the basic contract is repaired.

## 10. Strengths worth preserving

The project has a clear learner selected destination, a distinction between competencies and external learning materials, canonical identifiers, four graph layers, a simple explainable planning baseline and a sizable Python test suite. Its thesis already recognizes that a valid topological order is not necessarily optimal. The local ESCO pipeline and historical benchmark scripts are useful reproducible starting points, provided they are relabelled as internal tests and their source/ground truth limits are disclosed. Keep experiments separate from the production claim.

## 11. Improvements required to reach 8/10

Eight is a **future quality threshold**, not an automatic recalculation from a checklist. It would require a complete integrated supported journey; a small expert reviewed career/competency graph; consistent learner evidence; working CV extraction with confirmation; validated linking and resource mappings; complete or explicitly partial plans; safe API boundaries; deterministic versioned outputs; and independent expert/user benchmarks with fair baselines. Scores for graph quality, path generation, evaluation, CV and security would each need to rise substantially. A report alone cannot raise them.

## 12. Improvements required to reach 9/10

Nine would add strong evidence of generalization across careers, cohorts and language groups; reliable assessment calibration; longitudinal learning or decision quality results; repeated expert agreement; robust operations under realistic load; and independent reproduction of key findings. Demonstrated benefit must survive comparison with simpler reviewed DAG and lexical baselines, not merely with the current weaker prototype.

## 13. What would justify 10/10

Ten requires an exceptional, reproducible contribution: a well specified and maintained ontology/data release, independently replicated results across multiple institutions or settings, prospective evidence of meaningful learner benefit, convincing negative and ablation results, transparent uncertainty/fairness/security analysis, and a stable product operating at declared scale. It cannot be inferred from more features, deep learning, high offline P@K or test count. This standard exceeds what is normally necessary for a credible graduation project.

## 14. Recommended final architecture

```mermaid
flowchart LR
    U[Learner UI] --> A[.NET application API: identity, consent, evidence, jobs]
    A --> D[(PostgreSQL: versioned evidence and content)]
    A --> M[Private Python modelling service]
    S[Offline curation and expert review] --> G[Immutable graph and model release]
    G --> M
    M --> P[Gap, validated closure, deterministic plan]
    P --> Q[Reviewed resource retrieval and explanations]
    Q --> A
```

Publish a scoped graph release with typed strict/soft/taxonomy/resource relations and provenance. Record learner declarations, confirmed CV candidates and assessments as separate events. The Python service derives a learner snapshot under a versioned policy, computes gaps, performs stop aware closure, validates every strict dependency and returns a complete or explicitly partial plan. Rank resources only after reviewed teaches mappings. Return model/graph/policy versions and all unresolved items. The .NET application owns authentication, persistence and long running CV jobs; React shows evidence uncertainty, plan stages and explanations. This remains a proposal, not a statement of delivered implementation.

### Prioritized improvement matrix

| Horizon | Model/data | Evaluation | Product/engineering | Exit gate |
|---|---|---|---|---|
| Immediate | Define supported careers and competency granularity; review current 125 edges; fix complete plan semantics | Correctness cases for caps, known intermediates, missing endpoints and cycles | Consolidate planner API, input validation and private boundary | No false complete result; released strict graph valid and reviewed |
| Next | Source aware learner evidence, collision safe linking, resource coverage | Independent expert labelled gaps/order/linking/resources; fair baselines | Integrated profile, assessment, CV confirmation and persistence | Supported journey works; every key metric has independent denominator |
| Later | Calibrated models only if justified; more careers/languages and alternatives | Prospective user/learning study, external replication, sensitivity analysis | Load, privacy, accessibility and rollback hardening | Demonstrated generalization and real user value |

## 15. Final academic and engineering verdict

**Current PathGraph: 4.14/10.** Its conceptual direction is defensible and its Python graph work is more than a mockup. Its strongest present claim is that it can generate an ordered, explainable competency list from a limited unreviewed graph under a particular evidence convention. It cannot yet claim complete career plans, calibrated proficiency, reliable CV intelligence, optimal ordering, educational improvement or a finished web application.

**Comparative standing:** conceptually similar to standard prerequisite planners, with a useful career and ESCO framing; empirically weaker than published systems that report independent course/job evaluations, while not directly comparable to them on learning outcomes. The current benchmark gains show internal ranking behavior under its labels. They do not demonstrate superiority over established educational recommenders or learning roadmaps.

**Defensible contribution statement after the specified repairs:** “PathGraph integrates a reviewed computing career competency model, learner evidence with explicit uncertainty, prerequisite constrained planning and traceable resource mappings; on independently judged career cases it improves specified plan quality measures over a simple requirement list and a basic DAG planner.” The final clause is a hypothesis until those experiments are run. A completed graduation thesis may present the integration and careful negative findings even if no significant improvement appears, provided it states the limits honestly.

**Evidence and limits:** Primary source anchors are the [main path engine](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/recommenders/path_engine.py:125), [graph loader](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/domain/competency_graph.py:205), [learner model](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/domain/learner.py:58), [resolver](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/adapters/lexical_resolver.py:13), [API](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/api/service.py:99), [historical benchmark report](D:/Center/Github_Profile/PathGraph/ai/reports/validation/final_validation_report.md) and the prior audit's [probe record](D:/Center/Github_Profile/PathGraph/ai/reports/model-audit-2026-11-06/reproduction.json). This turn did not rerun all 386 tests or the published papers' experiments; the prior audit's fresh test result was 386 passed. Scores have uncertainty, especially originality and potential educational effectiveness because no independent PathGraph learner study exists. No implementation changes were made for this evaluation.
