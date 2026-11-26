# Competency extraction

[Research index](../INDEX.md) | [Implementation map](../IMPLEMENTATION_MAP.md) | [Research gaps](../RESEARCH_GAPS.md)

These are selective reading notes, not reproductions. Requirements below are engineering prerequisites inferred from the described method. Findings are attributed to the paper; PathGraph adaptations are proposals unless the implementation map states otherwise. Source locations use printed section/table labels; the PDF is authoritative for equations and settings.

<a id="zhang2022skillspan"></a>
## SkillSpan (2022)

**Source:** [SkillSpan: Hard and Soft Skill Extraction from English Job Postings](../papers/competency-extraction/2022-NAACL-SkillSpan.pdf); Mike Zhang and Kristian Nørgaard Jensen and Sif Dam Sonniks and Barbara Plank. [Publication/version](https://aclanthology.org/2022.naacl-main.366/). Cite `zhang2022skillspan`.

**Problem, method and implementation requirements:** Treat extraction as BIO token labeling for skill and knowledge spans; compare BERT, SpanBERT and domain-adapted JobBERT/JobSpanBERT with single- and multi-task training. Requires span annotation conventions, token-to-character alignment and a job-domain corpus.

**Data and evaluation:** 14.5K sentences and over 12.5K annotated spans from BIG, HOUSE and TECH sources; strict span F1 and variability across runs.

**Reported findings:** Domain-adapted models outperform non-adapted counterparts; single-task models outperform the tested multi-task alternatives; source-specific scores appear in Appendix E.

**Limits and PathGraph applicability:** A detected skill mention is not a normalized ESCO ID or proof of user competence. PathGraph adaptation: benchmark mention boundaries separately from linking and assertion validation.

**Read next:** Sections 4-6, 8; Figure 3; Appendix E. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.

<a id="zhang2024linking"></a>
## ESCO-Entity-Linking (2024)

**Source:** [Entity Linking in the Job Market Domain](../papers/competency-extraction/2024-EACL-Findings-ESCO-Entity-Linking.pdf); Mike Zhang and Rob van der Goot and Barbara Plank. [Publication/version](https://aclanthology.org/2024.findings-eacl.28/). Cite `zhang2024linking`.

**Problem, method and implementation requirements:** Link contextual skill spans to ESCO using a BLINK bi-encoder or GENRE autoregressive linker; train on synthetic mention-skill pairs and evaluate on human annotations. Requires an ESCO snapshot, contexts, negative candidates and unknown-entity handling.

**Data and evaluation:** Human-annotated skill-linking benchmark; strict linking and loose accuracy@k, with UNK analysis.

**Reported findings:** BLINK performs better on strict linking; GENRE performs better on loose accuracy@k (Table 2).

**Limits and PathGraph applicability:** Near-equivalent taxonomy entries create ambiguity; implicit mentions and unknown skills need separate handling. PathGraph adaptation: preserve abstention and confidence; do not transfer a semantic match directly into mastery.

**Read next:** Sections 2-4; Tables 1-4. **Code/data pointer reported by source:** [https://github.com/mainlp/el_esco](https://github.com/mainlp/el_esco); availability, license and reproducibility not independently audited.

<a id="decorte2023xml"></a>
## Extreme-Multi-Label-Skill-Extraction-v1 (2023)

**Source:** [Extreme Multi-Label Skill Extraction Training using Large Language Models](../papers/competency-extraction/2023-arXiv-Extreme-Multi-Label-Skill-Extraction-v1.pdf); Jens-Joris Decorte and Severine Verlinden and Jeroen Van Hautte and Johannes Deleu and Chris Develder and Thomas Demeester. [Publication/version](https://arxiv.org/abs/2307.10778v1). Cite `decorte2023xml`.

**Problem, method and implementation requirements:** Generate synthetic ESCO-grounded job sentences with an LLM, augment sentence-skill pairs, and contrastively train a sentence-transformer bi-encoder. Rank skill embeddings for each sentence. Requires ESCO versioning, synthetic-data audit and held-out real text.

**Data and evaluation:** TECH, HOUSE and proprietary TECHWOLF benchmarks; MRR and R-Precision@5; starts from all-mpnet-base-v2.

**Reported findings:** The abstract reports 15-25 percentage-point gains in R-Precision@5 over literal-match distant supervision; this does not compare against every skill linker.

**Limits and PathGraph applicability:** Synthetic artifacts and proprietary test data limit transfer and reproducibility. PathGraph adaptation: establish a real annotated benchmark before training. Workshop acceptance is noted by arXiv; this file remains catalogued as the stored preprint.

**Read next:** Sections 2-4; Table 1; Appendix C. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.
