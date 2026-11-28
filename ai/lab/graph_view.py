"""Read-only inspection and rendering of PathGraph prerequisite relationships."""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from html import escape
from typing import Any, Literal

import networkx as nx
import plotly.graph_objects as go

from lab.pipeline import check_sequence_prerequisites
from pathgraph_ai.domain.competency_graph import CompetencyGraph


def build_graph_view(
    graph: CompetencyGraph,
    gaps: Sequence[Mapping[str, Any]],
    learner: Sequence[Mapping[str, Any]],
    selected_path: Sequence[str],
    *,
    scope: Literal["sequence", "target"] = "sequence",
    track: str | None = None,
) -> tuple[go.Figure, dict[str, Any]]:
    """Show recorded strict edges around the learner, requirements, and chosen order."""
    gap_by_id = {row["skill_uri"]: row for row in gaps}
    learner_by_id = {row["skill_id"]: row for row in learner}
    satisfied = {uri for uri, row in learner_by_id.items() if row["prerequisite_satisfied"]}
    path_steps = {uri: index for index, uri in enumerate(selected_path, start=1)}
    requirements = {
        uri for uri, row in gap_by_id.items()
        if scope == "target" or row["relation_type"] == "essential"
    }
    focus = requirements | path_steps.keys()
    active = set(path_steps) | {uri for uri in requirements if gap_by_id[uri]["is_unmet"]}
    missing_by_skill = {}
    for uri in sorted(active):
        unmet = graph.get_unmet_prerequisites(uri, satisfied, track or "")
        if unmet:
            missing_by_skill[uri] = sorted(unmet)
    missing = {uri for prerequisites in missing_by_skill.values() for uri in prerequisites}
    relevant_dependents = active | missing
    if track is None:
        direct = {uri: graph.get_prerequisites(uri) for uri in relevant_dependents}
    else:
        direct = {uri: graph.effective_prerequisites(uri, satisfied, track) for uri in relevant_dependents}
    prerequisites = {uri for predecessors in direct.values() for uri in predecessors}

    # Preserve the graph's real edges between visible competencies, including satisfied context.
    visible = nx.DiGraph()
    visible.add_nodes_from(sorted(focus | prerequisites | learner_by_id.keys()))
    if track is None:
        visible.add_edges_from(graph.prerequisite_graph.subgraph(visible.nodes).edges(data=True))
    else:
        visible.add_edges_from(
            (source, target, data) for target in visible
            for source, data in graph.hard_predecessors(target, track).items() if source in visible
        )

    if track is not None:
        for target, predecessors in sorted(direct.items()):
            for source in sorted(predecessors):
                if source in visible and target in visible and not visible.has_edge(source, target):
                    evidence = graph.scoped_predecessors(target, track).get(source)
                    if evidence is None:
                        evidence = next(row for _, member, row in graph.select_alternatives(target, satisfied, track)
                                        if member == source)
                    visible.add_edge(source, target, **evidence)

    strict_is_dag, cycle_components = graph.check_prerequisite_acyclicity()
    visible_is_dag = nx.is_directed_acyclic_graph(visible)
    topology = list(nx.lexicographical_topological_sort(visible)) if visible_is_dag else None

    rows = []
    for uri in visible:
        gap = gap_by_id.get(uri, {})
        rows.append({
            "skill_id": uri,
            "label": (graph.get_skill(uri) or {}).get("preferredLabel") or uri,
            "requirement": gap.get("relation_type"),
            "gap_status": gap.get("status"),
            "is_gap": gap.get("is_unmet", False),
            "gap": gap.get("gap"),
            "target_proficiency": gap.get("target_proficiency"),
            "learner_proficiency": learner_by_id.get(uri, {}).get("proficiency"),
            "existing_competency": uri in learner_by_id,
            "initial_prerequisite_satisfied": uri in satisfied,
            "missing_prerequisite": uri in missing,
            "prerequisite_status_unknown": graph.is_prerequisites_unknown(uri),
            "selected_step": path_steps.get(uri),
        })

    strict_edges = graph.prerequisite_graph.number_of_edges()
    warnings = []
    if not strict_edges:
        warnings.append(
            "The active graph contains zero admitted prerequisite edges. "
            "Acyclicity and sequence checks cannot validate undocumented prerequisites."
        )
    elif not visible.number_of_edges():
        warnings.append("No admitted prerequisite edges connect the competencies in this view.")

    labels = {row["skill_id"]: row["label"] for row in rows}
    checked_steps = sum(bool(direct[uri]) for uri in selected_path)
    if track is None:
        violations = check_sequence_prerequisites(graph, selected_path, satisfied)
    else:
        violations = []
        learned = set(satisfied)
        for step, target in enumerate(selected_path, 1):
            violations.extend({"step": step, "prerequisite": source, "dependent": target,
                               "reason": "late" if source in path_steps else "absent"}
                              for source in sorted(direct[target] - learned))
            learned.add(target)
    report = {
        "scope": scope,
        "strict_graph_edges": strict_edges,
        "strict_graph_is_dag": strict_is_dag,
        "visible_nodes": visible.number_of_nodes(),
        "visible_edges": visible.number_of_edges(),
        "visible_is_dag": visible_is_dag,
        "cycle_components": cycle_components,
        "topological_order": topology,
        "missing_prerequisites_by_skill": missing_by_skill,
        "sequence_steps_with_prerequisites": checked_steps,
        "sequence_prerequisites_compliant": not violations if checked_steps else None,
        "sequence_prerequisite_violations": violations,
        "warnings": warnings,
        "nodes": rows,
        "edges": [
            {
                **data,
                "prerequisite_id": source,
                "prerequisite_label": labels[source],
                "dependent_id": target,
                "dependent_label": labels[target],
            }
            for source, target, data in sorted(visible.edges(data=True))
        ],
    }
    return _plot(visible, rows, visible_is_dag), report


def _plot(graph: nx.DiGraph, rows: list[dict[str, Any]], is_dag: bool) -> go.Figure:
    """Lay out connected skills by dependency depth and isolates in a separate grid."""
    chart = go.Figure()
    by_uri = {row["skill_id"]: row for row in rows}
    isolates = set(nx.isolates(graph))
    connected = graph.subgraph(graph.nodes - isolates)
    positions: dict[str, tuple[float, float]] = {}
    if connected and is_dag:
        levels = list(nx.topological_generations(connected))
        for level, uris in enumerate(levels):
            x = 9.0 * level / max(1, len(levels) - 1)
            ordered = sorted(uris, key=lambda uri: (by_uri[uri]["selected_step"] or float("inf"), uri))
            for row, uri in enumerate(ordered):
                positions[uri] = (x, -float(row))
    elif connected:
        positions = {
            uri: (float(x) * 4 + 4.5, float(y) * 4)
            for uri, (x, y) in nx.circular_layout(connected).items()
        }

    grid_start = min((y for _, y in positions.values()), default=1) - 1.8
    ordered_isolates = sorted(isolates, key=lambda uri: (by_uri[uri]["selected_step"] or float("inf"), uri))
    columns = min(10, max(1, len(isolates)))
    for index, uri in enumerate(ordered_isolates):
        positions[uri] = (9.0 * (index % columns) / max(1, columns - 1), grid_start - index // columns)

    annotations = []
    for source, target, evidence in graph.edges(data=True):
        sx, sy = positions[source]
        tx, ty = positions[target]
        annotations.append({
            "x": tx, "y": ty, "ax": sx, "ay": sy, "xref": "x", "yref": "y",
            "axref": "x", "ayref": "y", "text": "", "showarrow": True,
            "arrowhead": 3, "arrowsize": 1.2, "arrowwidth": 1.1,
            "arrowcolor": "#75419d" if evidence.get("provenance") == "inferred" else "#64748b", "standoff": 10, "startstandoff": 9,
        })

    groups: dict[tuple[str, str, str], list[dict[str, Any]]] = {}
    for row in rows:
        if row["missing_prerequisite"]:
            category = ("Missing prerequisite", "#b91c5c", "diamond")
        elif row["is_gap"]:
            if row["requirement"] == "essential":
                category = ("Essential gap", "#b45309", "square")
            else:
                category = ("Optional gap", "#6d46b8", "triangle-up")
        elif row["existing_competency"]:
            category = ("Existing competency", "#087b6b", "circle")
        else:
            category = ("Other requirement", "#52627a", "circle-open")
        groups.setdefault(category, []).append(row)

    show_labels = len(rows) <= 14
    for (category, color, symbol), members in groups.items():
        x, y = zip(*(positions[row["skill_id"]] for row in members))
        hover = [
            [
                escape(str(row["label"])), escape(row["skill_id"]),
                row["requirement"] or "—", row["gap_status"] or "—",
                row["learner_proficiency"] if row["learner_proficiency"] is not None else "—",
                row["selected_step"] or "—",
                "Undocumented" if row["prerequisite_status_unknown"] else "Recorded",
            ]
            for row in members
        ]
        labels = []
        for row in members:
            step = str(row["selected_step"]) if row["selected_step"] else ""
            label = escape(str(row["label"])[:24]) if show_labels else ""
            labels.append(" · ".join(part for part in (step, label) if part))
        chart.add_trace(go.Scatter(
            x=x, y=y, name=category, mode="markers+text",
            marker={"size": 15, "color": color, "symbol": symbol},
            text=labels,
            textposition="top center", textfont={"color": color, "size": 12},
            customdata=hover,
            hovertemplate=(
                "<b>%{customdata[0]}</b><br>%{customdata[1]}<br>"
                "Requirement · %{customdata[2]}<br>Gap status · %{customdata[3]}<br>"
                "Learner proficiency · %{customdata[4]}<br>Selected step · %{customdata[5]}<br>"
                "Prerequisite status · %{customdata[6]}"
                "<extra>%{fullData.name}</extra>"
            ),
        ))

    if not rows:
        annotations.append({"text": "No competencies in this view", "showarrow": False})
    vertical_span = max((y for _, y in positions.values()), default=0) - min(
        (y for _, y in positions.values()), default=0,
    )
    chart.update_layout(
        template="plotly_white", plot_bgcolor="#f8fafc", paper_bgcolor="#f8fafc",
        height=min(760, max(360, int(vertical_span * 28) + 140)),
        margin={"t": 24, "r": 38, "b": 34, "l": 38}, dragmode="pan",
        hovermode="closest", legend={"orientation": "h", "y": -0.07},
        xaxis={"visible": False}, yaxis={"visible": False}, annotations=annotations,
    )
    return chart
