# PathGraph AI Lab

A local Gradio workspace for running the PathGraph AI code in this checkout. It uses the in-process recommendation engine and the local ESCO data. The main service can stay stopped.

## Install and launch

Use Python 3.11 or later. In Windows Command Prompt, start in the repository root. If `ai\.venv` is missing, create it with `python -m venv ai\.venv`.

Install the lab into the project environment once.

```bat
ai\.venv\Scripts\python.exe -m pip install -e ".\ai[dev]" -r ai\lab\requirements.txt
```

Launch it from the repository root using the same Python.

```bat
ai\.venv\Scripts\python.exe ai\lab\app.py
```

If your project environment is already activated, you can also run these commands from `ai/`.

```sh
python -m pip install -e ".[dev]" -r lab/requirements.txt
python lab/app.py
```

With the environment activated, `python ai/lab/app.py` also works from the repository root. Open [the local lab](http://127.0.0.1:7860). Use `--port 7861` if the default port is occupied. The lab binds to `127.0.0.1` and disables public sharing, Gradio analytics, and run history. No API keys or network access are required after setup.

The graph loads on the first browser visit and is cached per prerequisite mode. The default data path is `ai/data/processed/`. It must contain `occupations.json`, `skills.json`, and `occupation_skill_edges.json`. If they are absent, run `python scripts/build_dataset.py` from `ai/` with the raw ESCO files available, or point `PATHGRAPH_AI_PROCESSED_DATA_DIR` at an existing build. The dataset builder is a separate repository command that writes artifacts. The lab reads them.

The prerequisite seed is `knowledge/seeds/prerequisites.csv` by default. Use `PATHGRAPH_AI_SEEDS_DIR` to set its directory. The service setting `PATHGRAPH_AI_INCLUDE_INFERRED_PREREQUISITES` controls the initial mode. The UI can opt into inferred edges per run. For offline cosine review, use the precomputed `ai/data/processed/skills_embeddings.npz` or set `PATHGRAPH_AI_SKILLS_EMBEDDINGS_PATH`. No neural model download is needed. Restart the lab after replacing cached data artifacts.

## Workspaces

| Workspace | What it calls and shows |
| --- | --- |
| Create a learning plan | `LexicalResolver`, `SkillExtractor`, and `PathEngine.recommend`. Enter one skill per row with an optional self-reported level on the 0–1 scale. A blank level stays unknown. The gap table shows the effective proficiency, requirement and evidence weights, and priority. |
| Check skill recognition | Inspect normalized ESCO labels, matching status, confidence, lexical candidates, and accepted CV mentions. Confidence is a resolver score. Manual labels that are ambiguous or unmatched stay visible. |
| Explore skill prerequisites | Explore the real strict prerequisite layer of `CompetencyGraph`. Pan, zoom, and hover for node details. Arrows point from prerequisites to dependents. Graph diagnostics show the admitted edges and provenance, missing prerequisites, cycle checks, and a valid topological order when one exists. |
| Plan details & comparisons | View the production sequence with `PathEngine` reasons and gap coverage. The local `resource_catalog` supplies publisher links for covered skills. The repository’s `CandidatePathwayGenerator`, `MultiObjectivePathScorer`, and `ParetoOptimizer` compare alternative orders over the same scheduled skills. The optional `SkillGapAnalyzer` cosine review compares precomputed skill vectors separately. |
| Run system checks | Run `BenchmarkRunner` on the existing five curated personas, run the local labelled extraction and matching fixtures, or execute the focused existing test suite. Inspect case outcomes, latency, failures, repeatability, and the latest pipeline trace and configuration. |

Choose **Load example** to inspect the frontend developer benchmark inputs, then select **Generate learning plan**. Upload a UTF-8 `.txt` CV with `Skills: Git` to include extraction. Linked CV skills enter the scenario with unknown proficiency. A manual proficiency takes precedence for the same skill. Run it once with the default policy and again with inferred prerequisites enabled to inspect how the admitted edges affect the sequence.

### Try the adaptive assessment

Choose **Software Developer**, generate a baseline plan, and open **Demo skill assessment**. Answer one or more of the five questions and select **Submit assessment & adapt plan**. The results show the answer, its explanation, and the before and after mastery estimates. The workbench refreshes the ordered plan and shows a resource for the next step when the catalogue has one.

These questions use the default Bayesian Knowledge Tracing parameters for a session-scoped demo. Each question contributes evidence once per attempt. Select **Reset assessment history** to clear the scored answers and return to the plan based on manual entries and recognised CV skills. You can then try a different response history. The demo applies its estimates to Software Developer plans and keeps the public recommendation API’s self-report behaviour.

## CV handling

Uploads are capped at 400,003 bytes and the extractor accepts at most 100,000 characters by default. The lab reads the file from a private temporary cache and deletes the uploaded copy when it is consumed. Unsubmitted uploads are temporary and the cache is removed on normal shutdown. Plan refreshes keep recognised ESCO skill IDs in the current session. A new CV replaces those IDs. Use **Forget recognised CV skills** to clear them and then generate a new plan. Accepted terms can appear in the current session’s browser results. Use UTF-8 text exported from a CV for PDF or Word sources.

## Run tests

From `ai/`:

```sh
python -m pytest lab/tests -q
python -m pytest tests/unit/test_skill_extractor.py tests/unit/test_lexical_resolver.py tests/unit/test_path_safety.py -q
```

Run system checks runs the same local fixtures and core cases without writing the repository’s benchmark reports. The recommendation benchmark retains its 50-step cap. The plan builder starts with the service’s uncapped path. Evaluation compares ordered outputs across repetitions and excludes graph-load time from case latency. Ground-truth metrics describe agreement with the curated fixtures. Prerequisite metrics show their denominator and use `null` when no applicable graph steps or labelled pairs are available. In the execution trace, the PathEngine duration includes its gap-analysis stage.

## Known limits

- CV extraction handles explicit English ESCO mentions in plain text. The extractor returns linked mentions. Rejected spans and calibrated confidence are unavailable.
- Reviewed-only mode can have no admitted strict edges. Inferred edges are marked with their provenance and remain exploratory. Acyclicity applies to the graph actually loaded.
- Production ranking uses graph and gap signals. Embedding similarities are available only in offline review when its artifact is present. Candidate comparison uses the existing deterministic strategies, with objective scores and Pareto trade-offs.
- The recommendation endpoint supports ESCO occupations. Custom goals are unavailable. The curated catalog covers a small subset of ESCO skills. The available fixtures do not measure career ranking, generalization to real CVs, or learner outcomes.
