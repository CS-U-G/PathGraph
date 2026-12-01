"""Generate a readable prerequisite sheet or atomically apply its decisions."""
from __future__ import annotations

import argparse
import csv
from pathlib import Path
from shutil import copytree, ignore_patterns
from tempfile import NamedTemporaryFile, TemporaryDirectory

from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import RELEASE_CAREERS
from pathgraph_ai.domain.prerequisite_review import REVIEW_FIELDS, TRACKS, VERDICTS
from pathgraph_ai.settings import settings
from scripts.compare_baselines import check_plan_dependencies

SHEET_FIELDS = ("learn_FIRST", "THEN_learn", "verdict", "prerequisite_id", "dependent_id")
LEGACY_READABLE_FIELDS = ("row", "tracks", "learn_FIRST", "THEN_learn", "tier", "why",
                          "verdict", "prerequisite_id", "dependent_id")
READABLE_FIELDS = ("row", "tracks", "serving", "learn_FIRST", "THEN_learn", "tier", "why",
                   "verdict", "prerequisite_id", "dependent_id", "demoted_reason")

LEGACY_WORKBOOK_FIELDS = (*READABLE_FIELDS, "review_priority")
WORKBOOK_FIELDS = (*LEGACY_WORKBOOK_FIELDS, "check_hint")
WORKBOOK_TABS = ("Hard + demoted", "Other advisory")
# These dependencies require a second look at the scope of the served exercise.
HARD_REVIEW_PRIORITY = {
    ("Data validation", "Feature engineering"),
    ("statistics", "Data drift"),
    ("Linear algebra", "machine learning"),
    ("Probability", "machine learning"),
    ("Probability", "Model evaluation"),
    ("HTTP", "Web deployment"),
}


def read_workbook(path):
    from openpyxl import load_workbook

    book = load_workbook(path, read_only=True)
    try:
        if tuple(book.sheetnames) != WORKBOOK_TABS:
            raise ValueError("Unexpected review workbook tabs.")
        rows = []
        for tab in book:
            cells = tab.iter_rows()
            header = tuple(cell.value for cell in next(cells, ()))
            if header not in (LEGACY_WORKBOOK_FIELDS, WORKBOOK_FIELDS):
                raise ValueError(f"Unexpected review workbook columns in {tab.title}.")
            for record in cells:
                if all(cell.value is None for cell in record):
                    continue
                if any(cell.data_type == "f" for cell in record) or len(record) != len(header):
                    raise ValueError(f"Use plain values for review workbook rows in {tab.title}.")
                rows.append({name: "" if cell.value is None else str(cell.value)
                             for name, cell in zip(header, record, strict=True)})
        return rows
    finally:
        book.close()


def read_sheet(path):
    if path.suffix.lower() == ".xlsx":
        return read_workbook(path)

    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.DictReader(stream)
        columns = set(reader.fieldnames or ())
        if columns not in (set(SHEET_FIELDS), set(SHEET_FIELDS) | {"track"}, set(LEGACY_READABLE_FIELDS),
                           set(READABLE_FIELDS)):
            raise ValueError("Unexpected readable-sheet columns.")
        rows = list(reader)
        if any(None in row or None in row.values() for row in rows):
            raise ValueError("A readable-sheet row has missing or extra fields.")
        return rows


def write_csv(path, fields, rows, *, bom=False):
    with path.open("w", encoding="utf-8-sig" if bom else "utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fields, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def check_hint(row):
    before, after = row["learn_FIRST"], row["THEN_learn"]
    if row["serving"] == "hard":
        return f"Would a beginner get stuck on {after} without knowing {before}?"
    reason = row["demoted_reason"]
    if not reason:
        return ""
    if "Implementation-language choice" in reason:
        return f"Could a beginner practise {after} in a language other than {before}?"
    if "tool or platform" in reason:
        return f"Can the learner practise {after} without the tool or platform {before}?"
    return f"Does {before} unblock a specific task in {after}, or just provide useful background?"


def write_workbook(path, rows):
    from openpyxl import Workbook
    from openpyxl.formatting.rule import FormulaRule
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter
    from openpyxl.worksheet.datavalidation import DataValidation

    book = Workbook()
    book.remove(book.active)
    verdict = get_column_letter(WORKBOOK_FIELDS.index("verdict") + 1)
    wrapped = [WORKBOOK_FIELDS.index(name) + 1 for name in ("why", "check_hint")]
    for tab_name, priority_tab in zip(WORKBOOK_TABS, (True, False), strict=True):
        tab = book.create_sheet(tab_name)
        tab.append(WORKBOOK_FIELDS)
        for row in rows:
            if (row["serving"] == "hard" or bool(row["demoted_reason"])) != priority_tab:
                continue
            tab.append([row[name] for name in WORKBOOK_FIELDS])
            for cell in tab[tab.max_row]:
                if isinstance(cell.value, str):
                    cell.data_type = "s"
            for column in wrapped:
                tab.cell(tab.max_row, column).alignment = Alignment(wrap_text=True, vertical="center")
            tab.row_dimensions[tab.max_row].height = 42
        tab.freeze_panes = "A2"
        tab.auto_filter.ref = tab.dimensions
        for cell in tab[1]:
            cell.font = Font(color="FFFFFF", bold=True)
            cell.fill = PatternFill(fill_type="solid", fgColor="214B5A")
        for column, width in enumerate((8, 20, 12, 33, 33, 8, 64, 24, 27, 27, 50, 17, 62), 1):
            tab.column_dimensions[get_column_letter(column)].width = width
        if tab.max_row > 1:
            verdict_cells = f"{verdict}2:{verdict}{tab.max_row}"
            dropdown = DataValidation(type="list", formula1='"OK,WRONG_DIRECTION,NOT_NEEDED"',
                                      allow_blank=True, showErrorMessage=True)
            dropdown.error = "Select a verdict from the list."
            tab.add_data_validation(dropdown)
            dropdown.add(verdict_cells)
            tab.conditional_formatting.add(
                verdict_cells,
                FormulaRule(formula=[f'${verdict}2=""'],
                            fill=PatternFill(fill_type="solid", fgColor="FFF0BB")),
            )
    with NamedTemporaryFile(dir=path.parent, suffix=".xlsx", delete=False) as staged:
        staged_path = Path(staged.name)
    try:
        book.save(staged_path)
        staged_path.replace(path)
    finally:
        book.close()
        staged_path.unlink(missing_ok=True)


def build_review_rows(client):
    from tests.golden.two_track import audited_edges, plan

    graph = client.app.state.graph
    pairs = {}
    for occupation in RELEASE_CAREERS.values():
        track = graph.occupation_tracks[occupation]
        curated, _, _ = audited_edges(graph, occupation, plan(client, occupation))
        for u, v, _, _, _ in curated:
            advisory = graph.advisory_predecessors(v, track).get(u)
            if advisory:
                pairs.setdefault((u, v), {})[track] = advisory
        for v in graph.skills:
            for u, hard in graph.hard_predecessors(v, track).items():
                pairs.setdefault((u, v), {})[track] = hard
            for group in graph.alternative_prerequisites.get(v, {}):
                for u, member in graph.alternative_members(v, group, track).items():
                    if member["edge_tier"] <= settings.edge_min_tier:
                        pairs.setdefault((u, v), {})[track] = member
    for (u, v), (tracks, _) in graph.r6a_demotions.items():
        for track in tracks:
            evidence = graph.advisory_predecessors(v, track).get(u)
            if evidence is None:
                options = graph.alternative_prerequisites.get(v, {})
                evidence = next(
                    (members[u] for group in options
                     if u in (members := graph.alternative_members(v, group, track))),
                    None,
                )
            if evidence is not None:
                pairs.setdefault((u, v), {}).setdefault(track, evidence)

    rows = []
    for (u, v), edges in pairs.items():
        hard = {track: edge for track, edge in edges.items()
                if edge["edge_tier"] <= settings.edge_min_tier}
        serving = "hard" if hard else "advisory"
        reviewed_tracks = hard or edges
        if serving == "advisory" and (u, v) in graph.r6a_demotions:
            demoted_tracks, _ = graph.r6a_demotions[u, v]
            reviewed_tracks = {track: edges[track] for track in demoted_tracks & edges.keys()}
        tier, why = min((edge["edge_tier"], edge.get("notes") or "")
                        for edge in reviewed_tracks.values())
        _, reason = graph.r6a_demotions.get((u, v), (set(), ""))
        rows.append(dict(tracks="|".join(sorted(reviewed_tracks)), serving=serving,
                         learn_FIRST=graph.skills[u]["preferredLabel"],
                         THEN_learn=graph.skills[v]["preferredLabel"], tier=tier, why=why,
                         verdict="", prerequisite_id=u, dependent_id=v, demoted_reason=reason))
    rows.sort(key=lambda row: (row["serving"] == "advisory", not row["demoted_reason"],
                               row["learn_FIRST"].casefold(), row["THEN_learn"].casefold(),
                               row["prerequisite_id"], row["dependent_id"]))
    for index, row in enumerate(rows, 1):
        row["row"] = index
    return rows


def generate(path):
    if path.exists():
        if path.suffix.lower() == ".xlsx":
            existing = read_workbook(path)
        else:
            with path.open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.DictReader(stream)
                if not {"verdict", "reviewer_verdict"}.intersection(reader.fieldnames or ()):
                    raise ValueError("Invalid review sheet header.")
                existing = list(reader)
        if any((row.get("verdict") or row.get("reviewer_verdict") or "").strip() for row in existing):
            raise ValueError("Save the new sheet to another path. This file may contain reviewer decisions.")
    with TestClient(create_app()) as client:
        rows = build_review_rows(client)
    if path.suffix.lower() == ".xlsx":
        for row in rows:
            pair = row["learn_FIRST"], row["THEN_learn"]
            row["review_priority"] = 1 if row["serving"] == "hard" and pair in HARD_REVIEW_PRIORITY else ""
            row["check_hint"] = check_hint(row)
        rows.sort(key=lambda row: (row["serving"] == "advisory", not row["review_priority"], row["row"]))
        for index, row in enumerate(rows, 1):
            row["row"] = index
        write_workbook(path, rows)
    else:
        write_csv(path, READABLE_FIELDS, rows, bom=True)
    return len(rows)


def validate_and_resolve(source):
    """Check tier/cycle validity at startup, then check affected plans against independent blockers."""
    previous = settings.computing_data_dir
    previous_tier = settings.edge_min_tier
    settings.computing_data_dir = source
    settings.edge_min_tier = max(previous_tier, "T1")
    try:
        with TestClient(create_app()) as client:
            graph = client.app.state.graph
            for occupation in RELEASE_CAREERS.values():
                track = graph.occupation_tracks[occupation]
                requirements = graph.get_occupation_requirements(occupation)
                essentials = {r.skill_uri for r in requirements if r.relation_type == "essential"}
                first = sorted(essentials)[:5]
                profiles = (
                    ([], set(), set()),
                    ([{"label": uri, "skill_id": uri, "proficiency": 0.9} for uri in first], set(first), set(first)),
                    ([{"label": uri, "skill_id": uri, "proficiency": 0.1} for uri in first], set(), set()),
                )
                for claims, satisfied, mastered in profiles:
                    response = client.post("/v1/recommendation-plan", json={"learner": {
                        "skills": claims, "target": {"occupation_id": occupation},
                    }})
                    response.raise_for_status()
                    plan = response.json()
                    steps = plan["curriculum"]["learning_path"]
                    positions = {step["skill_id"]: i for i, step in enumerate(steps)}
                    counts = check_plan_dependencies(graph, track, positions, satisfied, plan["blocked_by"])
                    if (len(positions) != len(steps) or essentials - mastered - positions.keys()
                            or any(counts.values()) or plan["curriculum"]["meta"]["omitted_essential_skill_ids"]
                            or plan["blocked_by"].keys() & {row["skill_id"] for row in plan["next_steps"]}):
                        raise ValueError(f"Review invalidates planning invariants for {track}: {dict(counts)}")
            return graph
    finally:
        settings.computing_data_dir = previous
        settings.edge_min_tier = previous_tier


def ingest(sheet, reviewer, directory, *, reviewer_role=""):
    if reviewer_role not in {"", "author"}:
        raise ValueError("The supported reviewer role is author.")
    reviewer = reviewer.strip()
    if not reviewer or any(character in reviewer for character in "\r\n"):
        raise ValueError("Reviewer name is required.")
    rows = [row for row in read_sheet(sheet) if row["verdict"].strip()]
    if not rows:
        return 0
    lock = directory / ".review.lock"
    try:
        with lock.open("x", encoding="utf-8"):
            pass
    except FileExistsError as exc:
        raise ValueError("Review ingestion is already in progress.") from exc
    try:
        return _ingest_locked(rows, reviewer, directory, reviewer_role)
    finally:
        lock.unlink()


def _ingest_locked(rows, reviewer, directory, reviewer_role):
    sink = directory / "review_verdicts.csv"
    with TemporaryDirectory(prefix=".review-", dir=directory.parent) as tmp:
        staged = Path(tmp) / "computing"
        copytree(directory, staged, ignore=ignore_patterns('.review.lock'))
        trial_file = staged / sink.name
        original = {}
        if trial_file.exists():
            with trial_file.open(encoding="utf-8", newline="") as stream:
                for row in csv.DictReader(stream):
                    original[(row["track"], row["prerequisite_id"], row["dependent_id"])] = {
                        **row, "reviewer_role": row.get("reviewer_role", ""),
                    }
            trial_file.unlink()
        graph = validate_and_resolve(staged)
        updates = {}
        for row in rows:
            u, v = row["prerequisite_id"].strip(), row["dependent_id"].strip()
            verdict = row["verdict"].strip().upper()
            tracks = (row.get("tracks") or row.get("track") or "").strip().split("|")
            if tracks == [""]:
                tracks = [key for key in sorted(TRACKS) if
                          (u in graph.hard_predecessors(v, key) or u in graph.advisory_predecessors(v, key))
                          and graph.skills[v].get("computing_tracks") and key in graph.skills[v]["computing_tracks"]]
                if len(tracks) != 1:
                    raise ValueError(f"Missing or ambiguous track for {u} -> {v}. Use the generated sheet.")
            for track in tracks:
                key = (track, u, v)
                if track not in TRACKS or verdict not in VERDICTS or key in updates:
                    raise ValueError(f"Invalid or duplicate decision for {key}.")
                if u not in graph.hard_predecessors(v, track) and u not in graph.advisory_predecessors(v, track):
                    raise ValueError(f"Unknown prerequisite in {track}: {u} -> {v}.")
                updates[key] = dict(track=track, prerequisite_id=u, dependent_id=v, verdict=verdict,
                                    reviewer=reviewer, reviewer_role=reviewer_role)
        merged = {**original, **updates}
        write_csv(trial_file, REVIEW_FIELDS, [merged[key] for key in sorted(merged)])
        validate_and_resolve(staged)
        trial_file.replace(sink)
    return len(updates)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("sheet", type=Path, nargs="?",
                        default=settings.computing_data_dir / "REVIEW_SHEET_readable.csv")
    parser.add_argument("--reviewer")
    parser.add_argument("--reviewer-role", choices=("author",), default="", help="Attribute the decisions to a project author.")
    parser.add_argument("--generate", action="store_true")
    args = parser.parse_args()
    try:
        if args.generate:
            print(f"rows={generate(args.sheet)}")
        else:
            if not args.reviewer:
                parser.error("--reviewer is required when ingesting decisions.")
            applied = ingest(args.sheet, args.reviewer, settings.computing_data_dir,
                             reviewer_role=args.reviewer_role)
            print(f"applied={applied} reviewer={args.reviewer.strip()}")
    except (ImportError, OSError, ValueError) as exc:
        parser.exit(1, f"refused: {exc}\n")


if __name__ == "__main__":
    main()
