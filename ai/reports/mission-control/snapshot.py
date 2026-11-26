"""Capture and verify Phase 2 repository inputs without writing outside the audit."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

AI = Path.cwd()
ROOT = AI.parent
RUN = Path(__file__).resolve().parent
PREFIX = RUN.relative_to(ROOT).as_posix() + "/"
HANDOFF = "ai/docs/HANDOFF.md"
def git(*args):
    return subprocess.check_output(["git", "-C", str(ROOT), *args]).decode("utf-8")
def private(path):
    return any(p.startswith((".env", ".infisical")) or p.endswith((".pem", ".key", ".pfx"))
               for p in Path(path).parts)
def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()
def capture():
    parts = iter(git("status", "--porcelain=v1", "-z", "--untracked-files=all").split("\0"))
    status = []
    candidates = set()
    for entry in parts:
        if not entry:
            continue
        code, name = entry[:2], entry[3:]
        paths = [name]
        if any(c in code for c in "RC"):
            paths.append(next(parts))
        if name.startswith(PREFIX):
            continue
        status.append([code, *("<redacted configuration path>" if private(p) else p for p in paths)])
        candidates.update(paths)
    for folder in ("ai/src", "ai/tests", "ai/lab", "ai/scripts", "ai/data", "ai/docs", "ai/reports",
                   "ai/models", "knowledge/seeds", "contracts"):
        candidates.update(p.relative_to(ROOT).as_posix() for p in (ROOT / folder).rglob("*")
                          if p.is_file() and "__pycache__" not in p.parts)
    candidates.update({"ai/AGENTS.md", "ai/references/AGENTS.md", "ai/pyproject.toml", "ai/requirements.txt",
                       "ai/references/archives/Skill-Extraction-benchmark-main.zip"})
    return {"branch": git("branch", "--show-current").strip(), "commit": git("rev-parse", "HEAD").strip(),
            "status": status,
            "files": {p: sha(ROOT / p) for p in sorted(candidates)
                      if not p.startswith(PREFIX) and not private(p) and (ROOT / p).is_file()}}
def main():
    path = RUN / "repository-before.json"
    now = capture()
    if sys.argv[1:] == ["--capture"]:
        with path.open("x", encoding="utf-8") as file:
            json.dump(now, file, indent=2)
            file.write("\n")
        print(f"Captured {len(now['files'])} paths and {len(now['status'])} status entries")
        return
    before = json.loads(path.read_bytes())
    allowed = set(sys.argv[1:])
    changed = [p for p in sorted(before["files"].keys() | now["files"].keys())
               if before["files"].get(p) != now["files"].get(p)]
    exclude_changes = lambda state: [row for row in state["status"] if not allowed.intersection(row[1:])]
    out = {"files_compared": len(before["files"]) - 1, "intentional_changes": [p for p in changed if p in allowed], "unexpected_changes": [p for p in changed if p not in allowed], "phase_artifacts_hashed": sum(p.startswith("ai/reports/phase-") for p in before["files"]),
           "existing_status_preserved": exclude_changes(before) == exclude_changes(now),
           "git_identity_preserved": all(now[k] == before[k] for k in ("branch", "commit")),
           "handoff_updated": now["files"][HANDOFF] != before["files"][HANDOFF]}
    print(json.dumps(out, indent=2))
    if out["unexpected_changes"] or not all(out[k] for k in ("existing_status_preserved", "git_identity_preserved")):
        raise SystemExit(1)
if __name__ == "__main__":
    main()


