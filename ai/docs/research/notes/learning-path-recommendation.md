# Learning path recommendation

[Research index](../INDEX.md) | [Implementation map](../IMPLEMENTATION_MAP.md) | [Research gaps](../RESEARCH_GAPS.md)

These are selective reading notes, not reproductions. Requirements below are engineering prerequisites inferred from the described method. Findings are attributed to the paper; PathGraph adaptations are proposals unless the implementation map states otherwise. Source locations use printed section/table labels; the PDF is authoritative for equations and settings.

<a id="cheng2026knowlp"></a>
## KnowLP (2026)

**Source:** [GraphRAG-Induced Dual Knowledge Structure Graphs for Personalized Learning Path Recommendation](../papers/learning-path-recommendation/2026-AAAI-KnowLP.pdf); Xinghe Cheng and Zihan Zhang and Jiapu Wang and Liangda Fang and Chaobo He and Quanlong Guan and Shirui Pan and Weiqi Luo. [Publication/version](https://ojs.aaai.org/index.php/AAAI/article/view/38479). Cite `cheng2026knowlp`.

**Problem, method and implementation requirements:** Generate concept explanations, retrieve evidence with EDU-GraphRAG, construct distinct prerequisite and similarity graphs, then use discrimination-driven RL to choose learning actions. Requires concept text, graph provenance, learner histories and an evaluation environment. Similarity is a fallback relation, not evidence of prerequisite completion.

**Data and evaluation:** Junyi, MOOCCubeX and ASSISTments2009; comparison of learning effects across path lengths and similarity-agent ablations.

**Reported findings:** The authors report higher learning-path performance than their baselines on all three datasets (Table 2), and drops when removing the similarity agent (Table 3).

**Limits and PathGraph applicability:** Graph generation can introduce unsupported edges; simulator performance does not establish human learning benefit. PathGraph adaptation: propose sourced candidate edges offline and preserve hard prerequisite gates.

**Read next:** Knowledge Structure Graph Generator; Learning Path Generator; Experimental Setup; Tables 1-3. **Code/data pointer reported by source:** [https://github.com/chanllon/KnowLP](https://github.com/chanllon/KnowLP); availability, license and reproducibility not independently audited.

<a id="liu2019csealpreprint"></a>
## CSEAL-arXiv-v1 (2019)

**Source:** [Exploiting Cognitive Structure for Adaptive Learning](../papers/learning-path-recommendation/2019-KDD-CSEAL-arXiv-v1.pdf); Qi Liu and Shiwei Tong and Chuanren Liu and Hongke Zhao and Enhong Chen and Haiping Ma and Shijin Wang. [Publication/version](https://arxiv.org/abs/1905.12470v1). Cite `liu2019csealpreprint`.

**Problem, method and implementation requirements:** Frame adaptive item selection as an MDP: knowledge tracing estimates learner state; cognitive navigation constrains candidate actions using knowledge structure; an actor-critic policy optimizes learning effect. Requires response histories, target concepts, graph and trained learner simulator.

**Data and evaluation:** Synthetic/simulated and real exercise-response data; Section 5.1 distinguishes dataSim, dataDKT and dataRec; learning-effect EP and path-length experiments.

**Reported findings:** Table 3 compares learning effect against baselines; the paper reports gains from combining learner state with cognitive navigation.

**Limits and PathGraph applicability:** Same work as the other CSEAL copy, but different PDF bytes: retain both. Simulation and learned reward can bias policy comparisons. PathGraph adaptation: preserve deterministic baseline and validate simulator before RL.

**Read next:** Sections 3-5; Equation (1); Table 3. **Code/data pointer reported by source:** [https://github.com/bigdata-ustc](https://github.com/bigdata-ustc); availability, license and reproducibility not independently audited.

<a id="liu2019cseal"></a>
## CSEAL-published (2019)

**Source:** [Exploiting Cognitive Structure for Adaptive Learning](../papers/learning-path-recommendation/2019-KDD-CSEAL-published.pdf); Qi Liu and Shiwei Tong and Chuanren Liu and Hongke Zhao and Enhong Chen and Haiping Ma and Shijin Wang. [Publication/version](https://doi.org/10.1145/3292500.3330922). Cite `liu2019cseal`.

**Problem, method and implementation requirements:** Frame adaptive item selection as an MDP: knowledge tracing estimates learner state; cognitive navigation constrains candidate actions using knowledge structure; an actor-critic policy optimizes learning effect. Requires response histories, target concepts, graph and trained learner simulator.

**Data and evaluation:** Synthetic/simulated and real exercise-response data; Section 5.1 distinguishes dataSim, dataDKT and dataRec; learning-effect EP and path-length experiments.

**Reported findings:** Table 3 compares learning effect against baselines; the paper reports gains from combining learner state with cognitive navigation.

**Limits and PathGraph applicability:** Same work as the other CSEAL copy, but different PDF bytes: retain both. Simulation and learned reward can bias policy comparisons. PathGraph adaptation: preserve deterministic baseline and validate simulator before RL.

**Read next:** Sections 3-5; Equation (1); Table 3. **Code/data pointer reported by source:** [https://github.com/bigdata-ustc](https://github.com/bigdata-ustc); availability, license and reproducibility not independently audited.

<a id="chen2023src"></a>
## SRC-arXiv-v1 (2023)

**Source:** [Set-to-Sequence Ranking-Based Concept-Aware Learning Path Recommendation](../papers/learning-path-recommendation/2023-AAAI-SRC-arXiv-v1.pdf); Xianyu Chen and Jian Shen and Wei Xia and Jiarui Jin and Yakun Song and Weinan Zhang and Weiwen Liu and Menghui Zhu and Ruiming Tang and Kai Dong and Dingyin Xia and Yong Yu. [Publication/version](https://arxiv.org/abs/2306.04234v1). Cite `chen2023src`.

**Problem, method and implementation requirements:** Encode a concept set with inter-concept context; decode an ordered path using target-aware attention; optimize the policy with policy gradients and an auxiliary knowledge-tracing objective. Requires learner history, target concepts and a trained simulator.

**Data and evaluation:** ASSIST09 and Junyi; four scenarios with two simulators; learning effect ET and ablations.

**Reported findings:** Table 2 reports better learning effect than tested baselines; Table 3 evaluates architecture variants.

**Limits and PathGraph applicability:** Simulator-dependent effect is not human learning gain; an attention decoder alone is not a hard DAG guarantee. PathGraph adaptation: compare sequence-level reranking to current topological candidates.

**Read next:** Methodology; Algorithm 1; Experiment; Tables 2-3. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.

<a id="yu2025light"></a>
## LIGHT (2025)

**Source:** [LIGHT: Enhancing Learning Path Recommendation via Knowledge Topology-Aware Sequence Optimization](../papers/learning-path-recommendation/2025-SIGIR-LIGHT.pdf); Xiaoshan Yu and Shangshang Yang and Ziwen Wang and Siyu Song and Haiping Ma and Zhiguang Cao and Xingyi Zhang. [Publication/version](https://doi.org/10.1145/3726302.3730022). Cite `yu2025light`.

**Problem, method and implementation requirements:** Mine explicit prerequisite and implicit collaborative concept graphs; fuse complementary views contrastively; sample paths preserving topology; optimize sequences with bidirectional sensing. Requires interaction statistics, concept graph and learner simulation.

**Data and evaluation:** ASSIST09, ASSIST12 and SLP-Math; learning gain LG_P (Equation 1), DKT simulator and ablations.

**Reported findings:** Table 2 reports learning-gain improvements over the tested rule, RL and sequence baselines.

**Limits and PathGraph applicability:** Section 5.1.3 explicitly says true ability-evolution labels are unavailable and uses simulation. PathGraph adaptation: retain DAG safety while testing graph-view features offline.

**Read next:** Sections 3-5; Equation (1); Table 2. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.

<a id="liu2023kgdesign"></a>
## Knowledge-Graph-Learning-Path-System (2023)

**Source:** [Design of a Learning Path Recommendation System Based on a Knowledge Graph](../papers/learning-path-recommendation/2023-IJICTE-Knowledge-Graph-Learning-Path-System.pdf); Chunhong Liu and Haoyang Zhang and Jieyu Zhang and Zhengling Zhang and Peiyan Yuan. [Publication/version](https://doi.org/10.4018/IJICTE.319962). Cite `liu2023kgdesign`.

**Problem, method and implementation requirements:** Represent domain knowledge with a KG, weight nodes using centrality and apply particle-swarm optimization combined with repeated simulated annealing. Requires knowledge-point dependencies, learner data and explicit optimization settings.

**Data and evaluation:** System tests cover browser/device/network compatibility; learner experiments report engagement and scores.

**Reported findings:** The authors describe acceptable compatibility and improved learner scores; no numeric causal effect is asserted in this note.

**Limits and PathGraph applicability:** Application-specific validation is weaker than a controlled PathGraph benchmark. PathGraph adaptation: compare graph heuristics before adding stochastic optimization.

**Read next:** Learning path recommendation algorithm; system test and result analysis sections. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.
