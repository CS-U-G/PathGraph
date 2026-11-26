# PathGraph AI Recommendation Service

The PathGraph AI Service is an independent, CPU-only, fault-tolerant recommendation engine for computing and IT career learning paths. It implements the `POST /v1/recommendations` contract defined in `contracts/ai.openapi.yaml`.

## Core Capabilities

1. **ESCO Taxonomy Grounding**: Grounds career targets and skill proficiencies in ESCO v1.2.1.
2. **Four-Layer Competency Graph**:
   - Occupation-skill requirements (`essential`, `optional`)
   - Skill taxonomy hierarchies (ISCED-F and SKOS broader/narrower)
   - Skill associative relations
   - Pedagogical learning prerequisites (`PREREQUISITE_OF` DAG)
3. **Skill Extraction and Resolution**. The text endpoint identifies explicit English ESCO mentions. The recommendation endpoint resolves canonical IDs, labels, aliases, and close spelling variants.
4. **Deterministic Path Engine**. Gap-weighted ordering follows reviewed strict prerequisites and gives essential skills priority. The service returns the full plan, with up to three optional target skills by default.
5. **Curated Resources**. A small local catalog links selected ESCO skills to publisher tutorials.

## Architecture & Dependencies

- **Runtime**: Python 3.11+ (CPython 3.13)
- **Framework**: FastAPI + Pydantic v2
- **Serving Dependencies**: `pip install .[serve]`
  - Lightweight runtime containing `fastapi`, `uvicorn`, `networkx`, `rapidfuzz`, `onnxruntime`, `tokenizers`.
  - **Does NOT install PyTorch** (keeps serving image lightweight and fast).
- **Build / Offline Dependencies**: `pip install .[build]`
  - Used by the offline embedding precomputer. `build_embeddings.py` and `export_onnx.py` are placeholders, not working entry points.
  - **Strictly CPU-only PyTorch**: Prevents pulling the default 2.5GB+ CUDA binary wheel.

### Running locally

From `ai/`, use CPython 3.13 with the tested serving and test constraints. Build the processed ESCO files from the checked-in raw release if the processed directory lacks `skills.json`, `occupations.json`, or `occupation_skill_edges.json`.

```bash
python -m pip install -c requirements.txt -e ".[serve,dev]"
python scripts/build_dataset.py
python -m pytest -q
python -m pathgraph_ai.api
```

The server exposes interactive documentation at `/docs` and emits structured JSON service events. The `PATHGRAPH_AI_` settings prefix controls the bind address, processed data directory, seed directory, logging level, and curriculum policy.

## Implemented pipeline

```mermaid
flowchart LR
    A[ESCO CSV + prerequisite seed] --> B[Dataset builder]
    B --> C[Processed taxonomy]
    C --> D[CompetencyGraph]
    E[Manual skills or plain-text CV] --> F[LexicalResolver + SkillExtractor]
    F --> G[Canonical learner evidence]
    D --> H[GapAnalyser]
    G --> H
    H --> I[PathEngine]
    D --> I
    I --> J[Prerequisite validation + explanation]
    J --> K[FastAPI recommendation]
    K --> L[Independent Gradio lab]
    M[Offline embedding precompute] --> N[Versioned NPZ vectors]
    N --> L
```

| Responsibility | Implementation | Runtime role |
| --- | --- | --- |
| ESCO ingestion and preprocessing | `src/pathgraph_ai/pipelines/` | Offline build of packaged JSON data |
| Skill linking and CV mentions | `src/pathgraph_ai/adapters/` | Startup-built lexical indexes; CV extraction is explicit-mention only |
| Graph and prerequisite policy | `src/pathgraph_ai/domain/` | Four graph layers; only admitted strict prerequisite edges constrain paths |
| Gap analysis and path planning | `src/pathgraph_ai/recommenders/` | Deterministic CPU recommendation path |
| API and health check | `src/pathgraph_ai/api/` | FastAPI contract and startup-managed graph/resolver |
| Embedding experiments | `src/pathgraph_ai/embeddings/`, `src/pathgraph_ai/pipelines/precompute_embeddings.py` | Offline-only semantic review; does not change production recommendations |
| Test workbench | `lab/` | Independent Gradio UI that calls the real package and labelled fixtures |

The lab and service share the production resolver, graph and path engine. Neural inference, learner-outcome models, OCR, and generalized CV understanding are not production capabilities. Existing authored fixtures support regression checks but do not establish population-level accuracy.

| Setting | Default | Effect |
| --- | --- | --- |
| `PATHGRAPH_AI_PROCESSED_DATA_DIR` | `ai/data/processed` | Load the processed English ESCO release. |
| `PATHGRAPH_AI_HOME` | Source checkout root, or current working directory for an installed package | Set the AI data root explicitly when running an installed wheel outside the checkout. Individual raw/processed directory settings can still override it. |
| `PATHGRAPH_AI_SEEDS_DIR` | `knowledge/seeds` | Read `prerequisites.csv` when present. |
| `PATHGRAPH_AI_INCLUDE_INFERRED_PREREQUISITES` | `false` | Opt in to enforcing inferred strict edges for experiments. The default requires a reviewer and evidence source on strict manual or validated edges. |
| `PATHGRAPH_AI_MAX_OPTIONAL_SKILLS` | `3` | Budget for optional target skills. Prerequisites for selected skills may add steps. |
| `PATHGRAPH_AI_ALLOW_FUZZY_MATCHING` | `true` | Allow spelling-variant resolution for submitted labels. Turn off for exact labels and aliases only. |
| `PATHGRAPH_AI_MAX_CV_CHARS` | `100000` | Maximum decoded text length. File decoding and HTTP body-size limits belong at ingress. |

### API flow

1. Submit decoded text as `{"text": "..."}` to `POST /api/v1/skills/extract`. Use the returned ESCO URIs as proposed mentions and confirm them with the learner.
2. Submit confirmed skills and the target occupation to `POST /v1/recommendations`. Supply a proficiency from 0 to 1 when the learner provides an estimate. Omitted or null proficiency stays unknown and cannot satisfy a requirement. Conflicting scores for one URI use the lower score.
3. Send ordered step URIs as `{"skill_uris": [...]}` to `POST /api/v1/resources/recommendations`. The response includes curated resources in path order and the URIs for which the catalog has no resource.

`POST /v1/recommendation-plan` accepts the same learner request. Use `next_steps` for up to five currently eligible options and `curriculum.learning_path` for the complete sequence. `blocked_by` maps scheduled skills to their unmet prerequisites. A zero `prerequisite_edges_checked` means the curriculum had no admitted prerequisite edges to check. A null `resource` indicates a catalogue gap.

Both recommendation endpoints accept up to 50 entries in `learner.skills` by default. Set `PATHGRAPH_AI_MAX_SKILLS_PER_REQUEST` and restart the service to change the limit. Duplicate and unresolved claims count toward it. An oversized list of valid claims returns HTTP 422 with `VALIDATION_ERROR` on `learner.skills`.

Set `PATHGRAPH_AI_NEXT_STEP_POLICY=occupation-gap-v1` and restart FastAPI or Gradio to evaluate the experimental study-now ranking. The `occupation-text-gap-v1` experiment runs the same ranking without ESCO reuse and frequency. Set the policy to `serving-v1` or remove the variable and restart to restore serving order. Prerequisite admission is controlled separately. See the [recommendation quality report](reports/readiness-hardening/CODEX-RECOMMENDATION-QUALITY.md) for replay and blinded review commands.

The separate gap endpoint compares canonical URIs. Direct sequencing at `POST /api/v1/learning-path/generate` accepts an optional `user_skill_uris` list of already possessed skills. It expands missing strict prerequisites and rejects unknown URIs.

Run `python run_benchmarks.py --output-dir reports/local-benchmark` to evaluate the serving configuration. The `--mode legacy_experiment` option reproduces the historical configuration with inferred dependencies and a 50-step cap. Use `--strategy` to evaluate an alternative ordering on the same personas.

### Offline models

To install the CPU-only build of PyTorch and ensure CUDA binaries are never pulled:

```bash
# 1. Install CPU-only PyTorch from the official PyTorch CPU wheel index:
pip install torch --index-url https://download.pytorch.org/whl/cpu

# 2. Install build dependencies using the extra index:
pip install .[build] --extra-index-url https://download.pytorch.org/whl/cpu
```

See the [engineering report](reports/engineering-upgrade/README.md) for the paired results, and the [model evaluation](reports/engineering-upgrade/models.md) for pinned offline experiments.

To produce embeddings for offline semantic review, install the build extra and run the actual precomputer. Reuse is opt-in and requires an immutable model commit; the cache key includes that revision, serialized ESCO content, serializer settings, and batch size. Changed inputs or a corrupt archive trigger regeneration.

```bash
python -m pip install -c requirements.txt -e ".[build]"
python -m pathgraph_ai.pipelines.precompute_embeddings \
  --entity-type skills \
  --model-revision <immutable-hugging-face-commit> \
  --reuse-existing
```

### Render deployment

The API image builds from the repository root so it can package the reviewed prerequisite seed alongside the `ai/` module. To use the included Blueprint, select `ai/render.yaml` as its Blueprint path. It configures the Dockerfile at `ai/Dockerfile`, repository-root build context, production environment, and `/health` check. The container builds the processed ESCO files into the image; it does not download a model or write learner data to persistent storage. Render's runtime `PORT` is honored automatically.

For a local image build from the repository root:

```bash
docker build -f ai/Dockerfile -t pathgraph-ai .
docker run --rm -p 10000:10000 -e PORT=10000 pathgraph-ai
```

The service uses the deterministic lexical resolver and CPU graph planner. Embedding review is optional and requires the corresponding precomputed artifact; it is not part of the request path. Runtime-generated files are disposable. Render's Free web service has 512 MB RAM, 0.1 CPU, spins down after inactivity, and has an ephemeral filesystem, so verify peak process memory on the target plan before using it for sustained traffic. The Free plan is intended for evaluation rather than production.

The raw ESCO directory is resolved from the source checkout root during development. Installed packages should set `PATHGRAPH_AI_HOME` (or `PATHGRAPH_AI_RAW_DATA_DIR` and `PATHGRAPH_AI_PROCESSED_DATA_DIR`) to their data location; package installation directories are never used as data roots. The BKT calibration JSON is included as package data for both source and wheel installs. Calling `BKTModel.from_calibrated_file(path)` with an explicit path fails clearly if that file is missing or incomplete; it never substitutes default parameters.

### Full verification

Install the pinned service and lab dependencies, build the real ESCO dataset, then run the existing tests and bounded real-process smoke checks on a machine that permits localhost connections:

```bash
python -m pip install -c requirements.txt -e ".[serve,dev]" -r lab/requirements.txt
python scripts/build_dataset.py
python -m pytest tests/unit tests/graph tests/integration lab/tests -q
python scripts/smoke_services.py
```

The smoke script launches FastAPI and Gradio on temporary loopback ports, exercises health, extraction and recommendation endpoints, verifies Gradio's served configuration and registered handlers, and shuts both processes down. GitHub Actions runs the same checks on Ubuntu and separately builds and exercises the Docker image. The workflow source is `ci.workflow.yml`; GitHub requires it at the repository root as `.github/workflows/ci.yml`.
