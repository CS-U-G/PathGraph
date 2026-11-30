"""Run existing Phase 1 checks sequentially, capturing per-command evidence."""
from datetime import datetime, timezone
from importlib import metadata
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
from time import perf_counter

RUN = Path(sys.argv[1])
RAW = RUN / "raw"
RAW.mkdir()
PY = sys.executable
ENV = dict(os.environ, PYTHONPATH="src", PYTHONDONTWRITEBYTECODE="1", PYTHONUTF8="1",
           HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", GRADIO_ANALYTICS_ENABLED="False",
           NO_PROXY="127.0.0.1,localhost")
for proxy in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
    ENV.pop(proxy, None)

packages = ["pytest", "pathgraph-ai", "fastapi", "starlette", "uvicorn", "httpx", "gradio",
            "numpy", "networkx", "rapidfuzz", "pydantic", "pydantic-settings", "onnxruntime",
            "sentence-transformers", "torch", "tokenizers", "pdfminer.six", "python-docx", "scikit-learn"]

def package_version(name):
    try:
        return metadata.version(name)
    except metadata.PackageNotFoundError:
        return None

with (RAW / "environment.json").open("w", encoding="utf-8") as handle:
    json.dump({"python": platform.python_version(), "platform": platform.platform(),
               "python_executable": PY, "packages": {p: package_version(p) for p in packages},
               "pathgraph_override_names": sorted(k for k in os.environ if k.upper().startswith("PATHGRAPH_AI_")),
               "dotenv_present": Path(".env").is_file(),
               "forced_environment": {k: ENV[k] for k in ("PYTHONPATH", "PYTHONDONTWRITEBYTECODE", "PYTHONUTF8", "HF_HUB_OFFLINE", "TRANSFORMERS_OFFLINE", "GRADIO_ANALYTICS_ENABLED", "NO_PROXY")},
               "removed_proxy_environment_names": ["HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"]}, handle, indent=2)

archive = "references/archives/Skill-Extraction-benchmark-main.zip"
commands = [
    ("pip-check", [PY, "-B", "-m", "pip", "check"], 60),
    ("pytest", [PY, "-B", "-m", "pytest", "tests/unit", "tests/graph", "tests/integration",
                "lab/tests", "-q", "-p", "no:cacheprovider", "--junitxml", str(RAW / "pytest.xml")], 360),
    ("serving", [PY, "-B", "run_benchmarks.py", "--mode", "serving", "--output-dir", str(RAW / "serving")], 120),
    ("legacy", [PY, "-B", "run_benchmarks.py", "--mode", "legacy_experiment", "--output-dir", str(RAW / "legacy")], 120),
    *[(f"external-{part}", [PY, "-B", "scripts/evaluate_external_skills.py", archive, part,
                             "--output", str(RAW / f"external-{part}.json")], 180)
      for part in ("validation", "test")],
    *[(label, [PY, "-B", "scripts/evaluate_mission4.py", part, "--repeats", str(repeats),
               "--output", str(RAW / f"{label}.json"), *flags], 360)
      for label, part, repeats, flags in (
          ("ranking-regression", "regression", 12, ("--hybrid",)),
          ("ranking-development", "development", 3, ("--hybrid",)),
          ("ranking-exposed-replay", "holdout", 3, ("--hybrid",)),
          ("graph-control", "development", 1, ("--historical-graph",)),
          ("graph-inferred-stress", "regression", 1, ("--inferred",)))],
    ("promotion-regression", [PY, "-B", "scripts/evaluate_next_steps.py", "--repeats", "3",
                              "--output", str(RAW / "promotion-regression.json")], 120),
    ("native-smoke", [PY, "-B", "scripts/smoke_services.py"], 235),
]
if docker := shutil.which("docker"):
    commands.append(("docker-server", [docker, "version", "--format", "{{.Server.Version}}"], 30))
results = []
for key, argv, timeout in commands:
    print(f"Running {key}", flush=True)
    start = perf_counter()
    with (RAW / f"{key}.log").open("wb") as stream:
        try:
            code = subprocess.run(argv, env=ENV, stdout=stream, stderr=subprocess.STDOUT,
                                  timeout=timeout, check=False).returncode
        except (subprocess.TimeoutExpired, OSError) as exc:
            stream.write((f"\n{exc}\n").encode())
            code = None
    results.append({"id": key, "argv": argv, "cwd": str(Path.cwd()), "exit_code": code,
                    "wall_seconds": round(perf_counter() - start, 3), "timeout_seconds": timeout,
                    "finished_utc": datetime.now(timezone.utc).isoformat(), "log": f"raw/{key}.log"})
    (RAW / "commands.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    print(f"{key}: exit {code}", flush=True)

