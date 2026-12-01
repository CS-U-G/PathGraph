"""Local Gradio workspace for inspecting the existing PathGraph AI pipeline."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from html import escape
from itertools import groupby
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

    from pathgraph_ai.domain.computing import AI_ENGINEER, FULL_STACK
    from lab.assessment import AssessmentState, submit_assessment
    from lab.evaluation import SUITES, evaluate
    from lab.graph_view import build_graph_view
    from lab.pipeline import LabError, inspect_skills, load_runtime, occupation_choices, run_pipeline
    from pathgraph_ai.learner.assessment import (
        SOFTWARE_DEVELOPER_OCCUPATION_URI,
        get_assessment_items_for_occupation,
    )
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
    ("Step", "priority"), ("Competency", "label"), ("Stage", "stage"), ("Gap", "gap"),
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
ASSESSMENT_FIELDS = (
    ("Question / Competency", "skill_label"),
    ("Selected", "selected_key"),
    ("Correct", "correct_key"),
    ("Result", "result"),
    ("Prior Mastery", "prior_mastery"),
    ("Updated Mastery", "updated_mastery"),
    ("Confidence", "confidence"),
    ("Explanation", "rationale"),
)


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
        visible=label not in {"Extraction and resolution results", "Measured summary", "Stage timings"}, label=label, headers=[heading for heading, _ in fields], value=[],
        interactive=False, wrap=False, max_height=380,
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
    def names(items):
        return ", ".join(escape(item) for item in items[:6]) + (" …" if len(items) > 6 else "")

    options = result["study_options"]
    if options["next_steps"]:
        items = []
        for step in options["next_steps"]:
            resource = step["resource"]
            reading = "No curated resource is available."
            if resource and resource["url"].startswith("https://"):
                reading = (f'<a href="{escape(resource["url"])}" target="_blank" rel="noopener noreferrer">'
                           f'{escape(resource["title"])}</a>')
            items.append(f"<li><strong>{escape(step['label'])}</strong> · {escape(step['reason'])}<br>{reading}</li>")
        next_step = '<ol class="lab-sequence">' + "".join(items) + "</ol>"
    elif stats[2][1]:
        next_step = "No steps were scheduled. Review the remaining gaps and the optional skill budget."
    elif stats[1][1]:
        next_step = "Your supplied levels meet the configured targets for this role."
    else:
        next_step = "This role has no requirements in the loaded dataset. Choose another role."
    meta = result["recommendation"]["meta"]
    checks = meta.get("quick_checks", [])
    quick_checks = (
        f"<p>Skills to confirm: {len(checks)}. Open the full plan to review them.</p>" if checks else ""
    )
    language_group = [edge for edge in options.get("prerequisite_edges", [])
                      if edge.get("group_id") == "first-language-data-structures"]
    language_choice = ""
    if language_group:
        selected = next(edge["prerequisite_label"] for edge in language_group if edge["selected"])
        alternatives = [edge["prerequisite_label"] for edge in language_group if not edge["selected"]]
        language_choice = f"<p><b>First language</b> · {escape(selected)}. Alternatives: {names(alternatives)}.</p>"
    overview = (quick_checks + language_choice + f"<p><b>Recognised skills</b> · {names([r['label'] for r in result['learner']]) or 'None'}</p>"
                f"<p><b>Skills to develop</b> · {names([r['preferred_label'] for r in result['gaps'] if r['is_unmet']]) or 'None'}</p>"
                f"<div><b>Study now</b> · {next_step}</div>")
    return f'<div class="lab-result"><h3>{target}</h3><div class="lab-stats">{cards}</div>{overview}{warnings}</div>'


def _roadmap_html(details: dict[str, Any], resources: dict[str, Any]) -> str:
    recommendation = details.get("response", {})
    steps = recommendation.get("learning_path", [])
    if not steps:
        return _notice("No steps were scheduled. Review the requirement gaps on the Create a learning plan screen.")

    sections = {
        uri: stage["label"] for stage in recommendation["meta"]["roadmap_stages"]
        if stage["label"] != "Confirm first" for uri in stage["skill_ids"]
    }
    prerequisites = {}
    edges = sorted(details.get("study_options", {}).get("prerequisite_edges", []),
                   key=lambda edge: edge["prerequisite_skill_id"])
    for edge in edges:
        if edge["hard"] and (not edge["group_id"] or edge["selected"]):
            prerequisites.setdefault(edge["target_skill_id"], edge["prerequisite_label"])
    links = {}
    for resource in (resources or {}).get("rows", []):
        if resource["url"].startswith("https://"):
            links[resource["skill_id"]] = (
                f'<a href="{escape(resource["url"])}" target="_blank" rel="noopener noreferrer">'
                f'{escape(resource["title"])}</a>'
            )
    evidence = {
        "machine_authored": "Suggested order",
        "author_reviewed": "Author reviewed",
        "externally_reviewed": "Externally reviewed",
    }
    roadmap = []
    for stage, rows in groupby(steps, key=lambda step: sections[step["skill_id"]]):
        stage_steps = list(rows)
        items = []
        for step in stage_steps:
            uri = step["skill_id"]
            requirement = prerequisites.get(uri)
            chip = f"Prerequisite: {requirement}" if requirement else "Foundation"
            explanation = evidence[step["evidence_label"]]
            if requirement:
                explanation = f"{explanation} · {step['why_now']}"
            items.append(
                f'<li><strong>{escape(step["label"])}</strong>'
                f'<span class="lab-prerequisite-chip">{escape(chip)}</span>'
                f'<p>{escape(explanation)}</p>{links.get(uri, "")}</li>'
            )
        roadmap.append(f'<section><h3>{escape(stage)}</h3><ol class="lab-roadmap-path" start="{stage_steps[0]["priority"]}">'
                       + "".join(items) + "</ol></section>")
    return "".join(roadmap)


def _extraction_outputs(result: dict[str, Any]) -> tuple[str, list[list[Any]], dict[str, Any]]:
    manual = result.get("manual", [])
    cv = result.get("cv", [])
    rows = [dict(row, input_source=source) for source, items in (("Manual", manual), ("CV", cv)) for row in items]
    ambiguous = sum("AMBIGU" in row["status"].upper() for row in manual)
    matched = sum(bool(row.get("skill_uri")) for row in manual)
    summary = (f"Manual skills: {matched} recognised, {ambiguous} ambiguous, "
               f"{len(manual) - matched - ambiguous} unmatched. CV: {len(cv)} linked mentions. "
               "For ambiguous or unmatched labels, try a more specific skill name.")
    retained = result.get("cv_skill_ids", [])
    if retained and not cv:
        summary += f" Using {len(retained)} recognised CV skills saved in this session."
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
        return None, _notice("Generate a learning plan to see which skills depend on others."), {}
    try:
        runtime = load_runtime(snapshot["include_inferred"])
        figure, details = build_graph_view(
            runtime.graph, snapshot["gaps"], snapshot["learner"], snapshot["paths"][sequence], scope=scope,
            track=snapshot.get("track"),
        )
    except LabError as exc:
        return None, _notice(str(exc), error=True), {"error": exc.code}
    except Exception as exc:
        logger.warning("Graph visualization failed (%s)", type(exc).__name__)
        return None, _notice("The graph view could not be rendered. Open Plan details & comparisons to see the steps.", error=True), {}
    dag = "acyclic" if details["visible_is_dag"] else "contains cycles"
    description = f"{details['visible_nodes']} competencies · {details['visible_edges']} prerequisite edges · {dag}"
    return figure, _notice(". ".join([description, *details["warnings"]])), details


def create_app(upload_dir: Path) -> gr.Blocks:
    """Build the UI without loading the dataset or starting a server."""
    upload_dir = upload_dir.resolve()
    demo_items = get_assessment_items_for_occupation(SOFTWARE_DEVELOPER_OCCUPATION_URI)

    def load_roles() -> tuple[Any, str]:
        try:
            choices = occupation_choices(featured=True)
        except LabError as exc:
            return gr.update(choices=[], interactive=False), _notice(str(exc), error=True)
        default = choices[0][1] if choices else None
        return gr.update(choices=choices, value=default, interactive=bool(choices)), _notice(f"{len(choices)} career goals available")

    def extraction_ui(manual: str, upload: str | None, fuzzy: bool) -> tuple[Any, ...]:
        try:
            cv = read_cv(upload, upload_dir)
        except ValueError as exc:
            result = _upload_error(exc)
        else:
            result = inspect_skills(manual, cv, allow_fuzzy=fuzzy)
        status, rows, detail = _extraction_outputs(result)
        if not manual.strip() and upload is None and not result.get("error"):
            status = _notice("Enter a skill such as Python or upload an English text CV.", error=True)
        return status, gr.update(value=rows, visible=bool(rows)), detail, None

    def pipeline_ui(
        occupation: str | None, manual: str, upload: str | None, strategy: str, optional: int | None,
        limit: int | None, fuzzy: bool, semantic: bool, threshold: float, inferred: bool, scope: str,
        assessment: AssessmentState | None, saved_cv: list[str], stack: str | None = None,
    ) -> dict[Any, Any]:
        try:
            cv = read_cv(upload, upload_dir)
        except ValueError as exc:
            result = _upload_error(exc)
        else:
            override = assessment.competencies if assessment and occupation == SOFTWARE_DEVELOPER_OCCUPATION_URI else None
            result = run_pipeline(
                occupation or "", manual, cv, strategy=strategy, max_optional_skills=optional,
                max_path_length=limit, allow_fuzzy=fuzzy, semantic_review=semantic,
                similarity_threshold=threshold, include_inferred=inferred,
                learner_competencies_override=override,
                remembered_cv_skill_ids=saved_cv, stack=stack,
            )

        recommendation = result.get("recommendation") or {}
        path = recommendation.get("learning_path", [])
        study_options = result.get("study_options", {})
        next_steps = study_options.get("next_steps", [])
        path_labels = {step["skill_id"]: step["label"] for step in path}
        gaps, learner = result.get("gaps", []), result.get("learner", [])
        candidates = result.get("candidates", [])
        resource_result = result.get("resources") or {}
        extraction_result = result.get("extraction") or {}
        extract_status, extract_table, extract_detail = _extraction_outputs(extraction_result) if extraction_result else (
            _notice("Enter skill names or upload a CV, then select Find matching skills to see matches below."), [], {},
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
            snapshot = dict(
                paths=paths, learner=learner, gaps=gaps, include_inferred=inferred,
                occupation_id=occupation, next_step=next_steps[0] if next_steps else None,
                quick_checks=recommendation["meta"]["quick_checks"],
                manual_inputs=manual,
                manual_claims={row["query"]: row["skill_uri"] for row in extraction_result.get("manual", [])},
                track=("full-stack-django" if stack == "python-django" else "full-stack")
                if occupation == FULL_STACK else ("ai" if occupation == AI_ENGINEER else None),
            )
        figure, graph_message, graph_report = _view_graph(snapshot, PRODUCTION_SEQUENCE, scope)
        trace = {key: result[key] for key in ("configuration", "stages", "warnings", "error") if key in result}
        trace["target"] = result.get("target")
        trace["recommendation_metadata"] = recommendation.get("meta")
        return {
            pipeline_status: _summary(result), learner_table: _rows(learner, LEARNER_FIELDS),
            gap_table: _rows(gaps, GAP_FIELDS), gap_details: gaps, cv_upload: None,
            cv_state: extraction_result.get("cv_skill_ids", gr.skip()),
            extraction_status: (_notice("Matches from the latest learning plan.") + extract_status) if extraction_result else extract_status, matches: gr.update(value=extract_table, visible=bool(extract_table)), extraction_details: extract_detail,
            graph_state: snapshot, graph_plot: figure, graph_status: graph_message, graph_details: graph_report,
            graph_sequence: gr.update(choices=sequence_options, value=sequence_value, interactive=bool(sequence_options)),
            production_path: _rows(path, PATH_FIELDS),
            production_details: {"response": recommendation, "path_metrics": result.get("path_metrics"),
                                 "study_options": study_options} if recommendation else {},
            resource_links: _resource_links(resource_result, path_labels) if recommendation else _notice("Run a recommendation to look up curated links."),
            resource_details: resource_result,
            score_table: _rows([dict(item, **item["scores"]) for item in candidates], SCORE_FIELDS),
            candidate_details: [
                dict(item, ordered_competencies=[path_labels[uri] for uri in item["skill_ids"]])
                for item in candidates
            ],
            semantic_details: result.get("semantic") or {},
            stage_table: gr.update(value=_rows(result.get("stages", []), STAGE_FIELDS), visible=bool(result.get("stages"))), execution_details: trace,
        }

    def evaluate_ui(suite: str, repeats: int, inferred: bool) -> tuple[str, list[list[Any]], dict[str, Any]]:
        report = evaluate(suite, int(repeats), include_inferred=inferred)
        status = report["status"]
        summary = [
            [key.replace("_", " ").capitalize(), "Unavailable" if value is None else value]
            for key, value in report["summary"].items() if not isinstance(value, (dict, list))
        ]
        message = report.get("message") or f"{suite} · {status}"
        if report.get("cases"):
            message += f" · {len(report['cases'])} reference cases"
        return _notice(message, error=status not in {"completed", "passed"}), gr.update(value=summary, visible=bool(summary)), report

    with gr.Blocks(title="PathGraph AI Lab", delete_cache=(60, 900)) as app:
        gr.Markdown("# PathGraph AI Lab", elem_classes="lab-title")
        graph_state = gr.State({})
        assessment_state = gr.State(None)
        cv_state = gr.State([])
        stale = gr.HTML(visible=False)
        with gr.Tabs(selected="create") as tabs:
            with gr.Tab("Create a learning plan", id="create"):
                gr.Markdown("Choose a career goal, add your current skills, and generate an ordered learning plan.")
                with gr.Row():
                    with gr.Column():
                        gr.Markdown("### 1. Choose your career goal")
                        role = gr.Dropdown(label="Career goal", choices=[], interactive=False,
                            info="Choose the job you want this learning plan to prepare you for.")
                        role_status = gr.HTML(_notice("Loading career goals…"))
                        technology_stack = gr.Dropdown(
                            label="Technology stack",
                            choices=[("JavaScript and Node.js", "javascript-node"), ("Python and Django", "python-django")],
                            value="javascript-node", visible=False,
                        )
                        example = gr.Button("Load example · sample goal and skills")
                    with gr.Column():
                        gr.Markdown("### 2. Add your current skills")
                        gr.Markdown("Add one skill per row. Use a level from 0 to 1 for your own proficiency estimate. Leave it blank if you’re unsure.")
                        skills = gr.Dataframe(headers=["Skill", "Your level (optional)"], datatype="str",
                            row_count=2, column_count=(2, "fixed"), type="array", interactive=True, label="Current skills (optional)")
                        competencies = gr.Textbox(visible=False)
                        with gr.Accordion("Add a CV (optional)", open=False):
                            gr.Markdown("Upload an English UTF-8 .txt file. CV mentions add recognised skills with unknown proficiency. Your entries take precedence. Uploaded text is processed for this run and not retained. Recognised skill IDs stay available for plan refreshes in this session.")
                            cv_upload = gr.File(label="English CV · UTF-8 .txt", file_types=[".txt"], type="filepath")
                            forget_cv = gr.Button("Forget recognised CV skills")
                with gr.Accordion("Demo skill assessment", open=False):
                    gr.Markdown(
                        "Answer questions linked to ESCO skills. This demo uses Bayesian Knowledge Tracing "
                        "with default parameters to estimate mastery. The plan uses the estimate for assessed skills. "
                        "Reset the assessment to change an answer or try a different history."
                    )
                    assessment_status = gr.HTML(_notice("Select Software Developer to open the demo assessment."))
                    with gr.Group(visible=False) as assessment_group:
                        assessment_radios = [
                            gr.Radio(
                                choices=[(f"{option.key}. {option.text}", option.key) for option in item.options],
                                label=f"{index}. {item.skill_label.capitalize()} · {item.question}",
                            )
                            for index, item in enumerate(demo_items, 1)
                        ]
                        with gr.Row():
                            submit_assessment_btn = gr.Button("Submit assessment & adapt plan", variant="primary")
                            reset_assessment_btn = gr.Button("Reset assessment history")
                        assessment_results_table = _table("Assessment scoring and BKT mastery update", ASSESSMENT_FIELDS)

                with gr.Group():
                    with gr.Accordion("Optional plan settings", open=False):
                        strategy = gr.Dropdown(
                            label="Ordering strategy", choices=STRATEGIES, value=OrderingStrategy.GAP_FIRST.value,
                            info="Choose the tie-breaking strategy used after prerequisite constraints are applied.",
                        )
                        with gr.Row():
                            optional = gr.Number(label="Optional skill budget", minimum=0, maximum=100, precision=0, value=None, info="Blank uses the service setting.")
                            limit = gr.Number(label="Maximum path steps", minimum=1, maximum=500, precision=0, value=None, info="Blank uses the service’s uncapped path.")
                        fuzzy = gr.Checkbox(
                            label="Allow fuzzy matching for manual skills", value=getattr(settings, "allow_fuzzy_matching", True),
                            info="See close spelling matches. Use the exact skill label to apply a proficiency score.",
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
                    gr.Markdown("### 3. Generate your learning plan")
                    run = gr.Button("Generate learning plan", variant="primary")
                pipeline_status = gr.HTML(_notice("Choose a goal or load the sample, then select Generate learning plan."))
                with gr.Group(visible=False) as plan_summary:
                    with gr.Row():
                        open_plan = gr.Button("Open full plan")
                        open_graph = gr.Button("Explore prerequisites")
                    gr.Markdown("Gap is the shortfall from target proficiency. Weighted priority adjusts it for requirement weight, evidence and impact.")
                    gap_table = _table("Target requirements and measured gaps", GAP_FIELDS)
                    with gr.Accordion("Existing learner competencies", open=False):
                        learner_table = _table("Effective learner evidence", LEARNER_FIELDS)
                    with gr.Accordion("Gap calculation details", open=False):
                        gap_details = gr.JSON(label="Gap weights, evidence, impact and canonical IDs")

            with gr.Tab("Check skill recognition", id="competency"):
                gr.Markdown("Check how your skill names or CV mentions match the catalogue. You can run this check without a learning plan.")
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
                    inspect = gr.Button("Find matching skills", variant="primary")
                extraction_status = gr.HTML(_notice("Enter skill names or upload a CV, then select Find matching skills to see matches below."))
                matches = _table("Extraction and resolution results", MATCH_FIELDS)
                with gr.Accordion("Matched terms, candidates and resolver diagnostics", open=False):
                    extraction_details = gr.JSON(label="Extraction details")

            with gr.Tab("Explore skill prerequisites", id="knowledge"):
                gr.Markdown("### Prerequisite graph\nEach arrow points from a prerequisite to the skill that depends on it. Numbers show learning order. Grey arrows are reviewed links; purple arrows are experimental inferred links. The legend identifies skill types.")
                with gr.Row():
                    graph_sequence = gr.Dropdown(
                        label="Plan to number", choices=[], interactive=False,
                        info="Select the production or research sequence to number in the graph.",
                    )
                    graph_scope = gr.Dropdown(
                        interactive=False, label="Skills to display", choices=GRAPH_SCOPES, value="sequence",
                        info="Choose whether to show dependencies for selected steps or all target requirements.",
                    )
                graph_status = gr.HTML(_notice("Generate a learning plan to see which skills depend on others."))
                graph_start = gr.Button("Create a learning plan")
                graph_plot = gr.Plot(label="Skill prerequisites", visible=False)
                with gr.Accordion("Cycle checks, topological order, and edge evidence", open=False):
                    graph_details = gr.JSON(label="Graph diagnostics")

            with gr.Tab("Plan details & comparisons", id="learning"):
                gr.Markdown("Follow the recommended steps in order, then explore how experimental orders compare.")
                plan_start = gr.Button("Create a learning plan")
                plan_hint = gr.Markdown("Generate a learning plan to see its steps and resources.")
                with gr.Group(visible=False) as plan_body:
                    with gr.Group(visible=False) as quick_check_panel:
                        gr.Markdown("### Confirm first")
                        gr.Markdown("Confirm a skill with your current level. Skip removes the claim and keeps any lessons you still need.")
                        with gr.Row():
                            quick_check_skill = gr.Dropdown(label="Skill to review", choices=[], interactive=True)
                            quick_check_level = gr.Number(label="Your current level (0 to 1)", minimum=0, maximum=1)
                        with gr.Row():
                            quick_check_confirm = gr.Button("Confirm skill", variant="primary")
                            quick_check_skip = gr.Button("Skip skill")
                    sequence_html = gr.HTML(label="Roadmap")
                    with gr.Accordion("Step scores and definitions", open=False):
                        gr.Markdown("Relevance reflects the goal’s requirement weight, discounted for prerequisite-only steps. Demand measures versatility across occupations.")
                        production_path = _table("Recommended steps", PATH_FIELDS)
                    with gr.Accordion("Full response, gap coverage and prerequisite compliance", open=False):
                        production_details = gr.JSON(label="PathEngine response and diagnostics")
                    with gr.Accordion("Curated learning resources", open=False):
                        resource_links = gr.HTML(_notice("Run a recommendation to look up curated links."))
                        resource_details = gr.JSON(label="Catalog matches and uncovered competency IDs")
                    gr.Markdown(
                        "### Research candidates\nCompare the repository’s candidate generator and Pareto scorer on the "
                        "scheduled competency set. Pareto frontier marks orders no other candidate improves on one objective without worsening another. Composite combines the objective scores for ranking within this comparison."
                    )
                    score_table = _table("Candidate objective scores", SCORE_FIELDS)
                    with gr.Accordion("Candidate orders, coverage, compliance and trade-offs", open=False):
                        candidate_details = gr.JSON(label="Research candidate details")
                    with gr.Accordion("Offline embedding review", open=False):
                        semantic_details = gr.JSON(label="Cosine similarity suggestions")

            with gr.Tab("Run system checks", id="evaluation"):
                gr.Markdown("Check the system against repository reference cases. No learner plan is required.")
                with gr.Row():
                    suite = gr.Dropdown(
                        label="Evaluation suite", choices=list(SUITES), value=SUITES[0],
                        info="Choose recommendation personas, labelled extraction or matching fixtures, or core tests.",
                    )
                    repeats = gr.Slider(1, 5, step=1, value=2, precision=0, label="Number of runs", info="Repeat each case to compare ordered outputs and measure execution time. Core tests run once.")
                explanations = dict(zip(SUITES, [
                    "Five computing personas compare the recommended order and skills with curated expectations. Precision at 5 measures relevant skills among the first five, recall at 5 measures how many reference skills they cover, and nDCG rewards relevant skills placed early.",
                    "English text fixtures compare extracted skill mentions with expected identifiers. Precision measures how many returned identifiers were expected. Recall measures how many expected identifiers were found.",
                    "Labelled skill queries check whether the resolver selects an accepted identifier or abstains. Precision and recall compare returned identifiers with the reference labels.",
                    "Run the seven configured test files once to check extraction, matching, path safety, candidate scoring and benchmarks. Exit code 0 indicates success.",
                ]))
                suite_help = gr.Markdown(explanations[SUITES[0]])
                eval_inferred = gr.Checkbox(
                    label="Include inferred prerequisites in the recommendation benchmark",
                    value=settings.include_inferred_prerequisites,
                    info="Admit experimental inferred links as ordering constraints alongside reviewed prerequisites for this benchmark.",
                )
                gr.Markdown("Evaluation scores are computed from the repository’s labelled fixtures. They measure fixture agreement, not population accuracy or learner outcomes.")
                eval_run = gr.Button("Run evaluation", variant="primary")
                eval_status = gr.HTML(_notice("Select a suite to measure it against the local checkout."))
                eval_summary = _table("Measured summary", (("Metric", "metric"), ("Value", "value")))
                with gr.Accordion("Per-case outcomes, methodology and limitations", open=False):
                    eval_report = gr.JSON(label="Evaluation report")
                gr.Markdown("### Latest plan execution\nGenerate a plan to inspect its stage timings and configuration.")
                stage_table = _table("Stage timings", STAGE_FIELDS)
                with gr.Accordion("Active configuration, warnings and metadata", open=False):
                    execution_details = gr.JSON(label="Execution trace")

        app.load(load_roles, outputs=[role, role_status], api_visibility="private")
        inspect.click(
            extraction_ui, inputs=[inspect_text, inspect_upload, inspect_fuzzy],
            outputs=[extraction_status, matches, extraction_details, inspect_upload],
            api_name="inspect_competencies", api_visibility="undocumented", concurrency_id="inspection",
        )
        def sample_inputs():
            return AI_ENGINEER, [["Python", "0.6"], ["Statistics", ""]]

        example.click(sample_inputs, outputs=[role, skills], api_visibility="private")
        def skill_text(rows):
            lines = []
            for index, (name, level) in enumerate(rows, 1):
                name = str(name or "").strip()
                level = "" if level is None else str(level).strip()
                if not name and not level:
                    continue
                if not name or any(c in name + level for c in "|\r\n"):
                    raise gr.Error(f"Row {index}: enter one skill name and an optional number from 0 to 1.")
                if level:
                    try:
                        valid = 0 <= float(level) <= 1
                    except ValueError:
                        valid = False
                    if not valid:
                        raise gr.Error(f"Row {index}: enter a level from 0 to 1, or leave it blank.")
                lines.append(f"{name} | {level}" if level else name)
            return "\n".join(lines)

        plan_inputs = [
            role, competencies, cv_upload, strategy, optional, limit, fuzzy, semantic, threshold,
            inferred, graph_scope, assessment_state, cv_state,
        ]
        plan_outputs = [
            pipeline_status, learner_table, gap_table, gap_details, cv_upload, cv_state,
            extraction_status, matches, extraction_details, graph_state, graph_plot, graph_status,
            graph_details, graph_sequence, production_path, production_details, resource_links,
            resource_details, score_table, candidate_details, semantic_details, stage_table, execution_details,
        ]

        def update_assessment(
            occupation, skill_rows, upload, ordering, optional_count, max_steps, allow_fuzzy,
            show_semantic, similarity, include_inferred, scope, current_state, saved_cv, previous_snapshot,
            *selected_keys,
        ):
            manual = skill_text(skill_rows)
            if selected_keys:
                answers = {
                    item.item_id: key for item, key in zip(demo_items, selected_keys, strict=True) if key
                }
                try:
                    updated, rows, added = submit_assessment(occupation, answers, current_state)
                except ValueError as exc:
                    raise gr.Error(str(exc)) from exc
                correct = sum(row["correct"] for row in rows)
                status = f"{correct}/{len(rows)} recorded answers correct. "
                status += f"{added} new answers scored." if added else "These answers were already scored."
            else:
                updated, rows = None, []
                status = "Assessment history reset. The plan now uses your manual and recognised CV skills."

            plan = pipeline_ui(
                occupation, manual, upload, ordering, optional_count, max_steps, allow_fuzzy,
                show_semantic, similarity, include_inferred, scope, updated, saved_cv,
            )
            if not plan[graph_state]:
                return {**plan, assessment_status: _notice("The plan could not be refreshed. Check the plan status.", error=True)}

            if previous_snapshot and previous_snapshot.get("occupation_id") == occupation:
                old_step, new_step = previous_snapshot["next_step"], plan[graph_state]["next_step"]
                if old_step and new_step and old_step["skill_id"] != new_step["skill_id"]:
                    status += f" The next step changed from {old_step['label']} to {new_step['label']}."
                elif new_step and old_step:
                    status += f" Your next step remains {new_step['label']}."
                elif new_step:
                    status += f" Start with {new_step['label']}."
                else:
                    status += " The refreshed plan has no scheduled steps."
            return {
                **plan,
                assessment_state: updated,
                assessment_status: _notice(status),
                assessment_results_table: _rows(rows, ASSESSMENT_FIELDS),
                **{radio: gr.update(value=updated.answers.get(item.item_id),
                                    interactive=item.item_id not in updated.answers)
                   if updated is not None else gr.update(value=None, interactive=True)
                   for item, radio in zip(demo_items, assessment_radios, strict=True)},
            }

        def reveal(snapshot, details, resources):
            ready = bool(snapshot)
            checks = snapshot.get("quick_checks", [])
            choices = [(check["label"], check["skill_id"]) for check in checks]
            sequence = _roadmap_html(details, resources) if ready else ""
            return (gr.update(visible=ready), gr.update(visible=ready), gr.update(visible=not ready),
                    gr.update(visible=not ready), gr.update(visible=not ready), gr.update(interactive=ready),
                    gr.update(visible=ready), sequence, gr.update(visible=False),
                    gr.update(visible=bool(choices)),
                    gr.update(choices=choices, value=choices[0][1] if choices else None), None)

        def update_quick_check(uri, level, rows, saved_cv, snapshot, *, confirm):
            check = next((item for item in snapshot.get("quick_checks", []) if item["skill_id"] == uri), None)
            if not check or skill_text(rows) != snapshot.get("manual_inputs"):
                raise gr.Error("Generate a new plan before reviewing this skill.")
            if confirm and (level is None or not 0 <= level <= 1):
                raise gr.Error("Enter your own level from 0 to 1 before confirming.")
            claims = snapshot["manual_claims"]
            saved_cv = saved_cv or []
            updated = [row for row in rows
                       if claims.get(str(row[0] or "").strip()) != uri or (not confirm and row[1] not in (None, ""))]
            if confirm:
                updated.append([check["label"], str(level)])
            else:
                saved_cv = [skill for skill in saved_cv if skill != uri]
            return updated, saved_cv, skill_text(updated)

        def confirm_skill(uri, level, rows, saved_cv, snapshot):
            return update_quick_check(uri, level, rows, saved_cv, snapshot, confirm=True)

        def skip_skill(uri, level, rows, saved_cv, snapshot):
            return update_quick_check(uri, level, rows, saved_cv, snapshot, confirm=False)

        role.change(
            lambda occupation: gr.update(visible=occupation == FULL_STACK),
            role, technology_stack, api_visibility="private",
        )
        generated = run.click(skill_text, skills, competencies, api_visibility="private").success(
            pipeline_ui, inputs=[*plan_inputs, technology_stack], outputs=plan_outputs,
            api_name="run_recommendation", api_visibility="undocumented", concurrency_id="inspection",
        )
        assessment_inputs = [role, skills, *plan_inputs[2:], graph_state]
        assessment_outputs = [*plan_outputs, assessment_status, assessment_results_table, assessment_state, *assessment_radios]
        submitted = submit_assessment_btn.click(
            update_assessment, inputs=[*assessment_inputs, *assessment_radios], outputs=assessment_outputs,
            api_visibility="private", concurrency_id="inspection",
        )
        reset = reset_assessment_btn.click(
            update_assessment, inputs=assessment_inputs, outputs=assessment_outputs,
            api_visibility="private", concurrency_id="inspection",
        )
        role.change(
            lambda occupation: gr.update(visible=occupation == SOFTWARE_DEVELOPER_OCCUPATION_URI),
            role, assessment_group, api_visibility="private",
        )
        role.change(
            lambda occupation: _notice(
                "Submit an answer to refresh your plan." if occupation == SOFTWARE_DEVELOPER_OCCUPATION_URI
                else "Select Software Developer to open the demo assessment."
            ),
            role, assessment_status, api_visibility="private",
        )
        review_inputs = [quick_check_skill, quick_check_level, skills, cv_state, graph_state]
        review_outputs = [skills, cv_state, competencies]
        refreshed = [
            button.click(handler, inputs=review_inputs, outputs=review_outputs,
                         api_visibility="private", concurrency_id="inspection").success(
                pipeline_ui, inputs=[*plan_inputs, technology_stack], outputs=plan_outputs,
                api_visibility="private", concurrency_id="inspection",
            )
            for button, handler in [(quick_check_confirm, confirm_skill), (quick_check_skip, skip_skill)]
        ]
        quick_check_skill.input(lambda: None, outputs=quick_check_level, api_visibility="private")
        for completed in (generated, submitted, reset, *refreshed):
            completed.success(
                reveal, [graph_state, production_details, resource_details],
                [plan_summary, plan_body, plan_hint, plan_start, graph_start, graph_scope, graph_plot, sequence_html,
                 stale, quick_check_panel, quick_check_skill, quick_check_level],
                api_visibility="private",
            )
        for button, destination in [(open_plan, "learning"), (open_graph, "knowledge"), (plan_start, "create"), (graph_start, "create")]:
            button.click(lambda dest=destination: gr.update(selected=dest), outputs=tabs, api_visibility="private")

        def mark_previous(snapshot):
            return (gr.update(visible=bool(snapshot), value=_notice(
                "Inputs changed. Plan results show the previous run. Select Generate learning plan to update them."
            )), gr.update(visible=False))
        forget_cv.click(
            lambda snapshot: ([], *mark_previous(snapshot)), graph_state, [cv_state, stale, quick_check_panel],
            api_visibility="private", concurrency_id="inspection",
        )
        for field in [role, skills, strategy, optional, limit, fuzzy, semantic, threshold, inferred, technology_stack]:
            field.input(mark_previous, graph_state, [stale, quick_check_panel], api_visibility="private")
        for event in (cv_upload.upload, cv_upload.clear, cv_upload.delete):
            event(mark_previous, graph_state, [stale, quick_check_panel], api_visibility="private")
        def inspection_changed(report):
            if report:
                return _notice("Showing the previous matches. Select Find matching skills to check these inputs.")
            return gr.skip()
        for event in (inspect_text.input, inspect_fuzzy.input, inspect_upload.upload, inspect_upload.clear):
            event(inspection_changed, extraction_details, extraction_status, api_visibility="private")

        def check_changed(report):
            if report:
                return _notice(f"Showing the earlier {report['suite']} result. Select Run evaluation to check the current settings.")
            return gr.skip()
        for field in (suite, repeats, eval_inferred):
            field.input(check_changed, eval_report, eval_status, api_visibility="private")
        example.click(mark_previous, graph_state, [stale, quick_check_panel], api_visibility="private")
        suite.change(lambda name: (explanations[name], gr.update(interactive=name != SUITES[3], value=1 if name == SUITES[3] else 2),
                     gr.update(interactive=name == SUITES[0])), suite, [suite_help, repeats, eval_inferred], api_visibility="private")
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
