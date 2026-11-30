"""Custodian-side validation of blinded packets and completed paired submissions."""
import argparse
from collections import Counter
import csv
from datetime import date
import hashlib
import json
from pathlib import Path
import re
import sys

OPTION_FIELDS = {
    "career_fit": ("direct", "enabling", "tangential", "none", "unclear"),
    "readiness": ("ready", "blocked", "unknown", "not_applicable"),
    "difficulty_fit": ("too_easy", "suitable", "too_hard", "unknown", "not_applicable"),
    "constraint_fit": ("fits", "violates", "unknown"),
    "uncertainty": ("low", "medium", "high"),
    "relevance_now": ("0", "1", "2", "3"),
}
FEASIBILITY = {"feasible", "infeasible", "insufficient_evidence"}
CASE_FIELDS = ("goal_feasibility", "evidence_clarification", "missing_candidate_description", "missing_candidate_rationale")
EDGE_FIELDS = {
    "source_check": ("verified", "mismatch", "unavailable"),
    "scope_fit": ("within_claimed_scope", "narrower_scope", "out_of_scope", "uncertain"),
    "prerequisite_mapping": ("exact", "narrower", "broader", "wrong", "uncertain"),
    "dependent_mapping": ("exact", "narrower", "broader", "wrong", "uncertain"),
    "direction": ("as_proposed", "reversed", "neither", "uncertain"),
    "classification": ("hard", "advisory", "similarity", "uncertain"),
    "decision": ("accept_scoped", "reject", "request_more_evidence"),
    "uncertainty": ("low", "medium", "high"),
}
SCOPE_FIELDS = ("confirmed_scope", "rationale", "further_evidence_needed")
CASE_KEYS = {"case_id", "occupation", "target_track", "goal", "evidence", "constraints", "options"}
OPTION_KEYS = {"option_id", "title", "activity"}
ATTESTATION_KEYS = {
    "approval_to_proceed_from_custodian", "date", "domain_qualification", "independent_of_algorithm_development",
    "prior_result_access", "reviewer_code", "role_scope", "worked_without_other_ratings",
}

def require(condition, message):
    if not condition:
        raise ValueError(message)

def read_json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def write_json(path, result):
    with path.open("x", encoding="utf-8") as file:
        json.dump(result, file, ensure_ascii=False, indent=2, allow_nan=False)
        file.write("\n")

def required_text(value):
    return isinstance(value, str) and bool(value.strip())

def packet(path):
    doc = read_json(path)
    require(set(doc) == {"packet_version", "review_form", "cases"}, "Unexpected blinded packet fields")
    require(required_text(doc["packet_version"]), "Missing packet version")
    cases = {}
    for case in doc["cases"]:
        require(set(case) == CASE_KEYS, "Unexpected case fields in blinded packet")
        require(all(required_text(case[key]) for key in CASE_KEYS - {"options"}), "Blank case fields")
        case_id = case["case_id"]
        require(case_id not in cases, f"Duplicate case ID {case_id}")
        choices = {}
        for item in case["options"]:
            require(set(item) == OPTION_KEYS and all(map(required_text, item.values())), f"Invalid option in {case_id}")
            option_id = item["option_id"]
            require(option_id not in choices, f"Duplicate option {case_id}/{option_id}")
            choices[option_id] = item
        require(bool(choices), f"No options in {case_id}")
        cases[case_id] = {**case, "options": choices}
    require(bool(cases), "A packet must contain at least one case")
    return doc, cases

def paired_packets(path_a, path_b):
    doc_a, cases_a = packet(path_a)
    doc_b, cases_b = packet(path_b)
    require((doc_a["review_form"], doc_b["review_form"]) == ("A", "B"), "Expected packet forms A and B")
    require(doc_a["packet_version"] == doc_b["packet_version"], "Packet versions differ")
    require(cases_a == cases_b, "Blinded packets differ in case or option contents")
    views = [list(cases_a), list(cases_b)]
    reordered = sum(list(cases_a[key]["options"]) != list(cases_b[key]["options"]) for key in cases_a)
    return cases_a, {
        "packet_version": doc_a["packet_version"],
        "cases": len(cases_a),
        "options_per_view": sum(len(case["options"]) for case in cases_a.values()),
        "same_case_and_option_content": True,
        "different_case_order": views[0] != views[1],
        "reordered_cases": reordered,
        "packet_a_sha256": sha(path_a), "packet_b_sha256": sha(path_b),
    }

def csv_rows(path, required, keys, expected):
    rows = {}
    with path.open(encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        require(reader.fieldnames is not None and len(reader.fieldnames) == len(required)
                and set(reader.fieldnames) == set(required), f"Unexpected columns in {path.name}")
        for line, row in enumerate(reader, 2):
            require(None not in row and all(value is not None for value in row.values()),
                    f"Malformed CSV record {line} in {path.name}")
            key = tuple(row[name].strip() for name in keys)
            require(key in expected and key not in rows, f"Unexpected or duplicate ID {key} in {path.name}")
            rows[key] = {name: value.strip() for name, value in row.items()}
    require(rows.keys() == expected,
            f"Incomplete {path.name}: {len(expected - rows.keys())} expected IDs missing")
    return rows

def attestation(folder, occupations):
    path = folder / "attestation.json"
    info = read_json(path)
    require(set(info) == ATTESTATION_KEYS, "Unexpected attestation fields")
    code = info["reviewer_code"]
    require(isinstance(code, str) and re.fullmatch(r"[A-Za-z0-9_-]{2,24}", code), "Missing or invalid pseudonymous reviewer code")
    require(required_text(info["domain_qualification"]), f"Qualification declaration missing for {code}")
    roles = info["role_scope"]
    require(isinstance(roles, list) and all(required_text(role) for role in roles)
            and occupations <= set(roles), f"Declared role scope incomplete for {code}")
    require(isinstance(info["date"], str), f"Attestation date missing for {code}")
    date.fromisoformat(info["date"])
    require(info["independent_of_algorithm_development"] is True and info["worked_without_other_ratings"] is True
            and info["approval_to_proceed_from_custodian"] is True and info["prior_result_access"] is False,
            f"Independence/custodian declaration missing or ineligible for {code}; retain for restricted review")
    return {"reviewer_code": code, "date": info["date"], "scope": roles, "attestation_sha256": sha(path)}

def agree(values_a, values_b, ordinal=None):
    n = len(values_a)
    require(n > 0 and n == len(values_b), "Agreement requires paired labels")
    observed_exact = sum(a == b for a, b in zip(values_a, values_b)) / n
    counts_a, counts_b = Counter(values_a), Counter(values_b)
    if ordinal:
        positions = {value: i for i, value in enumerate(ordinal)}
        def weight(a, b):
            return ((positions[a] - positions[b]) / (len(ordinal) - 1)) ** 2
    else:
        def weight(a, b):
            return int(a != b)
    observed = sum(weight(a, b) for a, b in zip(values_a, values_b)) / n
    expected = sum(na * nb * weight(a, b) for a, na in counts_a.items() for b, nb in counts_b.items()) / n ** 2
    return {"n": n, "exact_agreement": observed_exact, "method": "quadratic_weighted_cohen_kappa" if ordinal else "cohen_kappa",
            "kappa": 1 - observed / expected if expected else None,
            "kappa_unavailable_reason": None if expected else "no expected disagreement under the observed marginals"}

def allowed(row, fields, key):
    for field, values in fields.items():
        require(row[field] in values, f"{key}: invalid or blank {field}")

def study_submission(folder, cases):
    option_ids = {(cid, oid) for cid, case in cases.items() for oid in case["options"]}
    notes = csv_rows(folder / "case-notes.csv", ("case_id", *CASE_FIELDS), ("case_id",), {(cid,) for cid in cases})
    ratings = csv_rows(folder / "judgments.csv", ("case_id", "option_id", *OPTION_FIELDS, "rationale"),
                       ("case_id", "option_id"), option_ids)
    for key, row in ratings.items():
        allowed(row, OPTION_FIELDS, key)
        require(bool(row["rationale"]), f"{key}: rationale required")
        require(not (row["readiness"] == "blocked" or row["constraint_fit"] == "violates")
                or row["relevance_now"] == "0", f"{key}: blocked or constraint-violating activity must be grade 0")
    for key, row in notes.items():
        allowed(row, {"goal_feasibility": FEASIBILITY}, key)
        require(row["goal_feasibility"] == "feasible" or bool(row["evidence_clarification"]),
                f"{key}: identify the blocker or unknown evidence")
        require(bool(row["missing_candidate_description"]) == bool(row["missing_candidate_rationale"]),
                f"{key}: supply both missing-candidate description and rationale, or leave both blank")
    receipt = attestation(folder, {case["occupation"] for case in cases.values()})
    receipt["judgments_sha256"] = sha(folder / "judgments.csv")
    receipt["case_notes_sha256"] = sha(folder / "case-notes.csv")
    return receipt, ratings, notes

def differences(left, right, fields, required):
    output = []
    for key in sorted(left):
        for field in fields:
            if left[key][field] != right[key][field]:
                output.append({"ids": list(key), "field": field, "reviewer_a_value": left[key][field],
                               "reviewer_b_value": right[key][field], "adjudication_required": field in required})
    return output

def study(args):
    cases, report = paired_packets(args.packet_a, args.packet_b)
    require(args.partition == "calibration" or not report["packet_version"].startswith("study-now-dry-run"),
            "The Phase 2 dry-run packets can only be used for calibration")
    a_receipt, a_ratings, a_notes = study_submission(args.submission_a, cases)
    b_receipt, b_ratings, b_notes = study_submission(args.submission_b, cases)
    require(a_receipt["reviewer_code"] != b_receipt["reviewer_code"], "Two distinct reviewers are required")
    fields = ("relevance_now", "readiness", "constraint_fit", "uncertainty", "career_fit", "difficulty_fit")
    measures = {}
    for field in fields:
        a_values = [a_ratings[key][field] for key in sorted(a_ratings)]
        b_values = [b_ratings[key][field] for key in sorted(a_ratings)]
        ordinal = OPTION_FIELDS[field] if field in {"relevance_now", "uncertainty"} else None
        measures[field] = agree(a_values, b_values, ordinal)
    measures["goal_feasibility"] = agree([a_notes[key]["goal_feasibility"] for key in sorted(a_notes)],
                                         [b_notes[key]["goal_feasibility"] for key in sorted(a_notes)])
    flags = differences(a_ratings, b_ratings, fields, {"relevance_now", "readiness", "constraint_fit"})
    flags += differences(a_notes, b_notes, ("goal_feasibility",), {"goal_feasibility"})
    return {**report, "status": "technical_validation_passed_only", "partition": args.partition,
            "independence_verified_by_software": False,
            "reviewer_receipts": [a_receipt, b_receipt], "pre_adjudication_agreement": measures,
            "disagreements": flags, "required_adjudication_count": sum(flag["adjudication_required"] for flag in flags)}

def prerequisite_submission(folder, proposals):
    ratings = csv_rows(folder / "decisions.csv", ("id", *EDGE_FIELDS, *SCOPE_FIELDS), ("id",), {(key,) for key in proposals})
    for key, row in ratings.items():
        allowed(row, EDGE_FIELDS, key)
        require(bool(row["rationale"]), f"{key}: rationale required")
        if row["decision"] == "accept_scoped":
            require(row["source_check"] == "verified" and row["scope_fit"] in {"within_claimed_scope", "narrower_scope"}
                    and row["direction"] == "as_proposed" and row["classification"] != "uncertain"
                    and row["prerequisite_mapping"] not in {"wrong", "uncertain"}
                    and row["dependent_mapping"] not in {"wrong", "uncertain"}
                    and bool(row["confirmed_scope"]), f"{key}: accepted pair lacks source, direction, mapping or scope")
            require(row["classification"] != "hard" or row["uncertainty"] != "high", f"{key}: hard acceptance has high uncertainty")
        if row["decision"] == "request_more_evidence":
            require(bool(row["further_evidence_needed"]), f"{key}: specify the missing evidence")
    receipt = attestation(folder, {row["occupation"] for row in proposals.values()})
    receipt["decisions_sha256"] = sha(folder / "decisions.csv")
    return receipt, ratings

def prerequisites(args):
    payload = read_json(args.packet)
    proposals = {row["id"]: row for row in payload["proposals"]}
    require(bool(proposals) and len(proposals) == len(payload["proposals"]), "Missing or duplicate prerequisite IDs")
    a_receipt, a_ratings = prerequisite_submission(args.submission_a, proposals)
    b_receipt, b_ratings = prerequisite_submission(args.submission_b, proposals)
    require(a_receipt["reviewer_code"] != b_receipt["reviewer_code"], "Two distinct reviewers are required")
    fields = tuple(EDGE_FIELDS) + ("confirmed_scope",)
    core = set(fields) - {"uncertainty"}
    flags = differences(a_ratings, b_ratings, fields, core)
    measures = {field: agree([a_ratings[key][field] for key in sorted(a_ratings)],
                             [b_ratings[key][field] for key in sorted(b_ratings)],
                             EDGE_FIELDS["uncertainty"] if field == "uncertainty" else None)
                for field in EDGE_FIELDS}
    return {"status": "technical_validation_passed_only", "evidence_packet_sha256": sha(args.packet),
            "pairs": len(proposals), "reviewer_receipts": [a_receipt, b_receipt],
            "independence_verified_by_software": False, "pre_adjudication_agreement": measures,
            "disagreements": flags, "required_adjudication_count": sum(flag["adjudication_required"] for flag in flags),
            "graph_admission_authorized": False}

def form_csv(path, fields, rows):
    with path.open("x", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)

def prepare_forms(args):
    paired_packets(args.packet_a, args.packet_b)
    args.destination.mkdir()
    for folder_name, packet_path in (("reviewer-A", args.packet_a), ("reviewer-B", args.packet_b)):
        folder = args.destination / folder_name
        folder.mkdir()
        (folder / "packet.json").write_bytes(packet_path.read_bytes())
        _, cases = packet(packet_path)
        form_csv(folder / "judgments.csv", ("case_id", "option_id", *OPTION_FIELDS, "rationale"),
                 ({"case_id": cid, "option_id": oid} for cid, case in cases.items() for oid in case["options"]))
        form_csv(folder / "case-notes.csv", ("case_id", *CASE_FIELDS),
                 ({"case_id": cid} for cid in cases))
        write_json(folder / "attestation.json", {key: None for key in sorted(ATTESTATION_KEYS)})

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    check = commands.add_parser("check-packets")
    forms = commands.add_parser("prepare-forms")
    forms.add_argument("--destination", type=Path, required=True)
    review = commands.add_parser("study")
    edge = commands.add_parser("prerequisites")
    for sub in (check, forms, review):
        sub.add_argument("--packet-a", type=Path, required=True)
        sub.add_argument("--packet-b", type=Path, required=True)
    review.add_argument("--partition", choices=("calibration", "development", "validation", "locked_test"), required=True)
    edge.add_argument("--packet", type=Path, required=True)
    for sub in (review, edge):
        sub.add_argument("--submission-a", type=Path, required=True)
        sub.add_argument("--submission-b", type=Path, required=True)
        sub.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    try:
        if args.command == "prepare-forms":
            prepare_forms(args)
            print("Two paired reviewer forms prepared.")
            return
        if args.command == "check-packets":
            _, result = paired_packets(args.packet_a, args.packet_b)
            print(json.dumps(result, indent=2))
            return
        result = study(args) if args.command == "study" else prerequisites(args)
        write_json(args.report, result)
        print(f"Technical validation passed. {result['required_adjudication_count']} required adjudication flags.")
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        print(f"Validation stopped: {error}", file=sys.stderr)
        raise SystemExit(2) from None

if __name__ == "__main__":
    main()

