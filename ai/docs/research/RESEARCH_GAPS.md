# Research gaps and experiment priorities

[Research index](INDEX.md) | [Implementation targets](IMPLEMENTATION_MAP.md)

These are proposed engineering investigations inferred from the inspected papers and source on 2026-11-26. They are not measured defects or guaranteed model improvements. No current benchmark score is inferred from a paper or a historical report.

| Priority | Open question | Evidence required and bounded next step | Read first |
|---|---|---|---|
| 1 | Do benchmark labels represent real career-oriented learning needs independently of the implementation? | Audit existing label provenance without editing ground truth. Add a separately versioned expert-labeled set across occupations, learner levels, ambiguous skills and infeasible goals. Freeze holdout cases before model selection. Report ranking metrics with intervals and separate safety/coverage results. | [Reproducibility and BEIR](notes/evaluation-and-reproducibility.md) |
| 1 | Can prerequisites be transferred from educational concepts to ESCO occupational skills? | Annotate directed prerequisite pairs with supporting material and distinguish hard prerequisites, advisory relations and similarity. Evaluate candidate precision and graph cycles; include unseen-concept and cross-domain splits. Do not promote generated edges directly to curated ground truth. | [CPRL, unseen concepts, LECDPR](notes/prerequisite-reasoning.md) |
| 1 | Are mention detection, entity linking and evidence of user competence being evaluated separately? | Use real annotated text with exact spans, canonical IDs, negation, historical/aspirational mentions and unknown skills. Score each stage and false mastery assertions. Keep synthetic data out of the real-text holdout. | [SkillSpan and ESCO linking](notes/competency-extraction.md) |
| 2 | Does weighted fusion improve relevance without harming readiness or minority domains? | Compare lexical-only, dense-only and weighted RRF on the same eligible candidates. Record offset, tie policy, missing-signal behavior, occupation slices and latency. Compare to existing deterministic policy; tune only on development data. | [RRF](notes/ranking-and-retrieval.md#cormack2009rrf) |
| 2 | Does simulated learning gain predict benefit for actual users? | First evaluate the learner simulator on independent temporal/student splits and calibrate probabilities. Compare simple planning baselines; later use a consented prospective study before claiming causal learning gains. | [DKT](notes/learner-modelling.md), [CSEAL/SRC/LIGHT/KnowLP](notes/learning-path-recommendation.md) |
| 2 | Do recommended resources teach the intended skill at the required depth? | Build expert judgments for resource-skill coverage, level, freshness and accessibility; measure coverage and explanation fidelity separately from occupation ranking. | [CareerCoach and career-motivated graph](notes/career-and-resource-matching.md) |
| 3 | Is a learned ranker justified by available labels? | Gather query-grouped graded relevance with independent occupation/learner holdout. Compare LambdaMART against tuned deterministic and fusion baselines before adopting training infrastructure. | [LambdaMART overview](notes/ranking-and-retrieval.md#burges2010lambdamart) |
| 3 | Do explanation paths convey faithful and useful reasons? | Verify graph edges and provenance mechanically; use blinded human judgments for usefulness and counterfactual tests for faithfulness. Explanation diversity alone is insufficient. | [Educational KG comparison](notes/evaluation-and-reproducibility.md#afreen2025education) |

## Collection and reproducibility gaps

- Both CSEAL editions remain; matching title/authors/DOI identifies the work, but different SHA-256 values do not prove textual equivalence. Cite the published edition by default and compare sections before relying on edition-specific details.
- The collection includes a paper evaluating PEARLM, not the original PEARLM proposal. It does not establish that PathGraph implements PEARLM.
- DKT is the stored 2015 arXiv v1. Do not silently attribute later-version results to it. Other stored preprints also retain version suffixes.
- Author code pointers are recorded only when supported by the source. Links, software licenses, dependencies and runnable reproduction need their own audit; missing implementation URLs are explicit in the notes.
- PDFs with an explicit CC BY statement are marked in the manifest. Retaining an already-local PDF does not prove a right to redistribute it. No PDFs were committed or published by this task; review remaining terms before public sharing.
- The source snapshot contains uncommitted work. Recheck the implementation map after code changes; record commit and dataset versions with any future experiment results.
