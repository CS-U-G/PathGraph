"""Resolve canonical IDs and check the pilot against the loaded graph in memory."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import sys

import networkx as nx

from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.settings import settings

HERE = Path(__file__).resolve().parent
CLASSES = {"hard_prerequisite", "advisory_relation", "similarity", "uncertain"}
def write_json(path, data):
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, indent=2, ensure_ascii=False, sort_keys=True)
        file.write("\n")
def write_csv(path, rows):
    with path.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)
def resolve_exact(entries, label):
    uri, = [uri for uri, row in entries.items() if row.get("preferredLabel") == label]
    return uri
def cyclic_components(graph):
    return sorted(sorted(c) for c in nx.strongly_connected_components(graph)
                  if len(c) > 1 or any(graph.has_edge(node, node) for node in c))
def relations(graph, pair):
    return [tag for tag, layer in (("strict", graph.prerequisite_graph), ("advisory", graph.advisory_prerequisites))
            if layer.has_edge(*pair)]
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    disk = json.loads((HERE / "prerequisite-source-review.json").read_bytes())
    seed = settings.seeds_dir / "prerequisites.csv"
    baseline = CompetencyGraph.from_processed_data(settings.processed_data_dir, seed,
                                                 include_curriculum_prerequisites=True,
                                                 include_inferred_prerequisites=False)
    inferred = CompetencyGraph.from_processed_data(settings.processed_data_dir, seed,
                                                 include_curriculum_prerequisites=True,
                                                 include_inferred_prerequisites=True)
    candidates = []
    packets = []
    forms = []
    flag_rows = []
    direct = set()
    hard = baseline.prerequisite_graph.copy()
    stress_hard = inferred.prerequisite_graph.copy()
    for row in disk:
        assert row["classification"] in CLASSES
        start = resolve_exact(baseline.skills, row["prerequisite_label"])
        end = resolve_exact(baseline.skills, row["dependent_label"])
        occ = resolve_exact(baseline.occupations, row["occupation"])
        pair = (start, end)
        reverse = pair[::-1]
        assert start != end and pair not in direct
        direct.add(pair)
        existing = relations(baseline, pair)
        current_reverse = relations(baseline, reverse)
        inferred_reverse = relations(inferred, reverse)
        if row["disposition"] == "corroborate_existing":
            assert existing
            expected = "strict" if row["classification"] == "hard_prerequisite" else "advisory"
            assert expected in existing
        else:
            assert not existing
        occupied = {req.skill_uri for req in baseline.get_occupation_requirements(occ)}
        provenance = {"source_review": "agent_verified_publisher_passage",
                      "independent_reviewer_decision": None, "independent_reviewer_disagreement": None,
                      "status": "pending_independent_review", "added_to_serving": False}
        flag_rows.append({
            "id": row["id"], "existing_same_direction": existing, "existing_reverse_direction": current_reverse,
            "inferred_mode_same_direction": relations(inferred, pair),
            "inferred_mode_reverse_direction": inferred_reverse,
            "dependent_matches_occupation_requirement": end in occupied,
            "prerequisite_matches_occupation_requirement": start in occupied,
        })
        identities = {"prerequisite_uri": start, "dependent_uri": end, "occupation_uri": occ}
        candidates.append({**row, **identities, **provenance})
        packets.append({k: row[k] for k in (
            "id", "occupation", "prerequisite_label", "dependent_label", "evidence", "course_scope")} | identities)
        forms.append({"id": row["id"], "decision": "", "direction": "", "classification": "",
                      "source_passage_verified": "", "scope_fit": "", "uncertainty": "", "rationale": ""})
        if row["classification"] == "hard_prerequisite" and not existing:
            hard.add_edge(*pair)
            stress_hard.add_edge(*pair)
    pairs_reversed = sum(pair[::-1] in direct for pair in direct) // 2
    checks = {
        "schema_version": 1, "candidate_count": len(candidates),
        "new_candidate_count": sum(row["disposition"] == "new_candidate" for row in candidates),
        "corroborations": sum(row["disposition"] == "corroborate_existing" for row in candidates),
        "class_counts": dict(Counter(row["classification"] for row in candidates)),
        "unique_directed_pairs": len(direct), "self_loops": 0, "candidate_reverse_pairs": pairs_reversed,
        "expected_same_direction_existing_pairs": sum(bool(row["existing_same_direction"]) for row in flag_rows),
        "serving_direct_reverse_conflicts": sum(bool(row["existing_reverse_direction"]) for row in flag_rows),
        "inferred_direct_reverse_conflicts": sum(bool(row["inferred_mode_reverse_direction"]) for row in flag_rows),
        "dependent_occupational_catalogue_links": sum(row["dependent_matches_occupation_requirement"] for row in flag_rows),
        "hard_graph_cycles_if_scoped_candidates_applied_globally": cyclic_components(hard),
        "inferred_hard_graph_cycles_if_scoped_candidates_applied_globally": cyclic_components(stress_hard),
        "default_serving_graph": {"strict": baseline.prerequisite_graph.number_of_edges(),
                                  "advisory": baseline.advisory_prerequisites.number_of_edges(),
                                  "input_sha256": baseline.input_sha256},
        "serving_graph_updates": 0, "independent_decisions": 0, "case_checks": flag_rows,
    }
    assert pairs_reversed == 0
    assert checks["serving_direct_reverse_conflicts"] == 0 and not checks["hard_graph_cycles_if_scoped_candidates_applied_globally"]
    args.destination.mkdir()
    write_json(args.destination / "pilot-candidates.json", {"version": "occupational-prerequisite-pilot-v1", "candidates": candidates})
    write_csv(args.destination / "pilot-candidates.csv", [
        {**{k: v for k, v in row.items() if k != "evidence"}, **{key: value for key, value in row["evidence"].items()}}
        for row in candidates])
    write_json(args.destination / "validation.json", checks)
    write_json(args.destination / "reviewer-evidence.json", {"version": "prerequisite-review-form-v1", "proposals": packets})
    write_csv(args.destination / "reviewer-decisions.csv", forms)
    print(json.dumps({k: v for k, v in checks.items() if k not in ("case_checks", "default_serving_graph")}, indent=2))
if __name__ == "__main__":
    main()

