# PathGraph Phase 2 foundations

**Technical freeze complete. Independent acceptance pending.** The current default ranker and serving graph remain in use. The package freezes a study-now protocol, two blinded calibration packets, an overlap-filtered external evaluation view and an occupational prerequisite candidate ledger. No human judgments or adjudications were received for either foundation. No locked test cases have been collected.

## Baseline verification

The Windows repository was on `feat/ai-final-review` at `df7a7e70cc2d0eff03e5b12ddd631af6b8d76097`. The Phase 1 audit was discovered through the canonical handoff and verified against the working tree. Its 361 recorded file hashes matched before Phase 2. Both the current curriculum and FastAPI study-now replays reproduced **P@5 0.28** and **nDCG@5 0.2581**. The current ready-now replay again had **two zero-hit cases out of five**. An HTTP sweep again covered **2,226/2,226** essential gaps in **96** occupations, with hard-edge checks in only **five** plans. The repeat count probe reproduced **HTTP 200 for 51 valid claims with max 50**. [Phase 1 baseline](../../phase-1-baseline/run-20261126-windows/BASELINE_REPORT.md) · [Ready-now replay](baseline-ready-now.json) · [HTTP sweep](baseline-probe.json) · [Request defect](API_LIMIT_DEFECT.md)

Those ranking estimates use the exposed authored personas. The prior synthetic development and occupation replays remain exposed. The independent job-text labels have separate provenance, but both partitions were evaluated historically and nine exact sentences were shared. The new filtered view removes overlap while preserving prior exposure disclosures. [Overlap audit](OVERLAP_AUDIT.md)

## Delivered foundations

| Foundation | Frozen evidence | Outstanding |
| --- | --- | --- |
| Study-now judgments | Study-now rubric, prospective sampling proposal and grouped split/access plan. Two independently shuffled packet variants describe the same 24 synthetic cases and 336 options per reviewer, with blank rating forms and an adjudication template. [Specification](BENCHMARK_SPEC.md) · [Acceptance](ACCEPTANCE.md) | Recruit qualified independent reviewers and consented cases. Establish a restricted locked partition, record raw and adjudicated decisions and freeze qualified labels before scoring. |
| Occupational prerequisites | Six new source-reviewed candidate pairs and three source corroborations, with canonical ESCO mappings, excerpt locations, dates and scope. Graph check found no duplicate proposed pairs, reverse conflicts or cycles with the proposed hard directions in memory. [Pilot](PREREQUISITE_PILOT.md) | Independent reviewers must decide each pair. Two mappings are provisionally uncertain, two target skills are outside the named occupation requirements, and course-specific hard scope needs explicit representation before any admission. |
| External deduplication | Nine TECH sentence groups quarantined on both sides. Original annotation rows **3,167**, retained rows **2,967**. Source archive and original labels preserved. [View](overlap-view.json) | Prior exposure remains. Confirmatory evaluation needs a genuinely fresh evaluation population. |

## Verification

The existing graph and source-backed curriculum suites passed **21 tests**. Delivery validation checks source-row accounting and normalized group disjointness, exact packet regeneration and reviewer field blinding, canonical graph integrity, Markdown links and all frozen content hashes. The repository input comparison excludes the intentionally appended canonical handoff and new audit directory. [Tests](graph-tests.log) · [Artifact verification](validation.json) · [Repository verification](repository-after.json) · [Freeze manifest](manifest.json)

Algorithm improvement should begin only after the independently judged development foundation and the locked test boundary are in place. The current work can proceed to reviewer calibration and pilot adjudication. [Handoff](HANDOFF.md)

