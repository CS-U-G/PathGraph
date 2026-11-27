# PathGraph AI evaluation delta

27 November 2026 · Windows FastAPI TestClient · Baseline commit `5e1c8d0`

## Decisions

- Worked in an isolated clone to preserve the existing checkout and its local two-track changes.
- Added a machine-authored computing overlay with exact ESCO reuse. The release profiles cover the five seed careers and AI Engineer. Other occupations inherit track foundations as optional skills.
- Tier 0 uses the existing reviewed records. Corroborated Tier 1 acts as hard prerequisites by default. Tier 2 informs ordering and Tier 3 remains advisory.
- Level-free declarations provisionally use 0.60 and are flagged for confirmation. CV exposure cannot satisfy a requirement and reduces the estimated gap by 15%.
- Professional-practice steps preserve original ESCO requirements. Effort is a heuristic of 6, 12, 20, or 8 hours by stage multiplied by the gap, with a 0.5-hour minimum per step.

## Before and after

| Defect or measure | Baseline | Current | Reproduce |
| --- | --- | --- | --- |
| D1 Software developer ordering | Computer programming seventh | Computer programming first. 10/10 opening steps in Foundations | 1 |
| D2 Exact link coverage on authored terms | 23/151 | 151/151. False accepts 0/30 | 2 |
| D2 Taxonomy overlay | ESCO only | 716 concepts across six tracks, 29 exact ESCO mappings | 9 |
| D3 Serving graph | 2 hard, 4 advisory | 10 hard, 199 advisory. 5/5 seed beginner journeys check a hard edge | 2, 3 |
| D3 Beginner hard-edge or root coverage | 1/5 seed beginner journeys checked an edge | 75/238 steps (31.5%) have a hard incident edge or are foundations without hard prerequisites | 3 |
| D3 Heuristic direction self-audit | Unmeasured | 15/15 guesses agreed, with 85 abstentions over 100 pairs. Shared heuristics limit independence | 4 |
| D4 Response to level-free claims | 0/5 seed careers changed their curriculum order | 5/5 changed curriculum output. Confirmation IDs are returned in metadata | 1, 3 |
| D5 Beginner curriculum with a resource | 10/156 (6.4%) | 21/238 (8.8%). The offline catalogue contains no new URLs | 3, 6 |
| D5 Study-next resources across 12 journeys | 9/60 | 10/60 | 1 |
| D6 External generic extraction | F1 0.2717, 15 exact NIL accepts | F1 0.2717, 15 exact NIL accepts. Paired delta 95% CI [0.0000, 0.0000] over 826 mapped sentences | 5 |
| D7 Default embeddings | Lexical serving | Lexical serving. Optional historical embedding policies remain available for experiments | 1, 3 |
| D8 Service consolidation | Separate explicit path route and raw exception text | Both path routes use PathEngine. Generic errors carry correlation IDs and request bodies are bounded | 7 |
| Essential coverage and prerequisite compliance | Frozen baseline covers 12 journeys | 11425/11425 unmet essentials scheduled. 0 ordering violations, 0 blocker mismatches and 0 stage reversals in 480 cases | 3 |
| B1 Static ESCO demand roadmap | 141 steps across the five seed beginners | 82 omissions against the expanded B2 goal set and 1 applicable hard edge(s), with 0 violation(s) | 3 |
| Runtime, local CPU | Frozen baseline starts in 2.330 s and warm p95 was 73.6 ms over 12 requests | 2.344 s startup and 11.61 ms warm p95 over 480 requests | 1, 3 |
| Learner-visible ordering and tests | 12 frozen journeys and 544 passing tests | 12/12 changed top curriculum or next-step ordering. 551 tests pass. Golden output hashes agree across three seeds | 1, 7, 8 |

B0 is the pre-mission FastAPI snapshot. B1 sorts source ESCO essentials by demand. B2 is the new planner. B0 stage and full-case compliance are unavailable in the frozen snapshot. The engineering metrics do not establish learner outcomes.

## Beginner resource and edge coverage

| Career | Curriculum resources | Hard incident edge or foundation root | Hard edges checked |
| --- | --- | --- | --- |
| data engineer | 6/44 | 11/44 | 1 |
| ethical hacker | 1/54 | 15/54 | 1 |
| ICT system administrator | 1/51 | 13/51 | 1 |
| web developer | 8/47 | 19/47 | 3 |
| software developer | 5/42 | 17/42 | 1 |

## External test subsets

| Subset | Mapped sentences | Baseline F1 | Current F1 |
| --- | --- | --- | --- |
| tech_test | 285 | 0.3636 | 0.3636 |
| house_test | 218 | 0.2351 | 0.2351 |
| techwolf_test | 323 | 0.2134 | 0.2134 |

## First eight recommendations

**software developer/beginner**
- Before — perform scientific research, engineering principles, engineering processes, technical drawings, use technical drawing software, project management, computer programming, define technical requirements.
- After — computer programming, Git, Problem decomposition, Data structures, Software testing, Object-oriented programming, Control flow, Variables.

**web developer/declared**
- Before — use markup languages, computer programming, use an application-specific interface, develop digital content, ICT debugging tools, debug software, develop software prototype, web programming.
- After — Git, HTTP, DOM, Responsive web design, Web accessibility, Web forms, Browser developer tools, TypeScript.

**data engineer/cv**
- Before — manage research data, cloud technologies, process data, manage data, data storage, unstructured data, use databases, digital data processing.
- After — Python (computer programming), Relational databases, Data validation, CSV, Parquet, Data quality, SQL, Data modeling.

**ICT system administrator/beginner**
- Before — quality assurance methodologies, implement ICT security policies, implement a virtual private network, digital systems, integrate system components, organisational policies, implement a firewall, implement anti-virus software.
- After — Linux, Computer networking, operating systems, Backup strategies, System logging, Windows Server, TCP/IP, Cloud computing.

## Experiments and acceptance

- Rejected unrestricted overlay extraction after validation F1 fell from 0.4045 to 0.3176. Explicit CV mode retained computing mentions while generic validation F1 stayed at 0.4045.
- Opened the external test partition for the frozen generic candidate once. The gain target remains open.
- The first self-challenge pass found profile foundations interleaved with unrelated source electives. Computing profile skills now take precedence within the same stage and hard depth.
- The second pass found uncovered system administrator journeys. An existing beginner cloud resource now covers the overlay concept. Beginner sysadmin resource matches went from 0 to 1. [Microsoft Learn](https://learn.microsoft.com/en-us/training/modules/describe-cloud-compute/)
- The final review reused two existing beginner links for HTML and relational databases. [MDN](https://developer.mozilla.org/en-US/docs/Learn_web_development/Core/Structuring_content) · [PostgreSQL](https://www.postgresql.org/docs/17/tutorial-sql.html)
- Ethical hacker and system administrator plans still have sparse resource and prerequisite coverage. The 1,200-edge and 90% coverage thresholds were missed, so alternative groups remain deferred.
- The 400-resource and 85% coverage thresholds, link sweep, and 60-item resource assessment were blocked by direct HTTP verification. The resource schema and recheck script are ready.
- FR-17 path-candidate embedding ranking and FR-21 resource embedding ranking remain open. The local encoder artifact was unavailable. No unmeasured embedding change was promoted to serving.
- The source archive is tagged `pre-mission-archive`. [Unresolved issues and severity](KNOWN_ISSUES.md)

## Reproduce from ai/

Set `PYTHONPATH` to the absolute `ai/src` and `ai` paths for script runs. Build processed ESCO data with `python scripts/build_dataset.py` if needed. The external ZIP belongs in the ignored `references/archives/` directory.

1. `python -m tests.golden.run --write .work/current.json`
2. `python -m tests.golden.metrics`
3. `python -m scripts.compare_baselines`
4. `python -m scripts.audit_prerequisite_direction`
5. `python scripts/compare_external_skills.py references/archives/Skill-Extraction-benchmark-main.zip test`
6. `python scripts/verify_catalog.py ../knowledge/resources/catalog.csv --fetch`
7. `python -m pytest -q tests lab/tests`
8. Repeat command 1 with `PYTHONHASHSEED` values 1, 7 and 42. Hash the three JSON outputs.
9. `python -c "import csv; r=list(csv.DictReader(open('../knowledge/computing/concepts.csv', encoding='utf-8'))); print(len(r),sum(x['match_type']=='exact' for x in r))"`
