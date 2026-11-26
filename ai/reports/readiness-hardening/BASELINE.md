# Baseline System State & Pre-Hardening Measurements

**Date:** 2026-11-24  
**Target Repository:** `PathGraph` (`ai/`)  
**Active Git Branch:** `feat/ai-final-review`  
**Base Commit:** `df7a7e70cc2d0eff03e5b12ddd631af6b8d76097`  
**Environment:** Windows 11 Enterprise (10.0.26300), Python 3.13.7 (CPython 64-bit), pytest 9.1.1  

---

## 1. Historical Audit Findings (20 November 2026)

The initial audit assigned PathGraph AI an overall Production Readiness of **4/10 (Provisional)** and identified critical structural and semantic limitations across fifteen key dimensions:

1. **Prerequisite Gaps:** 0 reviewed instructional prerequisite edges active in the default serving graph.
2. **Serving vs. Benchmark Discrepancy:** Benchmark engine capped paths at 50 steps and included inferred edges, while the serving route operated uncapped with only reviewed edges.
3. **Proficiency Corruption:** Unspecified or null proficiency claims defaulted to 0.5, treating unassessed mentions as baseline competence.
4. **Weak Early Ranking:** Mean P@5 = 0.2800 and nDCG@5 = 0.2581 across five authored evaluation personas.
5. **Resource Scarcity:** Catalog contained only 5 canonical tutorials, yielding 1/160 match across pilot curriculum steps.
6. **Fragile UI & Tests:** Outdated Gradio selectors in smoke suites and edge cases with whitespace-only skill labels causing silent diagnostic drops.
7. **Windows Execution Boundaries:** Windows sandbox networking blocks local socket listeners (`socketpair` and TCP loopback require unsandboxed execution or ASGI in-process dispatch).

---

## 2. Pre-Hardening Verification and Baseline Checksums

All input data artifacts and seed files were verified via SHA-256 checksums to ensure reproducible execution:

| Artifact Path | SHA-256 Checksum | Record Count |
|---|---|---:|
| `data/processed/occupations.json` | `af38fc44aa72cea2e64ce529a9d2060dfbe72ae12dd9ae96e4152c0d9f1b8759` | 96 Tier 1 core occupations |
| `data/processed/skills.json` | `d91ec75d8f6d34e5821c7d2e6614e6f42847d368047c40c3bebdcad93e27cc4d` | 13,939 unique ESCO skills |
| `data/processed/occupation_skill_edges.json` | `fecdc04c68de78983a81b4971f13e824a49fb8f138a6597a20771dcbe8dbdf12` | 2,752 requirements |
| `data/processed/skill_hierarchy.json` | `11901c85b58a7e3c0bda9c2cc448c99837dc8474a9ea0484c888c2fd87cd5d4f` | Hierarchy DAG |
| `data/processed/skill_associations.json` | `1472b1b2dda23f186f516244864a195453b9ddc693d72cbe807d7cfe22cc8e1e` | Skill associations |
| `../knowledge/seeds/prerequisites.csv` | `e2b453b8a98616e43409c4bbb4f38ecf7440efd7300bb02f60f1ebc907b38b58` | 125 candidate edges |
| `src/pathgraph_ai/data/calibrated_bkt_params.json` | `1505d4b36d9b5072d3d956e0465f61f59fce5137f38d6ff8b5cc23c7414124c5` | 13,939 skill priors |

---

## 3. Starting Test Baseline

- **Total Test Cases:** 480 test cases across `tests/unit`, `tests/graph`, `tests/integration`, and `lab/tests`.
- **Pre-existing Failure Modes:** `contracts/ai.openapi.yaml` discrepancy (defaulted proficiency to 0.5 in spec vs. null in implementation).
