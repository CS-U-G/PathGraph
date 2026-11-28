# PathGraph two-track v1

The learner chooses **AI Engineer** or **Full-Stack Developer** in the Gradio workbench. FastAPI advertises the same featured careers at `/health`. Existing canonical ESCO occupations remain loadable by ID.

| Career | Target ID | Curriculum |
| --- | --- | --- |
| AI Engineer | `http://data.europa.eu/esco/occupation/35553663-deab-4d9a-bf22-15c1625d28e8` | Python, linear algebra, probability, statistics, data handling, machine learning, evaluation, deep learning, serving and deployment |
| Full-Stack Developer | `pg:career/full-stack-developer` | Front end, server-side development, databases, testing and deployment. `target.stack` accepts `javascript-node` or `python-django`. The default is JavaScript and Node.js. |

The two source records contribute a union of 157 canonical concepts alongside the existing computing overlay. Web Developer supplies source links for the full-stack profile. The profile defines which competencies are essential. The base ESCO occupation and its relations remain available.

The planner keeps ESCO requirements, skill associations and instructional prerequisites distinct. Hard edges constrain eligibility. Advisory edges carry provenance and a rationale. Hard edges need two distinct evidence bases and a language- or concept-level prerequisite. Internal bases are labeled machine-authored. A citation counts only after an explicit dependency has been verified and the fetch timestamp, HTTP status and page title have been recorded. Programming fundamentals gate Data structures and Object-oriented programming. The first-language group presents Python, JavaScript, and Java as practice choices. The target and stack supply the default, and confirmed learner evidence can select a different option.

The roadmap display groups are Confirm first, Core path and Additional ESCO requirements. Each step names a hard prerequisite when one is present. The Gradio interface describes machine-authored evidence as Suggested order. Confirm supplies the learner’s proficiency, and Skip removes the claim from the plan inputs. A confirmed skill can remove a gap or unlock its dependents. The graph shows selected hard prerequisites for the chosen stack alongside the ordered plan.

Paths for which optional recommendation suggestions are enabled use MiniLM from local files. Place the ONNX weights and tokenizer at the paths in `ai/models/all-MiniLM-L6-v2/pathgraph-model.json`, then set `PATHGRAPH_AI_LOCAL_MINILM_ENABLED=true`. The model revision and file hashes are pinned. When the files are absent, the API uses lexical matching. Suggested IDs require confirmation and never carry the submitted proficiency. The default API configuration is lexical.

The offline resource candidates are in `knowledge/resources/candidates.csv`. Featured plans only serve verified catalogue rows. `python scripts/verify_catalog.py --fetch` records successful HTTPS HTTP 200 HTML page titles in the serving catalogue. Candidate rows remain unverified until that check succeeds.

The [evaluation delta](DELTA.md) records the branch baseline, the ordering changes and the measured results. The readable review sheet lists every hard pair first, then the R6A demotions and other advisory pairs. It lists applicable tracks and combines shared pairs. The workbook gives the hard and demoted pairs a check hint and keeps verdicts blank. Author verdicts are attributed to the author. The separate course-signal audit records evidence without changing edge tiers. The AI roadmap puts ESCO-only essential items in an Additional ESCO requirements stage after the core path.
