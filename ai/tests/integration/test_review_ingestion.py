"""Review decisions and the independent comparison of scoped blockers."""
import csv
from pathlib import Path
from shutil import copytree

import pytest
from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import AI_ENGINEER, FULL_STACK, advisory_only_relationship
from pathgraph_ai.settings import settings
from scripts.compare_baselines import check_plan_dependencies
from scripts.ingest_review_verdicts import READABLE_FIELDS, SHEET_FIELDS, ingest, validate_and_resolve, write_csv


def test_comparator_detects_a_missing_scoped_prerequisite():
    with TestClient(create_app()) as client:
        response = client.post("/v1/recommendation-plan", json={"learner": {
            "skills": [], "target": {"occupation_id": AI_ENGINEER},
        }})
        response.raise_for_status()
        plan = response.json()
        graph = client.app.state.graph
        u, v = ("pg:skill/model-evaluation", "pg:skill/model-deployment")
        assert graph.scoped_prerequisites["ai"].has_edge(u, v)
        assert not graph.prerequisite_graph.has_edge(u, v)
        rank = {step["skill_id"]: i for i, step in enumerate(plan["curriculum"]["learning_path"])}
        assert not any(check_plan_dependencies(graph, "ai", rank, set(), plan["blocked_by"]).values())
        plan["blocked_by"][v].remove(u)
        assert check_plan_dependencies(graph, "ai", rank, set(), plan["blocked_by"])["blocker_mismatches"] == 1
        rank[u] = rank[v] + 1
        assert check_plan_dependencies(graph, "ai", rank, set(), plan["blocked_by"])["violations"] >= 1


def write_sheet(path: Path, decisions):
    write_csv(path, (*SHEET_FIELDS, "track"), [
        dict(learn_FIRST=u, THEN_learn=v, verdict=verdict, prerequisite_id=u, dependent_id=v, track="ai")
        for u, v, verdict in decisions
    ], bom=True)


def test_fake_review_sheet_applies_all_verdicts_and_rejects_cycles(tmp_path):
    directory = tmp_path / "computing"
    copytree(settings.computing_data_dir, directory)
    sheet = tmp_path / "review.csv"
    src = "pg:skill/"
    accept = (src+"linear-algebra", src+"neural-networks")
    reverse = (src+"train-validation-test-split", src+"cross-validation")
    remove = (src+"data-validation", src+"train-validation-test-split")
    esco = "http://data.europa.eu/esco/skill/"
    shared = (esco+"21d2f96d-35f7-4e3f-9745-c533d2dd6e97", esco+"7961413f-61d0-4722-9cd9-20a050a29899")
    decisions = [(*accept, "OK", "ai"), (*reverse, "WRONG_DIRECTION", "ai"),
                 (*remove, "NOT_NEEDED", "ai"), (*shared, "OK", "ai|full-stack")]
    write_csv(sheet, READABLE_FIELDS, [
        dict(row=i, tracks=tracks, learn_FIRST=u, THEN_learn=v, tier="T1", why="Test evidence", serving="hard", demoted_reason="",
             verdict=verdict, prerequisite_id=u, dependent_id=v)
        for i, (u, v, verdict, tracks) in enumerate(decisions, 1)
    ], bom=True)
    signals = directory / "hard-edge-signals.csv"
    with pytest.raises(ValueError, match="requires independent signals for its direction"):
        ingest(sheet, "supervisor", directory)
    assert not (directory / "review_verdicts.csv").exists()

    # Synthetic corroboration in the test copy lets the ingestion test exercise reversal and cycle detection.
    cycle = (src+"model-monitoring", src+"model-evaluation")
    with signals.open("a", encoding="utf-8") as stream:
        for u, v in (reverse[::-1], cycle):
            for basis in ("machine_authored_definition", "machine_authored_instructional_logic"):
                stream.write(f"ai,{u},{v},Test prerequisite,Test dependent,{basis},Test evidence.,,false,,,\n")
    assert ingest(sheet, "supervisor", directory) == 5
    graph = validate_and_resolve(directory)
    assert all(graph.hard_predecessors(shared[1], track)[shared[0]]["reviewer"] == "supervisor"
               for track in ("ai", "full-stack"))
    for u, v in (accept, reverse[::-1]):
        edge = graph.hard_predecessors(v, "ai")[u]
        assert edge["edge_tier"] == "T0" and edge["reviewer"] == "supervisor"
        assert graph.hard_predecessors(v, "full-stack").get(u, {}).get("reviewer") != "supervisor"
    for u, v in (reverse, remove):
        assert u not in graph.hard_predecessors(v, "ai")
        assert u not in graph.advisory_predecessors(v, "ai")
    target = directory / "review_verdicts.csv"
    before = target.read_bytes()
    write_sheet(sheet, [(src+"model-evaluation", src+"model-monitoring", "WRONG_DIRECTION")])
    with pytest.raises(ValueError, match="cycle"):
        ingest(sheet, "supervisor", directory)
    assert target.read_bytes() == before


def test_candidate_catalogue_limits_each_url_to_four_skills():
    from collections import Counter

    from pathgraph_ai.recommenders.resource_csv import load_resources

    candidates = load_resources(settings.resources_dir / "candidates.csv", "unverified")
    assert max(Counter(row["url"] for row in candidates).values()) <= 4


def test_exclusions_and_blockers_are_scoped_per_track():
    from tests.golden.two_track import plan

    with TestClient(create_app()) as client:
        graph = client.app.state.graph
        with (settings.computing_data_dir / "review_sheet_exclusions.csv").open(
            encoding="utf-8", newline="",
        ) as stream:
            exclusions = list(csv.DictReader(stream))
        for row in exclusions:
            track, u, v = (row[key] for key in ("track", "prerequisite_id", "dependent_id"))
            assert (u, v) in graph.scoped_exclusions[track]
            assert u not in graph.hard_predecessors(v, track)
            assert u not in graph.advisory_predecessors(v, track)
        for uri, track, stack in ((AI_ENGINEER, "ai", None),
                                  (FULL_STACK, "full-stack", None),
                                  (FULL_STACK, "full-stack-django", "python-django")):
            result = plan(client, uri, stack=stack)
            rank = {step["skill_id"]: i for i, step in enumerate(result["curriculum"]["learning_path"])}
            assert not any(check_plan_dependencies(graph, track, rank, set(), result["blocked_by"]).values())
        # An AI-only exclusion is not a global deletion.
        u, v = ("pg:skill/embeddings", "pg:skill/vectors")
        assert (u, v) in graph.scoped_exclusions["ai"]
        assert (u, v) not in graph.scoped_exclusions["full-stack"]


def test_readable_sheet_covers_all_hard_and_demoted_pairs(tmp_path):
    from scripts.ingest_review_verdicts import generate, read_sheet

    sheet = settings.computing_data_dir / "REVIEW_SHEET_readable.csv"
    rows = read_sheet(sheet)
    generated = tmp_path / sheet.name
    assert generate(generated) == len(rows)
    assert read_sheet(generated) == rows
    assert tuple(rows[0]) == READABLE_FIELDS
    assert [int(row["row"]) for row in rows] == list(range(1, len(rows) + 1))
    pairs = {(row["prerequisite_id"], row["dependent_id"]): row for row in rows}
    assert len(pairs) == len(rows)
    assert ("pg:skill/embeddings", "pg:skill/vector-search") in pairs
    assert all(row["serving"] in {"hard", "advisory"} and row["why"] and not row["verdict"] for row in rows)
    sections = [(row["serving"] == "advisory", not row["demoted_reason"]) for row in rows]
    assert sections == sorted(sections)

    with TestClient(create_app()) as client:
        graph = client.app.state.graph
        hard_pairs = {}
        for track in ("ai", "full-stack"):
            for v in graph.skills:
                required = set(graph.hard_predecessors(v, track))
                for group in graph.alternative_prerequisites.get(v, {}):
                    members = graph.alternative_members(v, group, track)
                    required.update(u for u, edge in members.items() if edge["edge_tier"] <= settings.edge_min_tier)
                for u in required:
                    hard_pairs.setdefault((u, v), set()).add(track)
        assert {pair for pair, row in pairs.items() if row["serving"] == "hard"} == hard_pairs.keys()
        assert len(graph.r6a_demotions) == 23
        assert {pair for pair, row in pairs.items() if row["demoted_reason"]} == graph.r6a_demotions.keys()
        for pair, tracks in hard_pairs.items():
            assert set(pairs[pair]["tracks"].split("|")) == tracks
        for pair, (tracks, reason) in graph.r6a_demotions.items():
            row = pairs[pair]
            assert row["serving"] == "advisory"
            assert set(row["tracks"].split("|")) == tracks
            assert row["demoted_reason"] == reason
        excluded = set().union(*graph.scoped_exclusions.values())
        for (u, v), row in pairs.items():
            if row["serving"] == "advisory" and not row["demoted_reason"]:
                assert (u, v) not in excluded
                assert not advisory_only_relationship(graph.skills[u], graph.skills[v])

        audit_file = settings.computing_data_dir / "round5_review_exclusion_audit.csv"
        with audit_file.open(encoding="utf-8", newline="") as stream:
            audit = list(csv.DictReader(stream))
        assert len({row["round4_row"] for row in audit}) == len(audit) == 28
        for row in audit:
            u, v = row["prerequisite_id"], row["dependent_id"]
            assert row["round5_drop_reason"]
            for track, column in (("ai", "ai_serving"), ("full-stack", "full_stack_serving")):
                status = "absent"
                if u in graph.hard_predecessors(v, track):
                    status = "hard"
                elif u in graph.advisory_predecessors(v, track):
                    status = "advisory"
                assert row[column] == status
            assert (row["restored_to_hard_review"] == "true") == ((u, v) in hard_pairs)


def test_filled_workbook_ingests_author_verdicts_from_both_tabs(tmp_path, monkeypatch, capsys):
    from openpyxl import load_workbook
    from openpyxl.utils import get_column_letter

    from scripts.ingest_review_verdicts import WORKBOOK_FIELDS, WORKBOOK_TABS, main, read_sheet
    from tests.golden.two_track import plan

    directory = tmp_path / "computing"
    copytree(settings.computing_data_dir, directory)
    sheet = directory / "REVIEW_SHEET.xlsx"
    book = load_workbook(sheet)
    assert tuple(book.sheetnames) == WORKBOOK_TABS
    hard, advisory = book.worksheets
    assert hard.max_row - 1 == 76
    assert advisory.max_row > 1
    verdict_column = WORKBOOK_FIELDS.index("verdict") + 1
    why_column = WORKBOOK_FIELDS.index("why") + 1
    verdict_letter = get_column_letter(verdict_column)
    for tab in book:
        assert tab.freeze_panes == "A2"
        assert tab.cell(2, why_column).alignment.wrap_text
        validation, = tab.data_validations.dataValidation
        assert validation.formula1 == '"OK,WRONG_DIRECTION,NOT_NEEDED"'
        assert f"{verdict_letter}{tab.max_row}" in validation
        blanks, = tab.conditional_formatting
        assert blanks.sqref == validation.sqref

    changes = {
        ("pg:skill/model-evaluation", "pg:skill/model-deployment"): (hard, "OK"),
        ("pg:skill/embeddings", "pg:skill/vector-search"): (advisory, "NOT_NEEDED"),
    }
    filled = set()
    for tab in book:
        for index, record in enumerate(tab.iter_rows(min_row=2, values_only=True), 2):
            row = dict(zip(WORKBOOK_FIELDS, record, strict=True))
            pair = row["prerequisite_id"], row["dependent_id"]
            assert not row["verdict"]
            if tab is hard:
                assert row["check_hint"] and "\n" not in row["check_hint"]
            if pair in changes:
                expected_tab, verdict = changes[pair]
                assert tab is expected_tab and row["tracks"] == "ai"
                tab.cell(index, verdict_column).value = verdict
                filled.add(pair)
    assert filled == changes.keys()
    book.save(sheet)
    book.close()

    rows = read_sheet(sheet)
    csv_rows = read_sheet(directory / "REVIEW_SHEET_readable.csv")
    assert {(row["prerequisite_id"], row["dependent_id"]) for row in rows} == {
        (row["prerequisite_id"], row["dependent_id"]) for row in csv_rows
    }
    priority = {(row["learn_FIRST"], row["THEN_learn"]) for row in rows if row["review_priority"] == "1"}
    assert {("Data validation", "Feature engineering"), ("statistics", "Data drift")} <= priority
    monkeypatch.setattr(settings, "computing_data_dir", directory)
    monkeypatch.setattr("sys.argv", ["ingest_review_verdicts.py", str(sheet),
                                    "--reviewer", "Fake reviewer", "--reviewer-role", "author"])
    main()
    assert capsys.readouterr().out.strip() == "applied=2 reviewer=Fake reviewer"
    with (directory / "review_verdicts.csv").open(encoding="utf-8", newline="") as stream:
        decisions = {(row["prerequisite_id"], row["dependent_id"]): (row["verdict"], row["reviewer_role"])
                     for row in csv.DictReader(stream)}
    assert decisions == {pair: (verdict, "author") for pair, (_, verdict) in changes.items()}

    with TestClient(create_app()) as client:
        response = plan(client, AI_ENGINEER)
        approved = next(edge for edge in response["prerequisite_edges"]
                        if edge["target_skill_id"] == "pg:skill/model-deployment"
                        and edge["prerequisite_skill_id"] == "pg:skill/model-evaluation")
        assert approved["edge_tier"] == "T0"
        assert approved["evidence_label"] == "author_reviewed"
        step = next(row for row in response["curriculum"]["learning_path"]
                    if row["skill_id"] == approved["target_skill_id"])
        assert step["evidence_label"] == "author_reviewed"
        assert all(edge["evidence_label"] != "externally_reviewed" for edge in response["prerequisite_edges"])


def test_independent_signal_audit_covers_hard_pairs_and_rejects_reused_sources():
    from scripts.audit_hard_edge_signals import CORROBORATED, audit_counts, hard_pairs, read_audit

    with TestClient(create_app()) as client:
        graph = client.app.state.graph
        entries = read_audit(settings.computing_data_dir / "hard-edge-independent-audit.csv")
        assert entries.keys() == hard_pairs(graph, "ai").keys() | hard_pairs(graph, "full-stack").keys()
        counts = audit_counts(graph, entries, require_complete=True)
        assert all(0 < totals[CORROBORATED] < totals.total() for totals in counts.values())

        edge = next((u, v, data) for (u, v), data in hard_pairs(graph, "ai").items()
                    if entries[u, v]["status"] == CORROBORATED
                    and any(url.startswith("https://") for url in data.get("evidence_sources", ())))
        u, v, data = edge
        previously_used = next(url for url in data["evidence_sources"] if url.startswith("https://"))
        entries[u, v] = {**entries[u, v], "source_url": previously_used}
        with pytest.raises(ValueError, match="Reused construction source"):
            audit_counts(graph, entries, require_complete=True)
