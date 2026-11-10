# Recommendation Ranking Audit Report

**Evaluation Date:** 2026-10-30  
**Target Engine:** Current Production `PathEngine`  
**Audit Script:** `ai/scripts/generate_validation_data.py`  
**Data Source Artifact:** `ai/reports/validation/validation_data_payload.json` (`ranking_audit`)  

---

## 1. Executive Summary & Root Cause of the 0.2000 Precision@5 Ceiling

In benchmark evaluations, the aggregate Precision@5 of the current production engine is **0.2000** and NDCG@10 is **0.2466**. While this represents an infinite improvement over the baseline's `0.0000`, it remains below the idealistic target threshold of 0.7000.

### The Decisive Architectural Finding
**The ranking bottleneck is caused by Kahn's priority queue secondary tie-breaker: cross-occupation versatility (`-vers`).**
- In `PathEngine`, the priority key for unassessed essential target skills evaluates to:
  $$\text{Key}(s) = (-\text{tier\_flag}, -G(s), -\text{unlocked}(s), -\text{versatility}(s), s_{\text{uri}})$$
- For unassessed essential skills without outgoing prerequisite edges, $G(s) = 0.0563$ and $\text{unlocked}(s) = 0$.
- Because dozens of target skills share the exact same primary priority and unlocked count, **the tie-breaker defaults to versatility (`-versatility`)**.
- **The Paradox of Versatility:**
  * Broad transversal competencies (e.g., `speak different languages` [0.8176], `perform project management` [0.7588], `perform scientific research` [0.6529], `address problems critically` [0.3235]) appear in 30 to 80 different occupations and receive very high versatility scores.
  * In contrast, highly specialized, domain-defining target competencies (e.g., `mathematical modelling` [0.06], `data mining` [0.04], `attack vectors` [0.04], `cloud security and compliance` [0.035]) appear in only 1 to 5 occupations and receive very low versatility scores.
  * **Result:** The tie-breaker systematically prioritizes generic transversal competencies over the specific domain competencies that human experts recognize as the defining essence of the role.

---

## 2. Top-10 Recommendations & Ranking Signal Audit by Persona

### 2.1. Persona 1: Frontend to Fullstack (`software developer`)
| Rank | Recommended Competency | Gap | Rel | Demand | Versatility | Unlocked | Classification | Ranking Explanation |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **1** | engineering principles | 0.75 | 1.00 | 0.529 | 0.5294 | 4 | **EXPERT_RELEVANT** | Unlocks 4 dependents, highest versatility in DAG tier. |
| **2** | identify customer requirements | 0.75 | 1.00 | 0.041 | 0.0412 | 2 | TARGET_ESSENTIAL_OTHER | Unlocks 2 dependents. |
| **3** | use software libraries | 0.75 | 1.00 | 0.047 | 0.0471 | 1 | TARGET_ESSENTIAL_OTHER | Unlocks 1 dependent. |
| **4** | create flowchart diagram | 0.75 | 1.00 | 0.044 | 0.0441 | 1 | TARGET_ESSENTIAL_OTHER | Unlocks 1 dependent. |
| **5** | use an application-specific interface | 0.75 | 1.00 | 0.094 | 0.0941 | 1 | TARGET_ESSENTIAL_OTHER | Unlocks 1 dependent. |
| **6** | interpret technical texts | 0.50 | 0.80 | 0.059 | 0.0588 | 2 | STEPPING_STONE_PREREQ | Foundational stepping stone unblocking specifications. |
| **7** | define technical requirements | 0.75 | 1.00 | 0.159 | 0.1588 | 1 | TARGET_ESSENTIAL_OTHER | High versatility requirement. |
| **8** | interpret technical requirements | 0.75 | 1.00 | 0.062 | 0.0618 | 1 | TARGET_ESSENTIAL_OTHER | Unblocks software specifications. |
| **9** | analyse software specifications | 0.75 | 1.00 | 0.059 | 0.0588 | 3 | TARGET_ESSENTIAL_OTHER | Unlocks 3 software development steps. |
| **10**| engineering processes | 0.75 | 1.00 | 0.482 | 0.4824 | 2 | **EXPERT_RELEVANT** | Dependent of engineering principles; high versatility. |

- **Late Competencies:** `use software design patterns` (#16), `web services` (#22), `debug software` (#24). Blocked by prerequisite chains (`computer programming` and `engineering principles`).
- **Omitted Competencies:** `Java`, `Maven`, `Python` (budgeted out by `max_optional_skills = 3`).

---

### 2.2. Persona 2: Manual QA to SDET (`software tester`)
| Rank | Recommended Competency | Gap | Rel | Demand | Versatility | Unlocked | Classification | Ranking Explanation |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **1** | address problems critically | 0.75 | 1.00 | 0.324 | 0.3235 | 0 | TARGET_ESSENTIAL_OTHER | High versatility transversal requirement. |
| **2** | software anomalies | 0.75 | 1.00 | 0.053 | 0.0529 | 0 | **EXPERT_RELEVANT** | Unassessed essential QA requirement. |
| **3** | levels of software testing | 0.75 | 1.00 | 0.047 | 0.0471 | 0 | **EXPERT_RELEVANT** | Unassessed essential QA requirement. |
| **4** | software architecture models | 0.75 | 1.00 | 0.026 | 0.0265 | 0 | **EXPERT_RELEVANT** | Unassessed essential QA requirement. |
| **5** | provide software testing documentation | 0.75 | 1.00 | 0.026 | 0.0265 | 0 | **EXPERT_RELEVANT** | Unassessed essential QA requirement. |
| **6** | replicate customer software issues | 0.75 | 1.00 | 0.024 | 0.0235 | 0 | TARGET_ESSENTIAL_OTHER | Essential defect replication requirement. |
| **7** | software metrics | 0.75 | 1.00 | 0.012 | 0.0118 | 0 | **EXPERT_RELEVANT** | Essential test measurement requirement. |
| **8** | perform software unit testing | 0.75 | 1.00 | 0.009 | 0.0088 | 0 | TARGET_ESSENTIAL_OTHER | Essential unit testing requirement. |
| **9** | hardware components | 0.50 | 0.40 | 0.050 | 0.0500 | 3 | TARGET_OPTIONAL | Budgeted optional elective. |
| **10**| digital systems | 0.50 | 0.40 | 0.088 | 0.0882 | 2 | TARGET_OPTIONAL | Budgeted optional elective. |

- **Performance:** **Precision@5 = 0.8000, Recall@5 = 0.8000, NDCG@5 = 0.6608.**
- **Why Persona 2 succeeds:** In ESCO, `software tester` has only 10 essential skills, and the learner already satisfied `execute software tests`. The remaining unblocked essential skills are almost exclusively the domain-defining QA competencies.

---

### 2.3. Persona 3: Data Analyst to ML (`data scientist`)
| Rank | Recommended Competency | Gap | Rel | Demand | Versatility | Unlocked | Classification | Ranking Explanation |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **1** | perform scientific research | 0.75 | 1.00 | 0.653 | 0.6529 | 1 | TARGET_ESSENTIAL_OTHER | Unblocks research data; high academic versatility. |
| **2** | manage data | 0.50 | 0.40 | 0.112 | 0.1118 | 8 | TARGET_OPTIONAL | Stepping stone unblocking 8 data competencies. |
| **3** | use databases | 0.75 | 1.00 | 0.088 | 0.0882 | 5 | TARGET_ESSENTIAL_OTHER | Unblocks 5 data engineering tools. |
| **4** | speak different languages | 0.75 | 1.00 | 0.818 | 0.8176 | 0 | TARGET_ESSENTIAL_OTHER | Transversal requirement; maximum versatility. |
| **5** | perform project management | 0.75 | 1.00 | 0.759 | 0.7588 | 0 | TARGET_ESSENTIAL_OTHER | Transversal requirement; high versatility. |
| **6** | manage personal professional development| 0.75 | 1.00 | 0.609 | 0.6088 | 0 | TARGET_ESSENTIAL_OTHER | Transversal requirement; high versatility. |
| **7** | write scientific publications | 0.75 | 1.00 | 0.388 | 0.3882 | 0 | TARGET_ESSENTIAL_OTHER | Academic research requirement. |
| **8** | mentor individuals | 0.75 | 1.00 | 0.368 | 0.3676 | 0 | TARGET_ESSENTIAL_OTHER | Transversal managerial requirement. |
| **9** | manage research data | 0.75 | 1.00 | 0.353 | 0.3529 | 0 | TARGET_ESSENTIAL_OTHER | Research data lifecycle requirement. |
| **10**| demonstrate disciplinary expertise | 0.75 | 1.00 | 0.353 | 0.3529 | 0 | TARGET_ESSENTIAL_OTHER | Transversal domain expertise requirement. |

- **Performance:** **Precision@5 = 0.0000, Recall@5 = 0.0000.**
- **Why Persona 3 fails:** In ESCO, `data scientist` has 63 essential skills. Ranks 1-10 are flooded by generic research and transversal competencies because their versatility is $0.35 - 0.82$, whereas `mathematical modelling` (vers=0.06) is relegated to **Rank #39**, `data engineering` to **Rank #44**, and `data mining` is omitted from the top 50.

---

### 2.4. Persona 4: SysAdmin to DevOps (`cloud DevOps engineer`)
| Rank | Recommended Competency | Gap | Rel | Demand | Versatility | Unlocked | Classification | Ranking Explanation |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **1** | engineering principles | 0.50 | 0.80 | 0.529 | 0.5294 | 4 | STEPPING_STONE_PREREQ | Foundational stepping stone; unlocks 4. |
| **2** | interpret technical texts | 0.50 | 0.80 | 0.059 | 0.0588 | 2 | STEPPING_STONE_PREREQ | Foundational stepping stone; unlocks 2. |
| **3** | computer programming | 0.50 | 0.80 | 0.165 | 0.1647 | 14 | STEPPING_STONE_PREREQ | Foundational stepping stone; unlocks 14. |
| **4** | integrated development environment software| 0.75 | 1.00 | 0.047 | 0.0471 | 1 | TARGET_ESSENTIAL_OTHER | Essential IDE requirement. |
| **5** | JavaScript | 0.75 | 1.00 | 0.159 | 0.1588 | 0 | TARGET_ESSENTIAL_OTHER | Scripting requirement; high versatility. |
| **6** | cloud technologies | 0.75 | 1.00 | 0.135 | 0.1353 | 0 | TARGET_ESSENTIAL_OTHER | Core cloud requirement; versatility 0.1353. |
| **7** | manage cloud data and storage | 0.75 | 1.00 | 0.068 | 0.0676 | 0 | TARGET_ESSENTIAL_OTHER | Storage requirement; versatility 0.0676. |
| **8** | tools for software configuration management| 0.75 | 1.00 | 0.050 | 0.0500 | 0 | TARGET_ESSENTIAL_OTHER | CI/CD automation tool requirement. |
| **9** | design cloud architecture | 0.75 | 1.00 | 0.035 | 0.0353 | 0 | TARGET_ESSENTIAL_OTHER | Architectural design requirement. |
| **10**| cloud security and compliance | 0.75 | 1.00 | 0.035 | 0.0353 | 0 | **EXPERT_RELEVANT** | Compliance requirement; versatility 0.0353. |

- **Late Competencies:** `cloud monitoring and reporting` (#15), `software frameworks` (#22).
- **Ranking Cause:** Stepping stones occupy ranks 1-3 because they unlock 14 dependents. `cloud security and compliance` is pushed to rank 10 due to lower versatility (0.0353).

---

### 2.5. Persona 5: Helpdesk to Security (`ICT security technician`)
| Rank | Recommended Competency | Gap | Rel | Demand | Versatility | Unlocked | Classification | Ranking Explanation |
| :---: | :--- | :---: | :---: | :---: | :---: | :---: | :--- | :--- |
| **1** | hardware components | 0.50 | 0.80 | 0.050 | 0.0500 | 3 | STEPPING_STONE_PREREQ | Hardware foundation; unlocks network standards. |
| **2** | operating systems | 0.75 | 1.00 | 0.024 | 0.0235 | 7 | TARGET_ESSENTIAL_OTHER | OS requirement; unlocks cyber security. |
| **3** | network standards | 0.50 | 0.80 | 0.021 | 0.0206 | 7 | STEPPING_STONE_PREREQ | Networking foundation; unlocks cyber security. |
| **4** | cyber security | 0.75 | 1.00 | 0.065 | 0.0647 | 3 | TARGET_ESSENTIAL_OTHER | Core security foundation; unlocks standards. |
| **5** | communicate with stakeholders | 0.75 | 1.00 | 0.026 | 0.0265 | 1 | TARGET_ESSENTIAL_OTHER | Transversal communication requirement. |
| **6** | engineering principles | 0.50 | 0.80 | 0.529 | 0.5294 | 4 | STEPPING_STONE_PREREQ | Engineering foundation. |
| **7** | organisational policies | 0.50 | 0.80 | 0.073 | 0.0735 | 3 | STEPPING_STONE_PREREQ | Governance foundation; unlocks standards. |
| **8** | ICT security standards | 0.75 | 1.00 | 0.053 | 0.0529 | 1 | **EXPERT_RELEVANT** | Security compliance; unblocks attack vectors. |
| **9** | digital systems | 0.50 | 0.80 | 0.088 | 0.0882 | 2 | STEPPING_STONE_PREREQ | Digital foundation. |
| **10**| ICT infrastructure | 0.50 | 0.80 | 0.050 | 0.0500 | 7 | STEPPING_STONE_PREREQ | Infrastructure foundation. |

- **Late Competencies:** `systems development life-cycle` (#13), `attack vectors` (#18), `cyber attack counter-measures` (#21).
- **Ranking Cause:** Prerequisite chains are strictly respected (foundations precede standards, standards precede vectors, vectors precede countermeasures). However, because `ICT security standards` requires 3 hops of stepping stones, the domain competencies appear at ranks 8, 18, and 21.

---

## 3. Practical Utility vs. Graph Traversal Assessment

Is the current ranking useful to a real learner?
1. **Topological and Foundational Soundness: High.** The paths never present advanced topics before their cognitive dependencies are mastered. A learner will never be instructed to analyze attack vectors without understanding network protocols and operating systems.
2. **Early Motivation and Goal-Orientation: Moderate to Low.** By allowing broad transversal skills and foundational stepping stones to dominate ranks 1 through 5, the curriculum delays the distinctive core skills the learner specifically enrolled to study.
3. **Architectural Diagnosis:** Versatility is a double-edged sword. As a tie-breaker, it ensures the learner acquires versatile skills, but it systematically de-prioritizes niche, highly-valued domain specializations.
