# Mission 2 independent review

24 November 2026 · `feat/ai-final-review` · HEAD `df7a7e70cc2d0eff03e5b12ddd631af6b8d76097`

**Verdict.** The local Gradio assessment workflow passes after corrective changes. For Software Developer, scored answers produce session-scoped BKT estimates and refresh the existing planner. The public API keeps its existing self-report request contract. Deployment-level identity and persistence remain open.

Antigravity’s transcript was the handoff evidence. The claimed `ANTIGRAVITY-NEXT-HANDOFF.md` was absent in this checkout. A unit test total could not establish that the Gradio workbench constructed successfully or that assessment callbacks reached the planner.

## Defects corrected

| Finding | Evidence and correction |
|---|---|
| Gradio could not start | The assessment events referenced the local `reveal` function before its definition. Real Blocks construction reproduced `UnboundLocalError`. The UI now registers all plan refresh events after the rendering function is defined. |
| Submit and reset could not complete | The callbacks invoked nonexistent `get_mastery` and `reset` methods and passed unsupported `source` and `item_id` keywords. The workbench now uses the actual mastery profile and `record_evidence` interface, with item IDs as evidence identifiers. |
| Displayed questions and grading disagreed | Debugging and technical-text IDs differed between the UI and bank. The web-services question and answer choices also differed. Radios now render directly from the scoring bank. The grader validates option keys and retains each answer by item ID, including when multiple items map to one skill. [RFC 9110 §9.2.2](https://www.rfc-editor.org/rfc/rfc9110.html#section-9.2.2) |
| Duplicate and cross-role behaviour was undefined | The callback recreated a learner service and received the selected occupation without checking it. A bounded record of scored items now belongs to each Gradio session. The demo accepts each item once per attempt, permits incremental completion, and requires reset before changing a graded response. Assessment estimates apply to the supported Software Developer scenario. |
| Refresh could drop CV-derived evidence | Plan generation consumes and removes the source upload. The lab now keeps only recognised canonical CV skill IDs for later plan refreshes and treats them as unknown proficiency. A new CV replaces the IDs and the learner can clear them explicitly. |
| The learner could not see the next resource or how a refresh affected the leading step | The summary links the first step’s catalogue resource when available, reports when it is unavailable, and compares the next step with the previous plan for the same occupation. |

The main code entry points are [lab/app.py](../../lab/app.py), [lab/assessment.py](../../lab/assessment.py), [lab/pipeline.py](../../lab/pipeline.py), [learner/assessment.py](../../src/pathgraph_ai/learner/assessment.py), and [recommenders/path_engine.py](../../src/pathgraph_ai/recommenders/path_engine.py). Regression coverage exercises the real ESCO plan, duplicate submissions, isolation, reset, CV evidence retention, and Gradio wiring. [test_assessment.py](../../lab/tests/test_assessment.py) · [test_app.py](../../lab/tests/test_app.py)

## Independent verification

Commands were executed from `ai/`. The local process used a D: temporary directory and bypassed the inherited SOCKS proxy for localhost. The unchanged test runner and live smoke checks completed in this environment.

```powershell
.venv/Scripts/python.exe -B -m pytest tests/unit tests/graph tests/integration lab/tests -q --basetemp .pytest_cache/mission2-review/final -o faulthandler_timeout=35
.venv/Scripts/python.exe -B scripts/smoke_services.py
.venv/Scripts/python.exe -B run_benchmarks.py --mode serving --output-dir .pytest_cache/mission2-review/benchmarks
```

- **493 tests passed** in 40.76 seconds on the final code. The full run included Gradio construction and its assessment callback regression.
- **Live FastAPI and Gradio smoke passed.** FastAPI served health, extraction and recommendations. Gradio served its configuration, workspaces and registered handlers.
- **Native Gradio processing passed.** The review exercised Gradio’s input and output processing with two separate session states. One received all correct answers and the other all incorrect answers. Reset cleared only the chosen session. Browser interaction was outside this check.
- **The public serving benchmark reproduced its previous results.** All five personas ran with P@5 0.2800, nDCG@5 0.2581 and MAP 0.2736. Default serving still had zero active prerequisite checks.

With the default graph policy and no manual skill claims, the same Software Developer scenario produced these results from the real planner.

| History | Engineering principles mastery | Engineering principles gap | Rank of engineering principles | Next step |
|---|---:|---:|---:|---|
| No assessment | Unknown | 0.7500 | 2 | Perform scientific research |
| Five correct answers | 0.4333 | 0.3167 | 21 | Perform scientific research |
| Five incorrect answers | 0.1616 | 0.5884 | 1 | Engineering principles |

These are deterministic demo inputs, and each plan contained 27 steps. Use **Software Developer → Generate learning plan → Demo skill assessment** to reproduce the initial run. Submit `B, B, A, B, B` for the correct history, then reset and submit `A, A, B, A, A` for the incorrect history. The five questions use default BKT parameters. The evidence supports demo mechanics and plan adaptation. Educational calibration and a durable authenticated learner journey remain open.

The assessed estimates are applied only in the Gradio demo. Source edits and this review remain in the working tree.
