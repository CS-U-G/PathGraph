"""Verify artifact freeze, baseline recovery, blind forms and external row conservation."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from xml.etree import ElementTree

import overlap

RUN = Path(__file__).resolve().parent
ROOT = Path.cwd().parent
BASELINE = Path(sys.argv[1])
ARCHIVE = Path("references/archives/Skill-Extraction-benchmark-main.zip")

def load(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))
def sha(path):
    with path.open("rb") as file:
        return hashlib.file_digest(file, "sha256").hexdigest()
def contained_rows(path, fieldnames):
    with path.open(encoding="utf-8-sig", newline="") as handle:
        data = list(csv.DictReader(handle))
    assert all(not value for row in data for field, value in row.items() if field not in fieldnames)
    return data
def identical_tree(original, replay):
    assert original.is_dir() and replay.is_dir()
    files = {p.relative_to(original) for p in original.rglob("*") if p.is_file()}
    assert files == {p.relative_to(replay) for p in replay.rglob("*") if p.is_file()}
    for file in files:
        assert sha(original / file) == sha(replay / file), file
def replay_script(script, output):
    result = subprocess.run([sys.executable, "-B", str(RUN / script), str(output)], check=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
    return result.stdout.decode("utf-8", errors="replace").strip()
def verify():
    manifest = load(RUN / "manifest.json")
    freeze = manifest["artifact_sha256"]
    excluded = set(manifest["checksum_exclusions"])
    assert set(freeze) == {p.relative_to(RUN).as_posix() for p in RUN.rglob("*")
                           if p.is_file() and p.name not in excluded}
    for key, spec in freeze.items():
        path = RUN / key
        assert path.stat().st_size == spec["bytes"] and sha(path) == spec["sha256"], path
    for key, value in manifest["input_sha256"].items():
        assert sha(ROOT / key) == value, key
    old = load(BASELINE / "manifest.json")
    assert sha(BASELINE / "manifest.json") == manifest["baseline"]["phase1_manifest_sha256"]
    for key, spec in old["files"].items():
        if key != "ai/docs/HANDOFF.md":
            assert sha(ROOT / key) == spec["sha256"], key
    old_ready = load(BASELINE / "raw/ranking-regression.json")["overall"]["serving-v1"]
    new_ready = load(RUN / "baseline-ready-now.json")["overall"]["serving-v1"]
    for data in (old_ready, new_ready):
        assert (data["precision_at_5"], data["ndcg_at_5"], data["zero_hit_cases"]) == (0.28, 0.2581, 2)
    new_curr = load(RUN / "baseline-spot-check/recommendation_quality_report.json")
    assert (new_curr["mean_precision_at_5"], new_curr["mean_ndcg_at_5"]) == (0.28, 0.2581)
    old_probe = load(BASELINE / "raw/api-split-probe-corrected.json")
    new_probe = load(RUN / "baseline-probe.json")
    assert old_probe == new_probe
    assert new_probe["request_limit_probe"] == {"configured": 50, "distinct_submitted": 51, "status_code": 200}
    coverage = new_probe["api_cold_starts"]
    assert (coverage["essential_expected"], coverage["essential_covered"], coverage["occupations"],
            coverage["roles_with_strict_checks"]) == (2226, 2226, 96, 5)
    test = ElementTree.parse(RUN / "graph-tests.xml").getroot().find("testsuite")
    assert int(test.attrib["tests"]) == 21 and all(int(test.attrib[key]) == 0 for key in ("failures", "errors", "skipped"))
    history = load(RUN / "repository-after.json")
    assert history["unexpected_changes"] == [] and history["existing_status_preserved"] and history["git_identity_preserved"]
    before_handoff = b"# PathGraph AI handoff"
    handoff = Path("docs/HANDOFF.md").read_bytes()
    assert handoff.startswith(before_handoff) or handoff.startswith(b"\xef\xbb\xbf" + before_handoff)
    assert b"Phase 1 baseline" in handoff and b"Phase 2 foundations" in handoff
    actual, rows = overlap.build(ARCHIVE)
    view = load(RUN / "overlap-view.json")
    assert actual == view
    assert all(view["duplicate_summary"][metric]["cross_partition_groups"] == 9
               for metric in ("exact", "phase1_normalized", "nfkc_normalized"))
    accounted = {sub: [] for sub in overlap.SUBSETS}
    for group in view["cross_partition_sentence_groups"]:
        refs = group["source_records"]
        assert set(refs) == {"tech_validation", "tech_test"}
        assert group["also_exact_overlap"] and group["also_crossed_before_nfkc"]
        for sub, records in refs.items():
            accounted[sub].extend(records)
            assert all(overlap.hash_value(overlap.normalize_extended(rows[sub][rid-1]["sentence"]))
                       == group["sentence_sha256"] for rid in records)
    for group_hash, refs in view["retained_groups"].items():
        assert len({overlap.split(sub) for sub in refs}) == 1
        for sub, group in refs.items():
            keep = group["retained_records"]
            dup = group["exact_duplicate_record_to_kept"]
            found = keep + list(map(int, dup))
            accounted[sub].extend(found)
            assert all(overlap.hash_value(overlap.normalize_extended(rows[sub][rid-1]["sentence"]))
                       == group_hash for rid in found)
            assert all(target in keep and rows[sub][int(source)-1] == rows[sub][target-1] for source, target in dup.items())
    for sub in overlap.SUBSETS:
        assert sorted(accounted[sub]) == list(range(1, len(rows[sub]) + 1))
        count = view["subsets"][sub]
        assert (count["original_rows"] == count["retained_rows"] + count["cross_partition_quarantined_rows"]
                + count["retained_subset_exact_duplicates_removed"])
    assert sum(s["retained_rows"] for s in view["subsets"].values()) == 2967
    assert len(view["normalized_only_annotation_matches"]) == 1
    prereq = load(RUN / "prerequisites/validation.json")
    assert prereq["candidate_count"] == prereq["unique_directed_pairs"] == 9
    assert prereq["corroborations"] == 3 and prereq["new_candidate_count"] == 6
    for key in ("serving_graph_updates", "independent_decisions", "candidate_reverse_pairs",
                "serving_direct_reverse_conflicts", "inferred_direct_reverse_conflicts"):
        assert prereq[key] == 0
    assert not prereq["hard_graph_cycles_if_scoped_candidates_applied_globally"]
    assert not prereq["inferred_hard_graph_cycles_if_scoped_candidates_applied_globally"]
    contained_rows(RUN / "prerequisites/reviewer-decisions.csv", {"id"})
    sample = load(RUN / "review/label-receipts.json")
    assert sample["option_labels_received"] == sample["independent_reviewers_received"] == 0
    assert manifest["partitions"]["locked_test"]["received_cases"] == 0
    assert manifest["independent_validation"] == "pending"
    order = {}
    declared_cases = {"case_id", "occupation", "target_track", "goal", "evidence", "constraints", "options"}
    custodian_map = load(RUN / "review/custodian-id-map.json")
    for arm in ("A", "B"):
        folder = RUN / "review" / f"reviewer-{arm}"
        packet = load(folder / "packet.json")
        assert len(packet["cases"]) == 24 and len(set(c["case_id"] for c in packet["cases"])) == 24
        assert set(Counter(c["occupation"] for c in packet["cases"]).values()) == {4}
        order[arm] = {}
        for case in packet["cases"]:
            assert case.keys() == declared_cases
            option_ids = [op["option_id"] for op in case["options"]]
            assert set(option_ids) == set(custodian_map[case["case_id"]]["options"]) and len(option_ids) == len(set(option_ids)) == 14
            assert all(op.keys() == {"option_id", "title", "activity"} for op in case["options"])
            order[arm][case["case_id"]] = option_ids
        judgments = contained_rows(folder / "judgments.csv", {"case_id", "option_id"})
        assert len(judgments) == 336
        assert {(row["case_id"], row["option_id"]) for row in judgments} == {
            (case, option) for case, options in order[arm].items() for option in options}
        assert len(contained_rows(folder / "case-notes.csv", {"case_id"})) == 24
        assert all(value is None for value in load(folder / "attestation.json").values())
    assert list(order["A"]) != list(order["B"])
    assert all(order["A"][k] != order["B"][k] and set(order["A"][k]) == set(order["B"][k]) for k in order["A"])
    with TemporaryDirectory(prefix="pathgraph-phase2-validate-") as folder:
        scratch = Path(folder)
        replay_script("build_packets.py", scratch / "review")
        identical_tree(RUN / "review", scratch / "review")
        replay_script("check_prerequisites.py", scratch / "prerequisites")
        identical_tree(RUN / "prerequisites", scratch / "prerequisites")
    links = 0
    for page in [*RUN.rglob("*.md"), Path("docs/HANDOFF.md")]:
        for dest in re.findall(r"\]\(([^)]+)\)", page.read_text(encoding="utf-8-sig")):
            if "://" not in dest:
                assert (page.parent / dest.partition("#")[0]).exists(), (page, dest)
                links += 1
    return {"status": "passed", "frozen_artifacts": len(freeze), "markdown_links_verified": links,
            "phase1_inputs_verified": len(old["files"]), "baseline_figures_verified": True, "existing_tests_passed": 21,
            "packet_regeneration_byte_identical": True, "prerequisite_regeneration_byte_identical": True,
            "external_view_regeneration_equal": True, "independent_labels_or_decisions_received": 0}
print(json.dumps(verify(), indent=2))

