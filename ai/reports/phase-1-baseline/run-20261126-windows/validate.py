"""Validate Phase 1 deliverables and referenced local evidence."""
from collections import Counter
import json
from pathlib import Path
import re
import sys
import xml.etree.ElementTree as ET

run = Path(sys.argv[1]).resolve()
documents = set("BASELINE_REPORT CURRENT_PIPELINE EVALUATION_AUDIT REPRODUCE GAP_REGISTER HANDOFF".split())
expected = {run / (name + ".md") for name in documents} | {run / "BASELINE_RESULTS.json", run / "manifest.json"}
canonical = Path("docs/HANDOFF.md").resolve()
assert all(file.is_file() for file in expected | {canonical})
def load(file):
    return json.loads(file.read_text(encoding="utf-8-sig"), parse_constant=lambda value: (_ for _ in ()).throw(ValueError(value)))
json_files = sorted(run.rglob("*.json"))
for file in json_files:
    load(file)
def visit(obj):
    if isinstance(obj, dict):
        for key, value in obj.items():
            if key in {"evidence", "log", "manifest", "environment"} and isinstance(value, str):
                assert (run / value).exists(), value
            else:
                visit(value)
    if isinstance(obj, list):
        for value in obj:
            visit(value)

result = load(run / "BASELINE_RESULTS.json")
manifest = load(run / "manifest.json")
integrity = load(run / "raw/integrity-check.json")
visit(result)
for raw in ("commands.json", "supplement-commands.json", "probe-correction-command.json"):
    visit(load(run / "raw" / raw))
assert result["baseline_identity"]["commit"] == manifest["commit"]
assert len(manifest["files"]) == integrity["files_compared"]
assert integrity["branch_and_commit_match"] and integrity["status_matches"] and not integrity["changed_paths"]
assert all(re.fullmatch("[0-9a-f]{64}", entry["sha256"]) and entry["bytes"] >= 0 for entry in manifest["files"].values())
assert result["measured"]["pytest"]["passed"] == 509
assert result["measured"]["api_and_split_probes"]["request_limit_probe"]["status_code"] == 200
assert result["measured"]["ready_now"]["regression"]["variants"]["serving-v1"]["precision_at_5"] == 0.28
assert result["measured"]["curriculum"]["serving"]["metrics"]["mean_ndcg_at_5"] == 0.2581
assert result["measured"]["native_smoke"]["status"] == "passed"
assert all(row["value"] is None and row["reason"] for row in result["unavailable"])
links = 0
for doc in sorted(set(run.rglob("*.md")) | {canonical}):
    for match in re.finditer(r"\]\(([^)]+)\)", doc.read_text(encoding="utf-8-sig")):
        dest = match.group(1).split("#", 1)[0]
        if dest and not re.match(r"[a-zA-Z]+://", dest):
            assert (doc.parent / dest.strip("<>")).exists(), (doc, dest)
            links += 1
suites = Counter()
for case in ET.parse(run / "raw/pytest.xml").iter("testcase"):
    prefix = case.get("classname", "").split(".")
    name = ".".join(prefix[:2]) if prefix[0] in {"tests", "lab"} else prefix[0]
    suites[name] += 1
print(json.dumps({"required_deliverables": len(expected), "parsed_json_files": len(json_files),
                  "resolved_local_markdown_links": links, "pytest_cases_by_classname_prefix": dict(suites),
                  "integrity": integrity}, indent=2))

