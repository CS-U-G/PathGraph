"""Apply explicit reviewer decisions to track-scoped prerequisite edges."""
from __future__ import annotations

import csv
from datetime import datetime
from pathlib import Path
from typing import TYPE_CHECKING, Any
from urllib.parse import urlsplit

import networkx as nx

from pathgraph_ai.domain.computing import advisory_only_relationship, load_rows, product_prerequisite
from pathgraph_ai.domain.prerequisites import PrerequisiteValidationError

if TYPE_CHECKING:
    from pathgraph_ai.api.schemas import EvidenceLabel
    from pathgraph_ai.domain.competency_graph import CompetencyGraph

LEGACY_REVIEW_FIELDS = ("track", "prerequisite_id", "dependent_id", "verdict", "reviewer")
REVIEW_FIELDS = (*LEGACY_REVIEW_FIELDS, "reviewer_role")
VERDICTS = {"OK", "WRONG_DIRECTION", "NOT_NEEDED"}
TRACKS = {"ai", "full-stack"}


NON_CITATION_BASES = {
    "machine_authored_instructional_logic", "machine_authored_taxonomy",
    "machine_authored_definition", "machine_authored_occupational_depth",
}
CITATION_BASIS = "external_citation"


CITATION_FIELDS = ("fetched_at", "http_status", "page_title")


def citation_is_verified(row) -> bool:
    if row.get("basis") != CITATION_BASIS or row.get("citation_verified") != "true":
        return False
    if row.get("http_status") != "200" or not (row.get("page_title") or "").strip():
        return False
    try:
        fetched_at = datetime.fromisoformat(row.get("fetched_at") or "")
        url = urlsplit(row.get("citation") or "")
    except ValueError:
        return False
    return fetched_at.tzinfo is not None and url.scheme == "https" and bool(url.hostname)


def load_hard_edge_signals(graph: CompetencyGraph, path: Path, *, allowed_tracks=TRACKS) -> None:
    if not path.is_file():
        return
    seen = set()
    for row in load_rows(path, graph.input_sha256):
        try:
            tracks = row["tracks"].split("|")
            u, v = row["prerequisite_id"], row["dependent_id"]
            basis, rationale = row["basis"], row["rationale"]
            citation, verified = row["citation"], row["citation_verified"]
            provenance = tuple(row[key] for key in CITATION_FIELDS)
            url = urlsplit(citation)
            valid = (
                set(tracks) <= allowed_tracks and len(tracks) == len(set(tracks))
                and u in graph.skills and v in graph.skills and u != v
                and basis in NON_CITATION_BASES | {CITATION_BASIS}
                and rationale.strip() and verified in {"true", "false"}
                and (basis == CITATION_BASIS or (not citation and verified == "false" and not any(provenance)))
                and (not citation or (url.scheme == "https" and url.hostname))
                and (verified == "false" or citation)
            )
        except (AttributeError, KeyError, ValueError) as exc:
            raise PrerequisiteValidationError(f"Invalid hard-edge signal: {row}") from exc
        if not valid:
            raise PrerequisiteValidationError(f"Invalid hard-edge signal: {row}")
        if basis == CITATION_BASIS and not citation_is_verified(row):
            continue
        for track in tracks:
            key = (track, u, v)
            identity = (*key, basis, citation)
            if identity in seen:
                raise PrerequisiteValidationError(f"Duplicate hard-edge signal: {identity}")
            seen.add(identity)
            graph.hard_edge_signals.setdefault(key, []).append(row)


def has_independent_signals(signals) -> bool:
    non_citation = {row["basis"] for row in signals if row["basis"] in NON_CITATION_BASES}
    verified = any(citation_is_verified(row) for row in signals)
    return len(non_citation) >= 2 or bool(non_citation and verified)


def evidence_label_for(edge: dict[str, Any]) -> EvidenceLabel:
    attribution = edge.get("evidence_label") or edge.get("provenance")
    if attribution == "author_reviewed":
        return "author_reviewed"
    if attribution == "externally_reviewed":
        return "externally_reviewed"
    return "machine_authored"


def apply_reviews(graph: CompetencyGraph, path: Path) -> None:
    if not path.is_file():
        return
    with path.open(encoding="utf-8", newline="") as stream:
        if tuple(csv.DictReader(stream).fieldnames or ()) not in (LEGACY_REVIEW_FIELDS, REVIEW_FIELDS):
            raise PrerequisiteValidationError("Invalid review verdict file columns")
    handled = set()
    for row in load_rows(path, graph.input_sha256):
        if None in row or any(value is None for value in row.values()):
            raise PrerequisiteValidationError("Invalid review verdict row shape")
        track, u, v, verdict, reviewer = (row[key] for key in LEGACY_REVIEW_FIELDS)
        role = row.get("reviewer_role", "")
        key = (track, frozenset((u, v)))
        if (track not in TRACKS or u == v or u not in graph.skills or v not in graph.skills
                or verdict not in VERDICTS or not reviewer.strip() or role not in {"", "author"} or key in handled):
            raise PrerequisiteValidationError(f"Invalid or duplicate review decision: {key}")
        handled.add(key)
        scope_hard = graph.scoped_prerequisites.setdefault(track, nx.DiGraph())
        scope_soft = graph.scoped_advisory.setdefault(track, nx.DiGraph())
        original = next((item.get_edge_data(u, v) for item in (
            scope_hard, graph.prerequisite_graph, scope_soft, graph.advisory_prerequisites,
        ) if item.has_edge(u, v)), None)
        if original is None:
            raise PrerequisiteValidationError(f"Review refers to a missing prerequisite: {key}")
        for scoped in (scope_hard, scope_soft):
            if scoped.has_edge(u, v):
                scoped.remove_edge(u, v)
        graph.scoped_exclusions.setdefault(track, set()).add((u, v))
        if verdict != "NOT_NEEDED":
            source, target = (v, u) if verdict == "WRONG_DIRECTION" else (u, v)
            if (product_prerequisite(graph.skills[source])
                    or advisory_only_relationship(graph.skills[source], graph.skills[target])):
                raise PrerequisiteValidationError(f"Review cannot make a product or format association hard: {key}")
            if not has_independent_signals(graph.hard_edge_signals.get((track, source, target), ())):
                raise PrerequisiteValidationError(f"A hard edge requires independent signals for its direction: {key}")
            if scope_hard.has_edge(source, target):
                raise PrerequisiteValidationError(f"Review would duplicate a scoped edge: {key}")
            attribution = "author_reviewed" if role == "author" else "human_reviewed"
            scope_hard.add_edge(source, target, **{
                **original, "edge_tier": "T0", "provenance": attribution, "reviewer": reviewer,
                "evidence_label": evidence_label_for({"provenance": attribution}),
                "notes": "Reviewer confirmed the reversed instructional order."
                if verdict == "WRONG_DIRECTION" else original.get("notes"),
            })
