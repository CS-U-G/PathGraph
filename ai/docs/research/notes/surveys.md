# Surveys

[Research index](../INDEX.md) | [Implementation map](../IMPLEMENTATION_MAP.md) | [Research gaps](../RESEARCH_GAPS.md)

These are selective reading notes, not reproductions. Requirements below are engineering prerequisites inferred from the described method. Findings are attributed to the paper; PathGraph adaptations are proposals unless the implementation map states otherwise. Source locations use printed section/table labels; the PDF is authoritative for equations and settings.

<a id="qu2024survey"></a>
## Educational-Knowledge-Graphs-Survey (2024)

**Source:** [A Survey of Knowledge Graph Approaches and Applications in Education](../papers/surveys/2024-Electronics-Educational-Knowledge-Graphs-Survey.pdf); Kechen Qu and Kam Cheong Li and Billy T. M. Wong and Manfred M. F. Wu and Mengjin Liu. [Publication/version](https://doi.org/10.3390/electronics13132537). Cite `qu2024survey`.

**Problem, method and implementation requirements:** Review educational KG construction and application patterns; use the synthesis to identify candidate methods rather than copying one unified algorithm.

**Data and evaluation:** Review of 48 publications from 2011-2023 selected from Web of Science, Scopus and ProQuest.

**Reported findings:** The review reports increasing publication activity and categorizes educational applications; it does not establish a PathGraph model improvement.

**Limits and PathGraph applicability:** Selection period and databases limit coverage. PathGraph adaptation: use Table 1 to locate primary evidence and avoid citing survey summaries as independent experiments.

**Read next:** Abstract; review methodology; Table 1; discussion. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.

<a id="li2026survey"></a>
## KG-Learning-Path-Recommendation-Survey (2026)

**Source:** [Personalized Learning Path Recommendation Based on Knowledge Graphs: A Survey](../papers/surveys/2026-Electronics-KG-Learning-Path-Recommendation-Survey.pdf); Aili Li and Yong Li and Xiyu Gao. [Publication/version](https://doi.org/10.3390/electronics15010238). Cite `li2026survey`.

**Problem, method and implementation requirements:** Organize KG-based learning-path recommendation by pipeline stage and algorithm family; compare rule-driven, data-driven and hybrid approaches. No single trainable model is specified by the review.

**Data and evaluation:** Survey discussion of public educational datasets and their suitable scenarios, including MOOPer and MOOCCube.

**Reported findings:** Provides an algorithm/dataset taxonomy and identifies personalization, explainability and evaluation challenges; no pooled performance gain is inferred.

**Limits and PathGraph applicability:** Survey comparisons use heterogeneous protocols. PathGraph adaptation: consult primary papers before choosing a method or accepting numerical claims.

**Read next:** Sections 3-6; algorithm comparison and dataset tables. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.
