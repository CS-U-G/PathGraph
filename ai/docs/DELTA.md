# PathGraph AI evaluation delta

## Round 13.7 Lab prerequisite consistency

- The Lab now validates and ranks sequences using the selected career's effective hard prerequisites and the planner's alternative selection. It follows the curriculum's learner evidence rules for provisional and disputed levels. Beginner checks changed from 2 to 25 for AI Engineer, 6 to 3 for Mobile, and 7 to 8 for Software. Software's false Relational databases → SQL violation fell from one to zero. Regression tests detect genuinely absent and late requirements on all three tracks.
- The pinned ESCO v1.2.1 raw occupations and processed occupations agree on the exact Mobile and Software concept IDs. Five serving dataset checksums matched. Both plan requests returned HTTP 200 and echoed the exact IDs with zero outbound connection attempts under a DNS and socket audit. The IDs are lookup keys and data fields. The published namespace is documented by [the European Commission](https://esco.ec.europa.eu/en/use-esco/use-esco-services-api/esco-web-service-api).
- The full suite passed 620 tests, including 32 passing tests in the focused Lab run. Both service smokes passed with 14,636 skills and 96 ESCO occupations. The three-track sweep ran 90 profiles and 1,064 hard checks with zero violations or omissions. The broader comparator scheduled all 11,800 essential steps over 485 plans with zero violations or cycles. All 12 historical journeys matched at seeds 1, 7 and 42, and the legacy ordering assertions and `pip check` passed.

From the authoritative AI module:

```powershell
$env:PYTHONPATH = 'src;.'
$env:GRADIO_ANALYTICS_ENABLED = 'False'
$py = '.\.venv\Scripts\python.exe'
& $py -m pytest -q -p no:cacheprovider tests lab/tests
& $py scripts/smoke_services.py
& $py scripts/evaluate_three_track.py
& $py scripts/compare_baselines.py
& $py -m pip check
foreach ($seed in 1,7,42) {
    $env:PYTHONHASHSEED = "$seed"
    & $py -m tests.golden.two_track --write (Join-Path $env:TEMP "pathgraph-round137-golden-$seed.json") --expected tests/golden/two_track_snapshot.json
}
& $py -m tests.golden.check_round3 --output (Join-Path $env:TEMP 'pathgraph-round137-legacy.json')
```

## Round 13.6 PR #8 remediation

- The starting checkout at `3072f52` passed 599 tests. The final suite passed 615, including 79 passing tests in the focused review run. The CV comparison now applies serving's learner-claim filter. Both examples retain SQL alone in CV mode and both mentions in generic mode. The job-ad validation replay scored generic inflected F1 of 0.4089 and CV exact F1 of 0.3154 over 111 sentences. Job-ad labels do not measure CV attribution accuracy.
- Reviewer replays export ordered canonical IDs. Top-five comparisons require all displayed candidates to be judged. Pooled nDCG uses the adjudicated panel as its ideal ranking and MRR@5 counts the first positive non-deferred item within five ranks. Full-ranking metrics require judgments for every exported rank. The validation export retained ranks beyond five in all 36 cases for each of two policies while keeping the panel blinded. A synthetic rank-six match changed full MRR from 0 to 0.1667 and nDCG@10 from 0 to 0.3562.
- A scalar URI previously caused `TypeError`. The cache now validates URI shape, row count, metadata, and dimensions before reuse. Temporary caches verified controlled rebuilding and reuse. Lab target construction drops its unused stack argument. The API target still supports it.
- Software Developer now scopes hard prerequisites to applicable corroborated foundations and retains the four introductory programming-language alternatives with machine-authored evidence. Relational databases is advisory for SQL. The beginner plan moved from 47 to 46 steps and from nine to eight hard checks while retaining SQL and all essentials.
- The three-track sweep completed 90 profiles and 1,064 hard checks with zero violations or omitted essentials. The broader sweep scheduled all 11,800 essential steps in 485 plans and found zero cycles, violations, or stage reversals across 895 hard checks. FastAPI and Gradio passed live smoke with 14,636 skills and 96 ESCO occupations. `pip check` passed. The 12 historical journeys matched under seeds 1, 7 and 42. The legacy graph assertions passed, and the before/after legacy replay changed only the two Software Developer journeys. Held-out linking resolved 135/200, two-track lexical resolved 157/200, and combined MiniLM resolved 178/200. Each reported zero wrong IDs and false accepts.

From the authoritative AI module:

```powershell
$env:PYTHONPATH = 'src;.'
$env:GRADIO_ANALYTICS_ENABLED = 'False'
$py = '.\.venv\Scripts\python.exe'
& $py -m pytest -q -p no:cacheprovider tests lab/tests
& $py scripts/smoke_services.py
& $py scripts/evaluate_three_track.py
& $py scripts/compare_baselines.py
& $py -m pip check
foreach ($seed in 1,7,42) {
    $env:PYTHONHASHSEED = "$seed"
    & $py -m tests.golden.two_track --write (Join-Path $env:TEMP "pathgraph-round136-golden-$seed.json") --expected tests/golden/two_track_snapshot.json
}
& $py -m tests.golden.check_round3 --output (Join-Path $env:TEMP 'pathgraph-round136-legacy.json')
& $py -m tests.golden.run --write (Join-Path $env:TEMP 'pathgraph-round136-legacy-journeys.json')
& $py -m tests.golden.link_quality held-out
& $py -m tests.golden.link_quality two-track --compare-local --measure-serving
& $py scripts/compare_external_skills.py references/archives/Skill-Extraction-benchmark-main.zip validation --context generic --match inflected
& $py scripts/compare_external_skills.py references/archives/Skill-Extraction-benchmark-main.zip validation --context cv
& $py scripts/evaluate_study_ranking.py three-track-validation --panel tests/fixtures/adaptive_study_relevance.tsv --policies prerequisite-v2 competency-v2 --repeats 2 --output (Join-Path $env:TEMP 'pathgraph-round136-replay.json') --review-output (Join-Path $env:TEMP 'pathgraph-round136-panel.csv')
```

## Round 13.5 consolidation

The authoritative checkout is D:\Center\Github_Profile\PathGraph. Local branch integrate/codex-ai is at 8d7e388, local main is at cae664d, and the available origin/main is at ac46029 (PR #6). There was no merge, rebase, staged change or unresolved index entry. The owner reports PR #7 merged. The local refs predate that merge. The remote tip and merge strategy remain unverified.

Source reads, Python execution, directory creation and a disposable Python-file write under ai all succeeded. git update-ref exited 128 with permission denied on .git/refs/heads/round135-permission-probe.lock. git fetch origin exited 255 with permission denied on .git/FETCH_HEAD. git ls-remote origin refs/heads/main exited 128 with “Could not resolve host: github.com”. The Git directory is a sibling of the writable ai module. No branch or commit was created.

A verified pre-edit checkpoint is at D:\workspace\PathGraph-Round135-20261201-120411\PathGraph-round135-checkpoint.zip. It contains 128 entries with verified SHA-256 digests, including separate staged and unstaged patches, untracked sources, model files and existing evaluation evidence. Earlier checkpoints were kept as partial snapshots after live edits were detected. Archive SHA-256: 05980d43013b2f9cb5c7791b8e3eb2eb6c0ae42b2c4c48f3e2c07f1b51d9f56b.

| Rounds | Reconciliation |
| --- | --- |
| 1–3 | Existing prerequisite overlay, evidence tiers and ordering are in branch history. The earlier 5f7aa56 bundle tip has the same patch ID as 9703b58. The detached 44e9403 worktree is historical. |
| 4–5 | b1a70d9 and ed9ce03 are already ancestors. Their download review CSVs and duplicate bundles are historical. |
| 6 | 399d1ee and 801ab09 are already ancestors. Reviews and evidence are in knowledge/computing. Earlier transfer sheets are historical. |
| 7–9 | 870721e, 598e2e2 and 8af94d0 are already ancestors. Reviewer tooling, roadmap explanations and verdict ingestion are present. The Round 9.5B workflow and contract patch passed a reverse application check. The old finish script is obsolete. |
| 10 | 8d7e388 already contains Study Now policy, competency-aware ranking and replay tooling. Before and after JSON are historical evidence. |
| 11 | Native ESCO career mappings, Mobile curriculum, Dart/Flutter, Software language alternatives and retirement handling are in the working tree. The earlier checkpoint has superseded copies and matching data. |
| 12 | Evidence confirmation, negation and attribution, resources, review tooling and MiniLM cache recovery are in the working tree. The earlier checkpoint does not need replay. |
| 13 | The working tree contains the adaptive evaluators and fixtures, revised extraction and linking, separate mobile and software advisory ordering, and their tests. The preflight archive preserves earlier versions. Experimental rankers remain evaluators. |

The final checkout imports the package, graph, resolver, extractor, embedding code, recommenders and API service from ai/src/pathgraph_ai. The full suite passed all 599 tests. FastAPI and Gradio passed local smoke checks. The 90-profile structural sweep exercised 1,092 checks with zero violations, blocker mismatches or omitted essentials. The 485-plan comparison scheduled all 11,800 essentials across 965 checks with zero violations and zero graph cycles. The 12 historical journeys matched the frozen SHA-256 9d4c32725a08dde8dd0588df4aaee7253ac48cc86bad85a992d6a387127a375b under seeds 1, 7 and 42. The legacy golden and pip check passed. The checked environment uses OpenTelemetry API 1.45.1. The frontend lacks a runnable package manifest, and the isolated backend build could not restore NuGet assets.

All seven processed checksums matched the ESCO v1.2.1 manifest. The working raw release contains 19 CSV files. Pinned ONNX and tokenizer checksums matched. Live MiniLM produced a finite (5, 384) batch. A fresh temporary (726, 384) index matched the existing cache and reloaded exactly, including seven mobile overlays.

On the separate two-track phrase set, lexical linking moved from 156 to 157 correct out of 200 and combined suggestions from 177 to 178. Both went from one wrong ID to zero, with zero false accepts among 40 negative cases. The declared-skill holdout remained at 135/200 with zero wrong IDs and false accepts. The retained Round 13 external test shows job-text F1 from 0.2717 to 0.2749 over 826 sentences. The fresh dense validation scored 0.4089 F1 with inflected lexical extraction, and the strongest dense configurations tied it.

On the 36-case machine-authored expanded validation split, Study Now nDCG@5 was 0.4611 for the default prerequisite-aware policy, 0.4611 for coverage adaptive, 0.4641 for continuity adaptive and 0.4953 for competency-only. Each exercised 348 hard checks with zero violations. The archived nine-case frozen replay scores 0.5538 for the default and both adaptive policies and 0.6096 for competency-only. The experimental ranking policies are not production defaults. Independent relevance and learning outcomes remain unmeasured.

The research validator passed with 24 PDFs, 23 local works, 35 bibliography records and 11 local assets. The research ZIP duplicates the existing checkout records. Keep existing research changes together for separate review. Exclude historical bundles, ZIPs, reviewer exports, intermediate experiments, package caches and model binaries from the AI staging selection.

Reproduce from ai using the current project interpreter. The smoke and Gradio tests use loopback with analytics disabled and child-shell proxy overrides where an inherited SOCKS setting blocks import.

```powershell
$env:PYTHONPATH = 'src;.'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:GRADIO_ANALYTICS_ENABLED = 'False'
$env:HTTP_PROXY = $env:HTTPS_PROXY = $env:ALL_PROXY = 'http://127.0.0.1:9'
$env:NO_PROXY = '127.0.0.1,localhost'
$py = '.\.venv\Scripts\python.exe'
& $py -m pytest -q -p no:cacheprovider tests lab/tests
& $py scripts/smoke_services.py
& $py scripts/evaluate_three_track.py
& $py scripts/compare_baselines.py
& $py -m pip check
foreach ($seed in 1,7,42) {
    $env:PYTHONHASHSEED = "$seed"
    & $py -m tests.golden.two_track --write ".work/round135-golden-$seed.json" --expected tests/golden/two_track_snapshot.json
}
& $py -m tests.golden.check_round3 --output .work/round135-legacy.json
& $py scripts/evaluate_study_ranking.py three-track-validation --panel tests/fixtures/adaptive_study_relevance.tsv --policies curriculum-ready-v2 competency-v2 prerequisite-v2 coverage-adaptive-v3 continuity-adaptive-v3
& $py scripts/evaluate_external_skills.py references/archives/Skill-Extraction-benchmark-main.zip validation --output .work/round135-extraction.json
& $py scripts/evaluate_dense_extraction.py references/archives/Skill-Extraction-benchmark-main.zip
& $py -m tests.golden.link_quality held-out
& $py -m tests.golden.link_quality two-track --compare-local --measure-serving
& $py docs/research/validate_research.py
```


### Prepare the PR branch in a writable checkout

Run these commands in order from normal PowerShell with GitHub access. Review the stage listing before running each commit command. The two local commits preserve the AI and research changes. The new branch takes the AI commit.

```powershell
Set-Location 'D:\Center\Github_Profile\PathGraph'
$base = '8d7e3888a3233c7fbd60a9a62fdee5abd6b4b884'
if ((git rev-parse HEAD) -ne $base -or (git branch --show-current) -ne 'integrate/codex-ai') { throw 'Checkout changed' }
if (git ls-files -u) { throw 'Resolve the existing conflicts first' }
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { throw 'Preserve existing staged changes first' }
git status --short --branch
git switch -c recovery/pathgraph-round135
if ($LASTEXITCODE -ne 0) { throw 'Recovery branch could not be created' }
git add -- ai/.gitignore ai/AGENTS.md ai/docs/DELTA.md ai/docs/KNOWN_ISSUES.md ai/docs/TWO_TRACK_RELEASE.md ai/lab ai/scripts ai/src/pathgraph_ai ai/tests
if ($LASTEXITCODE -ne 0) { throw 'AI staging failed' }
git diff --cached --name-status
$panels = @('ai/tests/fixtures/adaptive_study_relevance.tsv', 'ai/tests/fixtures/three_track_relevance.tsv')
$strictPaths = @('.') + ($panels | ForEach-Object { ":(exclude)$_" })
git diff --cached --check -- @strictPaths
if ($LASTEXITCODE -ne 0) { throw 'AI staged diff check failed' }
foreach ($panel in $panels) {
    $rows = @(git show ":$panel")
    if ($LASTEXITCODE -ne 0 -or $rows.Count -lt 2) { throw "Missing staged fixture $panel" }
    $width = $rows[0].Split([char]9).Count
    foreach ($row in $rows) {
        $fields = $row.Split([char]9)
        if ($fields.Count -ne $width -or ($fields | Where-Object { $_ -cne $_.Trim() })) {
            throw "Invalid TSV row in $panel"
        }
    }
}
git commit -m 'feat(ai): consolidate three-track recommendation intelligence'
if ($LASTEXITCODE -ne 0) { throw 'AI checkpoint commit failed' }
git add -- ai/docs/research ai/docs/reference-projects
if ($LASTEXITCODE -ne 0) { throw 'Research staging failed' }
git diff --cached --name-status
git diff --cached --check
if ($LASTEXITCODE -ne 0) { throw 'Research staged diff check failed' }
git commit -m 'docs(ai): preserve research acquisition evidence'
if ($LASTEXITCODE -ne 0) { throw 'Research checkpoint commit failed' }
if (git status --porcelain) { throw 'Review remaining changes before switching branches' }
git fetch origin
if ($LASTEXITCODE -ne 0) { throw 'Could not verify current origin/main' }
git log --first-parent --oneline origin/main -12
git merge-base --is-ancestor $base origin/main
if ($LASTEXITCODE -ne 0) {
    git diff --name-status $base origin/main -- ai knowledge contracts .github/workflows/ci.yml frontend/src/app/core/contracts
    throw 'Verify PR #7 patch equivalence and reconcile differences before cherry-picking'
}
git switch -c feat/ai-three-track-intelligence origin/main
if ($LASTEXITCODE -ne 0) { throw 'PR branch could not be created' }
git cherry-pick 'recovery/pathgraph-round135~1'
if ($LASTEXITCODE -ne 0) { throw 'Review the cherry-pick conflict before continuing' }
git diff --name-status origin/main...HEAD
git diff --check origin/main...HEAD -- @strictPaths
if ($LASTEXITCODE -ne 0) { throw 'PR diff check failed' }
git status --short --branch
```

Run the verification commands above from the new branch. The two ranking fixtures contain intentional final tabs for empty TSV fields. The staged fixture check validates every field and preserves the original bytes. The research commit stays available on the recovery branch for separate review.

## Round 13 adaptive recommendation and semantic accuracy

Round 13 kept `prerequisite-v2` as the serving policy. It corrected a canonical assignment, three CV attribution patterns and a dispute that could unlock hard dependents while the skill still required confirmation. Generic extraction gained conservative multiword inflection matching. Mobile and Software Developer gained advisory preparation. The three active ESCO careers and archived Full-Stack Developer journeys remain in place.

Work started on `integrate/codex-ai` at `8d7e3888a3233c7fbd60a9a62fdee5abd6b4b884`, with 49 modified or untracked inputs. `D:\workspace\pathgraph-round13-preflight.zip` contains their verified contents, the tracked diff and HEAD. Its SHA-256 is `437b734dcbd00a30dcf2ce6859a81b18901e82f5f4ba84a58e445a6c7015fd6d`. The final sources are in the same checkout at the same HEAD. Separate updates to `AGENTS.md` and the Round 13.5 consolidation are preserved. `D:\workspace\pathgraph-round13-final.zip` retains the resulting working-tree files, experiment outputs and original blinded inputs.

### Experienced learner ranking

All 14 positively judged options across the three historical experienced cases were already eligible. The pools contained 49, 24 and 33 candidates. The three cases had an eligible nDCG@5 ceiling of 1.0000 and scored 0.1974 on average. Eligibility and candidate generation did not explain these misses. Judgments are sparse and machine-authored, and an unjudged skill may still be useful.

| Historical case | Mechanism | Learner-visible effect |
| --- | --- | --- |
| AI Engineer, model to serving | Calculus scored 0.6348, including 0.1000 foundation and 0.1500 downstream credit. Deployment scored 0.4707. Data drift scored 0.3826 and fell into the optional tier. | Deployment ranked 8th, Software testing 9th and Data drift 47th despite explicit machine learning and Model evaluation evidence. |
| Mobile, offline app release | Object-oriented programming scored 0.5152 with foundation and readiness credit. API security scored 0.3217. Release preparation lost 0.0500 from pending advisory preparation. | Unit testing and Software testing ranked 4th and 5th. API security and release ranked 8th and 15th. Advanced app work did not establish Variables or debugging proficiency. |
| Software Developer, release quality | Problem decomposition scored 0.4950 with a 0.1000 foundation bonus. CI/CD and Refactoring scored 0.3200 and 0.3150 on career fit alone. | CI/CD and Refactoring ranked 8th and 9th despite explicit unit testing, integration testing, Git and review experience. Requirements analysis ranked 4th. |

On expanded development, removing foundation changed nDCG@5 by −0.0055, removing readiness by +0.0015, and removing downstream by −0.0169. Removing readiness improved the historical intermediate subgroup from 0.4839 to 0.6241 while the experienced subgroup stayed at 0.1974. Each case exposes a different mix of weak priority signals and incomplete learner evidence. The input also lacks an immediate objective such as preparing an existing app for release.

### Controlled adaptive experiments

`coverage-adaptive-v3` smoothly reduces foundation and downstream contributions as confidence-weighted core coverage rises. `continuity-adaptive-v3` also credits confirmed hard or advisory preparation and related core labels. The eligible pools matched for all compared cases. The API replay checks repeated outputs, reports each score contribution and tracks nDCG at 3/5/10, Precision@5, MRR, judged inappropriate recommendations, lexical overlap, hard violations and repetition.

The new fixture contains 54 development, 36 validation and nine frozen cases with machine-authored judgments. Cases include career transitions, unconfirmed mentions and practical gaps. The fixture SHA-256 is `b8de0b5f0848c8e2c853d29b0b4f12eededf01f36ec9f639be70eb5d22c6c796`. The new frozen set was scored once after policy comparison and contains three cases per career and per stage. The observed historical frozen panel was used as a regression diagnostic.

| Policy | Integrated development nDCG@5 | Integrated validation nDCG@5 | Validation experienced | New frozen nDCG@5 | New frozen experienced |
| --- | ---: | ---: | ---: | ---: | ---: |
| Prerequisite-aware | 0.5074 | 0.4611 | 0.2499 | 0.5538 | 0.2855 |
| Competency-only | 0.5067 | 0.4953 | 0.2832 | 0.6096 | 0.3391 |
| Coverage adaptive | 0.5036 | 0.4611 | 0.2499 | 0.5538 | 0.2855 |
| Continuity adaptive | 0.5004 | 0.4641 | 0.2468 | 0.5538 | 0.2855 |

| Integrated validation nDCG@5 | AI Engineer | Mobile | Software | Beginner | Intermediate | Experienced |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Prerequisite-aware and coverage adaptive | 0.5042 | 0.4049 | 0.4743 | 0.8543 | 0.4904 | 0.2499 |
| Competency-only | 0.6512 | 0.4174 | 0.4173 | 0.8956 | 0.5192 | 0.2832 |
| Continuity adaptive | 0.4927 | 0.4201 | 0.4793 | 0.8543 | 0.5083 | 0.2468 |

Continuity improved six integrated validation cases, tied 24 and worsened six. Its paired gain of +0.0029 had a descriptive 95% bootstrap interval of [−0.0160, +0.0247]. Competency-only improved 20 cases, tied four and worsened 12. Its +0.0341 interval was [−0.0092, +0.0796], and Software Developer nDCG@5 fell by 0.0570. Neither adaptive policy improved both expanded development and validation. The 36-case integrated serving replay had nDCG@3/@5/@10 of 0.4231/0.4611/0.6486, Precision@5 of 0.4722, MRR of 0.7891 and judged inappropriate rate of 0.0056. All 180 suggestions were eligible, with zero mastered repetitions. The lexical redundancy proxy was zero on that split and measures overlap in labels only.

### Skill linking and extraction

`relational database` previously resolved to the broad ESCO `database` concept (`43ae58b9-5e56-4524-b45a-b422777a0576`) through a normalized alias scored at 0.92. MiniLM ranked `pg:skill/relational-databases` first at cosine 0.9516, against a 0.7085 runner-up. A unique broad alias that ends in the broad label can now yield a distinct curated preferred label when the complete plural form matches. Explicit IDs, exact preferred labels and ambiguity protection still take precedence.

| Phrase evaluation | Before | After |
| --- | ---: | ---: |
| Separate phrase set, lexical correct | 156/200 | 157/200 |
| Separate phrase set, dense correct | 92/200 | 92/200 |
| Separate phrase set, hybrid correct | 177/200 | 178/200 |
| Separate phrase set, hybrid wrong IDs | 1 | 0 |
| Separate phrase set, hybrid false accepts | 0/40 | 0/40 |
| Declared-skill holdout, lexical correct | 135/200 | 135/200 |

Post-change candidate Recall@5 was 0.815 lexical, 0.995 raw dense and 1.000 hybrid. MRR@5 was 0.8125, 0.9813 and 0.9938 respectively. Filtering by historical career tags reduced raw dense Recall@5 to 0.475. Thresholded hybrid suggestions abstained on 0.2583 of all inputs and had 1.0000 selective accuracy on this fixture. The separate declared-skill replay retained zero wrong IDs and zero false accepts among 40 negatives. Dense suggestions remain opt-in and require explicit confirmation. The verified MiniLM cache holds 726 by 384 vectors, covers all seven Mobile overlays, and uses 1,115,136 matrix bytes. The combined retrieval probe measured 60.209 ms p95 during concurrent verification.

The job-text benchmark measures micro F1 of canonical skill sets per sentence, with an exact-label crosswalk from ESCO 1.1 to 1.2.1. Sentences with unresolved gold labels are excluded. TECH and HOUSE include skill spans and TECHWOLF includes sentence labels. On validation, only 55 of 257 mapped TECH and HOUSE span instances received a correct exact link. Errors included unwritten aliases, inflected verb/object phrases, product names with mismatched ESCO meanings, and more generic catalogue labels for specific tasks. The benchmark was used for evaluation. [TECH data card](https://huggingface.co/datasets/TechWolf/skill-extraction-tech) · [HOUSE data card](https://huggingface.co/datasets/TechWolf/skill-extraction-house)

| Job-text experiment | Result |
| --- | --- |
| Exact ESCO vs unique multiword inflections, validation | 0.4045 → 0.4089 F1. Dropping common connectors produced the same score and stayed out of serving. |
| Whole sentence and automatic windows, dense MiniLM validation | The strongest runs tied 0.4089. The looser window run added two incorrect IDs and fell to 0.4059. Given gold spans, dense Recall@1 and Recall@5 were 0.4791 and 0.7628 across unique mapped spans. The 13,939-vector index uses 21,410,304 matrix bytes and scored 1,712 queries in 17.426 s. |
| Pinned external test, 826 sentences | 0.2717 → 0.2749 F1 with inflection matching. The paired interval for the difference was [−0.0005, +0.0077]. The result falls short of a substantial improvement. |

Unique inflection matching now serves generic ESCO text and preserves exact multiword matches. It emits mentions without proficiency. In a 30-repeat probe, median extraction time moved from 0.218 to 0.299 ms for one sentence and from 30.330 to 32.753 ms for 100 repeated lines. Retained Python allocations for the extractor after construction were 482,890 bytes without inflections and 12,052,764 bytes with inflections, measured against an already-loaded resolver.

### Learner evidence, transfer and curriculum

| API probe | Before | After |
| --- | --- | --- |
| Mobile programming rated 0.90 and 0.60 | No confirmation. Programming and Data structures appeared in Study Now. | Programming remains in the 37-step roadmap and Confirm first. Data structures stays blocked. Confirming 0.90 removes Programming from the roadmap, leaves 36 steps and puts Data structures first. Reversing the two claims preserves the result. |
| Watched a Flutter tutorial while building with Python | Flutter and Python. | Python mention. |
| Team handled app state while learner used Flutter | State management and Flutter. | Flutter mention. |
| Intends to try Flutter and used SQL last year | Flutter and SQL. | SQL mention, which still needs a current level. |
| Software Developer switches to Mobile with programming, testing and SQL | Shared canonical programming and testing can carry across goals. Persistence explains the relationship to app state. | The mobile plan has 35 steps, skips the shared mastered competencies and keeps the distinct persistence lesson. Reported SQL adds guidance on structured device storage. CV-only SQL enters confirmation and keeps the generic explanation. |

HTTP → API security is advisory in Mobile, and Unit testing → Integration testing is advisory in Software. Neither source establishes a universal learner prerequisite. Beginner hard-check counts remain 25 for AI, 3 for Mobile and 9 for Software. The release, lifecycle, state, storage and first-language routes were retained. [Android network security](https://developer.android.com/privacy-and-security/security-config) · [Android SQL and Room](https://developer.android.com/courses/android-basics-compose/course) · [The Practical Test Pyramid](https://martinfowler.com/articles/practical-test-pyramid.html)

All 36 integrated validation plans gave identical recommendations, ordering and blockers when the claim order was reversed. After reporting mastery of the first suggestion, every plan removed that skill with zero omitted essentials. The plans retained 132 of 144 previously recommended unmastered choices and made 44 previously blocked steps actionable. These are controlled input changes using the machine-authored validation profiles.

### Verification and reviewer inputs

- The full Python and Gradio suite passed all 599 tests, up from 590 before the round. The three-track replay exercised 90 diagnostic profiles and 1,092 hard checks. It found zero prerequisite violations, blocker mismatches, missing essentials, mastered repetitions or confirmation/Study Now overlaps. The 485-plan replay scheduled 11,800 of 11,800 essential steps with zero violations in 965 hard checks.
- Twelve historical golden journeys matched at seeds 1, 7 and 42 with SHA-256 `9d4c32725a08dde8dd0588df4aaee7253ac48cc86bad85a992d6a387127a375b`. The legacy golden, FastAPI, Gradio, seven ESCO manifest checks and `pip check` passed. The live OpenAPI schema exposes eight paths and 32 schemas. Checked-in contract files were preserved.
- The nine-case, 58-row blinded CSV is unchanged. Reviewer ingestion records pseudonyms, grades, deferral, rationale, pairwise agreement and adjudication. It compares policies on common fully rated cases. The blank form is rejected as a submission. Independent human judgments and learner outcomes are pending.
- GitHub CLI and the Git remote were inaccessible. SonarCloud was unverified. The installed OpenTelemetry API is 1.45.1. The existing pin remains 1.45.2 and the package download failed against both configured and official indexes. [PyPI release](https://pypi.org/project/opentelemetry-api/1.45.2/)

Run from `D:\Center\Github_Profile\PathGraph\ai`.

```powershell
$env:PYTHONPATH = 'src;.'
$env:GRADIO_ANALYTICS_ENABLED = 'False'
$env:NO_PROXY = 'localhost,127.0.0.1'
$env:ALL_PROXY = 'http://127.0.0.1:9'
$py = '.\.venv\Scripts\python.exe'
& $py -m pytest -q -p no:cacheprovider tests lab/tests
& $py scripts/smoke_services.py
& $py scripts/evaluate_three_track.py
& $py -m scripts.compare_baselines
& $py -m tests.golden.check_round3 --output .work/round13-legacy.json
foreach ($seed in 1,7,42) {
    $env:PYTHONHASHSEED = "$seed"
    & $py -m tests.golden.two_track --write ".work/round13-final-golden-$seed.json" --expected tests/golden/two_track_snapshot.json
}
$policies = 'prerequisite-v2','competency-v2','coverage-adaptive-v3','continuity-adaptive-v3'
foreach ($partition in 'development','validation','frozen') {
    & $py scripts/evaluate_study_ranking.py "three-track-$partition" --panel tests/fixtures/adaptive_study_relevance.tsv --repeats 2 --policies $policies --output ".work/round13-replay-$partition.json"
}
& $py scripts/evaluate_study_ranking.py three-track-frozen --repeats 2 --policies prerequisite-v2 competency-v2 prerequisite-v2:foundation prerequisite-v2:readiness prerequisite-v2:downstream coverage-adaptive-v3 continuity-adaptive-v3 --output .work/round13-historical-replay.json
& $py -m tests.golden.link_quality held-out
& $py -m tests.golden.link_quality two-track --compare-local
$archive = 'references/archives/Skill-Extraction-benchmark-main.zip'
& $py scripts/compare_external_skills.py $archive validation --match flexible
& $py scripts/compare_external_skills.py $archive test --match inflected
& $py scripts/evaluate_dense_extraction.py $archive
& $py .work/round13-check-replanning.py
& $py -m pip check
```

After genuine reviewer submissions arrive, run the following command with a new output path. `--adjudicate` takes a distinct adjudicator pseudonym and a completed CSV covering disputed candidates.

```powershell
& $py -m scripts.recalculate_reviewer_ranking .work/round12-validation-review.csv .work/round12-applied-validation.json --review R1 reviewer-one.csv --review R2 reviewer-two.csv --output .work/reviewer-scores.json
```

The Round 13.5 handoff establishes the current branch precautions. From a shell with Git access, first verify the remote relationship with `git fetch origin` and `git branch -r --contains 8d7e388`. A local checkpoint commit on the current integration branch can preserve the AI changes without publishing them. In the repository root, use `git add -p -- ai` for tracked source, tests and the intended documentation hunks. Stage the untracked AI implementation and fixtures explicitly using `git add -- ai/scripts/evaluate_dense_extraction.py ai/scripts/evaluate_three_track.py ai/scripts/recalculate_reviewer_ranking.py ai/src/pathgraph_ai/data/ ai/tests/fixtures/adaptive_study_relevance.tsv ai/tests/fixtures/three_track_relevance.tsv ai/tests/integration/test_three_track_service.py`. Inspect `git diff --cached --stat` and `git diff --cached --check`, then use `git commit -m 'Integrate PathGraph AI Round 13'`. Verify the current `origin/main` tree before selecting a PR base.

## Round 12 follow-through

Continued in the same checkout on `integrate/codex-ai` at `8d7e388`. The existing Round 12 changes were preserved in a verified checkpoint at `D:\workspace\pathgraph-round12-checkpoint-20261201-140459.zip` before this pass. The earlier Round 11 checkpoint is still available.

| Work package | Before | After |
| --- | --- | --- |
| Evidence and immediate recommendations | A learner who reported programming at `0.95` and `0.20` saw it in both Confirm first and Study now in all three careers. | Programming remains in the curriculum and confirmation queue. It stays out of Study now, and the original `3`, `3` and `5` dependent steps remain blocked in AI, Mobile and Software respectively. |
| CV attribution | A comma before a new first-person claim suppressed Flutter. Contracted negatives admitted unit testing and deep learning. | The three probes return Flutter, SQL and Neural networks respectively. The separate frozen phrase replay remains `135/200` with zero wrong IDs and zero false accepts among `40` negatives. |
| Evaluation and review | Existing case output contains model-authored relevance scores and policy labels. | The review export collects the deduplicated top suggestions, case evidence and known prerequisites with review fields left blank. The validation export has `9` cases and `58` candidate judgments. |
| MiniLM cache recovery | An index with a valid matrix and a malformed metadata object could raise during loading. | The decoder rejects the cache and regenerates vectors. The test covers reload, stale labels and malformed metadata. |

The three-track validation policies still score `0.6543`, `0.6980` and `0.7250` graded nDCG@5 for curriculum-ready, competency-only and prerequisite-aware respectively. In the 90-profile replay, confirmation and immediate study had zero overlap. The replay checked `1,092` hard prerequisites and found zero violations, blocker mismatches or omitted essentials. The existing serving policy, three ESCO targets and golden snapshots are preserved. A separate 485-plan replay preserved all 11,800 essential steps with zero violations across 965 hard checks.

On the historical synthetic holdout, nDCG@5 changed from `0.4391` to `0.4250`. One of 24 eligible pools changed. The Software Developer contradictory-evidence case withdrew one skill with a positive historical label because that skill now requires confirmation. That case's nDCG@5 changed from `0.3392` to `0.0000`. This is an eligibility trade-off, and no ranking weights were selected using the holdout.

All 590 tests passed. FastAPI and Gradio passed localhost smoke checks. The Gradio no-ready-step probe directed the learner to Confirm first while keeping programming in the roadmap. On this host the inherited SOCKS proxy blocked Gradio's import because `socksio` was unavailable. The successful verification ran in child shells with Gradio analytics disabled, loopback connections exempted and outbound proxy targets set to `http://127.0.0.1:9`.

Generate the review CSV and separate machine-scored journey output from `ai/` with the project Python environment active.

```powershell
$env:PYTHONPATH = 'src;.'
python scripts/evaluate_study_ranking.py three-track-validation --policies curriculum-ready-v2 competency-v2 prerequisite-v2 --review-output .work/round12-validation-review.csv --output .work/round12-applied-validation.json
python scripts/evaluate_three_track.py
```

Each reviewer can score the same CSV independently. Use `0` for a poor or unrelated immediate recommendation, `1` for an acceptable option and `2` for a priority recommendation for the given learner. Mark `would_defer` when a preparation or evidence issue should prevent immediate study, and explain the issue in the notes. The export omits machine judgments and policy identities. Independent ratings and measured learning outcomes remain pending.

### Provisional engineering assessment

These are review judgments on a ten-point scale. The benchmark results above and below are measured values. A score near five indicates a working capability with material evidence gaps. A score near eight indicates strong local verification. The highest scores require broader or independent evidence.

| Dimension | Score | Evidence and remaining limitation |
| --- | ---: | --- |
| Dataset grounding | 9 | The active occupations match the raw ESCO release and preserve its required relationships. Supplemental competency labels still need broader review. |
| Semantic skill understanding | 6 | CV attribution and negation improved on targeted probes. External job-text extraction remains weak. |
| Canonical skill resolution | 7 | The declared-skill holdout retained high abstention safety at limited recall. MiniLM expands suggestion coverage and the separate phrase set still has a wrong ID. |
| Learner competency modelling | 7 | Disputed levels trigger confirmation without granting readiness. Competency confidence is still based on local rules and assessment is limited. |
| Knowledge graph | 7 | The graph preserves typed occupational, hard and advisory relations. Coverage varies across the three paths. |
| Prerequisite validity | 6 | The structural checks pass. Independent instructional evidence is sparse on the mobile path. |
| Recommendation relevance | 5 | The policy comparison separates eligibility from ranking. The small frozen panel and experienced scenarios still expose weak relevance. |
| Personalized planning | 8 | Confirmed levels and alternative language routes change the plan while essential coverage and ordering hold. Weekly budgets remain unvalidated. |
| Resource recommendation | 5 | The catalogue contains verified skill-linked guides. Most steps lack verified materials and selection does not use learner proficiency. |
| Explainability | 7 | Readiness, evidence disputes and mobile advisory order have concrete explanations. Learner comprehension remains unmeasured. |
| Scientific evaluation | 5 | Evaluation splits, frozen snapshots and blinded review export are reproducible. Independent ratings and learning outcomes are missing. |
| Reliability | 8 | Local service smoke checks, golden replays and cache recovery passed. Operational monitoring and real user traffic are outside these checks. |
| Production readiness | 6 | Both serving surfaces work locally. Remote checks, the patched runtime environment and external vector integration remain unverified. |

## Research acquisition

- The research validator previously failed on two migration-era assumptions about the current `AGENTS.md`. It now checks the current catalogue, existing assets, checksums, bibliography and links. The existing agent instructions and historical migration record are retained.
- The local catalogue went from 23 PDFs and 22 works to 24 PDFs and 23 works. SkiLLens adds 2,393,079 bytes. The validator reports 35 bibliography records, 34 screening assessments, 11 local asset checks and 179 local links and anchors. Two candidate PDFs matched already-retained work. No new upstream source, dataset or checkpoint was installed.
- The full suite reported 590 passing tests. All 12 historical journeys matched the frozen snapshot at seeds 1, 7 and 42 with SHA-256 `9d4c32725a08dde8dd0588df4aaee7253ac48cc86bad85a992d6a387127a375b`. The three-career replay exercised 90 machine-authored scenarios and 1,092 hard checks with no violations, mismatched blockers or omitted essentials. Production source and golden expectations were preserved.

```powershell
$env:PYTHONPATH = 'src;.'
python docs/research/validate_research.py
.\.venv\Scripts\python.exe -m pytest -q -p no:cacheprovider tests lab/tests
.\.venv\Scripts\python.exe scripts/evaluate_three_track.py
foreach ($seed in 1,7,42) {
    $env:PYTHONHASHSEED = "$seed"
    .\.venv\Scripts\python.exe -m tests.golden.two_track --write ".work/research-acquisition-golden-$seed.json" --expected tests/golden/two_track_snapshot.json
}
```

## Round 12 recommendation intelligence

Round 12 continued on `integrate/codex-ai` at `8d7e388` with the Round 11 work in the same checkout. The three ESCO targets and the archived Full-Stack evaluations are preserved. A verified local checkpoint of the pre-edit diff and untracked inputs is at `D:\workspace\pathgraph-round11-checkpoint-20261201-093538.zip`.

- CV extraction now separates contrast clauses, rejects additional explicit negative claims, and skips skills attributed to another person. Before, “I've never written unit tests” and “cannot train a deep learning model” returned those competencies. The API now abstains on both. “I built a React Native app” now returns its distinct overlay competency, `pg:skill/react-native`. Historical experience remains a CV mention pending confirmation.
- Contradictory self-ratings across the prerequisite proficiency threshold now request confirmation. Conflicting programming ratings of `0.9` and `0.2` retain the lower level, keep Data structures blocked, and give the learner a way to revise the plan. Reversing the order yields the same blocker and confirmation. A confirmed `0.9` clears the blocker.
- Mobile app release now explains why Software testing comes before it, based on the Android release guide. The roadmap explains an advisory predecessor when it is credited in the curriculum or scheduled first. Software Developer steps such as technical drawings now explain their ESCO requirement. Five official skill-linked resources cover pandas, data splitting, Git, Python unit testing and Android release preparation.
- No new hard prerequisite was justified in this round. Mobile keeps its three beginner hard checks. The Dart and Flutter learning sequence stays optional. The Software Developer Python and alternative-language checks still pass. The AI Engineer additional ESCO steps remain separate from the core path where a defensible instructional dependency is unavailable.

### Study Now evaluation

The three-track panel contains 27 machine-authored scenarios with graded preferred and acceptable judgments and explicit inappropriate examples. Each split contains nine scenarios, one per career and stage. Maximum cross-split Jaccard similarity for canonical evidence sets was `0.7333`. The fixture SHA-256 is `80c2cf9225c08cd2b6f32768ad3d26fa43b141f0f99bcd8a2b71819cf2410732`. Coverage and safety are measured separately with the 90-profile engineering sweep.

| Study Now policy | Development graded nDCG@5 | Validation graded nDCG@5 | Frozen graded nDCG@5 | Frozen Precision@5 |
| --- | ---: | ---: | ---: | ---: |
| Curriculum-ready | 0.5910 | 0.6543 | 0.5825 | 0.5778 |
| Competency-only | 0.6311 | 0.6980 | 0.6065 | 0.6222 |
| Current prerequisite-aware | 0.6438 | 0.7250 | 0.5488 | 0.5778 |
| Current without downstream priority | 0.5883 | 0.6788 | — | — |

The candidate pools matched. All 45 recommendations per policy were immediately feasible on the frozen panel. Each policy returned one explicitly inappropriate option. The current policy's frozen nDCG@5 was `0.4698` for AI, `0.5729` for Mobile and `0.6038` for Software. By learner stage it was `0.9653` for beginner, `0.4839` for intermediate and `0.1974` for experienced. Each subgroup contains three scenarios. The existing policy stays in service because the small panels disagree. No production ranking gain is established by this replay.

The ranking investigation distinguishes eligibility from priority. On the historical development cases, removing downstream priority increased nDCG@5 from `0.3588` to `0.3751` on identical eligible sets. On the new validation split, removing it decreased nDCG@5 from `0.7250` to `0.6788`. In a mobile career-switch case, downstream weighting elevated data structures and unit testing ahead of interface design. In a software scripting-to-testing case, it correctly promoted unit testing. No configuration was selected using frozen labels.

### Semantic retrieval and structural checks

- The pinned ONNX and tokenizer hashes matched the earlier PathGraph cache. A real five-query batch produced finite vectors of shape `(5, 384)` in `163.31 ms`. The new local index contains 726 skills and all seven mobile overlays, including React Native. The existing ESCO vectors contain all three career IDs. In one process, index construction took `1969.2 ms` and verified reload took `119.8 ms`. The cache rebuilds when catalogue labels, scope metadata or model configuration change. It uses atomic writes and falls back to memory when the destination is unavailable.
- The historical declared-skill replay remained at `135/200`, with no wrong IDs and no false accepts on 40 negatives. On the separate two-track phrase set, lexical-only resolved `156/200`, dense-only `92/200` and lexical plus MiniLM suggestions `177/200`. The lexical and combined methods each retained one wrong ID. All three returned zero false accepts on 40 negatives. Live opt-in serving emitted 12 suggestions over 240 requests with warm p95 `64.047 ms`. Dense suggestions still require confirmation. Lexical remains the default.
- The external ESCO job-text extraction benchmark reproduced aggregate F1 `0.2717` over 826 scored sentences. It compares sentence-level ESCO label agreement with an exact crosswalk across versions. It skips sentences with unmapped labels and is distinct from CV claim attribution. The CV-specific fix leaves those extraction metrics unchanged.
- The final suite passed all 587 tests. In the 90-profile replay the engine checked 1,092 hard prerequisite relationships with zero violations or blocker mismatches, zero missed essentials and zero repeated mastered skills. The wider replay covered 11,800 essential steps across 485 plans with zero violations. All 12 historical golden journeys matched at seeds 1, 7 and 42. FastAPI and Gradio live smoke passed with 14,636 skills and 96 ESCO occupations. `pip check` passed.
- In a same-process Windows probe, lexical and cached MiniLM startup took `7310.1 ms` and `9578.4 ms`. The process working set at startup was `208.6 MiB` and `469.5 MiB`. Warm API p50 was `55.5 ms` and `53.7 ms`, with p95 `101.0 ms` and `107.0 ms` across 18 requests per setting. The second startup inherited the first process's caches and both ran alongside verification jobs. These values are local observations.

Reproduce from `ai/` with the project Python environment active. The ranking output includes the evidence, immediate recommendations, full roadmaps and prerequisite decisions per case.

```powershell
$env:PYTHONPATH = 'src;.'
New-Item -ItemType Directory -Path .work -Force | Out-Null
python -m pytest -q -p no:cacheprovider tests lab/tests
python scripts/smoke_services.py
python scripts/evaluate_three_track.py
python scripts/compare_baselines.py
python -m tests.golden.check_round3 --output .work/round12-legacy.json
foreach ($seed in 1,7,42) {
    $env:PYTHONHASHSEED = "$seed"
    python -m tests.golden.two_track --write ".work/round12-$seed.json" --expected tests/golden/two_track_snapshot.json
}
python scripts/evaluate_study_ranking.py three-track-validation --policies curriculum-ready-v2 competency-v2 prerequisite-v2 prerequisite-v2:downstream
python scripts/evaluate_study_ranking.py three-track-frozen --policies curriculum-ready-v2 competency-v2 prerequisite-v2 --output .work/round12-frozen.json
python -m tests.golden.link_quality held-out
python -m tests.golden.link_quality two-track --compare-local --measure-serving
python scripts/evaluate_external_skills.py references/archives/Skill-Extraction-benchmark-main.zip test --output .work/round12-external.json
```

## Round 11 three-track release

Base `8d7e388` on `integrate/codex-ai`. The active catalogue now uses three native ESCO v1.2.1 occupation IDs. Full-Stack remains available to historical replays. Saved Full-Stack targets get an explicit retirement response on both planning APIs and the compatibility routes.

The raw-data rebuild produced byte-identical occupations, skills, occupation–skill links and skill associations. It reproduced the same 2,017 skill hierarchy relations, with differences in the serialized file.

| Active track | Essential / optional ESCO links | Beginner steps before → after | Beginner hard checks before → after |
| --- | ---: | ---: | ---: |
| AI Engineer | 31 / 58 | 68 → 68 | 25 → 25 |
| Mobile Application Developer | 18 / 70 | 21 → 37 | 2 → 3 |
| Software Developer | 24 / 84 | 47 → 47 | 9 → 9 |

- Mobile began with HTML, CSS, computer programming, JavaScript and debugging. It now starts with computer programming, variables, control flow, functions and data structures. The mobile core includes lifecycle, state, navigation, persistence and release. The optional Flutter sequence introduces Dart first and respects existing Dart proficiency. The mobile resource catalogue serves three verified official guides.
- Reverted the proposed Software Developer prerequisite-policy change after the legacy golden check detected the loss of its first-language alternatives. The original Python default, alternate language behavior and prerequisite count were restored.
- Machine-authored diagnostics exercised 30 profiles per career and checked 740 AI Engineer, 89 Mobile and 263 Software prerequisite edges. Each track had zero violations, blocker mismatches, omitted essential competencies and repeated mastered skills. Study Now changed for 4, 2 and 4 of the six experienced profiles respectively. Warm in-process p95 was 36.89, 27.21 and 29.44 ms respectively. The same run measured a 7.98 s startup while other checks were active.
- The historical comparator replayed 485 cases, including archived Full-Stack. It scheduled 11,800 of 11,800 evaluated essential steps and found zero violations or blocker mismatches across 965 hard-edge checks. The 12 historical journeys matched their frozen snapshot at hash seeds 1, 7 and 42. SHA-256 `9d4c32725a08dde8dd0588df4aaee7253ac48cc86bad85a992d6a387127a375b`.
- The frozen lexical replay got 135 of 200 positive links correct with zero wrong IDs and zero false accepts among 40 negatives. The revised negation handling also passed the three profile checks for implementation, state management and testing claims. Live MiniLM could not be exercised. The local vector files contained all three occupation IDs and no vectors for the new mobile overlay concepts.
- On the historical development panel, Study Now nDCG@5 was `0.1948` for ready curriculum order, `0.3791` for `competency-v2` and `0.3588` for the existing `prerequisite-v2`. On the unchanged frozen holdout, the corresponding values were `0.1994`, `0.4650` and `0.4391`. All compared policies used the same eligible sets. Serving retains its existing ranking policy. The three-track diagnostic profiles have no independent relevance labels.
- All 579 Python and Gradio tests passed. Real localhost FastAPI served matching curriculum responses through both APIs for all featured careers. Gradio started with the production workspaces and handlers. The runtime loaded 14,635 skills and 96 ESCO occupations. `pip check` passed.

Reproduce from `ai/` with the project Python environment active.

```powershell
$env:PYTHONPATH = 'src;.'
python -m pytest -q -p no:cacheprovider tests lab/tests
python scripts/smoke_services.py
python scripts/evaluate_three_track.py
python scripts/compare_baselines.py
python -m tests.golden.check_round3 --output .work/round11-legacy.json
foreach ($seed in 1,7,42) {
    $env:PYTHONHASHSEED = "$seed"
    python -m tests.golden.two_track --write ".work/round11-$seed.json" --expected tests/golden/two_track_snapshot.json
}
python -m tests.golden.link_quality held-out
python scripts/evaluate_study_ranking.py development --policies competency-v2 prerequisite-v2 curriculum-ready-v2
python scripts/evaluate_study_ranking.py holdout --policies competency-v2 prerequisite-v2 curriculum-ready-v2
```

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
