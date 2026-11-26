from pathlib import Path
from hashlib import sha256
from datetime import datetime, timezone
import json
import subprocess
import sys

AI = Path.cwd()
ROOT = AI.parent
RUN = Path(sys.argv[1])
VERIFY = "--verify" in sys.argv
REPORT = "ai/reports/phase-1-baseline/"
HANDOFF = "ai/docs/HANDOFF.md"

def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args]).decode("utf-8").rstrip("\n")

def allowed(name):
    path = Path(name)
    return not any(part in {".env", ".infisical.yaml", ".git"} or part.startswith(".env.") or part.endswith((".pem", ".key", ".pfx")) for part in path.parts)

def files_in(rel):
    for path in (ROOT / rel).rglob("*"):
        if path.is_file() and "__pycache__" not in path.parts:
            yield path.relative_to(ROOT).as_posix()

raw = git("status", "--porcelain=v1", "--untracked-files=all", "-z").split("\0")
entries = []
names = set()
i = 0
while i < len(raw) and raw[i]:
    rec = raw[i]
    i += 1
    code, path = rec[:2], rec[3:]
    paths = [path]
    if any(kind in code for kind in "RC"):
        paths.append(raw[i])
        i += 1
    if path.startswith(REPORT) or VERIFY and path == HANDOFF:
        continue
    entries.append({"xy": code, "paths": [p if allowed(p) else "<redacted configuration path>" for p in paths]})
    names.update(p for p in paths if allowed(p))

for directory in ("ai/src", "ai/tests", "ai/lab", "ai/scripts", "ai/docs", "ai/data", "ai/models",
                  "ai/artifacts", "knowledge/seeds", "knowledge/schema", "contracts", ".github/workflows"):
    names.update(files_in(directory))
names.update(name for name in files_in("ai/reports") if not name.startswith(REPORT))
names.update("ai/" + n for n in ("AGENTS.md", "README.md", ".python-version", ".gitignore", "ci.workflow.yml",
                                  "Dockerfile", "pyproject.toml", "requirements.txt", "render.yaml",
                                  "run_benchmarks.py", "run_demo.py", "references/archives/Skill-Extraction-benchmark-main.zip"))
if VERIFY:
    names.discard(HANDOFF)
checksums = {}
for name in sorted(names):
    path = ROOT / name
    if allowed(name) and path.is_file():
        with path.open("rb") as handle:
            import hashlib
            checksum = hashlib.file_digest(handle, "sha256").hexdigest()
        checksums[name] = {"sha256": checksum, "bytes": path.stat().st_size}

manifest = {
    "captured_utc": datetime.now(timezone.utc).isoformat(),
    "repository": ROOT.as_posix(),
    "branch": git("branch", "--show-current"),
    "commit": git("rev-parse", "HEAD"),
    "working_tree_status": entries,
    "checksum_scope": "AI source, tests, scripts, lab, docs, data, local model artifacts, prior reports, configuration, contracts, seed/schema inputs, evaluated external archive and visible dirty files. Excludes audit outputs, environment/credential-looking paths, installed dependencies, and unrelated ignored files. Tracked dirty bytecode is included.",
    "files": checksums,
}
target = RUN / "manifest.json"
if not VERIFY:
    with target.open("x", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, ensure_ascii=False)
        handle.write("\n")
    print(f"Captured {len(checksums)} file hashes and {len(entries)} status entries")
else:
    baseline = json.loads(target.read_text(encoding="utf-8"))
    original = {name: info for name, info in baseline["files"].items() if name != HANDOFF}
    changed = [name for name in sorted(original.keys() | checksums.keys()) if original.get(name) != checksums.get(name)]
    status_matches = manifest["working_tree_status"] == [
        row for row in baseline["working_tree_status"] if HANDOFF not in row["paths"]
    ]
    identity_matches = all(manifest[key] == baseline[key] for key in ("branch", "commit"))
    print(json.dumps({"files_compared": len(original), "changed_paths": changed,
                      "status_matches": status_matches, "branch_and_commit_match": identity_matches}, indent=2))
    sys.exit(bool(changed or not status_matches or not identity_matches))

