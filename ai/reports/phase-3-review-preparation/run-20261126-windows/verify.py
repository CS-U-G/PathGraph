"""Validate Phase 3 evidence and freeze preparation artifacts without editing inputs."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import re

from validate_submissions import EDGE_FIELDS, SCOPE_FIELDS, paired_packets, read_json, sha, write_json

RUN = Path(__file__).resolve().parent
EXCLUDED = {"manifest.json", "validation.json"}

def artifacts():
    return {p.relative_to(RUN).as_posix(): sha(p)
            for p in sorted(RUN.rglob("*")) if p.is_file() and p.name not in EXCLUDED}
def verify(phase2, freezing=False):
    phase2_manifest = read_json(phase2 / "manifest.json")
    frozen = phase2_manifest["artifact_sha256"]
    for name, identity in frozen.items():
        path = phase2 / name
        assert sha(path) == identity["sha256"] and path.stat().st_size == identity["bytes"], path
    assert len(frozen) == 48
    verification = read_json(RUN / "phase2-recheck.json")
    assert verification["status"] == "passed" and verification["frozen_artifacts"] == len(frozen)
    _, views = paired_packets(phase2 / "review/reviewer-A/packet.json", phase2 / "review/reviewer-B/packet.json")
    assert views == read_json(RUN / "packet-verification.json")
    assert (views["cases"], views["options_per_view"], views["reordered_cases"]) == (24, 336, 24)
    assert views["different_case_order"]
    p2_receipts = read_json(phase2 / "review/label-receipts.json")
    assert p2_receipts["independent_reviewers_received"] == p2_receipts["option_labels_received"] == 0
    assert phase2_manifest["partitions"]["locked_test"]["received_cases"] == 0
    assert not phase2_manifest["partitions"]["locked_test"]["access_controls_enacted"]
    external = read_json(phase2 / "overlap-view.json")
    assert external["status"] == "technically_frozen_previously_exposed"
    assert len(external["cross_partition_sentence_groups"]) == 9
    p2_graph = read_json(phase2 / "prerequisites/validation.json")
    assert (p2_graph["candidate_count"], p2_graph["corroborations"], p2_graph["independent_decisions"]) == (9, 3, 0)
    review_packet = RUN / "prerequisites/reviewer-evidence.json"
    assert sha(review_packet) == sha(phase2 / "prerequisites/reviewer-evidence.json")
    proposals = read_json(review_packet)["proposals"]
    ids = {row["id"] for row in proposals}
    assert len(ids) == len(proposals) == 9
    skills = {row["conceptUri"]: row["preferredLabel"] for row in read_json(Path("data/processed/skills.json"))}
    roles = {row["conceptUri"]: row["preferredLabel"] for row in read_json(Path("data/processed/occupations.json"))}
    for row in proposals:
        assert skills[row["prerequisite_uri"]] == row["prerequisite_label"]
        assert skills[row["dependent_uri"]] == row["dependent_label"]
        assert roles[row["occupation_uri"]] == row["occupation"]
        assert "classification" not in row and "disposition" not in row
    with (RUN / "prerequisites/decision-template.csv").open(encoding="utf-8-sig", newline="") as handle:
        form = csv.DictReader(handle)
        assert form.fieldnames == ["id", *EDGE_FIELDS, *SCOPE_FIELDS]
        rows = list(form)
        assert len(rows) == 9 and {row["id"] for row in rows} == ids
        assert all(all(value == "" for field, value in row.items() if field != "id") for row in rows)
    appointments = read_json(RUN / "templates/appointments.json")
    assert appointments["status"] == "none_appointed_user_confirmed"
    assert appointments["external_transmissions"] == 0
    assert all(not role["confirmed_codes"] for role in appointments["roles"].values())
    assert read_json(RUN / "templates/intake.json")["cases"] == []
    assert read_json(RUN / "intake-status.json")["status"] == "empty_pending_collection"
    gate = read_json(RUN / "readiness.json")
    assert gate["gate"] == "pending" and not gate["ranking_experiment_authorized"] and not gate["graph_admission_authorized"]
    assert all(gate["actual"][key] == 0 for key in ("real_fresh_cases_received", "reserved_cases",
                                                  "independent_study_now_judgments", "independent_prerequisite_decisions"))
    for row in gate["criteria"]:
        assert row["status"] in {"satisfied", "pending", "blocked"}
        assert (RUN / row["evidence"]).is_file()
    job_integrity = read_json(RUN / "repository-after.json")
    assert job_integrity["unexpected_changes"] == []
    assert job_integrity["git_identity_preserved"] and job_integrity["existing_status_preserved"]
    handoff = Path("docs/HANDOFF.md")
    raw = handoff.read_bytes()
    pos = raw.index("## 26 November 2026 · Phase 3 review preparation".encode("utf-8"))
    old_digest = read_json(RUN / "repository-before.json")["files"]["ai/docs/HANDOFF.md"]
    assert any(hashlib.sha256(raw[:end]).hexdigest() == old_digest for end in range(max(0, pos-12), pos+1))
    links = 0
    for page in [*RUN.rglob("*.md"), handoff]:
        for dest in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8-sig")):
            if "://" not in dest:
                target = page.parent / dest.partition("#")[0]
                assert target.exists() or (freezing and target == RUN / "manifest.json"), (page, dest)
                links += 1
    assert re.search(r"Ran 8 tests.*\n\nOK\b", (RUN / "workflow-checks.log").read_text(encoding="utf-8-sig"))
    return {"status": "passed", "frozen_phase2_artifacts_rechecked": len(frozen), "phase3_internal_links_verified": links,
            "workflow_checks_passed": 8, "prior_handoff_prefix_verified": True,
            "existing_repository_files_verified": job_integrity["files_compared"],
            "test_custodian_and_reviewers": "none_appointed_user_confirmed", "independent_judgments_received": 0,
            "prerequisite_decisions_received": 0, "prospective_reserved_cases": 0, "evaluation_gate": "pending"}
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("phase2", type=Path)
    parser.add_argument("--freeze", action="store_true")
    args = parser.parse_args()
    result = verify(args.phase2, args.freeze)
    current = artifacts()
    path = RUN / "manifest.json"
    if args.freeze:
        snapshot = read_json(RUN / "repository-before.json")
        write_json(path, {"version": "pathgraph-phase3-review-preparation-v1", "freeze_date": "2026-11-26",
                          "scope": "Preparation artifacts only; no real cases, human judgments or admissions.",
                          "branch": snapshot["branch"], "commit": snapshot["commit"],
                          "phase2_manifest_sha256": sha(args.phase2 / "manifest.json"),
                          "gate": "pending", "artifact_sha256": current, "checksum_exclusions": sorted(EXCLUDED)})
    else:
        manifest = read_json(path)
        assert current == manifest["artifact_sha256"]
        assert manifest["phase2_manifest_sha256"] == sha(args.phase2 / "manifest.json")
    print(json.dumps({**result, "preparation_artifacts_frozen": len(current)}, indent=2))
if __name__ == "__main__":
    main()

