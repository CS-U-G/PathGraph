"""Checks for the Gradio integration and the local CV file boundary."""

import asyncio
from html import unescape
import re
from pathlib import Path

import gradio as gr
import pytest
from gradio.state_holder import SessionState
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from lab.app import MAX_UPLOAD_BYTES, _DisableFileDownloads, create_app, read_cv
from pathgraph_ai.domain.computing import AI_ENGINEER, FULL_STACK
from pathgraph_ai.learner.assessment import DEMO_ASSESSMENT_ITEMS, SOFTWARE_DEVELOPER_OCCUPATION_URI
from pathgraph_ai.settings import settings


def test_read_cv_removes_the_consumed_file(tmp_path: Path) -> None:
    cv = tmp_path / "example.txt"
    cv.write_bytes(b"Skills: Python")
    assert read_cv(str(cv), tmp_path) == b"Skills: Python"
    assert not cv.exists()


def test_read_cv_rejects_outside_cache_and_keeps_original(tmp_path: Path) -> None:
    uploads = tmp_path / "uploads"
    uploads.mkdir()
    original = tmp_path / "private.txt"
    original.write_text("private", encoding="utf-8")
    with pytest.raises(ValueError, match="file picker"):
        read_cv(str(original), uploads)
    assert original.is_file()


@pytest.mark.parametrize(("name", "size", "error"), [
    ("example.pdf", 8, "UTF-8"),
    ("example.txt", MAX_UPLOAD_BYTES + 1, "size limit"),
])
def test_read_cv_removes_rejected_upload(tmp_path: Path, name: str, size: int, error: str) -> None:
    cv = tmp_path / name
    cv.write_bytes(b"a" * size)
    with pytest.raises(ValueError, match=error):
        read_cv(str(cv), tmp_path)
    assert not cv.exists()


def test_gradio_builds_all_workspaces(tmp_path: Path) -> None:
    app = create_app(tmp_path)
    config = app.get_config_file()
    assert config["title"] == "PathGraph AI Lab"
    labels = [component["props"]["label"] for component in config["components"] if component["type"] == "tabitem"]
    assert labels == ["Create a learning plan", "Check skill recognition", "Explore skill prerequisites", "Plan details & comparisons", "Run system checks"]
    markdown = [
        component["props"].get("value", "")
        for component in config["components"]
        if component["type"] == "markdown"
    ]
    assert any("processed for this run and not retained" in text for text in markdown)
    assert any("proficiency is not inferred" in text for text in markdown)
    endpoints = {dependency.get("api_name") for dependency in config["dependencies"]}
    assert {"run_recommendation", "inspect_competencies", "run_evaluation"} <= endpoints


def test_native_gradio_recommendation_renders_candidate_and_prerequisites(tmp_path: Path, monkeypatch):
    monkeypatch.setattr(settings, "next_step_policy", "occupation-gap-v1")
    app = create_app(tmp_path)
    event = next(event for event in app.fns.values() if event.api_name == "run_recommendation")
    args = [FULL_STACK, "", None, "gap_first",
            None, None, True, False, 0.85, True, "sequence", None, None, "javascript-node"]
    state = SessionState(app)
    load_roles = next(event for event in app.fns.values() if event.name == "load_roles")

    async def generate():
        await app.process_api(load_roles, [], state=state)
        return await app.process_api(event, args, state=state)

    result = asyncio.run(generate())
    details_idx = next(i for i, output in enumerate(event.outputs)
                       if output.label == "PathEngine response and diagnostics")
    options = result["data"][details_idx].root["study_options"]
    assert options["policy"] == "occupation-gap-v1"
    assert options["prerequisite_edges_checked"] > 0
    graph_index = next(i for i, output in enumerate(event.outputs) if output.label == "Graph diagnostics")
    edges = result["data"][graph_index].root["edges"]
    assert any(edge["prerequisite_label"] == "Server-side development" and
               edge["dependent_label"] == "Authentication" for edge in edges)
    assert options["blocked_by"]
    assert options["next_steps"][0]["label"] in result["data"][0]
    assert "Study now" in result["data"][0]
    assert not options["blocked_by"].keys() & {step["skill_id"] for step in options["next_steps"]}


def test_beginner_ai_engineer_roadmap_and_provisional_skill_controls(tmp_path: Path):
    app = create_app(tmp_path)
    plan = next(event for event in app.fns.values() if event.api_name == "run_recommendation")
    reveal = next(event for event in app.fns.values() if event.name == "reveal")
    confirm = next(event for event in app.fns.values() if event.name == "confirm_skill")
    skip = next(event for event in app.fns.values() if event.name == "skip_skill")

    def run(manual="", cv=()):
        result = plan.fn(AI_ENGINEER, manual, None, "gap_first", None, None, True,
                         False, 0.85, True, "sequence", None, list(cv), None)
        snapshot, details, resources = [result[component] for component in reveal.inputs]
        updates = reveal.fn(snapshot, details, resources)
        return snapshot, details["response"], dict(zip(reveal.outputs, updates, strict=True))

    html_output = next(component for component in reveal.outputs if getattr(component, "label", None) == "Roadmap")
    selector = next(component for component in reveal.outputs if getattr(component, "label", None) == "Skill to review")
    _, beginner, updates = run()
    markup = updates[html_output]
    steps = beginner["learning_path"]
    assert [unescape(label) for label in re.findall(r"<li><strong>(.*?)</strong>", markup)] == [
        step["label"] for step in steps
    ]
    assert markup.index("Core path") < markup.index("Additional ESCO requirements")
    assert markup.count('class="lab-prerequisite-chip"') == len(steps)
    assert "Prerequisite: computer programming" in markup
    assert "Suggested order" in markup
    assert not re.search(r"\b(?:verified|validated)\b", markup, flags=re.IGNORECASE)
    assert updates[selector]["choices"] == []

    pandas = "pg:skill/pandas"
    snapshot, _, updates = run("Python", [pandas])
    choices = dict(updates[selector]["choices"])
    assert pandas in choices.values()
    python = next(uri for label, uri in choices.items() if label.startswith("Python"))
    rows = [["Python", ""]]
    with pytest.raises(gr.Error, match="Enter your own level"):
        confirm.fn(python, None, rows, [pandas], snapshot)
    confirmed_rows, saved_cv, manual = confirm.fn(python, 0.8, rows, [pandas], snapshot)
    assert confirmed_rows[0][1] == "0.8"
    snapshot, after_confirm, _ = run(manual, saved_cv)
    assert [check["skill_id"] for check in after_confirm["meta"]["quick_checks"]] == [pandas]

    _, remaining_cv, manual = skip.fn(pandas, None, confirmed_rows, saved_cv, snapshot)
    assert remaining_cv == []
    _, after_skip, _ = run(manual, remaining_cv)
    assert not after_skip["meta"]["quick_checks"]
    assert any(step["skill_id"] == pandas for step in after_skip["learning_path"])


def test_assessment_callbacks_share_the_question_bank_and_refresh_the_plan(tmp_path: Path, monkeypatch) -> None:
    monkeypatch.setattr(settings, "next_step_policy", "occupation-gap-v1")
    app = create_app(tmp_path)
    assessment_events = [event for event in app.fns.values() if event.name == "update_assessment"]
    submit, reset = sorted(assessment_events, key=lambda event: len(event.inputs), reverse=True)
    radios = submit.inputs[-len(DEMO_ASSESSMENT_ITEMS):]
    for radio, item in zip(radios, DEMO_ASSESSMENT_ITEMS, strict=True):
        assert item.question in radio.label
        assert radio.choices == [(f"{option.key}. {option.text}", option.key) for option in item.options]
    assert list(submit.inputs[:len(reset.inputs)]) == list(reset.inputs)

    cv = tmp_path / "example.txt"
    cv.write_bytes(b"Skills: Python")
    role = SOFTWARE_DEVELOPER_OCCUPATION_URI
    common = (role, [], str(cv), "gap_first", None, None, True, False, 0.85, False, "sequence")
    correct = [item.correct_key for item in DEMO_ASSESSMENT_ITEMS]
    result = submit.fn(*common, None, [], {}, *correct)
    assert not cv.exists()
    learner_table = next(output for output in submit.outputs if output.label == "Effective learner evidence")
    details = next(output for output in submit.outputs if output.label == "PathEngine response and diagnostics")
    assert any(row[2] == "assessment" for row in result[learner_table])
    assert any(row[2] == "cv" and row[1] is None for row in result[learner_table])
    assert result[details]["response"]["learning_path"]
    assert result[details]["study_options"]["policy"] == "occupation-gap-v1"
    assert result[details]["study_options"]["next_steps"]
    assert all(result[radio]["interactive"] is False for radio in radios)

    # The installed event definitions supply the CV and assessment state as
    # both inputs and outputs. Replay those values for the reset callback.
    no_upload = (*common[:2], None, *common[3:])
    state, cv_ids, snapshot = (result[component] for component in reset.inputs[-3:])
    reset_result = reset.fn(*no_upload, state, cv_ids, snapshot)
    assert all(row[2] != "assessment" for row in reset_result[learner_table])
    assert any(row[2] == "cv" for row in reset_result[learner_table])
    assert all(reset_result[radio]["interactive"] is True for radio in radios)


def test_download_middleware_preserves_uploads() -> None:
    async def ok(_request):
        return PlainTextResponse("route reached")

    app = Starlette(
        routes=[Route("/gradio_api/file={path:path}", ok), Route("/gradio_api/upload", ok, methods=["POST"])],
        middleware=[Middleware(_DisableFileDownloads)],
    )
    with TestClient(app) as client:
        assert client.get("/gradio_api/file=example.txt").status_code == 404
        assert client.post("/gradio_api/upload").text == "route reached"
