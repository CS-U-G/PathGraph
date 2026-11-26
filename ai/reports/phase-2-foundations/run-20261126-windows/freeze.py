"""Freeze Phase 2 artifact bytes and record acceptance boundaries."""
import hashlib
import json
from pathlib import Path
import sys

RUN = Path(__file__).resolve().parent
EXCLUDED = {"manifest.json", "validation.json"}
def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()
def main():
    phase1 = Path(sys.argv[1]).resolve()
    repo = Path.cwd().parent
    before = json.loads((RUN / "repository-before.json").read_bytes())
    probe = json.loads((RUN / "baseline-probe.json").read_bytes())
    audit_scope = ["ai/src/pathgraph_ai/data/curriculum_prerequisites.csv", "knowledge/seeds/prerequisites.csv",
                   "ai/data/processed/occupations.json", "ai/data/processed/skills.json",
                   "ai/data/processed/occupation_skill_edges.json",
                   "ai/references/archives/Skill-Extraction-benchmark-main.zip",
                   "ai/docs/research/papers/prerequisite-reasoning/2019-AAAI-LectureBank.pdf",
                   "ai/docs/research/papers/prerequisite-reasoning/2022-EMNLP-Unseen-Concept-Prerequisites.pdf"]
    files = {path.relative_to(RUN).as_posix(): {"sha256": sha(path), "bytes": path.stat().st_size}
             for path in sorted(RUN.rglob("*")) if path.is_file() and path.name not in EXCLUDED}
    manifest = {
        "version": "pathgraph-phase2-foundations-v1",
        "freeze_date": "2026-11-26",
        "technical_freeze": "frozen",
        "independent_validation": "pending",
        "baseline": {"branch": before["branch"], "commit": before["commit"],
                     "phase1_path": phase1.relative_to(repo).as_posix(),
                     "phase1_manifest_sha256": sha(phase1 / "manifest.json")},
        "partitions": {
            "calibration": {"version": "study-now-dry-run-v1", "cases": 24, "options_per_form": 336,
                            "status": "frozen_exposed_agent_authored_cases_no_labels"},
            "development": {"proposed_cases": 60, "received_cases": 0, "status": "pending_recruitment"},
            "validation": {"proposed_cases": 30, "received_cases": 0, "status": "pending_recruitment"},
            "locked_test": {"proposed_cases": 120, "received_cases": 0, "status": "pending_custodian_and_recruitment",
                            "access_controls_enacted": False, "proposed_role_clusters": 10},
            "external_view": {"version": "esco-jobtext-dedup-view-v1", "status": "frozen_exposed_replay",
                              "quarantined_cross_partition_sentence_groups": 9,
                              "original_normalized_test_sentences": probe["external_split_overlap"]["test_distinct_sentences"]},
        },
        "label_receipt": {"version": "study-now-label-receipts-v1", "status": "none_received", "received_count": 0},
        "prerequisite_pilot": {"version": "occupational-prerequisite-pilot-v1",
                               "status": "frozen_candidates_agent_reviewed_only",
                               "independent_decisions": 0, "serving_changes": 0},
        "input_sha256": {name: before["files"][name] for name in audit_scope},
        "artifact_sha256": files,
        "checksum_exclusions": sorted(EXCLUDED),
    }
    with (RUN / "manifest.json").open("x", encoding="utf-8") as file:
        json.dump(manifest, file, indent=2)
        file.write("\n")
    print(f"Froze {len(files)} evidence files.")
if __name__ == "__main__":
    main()

