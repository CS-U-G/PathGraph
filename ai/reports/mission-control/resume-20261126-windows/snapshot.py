import hashlib
import importlib.util
import json
from pathlib import Path
import subprocess
import sys

here = Path(__file__).resolve().parent
root = Path.cwd().parent
spec = importlib.util.spec_from_file_location("prior_snapshot", here.parent / "snapshot.py")
snapshot = importlib.util.module_from_spec(spec)
spec.loader.exec_module(snapshot)

def capture():
    state = snapshot.capture()
    prefix = here.relative_to(root).as_posix() + "/"
    for p in here.parent.rglob("*"):
        rel = p.relative_to(root).as_posix()
        if p.is_file() and not rel.startswith(prefix) and "__pycache__" not in p.parts:
            state["files"][rel] = snapshot.sha(p)
    tracked = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"]).decode()
    for rel in tracked.split("\0"):
        p = root / rel
        if rel.startswith("ai/") and p.is_file() and not snapshot.private(rel):
            state["files"][rel] = snapshot.sha(p)
    for folder in ("ai/references/archives",):
        for p in (root / folder).glob("*.zip"):
            state["files"][p.relative_to(root).as_posix()] = snapshot.sha(p)
    return state

before_path = here / "repository-before.json"
if sys.argv[1:] == ["--capture"]:
    with before_path.open("x", encoding="utf-8") as file:
        print(json.dumps(capture(), indent=2, sort_keys=True), file=file)
else:
    before = json.loads(before_path.read_bytes())
    after = capture()
    allowed = set(sys.argv[1:])
    diff = sorted(p for p in before["files"].keys() | after["files"].keys()
                  if before["files"].get(p) != after["files"].get(p))
    other = lambda state: [row for row in state["status"] if not allowed.intersection(row[1:])]
    result = {
        "files_compared": len(before["files"]),
        "phase_files_compared": sum(p.startswith("ai/reports/phase-") for p in before["files"]),
        "input_digest_sha256": hashlib.sha256(before_path.read_bytes()).hexdigest(),
        "identity_preserved": all(before[k] == after[k] for k in ("branch", "commit")),
        "other_status_preserved": other(before) == other(after),
        "unexpected": sorted(set(diff) - allowed),
        "intentional": {p: {"before": before["files"].get(p), "after": after["files"].get(p)} for p in diff if p in allowed},
    }
    print(json.dumps(result, indent=2))
    if result["unexpected"] or not (result["identity_preserved"] and result["other_status_preserved"]):
        raise SystemExit(1)
