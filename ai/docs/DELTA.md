# PathGraph AI evaluation delta

## Round 10 Study Now ranking

- Base `bf7744a`. FastAPI and Gradio serve `prerequisite-v2` by default. The ranker uses the selected computing profile, observed gaps, foundations, learner evidence, scoped preparation order and essential competencies reached through hard prerequisite paths. Level-free and CV claims produce confirmation actions. They cannot authorize immediate study. The full roadmap and its conditional blocker contract are preserved.
- Five authored legacy personas, matched candidate sets. Study Now Precision@3/5/10 changed from `0.1333/0.1600/0.2600` to `0.2667/0.3600/0.2600`. nDCG@5/10 changed from `0.1623/0.3584` to `0.3681/0.4369`. MRR changed from `0.3583` to `0.5022`. Warm in-process API p50/p95 was `17.1/26.0 ms` before and `17.9/27.8 ms` after. Curriculum-prefix Precision@5 and nDCG@5 stayed at `0.0800` and `0.0980`. The older `0.2800/0.2581` curriculum scores used a different candidate graph.
- On the 36 synthetic development cases, the strict-ready curriculum baseline, competency-only ranker and prerequisite-aware ranker scored `0.1167/0.1948`, `0.2222/0.3791` and `0.2222/0.3588` for Precision@5/nDCG@5. On the 24 frozen synthetic holdout cases those scores were `0.1500/0.1994`, `0.2583/0.4650` and `0.2417/0.4391`. Holdout replay allowed its unmodified inputs of up to 62 claims in process. The serving request limit is unchanged. The label sets are incomplete, so Recall@5 was omitted.
- Development ablations of career fit, observed gap, learner evidence, readiness score and downstream value produced Precision@5/nDCG@5 of `0.1833/0.3136`, `0.2222/0.3526`, `0.2167/0.3303`, `0.2278/0.3628` and `0.2167/0.3751`. Ablations retain the hard eligibility gate and candidate set. The prerequisite-aware policy removed four infeasible development recommendations and three on the holdout compared with the original serving policy.
- All 12 two-track baseline snapshots still replay with `serving-v1`. The new policy changes Study Now and retains the roadmap, quick checks and conditional blockers. Its snapshots matched across hash seeds 1, 7 and 42. The 485-plan sweep kept all 11,720 essential steps and had zero violations in 960 active prerequisite checks.
- Full Python and Gradio suite collected and passed 573 tests. FastAPI and Gradio localhost smoke passed with the real service configuration. Both featured careers returned the same complete path through the plan and curriculum API routes in live HTTP checks.

Reproduce from `ai/` with the project Python environment active.

```powershell
python scripts/evaluate_study_ranking.py development --policies serving-v1 curriculum-ready-v2 competency-v2 prerequisite-v2 prerequisite-v2:career prerequisite-v2:gap prerequisite-v2:learner prerequisite-v2:readiness prerequisite-v2:downstream
python scripts/evaluate_study_ranking.py regression --policies serving-v1 curriculum-ready-v2 competency-v2 prerequisite-v2
python scripts/evaluate_study_ranking.py holdout --policies serving-v1 curriculum-ready-v2 competency-v2 prerequisite-v2
python scripts/evaluate_study_ranking.py diagnostics --policies serving-v1 prerequisite-v2 --output .work/r10-profiles.json
python -m pytest tests lab/tests -q
python scripts/smoke_services.py
python -m scripts.compare_baselines
```

## Round 9.5B merge verification

- `integrate/codex-ai` at `6d3c81c` was already merging `ac46029`. The working resolutions preserve the two featured tracks and their explanation and evidence fields, the main-side assessment and CV flows, and the archived benchmark outputs. A duplicate declaration without a level previously displaced an explicit `0.90` and scheduled `foundation`, `goal`. With explicit evidence taking precedence, that example schedules neither. Conflicting explicit scores still use the lower value.
- Six test setup errors came from a working CSV with invalid UTF-8. The index and both parents contained identical clean bytes. All 126,051 occupation-skill records had the same relationship keys in the corrupted and clean files. After repairing the working CSV, the clean dataset build and both real HTTP smoke checks passed.
- The smoke check derives the expected count from the generated ESCO manifest and the versioned overlay, and verifies the service's loaded input hashes. It verified 14,629 skills and 96 ESCO occupations. Full suite: 570 collected and passed, including 38 Gradio tests. CI groups: 455 unit and graph, 8 property, 69 integration, and 38 Gradio tests.
- All 12 two-track snapshots matched on seeds 1, 7, and 42. All 13 legacy outputs matched the pre-merge planner in the same checkout. The older legacy fixture differs for all 13. Across 485 serving plans, coverage was 11,720/11,720 essential steps, with zero violations across 960 prerequisite checks.
- Serving benchmark replay: Precision@5 0.0800 and nDCG@5 0.0980, with zero violations across 18 prerequisite checks. The historical 0.2800 and 0.2581 curriculum-prefix run used the same five personas, authored relevance labels, metric formulas, and base ESCO artifact hashes. Its candidate graph had 13,939 skills, 96 occupations, and 2 active hard edges in the comparable v1.2 report. This run has 14,629 skills, 97 occupations, and 38 active hard edges. The overlay, prerequisites, and ordering changed together. The separate historical study-now evaluation scored the API `next_steps` list.
- The local external extraction archive scored 826 sentences with unchanged F1 of 0.2717334721. The pinned archive URL and package download were unavailable from this session. `pip check` passed with OpenTelemetry API 1.45.1 installed. The repository pins 1.45.2, the fixed release in [GHSA-mf5v-w3w3-f6cg](https://github.com/open-telemetry/opentelemetry-python/security/advisories/GHSA-mf5v-w3w3-f6cg).

Reproduce from `ai/` with the project Python environment active.

```powershell
python scripts/build_dataset.py
python -m pytest tests lab/tests -q
python scripts/smoke_services.py
python -m tests.golden.check_round3
foreach ($seed in 1, 7, 42) {
    $env:PYTHONHASHSEED = "$seed"
    python -m tests.golden.two_track --write ".work/two-track-$seed.json" --expected tests/golden/two_track_snapshot.json
}
Get-FileHash .work/two-track-1.json, .work/two-track-7.json, .work/two-track-42.json
python -m tests.golden.run --write .work/legacy-journeys.json
python -m scripts.compare_baselines
python run_benchmarks.py --output-dir .work/round95b-benchmark
python scripts/compare_external_skills.py references/archives/Skill-Extraction-benchmark-main.zip test
python -m pip check
```

## Round 9.5 local verification

- Integration baseline `889ba92830aa071ec396adae6753509b76b79eb0`. The GitHub Actions localhost smoke check failed because it expected 13,939 skills and `/health` reported 14,629 for the graph with the computing overlay. The same script failed locally before the fix. After updating the exact expected count, the FastAPI and Gradio subprocess smoke checks passed.
- The full local suite collected 568 tests, with 568 passing and 0 failing. Default pytest discovers the 530 tests under `tests/`. The combined command includes another 38 under `lab/tests/`.
- A clean ESCO rebuild into temporary processed and interim directories produced 13,939 unique ESCO skills and 96 core computing occupations. Both localhost smoke checks also passed against the freshly built artifacts.
- Split the planner's serving and experimental priority keys into fixed-length tuples and simplified the real-text skill-heading parser. The 12 golden journeys still match the committed snapshot across seeds 1, 7, and 42. The five-persona serving benchmark stayed at Precision@5 0.0800 and nDCG@5 0.0980 with 0 violations across 18 graph checks. The 485-plan comparator scheduled all 11,720 essential skills with 0 violations across 960 prerequisite checks.
- The 13 legacy journeys differ from the historical fixture and match the current `HEAD` planner output byte for byte. The AI Engineer beginner and experienced examples returned 68 and 65 steps. The Full-Stack Developer examples returned 34 and 30.
- The local external extraction archive scored 826 test sentences at unchanged F1 0.2717334721. The optional MiniLM runtime could not be exercised because the local model and tokenizer artifacts were unavailable.
- Updated the OpenTelemetry API pin to 1.45.2 for CVE-2026-126360. Python checks used the installed 1.45.1 because the shell could not fetch the patched package.

Reproduce from `ai/` with the project Python environment active.

```powershell
python -m pytest tests lab/tests -p no:cacheprovider
python scripts/smoke_services.py
foreach ($seed in 1, 7, 42) {
    $env:PYTHONHASHSEED = "$seed"
    python -m tests.golden.two_track --write (Join-Path $env:TEMP "pathgraph-pr7-$seed.json") --expected tests/golden/two_track_snapshot.json
}
python -m tests.golden.check_round3
python -m scripts.compare_baselines
python run_benchmarks.py --output-dir $env:TEMP
python scripts/compare_external_skills.py references/archives/Skill-Extraction-benchmark-main.zip test
```

## Round 9 author review

Baseline `598e2e2` on `ai-improvements`. Ingesting an author approval or eligible reversal records `author_reviewed` on the T0 edge and on roadmap explanations grounded in that edge. The direction, evidence, product and cycle checks still apply. A rejected edge is removed. The first workbook sheet has 76 check hints and blank verdicts.

The [independent signal audit](../../knowledge/computing/hard-edge-independent-audit.csv) contains one entry per existing hard pair. Counts use each career’s live hard prerequisites. It found a separate published signal for 20 of 29 AI Engineer pairs and 22 of 32 Full-Stack Developer pairs. Entries distinguish observed course order, explicit prerequisites, and worked dependencies from the absence of a corroborating source. These observations leave edge labels and tiers intact. The thesis export reports machine-authored, author-reviewed and externally reviewed totals from the graph.

All 568 tests passed. All 12 golden journeys matched the Round 8 snapshot on hash seeds 1, 7 and 42. The legacy snapshot matched byte for byte. The comparator scheduled all 11,720 essential steps across 485 plans and reported zero prerequisite violations, blocker mismatches or stage reversals.

```powershell
python -m scripts.ingest_review_verdicts ../knowledge/computing/REVIEW_SHEET.xlsx --generate
python -m scripts.ingest_review_verdicts completed-review.xlsx --reviewer "Project author" --reviewer-role author
python -m scripts.audit_hard_edge_signals --require-complete
python -m scripts.export_thesis_tables --format markdown
python -m pytest -q -p no:cacheprovider tests lab/tests
python -m tests.golden.two_track --write .work/r9-replay.json --expected tests/golden/two_track_snapshot.json
```

## Round 8 learner roadmap

Baseline `870721e` on `ai-improvements`. The recommendation response now gives every roadmap step a prerequisite-based `why_now` and an `evidence_label`. Today the served labels are machine-authored. In the absence of a hard prerequisite, the explanation reads “Foundation.”

The API groups skill IDs for Confirm first, Core path and Additional ESCO requirements in `roadmap_stages`. The Gradio roadmap keeps the server order, shows prerequisite chips and uses “Suggested order” for machine-authored evidence. Confirmation adds the learner’s own proficiency to the plan inputs. Skip removes the pending claim while preserving lessons still required by the goal. The learner-panel smoke test exercises both actions and renders the beginner AI Engineer plan. The thesis coverage table labels the 20 AI Engineer uncovered steps as extras-stage steps.

All 567 tests passed. The 12 golden journeys matched the Round 7 snapshot across hash seeds 1, 7 and 42. The legacy snapshot matched byte for byte. The 485-plan comparator scheduled all 11,720 essential steps and found zero violations, blocker mismatches or stage reversals.

```powershell
python -m pytest -q -p no:cacheprovider tests lab/tests
python -m tests.golden.two_track --write .work/r8-replay.json --expected tests/golden/two_track_snapshot.json
python -m tests.golden.run --write .work/r8-legacy.json
python scripts/compare_baselines.py
python -m scripts.export_thesis_tables --format markdown
```

Regenerate both TypeScript copies from `contracts/` with `npm run codegen` and `npm run codegen:frontend`.

## Round 7 tooling

Baseline `801ab09` on `ai-improvements`. The reviewer workbook has 76 hard or demoted pairs and 198 other advisory pairs. Six hard pairs have priority 1. The filled-workbook test applied one hard verdict and one advisory verdict using the existing ingestion rules.

The text harness found no `.txt` excerpts. Its smoke check uses the existing CV fixture in memory. Unresolved candidates are entries in explicit skill lists, and the scores describe lexical confidence. Thesis exports use live counts and treat undocumented manual or source-backed provenance as other.

The MDN probe failed DNS with curl exit 6. The PowerShell verifier exited 1 and reported the catalogue check as skipped. Both cached MiniLM files matched the pinned manifest. All 566 tests, the legacy golden checks and the prerequisite comparator passed. The 12 golden journeys retained the Round 6B snapshot across three hash seeds, with zero reversals in 92 applicable checks. The Windows sandbox blocked the Bash launch. Both launchers use the same Python program.

```powershell
python -m scripts.ingest_review_verdicts ../knowledge/computing/REVIEW_SHEET.xlsx --generate
./scripts/run_local_verification.ps1
python -m scripts.eval_real_text
python -m scripts.export_thesis_tables --format markdown
python -m scripts.export_thesis_tables --format latex
```

On Bash, run `./scripts/run_local_verification.sh` from `ai/`. Use the project environment with the serving, development and lab dependencies installed. The verification summary includes catalogue and MiniLM outcomes alongside the offline checks.

## Round 6B

Baseline `399d1ee` on `ai-improvements`. The two featured tracks use the same hard-edge evidence policy.

| Career | Beginner steps | Hard edges in beginner plan | Track hard pairs with verified external citation | Track hard pairs with machine-authored bases only |
| --- | ---: | ---: | ---: | ---: |
| AI Engineer | 68 | 25 | 0 | 29 |
| Full-Stack Developer | 34 | 14 | 0 | 32 |

The beginner hard-edge counts and skill sets match the baseline. AI Engineer has 40 core steps and 28 additional ESCO steps. No core AI Engineer step or Full-Stack beginner step lacks an edge or foundation flag.

## Review and evidence

- The [readable sheet](../../knowledge/computing/REVIEW_SHEET_readable.csv) has 274 unique pairs. It opens with 53 effective hard pairs, then the 23 R6A demotions and 198 other advisory pairs.
- The [Round 5 exclusion audit](../../knowledge/computing/round5_review_exclusion_audit.csv) traces 28 dropped rows covering 17 distinct pairs. The former generator applied AI hard-edge suppressions across both tracks. The explicit Embeddings → Vectors exclusion has its own reason. The sheet restores all 14 pairs that currently serve as hard.
- The [evidence table](../../knowledge/computing/hard-edge-signals.csv) identifies machine-authored instructional logic, taxonomy, definition and occupational depth. An external citation can count only with an explicit dependency, fetch timestamp, successful HTTP status and page title. The five former citation-backed relationships were re-evaluated using explicitly labeled internal bases.
- `curl -sI https://developer.mozilla.org` failed DNS resolution with exit 6. No citation or catalogue row was verified in this round.

## Golden results

- All 565 tests passed. The 12-journey snapshot is identical across hash seeds 1, 7 and 42.
- Advisory order applies when both skills are already in the plan. It does not add a skill or make it a hard blocker.
- Across 12 journeys, reversals fell from 12 to zero in 92 applicable ordering checks. The first attempt still left six reversals in plans with declared skills. Both skills were scheduled, but the ordering filter skipped a prerequisite that satisfied the eligibility threshold. The final plan orders scheduled refreshers before the lessons that use them.
- The journeys retain their skill sets, hard blockers and confirmation prompts. In the AI Engineer declared journey, Calculus, Software testing and Git move into the first five next steps while the Python-dependent labs move later.
- The 485-plan comparator found 11,720 of 11,720 essential steps scheduled and checked 960 prerequisite occurrences. It found zero violations, blocker mismatches or stage reversals. The legacy snapshot matches the baseline byte for byte.
- The external skill extraction test reproduced F1 of 0.2717334721 on 826 scored sentences.

## Reproduce

From `ai/` with the project environment active and `src` and `ai/` on PYTHONPATH.

```powershell
curl.exe -sI https://developer.mozilla.org
python scripts/ingest_review_verdicts.py --generate
python -m pytest -q -p no:cacheprovider tests lab/tests
foreach ($seed in 1, 7, 42) {
    $env:PYTHONHASHSEED = "$seed"
    python -m tests.golden.two_track --write ".work/r6b-seed-$seed.json" --expected tests/golden/two_track_snapshot.json
}
python -m tests.golden.run --write .work/r6b-legacy.json
python scripts/compare_baselines.py
python scripts/compare_external_skills.py references/archives/Skill-Extraction-benchmark-main.zip test
```
