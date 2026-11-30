# Recommendation Quality & Benchmark Results

**Date:** 2026-11-24  
**Evaluator:** `BenchmarkRunner` & `run_benchmarks.py`  
**Evaluation Scope:** 5 Curated Transition Personas  
**Policy:** Serving Configuration (Uncapped, Reviewed-Only Prerequisites, Essential-First, Max 3 Optional Skills)  

---

## 1. Aggregate Recommendation Metrics

| Metric | Serving Mode (`gap_first`) | Unlock-First | Versatility-First | Legacy Experiment (Inferred Edges, 50-step cap) |
|---|---:|---:|---:|---:|
| **Precision@5** | **0.2800** | 0.2800 | 0.2800 | 0.2000 |
| **Recall@5** | **0.2671** | 0.2671 | 0.2671 | 0.1886 |
| **nDCG@5** | **0.2581** | 0.2581 | 0.2581 | 0.2000 |
| **MAP** | **0.2736** | 0.2736 | 0.2709 | 0.2416 |
| **Essential Coverage** | **100.0%** | 100.0% | 100.0% | 93.33% |
| **Prereq Violations** | **0.0%** | 0.0% | 0.0% | 0.0% |
| **Curriculum Bloat Ratio** | **8.82x** | 8.82x | 8.82x | 9.38x |
| **Negative Control Leakage** | **0.0%** | 0.0% | 0.0% | 0.0% |
| **Mean Path Length** | **32.0 steps** | 32.0 steps | 32.0 steps | 35.2 steps |

---

## 2. Per-Persona Detailed Performance

### 1. `persona_frontend_to_fullstack` (Software Developer)
- **Target Occupation:** `http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1`
- **P@5:** 0.4000 | **Recall@5:** 0.4000 | **nDCG@5:** 0.3562 | **MAP:** 0.4000
- **Scheduled Steps:** 25 | **Essential Gaps Met:** 100% | **Catalog Matches:** 2

### 2. `persona_manual_qa_to_sdet` (Software Tester)
- **Target Occupation:** `http://data.europa.eu/esco/occupation/106f79e4-6264-45f1-9e7a-297435cd684b`
- **P@5:** 0.8000 | **Recall@5:** 0.6667 | **nDCG@5:** 0.7711 | **MAP:** 0.7500
- **Scheduled Steps:** 11 | **Essential Gaps Met:** 100% | **Catalog Matches:** 4

### 3. `persona_data_analyst_to_ml` (Data Scientist)
- **Target Occupation:** `http://data.europa.eu/esco/occupation/258e46f9-0075-4a2e-adae-1ff0477e0f30`
- **P@5:** 0.0000 | **Recall@5:** 0.0000 | **nDCG@5:** 0.0000 | **MAP:** 0.0465
- **Scheduled Steps:** 63 | **Essential Gaps Met:** 100% | **Catalog Matches:** 1
- *Diagnostic:* The top 5 steps prioritize high-versatility transversal scientific foundations (`speak different languages`, `perform project management`, `perform scientific research`) before mathematical modeling and data mining.

### 4. `persona_sysadmin_to_devops` (Cloud DevOps Engineer)
- **Target Occupation:** `http://data.europa.eu/esco/occupation/cc867bee-ab5c-427f-9244-f7a204d9574b`
- **P@5:** 0.0000 | **Recall@5:** 0.0000 | **nDCG@5:** 0.0000 | **MAP:** 0.0667
- **Scheduled Steps:** 25 | **Essential Gaps Met:** 100% | **Catalog Matches:** 4

### 5. `persona_helpdesk_to_security` (ICT Security Technician)
- **Target Occupation:** `http://data.europa.eu/esco/occupation/a44a1dc5-be08-4840-8bd5-770c4ac1ca6d`
- **P@5:** 0.2000 | **Recall@5:** 0.2687 | **nDCG@5:** 0.1633 | **MAP:** 0.1049
- **Scheduled Steps:** 36 | **Essential Gaps Met:** 100% | **Catalog Matches:** 3

---

## Codex independent reproduction · 24 November 2026

From the AI directory using the existing Python 3.13.7 virtual environment.

```powershell
.venv/Scripts/python.exe -B run_benchmarks.py --mode serving --output-dir .pytest_cache/codex-review/final-serving
.venv/Scripts/python.exe -B run_benchmarks.py --strategy unlock_first --output-dir .pytest_cache/codex-review/final-unlock
.venv/Scripts/python.exe -B run_benchmarks.py --strategy versatility_first --output-dir .pytest_cache/codex-review/final-versatility
.venv/Scripts/python.exe -B run_benchmarks.py --mode legacy_experiment --output-dir .pytest_cache/codex-review/final-legacy
```

| Mode | P@5 | Missing-essential R@5 | Relevant R@5 | nDCG@5 | MAP | Labelled essential coverage | Active-edge violations/checks | Mean steps |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Serving, gap first | 0.2800 | 0.2671 | 0.2233 | 0.2581 | 0.2736 | 100% | 0/0, unmeasured | 32.0 |
| Serving, unlock first | 0.2800 | 0.2671 | 0.2233 | 0.2581 | 0.2736 | 100% | 0/0, unmeasured | 32.0 |
| Serving, versatility first | 0.2800 | 0.2671 | 0.2233 | 0.2581 | 0.2709 | 100% | 0/0, unmeasured | 32.0 |
| Legacy experiment | 0.2000 | 0.1886 | 0.1533 | 0.2000 | 0.2416 | 93.33% | 0/79 | 35.2 |

The five ordered serving paths, including the prerequisite flags, matched the real FastAPI route under in-process ASGI dispatch. Separate graph checks examine every direct prerequisite of each scheduled step. Authored pair checks use only the labelled pairs whose two endpoints were scheduled. Their serving denominator was 5, with zero reversals. Neither denominator measures how complete the curated prerequisite graph is.

| Persona | P@5 | Missing-essential R@5 | nDCG@5 | AP | Steps | Resource matches |
|---|---:|---:|---:|---:|---:|---:|
| Frontend to full stack | 0.4000 | 0.4000 | 0.3562 | 0.4000 | 25 | 2 |
| Manual QA to SDET | 0.8000 | 0.6667 | 0.7711 | 0.7500 | 11 | 4 |
| Data analyst to ML | 0.0000 | 0.0000 | 0.0000 | 0.0465 | 63 | 1 |
| Sysadmin to DevOps | 0.0000 | 0.0000 | 0.0000 | 0.0667 | 25 | 4 |
| Helpdesk to security | 0.2000 | 0.2687 | 0.1633 | 0.1049 | 36 | 3 |

Precision uses a fixed denominator K. Missing-essential recall divides by the labelled missing essentials. Relevant-skill recall, nDCG and average precision use the broader authored relevant set. Aggregate ranking metrics weight each persona equally. The current implementation de-duplicates before computing rank metrics. All five reproduced serving paths were unique. AP is computed over the full returned path, and MAP averages those five AP scores. The negative controls leaked zero listed skills in this fixture. The exercise does not estimate leakage for the general population.

Fourteen of 160 scheduled steps matched the catalogue, or 8.75%. The resource denominator counts scheduled steps across persona paths. It does not count unique skill IDs, independently reviewed teaching materials or usable progression at the learner’s level.

Relevance performance reproduced at the historical serving baseline. The strategy-only ablation supplies no evidence of a top-five gain. The legacy comparison changes the cap and graph together. Population uncertainty, confidence intervals and claims of educational effectiveness are unsupported with five authored cases from one repository.


### Additional cross-checks

An independent computation over the ordered API skill IDs matched P@5 and P@10, both recall definitions, nDCG@5 and nDCG@10, and full-path AP for every persona. The rebuilt hierarchy has the same 2,017 relations, and all five ordered skills lists matched the existing dataset. The direct graph-derived numbers of unmet essential competencies were 22, 8, 60, 22 and 33. All 145 were present in the five full curricula. This is a consistency check against the ESCO requirements and configured thresholds.

All 25 paths across the five inferred-graph personas and five ordering strategies respected the active checks. Each run of the serial ASGI probe compared the full response path with its first run. The five source fingerprints, prerequisite seed, ordered URI digests, per-persona samples and BKT replay are recorded in [codex-benchmark-evidence.json](codex-benchmark-evidence.json).

One process loaded the AI lifespan in 1.829 seconds. The five-persona, 100-request warm serial ASGI probe measured p50 **11.08 ms**, p95 **14.16 ms** and p99 **15.83 ms**. It includes parsing, routing, computation and serialization, with synchronous worker dispatch and no live transport. These measurements do not represent a hosted service or a load-test percentile estimate.


A separate four-thread probe shared one `PathEngine` across 100 persona inputs. All results matched the corresponding serial plan. The Windows process working set rose from 57.6 MiB before graph loading to 107.2 MiB at load and 107.8 MiB after the probe. Peak was 107.9 MiB. The measured call-level p50/p95/p99 were 1.43/21.68/54.02 ms. This does not include transport or ingress queues.

