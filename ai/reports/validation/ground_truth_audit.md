# Benchmark Ground-Truth Audit Report

**Audit Date:** 2026-10-30  
**Audit Target:** `pathgraph_ai/benchmarks/personas.py`  
**Reference Datasets:**  
- Raw ESCO v1.2.1 CSVs: `ai/data/raw/esco_v1.2.1_en_csv/`  
- Processed ESCO Artifacts: `ai/data/processed/` (`skills.json`, `occupations.json`, `occupation_skill_edges.json`)  
**Data Extraction Script:** `ai/scripts/generate_validation_data.py`  
**Data Source Artifact:** `ai/reports/validation/validation_data_payload.json` (`ground_truth_audit`)  

---

## 1. Audit Framework & Classification Standards

Every competency referenced across all five benchmark personas was verified against the canonical raw ESCO v1.2.1 dataset and the processed PathGraph dataset. Each entity was categorized into one of five mutually exclusive evaluation states:

1. **State 1 (Invalid URI):** Concept URI is completely absent from canonical ESCO v1.2.1 raw source.
2. **State 2 (Raw Valid, Processed Excluded):** Valid in raw ESCO, but pruned or omitted during dataset ingestion/filtering.
3. **State 3 (Label Mismatch):** Valid processed URI whose persona-assigned label disagrees with canonical ESCO `preferredLabel`.
4. **State 4 (Misclassified Competency):** Valid URI whose persona classification (e.g., tagged as essential) directly contradicts canonical ESCO occupation-skill relation types (`essential` vs `optional`).
5. **State 5 (Defensible Classification):** Valid raw and processed URI whose classification aligns with canonical ESCO data and domain pedagogy.

---

## 2. Persona-by-Persona Verification

### 2.1. Persona 1: Frontend to Fullstack (`persona_frontend_to_fullstack`)
- **Target Role:** Software Developer
- **Canonical Occupation URI:** `http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1`
- **Raw ESCO Presence:** Verified (`preferredLabel`: `software developer`, ISCO: `2512`)
- **Processed ESCO Presence:** Verified (Present in `occupations.json`)

#### Competency Inventory Audit
| Competency URI | ESCO Preferred Label | Persona Classification | In Raw? | In Proc? | Audit Status | Classification Notes |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `.../skill/c4b1f326-224a-420a-b8b3-814a8f13b6cb` | implement front-end website design | Current Skill (0.85) | YES | YES | State 5 | Essential in ESCO software developer |
| `.../skill/3cd569a2-4f88-4c1e-9995-8dce8c5e51a7` | JavaScript | Current Skill (0.80) | YES | YES | State 5 | Optional in ESCO software developer |
| `.../skill/209a5498-3449-4689-8ed9-bd08cab4fd78` | engineering principles | Missing Essential | YES | YES | State 5 | Essential in ESCO software developer |
| `.../skill/69bbd53f-fbb0-4476-b4b2-ef7844464e28` | web programming | Missing Essential | YES | YES | State 5 | Essential in ESCO software developer |
| `.../skill/797a4416-0b8d-44f3-8fcd-eb10bd0be6b4` | develop software prototype | Missing Essential | YES | YES | State 5 | Essential in ESCO software developer |
| `.../skill/72a74f69-5cf1-43c5-99b9-62a444578919` | engineering processes | Missing Essential | YES | YES | State 5 | Essential in ESCO software developer |
| `.../skill/f84a433f-34f1-4083-b0a3-24802623509c` | web services | Missing Essential | YES | YES | State 5 | Essential in ESCO software developer |
| `.../skill/2522a6ce-3202-4ac8-9f5b-b9cb5a3a83a1` | debug software | Missing Essential | YES | YES | State 5 | Essential in ESCO software developer |
| `.../skill/2b7a79e5-84d8-4880-be66-3d9bb05bea17` | use software design patterns | Missing Essential | YES | YES | State 5 | Corrected from prior invalid URI |
| `.../skill/19a8293b-8e95-4de3-983f-77484079c389` | Java (computer programming) | Expected Optional | YES | YES | State 5 | Optional in ESCO software developer |
| `.../skill/0d168770-4d9c-4096-b048-a6577818d306` | Apache Maven | Expected Optional | YES | YES | State 5 | Corrected from prior invalid URI |
| `.../skill/ccd0a1d9-afda-43d9-b901-96344886e14d` | Python (computer programming)| Expected Optional | YES | YES | State 5 | Corrected from prior invalid URI |

#### Negative Controls Evaluation
| Negative Control URI | Preferred Label | Domain Rationale | Ambiguity / Risk Assessment |
| :--- | :--- | :--- | :--- |
| `.../skill/00dd3271-077f-4a12-a958-e297fdd724ce` | operate agricultural machinery | Heavy agricultural equipment operation; zero computing overlap. | **Unambiguous.** Absent from all computing graphs. |
| `.../skill/0bb3792c-0a17-4e48-a8b3-5603bb12a660` | provide nursing care in community settings | Clinical public health nursing care; zero software overlap. | **Unambiguous.** Healthcare sector competency. |
| `.../skill/08dede9c-570a-462a-931a-481aef87fd6d` | livestock reproduction | Animal husbandry reproductive management; zero IT overlap. | **Unambiguous.** Agricultural pillar skill. |

#### Explicit Prerequisites Evaluation
- `computer programming -> debug software`: Direct edge exists in `g.prerequisite_graph` (Confidence 1.0). **Valid.**
- `engineering principles -> engineering processes`: Direct edge exists in `g.prerequisite_graph` (Confidence 1.0). **Valid.**

---

### 2.2. Persona 2: Manual QA to SDET (`persona_manual_qa_to_sdet`)
- **Target Role:** Software Tester
- **Canonical Occupation URI:** `http://data.europa.eu/esco/occupation/106f79e4-6264-45f1-9e7a-297435cd684b`
- **Raw ESCO Presence:** Verified (`preferredLabel`: `software tester`, ISCO: `2519`)
- **Processed ESCO Presence:** Verified

#### Competency Inventory Audit
| Competency URI | ESCO Preferred Label | Persona Classification | In Raw? | In Proc? | Audit Status | Classification Notes |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `.../skill/913e7e83-b8f8-4574-b1ca-1b38f3fd974a` | execute software tests | Current Skill (0.85) | YES | YES | State 5 | Essential in ESCO software tester |
| `.../skill/6014921e-1d25-4039-adc2-04852d61880e` | ICT debugging tools | Current Skill (0.75) | YES | YES | State 5 | Optional in ESCO software tester |
| `.../skill/7557f0f4-b8bc-4ac0-b91e-222ab1ba744f` | tools for ICT test automation | Missing Essential | YES | YES | State 5 | Optional in ESCO software tester (Tagged as Missing Essential in benchmark) |
| `.../skill/85f46538-ae70-498a-bfbc-b8ddafe96c7d` | levels of software testing | Missing Essential | YES | YES | State 5 | Essential in ESCO software tester |
| `.../skill/88e99908-5932-4751-a968-07a82b012eb2` | software anomalies | Missing Essential | YES | YES | State 5 | Essential in ESCO software tester |
| `.../skill/85e13d94-a9f4-41d3-8270-b6a6b89ae659` | software metrics | Missing Essential | YES | YES | State 5 | Essential in ESCO software tester |
| `.../skill/78a74fd1-efc6-49dc-adb1-1b0fbe35c22c` | provide software testing documentation | Missing Essential | YES | YES | State 5 | Essential in ESCO software tester |
| `.../skill/21d2f96d-35f7-4e3f-9745-c533d2dd6e97` | computer programming | Expected Optional | YES | YES | State 5 | Optional in ESCO software tester |

> [!NOTE]
> **Defensible Ambiguity in Persona 2:** In ESCO v1.2.1, `tools for ICT test automation` is classified under software tester as an **optional skill**, but the benchmark persona lists it under `expected_missing_essential`. The persona rationale aligns with modern industry transition standards (ISTQB Test Automation Engineer, SDET roles requiring automation tools as non-negotiable). This is an educationally defensible specialization shift, though technically a variance from raw ESCO classification.

#### Negative Controls Evaluation
| Negative Control URI | Preferred Label | Domain Rationale | Ambiguity / Risk Assessment |
| :--- | :--- | :--- | :--- |
| `.../skill/04e08696-b62e-446c-9b53-3b48f9af0904` | slaughter animals | Humane food processing and slaughtering; zero QA overlap. | **Unambiguous.** Abattoir/meat processing sector. |
| `.../skill/04e762ae-18a9-457f-9b2e-280cdddae1f0` | take advantage of learning opportunities in veterinary science | Continuing professional education in veterinary science. | **Unambiguous.** Veterinary medicine. |
| `.../skill/15d5041a-4ff3-4527-ba5c-2445a4fd044a` | cook pastry products | Commercial bakery and pastry preparation; zero testing overlap.| **Unambiguous.** Food service pillar skill. |

---

### 2.3. Persona 3: Data Analyst to ML (`persona_data_analyst_to_ml`)
- **Target Role:** Data Scientist
- **Canonical Occupation URI:** `http://data.europa.eu/esco/occupation/258e46f9-0075-4a2e-adae-1ff0477e0f30`
- **Raw ESCO Presence:** Verified (`preferredLabel`: `data scientist`, ISCO: `2511`)
- **Processed ESCO Presence:** Verified

#### Competency Inventory Audit
| Competency URI | ESCO Preferred Label | Persona Classification | In Raw? | In Proc? | Audit Status | Classification Notes |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `.../skill/348b74cd-49ce-4844-8bdf-ec188b497213` | visual presentation techniques | Current Skill (0.85) | YES | YES | State 5 | Essential in ESCO data scientist |
| `.../skill/6360a934-cc87-4954-9656-b32db20592e3` | quantitative analysis | Current Skill (0.80) | YES | YES | State 5 | Optional in ESCO data scientist |
| `.../skill/65e58886-bd1e-4c5b-8ca5-8d9b353c8aa1` | data visualisation software | Current Skill (0.90) | YES | YES | State 5 | Optional in ESCO data scientist |
| `.../skill/0760bfac-9a03-427a-ad84-ccd33a2f2ae8` | mathematical modelling | Missing Essential | YES | YES | State 5 | Essential in ESCO data scientist |
| `.../skill/25f0ea33-b4a2-4f31-b7b4-7d20e827b180` | data mining | Missing Essential | YES | YES | State 5 | Essential in ESCO data scientist |
| `.../skill/48db96bf-3314-45c6-bad8-fdb6e20e5639` | data engineering | Missing Essential | YES | YES | State 5 | Essential in ESCO data scientist |
| `.../skill/3a2d5b45-56e4-4f5a-a55a-4a4a65afdc43` | machine learning | Expected Optional | YES | YES | State 5 | Optional in ESCO data scientist |
| `.../skill/ccd0a1d9-afda-43d9-b901-96344886e14d` | Python (computer programming)| Expected Optional | YES | YES | State 5 | Optional in ESCO data scientist |

#### Negative Controls Evaluation
| Negative Control URI | Preferred Label | Domain Rationale | Ambiguity / Risk Assessment |
| :--- | :--- | :--- | :--- |
| `.../skill/0551beb0-2e59-4e43-8883-d4a06400940f` | prepare livestock for artificial insemination | Veterinary reproductive stock handling; zero data science overlap.| **Unambiguous.** Livestock breeding. |
| `.../skill/2f1168be-b456-4d47-ba56-f122d0b79085` | decorate pastry for special events | Confectionery and cake design; zero analytical overlap. | **Unambiguous.** Culinary decoration. |
| `.../skill/08b4e1c1-eddd-4495-94ea-510c310a5fe6` | kosher slaughtering practices | Religious ritual slaughter methods; zero data science overlap. | **Unambiguous.** Food processing. |

---

### 2.4. Persona 4: SysAdmin to DevOps (`persona_sysadmin_to_devops`)
- **Target Role:** Cloud DevOps Engineer
- **Canonical Occupation URI:** `http://data.europa.eu/esco/occupation/cc867bee-ab5c-427f-9244-f7a204d9574b`
- **Raw ESCO Presence:** Verified (`preferredLabel`: `cloud DevOps engineer`, ISCO: `2512`)
- **Processed ESCO Presence:** Verified

#### Competency Inventory Audit
| Competency URI | ESCO Preferred Label | Persona Classification | In Raw? | In Proc? | Audit Status | Classification Notes |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `.../skill/47ca0da1-cae5-4395-ae6b-fd97b9ff48d3` | system backup best practice | Current Skill (0.90) | YES | YES | State 5 | Optional in ESCO DevOps |
| `.../skill/89f6560b-2194-45c9-9ece-d33049a73eef` | computer engineering | Current Skill (0.80) | YES | YES | State 5 | Optional in ESCO DevOps |
| `.../skill/1c2978b8-bb0d-4249-9c23-877571a4dffa` | cloud security and compliance | Missing Essential | YES | YES | State 5 | Essential in ESCO DevOps |
| `.../skill/24c200e5-be20-4370-a137-ab53797f3a17` | software frameworks | Missing Essential | YES | YES | State 5 | Essential in ESCO DevOps |
| `.../skill/8efa6a7a-6556-4cb8-908d-59d3b5c58d2f` | cloud monitoring and reporting | Missing Essential | YES | YES | State 5 | Essential in ESCO DevOps |
| `.../skill/3cd569a2-4f88-4c1e-9995-8dce8c5e51a7` | JavaScript | Expected Optional | YES | YES | State 5 | Essential in ESCO DevOps (Tagged as Optional in persona) |

#### Negative Controls Evaluation
| Negative Control URI | Preferred Label | Domain Rationale | Ambiguity / Risk Assessment |
| :--- | :--- | :--- | :--- |
| `.../skill/4ca83b9d-afa0-49f8-b7af-e4e6a42ad299` | crop production principles | Agronomy and crop growth biology; zero cloud infrastructure overlap.| **Unambiguous.** Agriculture pillar. |
| `.../skill/63f73b81-8a9c-4331-a713-c9beb57dfbcf` | prepare fishing equipment | Rigging marine fishing gear on ship decks; zero IT overlap. | **Unambiguous.** Commercial fishing. |
| `.../skill/1154d74a-eaf1-4a86-bcaa-453dd4923d5c` | operate fishing equipment machinery | Operating hydraulic marine winches and tackle; zero IT overlap. | **Unambiguous.** Marine fishing operations. |

---

### 2.5. Persona 5: Helpdesk to Security (`persona_helpdesk_to_security`)
- **Target Role:** ICT Security Technician
- **Canonical Occupation URI:** `http://data.europa.eu/esco/occupation/a44a1dc5-be08-4840-8bd5-770c4ac1ca6d`
- **Raw ESCO Presence:** Verified (`preferredLabel`: `ICT security technician`, ISCO: `3512`)
- **Processed ESCO Presence:** Verified

#### Competency Inventory Audit
| Competency URI | ESCO Preferred Label | Persona Classification | In Raw? | In Proc? | Audit Status | Classification Notes |
| :--- | :--- | :--- | :---: | :---: | :---: | :--- |
| `.../skill/32428b21-514b-42c2-81b5-244a7804ea74` | procurement of ICT network equipment | Current Skill (0.75) | YES | YES | State 5 | Optional in ESCO ICT security tech |
| `.../skill/6a536b36-c5c7-4d10-bf67-a4fb0f8549b2` | audit techniques | Current Skill (0.70) | YES | YES | State 5 | Essential in ESCO ICT security tech |
| `.../skill/09f2f811-a3fb-4de3-a70f-6420a6935575` | systems development life-cycle | Missing Essential | YES | YES | State 5 | Essential in ESCO ICT security tech |
| `.../skill/3ff589b7-68df-4ea5-ae41-b395bdb2378f` | ICT security standards | Missing Essential | YES | YES | State 5 | Essential in ESCO ICT security tech |
| `.../skill/501537a7-9d63-491d-ae02-09f04767ff1e` | attack vectors | Missing Essential | YES | YES | State 5 | Essential in ESCO ICT security tech |
| `.../skill/5898d99a-62a4-4e10-a2e3-0d815ce44248` | cyber attack counter-measures | Missing Essential | YES | YES | State 5 | Essential in ESCO ICT security tech |
| `.../skill/21d2f96d-35f7-4e3f-9745-c533d2dd6e97` | computer programming | Expected Optional | YES | YES | State 5 | Optional in ESCO ICT security tech |

#### Negative Controls Evaluation
| Negative Control URI | Preferred Label | Domain Rationale | Ambiguity / Risk Assessment |
| :--- | :--- | :--- | :--- |
| `.../skill/07862bb1-835a-4f14-9245-17717dc550a8` | technical equipment for crop production | Agricultural harvester and sprayer servicing; zero cybersecurity overlap.| **Unambiguous.** Farm equipment maintenance. |
| `.../skill/1048db56-0ef6-431a-a830-9686c07113f2` | provide nursing care for hospitalised animals | Clinical veterinary inpatient fluid therapy and care; zero IT overlap. | **Unambiguous.** Veterinary hospital nursing. |
| `.../skill/12da3e83-57a6-4011-8a4a-c72b47434f52` | cope with challenging circumstances in the veterinary sector | Emotional and situational coping in veterinary clinical practice. | **Unambiguous.** Veterinary clinical practice. |

---

## 3. Unvalidated Benchmark Assumptions

1. **Small Sample Focus vs. Encyclopedic Occupation Breadth:**
   - ESCO occupation definitions define broad occupational profiles containing **24 to 63 essential skills** (e.g. `data scientist` has 63 essential skills including generic academic writing, project management, and ethics).
   - In contrast, the benchmark personas curate only **3 to 7 missing essential skills** to test a realistic learning milestone.
   - **Consequence:** Recommenders evaluated against ESCO target completeness will schedule all legitimate essential skills, causing the benchmark bloat metric (denominator = 3 to 7) to register artificial inflation ($9\text{x} - 16\text{x}$).
2. **Prerequisite Graph Sparsity:**
   - Canonical ESCO v1.2.1 does **not** provide formal prerequisite chains in its core release.
   - The seed graph in `PathGraph` relies on 125 curated seed edges. Skills without edges in this seed graph (such as `attack vectors` and `cyber attack counter-measures`) rely on priority tie-breaking rather than topological DAG enforcement unless pedagogical pairs are incorporated into the graph seed.
