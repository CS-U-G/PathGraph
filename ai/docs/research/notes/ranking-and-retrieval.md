# Ranking and retrieval

[Research index](../INDEX.md) | [Implementation map](../IMPLEMENTATION_MAP.md) | [Research gaps](../RESEARCH_GAPS.md)

These are selective reading notes, not reproductions. Requirements below are engineering prerequisites inferred from the described method. Findings are attributed to the paper; PathGraph adaptations are proposals unless the implementation map states otherwise. Source locations use printed section/table labels; the PDF is authoritative for equations and settings.

<a id="cormack2009rrf"></a>
## Reciprocal-Rank-Fusion (2009)

**Source:** [Reciprocal Rank Fusion outperforms Condorcet and Individual Rank Learning Methods](../papers/ranking-and-retrieval/2009-SIGIR-Reciprocal-Rank-Fusion.pdf); Gordon V. Cormack and Charles L. A. Clarke and Stefan Büttcher. [Publication/version](https://doi.org/10.1145/1571941.1572114). Cite `cormack2009rrf`.

**Problem, method and implementation requirements:** Fuse rankings using RRF(d)=sum_r 1/(k+rank_r(d)); no relevance-label training required. The paper uses k=60. Requires consistent candidate IDs and rank lists.

**Data and evaluation:** TREC ad hoc retrieval runs and LETOR 3; mean average precision (MAP).

**Reported findings:** Tables 1-3 show fusion gains over the individual rankers and Condorcet in the tested settings.

**Limits and PathGraph applicability:** Retrieval gains do not imply curriculum readiness. PathGraph already uses weighted RRF with offset 10 and shared ranks for ties; these are local adaptations, not exact replication.

**Read next:** Section 1; Tables 1-3. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.

<a id="burges2010lambdamart"></a>
## LambdaMART-Overview (2010)

**Source:** [From RankNet to LambdaRank to LambdaMART: An Overview](../papers/ranking-and-retrieval/2010-Microsoft-LambdaMART-Overview.pdf); Christopher J. C. Burges. [Publication/version](https://www.microsoft.com/en-us/research/publication/from-ranknet-to-lambdarank-to-lambdamart-an-overview/). Cite `burges2010lambdamart`.

**Problem, method and implementation requirements:** RankNet uses pairwise logistic loss over score differences; LambdaRank weights pairwise gradients by the change in a ranking measure such as NDCG; LambdaMART fits boosted regression trees to these gradients. Requires query-grouped graded labels, features and held-out groups.

**Data and evaluation:** Technical report MSR-TR-2010-82; derivation and ranking-metric discussion.

**Reported findings:** Section 1 explicitly states that no experimental comparison is presented in the report; it references the Yahoo learning-to-rank challenge as historical context.

**Limits and PathGraph applicability:** A learned scorer needs independent graded relevance data and cannot enforce graph safety alone. PathGraph adaptation: retain current deterministic ranker until labels justify a learned comparator.

**Read next:** Sections 2-5; RankNet, LambdaRank and LambdaMART derivations. **Code:** No verified author implementation URL recorded; do not substitute a similarly named third-party repository.
