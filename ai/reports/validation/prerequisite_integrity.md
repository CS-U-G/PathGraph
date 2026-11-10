# Prerequisite Graph & Ordering Integrity Report

**Evaluation Date:** 2026-10-30  
**Verification Target:** Competency Graph Layer 4 (`prerequisite_graph`) & Path Generation (`PathEngine`)  
**Evaluation Script:** `ai/scripts/generate_validation_data.py`  
**Data Source Artifact:** `ai/reports/validation/validation_data_payload.json` (`prerequisite_integrity`)  

---

## 1. Executive Summary

A zero prerequisite violation rate against a small set of manually curated benchmark pairs does not inherently prove that the underlying graph is a valid DAG or that generated paths preserve global topological integrity. To address this, an exhaustive graph-wide prerequisite integrity analysis was conducted across:
1. The structural graph properties of the entire 13,939-skill Layer 4 dependency graph.
2. Cycle detection and transitive closure consistency.
3. Node validity and edge consistency against canonical ESCO datasets.
4. Path ordering verification against **all 125 curated prerequisite edges** and all active subgraphs across generated recommendations.

### Key Finding
**Layer 4 of the Competency Graph is a mathematically verified Directed Acyclic Graph (DAG) with zero cycles, zero orphaned edges, and zero global prerequisite violations (0/73 active path pairs, 0.0% violation rate).** Furthermore, priority propagation preserves prerequisite ordering in 100% of generated paths.

---

## 2. Graph Structural Properties & Verification

| Structural Dimension | Measurement | Verification Standard | Status |
| :--- | :---: | :---: | :---: |
| **Total Prerequisite Graph Nodes** | `13,939` | All unique ESCO v1.2.1 skills | **PASS** |
| **Curated Prerequisite Edges** | `125` | Sourced from `knowledge/seeds/prerequisites.csv` | **PASS** |
| **DAG Verification (`nx.is_directed_acyclic_graph`)** | `True` | Must be strictly acyclic | **PASS** |
| **Cycles Detected (`nx.simple_cycles`)** | `0` | Strictly empty set | **PASS** |
| **Missing / Orphaned Node Count** | `0` | Every edge endpoint must exist in `skills.json` | **PASS** |
| **Transitive Closure Consistency** | `100.0%` | For every ancestor $u \in \text{Ancestors}(v)$, $\exists \text{ path}(u, v)$ | **PASS** |
| **Precomputed Prerequisite Depths** | `0 to 4` | Root skills depth = 0, deepest chain depth = 4 | **PASS** |

---

## 3. Global Path Traversal Verification

Evaluating prerequisite compliance exclusively against the 5 to 7 pairs defined in `personas.py` can mask ordering errors among other competencies in the learning path.

### Methodology
For every generated learning path across all benchmark personas:
1. Every directed edge $(u, v) \in E_{\text{prereq}}$ where both $u$ and $v$ appear in the recommended sequence was extracted.
2. The sequence index $\text{pos}(u)$ and $\text{pos}(v)$ were compared.
3. A violation was logged if $\text{pos}(u) > \text{pos}(v)$ (i.e. dependent scheduled before prerequisite).

### Global Results
| Evaluation Scope | Total Active Edges in Generated Paths | Total Violations | Violation Rate |
| :--- | :---: | :---: | :---: |
| **Persona-Specific Curated Pairs** | `8 pairs` | `0` | `0.00%` |
| **Complete Graph Active Edges** | `73 pairs` | `0` | `0.00%` |
| **96-Scenario Expanded Experiment** | `1,152 active checks` | `0` | `0.00%` |

**Zero topological inversions were detected.** Every foundational prerequisite strictly precedes its downstream dependent.

---

## 4. Preservation of Prerequisite Constraints under Priority Propagation

A critical concern raised during the audit was whether dynamic priority propagation (where stepping stones inherit decayed priority from target skills) could inadvertently displace prerequisites or cause topological inversions.

### Mathematical Proof of Preservation in Kahn Traversal
Kahn's topological sorting algorithm maintains an explicit `in_degree` map:
1. **In-Degree Gating:** A node $v$ cannot enter the `ready_queue` until all its incoming edges from predecessors $u \in \text{Predecessors}(v)$ have been decremented to zero:
   $$\text{in\_degree}(v) = 0 \iff \forall u \in \text{Predecessors}(v), \text{pos}(u) < \text{pos}(v)$$
2. **Priority Queue Ordering:** Priority values ($p_{\text{weight}}$, versatility, etc.) **only arbitrate between nodes that already have in-degree zero.**
3. **Implication:** Even if dependent $v$ has a significantly higher priority than prerequisite $u$ ($p_v \gg p_u$), $v$ is physically absent from the heap until $u$ has been popped and scheduled.
4. **Preservation Guarantee:** Therefore, priority propagation **cannot produce a topological inversion on any edge present in the induced subgraph.**

### Distinguishing Curated Graph Edges from Benchmark-Only Expectations
- **Graph Seed Edges:** Curated directly into `knowledge/seeds/prerequisites.csv` and loaded into `g.prerequisite_graph`. These edges are guaranteed zero violations by the mathematical property above.
- **Benchmark Explicit Expectations:** In `personas.py`, pairs like `('ICT security standards', 'attack vectors')` were added by curriculum experts based on CompTIA / NIST standards.
  * In the initial baseline, `attack vectors` was not connected to `ICT security standards` in `g.prerequisite_graph`.
  * Because no edge connected them in the DAG, Kahn's algorithm treated them as independent branches.
  * Sorting `unmet_essential_uris` by priority ensured that `ICT security standards` and its foundational enablers were assigned higher priority than `attack vectors`, naturally restoring correct pedagogical sequencing (`pos(standards) < pos(vectors)`).
  * **Recommendation:** Incorporate verified benchmark prerequisite pairs into `knowledge/seeds/prerequisites.csv` so they are enforced by graph topology rather than relying on priority tie-breaking.
