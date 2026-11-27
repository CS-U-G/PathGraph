# PathGraph AI evaluation delta

28 November 2026 · Windows FastAPI TestClient · Round 2 baseline `83f428e`

## Results

| Measure | Round 1 branch | Round 2 branch | Command |
| --- | --- | --- | --- |
| Unique prerequisite edges | 209 hard/advisory entries | 1,753 unique edges, including 37 hard and four option-group edges. Zero cycles. | 1, 2 |
| Seed journeys | 1–3 hard edges checked | 7–10 in all 12 journeys. 12/12 changed the first 12 or study-next order. | 2, 3 |
| Essential coverage | 11,425 scheduled | 11,475/11,475 scheduled over 480 cases. Zero prerequisite violations, blocker mismatches or stage reversals. | 2 |
| Frozen CV-style linking | 9/200 correct (4.5%). 0/40 false accepts. | 69/200 correct (34.5%). 0/40 false accepts and 0 wrong IDs. | 4 |
| Authored-vocabulary regression | 151/151 | 151/151, 0/30 false accepts. | 5 |
| Existing resource coverage | 21/238 beginner steps and 10/60 study-next cards | 27/252 beginner steps and 14/60 study-next cards. Existing URLs reused. | 2, 3 |
| Local serving latency | 5.75 ms warm p95 | 13.71 ms warm p95 and 2.048 s startup. Both sweeps covered 480 cases. | 2 |
| Full test suite | 551 pass | 554 pass. Golden snapshots match at hash seeds 1, 7 and 42. | 6, 7 |

| Beginner career | Hard edges checked | Steps with a graph incident edge or a foundation flag | Steps covered by an edge shown in the plan or a foundation flag |
| --- | ---: | ---: | ---: |
| data engineer | 7 | 48/48 | 48/48 |
| ethical hacker | 8 | 57/57 | 57/57 |
| ICT system administrator | 10 | 56/56 | 56/56 |
| web developer | 10 | 48/48 | 45/48 |
| software developer | 7 | 43/43 | 41/43 |

Hard edges require corroboration from a distinct signal such as a pinned ESCO essential relation or tested language, database, or networking structure. Track, skill type, level, taxonomy, and single-source relationships are advisory. The audit checks order compliance, and learner outcomes remain unmeasured.

Alternative groups carry a stable ID, a selected option and evidence satisfaction. The two shipped groups are advisory. The hard-group tests cover scheduling one option and unlocking the dependent with either known option.

The 240 cases were frozen in `91c8398` before resolver changes. They are authored CV and job-posting examples with canonical labels. Exact canonical acceptance excludes fuzzy suggestions and measures linkage on this fixture.

## Instructor review and first 20 steps

Five beginner plans and the four Round 1 examples yield seven unique journeys because the beginner software developer and sysadmin plans appear in both lists. These are qualitative instructor-style assessments.

**software developer/beginner**

1. computer programming · 2. Problem decomposition · 3. Variables · 4. Control flow · 5. Functions · 6. Data structures · 7. algorithms · 8. Time complexity · 9. debug software · 10. Git · 11. Software testing · 12. perform software unit testing · 13. Object-oriented programming · 14. Code review · 15. JavaScript · 16. Relational databases · 17. Design patterns · 18. Integration testing · 19. Continuous integration and delivery · 20. use an application-specific interface

Starts with code and problem decomposition. Git follows the first programming tasks. Unit testing precedes integration testing.

**web developer/beginner**

1. HTML · 2. CSS · 3. JavaScript · 4. DOM · 5. HTTP · 6. Web forms · 7. Responsive web design · 8. Web accessibility · 9. Browser developer tools · 10. Git · 11. Authentication · 12. computer programming · 13. Relational databases · 14. SQL · 15. debug software · 16. CSS Flexbox · 17. TypeScript · 18. REST API · 19. Node.js · 20. Integration testing

HTML, CSS and JavaScript anchor the browser work. TypeScript is in Core and Haskell is outside the opening sequence.

**web developer/declared**

1. DOM · 2. HTTP · 3. Web forms · 4. Responsive web design · 5. Web accessibility · 6. Browser developer tools · 7. Git · 8. Authentication · 9. HTML · 10. CSS · 11. JavaScript · 12. computer programming · 13. Relational databases · 14. SQL · 15. debug software · 16. CSS Flexbox · 17. TypeScript · 18. REST API · 19. Node.js · 20. Integration testing

Provisional HTML, CSS and JavaScript unlock the DOM and web forms. JavaScript remains visible for confirmation and appears before TypeScript.

**data engineer/beginner**

1. Relational databases · 2. SQL · 3. Primary keys · 4. Foreign keys · 5. Data modeling · 6. SQL joins · 7. SQL aggregations · 8. SQL subqueries · 9. Database transactions · 10. Python (computer programming) · 11. CSV · 12. Data validation · 13. Parquet · 14. Data quality · 15. statistics · 16. Batch processing · 17. ETL · 18. Data pipelines · 19. PostgreSQL · 20. Apache Spark

Relations and basic SQL come before keys, joins and aggregates. Validation and file formats precede pipelines.

**data engineer/cv**

1. Relational databases · 2. SQL · 3. Primary keys · 4. Foreign keys · 5. Data modeling · 6. SQL joins · 7. SQL aggregations · 8. SQL subqueries · 9. Database transactions · 10. Python (computer programming) · 11. CSV · 12. Data validation · 13. Parquet · 14. Data quality · 15. statistics · 16. Batch processing · 17. ETL · 18. Data pipelines · 19. PostgreSQL · 20. Apache Spark

Keeps the data foundations and SQL work despite prior CV mentions. Exposure requires confirmation before it can unlock later work.

**ethical hacker/beginner**

1. Information security · 2. Computer networking · 3. TCP/IP · 4. IP addressing · 5. Subnetting · 6. Network ports · 7. Linux · 8. Network security · 9. HTTP · 10. Authentication · 11. Cryptography · 12. Security logging · 13. Threat modeling · 14. Vulnerability management · 15. Application security · 16. computer programming · 17. operating systems · 18. Network traffic analysis · 19. Security auditing · 20. Responsible disclosure

Security principles and transport fundamentals precede traffic analysis. Logging and threat modelling precede auditing and disclosure.

**ICT system administrator/beginner**

1. operating systems · 2. Linux · 3. Filesystem permissions · 4. Shell scripting · 5. Computer networking · 6. TCP/IP · 7. IP addressing · 8. Subnetting · 9. Network ports · 10. DNS · 11. System logging · 12. Monitoring fundamentals · 13. Backup strategies · 14. Virtualization · 15. Windows Server · 16. Cloud computing · 17. Patch management · 18. Incident management · 19. Docker · 20. Ansible

Starts with OS basics, permissions and networking. DNS follows TCP/IP, and logging precedes monitoring and incident work.

## Acceptance and reproducibility

- Removed the direction self-audit. The retained method abstained too often and reused graph-construction signals.
- WP-C and WP-D blocked by DNS resolution. The initial `curl -sI https://developer.mozilla.org` returned exit code 6, so resource and embedding network work stopped.
- The graph and resolver results reflect reproducible local and authored checks. [Remaining limitations](KNOWN_ISSUES.md)

Run from `ai/` with both `ai/src` and `ai` on `PYTHONPATH`. Build processed data first if it is absent.

1. `python scripts/build_prerequisite_graph.py`
2. `python -m scripts.compare_baselines`
3. `python -m tests.golden.run --instructor-review` or `python -m tests.golden.run --write .work/current.json --baseline .work/round2-before.json` after capturing the same snapshot at `83f428e`.
4. `python -m tests.golden.blind_links`
5. `python -m tests.golden.metrics`
6. `python -m pytest -q tests lab/tests`
7. Repeat the golden snapshot with `PYTHONHASHSEED` values 1, 7, and 42 and compare its SHA-256 digest.
