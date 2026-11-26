# Learner modelling

[Research index](../INDEX.md) | [Implementation map](../IMPLEMENTATION_MAP.md) | [Research gaps](../RESEARCH_GAPS.md)

These are selective reading notes, not reproductions. Requirements below are engineering prerequisites inferred from the described method. Findings are attributed to the paper; PathGraph adaptations are proposals unless the implementation map states otherwise. Source locations use printed section/table labels; the PDF is authoritative for equations and settings.

<a id="piech2015dkt"></a>
## Deep-Knowledge-Tracing-v1 (2015)

**Source:** [Deep Knowledge Tracing](../papers/learner-modelling/2015-arXiv-Deep-Knowledge-Tracing-v1.pdf); Chris Piech and Jonathan Spencer and Jonathan Huang and Surya Ganguli and Mehran Sahami and Leonidas Guibas and Jascha Sohl-Dickstein. [Publication/version](https://arxiv.org/abs/1506.05908v1). Cite `piech2015dkt`.

**Problem, method and implementation requirements:** Encode each exercise-response pair x_t; an RNN/LSTM computes h_t=f(h_(t-1),x_t) and y_t=sigmoid(W h_t+b), predicting future correctness. Optimize cross entropy only at the next observed exercise. Requires time-ordered response histories, stable exercise IDs and student-level splits.

**Data and evaluation:** Simulated students, Khan Academy math and ASSISTments; AUC; real-data five-fold cross-validation.

**Reported findings:** The stored v1 reports DKT AUC 0.85 vs BKT 0.68 on Khan, and 0.86 vs BKT 0.67 on ASSISTments (Table 1). These are version-specific published results, not PathGraph measurements.

**Limits and PathGraph applicability:** Prediction of correctness is not proof of mastery or causal learning gain. PathGraph adaptation: compare against existing BKT/PFA before replacing them; no neural tracer implemented here.

**Read next:** Sections 3, 5-6; Table 1. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.
