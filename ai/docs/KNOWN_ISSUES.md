# PathGraph AI known issues

| Severity | Issue | Status |
| --- | --- | --- |
| Blocker | PR #7 merge and remote checks are pending. | The local merge head is `ac46029`. Working files are resolved, with the original branch unchanged at `6d3c81c`. Git index writes were denied. The owner must stage the resolutions and push the merge commit. |
| High | SonarCloud rerun and issue review are pending. | The handoff patch restricts curl downloads and redirects to HTTPS for `githubactions:S6506` and replaces the duplicate frontend types with shared re-exports. Outside-AI writes were denied. GitHub Actions, SonarCloud, and the Docker smoke result remain unverified. |
| Medium | Two Sonar findings need project-side review. | `json:S6418` points to `sha256.tokenizer`, a public file-integrity digest checked with `hashlib.file_digest` before loading MiniLM. `python:S5332` points to two canonical ESCO strings read from the published occupation data and used as graph keys. Sonar's individual issue status was inaccessible. Use False positive for a mistaken code issue or Safe when reviewing the corresponding Security Hotspot. |
| Medium | OpenTelemetry API CVE-2026-126360 remains unverified at runtime. | Requirements pin the patched 1.45.2. The environment still has 1.45.1 because PyPI and wheel downloads failed. The full suite needs a rerun on the patched version. |
| Low | Imported historical reports contain existing whitespace diagnostics. | The engineering diff passes `git diff --check` with the archived report tree omitted. |
| High | The featured plans have zero verified catalogue rows in this checkout. | Offline resource candidates and the promotion command are present. The MDN shell probe returned DNS exit 6. |
| High | Relevance and learning outcomes are unmeasured on independent learners. | Current golden journeys and linking phrases are authored evidence. The deduplicated readable sheet has blank reviewer verdicts. |
| Medium | The new phrase set contains one wrong canonical assignment. | The lexical and opt-in dense suggestion variants had the same wrong-ID count. Dense suggestions require confirmation. |
| Medium | The featured hard edges currently rest on machine-authored evidence. | The R6B network probe failed, so the citation table records no verified external support. |
| Medium | Some curriculum steps have limited prerequisite coverage. | AI Engineer has 20 uncovered steps in the additional ESCO stage. All 40 AI core steps and all 34 Full-Stack beginner steps have an edge or foundation flag. |
| Medium | The dense experiment measures warm, single-claim requests. | Batch latency and cold startup are outside that measurement. The model is optional and its local binaries are excluded from Git. |
| Medium | The real-text harness has no plain-text excerpts in this checkout. | The existing JSON fixtures remain available for golden CV journeys. |
