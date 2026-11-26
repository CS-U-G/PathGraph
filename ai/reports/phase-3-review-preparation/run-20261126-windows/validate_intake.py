"""Validate de-identified case intake and assignment in the custodian's environment."""
import argparse
from collections import Counter, defaultdict
from datetime import date
from itertools import combinations
from pathlib import Path
import re
import sys
import unicodedata

from validate_submissions import read_json, require, required_text, sha, write_json

PARTITIONS = {"unassigned", "calibration", "development", "validation", "locked_test"}
LEVELS = {"beginner", "developing", "transition"}
TAGS = {"ambiguous_evidence", "conflicting_evidence", "instructional_blocker", "environment_blocker", "infeasible_goal", "prior_mastery"}
KIND = {"real", "synthetic"}
EVIDENCE = {"observed_task", "self_report", "course_mention", "conflicting", "unknown"}
EXPOSURE = {"verified_no_prior_case_exposure", "exposed", "unknown"}
CASE_FIELDS = {"case_id", "origin", "occupation_uri", "target_track", "level", "near_term_goal",
               "evidence", "constraints", "sampling_tags", "provenance", "partition"}

def code(value):
    return isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_-]{2,40}", value)

def tokens(value):
    normalized = unicodedata.normalize("NFKC", value).casefold()
    return re.findall(r"\w+", normalized)

def normalize(value):
    return " ".join(unicodedata.normalize("NFKC", value).casefold().split())

def components(case):
    yield case["target_track"]
    yield case["near_term_goal"]
    for item in case["evidence"]:
        yield item["statement"]
    for key in ("budget", "access_and_tools", "language"):
        yield case["constraints"][key]

def validate_case(case, occupations):
    require(set(case) == CASE_FIELDS, "Unexpected or missing case intake fields")
    cid = case["case_id"]
    require(code(cid), "Case ID must be an opaque code")
    require(case["occupation_uri"] in occupations, f"{cid}: unknown catalogue occupation")
    for field, values in (("origin", KIND), ("partition", PARTITIONS), ("level", LEVELS)):
        require(case[field] in values, f"{cid}: invalid {field}")
    require(all(required_text(case[key]) for key in ("target_track", "near_term_goal")), f"{cid}: missing track or goal")
    require(isinstance(case["sampling_tags"], list) and set(case["sampling_tags"]) <= TAGS
            and len(set(case["sampling_tags"])) == len(case["sampling_tags"]), f"{cid}: invalid or duplicate sampling tags")
    constraints = case["constraints"]
    require(set(constraints) == {"session_minutes", "budget", "access_and_tools", "language"}, f"{cid}: invalid constraints fields")
    require(type(constraints["session_minutes"]) is int and constraints["session_minutes"] > 0,
            f"{cid}: session_minutes must be a positive integer")
    require(all(required_text(constraints[key]) for key in ("budget", "access_and_tools", "language")), f"{cid}: incomplete constraints")
    evidence = case["evidence"]
    require(isinstance(evidence, list) and evidence, f"{cid}: provide evidence or explicitly record unknown")
    for row in evidence:
        require(set(row) == {"source_type", "statement"} and row["source_type"] in EVIDENCE
                and required_text(row["statement"]), f"{cid}: invalid learner evidence")
    provenance = case["provenance"]
    require(set(provenance) == {"collection_date", "source_group", "learner_group", "scenario_family",
                                "consent_status", "prior_exposure", "exposure_check_reference"},
            f"{cid}: invalid provenance fields")
    date.fromisoformat(provenance["collection_date"])
    require(all(code(provenance[key]) for key in ("source_group", "learner_group", "scenario_family", "exposure_check_reference")),
            f"{cid}: missing pseudonymous grouping or exposure check reference")
    require(provenance["prior_exposure"] in EXPOSURE, f"{cid}: unknown exposure vocabulary")
    if case["origin"] == "real":
        require(provenance["consent_status"] in {"consented", "authorized_reuse"},
                f"{cid}: real case needs documented consent or authorized reuse")
    else:
        require(provenance["consent_status"] == "not_applicable"
                and case["partition"] in {"calibration", "unassigned"}, f"{cid}: synthetic case may only be used for calibration")
    if case["partition"] in {"development", "validation", "locked_test"}:
        require(provenance["prior_exposure"] == "verified_no_prior_case_exposure",
                f"{cid}: previously exposed or unknown cases are ineligible for the fresh panel")

def check(path, catalogue, threshold):
    doc = read_json(path)
    require(set(doc) == {"version", "cases"} and doc["version"] == "fresh-study-now-intake-v1"
            and isinstance(doc["cases"], list), "Unexpected intake schema")
    records = doc["cases"]
    occupations = {row["conceptUri"]: row["preferredLabel"] for row in read_json(catalogue)}
    seen_ids = set()
    spaces = defaultdict(list)
    by_partition = Counter()
    counts = Counter()
    levels = Counter()
    tags = Counter()
    signals = []
    for case in records:
        validate_case(case, occupations)
        cid = case["case_id"]
        require(cid not in seen_ids, f"Duplicate case ID {cid}")
        seen_ids.add(cid)
        part = case["partition"]
        occupation = occupations[case["occupation_uri"]]
        by_partition[part] += 1
        counts[(part, case["origin"])] += 1
        levels[(part, occupation, case["level"])] += 1
        tags.update((part, occupation, tag) for tag in case["sampling_tags"])
        for field in ("source_group", "learner_group", "scenario_family"):
            key = case["provenance"][field]
            spaces[(field, key)].append((cid, part))
        normalized = (normalize(case["near_term_goal"]),
                      tuple(sorted(normalize(part) for part in components(case))),
                      case["constraints"]["session_minutes"])
        terms = tokens(case["near_term_goal"])
        shingles = set(zip(terms, terms[1:], terms[2:]))
        signals.append((cid, part, normalized, shingles))
    violations = []
    for (kind, key), members in sorted(spaces.items()):
        splits = {part for _, part in members if part != "unassigned"}
        if len(splits) > 1:
            violations.append({"kind": "cross_partition_group", "field": kind, "group_code": key, "members": members})
    for a, b in combinations(signals, 2):
        a_id, a_split, a_signature, a_shingle = a
        b_id, b_split, b_signature, b_shingle = b
        if a_signature == b_signature:
            violations.append({"kind": "normalized_duplicate", "case_ids": [a_id, b_id],
                               "partitions": [a_split, b_split]})
        elif a_shingle and b_shingle:
            similarity = len(a_shingle & b_shingle) / len(a_shingle | b_shingle)
            if similarity >= threshold:
                violations.append({"kind": "near_duplicate_review", "case_ids": [a_id, b_id],
                                   "partitions": [a_split, b_split], "goal_trigram_jaccard": round(similarity, 4)})
    return {
        "schema_version": "fresh-study-now-intake-v1",
        "intake_sha256": sha(path), "occupation_catalogue_sha256": sha(catalogue),
        "cases": len(records), "counts_by_partition": dict(sorted(by_partition.items())),
        "counts_by_partition_origin": [{"partition": p, "origin": k, "n": n} for (p,k),n in sorted(counts.items())],
        "counts_by_partition_role_level": [{"partition": p, "occupation": r, "level": l, "n": n}
                                          for (p,r,l),n in sorted(levels.items())],
        "tag_counts_by_partition_role": [{"partition": p, "occupation": r, "tag": t, "n": n}
                                         for (p,r,t),n in sorted(tags.items())],
        "near_duplicate_threshold": threshold, "checks_require_custodian_action": violations,
        "status": "empty_pending_collection" if not records else
                  "manual_duplicate_review_required" if violations else "technical_intake_checks_passed",
        "independence_or_consent_verified_by_software": False,
    }

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("intake", type=Path)
    parser.add_argument("--catalogue", type=Path, default=Path("data/processed/occupations.json"))
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--near-threshold", type=float, default=0.8)
    args = parser.parse_args()
    try:
        require(0 < args.near_threshold <= 1, "Near-duplicate threshold must fall in (0,1]")
        result = check(args.intake, args.catalogue, args.near_threshold)
        write_json(args.report, result)
        print(result["status"])
        if result["checks_require_custodian_action"]:
            raise SystemExit(3)
    except (ValueError, OSError, KeyError, TypeError, AttributeError) as error:
        print(f"Validation stopped: {error}", file=sys.stderr)
        raise SystemExit(2) from None

if __name__ == "__main__":
    main()

