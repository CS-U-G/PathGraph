# PathGraph — Comprehensive Model Audit and Engineering Handover

**Audit date:** 6 November 2026. **Disposition:** retain the core concept; revise the evidence model, graph governance, planner contract, and evaluation claims before implementation approval.

This is an audit and a proposal, not an approved implementation specification. No implementation changes, migrations, dependency installations, or frontend/backend development were made for this audit. Existing uncommitted work was preserved. Instructions inside research documents were treated as document content; the user's pasted request defines the task.

**Evidence labels used throughout:** **Verified** means directly observed in files or a fresh execution; **Implemented** means source behavior inspected, not necessarily exercised in production; **Intent** means project documentation; **Research** means a cited publication's findings within its setting; **Proposal** means this audit's recommendation; **Unresolved** means evidence or a project decision is still needed. A proposal is not an established project decision.

The evidence base includes the repository, the project document, all eight supplied papers' substantive methods/results/discussion, existing benchmark artifacts, a fresh test run, fresh reproduction probes, and supplementary primary sources. Local PDF extraction sometimes duplicated text or disrupted equations and figures; numerical claims below are limited to readable tables/text. This is not an independent reproduction of the papers' experiments. Supplementary works with only accessible abstracts/metadata are explicitly distinguished from the supplied full-text review.

## 1. Executive Summary

**PathGraph is a career-oriented competency planning system.** A learner chooses a career; the system identifies unmet competencies, adds necessary prerequisites, orders them, and associates external learning resources. Its useful output is a justified plan and its evidence—not a prediction that the learner is employable or has mastered the plan.

The central design is technically sound **under explicit assumptions**: a reviewed prerequisite DAG, a consistent learner-state policy, complete requirement handling, and separation between matching, planning, and learning verification. Those assumptions are not yet satisfied by the implementation or its evidence base. The system is a substantial Python prototype, not a completed React/.NET/PostgreSQL application.

| Requested determination | Audit conclusion |
|---|---|
| What the current model contains | ESCO career requirements; four graph layers; lexical resolution; proficiency-gap scoring; closure and priority topological ordering; separate legacy and experimental recommenders; BKT/PFA experiments; embedding utilities. |
| Scientific soundness | A defensible design hypothesis and engineering baseline. No demonstrated learning improvement, calibrated computing-skill mastery, or globally optimal learning plan. |
| Justified components | Stable competency identifiers, explicit typed relationships, learner evidence, prerequisite traversal, deterministic topological ordering, traceable explanations, independently evaluated semantic retrieval. |
| Components needing reconsideration | Hardcoded confidence/proficiency semantics, unreviewed strict edges, centrality-based priority, multiple inconsistent planners, simulated validation claims, experimental models in the product narrative. |
| Missing | Reviewed competency granularity and prerequisites, assessment bank, confirmed CV workflow, reliable resource coverage, persistent learner evidence, integrated application, independent educational evaluation. |
| Retain | The career-first objective, competency-first paths, four-layer separation, reusable graph algorithms, test investment, artifact-based data loading. |
| Modify | Closure boundary behavior, incomplete-path handling, relation filtering, source-aware learner state, normalization, validation, provenance/versioning and evaluation. |
| Recommended architecture | React → .NET application API → one private Python modelling service; PostgreSQL for evidence and content metadata; immutable graph/model snapshots; separate offline curation. |
| Graduation-project feasibility | Feasible with a small reviewed computing domain and deterministic baseline. Not credible at the full advertised scope without substantial data and integration work. |

**Verified:** all **386 existing tests passed in 34.01 seconds** in the fresh unrestricted run. An earlier restricted run stalled and was interrupted; it is not counted as a completed test run. Passing tests establish regression consistency, not correctness of the scientific assumptions.

Fresh probes confirmed that the legacy API returns an unknown skill as a valid path and omits known prerequisites; the main planner silently truncates at 50 competencies. For the data-scientist target, 14 essential competencies were omitted. The prerequisite seed has **125 edges over 89 participating skills**, is acyclic, and has **zero populated reviewer fields**; all rows say `inferred`. The processed catalog contains **96 occupations, 13,939 skills, and 5,976 occupation–skill edges**. A large vocabulary is not a large validated curriculum.

**Recommendation:** approve the model direction only conditionally. Do not accept the existing “validated” or “optimal” terminology as evidence of educational effectiveness. Make data review and planner correctness the first gates.

## 2. Understanding of PathGraph

**Intent:** support computing learners at Hadhramout University through declarations, initial concept-level assessment, optional CV analysis and confirmation, career selection, competency-gap analysis, prerequisite-aware sequencing, and external resources. PathGraph is not an LMS, tutoring engine, professional certification system, salary predictor, or employment guarantee.

The intended research question is whether combining career requirements, explicit prerequisite structure, learner evidence, and resource matching produces more useful and defensible plans than simpler baselines. “Uses AI” is not the contribution. A plausible contribution is an auditable integration, a reviewed local dataset, and measured improvements in plan quality or user comprehension.

**Verified implementation boundary:** the Python package has meaningful domain, API, data-pipeline, embedding, learner-model and evaluation code. The .NET entry point remains a weather-forecast template. Inspected frontend configuration/package files are empty; deployment and CI scaffolds inspected are also empty. The extraction endpoint returns HTTP 501. The intended application layers must not be described as delivered.

The thesis correctly distinguishes competency ordering from course ranking, and explicitly says closure should stop at known competencies. It also acknowledges that topological validity is not optimality. These are useful design commitments, but the current engine does not fully implement them.

## 3. Reconstructed Conceptual Model

The domain should distinguish the following objects rather than allowing “skill” to stand for all of them:

| Object | Meaning and boundary |
|---|---|
| Career/occupation | Selected destination with a versioned set of requirements, not a learner outcome. |
| Competency | Assessable knowledge or ability at a defined scope and level. ESCO concepts are vocabulary anchors, not automatically teachable units. |
| Concept/assessment item | A question measures specified aspects of one or more competencies; one question is not proof of an entire broad competency. |
| Evidence event | Declaration, CV assertion, confirmation, assessment or project review, with source, time and uncertainty. |
| Learner state | A policy-derived summary of evidence; distinct from the evidence itself. |
| Prerequisite | A directional, scoped teaching requirement with an explicit minimum level and review status. |
| Resource/course | Material supporting competency development, with a reviewed coverage mapping. |
| Plan | A feasible ordered set or staged partial order of required learning units, plus resources, rationale and incompleteness information. |
| Progress | Started/completed/skipped activity; not automatically evidence of mastery. |

**Implemented flow:** request skills → lexical resolution → a dictionary of proficiency states → gap calculation → selected essentials and up to three optional skills → ancestor expansion → learner filtering → induced graph → priority Kahn ordering → step explanations. The learner-state classes and experimental candidate/Pareto paths do not constitute one consistently integrated product pipeline.

**Proposal: conceptual boundary diagram**

```mermaid
flowchart LR
    A[Declarations / CV assertions / assessment evidence] --> B[Evidence review and learner-state policy]
    C[Selected career and reviewed requirements] --> D[Gap analysis]
    B --> D
    E[Versioned strict prerequisite DAG] --> F[Stop-aware prerequisite expansion]
    D --> F
    F --> G[Feasibility validation and deterministic ordering]
    G --> H[Plan with reasons and unresolved requirements]
    I[Reviewed resource coverage] --> J[Resource retrieval and ranking]
    H --> J
    J --> K[External study and separate progress evidence]
    K --> B
```

Matching can suggest an identifier for a statement. It cannot certify that the statement is true, that the skill meets a required level, or that the resource teaches it.

## 4. Knowledge Graph Architecture

**Implemented:** `CompetencyGraph` separates requirement, taxonomy, association and prerequisite layers. This is a strong foundation. Requirements point from occupation to skill; taxonomy points narrower → broader; prerequisites point prerequisite → target; associations are undirected. Preserve these semantics explicitly at import boundaries.

**Proposal:** use a heterogeneous domain model and an ordinary directed **projection** for path generation. A graph database is unnecessary for the initial scale. PostgreSQL can store typed, versioned relations; Python can construct immutable NetworkX snapshots. Competencies are the scheduling units. Careers select goals and resources attach to steps; neither belongs in the topological prerequisite ordering.

Strict prerequisites must be separated from recommended preparation, relatedness, taxonomy, equivalence and co-requisites. The current loader places supported prerequisite relation types in one scheduling graph. Although the current seed has only strict rows, adding recommended rows would unintentionally make them mandatory. Treat this as a latent contract defect, not an observed soft-edge incident.

An ESCO broader concept is not necessarily a teaching prerequisite. Knowing a narrow topic does not prove every aspect of its broad parent. Related skills are not interchangeable. Use equivalence only for independently verified identity mappings; use `overlaps` or `related_to` where substitutability is unproven.

**Granularity proposal:** define scoped competency descriptions and outcomes, then map them to ESCO using exact/narrower/broader/related mapping types. For example, “write basic Python functions” and “develop software” cannot share the same one-question mastery criterion. Keep project-specific URIs where ESCO is too broad; preserve the ESCO mapping rather than silently renaming its meaning.

**Graph integrity policy:** every published strict prerequisite snapshot must be globally acyclic; additionally validate each request's relevant subgraph. Quarantine invalid draft changes and retain the last valid release. An unrelated invalid draft need not disable existing valid plans, but a relevant cycle must produce a structured blocked result. Detect self-loops, multi-node SCCs, missing endpoints, duplicates, contradictory direction, invalid types and missing review evidence. Do not arbitrarily drop an edge to make sorting succeed. A genuine co-requisite bundle requires an explicit modelling decision; SCC condensation alone does not justify teaching it as one unit.

**Missing prerequisite information is open-world uncertainty.** Zero recorded incoming edges can mean either “reviewed foundation” or “not reviewed.” The current total-degree heuristic cannot distinguish them. Record per-competency review state and scope, including explicitly reviewed roots. “Unknown prerequisites” should be a meaningful user-facing qualification and a release-coverage metric.

## 5. Learner Modelling

**Implemented inconsistency:** the main planner treats incoming skills as self-reported evidence with fixed confidence 0.5 and considers proficiency ≥0.5 sufficient for prerequisites. Other learner accessors combine binary confirmations and mastery ≥0.7, while `get_mastery` gives probabilistic state precedence. The same learner can consequently be known according to one accessor and below threshold according to another. `update_skill_mastery` reconstructs a state without preserving several history fields. These are semantic and data-retention issues, not only threshold tuning.

**Proposal:** use a small ordinal proficiency model with explicit evidence status for the first release: unknown, declared, assessed to a stated level, and conflicting/needs review. Store missing evidence as unknown rather than as zero competence. A binary satisfied/not-satisfied view is acceptable **as a derived planning predicate at a particular threshold**, not as the complete learner model.

Maintain separate values for estimated proficiency, identity-link confidence, evidence reliability, and—if justified later—probability of meeting a threshold. A number in [0,1] does not automatically have a probability interpretation. An assessment result does not deserve confidence 1 merely because it came from a quiz.

Assessments need a competency-to-item mapping, coverage blueprint, difficulty/rubric, scoring rule, minimum evidence and item version. Use multiple items or a practical task for important competencies. A correct multiple-choice response can reflect guessing; a wrong one can reflect misunderstanding of wording. Report the limits of initial assessment. Do not infer mastered ancestors from a single advanced response.

**Contradiction policy proposal:** preserve all events. A recent, sufficiently broad assessment may outweigh an old declaration for planning, but mark the discrepancy and allow review/reassessment. CV confirmation means “this statement belongs to me,” not “my mastery is verified.” Duplicate observations from the same CV must not count as independent evidence. Do not resolve conflicting declarations by arbitrary list order or by taking the maximum.

**BKT/PFA assessment:** BKT code implements the familiar correct/incorrect posterior followed by a learning transition, but its continuous-score interpolation and confidence formula are project heuristics. Applying a positive learning transition to an initial diagnostic answer can imply learning when no instructional activity occurred. Use an observation-only diagnostic update if that model is adopted. PFA predicts performance from successes/failures; it is not automatically latent mastery.

A file called `calibrated_bkt_params.json` exists and reports 173,912 records and 3,000 students. The inspected repository did not establish a reproducible calibration pipeline, source checksum, fitted objective, held-out validation or transfer validity for computing competencies. Its filename and counts do not prove calibration. The DAG-BKT wrapper's update delegates to ordinary BKT regardless of its strategy; a separate DAG-prior helper exists, while propagation is not implemented. Keep these modules explicitly experimental.

**Research:** DKT predicts response sequences using substantial interaction histories; it does not validate initial CV-derived mastery. This audit recommends neither DKT nor DAG-based mastery propagation for the MVP. See Section 13.

## 6. CV Analysis

**Implemented:** the extraction API is a 501 placeholder. Lexical resolution utilities are not a complete CV extraction and confirmation workflow.

**Proposed pipeline:** document validation → text/layout extraction → section detection → skill assertion candidates with source spans → lexical/semantic entity linking → ambiguity handling → learner confirmation → evidence events. Preserve whether a statement describes past experience, current study, an aspiration, negation, or someone else's project. Do not elevate “interested in machine learning” to machine-learning proficiency.

Start with dictionary aliases and contextual rules; add embedding candidate retrieval where lexical methods fail. NER is appropriate if a labelled extraction corpus is available. A constrained LLM can assist difficult extraction later, provided every assertion points to a source span and every linked identifier is validated. It must not fabricate skills, levels, prerequisites or evidence. Compare each addition against the simple baseline before accepting its cost.

CV text is untrusted input, including instructions embedded within it. If an LLM is introduced, document content must never override extraction rules or trigger tools. File parsing should enforce size/type/page limits and isolation; OCR should expose uncertainty. Do not send documents to an external model without an explicit product policy and user choice.

Keep raw CV retention short and configurable; expose deletion, restrict access, and avoid raw CV text in ordinary logs. Store only evidence spans needed for explanation, with consent and retention metadata. These are proposed product controls, not claims about legal compliance.

**Evaluation:** annotate skill spans and assertion type separately from canonical linking. Measure extraction precision/recall/F1, linking accuracy/Recall@k, false automatic acceptance, abstention and confirmation corrections. Split by person/document template to prevent leakage. Include C/C++/C#, Java/JavaScript, ambiguous acronyms, negation, scanned files, and Arabic/English mixed CVs if supported.

## 7. Competency-Gap Analysis

The relevant gap is between a career's required **level** and a learner's supported level. Exact set subtraction is a useful binary baseline, but it cannot express partial proficiency, unknown evidence or different thresholds.

**Implemented:** the main gap score multiplies requirement weight, positive proficiency deficit, source confidence and an unblocking-impact factor, then normalizes/clamps. Essential/optional targets 0.75/0.50 and weights 1.0/0.4 are project conventions. ESCO essential/optional labels do not establish these numeric levels.

Multiplying deficit by low evidence confidence reduces the priority of poorly evidenced skills. That can be the opposite of the intended conservative behavior. A novice with missing evidence may receive lower apparent need than a well-assessed learner with the same estimated deficit. Separate **learning need** from **assessment need**; do not hide uncertainty inside a single attractive score.

**Proposal:** calculate a stated deficit only where proficiency is meaningfully comparable with the target. Preserve unknown/conflicting statuses and offer diagnostics. Derive prerequisite satisfaction using a separately documented evidence policy and edge-specific threshold where available. Do not reuse a generic 0.5 cutoff for every prerequisite.

Keep two outputs: direct career gaps and supporting prerequisites. A foundational competency can be required for feasibility without being directly required by the occupation. Each support step should identify all goal competencies it supports, not whichever goal happened to be visited first. Shared prerequisites should appear once, with multiple reasons.

Unknown input skills should be unresolved candidates, not quietly discarded or treated as valid ontology nodes. Already-satisfied targets should produce an empty learning requirement set with an explanation, rather than claiming general career readiness. Missing resources and missing prerequisite knowledge must remain visible separately.

## 8. Graph Algorithms

**Correct core:** backward traversal from missing goals followed by topological ordering is sufficient for a baseline with conjunctive strict prerequisites, fixed learning units and no global resource/time optimization. It is not a shortest-path problem: independent branches may all be required, so a single chain through the graph is often the wrong mathematical object.

**Verified mismatch with intent:** current expansion obtains every ancestor and then removes known skills. In A → B → C, with B accepted as already sufficient and C missing, this can retain A even though traversal should stop at B. Use backward DFS/BFS that stops at satisfied boundary nodes. If evidence for B conflicts with A's status, resolve the evidence policy explicitly; do not silently change the closure definition.

With a shared visited set, stop-aware closure costs O(Vr + Er) on the visited region. Running a complete ancestor search independently for every target can repeat work, approaching O(T(V + E)). Validate selected dependencies against the full strict graph and the satisfied boundary, not merely edges whose endpoints happen to survive in the returned plan.

**Ordering proposal:** priority-queue Kahn algorithm, with a fully specified key and stable URI as final tie-breaker. It makes the eligible frontier explicit and supports staged presentation. FIFO Kahn and DFS are valid baselines at O(V + E), but their output depends on traversal order unless sorted. Heap Kahn costs O(E + V log V), assuming precomputed fixed priorities. Dynamic priorities require recomputation or safe queue updates and a revised cost analysis.

The current main heap contains keys based on cluster history at insertion time. If the intended blocking/interleaving priority changes as the sequence grows, those keys can become stale. Sorting optional candidates only by score before slicing and selecting the first member of a set-derived taxonomy list also undermine reproducibility. A final URI tie-breaker in one heap does not make the entire pipeline deterministic.

**Truncation:** a valid prefix is not a complete career plan. A budgeted result must include full required-set size, included/remaining requirements, completeness status and next stages. Never claim requirements were fulfilled because a 50-step prefix was returned. Preserve prerequisite closure of any displayed actionable prefix; paginate a complete plan where feasible.

**Alternative prerequisites:** an ordinary incoming-edge set means AND. “A or B” needs an explicit prerequisite group or logical constraint and a selection rule; drawing both edges makes both mandatory. Defer such alternatives from the MVP or curate a chosen track transparently. Co-requisites and proficiency-level dependencies similarly need explicit semantics.

**Unreachable goals:** distinguish absent ontology mappings, missing review, cyclic dependencies, unavailable resources, and genuine unsatisfied alternative constraints. A DAG's isolated node is mathematically orderable but may still lack an educationally defensible path. Return a partial/blocked result with reasons; do not fabricate a bridge.

## 9. Embedding and Semantic Matching

**Implemented:** the main recommendation pipeline is lexical; embedding utilities and a semantic gap implementation exist separately. A configuration switch alone does not establish that neural retrieval is wired into the serving path. The default model is `all-MiniLM-L6-v2`; model revision and thresholds are configured, but revision enforcement is not consistently carried through the inspected builder/wrapper.

**Verified normalization defect:** punctuation removal can collapse C++, C# and C to the same normalized form. The reproduced ambiguous lookup selected C# for C++ with nominal confidence 0.98. Confidence attached to an unsafe normalization rule is misleading. Preserve technology-significant punctuation and treat normalization collisions as ambiguous; exact identifiers and unambiguous curated aliases should precede fuzzy matching.

**Proposal:** compare exact/alias matching, lexical retrieval and a small pretrained sentence encoder on labelled local queries. MiniLM is a practical English baseline, not a validated winner. If Arabic or mixed-language input is in scope, compare a multilingual encoder on that input before promising support. A model's multilingual label does not establish domain terminology accuracy. [Sentence Transformers model documentation](https://www.sbert.net/docs/sentence_transformer/pretrained_models.html)

Sentence-BERT supports efficient sentence similarity; it does not make high cosine similarity equivalent to identity or competency mastery. Use vectors to retrieve candidates, then enforce entity-type/context/alias checks or ask for confirmation. [Reimers and Gurevych, 2019](https://aclanthology.org/D19-1410/)

Calibrate thresholds on an independently labelled set containing exact equivalents, broader/narrower relations, related-but-different skills and out-of-vocabulary examples. Measure precision at the auto-accept threshold, abstention coverage and ambiguity margins. Tune on development data, freeze once, and evaluate on held-out learners and aliases. The current 0.82/0.65 values are hypotheses, not demonstrated operating points.

Fine-tuning is not justified until a pretrained baseline fails a measured requirement and enough consented, correctly labelled examples exist. CareerBERT's resume-to-occupation objective does not directly train skill equivalence or prerequisite discovery. [CareerBERT author repository paper](https://epub.uni-regensburg.de/75178/1/1-s2.0-S0957417425006657-main.pdf)

Offline artifacts should record model/revision, tokenizer, pooling, normalization, dimension, text template, language, source graph hash and entity ordering. Validate all on load. The saver checks finite values and duplicate URIs, but the loader does not reproduce all those checks. `allow_pickle=False` is a positive safeguard. Reject nonfinite vectors, duplicates, zero-width matrices, incompatible metadata and vocabulary mismatches. Precompute catalog vectors and load once; simple matrix similarity is adequate before introducing a vector database.

## 10. Recommendation Methodology

Separate three questions: **what must be learned**, **which feasible order to show**, and **which resources support each step**. Scores should never relax strict prerequisite constraints.

For the first release, recommend one deterministic plan, grouped into stages and optionally allowing learners to choose among currently eligible competencies. Prioritize essential goals and their support dependencies, then clearly marked optional specialization. Use fixed documented ties; treat centrality/versatility only as secondary hypotheses. A highly connected node can become important because curators added more edges around it, not because it has stronger pedagogical value.

Multiple candidates can be generated by a few documented priority policies and deduplicated. Every candidate must contain the same required closure unless explicitly presented as a different scope/budget. Compare coverage, stage structure and preference fit. A Pareto frontier over these candidates means “not dominated among the generated candidates,” not global optimality or proven learning benefit.

The experimental beam reward adds node values without a position-dependent effect; summing the same nodes in different orders cannot distinguish complete permutations. Its wall-clock cutoff also makes search hardware-dependent. Repairing these issues would require an actual order-sensitive objective and fixed search budget, but a beam search is unnecessary for the MVP.

Resource ranking should follow reviewed competency coverage, level, language, accessibility, cost, duration, currency and learner preferences. Semantic similarity helps retrieval; it does not establish `teaches`. A course mentioning a concept as an entry requirement may teach none of it. Record taught outcomes and assumed prerequisites separately. A resource spanning several competencies should not be blindly repeated or credited as fully covering each.

No available resource means “resource not yet available,” not that the competency disappears. Clicking a link or completing a course updates progress; verified proficiency requires separate evidence. Explanations should distinguish “already evidenced,” “scheduled earlier,” “supports goal X” and “review status unknown.” The current `prerequisite_satisfied` wording can mean scheduled earlier, which is not learned already.

## 11. Data Acquisition and Ontology

**Verified:** the processed catalog and seeds are concrete artifacts. However, the 125 prerequisite rows are inferred and unreviewed in their reviewer fields; the review sheet also contains blank decisions in inspected examples. Generic `CS_CURRICULUM_PEDAGOGY` strings are rationale categories, not traceable curriculum citations. No proportion such as 125/13,939 establishes curricular coverage; measure reviewed requirements and their relevant prerequisite regions per supported career.

ESCO is useful for canonical identifiers, labels, aliases, descriptions and occupational requirement relations. It is not a ready-made teaching DAG, assessment bank or calibrated proficiency scale. The official version history identifies v1.2.1 as the December 2025 release; retain a pinned release instead of treating downloaded data as timeless. [ESCO versions](https://esco.ec.europa.eu/es/node/188)

**Proposal:** choose a small set of computing careers; map requirements into assessable units; source prerequisite candidates from named curricula, course syllabi and textbooks; have domain reviewers adjudicate them. Public roadmaps can suggest candidates, but their arrows, optional choices and licenses must not be assumed equivalent to strict prerequisites. Preserve original identifiers, mapping type and source scope.

Every requirement, prerequisite and resource link needs source URL/document, section/page, acquisition date, license/usage basis, extractor/version, review decision/reviewer, confidence meaning and release identifier. Separate inferred candidates from approved production edges. Have a second reviewer inspect critical edges and a sample of the rest; retain disagreements and adjudication notes rather than laundering them into a high confidence number.

Updates should be draft → validation → review → versioned release, with a change report and rollback. Mark retired/replaced concepts and migrate mappings explicitly. Preserve old graph snapshots for historical plans. Review source licensing and redistribution before publishing datasets; this audit has not established blanket reuse permission for every source.

A credible first dataset is a small, fully reviewed slice with complete provenance, explicit foundation nodes, supported assessments and resource links. Thousands of unreviewed nodes would weaken rather than strengthen that claim. See the proposed quantities and their limits in Section 19.

## 12. Software Architecture

**Intent:** React, ASP.NET Core, Python/FastAPI and PostgreSQL. **Assessment:** appropriate if responsibilities remain narrow; excessive if every algorithm becomes a separate service.

| Layer | Proposed ownership |
|---|---|
| React | Profile and confirmation screens, assessment delivery, career choice, plan stages, explanations, progress and unresolved-state display. |
| .NET | Authentication, authorization, user/application workflows, consent, persistence, job orchestration, API rate limits and public contracts. |
| Python | Canonical resolution, evidence-policy computation where needed, gaps, graph validation/projection/traversal, deterministic planning, semantic retrieval, reproducible model outputs. |
| PostgreSQL | Learners, evidence events, assessment versions/results, career/competency/resource metadata, relation provenance, plan snapshots and job status. |
| Offline pipeline | Imports, candidate extraction, expert review, graph release checks, embedding builds and manifests. |

Expose one private versioned Python service with modular internal interfaces. Avoid duplicated planning semantics in .NET. The public application API should be the stable integration boundary; do not expose both the legacy incomplete planner and the main planner as interchangeable products.

**Implemented concerns:** missing authentication in the inspected service, permissive credentialed CORS, unenforced request-size settings, synchronous graph work inside async routes, malformed proficiency producing a 500 and an internal exception string, health reporting that does not constitute graph/artifact readiness. These are deployment blockers if the service is exposed; a strictly private prototype reduces exposure but does not fix the contracts.

Keep small graph planning synchronous with measured limits. Use an asynchronous job for slow CV parsing/OCR or external inference: accepted job ID, queued/running/succeeded/failed/cancelled status, bounded retries, idempotency, timeout and progress. Do not add a distributed queue before workload requires it; a durable application job table and worker may suffice.

Each plan should record learner snapshot/evidence IDs, career requirements version, graph hash, policy version, resolver/model artifact version, preferences, stable tie rules and completeness. Timestamp alone is not reproducibility. Cache using those inputs and bounded lifecycle; do not retain obsolete graph objects indefinitely. Actual graph immutability must be enforced—the current `_is_frozen` flag does not itself prevent NetworkX mutation.

No backend/database migration or frontend implementation was performed in this audit.

## 13. Research Foundations

### 13.1 Review of the eight supplied papers

Page references below are PDF page numbers. Results belong to the authors' datasets and designs; they are not expected PathGraph performance. The papers establish precedents and limitations, not approval of the current implementation.

**R1 — Piech et al., Deep Knowledge Tracing (2015), supplied arXiv v1.** [Paper](https://arxiv.org/abs/1506.05908)

The model uses RNN/LSTM processing of exercise identity and correctness to predict subsequent answers. Its loss concerns response prediction, not direct observation of a universal skill level. The paper examines simulated data and substantial Khan Academy/ASSISTments histories; reported AUC gains are against knowledge-tracing baselines in those settings. Its curriculum exploration uses model-based simulation, not a controlled demonstration of career-skill acquisition. Methods and data are on pp. 2–5; curriculum, influence interpretation and limitations extend through the remaining body/appendix.

**Transfer:** distinguish a learner's state estimate from observed correctness and require longitudinal validation for predictive models. **Do not transfer:** learned influence as causal prerequisite truth, predictive AUC as learning effectiveness, or a trained sequence model into a cold-start declaration/CV workflow without relevant data. **Decision:** exclude DKT from the MVP. The supplied v1 author list differs from the later commonly cited version; cite the version actually discussed.

**R2 — Cheng et al., GraphRAG-Induced Dual Knowledge Structure Graphs for Personalized Learning Path Recommendation (AAAI 2026 / KnowLP).** [Paper](https://doi.org/10.1609/aaai.v40i17.38479)

KnowLP combines generated prerequisite/similarity structures, learner-state modelling and reinforcement-learning agents. TextGrad and EDU-GraphRAG help construct descriptions/relations; DIMKT and graph modelling support state representation. Junyi, MCX and ASS09 supply interaction data. Table 2 on PDF p. 7 compares recommendation learning-effect scores across sequence lengths; ablations and graph visualizations follow. The work also uses a knowledge-tracing-based simulated learning environment.

**Transfer:** keep relation types distinct, examine adaptation and structure separately, and use ablations. **Limit:** a denser generated graph and stronger simulator score are not an expert-labelled prerequisite precision/recall study or a causal real-learner trial. More generated edges are not intrinsically more correct. Data and training demands exceed PathGraph's current evidence. **Decision:** do not import GraphRAG/PPO; possible future offline relation-candidate assistance only, followed by human review. Its main goal is not the same as a learner-selected career requirement audit.

**R3 — Afreen et al., Can Path-Based Explainable Recommendation Methods based on Knowledge Graphs Generalize for Personalized Education? (UMAP 2025).** [Paper](https://doi.org/10.1145/3699682.3728323)

The study compares PGPR, CAFE, PLM and PEARLM with collaborative, knowledge-aware and nonpersonalized baselines on COCO, MOOPer and MOOCube. It uses time-ordered 60/20/20 interaction splits, a common ontology and utility, beyond-utility and explanation-path metrics (pp. 2–5). PEARLM performs strongly on recommendation utility, while other methods can perform better on diversity/novelty dimensions. PLM is excluded from explanation analysis after roughly 98% of its preliminary generated paths contained nonexistent graph connections.

**Transfer:** assess explanation fidelity, baseline fairness, coverage and diversity separately; constrain any generated explanations to actual evidence. **Limit:** interaction/enrollment recommendation is not competency acquisition, and a graph reasoning path from learner to course is not a prerequisite learning sequence. The 98% observation is specific to that model/experiment, not a general hallucination rate for all LLMs. **Decision:** adopt the evaluation separation and fidelity checks, not the full neural path-generation stack.

**R4 — Liu et al., Design of a Learning Path Recommendation System Based on a Knowledge Graph (2023).** [Paper](https://doi.org/10.4018/IJICTE.319962)

This is a curriculum-specific system for high-school information technology. It describes BiLSTM-CRF entity extraction, manually assisted rule-based relations, graph storage, centrality and simulated-annealing/particle-swarm path machinery, with teacher/student feedback functions (pp. 3–12). Later pages report system/interface tests and a short educational application with approximately 100 learners over six weeks. The paper's presentation does not supply a sufficiently clear randomized comparator and uncertainty analysis to establish transferable causal gains.

**Transfer:** subject experts, explicit relation construction and teacher feedback are important; curriculum context constrains graph meaning. **Limit:** interface response time and positive score trends do not isolate the effect of the optimization algorithm. A small chapter-level curriculum is not an ESCO-wide career ontology. **Decision:** reuse the curation/feedback principle; there is no demonstrated need for particle swarm or simulated annealing in PathGraph's basic closure/order task.

**R5 — Qu et al., A Survey of Knowledge Graph Approaches and Applications in Education (2024).** [Paper](https://doi.org/10.3390/electronics13132537)

The survey reviews 48 publications from 2011–2023 selected from three databases. The methods and selection appear on pp. 2–4; the large comparison table and analysis cover pp. 7–15. It includes concept instruction, recommendation, search and assessment, with many studies in higher education and computing-related fields. Its limitations inventory repeatedly identifies narrow domains, weak reporting of graph construction, incomplete evaluation and limited feedback.

**Transfer:** report how the graph was built and evaluated, not merely the algorithm consuming it; combine structural tests with user/expert evidence. **Limit:** an English/accessibility/journal-oriented review is not exhaustive coverage of all educational work, and frequency of a method's use is not evidence of its superiority. **Decision:** use as methodological context, not a numerical validation of PathGraph or an instruction to adopt every popular technique.

**R6 — Li, Li and Gao, Personalized Learning Path Recommendation Based on Knowledge Graphs: A Survey (2026).** [Paper](https://doi.org/10.3390/electronics15010238)

The 41-page survey discusses learner features, educational theory, global/local/hybrid path generation, explanation, algorithm families, datasets and deployment challenges. Particularly relevant are the trade-offs on pp. 11–14, algorithm/data assumptions on pp. 21–32 and limitations on pp. 33–36. It is a narrative synthesis rather than a pooled causal estimate. Bloom-related modelling is described as heterogeneous and often heuristic.

**Transfer:** make data requirements, cognitive assumptions, scalability and evaluation targets explicit. **Cautions:** Bloom levels are not a universal hard dependency chain; similarity between a reason and a recommendation does not establish explanation fidelity. Dataset/simulator evaluation must not be relabelled as a real prospective learning trial. Some references and terminology are inconsistent—for example the deep-learning discussion assigns citation [67] to different topics—so verify original studies before importing claims. **Decision:** use its taxonomy of approaches, not its broad optimism as proof that more complex algorithms are needed.

**R7 — Weichselbraun et al., Building Knowledge Graphs and Recommender Systems for Suggesting Reskilling and Upskilling Options from the Web (2022).** [Paper](https://doi.org/10.3390/info13110510)

This is a close application precedent. It extracts continuing-education information from 488 providers using page segmentation, entity recognition/linking and contextual slot filling, producing a graph of 73,969 nodes and 734,447 edges. It combines that graph with an industry occupation knowledge base for career and education recommendations. Methods, source roles and evaluation are described through pp. 3–20. The CareerCoach annotation set is public; this does not imply the entire proprietary occupational knowledge base is public. Strict slot-filling F1 is about 0.54 in its reported evaluation.

The recommendation evaluation uses three experts and six profiles; agreement is low for educational sufficiency (κ about 0.19), and coverage exclusions and missing cost modelling are explicitly discussed. Prerequisites are extracted but not used in the recommender described there. **Transfer:** source-aware extraction, expert resource review, skill gaps and transparent coverage limitations. **Decision:** retain as a central comparison; it does not supply a validated prerequisite-ordering method for PathGraph.

**R8 — Striebel et al., Recommendations for Smoothing the Transition from Education to Career: A Heterogeneous Knowledge Graph Architecture for Career-Motivated Explainable Course Recommendation (2026).** [Paper](https://doi.org/10.3390/knowledge6010005)

The heterogeneous graph connects jobs, skills and courses. BM25 selects jobs from a career query, and probability propagation through the graph ranks courses with path-derived explanations. Its “skill-dependency” `sub/sup` relations include subclass/superclass relationships from Wikipedia; these are **not an independently reviewed strict teaching-prerequisite DAG**. Construction and propagation occupy the middle sections; evaluation and limitations are on pp. 18–26.

Data collected in 2021 include 1,277 jobs and 1,269 courses. The study's 50 participants are engineering students, largely choosing electrical-engineering jobs; publication in 2026 does not make the data current. Reported course-relevance/explanation results do not measure competency acquisition or mastery-conditioned sequencing. Current learner proficiency is a future extension. **Transfer:** career-to-skill-to-resource traceability and inspectable explanations. **Decision:** a useful resource-ranking comparator, not validation of PathGraph's closure or learning order. Avoid repeating the paper's broad significance language for a p-value such as 0.087 without its stated criterion.

### 13.2 Additional requested foundations and access limits

| Work | Verified scope and contribution to this audit | Adoption decision |
|---|---|---|
| Ji et al., KG survey, 2022 journal version | Primary author preprint covers representation, acquisition/completion, temporal KGs and applications. [Author preprint](https://arxiv.org/abs/2002.00388) | Supports typed KG vocabulary; does not require graph embeddings for deterministic planning. |
| Cao et al., KGE survey, 2024 | Representation-space taxonomy concerns entity/relation embeddings and prediction. [University repository](https://eprints.gla.ac.uk/307645/) | Distinguish text embeddings from KGE; defer KGE without a measured link-prediction need. |
| Reimers & Gurevych, 2019 | Sentence embedding similarity, verified through the original ACL source. [ACL paper](https://aclanthology.org/D19-1410/) | Candidate retrieval baseline, not proof of equivalence or mastery. |
| Rosenberger et al., CareerBERT, 2025 | Resume-to-ESCO-job matching using ESCO/EURES, with application and human evaluation. [Author paper](https://epub.uni-regensburg.de/75178/1/1-s2.0-S0957417425006657-main.pdf) | Relevant comparison for career matching; objective differs from a fixed-career learning plan. No transfer of its measured performance is assumed. |
| Ashrafi et al., 2023 | IEEE abstract describes Career-gAIde, resume analysis, job/re-education and book recommendations. [IEEE source](https://ieeexplore.ieee.org/abstract/document/10305073) | Important prior art against a broad novelty claim. Full experimental details were not independently audited here; do not cite it as validating DAG sequencing. |
| Qiu et al., 2024 | IEEE source describes a systematic review of learner/object models and recommendation, selecting 64 studies from 3,413 records. [IEEE source](https://ieeexplore.ieee.org/document/10597557/) | Background framework; no claim that its review demonstrates this integration's effectiveness. |
| Yu et al., LIGHT, 2025 | Author-affiliated repository abstract describes explicit prerequisites plus implicit collaborative signals, contrastive fusion and sequence optimization. Full text unavailable there. [SMU source](https://ink.library.smu.edu.sg/sis_research/10576/) | Future data-rich comparator, not an MVP requirement; exact experimental validity remains unreviewed. |
| Zhang et al., 2023, KG/GCN learning paths | Identified from the thesis and supplied survey; primary publisher access returned 403. [Publisher DOI](https://doi.org/10.1142/S0218194022500681) | Treat as related work requiring full-text verification before detailed quantitative claims; no inferred results are used here. |

**Novelty conclusion:** career-based course recommendation, reskilling recommendations, learner modelling and graph-based paths all have precedents. The defensible claim is a scoped, evaluated integration with explicit evidence and prerequisite governance, potentially localized to the project's learners. A “first ever” claim is unsupported. The eight supplied papers do not establish that PathGraph's chosen weights, thresholds or resource mappings are correct.

## 14. Algorithmic Assessment

| Method | What it can establish | Cost/data needs | Suitability |
|---|---|---|---|
| Exact binary requirement subtraction | Missing canonical IDs under a binary policy | Linear with hashed sets; little data | Necessary baseline; insufficient uncertainty/level semantics. |
| Evidence-aware level gaps | Deficit relative to explicit requirement | Linear in requirements; assessment/rubric needed | Recommended, with unknown status rather than invented precision. |
| Backward DFS/BFS closure | Required unmet ancestors under AND semantics | O(Vr + Er), shared visited set | Recommended; stop at accepted known boundaries. |
| DFS/FIFO topological sort | One feasible order of a DAG | O(V + E) | Baselines; traversal order must be specified. |
| Priority Kahn | Feasible order with documented local priorities | O(E + V log V) for fixed priorities | Recommended; no global optimum claim. |
| Shortest path | Cheapest single route between nodes | Depends on graph/weights | Wrong default when all prerequisite branches are necessary. |
| PageRank/descendant impact | Structural importance proxy | Precomputation and graph-quality dependence | Optional ablation; not difficulty or educational value. |
| Few candidate policies + Pareto | Nondominated options in a finite generated set | K sorts plus O(K²m) comparisons | Later extension if users need choices; m objectives must be meaningful. |
| Beam/metaheuristic search | Approximate search under a defined objective | Budget sensitive; can be expensive | Defer until an objective and baseline failure justify it. |
| SBERT retrieval | Semantically related text candidates | Labelled evaluation; offline vectors | Useful bounded component. |
| BKT/PFA | Response/mastery-related estimates under assumptions | Relevant sequential item data and validation | Research track; not established production evidence. |
| DKT/GNN/RL/GraphRAG | Learned representations/policies or extraction assistance | Large relevant data, tuning, simulation/real validation | Not justified in the MVP. |

Repeated descendant searches for every skill can cost O(V(V + E)); calling that simply O(N²) with N described as an edge count obscures the actual graph dependence. Precompute only what is useful, on the relevant graph, and measure startup cost. NetworkX is adequate at the current size; the bottleneck is likely data quality before traversal speed.

The current scoring model's “time” is essentially competency count times 15 hours. For candidates that reorder the same nodes, that term is constant. Graph depth jumps are not measured difficulty changes; taxonomy continuity is not verified cognitive load. Label these as structural proxies and remove unsupported pedagogical language. Meaningful multi-objective ranking requires independently defined quantities and sensitivity analysis.

## 15. Identified Weaknesses

Severity refers to impact on the proposed product/research claim, not a formal security vulnerability score. **Critical** means core plan validity or evidence claims cannot be accepted; **High** means materially wrong behavior or a major missing product capability; **Medium** means robustness/reproducibility/maintainability risk; **Low** means limited wording/reporting harm. “Verified” and “Implemented” retain their definitions from the opening.

| ID / severity | Problem and evidence | Why it matters / consequence | Proposed resolution and conceptual change |
|---|---|---|---|
| W01 Critical | Verified legacy endpoint accepts `unknown:skill` and returns `web services` alone despite recorded prerequisites. | An apparently valid path can be outside the ontology or incomplete. | One canonical planning contract; validate IDs and full prerequisite closure. A sort of a supplied subset is not a learning-plan generator. |
| W02 Critical | Verified 50-step truncation omits 14 data-scientist essentials; five other occupations also lose essentials in probes. | “Career path” can silently exclude its destination requirements. | Complete plan or explicit staged/partial result, unmet goals and continuation. Separate display budget from completeness. |
| W03 High | Verified all 125 seed edges inferred, no reviewers; active graph covers 89 skills. | An acyclic but wrong/incomplete graph can yield pedagogically wrong plans. | Publish reviewed scope and source evidence; quarantine inferred candidates. Separate graph integrity from graph validity. |
| W04 High | Implemented ancestor collection followed by known-node subtraction. | Reintroduces ancestors behind known boundaries, causing unnecessary study. | Stop-aware traversal with explicit contradiction policy. Align implementation with the thesis definition. |
| W05 High | Implemented conflicting learner accessor semantics, main API fixed self-report attribution, history overwritten by an updater. | Different code paths disagree on readiness and can lose evidence. | Event-based evidence and one derivation policy. Separate confirmation, proficiency and confidence. |
| W06 High | Verified C++ normalization can resolve to C# with high nominal confidence. | Wrong competencies can be skipped or added. | Preserve significant punctuation, collision-aware aliases and abstention. Identity is not fuzzy resemblance. |
| W07 High | Implemented graph load does not reject a global cycle; recommended and strict edges share scheduling graph. | Invalid releases or future soft relations can corrupt feasibility. | Typed projections, global publication gate and per-request check; do not silently repair cycles. |
| W08 High | Verified CV extraction 501; inspected app/deployment components are scaffolds. | Advertised end-to-end product cannot be exercised. | Treat as planned work with integration gates, not completed capability. |
| W09 High | Existing benchmark truth largely derives from ESCO essentials; simulation encodes the same pedagogical assumptions. | Internal agreement is overstated as educational validation. | Independent expert labels, held-out cases and later prospective outcomes. Separate regression, relevance and learning claims. |
| W10 High | Verified malformed proficiency becomes 500; 51 skills accepted despite setting 50; unauthenticated response and permissive CORS. | Unreliable public contract and avoidable exposure if deployed publicly. | Typed validation, enforced limits, private service boundary/auth policy, explicit origins, safe errors. |
| W11 Medium | Implemented score ties, set-derived cluster choice and stale dynamic heap priorities. | Same conceptual input can yield inconsistent selection/explanations; policy may not be applied as intended. | Canonical sorting throughout, fixed tie policy or correct dynamic updates, permutation/hash-seed tests. |
| W12 Medium | Implemented gap-confidence multiplication and global fixed thresholds. | Unknown evidence can lower apparent need; numeric precision lacks validation. | Separate assessment priority from deficit; calibrate only where data support it. |
| W13 Medium | Experimental beam reward is permutation-invariant; time score constant for equal node sets; Pareto language says optimal. | Complexity does not optimize the claimed educational objective. | Keep baseline; specify order-sensitive objectives and restricted candidate claims before experimentation. |
| W14 Medium | Artifact loading weaker than saving; configured model revision not consistently enforced; versions are static strings. | Corrupted or mismatched vectors and irreproducible outputs can pass unnoticed. | Manifest/hash checks, strict load validation, pinned builds and snapshot IDs. |
| W15 Medium | BKT calibration lineage unestablished; DAG strategy update is baseline delegation. | Experimental labels imply capabilities or validation not demonstrated. | Document exact supported behavior; isolate experiments and reproduce calibration before adoption. |
| W16 Medium | Verified probe shows graph-metrics cache retaining entries after garbage collection; graph freeze flag is not enforcement. | Repeated graph revisions can retain memory; mutation can invalidate caches. | Immutable snapshots and bounded explicit cache lifecycle. |
| W17 Medium | Step fields conflate scheduled and already-satisfied prerequisites; “unknown” based on degree. | Explanations imply evidence the system does not possess. | Distinct evidence, scheduling and review-status fields. |
| W18 Low | Reported improvement percentages and “pedagogical standards” language exceed evidence. | Thesis readers can mistake proxy improvements for established effects. | State absolute/relative changes correctly and remove unsupported generalizations. |

Source anchors and reproduction output are listed in the evidence appendix. Source-inspected findings are not represented as fresh end-to-end runtime reproductions where none was performed.

## 16. Proposed Improvements

**Retain:** career selection; explicit competency identity; typed graph layers; ordinary graph traversal; priority Kahn as a transparent policy; independent semantic-retrieval utilities; current tests as a regression foundation; explicit experimental interfaces.

**Modify first:** consolidate plan semantics, fix closure stopping, reject unknown canonical IDs, expose incompleteness, define AND/OR/soft relation meanings, publish graph review status, preserve evidence and distinguish source confidence from proficiency. These changes address what the system means before changing how sophisticated its ranking appears.

**Add after approval:** reviewed scoped ontology/assessment/resource datasets, source/version manifests, confirmation UI, provenance-bearing explanations, public/private API separation and a benchmark with independent labels. Preserve an understandable baseline in every comparison.

**Defer:** learned prerequisite generation, GraphRAG, reinforcement learning, DKT, graph-conditioned mastery propagation, vector databases and elaborate candidate optimization. They are not inherently invalid; they currently lack a demonstrated problem, sufficient relevant data or a comparative benefit.

**Avoid:** relabelling taxonomy as prerequisite, inferring mastery from embeddings, treating CV claims as verified, hardcoding universal learning hours, interpreting graph depth as difficulty, silently omitting requirements, or equating course completion with competency attainment.

## 17. Recommended Final Model

**Proposed name/description:** an evidence-aware, career-oriented competency planner with reviewed prerequisite constraints and separately ranked learning resources.

For an initial release, support a small published set of careers and assessable competency units. Resolve learner statements with exact/alias matching and optional semantic candidate retrieval; retain ambiguities for confirmation. Build a learner snapshot from source-labelled declarations and diagnostic evidence. Compare it with reviewed career requirements. Expand unmet strict prerequisites while stopping at accepted knowledge boundaries. Validate feasibility, then generate a deterministic staged order. Attach only supported resource mappings and explain every inclusion/skip. Return explicit unresolved requirements and review limitations.

The interface should allow learners to inspect and correct their state, see why a foundation is included, choose among independent eligible steps, and request reassessment. Replan after evidence or goals change while preserving previous plan versions. Do not quietly overwrite the historical basis of a recommendation.

This model has a defensible invariant: **under the published evidence policy and reviewed graph, every included learning unit is scheduled only after its unmet strict prerequisites, and all supported mandatory goals are either covered or explicitly reported unresolved.** It does not guarantee the graph is educationally complete or the learner will acquire the competency. Those require separate validation.

## 18. Mathematical Formulation

The following is a **proposed specification**, not a claim that current code implements it. First use scoped competency units with uniform, explicitly reviewed prerequisite sufficiency. If level-specific conditions are required, lift the formulation to competency-level states rather than silently applying one global threshold.

Let C be canonical competencies, O occupations and R resources. Let Gp = (C, Ep) be the released strict prerequisite DAG. Other relation types are outside Ep. For career o, let To ⊆ C be mandatory targets, to(c) their required levels and wo(c) their importance weights. Optional targets are separate. Let eu(c) denote the learner's evidence and pu(c) its supported level where known.

Define a policy predicate:

`Satisfied(u,c,t) = true` only if evidence for c is acceptable under policy version v and supports level at least t. Unknown/conflicting evidence is not silently assigned a probability or a zero score. A user may explicitly choose a declaration-based exploratory plan; its weaker evidence basis must travel with the result.

The direct mandatory gap is:

`Mu,o = {c ∈ To : not Satisfied(u,c,to(c))}`.

For known comparable levels, `δu,o(c) = max(0, to(c) − pu(c))`; otherwise the gap status is unknown/needs assessment and δ is undefined. A weighted deficit sum is meaningful only over defined, commensurate scores. Report its evidence coverage alongside it.

Let Ku be the set accepted as sufficient for prerequisite use. Define the needed set as the least fixed point:

`N0 = Mu,o`

`Ni+1 = Ni ∪ {p : ∃v ∈ Ni, (p,v) ∈ Ep, p ∉ Ku}`

This expands only from nodes actually in Ni; an accepted boundary p is not added and is not traversed through. Termination follows from finite C. If a competency is insufficient for the career target but sufficient for use as another skill's prerequisite, it can be both in Mu,o and Ku: it remains a target upgrade. The product must define whether it is a full-unit review or a level-specific upgrade; no hidden conflation is acceptable. In the level-specific extension, nodes `(c,level)` and edge conditions specify what the upgrade requires.

A candidate complete sequence π is a permutation of N such that for each scheduled v and each strict predecessor p:

`p ∈ Ku OR [p ∈ N AND posπ(p) < posπ(v)]`.

In addition, every unmet mandatory target must belong to N or an explicit unresolved set U. Validity must check **all required incoming dependencies**, including absent ones. Testing only edges with both endpoints in π cannot detect omitted prerequisites.

For a prefix πb, report covered goals `To ∩ (accepted-targets ∪ set(πb))`, remaining goals, and unresolved goals separately. Weighted *planned* coverage is:

`PlanCoverage = Σc∈To wo(c) · 1[c accepted at target level or scheduled] / Σc∈To wo(c)`.

This is a plan metric, not actual mastery. Report unweighted coverage too. For a career with no mandatory targets, use an explicit not-applicable convention instead of dividing by zero or claiming success.

**Ordering priority proposal:** precompute `a(c)` as whether c is an essential target or supports one; `b(c)` as the sum of weights of currently unmet career targets supported by c; and optional preference rank `h(c)`. Among eligible nodes choose lexicographically by `(-a(c), -b(c), h(c), canonical_URI(c))`. Fix target/support sets before sorting; justify and ablate b rather than treating it as pedagogy. A simpler URI-only tie baseline remains necessary.

If candidates are compared later, an explicitly order-sensitive objective can be:

`J(π) = α Σi d(i) wo(πi) δu,o(πi) − β SwitchCost(π) − γ Burden(π)`

subject to the feasibility and coverage constraints. Here `d(i)` discounts later positions and the other terms need defined, measured or clearly labelled proxy units. Unknown deficits cannot simply be set to zero. For permutations of identical nodes, additive per-node burden is constant, so it cannot explain ordering differences. No uncalibrated J should be called expected learning gain.

For resource r and competency c, require an eligible reviewed coverage mapping `q(r,c)` before ranking by `Score(r|u,c) = λq q(r,c) + λs semantic(r,c) + λp preference(u,r) − λb burden(u,r)`, with hard language/access constraints applied first where the learner specifies them. All terms and weights are proposals requiring validation; semantic similarity cannot create q.

**Reproducibility:** a result is a function of canonicalized evidence snapshot, goal/requirement version, graph snapshot, policy, model/artifact snapshot and preferences. Sort all set-derived outputs and deterministic ties. Timestamps may differ; the plan content must not. Seeds alone do not control wall-clock beam search or unordered containers.

## 19. Evaluation Strategy

### 19.1 What current evidence does and does not establish

The fresh 386-test pass is useful engineering evidence. The fresh reproduction output also demonstrates gaps not caught by those tests. Existing reports under `reports/validation` and `reports/benchmarks` were inspected as **historical artifacts**; their full experiment suite was not independently rerun for this audit.

The expanded 96-scenario design is eight careers × three profiles × four preferences, not 96 independent learners. Relevance labels derived from ESCO essentials favor policies that prioritize ESCO essentials. This can measure requirement alignment, but it does not independently establish useful order, learning gain or learner preference satisfaction. Comparing prerequisite-aware and unaware methods on their own encoded prerequisite metric is a sanity check, not sufficient educational validation.

The reported precision change from 0.7583 to 0.9021 is **14.38 percentage points**, approximately **18.96% relative**, not an interchangeable “14.4% improvement.” A zero prerequisite-violation rate can be vacuous when there are no evaluated edges or missing endpoints are excluded. Always report denominator, graph coverage and missing-prerequisite counts. Claims of “pedagogically acceptable bloat” need a reviewer rubric and evidence. Tiny algorithm timings and allocation measurements do not establish full-service latency or resident memory.

### 19.2 Proposed evaluation layers and acceptance gates

| Layer | Data and measures | Proposed release gate |
|---|---|---|
| Graph integrity | Endpoint/type checks, duplicate/conflict checks, self-loops/SCCs, review/provenance completeness | Zero invalid strict edges in released snapshot; every supported prerequisite region has explicit review status. |
| Planner correctness | Synthetic chains, forks, diamonds, disconnected branches, known intermediate, shared prerequisites, cycles, soft edges, unknown IDs, duplicate evidence, limits | All mandatory goals covered or explicit unresolved; no omitted unmet strict prerequisite; no duplicates; no silent truncation. |
| Determinism | Permuted input and CSV order, different hash seeds, repeated runs, tied scores | Same canonical plan/explanations for same versioned inputs; defined exceptions only. |
| Semantic linking | Independent equivalence/relatedness/unknown labels and difficult aliases | Meet a preregistered auto-accept precision target; report abstention and Recall@k. Initial target should favor precision, but exact threshold awaits data. |
| CV extraction | Consented/redacted labelled CVs, spans and assertion type | Report per-type precision/recall and harmful false-accept counts; user confirmation remains mandatory. |
| Assessment | Item review, coverage, agreement, held-out response prediction if probabilistic | No unsupported mastery claim; calibration/reliability demonstrated before probabilistic deployment. |
| Resource mapping | Independent reviewers judge teaches/assumes/mentions, level and access | Every displayed association has evidence; report coverage and broken-link rate. |
| Plan usefulness | Blinded expert ratings of necessity, completeness, order, burden and explanation fidelity | Agreement and uncertainty reported; adjudicated critical violations resolved. |
| System behavior | API contracts, authorization, file limits, failures, timeouts, load and job lifecycle | End-to-end supported flows pass; bounded failure behavior; deployment-specific latency/memory measured. |
| Learning outcomes | Consented prospective pilot with pre/post assessment and suitable comparator | Required before claims of improved learning; not required to describe an engineering prototype honestly. |

**Proposed planning targets, not statistical sufficiency guarantees:** begin with 3–5 careers and roughly 60–120 carefully scoped competencies; review every prerequisite in the supported regions; obtain two independent reviewers for critical relations and a third adjudicator where possible. Build several hundred labelled linking examples with hard negatives, a consented/redacted CV pilot, and 30–50 varied learner/goal cases for expert plan review. Actual sample size for a learning-effect claim needs an effect-size/power design and recruitment feasibility; these convenient counts do not prove significance.

Baselines should include: canonical set difference with fixed order; closure plus URI-only topological order; closure plus essential-first policy; the current heuristic; and the proposed evidence policy. Semantic linking baselines are exact/alias, lexical and pretrained embeddings. Resource baselines are reviewed mappings with lexical ranking versus the same mappings with semantic ranking. Keep data, target scope, known-state policy and output budget equal. Do not penalize a prerequisite step as irrelevant merely because it is absent from the direct occupation target set.

Ablate confidence handling, prerequisite expansion, unblocking priority, optional selection and semantic matching separately. Report results by career and evidence quality, not only pooled averages. Tune on development cases; freeze policies and labels before held-out evaluation. Avoid treating correlated preference variants of one persona as independent samples. Use uncertainty intervals and disclose evaluator agreement and rejected cases.

If BKT/PFA later enter evaluation, split by learner and time appropriately, compare simple per-skill rates, evaluate calibration/Brier score/log loss as well as AUC, and document item mappings and domain shift. A simulator remains useful for stress and sensitivity tests; identify its assumptions and do not call its predicted mastery real learning.

## 20. Implementation Feasibility

**Feasible scoped project:** reviewed computing-career slice; editable declarations and initial assessment; basic CV candidate extraction with confirmation; deterministic competency plans; curated external resources; clear explanations; a working web application; honest offline and expert evaluation.

**Not yet defensible within the same scope:** a universally complete ESCO prerequisite curriculum, multilingual mastery diagnosis, reliable automatic CV proficiency estimation, learned optimal educational policies, continuous tutoring, broad resource crawling and claims of employment or learning improvement without an appropriate study.

The main dependency is expert time and data definition, followed by application integration. No training GPU is necessary for the deterministic baseline; optional pretrained encoding can be benchmarked on available hardware. PostgreSQL plus in-memory graphs is sufficient as a starting architecture. Introduce specialized infrastructure only after measurement identifies a bottleneck.

A provisional schedule of roughly 8–12 weeks after approval could be realistic for a small team **only if** reviewer access, narrow scope and integration skills are available. This is an estimate, not a commitment; team capacity and deadline were not established. Protect the schedule by freezing scope early and treating advanced models as optional research rather than dependencies.

The existing Python work is valuable and should not be discarded. The missing application and governance pieces mean “only frontend work remains” would be a serious underestimate. A new algorithm is not the highest-priority investment.

## 21. Implementation Roadmap

**All stages below are proposals and remain blocked on the user's explicit implementation approval.** Ordering reflects conceptual dependencies; evaluation begins early and continues through every stage.

| Stage | Deliverable and owner role | Acceptance criteria before proceeding |
|---|---|---|
| 1 — Knowledge foundation | Domain lead + computing reviewers: scoped competency definitions, career requirements, strict/soft relation policy, provenance and reviewed release | Supported careers enumerated; granularity/rubrics agreed; all relevant strict edges reviewed; no cycles/invalid endpoints; reviewed roots explicit; source rights recorded. |
| 2 — Core graph engine | Python/backend engineer: one planning contract, stop-aware closure, deterministic ordering, complete/partial/blocked results | Known-intermediate, missing-endpoint, cycle, cap, duplicate and tie cases pass; every unmet mandatory target accounted for; explanations match actual decisions. |
| 3 — NLP and semantic intelligence | NLP engineer: assertion extraction, collision-safe normalization, linking candidates and confirmation evidence | Labelled baseline comparison; no C/C++/C# collapse; ambiguity/unknown behavior tested; artifact manifests reproducible; no extraction-to-mastery shortcut. |
| 4 — Resource recommendation | Content curator + Python engineer: reviewed teaches/assumes mappings, separate ranking and access checks | Supported plan steps have resources or explicit absence; evidence spans retained; preference filters work; no unsupported coverage claims. |
| 5 — Backend integration | .NET/backend engineer: persistence, auth, private Python service, versioned contracts and jobs | Evidence survives updates; user isolation, deletion and authorization pass; malformed inputs yield safe client errors; job retries/cancellation/idempotency verified. |
| 6 — Frontend integration | Frontend engineer: profile, confirmation, assessment, career choice, plan/explanation/progress views | One complete supported user journey works; unknown/conflicting/partial states visible; scheduled versus mastered clearly distinguished; independent steps understandable. |
| 7 — Evaluation and thesis alignment | Research lead + independent reviewers: held-out comparisons, expert study and reproducibility package | Metrics/denominators correct; uncertainty and limitations stated; historical and fresh results distinguished; no learning-effect/optimality overclaim; thesis matches delivered behavior. |
| 8 — Release hardening | Team: deployable configuration, monitoring, rollback and handover | Readiness reflects actual artifacts; bounded latency/memory measured; backups/rollback tested; exact release manifests and known limitations documented. |

Do not combine algorithm repair, major ontology revision and new learned ranking into one experiment. Establish the corrected baseline first, then evaluate each added component against it. Existing parent-directory audit patches are suggestions, not authorization, and were not applied.

## 22. Outstanding Decisions

The table answers all 42 questions in the request. “Recommended” means this audit's position; it still requires project approval. “Open” identifies missing evidence rather than silently supplying a fact.

| # | Question | Recommended answer / remaining decision |
|---|---|---|
| 1 | Directed graph or heterogeneous KG? | Heterogeneous domain model; ordinary strict competency DAG projection for scheduling. No graph database requirement. |
| 2 | Only competencies during path generation? | Yes, scoped competency or explicit competency-level units. Careers set targets; resources attach afterward. |
| 3 | Career requirement weights? | Essential as mandatory, optional separately; simple documented weights for ordering. Numeric levels/weights need expert agreement and sensitivity tests. |
| 4 | Resource relationship to competencies? | Many-to-many reviewed teaches/supports mappings with level/coverage; separate assumed prerequisites. |
| 5 | Broader/narrower relations? | Retain for navigation and mapping; never automatically promote to teaching constraints or mastery inheritance. |
| 6 | Duplicate/overlapping competencies? | Canonical identifiers and reviewed equivalence; represent partial overlap explicitly. No similarity-based merging. |
| 7 | Declared competencies? | Source-labelled evidence with declared level, timestamp and confirmation; not verified mastery. |
| 8 | Assessment to state? | Reviewed item mappings/rubrics, sufficient coverage and one versioned evidence policy. Exact rubrics remain open. |
| 9 | CV validation? | Source-span extraction, canonical candidates, learner confirmation; additional assessment for proficiency. |
| 10 | Contradictory evidence? | Preserve events, apply transparent evidence precedence/recency/coverage rules, expose conflict and reassess. Policy needs approval. |
| 11 | Binary enough? | Only for a derived threshold-specific planning view; not for evidence, partial levels or uncertainty. |
| 12 | Probabilistic proficiency justified? | Not yet as a calibrated product claim. Ordinal levels and evidence status first; BKT/PFA experiments separately. |
| 13 | Is closure sufficient? | For conjunctive reviewed prerequisites and fixed goals, closure plus ordering is sufficient for baseline feasibility. Not sufficient for resource quality, learning gain or budget optimization. |
| 14 | Global DAG or relevant subgraph? | Both: global release validation and request-specific checks; invalid drafts quarantined, last valid snapshot usable. |
| 15 | Correct invalid prerequisites? | Source/expert adjudication, explicit type/scope changes, versioned release. Never arbitrary cycle breaking. |
| 16 | Topological algorithm? | Priority Kahn with fixed documented priorities and URI final tie; DFS/FIFO baselines. |
| 17 | Independent ties? | Essential/support priority, agreed target support weight and stable URI; explicit preferences only within eligibility. |
| 18 | Efficient candidate ranking? | A few deterministic policies, deduplication, feasibility checks, then transparent comparison. Defer beam/Pareto unless user value is demonstrated. |
| 19 | Unreachable requirement? | Structured unresolved/blocked reason and partial plan where valid; distinguish graph gaps, cycles and missing resources. |
| 20 | Embedding model? | English MiniLM baseline plus lexical baseline; select by local held-out performance. No verified best model yet. |
| 21 | Fine-tuning? | Defer until baseline failure and adequate labelled data justify it. |
| 22 | Multilingual? | Open product decision. Arabic/mixed input requires explicit data, model comparison and evaluation; location alone does not prove support. |
| 23 | Similarity thresholds? | Development-set calibration with hard negatives, precision/coverage trade-off and independent test set. Current thresholds are provisional. |
| 24 | NER, LLM or hybrid CV extraction? | Dictionary/context baseline with linking and confirmation; labelled NER or constrained LLM only if measured improvement warrants it. |
| 25 | Equivalent versus related? | Separate labels and acceptance policy; context/type checks; embeddings retrieve candidates, verified identity authorizes canonical linking. |
| 26 | Candidate path definition? | Complete feasible ordering of the selected unmet target closure, or explicitly labelled partial/staged plan with remaining targets. |
| 27 | Path relevance mathematically? | Weighted target coverage plus separately defined order/preference proxies; never cosine similarity alone or implied learning gain. See Section 18. |
| 28 | Career importance in ranking? | Mandatory target coverage is a constraint; importance ranks eligible work and optional additions, not permission to omit essentials silently. |
| 29 | Resource ranking separate? | Yes; reviewed coverage/level/access first, then preference and lexical/semantic ranking. |
| 30 | Evidence for resource association? | Learning outcomes/syllabus/content spans and review; a mention or vector match is insufficient. |
| 31 | ESCO contribution? | Canonical vocabulary and occupational relations; local granularity, proficiency and prerequisites need added curated knowledge. |
| 32 | Prerequisite origins? | Named curricula, syllabi, textbooks and expert knowledge with recorded evidence; roadmaps/LLMs only candidate sources. |
| 33 | Expert validation? | Independent review of critical edges and plan cases, disagreement tracking and adjudication. Reviewer availability remains open. |
| 34 | Updates? | Draft/import → structural checks → review → immutable release; mappings/deprecations and rollback explicit. |
| 35 | Provenance? | Source, location, date, license, extraction/review history, confidence meaning and snapshot hashes for nodes/relations/resources. |
| 36 | Sufficient experiment dataset? | Scoped reviewed graph plus independent linking/CV/plan labels and held-out cases; power design for learning claims. Proposed pilot counts are not universal sufficiency. |
| 37 | React/.NET/Python/PostgreSQL appropriate? | Yes if team skills support it; single private modelling service and narrow responsibilities. Integration remains substantial work. |
| 38 | One Python API or many? | One versioned service with internal modules; consolidate legacy semantics rather than expose competing planners. |
| 39 | C# responsibilities? | Identity, authorization, workflows, persistence, consent, public API and jobs. |
| 40 | Python graph responsibilities? | Validation, projection, gaps, closure, ordering, scoring and evidence-bearing explanations; no duplicated algorithms in C#. |
| 41 | Version recording? | Graph/content hashes, requirements/policy/model versions, evidence snapshot and preferences in every plan. |
| 42 | Long-running operations? | CV/OCR/external inference as durable jobs with cancellation/timeouts; small measured graph planning synchronous. Queue complexity only when justified. |

The immediate approval decisions are the supported careers/competency scope, evidence-sufficiency policy, strict/soft prerequisite semantics, language scope, available reviewers and evaluation claims. No implementation proceeds from this report alone.

## Evidence appendix — inspected artifacts and reproducibility

**Fresh audit outputs:** [reproduction probes](D:/Center/Github_Profile/PathGraph/ai/reports/model-audit-2026-11-06/reproduction.json) and [data inventory](D:/Center/Github_Profile/PathGraph/ai/reports/model-audit-2026-11-06/inventory.json). The probes reran the repository's existing `audit/reproduce.py`; the script was not authored or modified in this audit. Results include HTTP behavior, silent truncation, normalization collision and cache retention. The output's duplicate-prerequisite example does not by itself establish order-dependent behavior; no such claim is made here.

**Fresh test execution:** from the repository root, the existing AI virtual environment ran `python -m pytest ai/tests -q -p no:cacheprovider`; result observed: 386 passed in 34.01s. No new implementation tests were added because this task authorizes an audit, not a repair. Future acceptance tests are proposals in Section 19.

**Principal implementation anchors:**

- [Main path engine: learner policy, closure and ordering](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/recommenders/path_engine.py:125); cap at line 275; scheduled-prerequisite interpretation at line 298.
- [Graph loading and layers](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/domain/competency_graph.py:66); edge insertion/review-unknown handling around lines 200–229; graph queries at line 281.
- [Prerequisite loader and closure](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/domain/prerequisites.py).
- [Legacy endpoint behavior](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/api/routes/v1_endpoints.py:156), [legacy generator](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/recommenders/path_generator.py), [service boundary](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/api/service.py:83).
- [Learner accessors and updates](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/domain/learner.py:58), [gap calculation](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/recommenders/gap_analyser.py), [heuristic defaults](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/settings.py:40).
- [Normalization](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/adapters/lexical_resolver.py:13), [artifact validation](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/embeddings/artifact.py), [embedding wrapper](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/embeddings/model.py).
- [Experimental candidates](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/recommenders/candidate_generator.py), [scoring](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/recommenders/scorer.py), [Pareto selection](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/recommenders/pareto.py).
- [BKT assumptions](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/learner/bkt.py:62), [DAG wrapper](D:/Center/Github_Profile/PathGraph/ai/src/pathgraph_ai/learner/dag_bkt.py), [calibration artifact](D:/Center/Github_Profile/PathGraph/ai/data/processed/calibrated_bkt_params.json).
- [Prerequisite seed](D:/Center/Github_Profile/PathGraph/knowledge/seeds/prerequisites.csv), [review sheet](D:/Center/Github_Profile/PathGraph/knowledge/seeds/prerequisites_review_sheet.csv), [historical validation report](D:/Center/Github_Profile/PathGraph/ai/reports/validation/final_validation_report.md).
- [Project-document extraction used for intent](D:/Center/Github_Profile/PathGraph/ai/reports/model-audit-2026-11-06/project-document.txt); the source document remains unchanged.

The seed SHA-256 at audit time is `e2b453b8a98616e43409c4bbb4f38ecf7440efd7300bb02f60f1ebc907b38b58`. The inventory counts are direct file counts, not a claim that every item is educationally reviewed or active in every query.

**Limits:** no production deployment, external CV processor, real learner study, training run, complete dependency-security audit or independent reproduction of the papers was conducted. Supplementary publisher access limits are identified in Section 13. Historical performance artifacts are not silently upgraded to fresh measurements. Source inspection can identify algorithmic defects without establishing how frequently users encounter them.

**Handover state:** audit delivered; implementation not started. Await explicit user approval before any source modification, dependency change, migration or application development.
