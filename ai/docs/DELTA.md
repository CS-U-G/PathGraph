# PathGraph AI evaluation delta

28 November 2026 · Round 3 · Windows FastAPI TestClient · Baseline `44e9403`

## Ordering and evidence checks

| Journey | Before | After |
| --- | --- | --- |
| Web developer, beginner | Programming 12, JavaScript 3, Authentication 11, REST API 18, Node.js 19, Relational databases 13 | computer programming 5, JavaScript 7, Authentication 22, Node.js 21, REST API 20, Relational databases 15, HTTP 9 |
| Ethical hacker, beginner | Linux 7, operating systems 17 | operating systems 7, Linux 8. Operating systems is now a hard requirement for the Linux step. |
| Software developer, beginner | JavaScript 15, data structures 6, OOP 13 | computer programming 1, Python (computer programming) 4, Data structures 7, Object-oriented programming 14. The plan shows Python selected and Java, JavaScript and C# as alternatives. |
| Web developer, declared | Curriculum opens with DOM, HTTP, Web forms | Confirm first: JavaScript, CSS, HTML. Each check precedes the curriculum and identifies any directly dependent steps. |
| Data engineer, CV | Relational databases, SQL, Primary keys, Foreign keys | Quick verify: SQL, Python (computer programming), ETL, pandas. At a confirmed level of 0.85, ETL, Python (computer programming), SQL leave the learning path. |
| Low-value items | Use an application-specific interface was step 20 in software developer | Zero audited low-value labels in the first 20 steps of all five beginner careers. Source essentials are preserved. |

Data engineer after verification was requested, before confirmation: Relational databases, SQL, Primary keys, Foreign keys, Data modeling, SQL joins, SQL aggregations, SQL subqueries.

Data engineer after confirmation: Relational databases, Primary keys, Foreign keys, Data modeling, SQL joins, SQL aggregations, SQL subqueries, Database transactions.

The scan found 0 broader-after-narrower taxonomy inversions across the five full beginner curricula. Additive metadata carries quick checks in both recommendation responses, and Gradio displays them before study steps.

## Prerequisite evidence

| Career | Curriculum steps | Hard incident | Advisory only | Foundation roots |
| --- | ---: | ---: | ---: | ---: |
| software developer | 47 | 11 | 34 | 3 |
| web developer | 48 | 16 | 28 | 1 |
| data engineer | 48 | 8 | 37 | 2 |
| ethical hacker | 57 | 13 | 43 | 3 |
| ICT system administrator | 56 | 16 | 40 | 1 |

1,761 unique prerequisite edges, 38 direct hard edges, and zero cycles. One direct edge qualified for promotion, using the ESCO definition and an independent Linux platform signal. Two hard language groups offer the same four choices for implementation practice.

Counts use edges shown to the learner and the selected member of each option group. A root can have outgoing edges. Root flags require foundation-level concepts with no incoming hard, advisory, taxonomy or plausible curriculum dependency. The flagged steps are listed in `.work/round3-graph-audit.json`.

The 480-case sweep scheduled 11,490/11,490 unmet essentials, with zero ordering violations, blocker mismatches or stage reversals. Warm p95 was 20.27 ms. The checks establish plan invariants.

## Linking and external regression

- Round 2 development set: 69/200 at baseline, 174/200 after generic rules, 185/200 after aliases. Baseline misses were normalisation 121, missing alias 10. Final misses were normalisation 11, missing alias 4. The development diagnostics record every missed phrase. There were zero ambiguity or outside-overlay misses in that fixture.
- Round 3 held-out set frozen in `979a03d`: 135/200 (67.5%), 0 wrong IDs, 0/40 false accepts. Ten excerpts were authored because `real_text/` had no examples. Extraction matched 25/26 expected IDs, added 2 unexpected IDs, and matched all annotations in 7/10 excerpts.
- External test: 0.271733 → 0.271733 over 826 mapped sentences. Paired improvement 95% CI [0.0000, 0.0000]. CI rejects aggregate F1 below 0.2717 on the pinned test members.
- External subset F1: TECH 0.3636, HOUSE 0.2351, TECHWOLF 0.2134. Exact NIL accepts stayed at 15.
- Legacy vocabulary regression: 151/151 exact links and 0/30 false accepts.

## Offline resources and MiniLM

- 620 candidate mappings across 113 official URLs. The promoted catalogue accepts verified entries only. Built-in links remain available. Across the original 12 journeys, existing study-next links covered 14/60 cards before and 19/60 after.
- The verifier fetches each distinct candidate once, captures the HTTP 200 HTML title and date, and writes successful rows to the serving catalogue. A failed page stays pending.
- The local MiniLM loader pins the revision and supports CPU ONNX inference, lexical fallback and unserved dense suggestions. The fake-encoder checks passed. The actual model was absent and embedding gain remains unmeasured.
- The MDN network probe returned DNS exit 6. Live promotion and model acquisition remain unverified.

Full suite: **556 passed**. Golden output hashes matched across three hash seeds.

## Reproduce from ai/

Place the external benchmark ZIP under `references/archives/`, and put `ai/src` and `ai` on `PYTHONPATH` for local script runs.

1. `python -m tests.golden.check_round3`
2. `python -m tests.golden.run --write .work/current.json --instructor-review`
3. `python -m scripts.compare_baselines`
4. `python -m tests.golden.link_quality development --misses .work/development-misses.json`
5. `python -m tests.golden.link_quality held-out`
6. `python scripts/compare_external_skills.py references/archives/Skill-Extraction-benchmark-main.zip test`
7. `python -m tests.golden.metrics`
8. `python scripts/verify_catalog.py` or `python scripts/verify_catalog.py --fetch` to promote live results.
9. `python -m pytest -q tests lab/tests`
10. Repeat the golden snapshot with `PYTHONHASHSEED` values 1, 7, and 42 and compare SHA-256.
