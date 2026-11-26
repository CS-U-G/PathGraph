# Prerequisite reasoning

[Research index](../INDEX.md) | [Implementation map](../IMPLEMENTATION_MAP.md) | [Research gaps](../RESEARCH_GAPS.md)

These are selective reading notes, not reproductions. Requirements below are engineering prerequisites inferred from the described method. Findings are attributed to the paper; PathGraph adaptations are proposals unless the implementation map states otherwise. Source locations use printed section/table labels; the PDF is authoritative for equations and settings.

<a id="xiao2026lecdpr"></a>
## LECDPR (2026)

**Source:** [LECDPR: LLM Enhancement and Concept-Document Interactive Modeling for Prerequisite Relation Prediction](../papers/prerequisite-reasoning/2026-IJCAI-LECDPR.pdf); Kui Xiao and Lele Zheng and Xiaoxue He and Miao Zhang and Zhifang Huang and Yan Zhang. [Publication/version](https://ijcai.org/proceedings/2026/567). Cite `xiao2026lecdpr`.

**Problem, method and implementation requirements:** Distill concept descriptions and evidence with two-stage prompting; propagate concept-document information, align semantic and relational embeddings by masking and contrastive learning, then gate their fusion for directed pair classification. Requires documents, concept alignment and labeled prerequisite pairs.

**Data and evaluation:** UCD, LectureBank and MOOC; 8:1:1 train/validation/test split; ACC, AUC and F1.

**Reported findings:** Table 2 reports improvements in eight of nine dataset/metric combinations; UCD ACC declines relative to its best baseline. This qualifies the broad abstract claim of superiority.

**Limits and PathGraph applicability:** Generated evidence needs verification; random pair splits do not by themselves establish unseen-concept generalization. PathGraph adaptation: candidate-edge scoring followed by provenance and DAG checks.

**Read next:** Sections 3-5; Tables 1-3. **Code/data pointer reported by source:** [https://github.com/lecdpr/LECDPR](https://github.com/lecdpr/LECDPR); availability, license and reproducibility not independently audited.

<a id="jia2021cprl"></a>
## CPRL (2021)

**Source:** [Heterogeneous Graph Neural Networks for Concept Prerequisite Relation Learning in Educational Data](../papers/prerequisite-reasoning/2021-NAACL-CPRL.pdf); Chenghao Jia and Yongliang Shen and Yechun Tang and Lu Sun and Weiming Lu. [Publication/version](https://aclanthology.org/2021.naacl-main.164/). Cite `jia2021cprl`.

**Problem, method and implementation requirements:** Build a heterogeneous concept-learning-object graph; use R-GCN embeddings and a Siamese pair classifier with pair features and learning-object dependencies. Weak-supervision variants use dependency evidence and data-programming label functions. Requires typed graph edges and training labels or validated labeling functions.

**Data and evaluation:** Textbook, MOOC, LectureBank and University Course datasets; precision, recall and F1; weak supervision and domain transfer.

**Reported findings:** Table 1 reports strong supervised performance; Table 4 shows pronounced cross-domain degradation for CPRL, with more stable weak-supervised CPRLdp.

**Limits and PathGraph applicability:** Graph associations do not establish prerequisite direction. PathGraph adaptation: keep inferred edges separate from curated DAG and evaluate across domains.

**Read next:** Sections 3-5; Tables 1-4. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.

<a id="zhu2022unseen"></a>
## Unseen-Concept-Prerequisites (2022)

**Source:** [Predicting Prerequisite Relations for Unseen Concepts](../papers/prerequisite-reasoning/2022-EMNLP-Unseen-Concept-Prerequisites.pdf); Yaxin Zhu and Hamed Zamani. [Publication/version](https://aclanthology.org/2022.emnlp-main.585/). Cite `zhu2022unseen`.

**Problem, method and implementation requirements:** Retrieve Wikipedia passages with BM25; classify ordered concept pairs with BERT, combine with graph-based neural collaborative filtering, and alternate teacher/student distillation. Requires concept descriptions, retrieval corpus and directed labels.

**Data and evaluation:** University Course, LectureBank, MOOC ML; hold out 10% of concepts and move all pairs touching them to test; repeat three splits; macro precision/recall/F1.

**Reported findings:** Table 3 reports full-model F1 0.842, 0.757 and 0.823 respectively; ablations distinguish retrieval augmentation from alternating distillation.

**Limits and PathGraph applicability:** Concept extraction is assumed; benchmarks contain only hundreds of concepts. PathGraph adaptation: evaluate newly introduced ESCO concepts without training leakage.

**Read next:** Sections 2-3; Tables 1-3; Limitations. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.

<a id="li2019lecturebank"></a>
## LectureBank (2019)

**Source:** [What Should I Learn First: Introducing LectureBank for NLP Education and Prerequisite Chain Learning](../papers/prerequisite-reasoning/2019-AAAI-LectureBank.pdf); Irene Li and Alexander R. Fabbri and Robert R. Tung and Dragomir R. Radev. [Publication/version](https://ojs.aaai.org/index.php/AAAI/article/view/4638). Cite `li2019lecturebank`.

**Problem, method and implementation requirements:** Represent concepts with embeddings; compare graph link-prediction models (GAE/VGAE) and non-neural classifiers for prerequisite prediction. Requires lecture extraction, concept mapping and manually judged directed relations.

**Data and evaluation:** 1,352 English lecture files; prerequisite annotations on 208 concepts; classifier precision/recall/F1.

**Reported findings:** Introduces a reusable corpus and compares prerequisite predictors; it is a benchmark source, not proof of prerequisite accuracy on ESCO.

**Limits and PathGraph applicability:** NLP-centric concepts and annotation granularity differ from occupational skills. PathGraph adaptation: test mapping and directionality before transferring labels.

**Read next:** LectureBank Dataset; Dataset Analysis and Statistics; prerequisite prediction experiments. **Code/data pointer reported by source:** [https://github.com/Yale-LILY/LectureBank](https://github.com/Yale-LILY/LectureBank); availability, license and reproducibility not independently audited.
