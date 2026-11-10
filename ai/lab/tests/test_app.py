"""Checks for the Gradio integration and the local CV file boundary."""

from pathlib import Path

import pytest
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.responses import PlainTextResponse
from starlette.routing import Route
from starlette.testclient import TestClient

from lab.app import MAX_UPLOAD_BYTES, _DisableFileDownloads, create_app, read_cv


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
    assert labels == ["Pipeline Playground", "Competency Extraction", "Knowledge Graph", "Learning Paths", "Evaluation & Diagnostics"]
    markdown = [
        component["props"].get("value", "")
        for component in config["components"]
        if component["type"] == "markdown"
    ]
    assert any("processed for this run and not retained" in text for text in markdown)
    assert any("proficiency is not inferred" in text for text in markdown)
    endpoints = {dependency.get("api_name") for dependency in config["dependencies"]}
    assert {"run_recommendation", "inspect_competencies", "run_evaluation"} <= endpoints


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
