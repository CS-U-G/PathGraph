"""Build independent-review packet templates from synthetic cases and fixed candidate pools."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
from random import Random

HERE = Path(__file__).resolve().parent
JUDGMENT_FIELDS = ("case_id", "option_id", "career_fit", "readiness", "difficulty_fit",
                   "constraint_fit", "uncertainty", "relevance_now", "rationale")
CASE_FIELDS = ("case_id", "goal_feasibility", "evidence_clarification",
               "missing_candidate_description", "missing_candidate_rationale")
def write_json(path, data):
    with path.open("x", encoding="utf-8") as file:
        json.dump(data, file, ensure_ascii=False, indent=2, sort_keys=True)
        file.write("\n")
def write_csv(path, fields, rows):
    with path.open("x", encoding="utf-8", newline="") as file:
        out = csv.DictWriter(file, fieldnames=fields)
        out.writeheader()
        out.writerows(rows)
def opaque(kind, value):
    value = f"study-now-dry-run-v1/{kind}/{value}"
    return hashlib.sha256(value.encode()).hexdigest()[:14]
def catalogue(filename):
    data = json.loads((Path("data/processed") / filename).read_bytes())
    out = {}
    for value in data:
        out.setdefault(value["preferredLabel"], []).append(value["conceptUri"])
    return out
def exactly_one(items, key):
    values = items.get(key, [])
    if len(values) != 1:
        raise ValueError(f"Expected one canonical ID for {key!r}: {values}")
    return values[0]
def build(destination):
    spec = json.loads((HERE / "design-cases.json").read_bytes())
    skills = catalogue("skills.json")
    roles = catalogue("occupations.json")
    packets = {}
    mapping = {}
    for arm in ("A", "B"):
        folder = destination / f"reviewer-{arm}"
        folder.mkdir()
        cases = []
        for group in spec["roles"]:
            role = group["role"]
            role_uri = exactly_one(roles, role)
            for tag, goal, evidence, constraints in group["cases"]:
                case_id = opaque("case", f"{role}/{tag}")
                internal = {"occupational_uri": role_uri, "sampling_stratum": tag, "options": {}}
                options = []
                specs = [(key, spec["skills"][key], "skill") for key in group["pool"]]
                specs.extend((key, spec["actions"][key], "action") for key in spec["actions"])
                for key, (label, description), kind in specs:
                    option_id = opaque("option", f"{case_id}/{key}")
                    concept = exactly_one(skills, label) if kind == "skill" else None
                    internal["options"][option_id] = {"skill_uri": concept, "action": key if concept is None else None}
                    options.append({"option_id": option_id, "title": label, "activity": description})
                Random(f"{arm}/{case_id}").shuffle(options)
                cases.append({"case_id": case_id, "occupation": role, "target_track": group["track"],
                              "goal": goal, "evidence": evidence, "constraints": constraints, "options": options})
                mapping[case_id] = internal
        Random(f"cases/{arm}").shuffle(cases)
        packets[arm] = cases
        write_json(folder / "packet.json", {"packet_version": spec["version"], "review_form": arm, "cases": cases})
        write_json(folder / "attestation.json", {
            "reviewer_code": None, "domain_qualification": None, "role_scope": None,
            "independent_of_algorithm_development": None, "prior_result_access": None,
            "worked_without_other_ratings": None, "approval_to_proceed_from_custodian": None,
            "date": None,
        })
        write_csv(folder / "judgments.csv", JUDGMENT_FIELDS, (
            {"case_id": case["case_id"], "option_id": opt["option_id"]}
            for case in cases for opt in case["options"]))
        write_csv(folder / "case-notes.csv", CASE_FIELDS, (
            {"case_id": case["case_id"]} for case in cases))
        md = ["# Study-now reviewer packet " + arm, "",
              "Use the rubric supplied alongside this packet. Record ratings in judgments.csv and case-level notes in case-notes.csv. Each item is a proposed next activity.", ""]
        for case in cases:
            md.extend([f"## {case['case_id']} · {case['occupation']} · {case['target_track']}", "",
                       case["goal"], "", "**Evidence** " + case["evidence"], "",
                       "**Constraints** " + case["constraints"], "",
                       "| Option ID | Activity |", "| --- | --- |"])
            md.extend(f"| {opt['option_id']} | {opt['title']}. {opt['activity']} |" for opt in case["options"])
            md.append("")
        with (folder / "PACKET.md").open("x", encoding="utf-8") as file:
            file.write("\n".join(md) + "\n")
    write_json(destination / "custodian-id-map.json", mapping)
    write_json(destination / "label-receipts.json", {
        "version": "study-now-label-receipts-v1", "status": "pending_independent_review",
        "independent_reviewers_received": 0, "case_labels_received": 0, "option_labels_received": 0,
        "adjudicated_labels_received": 0, "inputs": [],
    })
    print(f"{len(packets['A'])} cases and {sum(len(c['options']) for c in packets['A'])} options per reviewer")
def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path)
    args = parser.parse_args()
    args.destination.mkdir()
    build(args.destination)
if __name__ == "__main__":
    main()

