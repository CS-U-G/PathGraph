"""Local Gradio workspace for inspecting the existing PathGraph AI pipeline."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from html import escape
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Any

LAB_DIR = Path(__file__).resolve().parent
AI_DIR = LAB_DIR.parent
sys.path[:0] = [str(AI_DIR), str(AI_DIR / "src")]
sys.dont_write_bytecode = True
os.environ["GRADIO_ANALYTICS_ENABLED"] = "False"

try:
    import gradio as gr
    from pathgraph_ai.recommenders.path_engine import OrderingStrategy
    from pathgraph_ai.settings import settings
    from starlette.middleware import Middleware
    from starlette.responses import Response
    from starlette.types import ASGIApp, Receive, Scope, Send

    from lab.evaluation import SUITES, evaluate
    from lab.graph_view import build_graph_view
    from lab.pipeline import LabError, inspect_skills, load_runtime, occupation_choices, run_pipeline
except ImportError as exc:
    if __name__ == "__main__":
        raise SystemExit(
            f"PathGraph AI Lab could not import {exc.name or 'a dependency'}. "
            "Follow the installation steps in ai/lab/README.md."
        ) from None
    raise

logger = logging.getLogger(__name__)
MAX_UPLOAD_BYTES = 400_003  # 100,000 Unicode characters plus an optional UTF-8 BOM.
PRODUCTION_SEQUENCE = "Production recommendation"
GRAPH_SCOPES = [("Sequence and essential requirements", "sequence"), ("All target requirements", "target")]
STRATEGIES = [
    ("Gap first", "gap_first"),
    ("Unlock first", "unlock_first"),
    ("Versatility first", "versatility_first"),
    ("Cluster together", "blocking"),
    ("Alternate clusters", "interleaved"),
]

GAP_FIELDS = (
    ("Competency", "preferred_label"), ("Requirement", "relation_type"),
    ("Learner proficiency", "learner_proficiency"), ("Target proficiency", "target_proficiency"),
    ("Gap", "gap"), ("Weighted priority", "priority_weight"), ("Status", "status"),
)
LEARNER_FIELDS = (
    ("Competency", "label"), ("Proficiency", "proficiency"),
    ("Evidence source", "source"), ("Meets prerequisite threshold", "prerequisite_satisfied"),
)
MATCH_FIELDS = (
    ("Source", "input_source"), ("Input / mention", "query"), ("Normalized", "normalized"),
    ("ESCO competency", "preferred_label"), ("Status", "status"), ("Match confidence", "confidence"),
)
PATH_FIELDS = (
    ("Step", "priority"), ("Competency", "label"), ("Gap", "gap"),
    ("Prerequisites satisfied", "prerequisite_satisfied"), ("Relevance", "relevance"),
    ("Demand", "demand"), ("Reason", "reason"),
)
SCORE_FIELDS = (
    ("Rank", "rank"), ("Strategy", "strategy"), ("Selected", "selected"), ("Pareto frontier", "frontier"),
    ("Composite", "composite_score"), ("Goal alignment", "goal_alignment"), ("Gap reduction", "gap_reduction"),
    ("Difficulty smoothness", "difficulty_smoothness"), ("Time budget fit", "time_budget_fit"),
    ("Category continuity", "category_continuity"),
)
STAGE_FIELDS = (("Stage", "name"), ("Status", "status"), ("Time (ms)", "elapsed_ms"))


class _DisableFileDownloads:
    """Keep Gradio uploads readable by callbacks and inaccessible over HTTP."""

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"].startswith(("/gradio_api/file=", "/gradio_api/file/", "/file=", "/file/")):
            await Response(status_code=404)(scope, receive, send)
            return
        await self.app(scope, receive, send)


def _table(label: str, fields: tuple[tuple[str, str], ...]) -> gr.Dataframe:
    return gr.Dataframe(
        label=label, headers=[heading for heading, _ in fields], value=[],
        interactive=False, wrap=True, max_height=380,
    )


def _rows(rows: list[dict[str, Any]], fields: tuple[tuple[str, str], ...]) -> list[list[Any]]:
    return [[row.get(key) for _, key in fields] for row in rows]


def _notice(message: str, *, error: bool = False) -> str:
    css = "lab-status error" if error else "lab-status"
    return f'<div class="{css}" role="status">{escape(message)}</div>'


def _status(result: dict[str, Any], success: str) -> str:
    error = result.get("error")
    if error:
        return _notice(f"{error['code']} · {error['message']}", error=True)
    return _notice(success)


def _summary(result: dict[str, Any]) -> str:
    if result.get("error") or result.get("recommendation") is None:
        return _status(result, "Choose a role and run the pipeline to see its output.")
    target = escape(result["target"]["label"])
    stats = (
        ("Recognized skills", len(result["learner"])),
        ("Target requirements", len(result["gaps"])),
        ("Unmet requirements", sum(gap["is_unmet"] for gap in result["gaps"])),
        ("Path steps", len(result["recommendation"]["learning_path"])),
    )
    cards = "".join(f'<div class="lab-stat"><strong>{value}</strong><small>{label}</small></div>' for label, value in stats)
    warnings = "".join(f"<p>{escape(warning)}</p>" for warning in result["warnings"])
    return f'<div class="lab-result"><h3>{target}</h3><div class="lab-stats">{cards}</div>{warnings}</div>'


def _extraction_outputs(result: dict[str, Any]) -> tuple[str, list[list[Any]], dict[str, Any]]:
    manual = result.get("manual", [])
    cv = result.get("cv", [])
    rows = [dict(row, input_source=source) for source, items in (("Manual", manual), ("CV", cv)) for row in items]
    summary = f"{len(manual)} manual inputs inspected · {len(cv)} CV mentions linked"
    return _status(result, ". ".join([summary, *result.get("warnings", [])])), _rows(rows, MATCH_FIELDS), result


def _resource_links(result: dict[str, Any], path_labels: dict[str, str]) -> str:
    rows = result.get("rows", [])
    if not rows:
        return _notice(result.get("message") or "No curated links cover this sequence.")
    links = []
    for row in rows:
        title = escape(row["title"])
        if row["url"].startswith("https://"):
            title = f'<a href="{escape(row["url"])}" target="_blank" rel="noopener noreferrer">{title}</a>'
        competency = escape(path_labels[row["skill_id"]])
        links.append(f"<li>{competency} · {title} · {escape(row['publisher'])}</li>")
    return _notice(f"{len(rows)} linked competencies · {len(result['uncovered_skill_ids'])} without a catalog entry") + f"<ul>{''.join(links)}</ul>"


def read_cv(uploaded: str | None, upload_dir: Path) -> bytes | None:
    """Read and remove a bounded Gradio upload confined to this process's cache."""
    if uploaded is None:
        return None
    try:
        path = Path(uploaded).resolve()
        if path == upload_dir or not path.is_relative_to(upload_dir) or not path.is_file():
            raise ValueError("Outside the upload cache or no longer available")
    except (OSError, RuntimeError, ValueError) as exc:
        raise ValueError("Upload a local UTF-8 text file using the file picker.") from exc
    try:
        if path.suffix.lower() != ".txt":
            raise ValueError("The extractor accepts UTF-8 .txt files.")
        with path.open("rb") as cv:
            contents = cv.read(MAX_UPLOAD_BYTES + 1)
        if len(contents) > MAX_UPLOAD_BYTES:
            raise ValueError("The CV exceeds the upload size limit.")
        return contents
    except OSError as exc:
        raise ValueError("The upload could not be read. Upload the text file again.") from exc
    finally:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            logger.warning("CV cache cleanup deferred to app shutdown")


def _upload_error(exc: ValueError) -> dict[str, Any]:
    return {"error": {"code": "INVALID_UPLOAD", "message": str(exc)}}


def _view_graph(
    snapshot: dict[str, Any], sequence: str, scope: str,
) -> tuple[Any, str, dict[str, Any]]:
    if not snapshot or sequence not in snapshot["paths"]:
        return None, _notice("Run the pipeline to populate the knowledge graph."), {}
    try:
        runtime = load_runtime(snapshot["include_inferred"])
        figure, details = build_graph_view(
            runtime.graph, snapshot["gaps"], snapshot["learner"], snapshot["paths"][sequence], scope=scope,
        )
    except LabError as exc:
        return None, _notice(str(exc), error=True), {"error": exc.code}
    except Exception as exc:
        logger.warning("Graph visualization failed (%s)", type(exc).__name__)
        return None, _notice("The graph view could not be rendered. The pipeline result is available in Learning Paths.", error=True), {}
    dag = "acyclic" if details["visible_is_dag"] else "contains cycles"
    description = f"{details['visible_nodes']} competencies · {details['visible_edges']} prerequisite edges · {dag}"
    return figure, _notice(". ".join([description, *details["warnings"]])), details


def create_app(upload_dir: Path) -> gr.Blocks:
    """Build the UI without loading the dataset or starting a server."""
    upload_dir = upload_dir.resolve()

    def load_roles() -> tuple[Any, str]:
        try:
            choices = occupation_choices()
        except LabError as exc:
            return gr.update(choices=[], interactive=False), _notice(str(exc), error=True)
        default = next((uri for label, uri in choices if label.lower() == "data engineer"), None)
        if default is None and choices:
            default = choices[0][1]
        return gr.update(choices=choices, value=default, interactive=bool(choices)), _notice(f"{len(choices)} ESCO occupations available")

    def extraction_ui(manual: str, upload: str | None, fuzzy: bool) -> tuple[Any, ...]:
        try:
            cv = read_cv(upload, upload_dir)
        except ValueError as exc:
            result = _upload_error(exc)
        else:
            result = inspect_skills(manual, cv, allow_fuzzy=fuzzy)
        return (*_extraction_outputs(result), None)

    def pipeline_ui(
        occupation: str | None, manual: str, upload: str | None, strategy: str, optional: int | None,
        limit: int | None, fuzzy: bool, semantic: bool, threshold: float, inferred: bool, scope: str,
    ) -> dict[Any, Any]:
        try:
            cv = read_cv(upload, upload_dir)
        except ValueError as exc:
            result = _upload_error(exc)
        else:
            result = run_pipeline(
                occupation or "", manual, cv, strategy=strategy, max_optional_skills=optional,
                max_path_length=limit, allow_fuzzy=fuzzy, semantic_review=semantic,
                similarity_threshold=threshold, include_inferred=inferred,
            )

        recommendation = result.get("recommendation") or {}
        path = recommendation.get("learning_path", [])
        path_labels = {step["skill_id"]: step["label"] for step in path}
        gaps, learner = result.get("gaps", []), result.get("learner", [])
        candidates = result.get("candidates", [])
        resource_result = result.get("resources") or {}
        extraction_result = result.get("extraction") or {}
        extract_status, extract_table, extract_detail = _extraction_outputs(extraction_result) if extraction_result else (
            _notice("Inspect skills here or run the playground."), [], {},
        )
        snapshot: dict[str, Any] = {}
        sequence_options: list[tuple[str, str]] = []
        sequence_value = None
        if recommendation:
            paths = {PRODUCTION_SEQUENCE: [step["skill_id"] for step in path]}
            paths.update({item["strategy"]: item["skill_ids"] for item in candidates})
            sequence_options = [(PRODUCTION_SEQUENCE, PRODUCTION_SEQUENCE)]
            sequence_options.extend((f"Research candidate · {item['strategy']}", item["strategy"]) for item in candidates)
            sequence_value = PRODUCTION_SEQUENCE
            snapshot = dict(paths=paths, learner=learner, gaps=gaps, include_inferred=inferred)
        figure, graph_message, graph_report = _view_graph(snapshot, PRODUCTION_SEQUENCE, scope)
        trace = {key: result[key] for key in ("configuration", "stages", "warnings", "error") if key in result}
        trace["recommendation_metadata"] = recommendation.get("meta")
        return {
            pipeline_status: _summary(result), learner_table: _rows(learner, LEARNER_FIELDS),
            gap_table: _rows(gaps, GAP_FIELDS), gap_details: gaps, cv_upload: None,
            extraction_status: extract_status, matches: extract_table, extraction_details: extract_detail,
            graph_state: snapshot, graph_plot: figure, graph_status: graph_message, graph_details: graph_report,
            graph_sequence: gr.update(choices=sequence_options, value=sequence_value, interactive=bool(sequence_options)),
            production_path: _rows(path, PATH_FIELDS),
            production_details: {"response": recommendation, "path_metrics": result.get("path_metrics")} if recommendation else {},
            resource_links: _resource_links(resource_result, path_labels) if recommendation else _notice("Run a recommendation to look up curated links."),
            resource_details: resource_result,
            score_table: _rows([dict(item, **item["scores"]) for item in candidates], SCORE_FIELDS),
            candidate_details: [
                dict(item, ordered_competencies=[path_labels[uri] for uri in item["skill_ids"]])
                for item in candidates
            ],
            semantic_details: result.get("semantic") or {},
            stage_table: _rows(result.get("stages", []), STAGE_FIELDS), execution_details: trace,
        }

    def evaluate_ui(suite: str, repeats: int, inferred: bool) -> tuple[str, list[list[Any]], dict[str, Any]]:
        report = evaluate(suite, int(repeats), include_inferred=inferred)
        status = report["status"]
        summary = [
            [key.replace("_", " ").capitalize(), "Unavailable" if value is None else value]
            for key, value in report["summary"].items() if not isinstance(value, (dict, list))
        ]
        message = report.get("message") or f"{suite} · {status}"
        return _notice(message, error=status not in {"completed", "passed"}), summary, report

    with gr.Blocks(title="PathGraph AI Lab", delete_cache=(60, 900)) as app:
        gr.HTML(
            '<header class="lab-header"><div class="lab-kicker">PathGraph / Local research workspace</div>'
            '<h1>PathGraph AI Lab</h1><p>Inspect how the ESCO pipeline links competencies, measures gaps, '
            'and sequences learning steps. Run checks against the same local AI code.</p></header>'
        )
        graph_state = gr.State({}, time_to_live=900)

        with gr.Tabs():
            with gr.Tab("Pipeline Playground"):
                with gr.Row():
                    with gr.Column(scale=2, min_width=290, variant="panel", elem_classes="lab-panel"):
                        gr.Markdown("### Learner scenario")
                        role = gr.Dropdown(
                            label="Target ESCO occupation", choices=[], interactive=False,
                            info="Choose the role whose ESCO requirements define this learner’s competency gaps.",
                        )
                        role_status = gr.HTML(_notice("Loading local occupations…"))
                        competencies = gr.Textbox(
                            label="Learner competencies", lines=5, placeholder="Python | 0.7\nSQL | 0.6",
                            info="Enter one skill per line; add `| 0.0–1.0` to set proficiency (otherwise 0.5 is used).",
                        )
                        gr.Markdown(
                            "Optional CV uploads accept UTF-8 `.txt` files. The workbench extracts explicit "
                            "English ESCO mentions; uploaded text is processed for this run and not retained."
                        )
                        cv_upload = gr.File(
                            label="Optional CV · UTF-8 .txt", file_types=[".txt"], type="filepath",
                        )
                        with gr.Accordion("Pipeline settings", open=False):
                            strategy = gr.Dropdown(
                                label="Ordering strategy", choices=STRATEGIES, value=OrderingStrategy.GAP_FIRST.value,
                                info="Choose the tie-breaking strategy used after prerequisite constraints are applied.",
                            )
                            with gr.Row():
                                optional = gr.Number(label="Optional skill budget", minimum=0, maximum=100, precision=0, value=None, info="Blank uses the service setting.")
                                limit = gr.Number(label="Maximum path steps", minimum=1, maximum=500, precision=0, value=None, info="Blank uses the service’s uncapped path.")
                            fuzzy = gr.Checkbox(
                                label="Allow fuzzy matching for manual skills", value=getattr(settings, "allow_fuzzy_matching", True),
                                info="Permit close spelling variants to resolve; CV extraction itself remains exact and contextual.",
                            )
                            inferred = gr.Checkbox(
                                label="Include inferred prerequisites", value=settings.include_inferred_prerequisites,
                                info="Include exploratory inferred edges in ordering and show their provenance in graph diagnostics.",
                            )
                            semantic = gr.Checkbox(
                                label="Inspect offline semantic suggestions", value=False,
                                info="Compare learner skills with the precomputed embedding artifact; suggestions do not alter the path.",
                            )
                            threshold = gr.Slider(
                                0, 1, value=0.85, step=0.01, label="Semantic review similarity threshold",
                                info="Show candidates with cosine similarity at or above this value; scores are not calibrated confidence.",
                            )
                        gr.Markdown("Runs the local resolver, gap analysis, path planner, and prerequisite checks. Measured stage times appear in Evaluation & Diagnostics.")
                        run = gr.Button("Run recommendation", variant="primary")
                    with gr.Column(scale=3, min_width=330, variant="panel", elem_classes="lab-panel"):
                        gr.Markdown("### Competency gap analysis")
                        pipeline_status = gr.HTML(_notice("Choose a role and run the pipeline to see its output."))
                        gap_table = _table("Target requirements and measured gaps", GAP_FIELDS)
                        with gr.Accordion("Existing learner competencies", open=False):
                            learner_table = _table("Effective learner evidence", LEARNER_FIELDS)
                        with gr.Accordion("Gap calculation details", open=False):
                            gap_details = gr.JSON(label="Gap weights, evidence, impact and canonical IDs")

            with gr.Tab("Competency Extraction"):
                gr.Markdown("### Skill linking\nInspect manual labels and explicit English competency mentions from a UTF-8 text CV.")
                gr.Markdown(
                    "Optional CV uploads accept UTF-8 `.txt` files. Only explicit English ESCO mentions are "
                    "linked; proficiency is not inferred."
                )
                with gr.Row():
                    inspect_text = gr.Textbox(
                        label="Manual skills", lines=3, placeholder="Python\nSQL",
                        info="Enter one competency label per line to inspect exact, alias, and optional fuzzy matches.",
                    )
                    inspect_upload = gr.File(
                        label="Optional CV · UTF-8 .txt", file_types=[".txt"], type="filepath",
                    )
                with gr.Row():
                    inspect_fuzzy = gr.Checkbox(
                        label="Allow fuzzy matching for manual skills", value=getattr(settings, "allow_fuzzy_matching", True),
                        info="Allows spelling-variant matches for manual labels; ambiguous matches remain unresolved.",
                    )
                    inspect = gr.Button("Inspect competencies", variant="primary")
                extraction_status = gr.HTML(_notice("Inspect skills here or run the playground."))
                matches = _table("Extraction and resolution results", MATCH_FIELDS)
                with gr.Accordion("Matched terms, candidates and resolver diagnostics", open=False):
                    extraction_details = gr.JSON(label="Extraction details")

            with gr.Tab("Knowledge Graph"):
                gr.Markdown("### Prerequisite graph\nArrows point from prerequisite to dependent. Step numbers show the selected sequence.")
                with gr.Row():
                    graph_sequence = gr.Dropdown(
                        label="Highlight sequence", choices=[], interactive=False,
                        info="Select the production or research sequence to number in the graph.",
                    )
                    graph_scope = gr.Dropdown(
                        label="Graph scope", choices=GRAPH_SCOPES, value="sequence",
                        info="Choose whether to show dependencies for selected steps or all target requirements.",
                    )
                graph_status = gr.HTML(_notice("Run the pipeline to populate the knowledge graph."))
                graph_plot = gr.Plot(label="Competency subgraph")
                with gr.Accordion("Cycle checks, topological order, and edge evidence", open=False):
                    graph_details = gr.JSON(label="Graph diagnostics")

            with gr.Tab("Learning Paths"):
                gr.Markdown("### Service recommendation\nInspect the actual order, per-step scores, and explanations from the path engine.")
                production_path = _table("Recommended steps", PATH_FIELDS)
                with gr.Accordion("Full response, gap coverage and prerequisite compliance", open=False):
                    production_details = gr.JSON(label="PathEngine response and diagnostics")
                with gr.Accordion("Curated learning resources", open=False):
                    resource_links = gr.HTML(_notice("Run a recommendation to look up curated links."))
                    resource_details = gr.JSON(label="Catalog matches and uncovered competency IDs")
                gr.Markdown(
                    "### Research candidates\nCompare the repository’s candidate generator and Pareto scorer on the "
                    "scheduled competency set. Their composite scores belong to the research comparison."
                )
                score_table = _table("Candidate objective scores", SCORE_FIELDS)
                with gr.Accordion("Candidate orders, coverage, compliance and trade-offs", open=False):
                    candidate_details = gr.JSON(label="Research candidate details")
                with gr.Accordion("Offline embedding review", open=False):
                    semantic_details = gr.JSON(label="Cosine similarity suggestions")

            with gr.Tab("Evaluation & Diagnostics"):
                gr.Markdown("### Reproducible checks\nRun the repository’s benchmark personas, labelled skill fixtures, or core test cases.")
                with gr.Row():
                    suite = gr.Dropdown(
                        label="Evaluation suite", choices=list(SUITES), value=SUITES[0],
                        info="Choose recommendation personas, labelled extraction or matching fixtures, or core tests.",
                    )
                    repeats = gr.Slider(1, 5, step=1, value=2, precision=0, label="Repetitions", info="Core tests run once.")
                eval_inferred = gr.Checkbox(
                    label="Include inferred prerequisites in the recommendation benchmark",
                    value=settings.include_inferred_prerequisites,
                    info="Applies only to the recommendation suite; inferred edges are exploratory rather than reviewed facts.",
                )
                gr.Markdown("Evaluation scores are computed from the repository’s labelled fixtures. They measure fixture agreement, not population accuracy or learner outcomes.")
                eval_run = gr.Button("Run evaluation", variant="primary")
                eval_status = gr.HTML(_notice("Select a suite to measure it against the local checkout."))
                eval_summary = _table("Measured summary", (("Metric", "metric"), ("Value", "value")))
                with gr.Accordion("Per-case outcomes, methodology and limitations", open=False):
                    eval_report = gr.JSON(label="Evaluation report")
                gr.Markdown("### Latest pipeline execution")
                stage_table = _table("Stage timings", STAGE_FIELDS)
                with gr.Accordion("Active configuration, warnings and metadata", open=False):
                    execution_details = gr.JSON(label="Execution trace")

        app.load(load_roles, outputs=[role, role_status], api_visibility="private")
        inspect.click(
            extraction_ui, inputs=[inspect_text, inspect_upload, inspect_fuzzy],
            outputs=[extraction_status, matches, extraction_details, inspect_upload],
            api_name="inspect_competencies", api_visibility="undocumented", concurrency_id="inspection",
        )
        run.click(
            pipeline_ui,
            inputs=[role, competencies, cv_upload, strategy, optional, limit, fuzzy, semantic, threshold, inferred, graph_scope],
            outputs=[pipeline_status, learner_table, gap_table, gap_details, cv_upload, extraction_status,
                     matches, extraction_details, graph_state, graph_plot, graph_status, graph_details, graph_sequence,
                     production_path, production_details, resource_links, resource_details, score_table, candidate_details, semantic_details,
                     stage_table, execution_details],
            api_name="run_recommendation", api_visibility="undocumented", concurrency_id="inspection",
        )
        for control in (graph_scope, graph_sequence):
            control.input(_view_graph, [graph_state, graph_sequence, graph_scope], [graph_plot, graph_status, graph_details],
                          api_visibility="private", concurrency_id="inspection")
        eval_run.click(evaluate_ui, inputs=[suite, repeats, eval_inferred], outputs=[eval_status, eval_summary, eval_report],
                       api_name="run_evaluation", api_visibility="undocumented", concurrency_id="inspection")

    return app


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--host", default="127.0.0.1", help="HTTP bind address (default: local only)")
    parser.add_argument("--port", type=int, default=7860, help="Local HTTP port (default: 7860)")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s · %(message)s")
    with TemporaryDirectory(prefix="pathgraph-ai-lab-") as directory:
        upload_dir = Path(directory).resolve()
        os.environ["GRADIO_TEMP_DIR"] = str(upload_dir)
        create_app(upload_dir).launch(
            server_name=args.host, server_port=args.port, share=False, show_error=False,
            run_history=False, enable_monitoring=False, mcp_server=False,
            max_file_size=MAX_UPLOAD_BYTES, blocked_paths=[str(AI_DIR.parent)],
            app_kwargs={"middleware": [Middleware(_DisableFileDownloads)]},
            theme=gr.themes.Soft(primary_hue="teal", neutral_hue="slate", font=["system-ui", "sans-serif"]),
            css=(LAB_DIR / "assets" / "lab.css").read_text(encoding="utf-8"), footer_links=[],
        )


if __name__ == "__main__":
    main()
