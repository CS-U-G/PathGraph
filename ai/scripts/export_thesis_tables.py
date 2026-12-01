"""Print reproducible Markdown and LaTeX tables from the current serving graph."""
from __future__ import annotations

import argparse
from collections import Counter

from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import HISTORICAL_CAREERS
from pathgraph_ai.domain.prerequisite_review import evidence_label_for
from pathgraph_ai.settings import settings
from scripts.audit_hard_edge_signals import hard_pairs
from tests.golden.two_track import collect, ordering_checks


def effective_edges(graph, track):
    pairs = {}
    for v in graph.skills:
        for u, edge in graph.advisory_predecessors(v, track).items():
            pairs[u, v] = edge
        for group in graph.alternative_prerequisites.get(v, {}):
            for u, edge in graph.alternative_members(v, group, track).items():
                if edge["edge_tier"] <= settings.edge_min_tier:
                    pairs[u, v] = edge
                else:
                    pairs.setdefault((u, v), edge)
        for u, edge in graph.hard_predecessors(v, track).items():
            pairs[u, v] = edge
    return pairs.values()


def provenance_bucket(edge):
    if edge.get("provenance") == "machine_authored":
        return "machine"
    if edge.get("provenance") in {"human_reviewed", "author_reviewed", "externally_reviewed"}:
        return "human"
    return "other"


def count_and_share(count, total):
    return f"{count} ({count / total:.1%})" if total else f"{count} (n/a)"


def live_tables(client):
    graph = client.app.state.graph
    journeys, metrics, _, _ = collect(client)
    tiers = {}
    provenance_rows, attribution_rows, coverage_rows = [], [], []
    labels = ("machine_authored", "author_reviewed", "externally_reviewed")
    for career, occupation in HISTORICAL_CAREERS.items():
        track = graph.occupation_tracks[occupation]
        edges = effective_edges(graph, track)
        attribution = Counter(map(evidence_label_for, hard_pairs(graph, track).values()))
        attribution_rows.append((career, *(attribution[label] for label in labels)))
        tiers[career] = Counter(edge["edge_tier"] for edge in edges)
        provenance = Counter(provenance_bucket(edge) for edge in edges)
        provenance_rows.append((career, len(edges), *(count_and_share(provenance[k], len(edges))
                                                      for k in ("machine", "human", "other"))))
        stats = metrics[career]
        coverage_rows.append((career, stats["steps"], stats["hard_edges_exercised"], stats["hard_incident"],
                              stats["advisory_only"], len(stats["root_foundation"]), len(stats["no_edge"])))
    tier_columns = sorted(set().union(*tiers.values()))
    ordering_rows = [(name, checks, len(failures)) for name, (checks, failures)
                     in ordering_checks(graph, journeys).items()]
    return [
        ("Effective graph edges by tier, deduplicated per career",
         ("Career", *tier_columns, "Total"),
         [(career, *(counts[tier] for tier in tier_columns), counts.total()) for career, counts in tiers.items()]),
        ("Beginner plan coverage (foundation flags can overlap incident steps)",
         ("Career", "Steps", "Hard edges", "Hard incident", "Advisory only",
          "Foundations", "Uncovered (extras stage)"), coverage_rows),
        ("Effective graph edge provenance",
         ("Career", "Pairs", "Machine-authored", "Human-reviewed", "Other"), provenance_rows),
        ("Hard prerequisite evidence labels",
         ("Career", *labels), attribution_rows),
        ("Golden-journey ordering checks",
         ("Journey", "Applicable pairs", "Reversals"), ordering_rows),
    ]


def markdown_table(title, columns, rows):
    def line(items):
        return "| " + " | ".join(str(item).replace("|", r"\|") for item in items) + " |"

    return "\n".join((f"### {title}", "", line(columns), line(["---"] * len(columns)), *(line(row) for row in rows)))


def latex_table(title, columns, rows):
    escaped = {"\\": r"\textbackslash{}", "&": r"\&", "%": r"\%", "$": r"\$", "#": r"\#",
               "_": r"\_", "{": r"\{", "}": r"\}", "~": r"\textasciitilde{}", "^": r"\textasciicircum{}"}

    def escape(item):
        return "".join(escaped.get(char, char) for char in str(item))

    def line(items):
        return " & ".join(map(escape, items)) + r" \\"

    return "\n".join((r"\begin{table}", r"\centering", r"\small", r"\caption{" + escape(title) + "}",
                      r"\begin{tabular}{" + "l" + "r" * (len(columns) - 1) + "}",
                      r"\hline", line(columns), r"\hline", *(line(row) for row in rows),
                      r"\hline", r"\end{tabular}", r"\end{table}"))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--format", choices=("markdown", "latex", "both"), default="both")
    args = parser.parse_args()
    with TestClient(create_app()) as client:
        tables = live_tables(client)
    if args.format in ("markdown", "both"):
        print("\n\n".join(markdown_table(*table) for table in tables))
    if args.format == "both":
        print()
    if args.format in ("latex", "both"):
        print("\n\n".join(latex_table(*table) for table in tables))


if __name__ == "__main__":
    main()
