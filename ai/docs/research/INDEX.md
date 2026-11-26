# PathGraph research knowledge base

Verified against 23 local PDFs on 2026-11-26: **22 distinct works; both CSEAL versions retained**. This collection supports engineering decisions; reorganizing it does not train a model or establish a performance improvement.

## Read selectively

Start here, open the relevant domain note, consult [implementation targets](IMPLEMENTATION_MAP.md), then read the linked PDF sections when details matter. Use [research gaps](RESEARCH_GAPS.md) to plan experiments. [Bibliography](references.bib) contains one record per retained PDF/version. [Manifest](manifest.json) records titles, authors, identifiers, original names, paths, page counts and SHA-256 checksums. [Migration and verification](MIGRATION.md) explains retention and validation.

## Find evidence by task

| Task | Note |
|---|---|
| Learning path recommendation | [learning-path-recommendation](notes/learning-path-recommendation.md) |
| Prerequisite reasoning | [prerequisite-reasoning](notes/prerequisite-reasoning.md) |
| Competency extraction | [competency-extraction](notes/competency-extraction.md) |
| Learner modelling | [learner-modelling](notes/learner-modelling.md) |
| Career and resource matching | [career-and-resource-matching](notes/career-and-resource-matching.md) |
| Ranking and retrieval | [ranking-and-retrieval](notes/ranking-and-retrieval.md) |
| Evaluation and reproducibility | [evaluation-and-reproducibility](notes/evaluation-and-reproducibility.md) |
| Surveys | [surveys](notes/surveys.md) |

## Catalogue

Venue denotes the work; version suffix denotes the stored file. DKT and XML skill extraction are conservatively labeled arXiv rather than substituting a later publisher edition.

| Citation key | Year / venue | Work and retained PDF | Domain note |
|---|---|---|---|
| `cheng2026knowlp` | 2026 / AAAI | [GraphRAG-Induced Dual Knowledge Structure Graphs for Personalized Learning Path Recommendation](papers/learning-path-recommendation/2026-AAAI-KnowLP.pdf) | [summary](notes/learning-path-recommendation.md#cheng2026knowlp) |
| `xiao2026lecdpr` | 2026 / IJCAI | [LECDPR: LLM Enhancement and Concept-Document Interactive Modeling for Prerequisite Relation Prediction](papers/prerequisite-reasoning/2026-IJCAI-LECDPR.pdf) | [summary](notes/prerequisite-reasoning.md#xiao2026lecdpr) |
| `piech2015dkt` | 2015 / arXiv | [Deep Knowledge Tracing](papers/learner-modelling/2015-arXiv-Deep-Knowledge-Tracing-v1.pdf) | [summary](notes/learner-modelling.md#piech2015dkt) |
| `cormack2009rrf` | 2009 / SIGIR | [Reciprocal Rank Fusion outperforms Condorcet and Individual Rank Learning Methods](papers/ranking-and-retrieval/2009-SIGIR-Reciprocal-Rank-Fusion.pdf) | [summary](notes/ranking-and-retrieval.md#cormack2009rrf) |
| `liu2019csealpreprint` | 2019 / KDD | [Exploiting Cognitive Structure for Adaptive Learning](papers/learning-path-recommendation/2019-KDD-CSEAL-arXiv-v1.pdf) | [summary](notes/learning-path-recommendation.md#liu2019csealpreprint) |
| `liu2019cseal` | 2019 / KDD | [Exploiting Cognitive Structure for Adaptive Learning](papers/learning-path-recommendation/2019-KDD-CSEAL-published.pdf) | [summary](notes/learning-path-recommendation.md#liu2019cseal) |
| `dacrema2019progress` | 2019 / RecSys | [Are We Really Making Much Progress? A Worrying Analysis of Recent Neural Recommendation Approaches](papers/evaluation-and-reproducibility/2019-RecSys-Recommendation-Reproducibility-arXiv-v3.pdf) | [summary](notes/evaluation-and-reproducibility.md#dacrema2019progress) |
| `jia2021cprl` | 2021 / NAACL | [Heterogeneous Graph Neural Networks for Concept Prerequisite Relation Learning in Educational Data](papers/prerequisite-reasoning/2021-NAACL-CPRL.pdf) | [summary](notes/prerequisite-reasoning.md#jia2021cprl) |
| `zhu2022unseen` | 2022 / EMNLP | [Predicting Prerequisite Relations for Unseen Concepts](papers/prerequisite-reasoning/2022-EMNLP-Unseen-Concept-Prerequisites.pdf) | [summary](notes/prerequisite-reasoning.md#zhu2022unseen) |
| `zhang2022skillspan` | 2022 / NAACL | [SkillSpan: Hard and Soft Skill Extraction from English Job Postings](papers/competency-extraction/2022-NAACL-SkillSpan.pdf) | [summary](notes/competency-extraction.md#zhang2022skillspan) |
| `zhang2024linking` | 2024 / EACL-Findings | [Entity Linking in the Job Market Domain](papers/competency-extraction/2024-EACL-Findings-ESCO-Entity-Linking.pdf) | [summary](notes/competency-extraction.md#zhang2024linking) |
| `thakur2021beir` | 2021 / NeurIPS | [BEIR: A Heterogeneous Benchmark for Zero-shot Evaluation of Information Retrieval Models](papers/evaluation-and-reproducibility/2021-NeurIPS-BEIR-arXiv-v4.pdf) | [summary](notes/evaluation-and-reproducibility.md#thakur2021beir) |
| `chen2023src` | 2023 / AAAI | [Set-to-Sequence Ranking-Based Concept-Aware Learning Path Recommendation](papers/learning-path-recommendation/2023-AAAI-SRC-arXiv-v1.pdf) | [summary](notes/learning-path-recommendation.md#chen2023src) |
| `decorte2023xml` | 2023 / arXiv | [Extreme Multi-Label Skill Extraction Training using Large Language Models](papers/competency-extraction/2023-arXiv-Extreme-Multi-Label-Skill-Extraction-v1.pdf) | [summary](notes/competency-extraction.md#decorte2023xml) |
| `afreen2025education` | 2025 / UMAP | [Can Path-Based Explainable Recommendation Methods based on Knowledge Graphs Generalize for Personalized Education?](papers/evaluation-and-reproducibility/2025-UMAP-Explainable-Education-Recommendation.pdf) | [summary](notes/evaluation-and-reproducibility.md#afreen2025education) |
| `yu2025light` | 2025 / SIGIR | [LIGHT: Enhancing Learning Path Recommendation via Knowledge Topology-Aware Sequence Optimization](papers/learning-path-recommendation/2025-SIGIR-LIGHT.pdf) | [summary](notes/learning-path-recommendation.md#yu2025light) |
| `liu2023kgdesign` | 2023 / IJICTE | [Design of a Learning Path Recommendation System Based on a Knowledge Graph](papers/learning-path-recommendation/2023-IJICTE-Knowledge-Graph-Learning-Path-System.pdf) | [summary](notes/learning-path-recommendation.md#liu2023kgdesign) |
| `qu2024survey` | 2024 / Electronics | [A Survey of Knowledge Graph Approaches and Applications in Education](papers/surveys/2024-Electronics-Educational-Knowledge-Graphs-Survey.pdf) | [summary](notes/surveys.md#qu2024survey) |
| `li2026survey` | 2026 / Electronics | [Personalized Learning Path Recommendation Based on Knowledge Graphs: A Survey](papers/surveys/2026-Electronics-KG-Learning-Path-Recommendation-Survey.pdf) | [summary](notes/surveys.md#li2026survey) |
| `weichselbraun2022careercoach` | 2022 / Information | [Building Knowledge Graphs and Recommender Systems for Suggesting Reskilling and Upskilling Options from the Web](papers/career-and-resource-matching/2022-Information-CareerCoach-Reskilling-Upskilling.pdf) | [summary](notes/career-and-resource-matching.md#weichselbraun2022careercoach) |
| `striebel2026career` | 2026 / Knowledge | [Recommendations for Smoothing the Transition from Education to Career: A Heterogeneous Knowledge Graph Architecture for Career-Motivated Explainable Course Recommendation](papers/career-and-resource-matching/2026-Knowledge-Career-Motivated-Explainable-Course-Recommendation.pdf) | [summary](notes/career-and-resource-matching.md#striebel2026career) |
| `burges2010lambdamart` | 2010 / Microsoft | [From RankNet to LambdaRank to LambdaMART: An Overview](papers/ranking-and-retrieval/2010-Microsoft-LambdaMART-Overview.pdf) | [summary](notes/ranking-and-retrieval.md#burges2010lambdamart) |
| `li2019lecturebank` | 2019 / AAAI | [What Should I Learn First: Introducing LectureBank for NLP Education and Prerequisite Chain Learning](papers/prerequisite-reasoning/2019-AAAI-LectureBank.pdf) | [summary](notes/prerequisite-reasoning.md#li2019lecturebank) |

## Evidence policy

Notes distinguish paper findings from proposed PathGraph adaptations. Reported results have not been reproduced here. Metadata was checked in the local PDFs; publisher pages resolve ambiguous identities. DOI URLs in the bibliography are identifiers, not a claim that every external website was reachable. Do not treat similarity, co-occurrence or a generated edge as a verified prerequisite. Do not treat a mention or semantic match as evidence of mastery.
