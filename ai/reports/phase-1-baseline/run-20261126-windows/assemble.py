"""Summarize the captured Phase 1 measurements without recomputing models."""
import json
from pathlib import Path
import sys
import xml.etree.ElementTree as ET

run = Path(sys.argv[1])
raw = run / "raw"
def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

identity = read(run / "manifest.json")
tests = ET.parse(raw / "pytest.xml").getroot().find("testsuite")
counts = {k: int(tests.attrib[k]) for k in ("tests", "failures", "errors", "skipped")}
counts["passed"] = counts["tests"] - sum(counts[k] for k in ("failures", "errors", "skipped"))
counts["junit_wall_seconds"] = float(tests.attrib["time"])
checks = read(raw / "commands.json") + read(raw / "supplement-commands.json")
correction = raw / "probe-correction-command.json"
if correction.exists():
    checks.append(read(correction))
command_status = {c["id"]: c["exit_code"] for c in checks}
output = {
    "schema_version": 1,
    "run": run.name,
    "baseline_identity": {k: identity[k] for k in ("repository", "branch", "commit", "captured_utc")},
    "manifest": "manifest.json",
    "environment": "raw/environment.json",
    "run_logs": ["raw/commands.json", "raw/supplement-commands.json"] + (
        ["raw/probe-correction-command.json"] if correction.exists() else []),
    "measured": {"pytest": counts, "command_exit_codes": command_status,
                 "native_smoke": {"evidence": "raw/native-smoke.log", "status": "passed"}
                 if command_status["native-smoke"] == 0 else {"status": "failed", "evidence": "raw/native-smoke.log"}},
    "unavailable": [
        {"result": "independent_next_step_relevance_and_promotion", "value": None,
         "reason": "No fresh independently rated eligible and missing candidates. Historical ranking panels are exposed."},
        {"result": "independent_cv_span_linking_and_false_mastery", "value": None,
         "reason": "The external replay is job text and has projected canonical labels. No independent CV annotations supplied."},
        {"result": "learner_outcome_gain_or_calibration", "value": None,
         "reason": "No suitable longitudinal learner-response and outcome dataset."},
        {"result": "resource_pedagogy_and_explanation_usefulness", "value": None,
         "reason": "Catalogue matches were measurable. There are no independent instructional or usability judgments."},
        {"result": "container_smoke", "value": None,
         "reason": "Docker Desktop Linux engine pipe was missing.", "evidence": "raw/docker-server.log"},
        {"result": "hosted_release_and_load", "value": None,
         "reason": "Phase 1 used local data, in-process evaluation and bounded localhost smoke. Hosted traffic and runtime were outside measurement."},
        {"result": "fresh_pretrained_embedding_or_reranker_inference", "value": None,
         "reason": "No repository-local weight/encoder bundle with reproducible construction provenance was provided. No checkpoint or dependency was downloaded. Archived NPZ ranking was measured."},
        {"result": "historical_original-source_engineering_comparison", "value": None,
         "reason": "Current-source arms ran. Historical source reconstruction and fixed-output generators were excluded from the baseline."},
    ],
    "historical_evidence": {
        "mission4": "../../MISSION-4-EXECUTION-LOG.md",
        "research_bridge": "../../RESEARCH-BRIDGE.md",
        "scope": "Provenance and exposure history. Current measurements are recorded separately.",
    },
}
measured = output["measured"]
measured["curriculum"] = {}
for mode in ("serving", "legacy"):
    ref = f"raw/{mode}/recommendation_quality_report.json"
    report = read(run / ref)
    measured["curriculum"][mode] = {
        "evidence": ref, "configuration": report["configuration"],
        "artifact_identity": report["environment_info"],
        "metrics": {name: value for name, value in report.items() if name.startswith(("mean_", "graph_"))},
        "authored_missing_essential_total": sum(row["verified_missing_essential_count"] for row in report["personas_evaluated"]),
        "scheduled_items": sum(row["generated_path_length"] for row in report["personas_evaluated"]),
        "zero_hit_personas": [row["persona_id"] for row in report["personas_evaluated"] if not row["precision_at_5"]]
    }
measured["ready_now"] = {}
for key, filename, population in (
    ("regression", "ranking-regression", "five authored exposed regression personas"),
    ("development", "ranking-development", "36 exposed synthetic development cases"),
    ("exposed_replay", "ranking-exposed-replay", "24 exposed synthetic occupation replay cases"),
    ("no_overlay", "graph-control", "36 synthetic development cases with no overlay"),
    ("inferred_stress", "graph-inferred-stress", "five authored regression personas with inferred graph enabled"),
):
    ref = f"raw/{filename}.json"
    report = read(run / ref)
    measured["ready_now"][key] = {
        "evidence": ref, "population": population, "repeatability": "ranked_ids_identical_across_repetitions",
        "warm_samples_per_case_policy": report["repeats"], "graph": report["graph"], "variants": report["overall"],
        "progression_minus_serving_paired_ndcg_at_5_interval": report["paired_bootstrap_candidate_vs_serving_ndcg_at_5"],
        "hybrid_minus_progression_paired_ndcg_at_5_interval": report.get("hybrid_vs_progression_ndcg_95pct_interval"),
    }
measured["promotion_regression"] = {"evidence": "raw/promotion-regression.json",
                                    **read(raw / "promotion-regression.json")["promotion"]}
probe_file = "api-split-probe-corrected.json" if correction.exists() else "api-split-probe.json"
measured["api_and_split_probes"] = {"evidence": f"raw/{probe_file}", **read(raw / probe_file)}
measured["external_skills"] = {
    part: {"evidence": f"raw/external-{part}.json", **read(raw / f"external-{part}.json")}
    for part in ("validation", "test")
}
engineering = read(raw / "engineering-skills.json")["results"]["upgraded"]
measured["engineering_skills"] = {
    "evidence": "raw/engineering-skills.json",
    "metrics": {name: {field: value for field, value in row.items() if field != "cases_detail"}
                for name, row in engineering.items() if isinstance(row, dict)},
}
engineering = read(raw / "engineering-path.json")
measured["engineering_path"] = {
    "evidence": "raw/engineering-path.json", "hash_seeds": engineering["hash_seeds"],
    "scope": "Current source; published curriculum overlay off; matched cap arms within each graph.",
    "variants": {name: {k: v for k, v in row.items() if k in (
        "quality", "admitted_prerequisite_edges", "reproducible_across_hash_seeds", "steps_sha256")}
        for name, row in engineering["variants"].items()},
}
with (run / "BASELINE_RESULTS.json").open("w", encoding="utf-8") as handle:
    json.dump(output, handle, indent=2, allow_nan=False)
    handle.write("\n")
print(f"Structured results assembled for {len(checks)} captured commands.")

