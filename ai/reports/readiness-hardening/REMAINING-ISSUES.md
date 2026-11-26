# Remaining Issues and Technical Debt Log

**Date:** 2026-11-24  
**Project:** PathGraph AI  

---

## 1. High-Priority Issues

### Issue 1: Zero Reviewed Strict Instructional Prerequisite Edges in Default Graph
- **Current State:** The default serving graph loads with 0 strict prerequisite edges because `knowledge/seeds/prerequisites.csv` contains candidate edges labeled `provenance: inferred` without formal `reviewer` sign-off.
- **Consequence:** The topological sequencing engine operates primarily on requirement priority and versatility without strict curriculum blocking constraints.
- **Recommended Action:** Execute an expert review pilot on computing clusters (e.g., Software Development, Data Science) to annotate and promote valid instructional prerequisites with verified reviewer attribution.

### Issue 2: Resource Catalog Coverage Gap
- **Current State:** The resource catalog contains 14 curated resources. 146 of 160 scheduled curriculum steps across the 5 benchmark personas have no mapped resource URL.
- **Consequence:** Learners cannot transition directly from recommended milestones to validated instructional material.
- **Recommended Action:** Partner with open-access educational content providers (e.g., Open edX, Mozilla Developer Network, documentation repositories) to curate certified learning pathways for the top 50 recurring ESCO computing skills.

---

## 2. Medium-Priority Issues

### Issue 3: In-Process vs. Deployed Learner Mastery Persistence
- **Current State:** `LearnerMasteryService` and BKT Bayesian updates exist and are fully tested in `src/pathgraph_ai/learner/`, but the primary `/v1/recommendations` endpoint is stateless and receives only one-shot `LearnerProfile` payloads without connecting to persistent Supabase/PostgreSQL learner state.
- **Consequence:** Recommendation adjustments driven by validated assessment events require caller-managed state orchestration.
- **Recommended Action:** Connect backend assessment event webhooks to update persistent learner mastery states prior to calling the AI recommendation engine.

### Issue 4: Transversal Skill Prioritization in Technical Curricula
- **Current State:** Skills with high cross-domain versatility (e.g., `speak different languages`, `perform project management`) can dominate early ranks in roles like Data Scientist when essential weights and impact scores are tied.
- **Consequence:** Technical learners may receive general professional development steps ahead of specialized domain competencies.
- **Recommended Action:** Implement configurable domain-relevance weighting or cluster grouping that balances transversal competencies against role-specific technical requirements.

---

## 3. Environment & Deployment Constraints

### Issue 5: Windows Sandbox Socket Binding
- **Current State:** Windows sandbox policy restricts localhost network bindings, causing standard socket-based test clients to stall.
- **Resolution:** Workaround using in-process ASGI execution and sandboxed unit testing; unsandboxed bypass required for live port binding and external networking.

---

## Codex independent remaining issues · 24 November 2026

1. **Integrate the conventional learner journey.** Implement and verify occupation selection, recognition review, authenticated assessment events, recommendation refresh and resource display. Apply the generated TypeScript patch from a writable repository-root session. The source YAML already uses null. The two generated type copies still carry the old description.
2. **Publish reviewed prerequisite evidence.** The strict seed contains 125 inferred candidates and no named reviewer entries. Do not promote any edge without human review and its source. Report admitted edges and role-specific coverage, then test cases with nonzero active constraints.
3. **Collect external evaluation evidence.** Independent CV spans, role-specific curriculum labels and held-out assessment responses are unavailable. Record reviewer agreement and freeze evaluation inputs before tuning. Learner benefit requires an outcome study.
4. **Complete the deployed operational review.** Run Linux CI, real HTTP and Gradio smoke, container and Render checks. Update CI path filters to include standalone graph and contract changes. Confirm authentication, rate and body limits, CV retention, dependency advisories and p50/p95/p99 under agreed concurrency.
5. **Improve material coverage.** Only 14/160 scheduled steps have links. Document publisher, licence, language, difficulty, review status and verification provenance. Validate suitability in the intended learner workflow.
6. **Preserve a stable assessment transaction.** BKT and path generation run independently. Durable identity separation, evidence idempotency and concurrent updates require a repository transaction design. Do not treat caller-provided numeric estimates as authoritative assessment results.
7. **Make learner intent explicit.** The current recommendation is a complete prioritised curriculum with optional content and stepping stones. A learner-facing next-step decision and its educational utility need separate evaluation.

