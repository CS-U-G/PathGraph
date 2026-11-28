# PathGraph AI evaluation delta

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
