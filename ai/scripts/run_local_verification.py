"""Run the same local checks from PowerShell and Bash."""
from __future__ import annotations

from hashlib import file_digest
import json
import os
from pathlib import Path
import re
from shutil import copyfileobj
import subprocess
import sys
from tempfile import NamedTemporaryFile, TemporaryDirectory
from urllib.request import Request, urlopen

AI_DIR = Path(__file__).resolve().parents[1]
MODEL_DIR = AI_DIR / "models" / "all-MiniLM-L6-v2"
INTERNET_PROBE = "https://developer.mozilla.org"
MODEL_NAME = "sentence-transformers/all-MiniLM-L6-v2"
MODEL_FILES = {"onnx": "onnx/model.onnx", "tokenizer": "tokenizer.json"}


def internet_check():
    request = Request(INTERNET_PROBE, method="HEAD", headers={"User-Agent": "PathGraph verification"})
    with urlopen(request, timeout=10) as response:
        return f"PASS (MDN HTTP {response.status})"


def checksum(path):
    if not path.is_file():
        return None
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def prepare_model(online):
    manifest = json.loads((MODEL_DIR / "pathgraph-model.json").read_bytes())
    revision = manifest["revision"]
    if (manifest["model"] != MODEL_NAME or not re.fullmatch(r"[a-f0-9]{40}", revision)
            or any(manifest[key] != path for key, path in MODEL_FILES.items())):
        raise ValueError("Unexpected MiniLM manifest.")
    digests = manifest["sha256"]
    if any(not re.fullmatch(r"[a-f0-9]{64}", digests[key]) for key in MODEL_FILES):
        raise ValueError("Unexpected MiniLM checksum.")
    missing = {key: path for key, path in MODEL_FILES.items() if checksum(MODEL_DIR / path) != digests[key]}
    if missing and not online:
        return "SKIP (network unavailable and no complete checksum-verified cache)"
    for key, relative in missing.items():
        destination = MODEL_DIR / relative
        url = f"https://huggingface.co/{MODEL_NAME}/resolve/{revision}/{relative}"
        destination.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(dir=destination.parent, delete=False) as stream:
            staged = Path(stream.name)
        try:
            with urlopen(url, timeout=60) as response, staged.open("wb") as stream:
                if response.status != 200:
                    raise OSError(f"MiniLM download returned HTTP {response.status}.")
                copyfileobj(response, stream, length=1024 * 1024)
            if checksum(staged) != digests[key]:
                raise ValueError(f"MiniLM checksum mismatch for {relative}.")
            staged.replace(destination)
        finally:
            staged.unlink(missing_ok=True)
    source = "downloaded or reused" if missing else "verified cache"
    return f"PASS ({source}, revision {revision})"


def command(arguments, *, seed=None):
    env = os.environ.copy()
    paths = [str(AI_DIR / "src"), str(AI_DIR)]
    if env.get("PYTHONPATH"):
        paths.append(env["PYTHONPATH"])
    env.update(PYTHONPATH=os.pathsep.join(paths), PYTHONIOENCODING="utf-8")
    if seed is not None:
        env["PYTHONHASHSEED"] = str(seed)
    args = [sys.executable, "-B", *arguments]
    print(f"\n> {' '.join(args)}", file=sys.stderr, flush=True)
    result = subprocess.run(args, cwd=AI_DIR, env=env, stdout=sys.stderr, check=False)
    return "PASS" if result.returncode == 0 else f"FAIL (exit {result.returncode})"


def attempt(check):
    try:
        return check()
    except (KeyError, OSError, TypeError, ValueError) as exc:
        message = " ".join(str(exc).splitlines()) or type(exc).__name__
        return f"FAIL ({message})"


def main():
    results = {"Internet": attempt(internet_check)}
    online = results["Internet"].startswith("PASS")
    results["Resource catalogue"] = (
        attempt(lambda: command(["scripts/verify_catalog.py", "--fetch"]))
        if online else "SKIP (network unavailable)"
    )
    results["MiniLM"] = attempt(lambda: prepare_model(online))
    results["Full suite"] = attempt(lambda: command(["-m", "pytest", "-q", "-p", "no:cacheprovider", "tests", "lab/tests"]))
    with TemporaryDirectory(prefix="pathgraph-verification-") as output:
        for seed in (1, 7, 42):
            args = ["-m", "tests.golden.two_track", "--write", str(Path(output) / f"journeys-{seed}.json"),
                    "--expected", "tests/golden/two_track_snapshot.json"]
            results[f"Golden journeys, seed {seed}"] = attempt(lambda: command(args, seed=seed))
        results["Legacy golden checks"] = attempt(
            lambda: command(["-m", "tests.golden.check_round3", "--output", str(Path(output) / "legacy.json")])
        )
    results["Prerequisite comparator"] = attempt(lambda: command(["scripts/compare_baselines.py"]))
    success = all(result.startswith("PASS") for result in results.values())
    results["Overall"] = "PASS" if success else "FAIL (a required step failed or was skipped)"
    for index, (label, result) in enumerate(results.items(), 1):
        print(f"{index:02d} {label}: {result}")
    return 0 if success else 1


if __name__ == "__main__":
    raise SystemExit(main())
