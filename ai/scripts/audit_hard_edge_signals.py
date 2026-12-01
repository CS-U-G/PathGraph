"""Count separately checked course signals for the featured hard prerequisites."""
from __future__ import annotations

import argparse
from collections import Counter
import csv
from pathlib import Path
from urllib.parse import urlsplit

from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import HISTORICAL_CAREERS
from pathgraph_ai.domain.prerequisite_review import TRACKS
from pathgraph_ai.settings import settings

CORROBORATED = "independent signal"
NO_SIGNAL = "no external signal"


def hard_pairs(graph, track):
    edges = {}
    for target in graph.skills:
        for group in graph.alternative_prerequisites.get(target, {}):
            for source, edge in graph.alternative_members(target, group, track).items():
                if edge["edge_tier"] <= settings.edge_min_tier:
                    edges[source, target] = edge
        for source, edge in graph.hard_predecessors(target, track).items():
            edges[source, target] = edge
    return edges


def source_domain(url):
    parsed = urlsplit(url)
    if parsed.scheme != "https" or not parsed.hostname:
        return None
    return ".".join(parsed.hostname.rstrip(".").split(".")[-2:])


def construction_domains(graph, source, target):
    urls = set()
    layers = (graph.prerequisite_graph, graph.advisory_prerequisites,
              *graph.scoped_prerequisites.values(), *graph.scoped_advisory.values())
    for layer in layers:
        edge = layer.get_edge_data(source, target, {})
        urls.update(edge.get("evidence_sources", ()))
        urls.add(edge.get("evidence_source") or "")
    for track in TRACKS:
        urls.update(row["citation"] for row in graph.hard_edge_signals.get((track, source, target), ()))
    return {domain for url in urls if (domain := source_domain(url))}


def read_audit(path):
    entries = {}
    with path.open(encoding="utf-8", newline="") as stream:
        for row in csv.DictReader(stream):
            key = row["prerequisite_id"], row["dependent_id"]
            fields = row["course"], row["source_url"], row["observation"]
            if (key in entries or row["status"] not in {CORROBORATED, NO_SIGNAL}
                    or (row["status"] == CORROBORATED and not (all(fields) and source_domain(row["source_url"])))
                    or (row["status"] == NO_SIGNAL and any(fields))):
                raise ValueError(f"Invalid or duplicate independent signal for {key}")
            entries[key] = row
    return entries


def audit_counts(graph, entries, *, require_complete=False):
    counts = {}
    for career, occupation in HISTORICAL_CAREERS.items():
        track = graph.occupation_tracks[occupation]
        totals = Counter()
        for source, target in hard_pairs(graph, track):
            row = entries.get((source, target))
            if row is None and require_complete:
                raise ValueError(f"Missing audit entry for {track}: {source} -> {target}")
            status = row["status"] if row else NO_SIGNAL
            if status == CORROBORATED and source_domain(row["source_url"]) in construction_domains(graph, source, target):
                raise ValueError(f"Reused construction source for {track}: {source} -> {target}")
            totals[status] += 1
        counts[career] = totals
    return counts


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--require-complete", action="store_true", help="Fail if a hard pair lacks a recorded audit.")
    parser.add_argument("--audit", type=Path, default=settings.computing_data_dir / "hard-edge-independent-audit.csv")
    args = parser.parse_args()
    with TestClient(create_app()) as client:
        counts = audit_counts(client.app.state.graph, read_audit(args.audit), require_complete=args.require_complete)
    for career, totals in counts.items():
        print(f"{career}: {totals[CORROBORATED]}/{totals.total()} with an independent signal, "
              f"{totals[NO_SIGNAL]} with no external signal")


if __name__ == "__main__":
    main()
