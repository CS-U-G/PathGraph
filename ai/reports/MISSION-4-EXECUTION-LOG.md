# Mission 4 execution journal

## 25 November 2026

- Starting HEAD df7a7e7 on feat/ai-final-review. The checkout contained extensive existing AI, contract, and unrelated changes. Work is confined to ai/.
- Reproduced the unchanged five-persona FastAPI study-now benchmark. Serving P@5 0.2800 and nDCG@5 0.2581. The strongest previous experiment reproduced 0.3200 and 0.3434. There were 0 active strict-edge checks and 145/145 essential gaps covered. Raw results are in mission-4-baseline.json.
- Baseline default pytest completed with 460 passes. The default pytest discovery omits lab/tests. A separate complete run will name all suites.
- Read the current-state audit, Mission 2 and 3 findings, and surveyed the previous engineering, research, validation, and architecture reports. FastAPI uses lexical resolution and Gradio supports evidence and assessment overrides. Both use PathEngine.for_serving. Pareto alternatives and semantic diagnostics are experimental.
- Preregistered approach. Keep the five original personas as regression cases. Freeze a 60-case synthetic panel before experimenting. Partition by entire occupation and keep provisional judgments separate from structural expectations. Use the legacy serving and alphabetical policies, a gap-only policy, and a semantic-only comparator where compatible assets exist. Compare candidates on development cases, then report the selected candidate once on the occupation holdout. Retain the existing default ranking policy in the absence of the independent blinded promotion evidence defined in Mission 3.
- Treat publisher evidence as scoped to its named curriculum. Keep plausible but insufficiently supported edges advisory. Record provenance, graph hashes and active edge counts.

- Frozen synthetic panel SHA-256 27fe62514584a7e422457a08f5ca0f333659e4461208dbe066e3120beecc64e5. Development contains 36 cases across six occupations. The holdout contains 24 cases across four occupations. Synthetic relevance remains provisional.
- The earlier 496-test named-suite run passed. Native FastAPI and Gradio smoke checks also passed. Docker CLI is present but the Linux Engine named pipe is missing.
- Graph release 1.1.0 packages one strict MDN HTML-to-CSS relation and three source-backed advisory relations. The original seed remains in place, with inferred edges out of the default mode. ESCO associations do not participate in prerequisite checks.
- Development iteration. The initial progression candidate scored 0.4222 P@5 and 0.6033 nDCG@5. Removing the raw-gap term improved both metrics to 0.4500 and 0.6432. Doubling the original raw-gap coefficient reduced them to 0.3889 and 0.5645. Kept the diversity penalty because it reduced measured adjacent-list lexical overlap without reducing P@5 or nDCG@5 on development. The candidate uses the same serving entry points as the default through an explicit policy setting.
- Frozen progression-v1 with raw-gap weight 0.0 before running the holdout. Development targets and external promotion gates remain as stated. The production default remains serving-v1.

## Final verification and decision

- Held-out evaluation completed once with the frozen policy. P@5 rose from 0.1333 to 0.4083 and nDCG@5 rose from 0.3363 to 0.5657. The paired 95% interval for the gain was [-0.006, 0.530]. Data Scientist accounted for both remaining zero-hit holdout cases. The five-persona regression still has a zero-hit Cloud DevOps result. The gap-only baseline won that small regression panel and lost materially on the synthetic partitions. No policy was promoted.
- Graph-on development checked four occurrences of one strict edge with zero violations. Graph-off control checked none. The previous inferred graph checked 91 edges without a violation in the five-persona stress run. All 96 default cold-start role plans retained essential requirements.
- Final named-suite run passed all 504 tests in 62.14 seconds. Both serving modes passed native FastAPI and Gradio smoke. Dependency checks passed. The Docker build failed at the Buildx lock. A direct engine retry failed because the Linux engine pipe does not exist locally. Image and hosted behavior remain unverified.
- Sceptical review checked benchmark-label reuse, topology coverage, optional-versus-mandatory source mappings, cross-interface policy parity and benchmark gate behavior. Canonically sorted eligible IDs before shuffling blinded review packets and added regression coverage for the explicit path endpoint and 96 cold starts. Independent relevance judgments and pilot data remain outstanding.
- Regression latency probe after the suite, 60 samples per policy. Serving p50/p95 12.9707/19.6037 ms. Candidate p50/p95 14.8485/24.2158 ms. These are ASGI measurements on the local host.
- Final graph seed SHA-256 804c81e496cc859c186c869dcede3cce6a16d638f6f3ac2329810da45662bf91. Holdout result SHA-256 6ff9827f88e82aee1c8bac7254e87a70d1cbe6e8774775e0713550ca072244cd.
- Deliverable checked at reports/CODEX-MISSION-4-FINAL-REPORT.md. Local demonstration ready. Controlled pilot and production readiness remain open. Overall score 6/10.
