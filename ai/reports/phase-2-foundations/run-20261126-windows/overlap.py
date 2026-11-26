"""Build a deterministic source-indexed view of the retained external job-text archive."""
import argparse
from collections import Counter, defaultdict
import csv
import hashlib
import io
import json
from pathlib import Path
import unicodedata
from zipfile import ZipFile

SUBSETS = ("tech_validation", "house_validation", "tech_test", "house_test", "techwolf_test")
def hash_value(value):
    return hashlib.sha256(value.encode("utf-8")).hexdigest()
def normalize(text):
    return " ".join(text.casefold().split())
def normalize_extended(text):
    return normalize(unicodedata.normalize("NFKC", text))
def split(subset):
    return subset.rsplit("_", 1)[1]
def load(archive):
    rows = {}
    members = {}
    for subset in SUBSETS:
        suffix = f"/data/{subset}_annotations.csv"
        member, = [path for path in archive.namelist() if path.endswith(suffix)]
        members[subset] = member
        with archive.open(member) as data:
            rows[subset] = list(csv.DictReader(io.TextIOWrapper(data, encoding="utf-8-sig", newline="")))
    return rows, members
def index(rows, key):
    groups = defaultdict(lambda: defaultdict(list))
    for subset in SUBSETS:
        for row_id, row in enumerate(rows[subset], 1):
            groups[key(row["sentence"])][subset].append(row_id)
    return groups
def crosses(refs):
    return {split(subset) for subset in refs} == {"test", "validation"}
def signature(row, norm):
    return tuple((field, norm(value)) for field, value in row.items())
def build(archive_path):
    with ZipFile(archive_path) as archive:
        rows, members = load(archive)
    exact = index(rows, lambda text: text)
    phase1 = index(rows, normalize)
    extended = index(rows, normalize_extended)
    cross = {text for text, refs in extended.items() if crosses(refs)}
    overlap = {}
    for name, groups in (("exact", exact), ("phase1_normalized", phase1), ("nfkc_normalized", extended)):
        overlap[name] = {
            "sentence_groups": len(groups),
            "cross_partition_groups": sum(crosses(refs) for refs in groups.values()),
            "cross_subset_same_partition_groups": sum(len(refs) > 1 and not crosses(refs) for refs in groups.values()),
            "groups_with_multiple_records": sum(sum(map(len, refs.values())) > 1 for refs in groups.values()),
        }
    manifest = {
        "version": "esco-jobtext-dedup-view-v1",
        "status": "technically_frozen_previously_exposed",
        "archive_sha256": hashlib.sha256(archive_path.read_bytes()).hexdigest(),
        "subsets_to_members": members,
        "record_index": "1-indexed logical CSV record after header",
        "group_key": "SHA-256 of NFKC, casefold, and collapsed whitespace sentence",
        "policies": {
            "cross_partition": "Quarantine the complete normalized sentence group from both partitions.",
            "within_subset": "Keep the first byte-for-byte field-equivalent annotation. Preserve raw spelling, spans, distinct labels, and all source row mappings.",
            "within_partition": "Distinct subsets retain their original annotations. For pooled evaluation weight a normalized sentence group once, reporting subset scores separately.",
        },
        "duplicate_summary": overlap,
        "subsets": {},
        "cross_partition_sentence_groups": [],
        "within_partition_cross_subset_groups": [],
        "retained_groups": {},
        "normalized_only_annotation_matches": [],
    }
    dropped = Counter()
    exact_duplicate_rows = Counter()
    normalized_duplicate_annotations = Counter()
    originals = defaultdict(set)
    retained = defaultdict(set)
    for sentence, refs in sorted(extended.items()):
        group_id = hash_value(sentence)
        exact_variants = {rows[sub][i-1]["sentence"] for sub, ids in refs.items() for i in ids}
        for sub in refs:
            originals[sub].add(group_id)
        if sentence in cross:
            manifest["cross_partition_sentence_groups"].append({
                "sentence_sha256": group_id, "source_records": dict(refs),
                "also_crossed_before_nfkc": any(crosses(phase1[normalize(text)]) for text in exact_variants),
                "also_exact_overlap": any(crosses(exact[text]) for text in exact_variants),
            })
        elif len(refs) > 1:
            manifest["within_partition_cross_subset_groups"].append(
                {"sentence_sha256": group_id, "source_records": dict(refs)})
        group = {}
        for sub, ids in refs.items():
            seen = {}
            normalized_seen = {}
            aliases = {}
            keep = []
            for record in ids:
                row = rows[sub][record-1]
                raw_signature = signature(row, lambda field: field)
                normalized_signature = signature(row, normalize_extended)
                if normalized_signature in normalized_seen:
                    normalized_duplicate_annotations[sub] += 1
                    earlier_record, earlier_raw = normalized_seen[normalized_signature]
                    if raw_signature != earlier_raw and raw_signature not in seen:
                        manifest["normalized_only_annotation_matches"].append({
                            "subset": sub, "sentence_sha256": group_id,
                            "first_record": earlier_record, "matching_record": record,
                            "field_names": [name for (name, first), (_, later) in zip(earlier_raw, raw_signature)
                                            if first != later],
                            "quarantined": sentence in cross,
                        })
                else:
                    normalized_seen[normalized_signature] = record, raw_signature
                if raw_signature in seen:
                    exact_duplicate_rows[sub] += 1
                    aliases[str(record)] = seen[raw_signature]
                    continue
                seen[raw_signature] = record
                if sentence not in cross:
                    keep.append(record)
            if sentence in cross:
                dropped[sub] += len(ids)
            else:
                retained[sub].add(group_id)
                group[sub] = {"retained_records": keep, "exact_duplicate_record_to_kept": aliases}
        if group:
            manifest["retained_groups"][group_id] = group
    for sub in SUBSETS:
        kept = sum(len(refs[sub]["retained_records"]) for refs in manifest["retained_groups"].values() if sub in refs)
        manifest["subsets"][sub] = {
            "original_rows": len(rows[sub]), "original_exact_sentences": len({r["sentence"] for r in rows[sub]}),
            "original_phase1_normalized_sentences": len({normalize(r["sentence"]) for r in rows[sub]}),
            "original_nfkc_sentence_groups": len(originals[sub]),
            "cross_partition_quarantined_rows": dropped[sub],
            "original_exact_duplicate_annotation_rows": exact_duplicate_rows[sub],
            "original_nfkc_duplicate_annotation_rows": normalized_duplicate_annotations[sub],
            "retained_rows": kept, "retained_nfkc_sentence_groups": len(retained[sub]),
            "retained_subset_exact_duplicates_removed": len(rows[sub]) - dropped[sub] - kept,
        }
    return manifest, rows

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--materialize", type=Path, help="Optional fresh directory for local filtered CSVs")
    args = parser.parse_args()
    manifest, rows = build(args.archive)
    if args.materialize and args.materialize.exists():
        parser.error("Choose a new directory for materialization.")
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump(manifest, handle, indent=2, sort_keys=True)
        handle.write("\n")
    if args.materialize:
        args.materialize.mkdir()
        for sub in SUBSETS:
            kept = sorted(record for refs in manifest["retained_groups"].values()
                          if sub in refs for record in refs[sub]["retained_records"])
            with (args.materialize / f"{sub}_annotations.csv").open("x", encoding="utf-8", newline="") as handle:
                writer = csv.DictWriter(handle, fieldnames=list(rows[sub][0]))
                writer.writeheader()
                writer.writerows(rows[sub][record-1] for record in kept)
    print(json.dumps({"overlap": manifest["duplicate_summary"], "subsets": manifest["subsets"]}, indent=2))
if __name__ == "__main__":
    main()

