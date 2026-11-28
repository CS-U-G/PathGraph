"""Bounded localhost smoke checks for the real FastAPI and Gradio processes."""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import time
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator
from urllib.error import URLError
from urllib.request import Request, urlopen

AI_DIR = Path(__file__).resolve().parents[1]
OCCUPATION = "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1"
EXPECTED_GRAPH_SKILL_COUNT = 14629  # Pinned ESCO plus the computing overlay.


def _port() -> int:
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def _request(url: str, payload: dict | None = None) -> tuple[int, bytes]:
    body = json.dumps(payload).encode("utf-8") if payload is not None else None
    request = Request(url, data=body, headers={"Content-Type": "application/json"})
    with urlopen(request, timeout=3) as response:
        return response.status, response.read()


def _wait_ready(process: subprocess.Popen, url: str, timeout: float = 90) -> bytes:
    deadline = time.monotonic() + timeout
    last_error: Exception | None = None
    while time.monotonic() < deadline:
        if process.poll() is not None:
            output = process.communicate(timeout=2)[0].decode("utf-8", errors="replace")
            raise RuntimeError(f"Service exited with {process.returncode}:\n{output}")
        try:
            status, body = _request(url)
            if status == 200:
                return body
        except (OSError, URLError, TimeoutError) as exc:
            last_error = exc
        time.sleep(0.25)
    raise TimeoutError(f"Service was not ready at {url} within {timeout}s: {last_error}")


@contextmanager
def _service(command: list[str], port: int, health_url: str) -> Iterator[bytes]:
    env = dict(os.environ, PORT=str(port), PATHGRAPH_AI_HOST="127.0.0.1")
    process = subprocess.Popen(
        command,
        cwd=AI_DIR,
        env=env,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
    )
    try:
        yield _wait_ready(process, health_url)
    finally:
        if process.poll() is None:
            process.terminate()
            try:
                process.communicate(timeout=10)
            except subprocess.TimeoutExpired:
                process.kill()
                process.communicate(timeout=5)


def smoke_api() -> None:
    port = _port()
    base = f"http://127.0.0.1:{port}"
    with _service([sys.executable, "-m", "pathgraph_ai.api"], port, f"{base}/health") as health_body:
        health = json.loads(health_body)
        assert health["status"] == "healthy" and health["skills_count"] == EXPECTED_GRAPH_SKILL_COUNT, health

        status, extraction = _request(
            f"{base}/api/v1/skills/extract", {"text": "Technical skills: Python, SQL"},
        )
        extracted = json.loads(extraction)
        assert status == 200 and extracted["total_extracted"] == 2, extracted

        status, recommendation = _request(
            f"{base}/v1/recommendations",
            {"learner": {"skills": [], "target": {"occupation_id": OCCUPATION}}},
        )
        response = json.loads(recommendation)
        assert status == 200 and response["learning_path"], response

        status, payload = _request(
            f"{base}/v1/recommendation-plan",
            {"learner": {"skills": [], "target": {"occupation_id": OCCUPATION}}},
        )
        plan = json.loads(payload)
        assert status == 200 and plan["next_steps"], plan
        assert plan["curriculum"]["learning_path"] == response["learning_path"]
        assert not {step["skill_id"] for step in plan["next_steps"]}.intersection(plan["blocked_by"])
        configured_policy = os.environ.get("PATHGRAPH_AI_NEXT_STEP_POLICY")
        if configured_policy:
            assert plan["policy"] == configured_policy, plan
    print("FastAPI localhost smoke passed: health, extraction, curriculum, next steps")


def smoke_gradio() -> None:
    port = _port()
    base = f"http://127.0.0.1:{port}"
    with _service(
        [sys.executable, "lab/app.py", "--host", "127.0.0.1", "--port", str(port)],
        port,
        f"{base}/config",
    ) as body:
        config = json.loads(body)
        assert config["title"] == "PathGraph AI Lab", config.get("title")
        tabs = [
            item["props"].get("id")
            for item in config["components"]
            if item.get("type") == "tabitem"
        ]
        assert tabs == ["create", "competency", "knowledge", "learning", "evaluation"], tabs
        endpoints = {item.get("api_name") for item in config["dependencies"]}
        assert {"run_recommendation", "inspect_competencies", "run_evaluation"} <= endpoints, endpoints
        print("Gradio localhost smoke passed: server, workspaces, registered handlers")


if __name__ == "__main__":
    smoke_api()
    smoke_gradio()
