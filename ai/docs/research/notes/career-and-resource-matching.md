# Career and resource matching

[Research index](../INDEX.md) | [Implementation map](../IMPLEMENTATION_MAP.md) | [Research gaps](../RESEARCH_GAPS.md)

These are selective reading notes, not reproductions. Requirements below are engineering prerequisites inferred from the described method. Findings are attributed to the paper; PathGraph adaptations are proposals unless the implementation map states otherwise. Source locations use printed section/table labels; the PDF is authoritative for equations and settings.

<a id="weichselbraun2022careercoach"></a>
## CareerCoach-Reskilling-Upskilling (2022)

**Source:** [Building Knowledge Graphs and Recommender Systems for Suggesting Reskilling and Upskilling Options from the Web](../papers/career-and-resource-matching/2022-Information-CareerCoach-Reskilling-Upskilling.pdf); Albert Weichselbraun and Roger Waldvogel and Andreas Fraefel and Alexander van Schie and Philipp Kuntschik. [Publication/version](https://doi.org/10.3390/info13110510). Cite `weichselbraun2022careercoach`.

**Problem, method and implementation requirements:** Extract and link entities from education websites into a continuing-education KG; combine occupation knowledge and missing skills to rank reskilling careers and educational offerings. Requires page extraction, entity linking, skill coverage and curated occupation data.

**Data and evaluation:** CareerCoach 2022 gold standard; component precision/recall/F1; expert career rankings evaluated with P@3 and MAP@3.

**Reported findings:** The constructed graph has 73,969 nodes and 734,447 edges; authors report success for closely related target occupations and identify weaker cases (Section 4.2).

**Limits and PathGraph applicability:** Web freshness, entity linking and regional coverage affect recommendations. PathGraph adaptation: version resource provenance and evaluate course coverage separately from skill ranking.

**Read next:** Sections 3-4, 6; Tables 5-7. **Code/data pointer reported by source:** [https://github.com/fhgr/careercoach2022](https://github.com/fhgr/careercoach2022); availability, license and reproducibility not independently audited.

<a id="striebel2026career"></a>
## Career-Motivated-Explainable-Course-Recommendation (2026)

**Source:** [Recommendations for Smoothing the Transition from Education to Career: A Heterogeneous Knowledge Graph Architecture for Career-Motivated Explainable Course Recommendation](../papers/career-and-resource-matching/2026-Knowledge-Career-Motivated-Explainable-Course-Recommendation.pdf); Jacob Striebel and Rebecca Myers and Tatiana Ringenberg and Patrick C. Shih and Xiaozhong Liu. [Publication/version](https://doi.org/10.3390/knowledge6010005). Cite `striebel2026career`.

**Problem, method and implementation requirements:** Construct job-course-skill graph; weight skill-dependency chains by edge salience; simulate walks to rank courses for a target job and produce path-based explanations. Requires aligned job ads, syllabi and skill relations.

**Data and evaluation:** Human-subject evaluation with fifty participants; compare recommendation quality and explanation usability to text-based approaches.

**Reported findings:** The authors report higher quality and usability for their graph-based approach in the tested study. No effect size is invented here.

**Limits and PathGraph applicability:** Limited study population and corpus do not establish benefit for PathGraph users. PathGraph adaptation: evaluate resource explanations with humans and test whether each supporting graph chain is valid.

**Read next:** Sections 3.1-3.2, 4-5; Tables 1-2. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.
