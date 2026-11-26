"""Supplemental baseline evidence with the same process-only environment."""
import json
import os
from pathlib import Path
import subprocess
import sys
from time import perf_counter

RAW = Path(sys.argv[1]) / "raw"
PY = sys.executable
ENV = dict(os.environ, **json.loads((RAW / "environment.json").read_text(encoding="utf-8"))["forced_environment"])
for proxy in ("HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY"):
    ENV.pop(proxy, None)

commands = [
    ("api-split-probe", [PY, "-B", str(Path(__file__).with_name("probe.py")), str(RAW / "api-split-probe.json")]),
    ("engineering-skills", [PY, "-B", "scripts/benchmark_skill_upgrade.py", "--rounds", "5",
                            "--output", str(RAW / "engineering-skills.json")]),
    ("engineering-path", [PY, "-B", "scripts/benchmark_path_upgrade.py", "--quality-only",
                           "--out", str(RAW / "engineering-path.json")]),
]
results = []
for key, argv in commands:
    start = perf_counter()
    with (RAW / f"{key}.log").open("wb") as stream:
        try:
            code = subprocess.run(argv, env=ENV, stdout=stream, stderr=subprocess.STDOUT,
                                  timeout=180, check=False).returncode
        except (subprocess.TimeoutExpired, OSError) as exc:
            stream.write((f"\n{exc}\n").encode())
            code = None
    print(f"{key}: exit {code}", flush=True)
    results.append({"id": key, "argv": argv, "cwd": str(Path.cwd()), "exit_code": code,
                    "wall_seconds": round(perf_counter() - start, 3), "timeout_seconds": 180,
                    "log": f"raw/{key}.log"})
    (RAW / "supplement-commands.json").write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")

