"""Apply explicit reviewer decisions to track-scoped prerequisite edges."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import TYPE_CHECKING
from urllib.parse import urlsplit

import networkx as nx

from pathgraph_ai.domain.computing import advisory_only_relationship, load_rows
from pathgraph_ai.domain.prerequisites import PrerequisiteValidationError

if TYPE_CHECKING:
    from pathgraph_ai.domain.competency_graph import CompetencyGraph

REVIEW_FIELDS = ("track", "prerequisite_id", "dependent_id", "verdict", "reviewer")
VERDICTS = {"OK", "WRONG_DIRECTION", "NOT_NEEDED"}
TRACKS = {"ai", "full-stack"}


def independent_signals(evidence):
    """Require two distinct publishers. Local checks are supporting context."""
    sources = evidence.get("evidence_sources", ())
    by_host = {}
    for source in sources:
        url = urlsplit(source)
        if url.scheme == "https" and url.hostname:
            by_host.setdefault(url.hostname.removeprefix("www."), source)
    return tuple(by_host.values())[:2] if len(by_host) >= 2 else None


def apply_reviews(graph: CompetencyGraph, path: Path) -> None:
    if not path.is_file():
        return
    with path.open(encoding="utf-8", newline="") as stream:
        if tuple(csv.DictReader(stream).fieldnames or ()) != REVIEW_FIELDS:
            raise PrerequisiteValidationError("Invalid review verdict file columns")
    handled = set()
    for row in load_rows(path, graph.input_sha256):
        if None in row or any(value is None for value in row.values()):
            raise PrerequisiteValidationError("Invalid review verdict row shape")
        track, u, v, verdict, reviewer = (row[key] for key in REVIEW_FIELDS)
        key = (track, frozenset((u, v)))
        if (track not in TRACKS or u == v or u not in graph.skills or v not in graph.skills
                or verdict not in VERDICTS or not reviewer.strip() or key in handled):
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
            if advisory_only_relationship(graph.skills[source], graph.skills[target]):
                raise PrerequisiteValidationError(f"Review cannot make a product or format association hard: {key}")
            if track == "ai" and independent_signals(original) is None:
                raise PrerequisiteValidationError(f"An AI hard edge requires two independent sources: {key}")
            if scope_hard.has_edge(source, target):
                raise PrerequisiteValidationError(f"Review would duplicate a scoped edge: {key}")
            scope_hard.add_edge(source, target, **{
                **original, "edge_tier": "T0", "provenance": "human_reviewed", "reviewer": reviewer,
                "notes": "Reviewer confirmed the reversed instructional order."
                if verdict == "WRONG_DIRECTION" else original.get("notes"),
            })
