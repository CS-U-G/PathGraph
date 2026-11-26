# Evaluation and reproducibility

[Research index](../INDEX.md) | [Implementation map](../IMPLEMENTATION_MAP.md) | [Research gaps](../RESEARCH_GAPS.md)

These are selective reading notes, not reproductions. Requirements below are engineering prerequisites inferred from the described method. Findings are attributed to the paper; PathGraph adaptations are proposals unless the implementation map states otherwise. Source locations use printed section/table labels; the PDF is authoritative for equations and settings.

<a id="dacrema2019progress"></a>
## Recommendation-Reproducibility-arXiv-v3 (2019)

**Source:** [Are We Really Making Much Progress? A Worrying Analysis of Recent Neural Recommendation Approaches](../papers/evaluation-and-reproducibility/2019-RecSys-Recommendation-Reproducibility-arXiv-v3.pdf); Maurizio Ferrari Dacrema and Paolo Cremonesi and Dietmar Jannach. [Publication/version](https://arxiv.org/abs/1907.06902v3). Cite `dacrema2019progress`.

**Problem, method and implementation requirements:** Reproduce neural top-n recommenders, tune conventional baselines, and compare under consistent data processing and evaluation. Requires original splits, search spaces, stopping criteria and ranking metrics.

**Data and evaluation:** Eighteen algorithm proposals examined; seven reproduced with reasonable effort.

**Reported findings:** Abstract: six of the seven reproduced methods can often be beaten by simpler approaches; the remaining method does not consistently beat a tuned linear ranker.

**Limits and PathGraph applicability:** Scope is the evaluated historical algorithms, not a claim that all neural methods fail. PathGraph adaptation: preserve tuned lexical, graph and deterministic baselines with reproducible evaluation.

**Read next:** Abstract; experimental comparison and discussion sections. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.

<a id="thakur2021beir"></a>
## BEIR-arXiv-v4 (2021)

**Source:** [BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models](../papers/evaluation-and-reproducibility/2021-NeurIPS-BEIR-arXiv-v4.pdf); Nandan Thakur and Nils Reimers and Andreas Rücklé and Abhishek Srivastava and Iryna Gurevych. [Publication/version](https://arxiv.org/abs/2104.08663v4). Cite `thakur2021beir`.

**Problem, method and implementation requirements:** Evaluate lexical, sparse, dense, late-interaction and reranking models across heterogeneous retrieval tasks without task-specific tuning. Requires pinned corpus/query IDs, relevance judgments and comparable evaluation configurations.

**Data and evaluation:** Eighteen public retrieval datasets across multiple domains; zero-shot retrieval metrics including nDCG@10.

**Reported findings:** BM25 is robust; reranking and late interaction often perform best on average at higher compute cost; dense retrieval does not uniformly generalize.

**Limits and PathGraph applicability:** Document relevance differs from skill readiness. PathGraph adaptation: add domain-shift and latency checks to lexical/semantic ablations.

**Read next:** Sections 3-5; benchmark and results tables. **Code/data pointer reported by source:** [https://github.com/UKPLab/beir](https://github.com/UKPLab/beir); availability, license and reproducibility not independently audited.

<a id="afreen2025education"></a>
## Explainable-Education-Recommendation (2025)

**Source:** [Can Path-Based Explainable Recommendation Methods based on Knowledge Graphs Generalize for Personalized Education?](../papers/evaluation-and-reproducibility/2025-UMAP-Explainable-Education-Recommendation.pdf); Neda Afreen and Giacomo Balloccu and Ludovico Boratto and Gianni Fenu and Francesca Maridina Malloci and Mirko Marras and Andrea Giovanni Martis. [Publication/version](https://doi.org/10.1145/3699682.3728323). Cite `afreen2025education`.

**Problem, method and implementation requirements:** Construct comparable educational KGs and evaluate RL (PGPR), neuro-symbolic (CAFE), and generative (PLM/PEARLM) reasoning with shared processing. Requires user-course interactions, typed graph schema and explanation-path validation.

**Data and evaluation:** COCO, MOOPer and MOOCube; utility, beyond-utility and explanation metrics.

**Reported findings:** Generative models show strong utility, coverage and explanation diversity; performance depends on dataset density and metric, so there is no universal winner.

**Limits and PathGraph applicability:** This paper evaluates PEARLM among other models; it is not the original PEARLM proposal. PathGraph adaptation: assess explanation fidelity and coverage alongside ranking quality.

**Read next:** Sections 2-3; Tables 1-2 and beyond-utility/explanation results. **Code/data pointer reported by source:** [https://bit.ly/kg-reasoning-for-pers-course-recsys](https://bit.ly/kg-reasoning-for-pers-course-recsys); availability, license and reproducibility not independently audited.
