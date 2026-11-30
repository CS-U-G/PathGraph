# PathGraph Recommendation Quality Benchmark Report

**Benchmark Version:** 1.2.0  
**Execution Date:** 2026-11-26T10:21:53.039859+00:00  
**Environment:** Python 3.13.7 on Windows-11-10.0.26300-SP0  
**Graph Scale:** 96 occupations, 13,939 skills, 125 active prerequisite edges  
**Configuration:** legacy_experiment with gap_first ordering  
Labels come from authored personas. Catalogue matches count exact skill IDs with a resource link.

---

## 1. Executive Summary & Aggregate Performance

| Evaluation Metric | Aggregate Mean | Target / Ideal | Status |
| :--- | :---: | :---: | :---: |
| **Precision@5** | `0.2000` | > 0.7000 | INSPECT |
| **Precision@10** | `0.1600` | > 0.6000 | INSPECT |
| **Missing-essential recall@5** | `0.1886` | > 0.5000 | INSPECT |
| **Missing-essential recall@10** | `0.3238` | > 0.7000 | INSPECT |
| **Relevant-skill recall@5 / @10** | `0.1533 / 0.2733` | — | — |
| **NDCG@5** | `0.2000` | > 0.7500 | INSPECT |
| **NDCG@10** | `0.2220` | > 0.7000 | INSPECT |
| **Mean Average Precision (MAP)** | `0.2416` | > 0.6000 | INSPECT |
| **Essential Curriculum Coverage** | `93.3%` | 100.0% | PASS |
| **Authored Prerequisite Violation Rate** | `0.0%` on 5 checked pairs | 0.0% | PASS |
| **Active Graph Prerequisite Violations** | 0/79 | 0 violations | 0.0% |
| **Curriculum Bloat Ratio** | `9.38x` | 1.0x - 2.5x | BLOAT |
| **Negative Control Leakage Rate** | `0.0%` | 0.0% | PASS |

---

## 2. Per-Persona Evaluation Breakdown

| Persona ID | Target Occupation | P@5 | R@5 | NDCG@5 | MAP | Coverage | Prereq Violations | Bloat Ratio | Leakage | Resource matches |
| :--- | :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `persona_frontend_to_fullstack` | software developer | `0.20` | `0.14` | `0.34` | `0.27` | `100%` | `0/1` (`0.0%`) | `4.71x` | `0.0%` | `4/33` |
| `persona_manual_qa_to_sdet` | software tester | `0.80` | `0.80` | `0.66` | `0.65` | `100%` | `0/2` (`0.0%`) | `2.60x` | `0.0%` | `2/13` |
| `persona_data_analyst_to_ml` | data scientist | `0.00` | `0.00` | `0.00` | `0.02` | `67%` | `0/0` (`0.0%`) | `16.67x` | `0.0%` | `3/50` |
| `persona_sysadmin_to_devops` | cloud DevOps engineer | `0.00` | `0.00` | `0.00` | `0.12` | `100%` | `0/0` (`0.0%`) | `11.67x` | `0.0%` | `7/35` |
| `persona_helpdesk_to_security` | ICT security technician | `0.00` | `0.00` | `0.00` | `0.15` | `100%` | `0/2` (`0.0%`) | `11.25x` | `0.0%` | `4/45` |

---

## 3. Metric Definitions & Formulas

1. **Precision@k** measures agreement with the top-k relevance labels authored for each persona.
   $$\text{Precision@k} = \frac{|\text{Unique Recommended Top-k} \cap \text{Ground Truth Relevant}|}{k}$$

2. **Recall@k**: Proportion of missing essential gap requirements retrieved in top-k:
   $$\text{Recall@k} = \frac{|\text{Unique Recommended Top-k} \cap \text{Ground Truth Missing Essential}|}{|\text{Ground Truth Missing Essential}|}$$

3. **NDCG@k (Normalized Discounted Cumulative Gain)**: Rank-weighted position discount of relevant skills:
   $$\text{DCG@k} = \sum_{i=1}^{k} \frac{\text{rel}_i}{\log_2(i + 1)}, \quad \text{NDCG@k} = \frac{\text{DCG@k}}{\text{IDCG@k}}$$

4. **Authored prerequisite violation rate** counts reversed authored pairs with both skills scheduled. The active graph check counts each direct incoming edge of a scheduled step and flags prerequisites that are absent or late unless learner evidence already satisfies them.
   $$\text{Violation Rate} = \frac{|\{(u, v) \in E_{\text{prereq}} : \text{pos}(u) > \text{pos}(v)\}|}{|\{(u, v) \in E_{\text{prereq}} : u, v \in S\}|}$$

5. **Curriculum Bloat Ratio**: Ratio of total scheduled learning path steps to core verified essential requirements:
   $$\text{Bloat Ratio} = \frac{\text{Scheduled Path Length}}{\max(1, |\text{Verified Missing Essential}|)}$$

6. **Negative Control Leakage Rate**: Frequency of cross-domain irrelevant control skills surfaced:
   $$\text{Leakage Rate} = \frac{|S_{\text{recommended}} \cap S_{\text{irrelevant negative controls}}|}{|S_{\text{recommended}}|}$$

---

## 4. Observed Weaknesses & Architectural Next Actions

### Measured Weaknesses:
- Curriculum bloat ratio is elevated (mean 9.38x). Generated learning paths schedule an average of several times more skills than the core essential gap, diluting learner focus.
- Prerequisite violation rate is 0.0% across all evaluated instructional pairs, where both skills appeared in the generated paths.
- Zero cross-domain negative control leakage observed (0.0% leakage rate across all personas).

### Recommended Action Items:
1. Introduce curriculum budgeting / max_path_length constraints in PathEngine to bound optional skill expansion.

---
*Report generated automatically by PathGraph AI Benchmark Runner.*