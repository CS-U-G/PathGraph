# PathGraph AI evaluation delta

## Round 6A · Hard-edge evidence

Baseline `ed9ce03` replayed through FastAPI TestClient. Hard counts below distinguish the edges exercised in the beginner journeys from all effective track pairs, including alternative members.

| Career | Beginner hard edges | Effective track hard pairs | Beginner curriculum steps |
| --- | ---: | ---: | ---: |
| AI Engineer | 29 → 25 | 39 → 29 | 68 → 68 |
| Full-Stack Developer | 18 → 14 | 49 → 32 | 35 → 34 |

Programming fundamentals now gate Data structures and Object-oriented programming. Python, JavaScript and Java remain choices for practice. Full-Stack no longer pulls Linux into the plan solely as a prerequisite for Docker. CV checks still appear before the plan and confirmation still changes both paths. The fixture skills now have advisory associations where they previously blocked study.

The [signal CSV](../../knowledge/computing/hard-edge-signals.csv) records one row per basis. A verified citation can corroborate one non-citation basis. The existing scoped reviewer command checks the same evidence for the accepted direction.

The full suite passed 565 tests. The 12 journeys replayed with seeds 1, 7 and 42 at SHA-256 `601ef1f07b0e1faa7d772f74db5904125f8742c5342ce930e68513e626da9ba3`. The legacy replay matched its Round 5 snapshot byte for byte. The comparator replayed 485 plans with 11,720 of 11,720 essential steps scheduled, zero prerequisite violations, zero blocker mismatches and zero stage reversals. External test F1 stayed at 0.2717334721 across 826 scored sentences.

```powershell
python -m tests.golden.two_track --write .work/r6a-after.json --expected tests/golden/two_track_snapshot.json --audit .work/r6a-after-audit.json --hard-edge-signals .work/hard-edge-signals.csv
python -m tests.golden.run --write .work/r6a-legacy.json
python scripts/compare_baselines.py
python scripts/compare_external_skills.py references/archives/Skill-Extraction-benchmark-main.zip test
python -m pytest -q -p no:cacheprovider tests lab/tests
```

### Hard edges moved to advisory

- Docker → Web deployment (full-stack) · The prerequisite is a named tool or platform.
- Git → Web deployment (full-stack) · The prerequisite is a named tool or platform.
- HTTP → Docker (full-stack) · The available evidence supplies only one qualifying basis.
- Java → Data structures (ai, full-stack) · Implementation-language choice retained for practice and computer programming is the hard prerequisite.
- Java → Object-oriented programming (ai, full-stack) · Implementation-language choice retained for practice and computer programming is the hard prerequisite.
- JavaScript → Data structures (ai, full-stack) · Implementation-language choice retained for practice and computer programming is the hard prerequisite.
- JavaScript → Object-oriented programming (ai, full-stack) · Implementation-language choice retained for practice and computer programming is the hard prerequisite.
- Linux → Docker (full-stack) · The prerequisite is a named tool or platform.
- Python (computer programming) → Data structures (ai, full-stack) · Implementation-language choice retained for practice and computer programming is the hard prerequisite.
- Python (computer programming) → Object-oriented programming (ai, full-stack) · Implementation-language choice retained for practice and computer programming is the hard prerequisite.
- SQL → Database transactions (full-stack) · The available evidence supplies only one qualifying basis.
- Supervised learning → Train-validation-test split (ai) · The available evidence supplies only one qualifying basis.
- System logging → Monitoring fundamentals (full-stack) · The available evidence supplies only one qualifying basis.
- TCP/IP → DNS (ai, full-stack) · The available evidence supplies only one qualifying basis.
- TCP/IP → Network traffic analysis (ai, full-stack) · The available evidence supplies only one qualifying basis.
- Train-validation-test split → Cross-validation (ai) · The available evidence supplies only one qualifying basis.
- cyber attack counter-measures → cyber security (full-stack) · The available evidence supplies only one qualifying basis.
- cyber attack counter-measures → manage system security (full-stack) · The available evidence supplies only one qualifying basis.
- information security strategy → implement ICT risk management (full-stack) · The available evidence supplies only one qualifying basis.
- pandas → Data validation (ai) · The prerequisite is a named tool or platform.
- pandas → Exploratory data analysis (ai) · The prerequisite is a named tool or platform.
- system backup best practice → perform backups (full-stack) · The available evidence supplies only one qualifying basis.
- use markup languages → style sheet languages (full-stack) · The available evidence supplies only one qualifying basis.


## Round 5 · Graph and review cleanup

28 November 2026 · Windows FastAPI TestClient · Before: `b1a70d9`.

| Career | Beginner steps | Core | ESCO extras | Hard incident | Advisory only | Foundation flags | NO EDGE | Hard edges exercised |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| AI Engineer | 68 | 40 | 28 | 30 | 18 | 4 | 20 | 29 |
| Full-Stack Developer | 35 | 35 | 0 | 21 | 13 | 4 | 0 | 18 |

The AI extras are ESCO-only essential steps with no overlay concept. They remain in essential coverage and follow the core path in **Additional ESCO requirements**. Hard predecessors required by core work stay with that work. ESCO taxonomy ordering stays within each stage group.

AI exercised 35 → 29 hard edges. Product prerequisites were demoted, and the two first-language alternatives now cite external curriculum and language-reference sources. Each exercised edge has two publisher links in `.work/hard-edge-signals.csv`.

Full-Stack exercised 14 → 18 hard edges. Git is a foundation. The Docker lab uses Command line, HTTP and Linux. The containerized Web deployment exercise uses Docker, HTTP and Git. The Docker lab is the explicit scope for its hard product edges, which stay out of the review sheet.

Round 4's Full-Stack exclusions now apply to serving, including Django. The checker loads only the requested track's exclusions. The regression checks both stacks and verifies that an AI-only exclusion does not leak into Full-Stack.

The regenerated sheet has 253 distinct pairs, including 47 assigned to both tracks. All 300 prior rows were re-audited. Pairs excluded by either track are omitted. Embeddings → Vector search was restored as advisory. Embeddings → Vectors is excluded because vectors are the prerequisite concept.

The 485-case comparison covered all 11,720 unmet essentials. It exercised 1,000 hard-edge occurrences overall, with 145 for AI and 90 for Full-Stack. It found zero prerequisite violations, blocker mismatches, and stage reversals. The full suite passed 563 tests. The legacy golden matched byte-for-byte. A regression run caught the legacy statistics-to-modeling edge during evidence filtering. Georgia Tech and Duke independently corroborate the edge, and the focused suite confirmed the blocker behaves as before. Two-track snapshots matched across seeds 1, 7, and 42. External test F1 held at 0.271733 on 826 mapped sentences.

From `ai/`, run `python -m scripts.ingest_review_verdicts --generate`, `python -m tests.golden.two_track --write .work/current.json --expected tests/golden/two_track_snapshot.json --audit .work/round5-audit.json --hard-edge-signals .work/hard-edge-signals.csv`, and `python -m scripts.compare_baselines`.

### Prior review rows changed

- Row 5 · ai · Python (computer programming) → NumPy. Demoted to advisory and removed from review. Product, vendor dialect, or format/protocol association.
- Row 6 · ai · Python (computer programming) → pandas. Demoted to advisory and removed from review. Product, vendor dialect, or format/protocol association.
- Row 12 · ai · Feature engineering → scikit-learn. Demoted to advisory and removed from review. Product, vendor dialect, or format/protocol association.
- Row 17 · ai · Model evaluation → MLflow. Demoted to advisory and removed from review. Product, vendor dialect, or format/protocol association.
- Row 22 · ai · Neural networks → PyTorch. Demoted to advisory and removed from review. Product, vendor dialect, or format/protocol association.
- Row 23 · ai · Neural networks → TensorFlow. Demoted to advisory and removed from review. Product, vendor dialect, or format/protocol association.
- Row 34 · ai · computer programming → Functions. Removed from review across both tracks. Excluded in at least one track.
- Row 35 · ai · computer programming → debug software. Removed from review across both tracks. Excluded in at least one track.
- Row 37 · ai · computer programming → Control flow. Removed from review across both tracks. Excluded in at least one track.
- Row 38 · ai · computer programming → Variables. Removed from review across both tracks. Excluded in at least one track.
- Row 39 · ai · Relational databases → SQL. Removed from review across both tracks. Excluded in at least one track.
- Row 40 · ai · SQL → Database transactions. Removed from review across both tracks. Excluded in at least one track.
- Row 41 · ai · SQL → SQL aggregations. Removed from review across both tracks. Excluded in at least one track.
- Row 43 · ai · SQL → SQL subqueries. Removed from review across both tracks. Excluded in at least one track.
- Row 44 · ai · Functions → perform software unit testing. Removed from review across both tracks. Excluded in at least one track.
- Row 45 · ai · Relational databases → Foreign keys. Removed from review across both tracks. Excluded in at least one track.
- Row 46 · ai · Relational databases → Primary keys. Removed from review across both tracks. Excluded in at least one track.
- Row 60 · ai · machine learning → scikit-learn. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 67 · ai · Python (computer programming) → PyTorch. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 68 · ai · Python (computer programming) → scikit-learn. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 69 · ai · Python (computer programming) → TensorFlow. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 75 · ai · Git → MLflow. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 77 · ai · Model monitoring → MLflow. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 107 · ai · Python (computer programming) → Jupyter Notebook. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 108 · ai · Python (computer programming) → JupyterLab. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 109 · ai · Python (computer programming) → Matplotlib. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 111 · ai · Python (computer programming) → Plotly. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 112 · ai · Python (computer programming) → SciPy. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 126 · ai · Data validation → Great Expectations. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 127 · ai · Data validation → Pydantic. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 130 · ai · Embeddings → Chroma vector database. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 132 · ai · Embeddings → FAISS. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 133 · ai · Embeddings → Qdrant. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 137 · ai · Embeddings → Vectors. Removed from review across both tracks. Excluded in at least one track.
- Row 139 · ai · Git → GitHub. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 144 · ai · Neural networks → Hugging Face Transformers. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 145 · ai · Neural networks → Keras. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 151 · full-stack · use markup languages → style sheet languages. Removed from review across both tracks. Excluded in at least one track.
- Row 152 · full-stack · Relational databases → SQL. Removed from review across both tracks. Excluded in at least one track.
- Row 155 · full-stack · JavaScript → Node.js. Demoted to advisory and removed from review. Product, vendor dialect, or format/protocol association.
- Row 156 · full-stack · JavaScript → React. Demoted to advisory and removed from review. Product, vendor dialect, or format/protocol association.
- Row 157 · full-stack · HTML → DOM. Removed from review across both tracks. Excluded in at least one track.
- Row 158 · full-stack · HTML → Web forms. Removed from review across both tracks. Excluded in at least one track.
- Row 160 · full-stack · HTTP → REST API. Removed from review across both tracks. Excluded in at least one track.
- Row 162 · full-stack · computer programming → Functions. Removed from review across both tracks. Excluded in at least one track.
- Row 163 · full-stack · Functions → perform software unit testing. Removed from review across both tracks. Excluded in at least one track.
- Row 164 · full-stack · computer programming → debug software. Removed from review across both tracks. Excluded in at least one track.
- Row 165 · full-stack · computer programming → Control flow. Removed from review across both tracks. Excluded in at least one track.
- Row 166 · full-stack · computer programming → Variables. Removed from review across both tracks. Excluded in at least one track.
- Row 167 · full-stack · SQL → Database transactions. Removed from review across both tracks. Excluded in at least one track.
- Row 168 · full-stack · SQL → SQL aggregations. Removed from review across both tracks. Excluded in at least one track.
- Row 170 · full-stack · SQL → SQL subqueries. Removed from review across both tracks. Excluded in at least one track.
- Row 171 · full-stack · CSS → CSS Flexbox. Removed from review across both tracks. Excluded in at least one track.
- Row 172 · full-stack · Relational databases → Foreign keys. Removed from review across both tracks. Excluded in at least one track.
- Row 173 · full-stack · Relational databases → Primary keys. Removed from review across both tracks. Excluded in at least one track.
- Row 179 · full-stack · JavaScript → Express.js. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 180 · full-stack · SQL → PostgreSQL. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 184 · full-stack · DOM → Playwright. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 195 · full-stack · HTML → Sass. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 199 · full-stack · JavaScript → Angular. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 200 · full-stack · JavaScript → Babel JavaScript compiler. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 201 · full-stack · JavaScript → Bun JavaScript runtime. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 202 · full-stack · JavaScript → NestJS. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 203 · full-stack · JavaScript → Next.js. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 204 · full-stack · JavaScript → npm. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 205 · full-stack · JavaScript → pnpm. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 206 · full-stack · JavaScript → SolidJS. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 207 · full-stack · JavaScript → Svelte. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 208 · full-stack · JavaScript → SvelteKit. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 209 · full-stack · JavaScript → Vite. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 210 · full-stack · JavaScript → Vitest. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 211 · full-stack · JavaScript → Vue.js. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 212 · full-stack · JavaScript → webpack. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 213 · full-stack · SQL → MySQL. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 214 · full-stack · SQL → BigQuery. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 220 · full-stack · SQL → MariaDB. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 222 · full-stack · SQL → Oracle Database. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 225 · full-stack · SQL → Snowflake. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 226 · full-stack · SQL → SQLAlchemy. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 231 · full-stack · CSS → Bootstrap. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 236 · full-stack · CSS → Tailwind CSS. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 265 · full-stack · DOM → Cypress. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 266 · full-stack · DOM → Selenium. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 269 · full-stack · Git → GitHub. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 270 · full-stack · HTML → Less CSS. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 281 · full-stack · HTTP → Postman. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 283 · full-stack · HTTP → URLs. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 285 · full-stack · Problem decomposition → Git. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 293 · full-stack · Relational databases → Data serialization. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 296 · full-stack · Relational databases → PL/SQL. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 297 · full-stack · Relational databases → Transact-SQL. Removed from review. Product, vendor dialect, or format/protocol association.
- Row 299 · full-stack · REST API → OpenAPI. Removed from review. Product, vendor dialect, or format/protocol association.

### Other review corrections

- AI · Embeddings → Vector search. Restored as advisory because the vector-search lesson takes embeddings as input.
- AI · Embeddings → Vectors. Excluded because vectors precede embeddings.
- Full-Stack · Version control → Git. Removed from serving and review so the introductory Git exercise can teach both together.

## Round 4 · AI Engineer prerequisite coverage

28 November 2026 · Windows FastAPI TestClient · Replayed from Round 3 commit `f688ad0`.

| Career / run | Steps | Hard incident | Advisory only | Foundation flags | No edge or flag | Hard edges exercised |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| AI Engineer / before | 64 | 6 | 35 | 2 | 24 | 4 |
| Full-Stack Developer / before | 33 | 18 | 12 | 1 | 3 | 14 |
| AI Engineer / after | 68 | 35 | 13 | 4 | 20 | 35 |
| Full-Stack Developer / after | 33 | 18 | 12 | 1 | 3 | 14 |

Foundation flags can overlap incident coverage. The first 40 AI Engineer steps have zero without an edge or foundation flag. The additions are Calculus, Feature engineering, Confusion matrix, and Backpropagation. Lower-priority ESCO professional-practice items previously inside the first 40 moved later. Information structure moved from 38 to 42, computer simulation from 39 to 43, and systems development life-cycle from 40 to 44. Essential coverage was preserved.

- **AI Engineer NO EDGE.** 42 information structure, 43 computer simulation, 44 systems development life-cycle, 45 creatively use digital technologies, 46 information architecture, 47 data mining, 48 design process, 51 information extraction, 52 task algorithmisation, 53 create data sets, 54 information categorisation, 55 business process modelling, 56 resource description framework query language, 57 analyse business requirements, 60 unstructured data, 61 apply ICT systems theory, 62 define technical requirements, 63 data science, 64 data models, 67 develop creative ideas.
- **Full-Stack Developer NO EDGE.** 11 Git, 30 Docker, 33 Web deployment.

### Review and resource checks

Audited all 300 original rows and excluded 50 machine-authored relationships. AI exclusions also apply in its serving graph. Full-Stack exclusions affect the review sheet only. The regenerated readable sheet has 150 rows per track and blank verdicts. A fake supervisor submission exercised all three verdicts and a rejected cycle left the prior verdict file byte-identical.

The offline catalogue fell from 620 loose mappings across 113 URLs to 502 mappings across 167 URLs. Maximum reuse fell from 11 to 4 skills per URL. Beginner coverage increased from 27 steps and 47 URLs to 39 steps and 71 URLs for AI Engineer, and from 27 steps and 64 URLs to 29 steps and 69 URLs for Full-Stack. The candidate status remains unverified.

### Checker integrity

Reproducing the original omission on the five Full-Stack profiles produced five false mismatches. Restoring scoped hard predecessors produced zero. The regression test removes an actual AI deployment blocker and requires the comparator to flag it, then places the prerequisite late and requires an order violation.

```diff
- required = set(hard.predecessors(target_id))
+ required = {u for u in hard.predecessors(target_id) if (u, target_id) not in excluded}
+ if scope is not None and target_id in scope:
+     required.update(u for u, evidence in scope.pred[target_id].items()
+                     if evidence["edge_tier"] <= settings.edge_min_tier)
```

The 485-case sweep checked 1,010 hard-edge occurrences with zero ordering violations, blocker mismatches, stage reversals, or omitted essential gaps. AI Engineer exercised 175 and Full-Stack exercised 70 across those profiles. The full suite passed 561 tests. Twelve new golden journeys matched across seeds 1, 7, and 42. All six Full-Stack golden journeys match Round 3, and its complete beginner response matches after excluding the timestamp. External sentence-ID F1 held at 0.271733 across 826 mapped sentences.

From `ai/`, use `python -m scripts.ingest_review_verdicts --generate`, `python -m scripts.ingest_review_verdicts --reviewer supervisor`, `python -m scripts.summarize_candidate_coverage`, and `python -m scripts.compare_baselines`. A golden replay with `--audit .work/round4-graph.json` emits the full list of roots and uncovered steps.

### Review exclusions

- ai · statistics → Probability. Probability is a foundation for statistical inference. The broad reverse direction is misleading.
- ai · creatively use digital technologies → develop creative ideas. An ESCO vocabulary parent does not establish instructional order for creativity.
- ai · Python (computer programming) → Model deployment. Deployment can use any runtime; the framework-independent step should not depend on Python.
- ai · Python (computer programming) → Model monitoring. Production metric interpretation does not depend on a Python runtime.
- ai · Python (computer programming) → Model serving. HTTP or packaged inference can be taught independently of Python.
- ai · information structure → manage ICT semantic integration. A broad association with semantic integration does not establish a teaching prerequisite.
- ai · resource description framework query language → LINQ. LINQ is an independent query technology and can be learned without the RDF query language.
- ai · resource description framework query language → N1QL. N1QL queries JSON documents and has no RDF prerequisite.
- ai · machine learning → Gradients. Gradients are a mathematical foundation, not downstream of machine learning as a whole.
- ai · machine learning → Regression analysis. Statistical regression analysis does not require prior machine learning.
- ai · algorithms → Arrays. Arrays are a data representation and do not require an algorithms course.
- ai · algorithms → Graphs. Graph data structures do not depend on algorithm study.
- ai · algorithms → Hash tables. Hash tables can be introduced before a generic algorithms course.
- ai · algorithms → Linked lists. Linked lists can be taught before a generic algorithms course.
- ai · algorithms → Queues. Queues can be taught before a generic algorithms course.
- ai · algorithms → Trees. Trees are a data structure and do not require prior generic algorithm study.
- ai · statistics → Correlation. Correlation is a foundational statistical concept, so a broad statistics-to-correlation dependency adds no useful prerequisite.
- ai · statistics → Descriptive statistics. Descriptive statistics is an entry point into statistics.
- ai · statistics → Weights & Biases. An experiment-tracking interface does not require studying general statistics first.
- ai · Python (computer programming) → Large language models. Understanding large language model concepts is independent of Python.
- ai · Python (computer programming) → Model distillation. Model distillation is a method that does not intrinsically require Python.
- ai · Python (computer programming) → Model fairness. Fairness concepts and metrics can be taught independently of Python.
- ai · Data structures → Memory management. Memory management needs the runtime and storage model, not general data structures.
- ai · Data structures → Memory safety. Memory safety needs the language's memory model, not a generic data structures course.
- ai · Data validation → Data governance. Data governance is an organizational discipline. Data validation is one implementation control.
- ai · Embeddings → Information retrieval. Information retrieval includes lexical search and does not require embeddings.
- ai · Embeddings → Vector search. Vectors provide the basis for embeddings, not the reverse.
- ai · Linear algebra → Confusion matrix. A confusion matrix requires labeled outcomes and counts. Linear algebra is unnecessary.
- ai · Linear algebra → TensorBoard. TensorBoard visualization can be learned without linear algebra.
- ai · Problem decomposition → Git. Git snapshots files. Problem decomposition is not a prerequisite.
- full-stack · JavaScript → JSON. JSON is a language-independent data format. JavaScript is unnecessary to learn its structure.
- full-stack · HTML → REST API. REST APIs can be consumed or designed without HTML.
- full-stack · interpret technical texts → computer programming. Interpreting technical texts is a broad transversal ability, not an instructional prerequisite for programming.
- full-stack · computer programming → integrated development environment software. An editor or IDE can be introduced alongside a first program.
- full-stack · Web accessibility → collect customer feedback on applications. Accessibility work does not establish a prerequisite for collecting customer feedback.
- full-stack · JavaScript → Server-sent events. Server-sent events are an HTTP protocol capability independent of JavaScript.
- full-stack · SQL → SQL Server. SQL Server installation and administration do not require SQL query proficiency.
- full-stack · SQL → Database normalization. Relational normalization depends on dependencies and keys, not SQL syntax.
- full-stack · SQL → Database sharding. Sharding is a distribution design and does not require SQL.
- full-stack · SQL → SQLite. SQLite can be installed and introduced alongside SQL.
- full-stack · Client-server architecture → Service workers. Service workers execute in the browser. Use browser lifecycle and caching concepts as prerequisites.
- full-stack · Data modeling → Data governance. Governance policy can be learned independently of logical data modeling.
- full-stack · Data structures → Memory management. Memory management needs a runtime storage model, not general data structures.
- full-stack · Data structures → Memory safety. Memory safety depends on a language's memory model and does not require data structures first.
- full-stack · DOM → Browser developer tools. Browser developer tools can be introduced alongside the DOM and include unrelated panels.
- full-stack · HTML → Core Web Vitals. Core Web Vitals can be introduced through performance measurement before HTML instruction.
- full-stack · HTML → Web storage. Web storage is a browser API independent of HTML syntax.
- full-stack · HTML → Web workers. Web workers are browser execution contexts and do not need HTML syntax.
- full-stack · HTML → WebSocket. WebSocket is a transport protocol independent of HTML.
- full-stack · HTTP → curl. curl supports multiple protocols and its CLI can be introduced without HTTP.

## Round 3 historical measurements

28 November 2026 · Two-track release · Local Windows FastAPI TestClient

## Reconciliation and legacy comparison

The isolated `ai-improvements` branch fast-forwarded from `5e1c8d0` to the recovered Round 2 tip `44e9403` before new work. Its full suite passed 554 tests. The final full suite passed 558 tests. Round 2 golden snapshots matched at hash seeds 1, 7, and 42. The two-track snapshot and updated legacy snapshot each matched at those same seeds.

Across the original 12 legacy journeys, curriculum resource matches went from 71 to 73, next-step resource matches from 14 to 19, steps incident to a hard edge from 155 to 159, and exercised edges from 101 to 109. No original journey lost a next-step resource match. The retained vocabulary replay linked 151 of 151 terms with zero accepts on 30 negatives.

## Ordering, evidence, and graph

| Check | Round 2 baseline | Two-track v1 |
| --- | --- | --- |
| AI Engineer beginner | Python 1, computer programming 9 | Computer programming 1, Python 3. Model evaluation and deployment appear in the path. |
| Full-Stack Developer beginner | Legacy Web Developer proxy had JavaScript 3, computer programming 12, HTTP 5, Authentication 11, and Node.js 19 | Computer programming 1, JavaScript 4, HTTP 5, server-side development 24, Authentication 28. Authentication is blocked by both HTTP and server-side development. |
| CV evidence | The existing path accepted a CV mention as exposure. | Both journeys expose verification first. Confirmation removed Python for AI Engineer and CSS, JavaScript, and React for Full-Stack. |
| Low-value and taxonomy ordering | Legacy Web Developer put “use an application-specific interface” at 23. The new AI Engineer profile initially had a transitive taxonomy inversion on digital data processing. | Both beginner top-20 checks pass. All 12 journeys have zero broader-after-narrower inversions after including transitive taxonomy ancestors. |

| Career | Beginner steps | Hard incident | Advisory only | Foundation flags | Eligible audit edges | Review rows |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| AI Engineer | 64 | 6 | 34 | 2 | 265 | 150 |
| Full-Stack Developer | 33 | 18 | 12 | 1 | 294 | 150 |

The 12 journeys had zero hard-order violations and zero omitted essential gaps. The expanded 485-case sweep scheduled all 11,700 unmet essentials and exercised 850 hard edges with zero violations, blocker mismatches, or stage reversals. An initial checker run reported five false mismatches because the comparator omitted scoped prerequisites. The corrected comparison models that scope independently. The audited review projections are acyclic. Root flags can overlap the incident counts. The exact flagged steps and confirmed-CV diffs are written to `.work/two-track-graph-audit.json`. The review rows are evidence-ranked, machine-authored candidates. Human verdict fields are blank.

## Linking and local MiniLM

- Round 2 development fixture has 200 positives and 40 negatives. Round 2 linked 69 positives. Generic normalization alone linked 174. With the reviewed aliases the replay linked 185 with zero wrong IDs and zero false accepts. Development misses went from 121 normalization and 10 missing alias to 11 normalization and 4 missing alias. Both per-miss files were emitted under `.work/`.
- The separate two-track held-out set froze at `8583857` before integrating the resolver updates. The lexical resolver linked 156/200 (78.0%). The local MiniLM candidate recovered 21 more, for 177/200 (88.5%). Both had one wrong ID and zero false accepts on 40 negatives. The 10 recovered excerpts are authored examples from the earlier checkout. Extraction matched 25 of 26 expected IDs, emitted two extra IDs, and matched seven excerpts exactly.
- The external sentence-ID F1 was 0.271733 before and after, across 826 mapped sentences. Subset F1 was 0.3636 TECH, 0.2351 HOUSE, and 0.2134 TECHWOLF. The existing build floor is 0.2717.
- Local MiniLM candidate p95 was 28.878 ms. With suggestions enabled, 240 warm single-claim recommendation requests returned 21 suggestions and had p95 of 83.768 ms through FastAPI TestClient. Suggestions require confirmation. Model bytes and tokenizer are local files from the separately pinned ONNX revision.

## Offline resources

The candidate catalogue contains 620 unique skill–URL mappings across 113 URLs. Expanded career scope contains 349 AI Engineer and 387 Full-Stack Developer mappings, including common foundations. The checked-in verified catalogue is empty. Existing packaged recommendations preserve legacy career coverage. Local live promotion remains pending after the MDN shell probe returned DNS exit 6.

## Reproduce from ai/

Run `python -m pytest -q tests lab/tests`. Replay the golden CLI at `PYTHONHASHSEED=1`, `7`, and `42` with `python -m tests.golden.two_track --write .work/current.json --expected tests/golden/two_track_snapshot.json`. Add `--audit .work/two-track-graph-audit.json` for the roots and ordering diff. Legacy replay uses `python -m tests.golden.run --write .work/legacy.json` and `python -m tests.golden.metrics`.

Run `python -m tests.golden.link_quality development --misses .work/development-misses.json`, `python -m tests.golden.link_quality two-track --compare-local --measure-serving`, and `python scripts/compare_external_skills.py references/archives/Skill-Extraction-benchmark-main.zip test`. The model comparison uses the local files in the release specification. Offline catalogue validation uses `python scripts/verify_catalog.py`.
