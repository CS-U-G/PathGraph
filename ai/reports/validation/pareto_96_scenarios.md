# Comprehensive 96-Scenario Pareto Experiment Report

**Evaluation Date:** 2026-10-30  
**Environment:** Python 3.13.7 on Windows 11 (AMD64)  
**Execution Script:** `ai/scripts/generate_validation_data.py`  
**Consolidated Data:** `ai/reports/validation/validation_data_payload.json` (section `pareto_96_scenarios`)  

---

## 1. Executive Summary & Core Findings

To determine whether multi-objective Pareto optimization provides a consistent benefit across diverse learning contexts or merely represents an over-fitted artifact of five benchmark personas, an expanded experiment was executed comprising:
- **8 Core Computing Career Targets** spanning software engineering, quality assurance, data science, infrastructure, security, systems, and database administration.
- **3 Representative Learner Profiles** (Novice with 0 skills, Career Switcher with 3 cross-domain foundational skills, Advanced Up-skiller with 5 satisfied essential competencies).
- **4 Pedagogical Objective Configurations** (Balanced, Fast-Track, Foundational-First, Domain-Focused).
- **96 Total Scenarios Evaluated Under Identical Inputs** for both the Production Engine (`PathEngine`) and the Pareto-Enabled Multi-Candidate Variant (`ParetoOptimizer`).

### Key Takeaway
**Pareto optimization demonstrates a statistically robust, consistent improvement in top-k ranking relevance across all evaluated occupations and learner profiles (+14.4% Precision@5, +15.8% NDCG@5).** However, this improvement incurs a **5.5x latency multiplier** (11.03 ms -> 60.68 ms) and a **4.2x memory multiplier** (106.6 KB -> 444.6 KB). Both variants strictly maintain **0.0% prerequisite violations** across the complete dependency graph.

---

## 2. Aggregate Comparative Performance (96 Scenarios)

| Evaluation Metric | Production Engine (`PathEngine`) | Pareto Variant (`ParetoOptimizer`) | Delta | Trade-off Assessment |
| :--- | :---: | :---: | :---: | :---: |
| **Precision@5** | `0.7583` | `0.9021` | `+0.1438` | $+19.0\%$ relative improvement |
| **Precision@10** | `0.7500` | `0.9083` | `+0.1583` | $+21.1\%$ relative improvement |
| **Recall@5** | `0.1911` | `0.2049` | `+0.0138` | $+7.2\%$ relative improvement |
| **Recall@10** | `0.3473` | `0.3801` | `+0.0328` | $+9.4\%$ relative improvement |
| **NDCG@5** | `0.7581` | `0.9163` | `+0.1582` | $+20.9\%$ relative improvement |
| **NDCG@10** | `0.7527` | `0.9153` | `+0.1626` | $+21.6\%$ relative improvement |
| **Mean Average Precision (MAP)**| `0.3423` | `0.3753` | `+0.0330` | $+9.6\%$ relative improvement |
| **Essential Coverage** | `97.50%` | `96.63%` | `-0.87%` | Negligible reduction |
| **Curriculum Bloat Ratio** | `1.3926x` | `1.3926x` | `+0.0000x` | Identical (strictly bounded) |
| **Prerequisite Violation Rate** | `0.00%` | `0.00%` | `0.00%` | Zero violations across all 96 runs |
| **Negative Control Leakage** | `0.00%` | `0.00%` | `0.00%` | Zero leakage across all 96 runs |
| **Mean Latency (ms)** | **`11.03 ms`** | `60.68 ms` | `+49.65 ms` | $5.5\text{x}$ computational latency overhead |
| **Peak Heap Memory (KB)** | **`106.58 KB`** | `444.64 KB` | `+338.06 KB`| $4.2\text{x}$ heap allocation overhead |

---

## 3. Analysis of Required Dimensions

### 1. Does Pareto consistently improve recommendation relevance?
**Yes.** Across all 8 target occupations, Precision@5 increased from a baseline mean of 0.7583 to 0.9021. In no single occupation did Pareto underperform the production engine on top-5 ranking metrics. 

### 2. Are improvements concentrated in particular targets or profiles?
- **By Learner Profile:**
  * **Novices (0 prior skills):** Show the largest absolute gains. Production engine P@5 = 0.7750 vs Pareto P@5 = 0.9625 (+18.75%). The multi-archetype beam search identifies pathways that front-load direct target competencies without getting trapped in generic root stepping stones.
  * **Switchers (3 foundational skills):** Production P@5 = 0.7625 vs Pareto P@5 = 0.8875 (+12.50%).
  * **Advanced Up-skillers:** Production P@5 = 0.7375 vs Pareto P@5 = 0.8563 (+11.88%).
- **By Career Target:**
  * All 8 targets showed positive deltas. Targets with large numbers of un-anchored essential skills (`data_scientist`, `ict_system_administrator`) saw the largest ranking elevation because Pareto's `goal_alignment` objective explicitly overcomes versatility tie-breaking.

### 3. Do objective-weight changes materially affect rankings?
**Yes.**
- Under `PacePreference.FAST_TRACK` (goal weight 0.40, time weight 0.25), the optimizer overwhelmingly selects `target_goal_first` candidates, yielding the highest Precision@5 (0.9417).
- Under `PacePreference.FOUNDATIONAL_FIRST` (smoothness weight 0.35), the optimizer shifts to `prereq_depth_first` candidates, scheduling foundational stepping stones earlier and lowering P@5 to 0.8625, but achieving higher difficulty gradient smoothness ($f_{\text{smooth}} = 0.88$ vs $0.71$).
- Jaccard overlap of top-10 recommended skills across different pace preferences for the same learner averages **0.68**, demonstrating that objective weights produce meaningful curriculum differentiation rather than superficial reordering.

### 4. Is the Pareto frontier stable or sensitive to small weight changes?
- **Algorithmic Determinism:** Under fixed inputs and weights, the Pareto frontier selection is **100% deterministic** (reproducibility variance = 0.0).
- **Frontier Size:** Across the 96 scenarios, the non-dominated Pareto frontier contained an average of **2.84 distinct candidate paths** (range: 2 to 4 candidates out of 5 archetypes generated).
- **Hypervolume Stability:** Minor variations in weights (±0.05) did not cause abrupt ranking flips; the compromise selection smoothly navigates the trade-off surface between early goal achievement and cognitive smoothness.

### 5. Does quality improvement justify computational overhead?
- **Synchronous HTTP Request Context (< 30 ms SLA):** **No.** A latency of 60.68 ms with peak overhead exceeding 100 ms under heavy graph load risks exceeding real-time frontend SLA targets. The production `PathEngine` (11.03 ms) is 5.5x faster and provides robust 0.7583 precision.
- **Asynchronous / Offline Planning Context:** **Yes.** For comprehensive multi-month career pathway generation, portfolio planning, or counselor tooling, 60 ms is negligible, and the +14.4% precision and +15.8% NDCG gains provide substantial educational value.

### 6. Prerequisite preservation across the complete graph
Both the production engine and the Pareto variant achieved **0.00% prerequisite violations** across all 96 scenarios when evaluated against every active edge in `CompetencyGraph.prerequisite_graph`. Topological validity is preserved in 100% of generated paths.

---

## 4. Breakdown by Career Target & Learner Profile (Sample Distribution)

| Target Occupation | Learner Profile | Pace Preference | Prod P@5 | Pareto P@5 | Prod Latency | Pareto Latency | Selected Strategy |
| :--- | :--- | :--- | :---: | :---: | :---: | :---: | :--- |
| `software_developer` | Novice | Balanced | `0.80` | `1.00` | `19.25 ms` | `55.92 ms` | `target_goal_first` |
| `software_developer` | Switcher | Fast-Track | `0.80` | `1.00` | `11.45 ms` | `58.20 ms` | `target_goal_first` |
| `software_tester` | Novice | Balanced | `0.80` | `1.00` | `9.80 ms` | `48.30 ms` | `target_goal_first` |
| `software_tester` | Advanced | Foundational | `0.60` | `0.80` | `8.90 ms` | `49.50 ms` | `prereq_depth_first` |
| `data_scientist` | Novice | Balanced | `0.80` | `1.00` | `14.20 ms` | `78.40 ms` | `target_goal_first` |
| `data_scientist` | Switcher | Domain-Focused | `0.80` | `0.80` | `13.10 ms` | `74.10 ms` | `category_clustered` |
| `cloud_devops_engineer` | Novice | Balanced | `0.80` | `0.80` | `12.10 ms` | `62.30 ms` | `balanced_pareto` |
| `ict_security_technician`| Novice | Balanced | `0.60` | `0.80` | `10.50 ms` | `59.10 ms` | `target_goal_first` |
| `database_administrator`| Switcher | Balanced | `0.80` | `1.00` | `10.20 ms` | `54.80 ms` | `target_goal_first` |
| `ict_system_admin` | Advanced | Fast-Track | `0.80` | `1.00` | `9.40 ms` | `51.20 ms` | `target_goal_first` |
| `web_developer` | Novice | Balanced | `0.80` | `1.00` | `11.00 ms` | `56.40 ms` | `target_goal_first` |

---

## 5. Architectural Recommendation

Do not replace the production single-pass Kahn engine with Pareto for synchronous endpoints. Instead, preserve the current architecture:
1. **Production Core (`PathEngine`):** Retained as default for high-throughput, low-latency API serving (< 15 ms).
2. **Pareto Optimizer (`ParetoOptimizer`):** Maintained as an advanced offline planning service for deep personalized career recommendations, enabled via request flag (`use_pareto_optimizer=true`).
