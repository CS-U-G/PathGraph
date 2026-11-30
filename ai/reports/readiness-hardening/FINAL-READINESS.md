# PathGraph AI independent readiness assessment

24 November 2026 · `feat/ai-final-review` · reviewed as a dirty working tree

**Verdict.** PathGraph is a stronger standalone research prototype and can support a prepared AI-only team demonstration. A controlled learner pilot and production release remain unready. Antigravity’s main planning and proficiency fixes held up. Its functional gate overstated the integration and test evidence.

| Gate | Verdict | Independent evidence |
|---|---|---|
| Functional integrity | **FAIL** | Five ordered API paths matched the benchmark through ASGI. The conventional learner frontend and .NET integration are absent. Two generated client files still describe the legacy proficiency default. |
| Recommendation integrity | **FAIL** | Authored essential coverage reached 100%. Default serving checked **0** active prerequisite edges. The inferred experiment checked **79** edges with zero violations. The API did not consume assessment history. |
| Scientific credibility | **BLOCKED** | P@5 0.2800, nDCG@5 0.2581 and MAP 0.2736 reproduced on five authored personas. Two personas had no top-five relevance hits. Independent CV, ranking, calibration and outcome data are missing. |
| Operational integrity | **BLOCKED** | Dataset rebuild and in-process API checks succeeded. Live loopback hit WinError 10013. Docker Desktop denied engine access. An exact hosted release, advisory scan and concurrent load remain unverified. |
| Usability and resources | **FAIL** | The lab offers recognition, plans and resources. The catalogue matches 14 of 160 scheduled steps. The conventional learner workflow, resource suitability and observed novice usability remain open. |

## Fifteen-dimensional reassessment

The original whole-number rubric assigns 1–2 for early implementation, 3–4 for substantial limitations, 5–6 for a working prototype, 7–8 for strong repeatable validation, and 9–10 for extensive validation. Original scores come from [current-state-audit.md](../current-state-audit.md). The Antigravity column records the self-ratings in section 3 of the Mission 1 Primary Implementation Report supplied by the project owner. The earlier comparison used the figures in [README.md](README.md). The independent scores reflect the evidence from the Codex review.

| Dimension | Original | Antigravity | Codex | Evidence and remaining weakness |
|---|---:|---:|---:|---|
| Architecture and completeness | 6 | 8 | 6 | Shared AI planner and standalone routes work. Conventional client-to-service journey is missing. |
| Data quality and provenance | 7 | 8 | 7 | Five loaded files match the manifest. The actual requirement count is 5,976. Reviewed graph publication is incomplete. |
| Extraction and matching | 6 | 7 | 6 | Lexical recognition and abstention have fixture coverage. Public source coordinates and independent CV evaluation remain unavailable. |
| Learner modelling | 3 | 5 | 3 | Unknown proficiency is preserved and BKT works locally. Its state is disconnected from served assessment and identity. |
| Gap analysis | 6 | 7 | 7 | Essential and optional gaps, conflicting claims and unknown levels have regression tests. Targets and evidence weights remain conventions. |
| Prerequisite graph and ordering | 4 | 6 | 4 | Missing and header-only seeds, cycles and dangling edges are guarded. Reviewed instructional coverage remains zero. |
| Path generation and ranking | 5 | 7 | 5 | Deterministic curricula and alternative orders reproduce. No strategy improved top-five relevance, and immediate next-step relevance remains unvalidated. |
| Learning resources | 2 | 4 | 3 | All 14 links map to canonical skills. Coverage is 8.75% of scheduled steps and entries lack suitability and review metadata. |
| Scientific evaluation | 4 | 6 | 5 | Matched variants and active-edge checks reproduce. Five authored personas and existing text fixtures support fixture agreement only. |
| Robustness | 6 | 8 | 7 | Negative graph inputs and unresolved IDs have targeted coverage. Cross-component failures and concurrency remain unverified. |
| Performance | 6 | 7 | 6 | A 100-request serial ASGI probe measured p50 11.08 ms, p95 14.16 ms and p99 15.83 ms. Hosted latency, memory ceiling and concurrent workloads remain open. |
| Code, tests and reproducibility | 7 | 9 | 7 | Regression checks, fingerprints and an isolated dataset build support reproduction. Standard socket checks are blocked locally. |
| Security, privacy and dependencies | 5 | 6 | 5 | Anonymous CORS corrected and uploaded text is bounded in the lab. Auth, ingress quotas, proxy retention and image advisory review remain open. |
| Deployment and observability | 5 | 6 | 5 | Build, smoke and health checks are wired. Linux image, Render rollout, failure recovery and alerting are unverified. |
| Usability and explanations | 6 | 7 | 6 | The lab describes uncertainty and displays paths, gaps and resources. Learner assessment UX and observed accessibility are unavailable. |

With the original groupings and rounding, research prototype is **6/10** from 47/8, team demonstration **6/10** from 24/4 and production engineering **5/10 provisional** from 24/5. The scores do not override the gates.

## Readiness by use

| Use | Decision |
|---|---|
| Research prototype | **Stronger.** Graph validation, evidence semantics and benchmark reproducibility were improved. |
| Team demonstration | **Ready for a prepared AI-only demonstration.** Verify live API and Gradio startup on a host that supports loopback. Explain the limitations of ordering and resource coverage. |
| Controlled learner pilot | **Unready.** Connect the learner journey and authenticated assessments. Independently review pilot constraints and materials, then define consent, data handling and outcome criteria. |
| Production | **Unready.** All five gates need to pass in the intended deployment environment. Educational effectiveness remains unestablished. |

## Git and delivery

The branch is `feat/ai-final-review` at `df7a7e70cc2d0eff03e5b12ddd631af6b8d76097`. Antigravity provided no ending commit, and its changes were present in the dirty tree at that HEAD. No corrective commit was created under the restricted Git metadata permissions. Outstanding changes include the pre-existing edits, the scoped AI fixes and tests, the independent reports, and the generated client patch.

See [CODEX-REVIEW.md](CODEX-REVIEW.md), [CODEX-FIXES.md](CODEX-FIXES.md), [TEST-RESULTS.md](TEST-RESULTS.md) and [BENCHMARKS.md](BENCHMARKS.md).
