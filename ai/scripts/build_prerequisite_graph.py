"""Build reproducible machine-authored prerequisite evidence from local inputs."""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from importlib import import_module
from pathlib import Path
import re
import sqlite3
import subprocess

import networkx as nx

from pathgraph_ai.adapters.lexical_resolver import LexicalResolver, normalize_text
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.settings import settings

FIELDS = ("prerequisite", "target", "tier", "provenance", "rationale", "signal_1", "signal_2")
# Scope taxonomy to computing skills and direct domain relations of serving occupations.
TRACK_POLICY = {
    "programming computer systems": ("computer programming", "Software testing"),
    "computer programming": ("computer programming", "Software testing"),
    "web programming": ("HTML", "HTTP"),
    "database and network design and administration": ("Relational databases", "Computer networking"),
    "software and applications development and analysis": ("computer programming", "Requirements analysis"),
    "computer use": ("Operating systems",),
    "managing, gathering and storing digital data": ("Data validation", "Data modeling"),
    "analysing and evaluating information and data": ("Statistics", "Data validation"),
    "setting up and protecting computer systems": ("Operating systems", "Information security"),
    "protecting ict devices": ("Information security", "Network security"),
    "resolving computer problems": ("Operating systems", "Monitoring fundamentals"),
}


def read(path: Path) -> list[dict[str, str]]:
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def verifies(signal: str, pair: tuple[str, str], esco_required: set[tuple[str, str]]) -> bool:
    if signal == "python_platform_linux":
        import inspect
        return "Linux" in inspect.getsource(import_module("platform"))
    if signal == "esco_essential":
        return pair in esco_required
    if signal.startswith("python_ast:"):
        return hasattr(import_module("ast"), signal.split(":")[1])
    if signal.startswith("python_stdlib:"):
        _, module, attr = signal.split(":")
        namespace = import_module(module)
        if hasattr(namespace, attr):
            return True
        owner = {"bdb": "Bdb", "html.parser": "HTMLParser", "http.client": "HTTPConnection"}.get(module)
        return bool(owner and hasattr(getattr(namespace, owner), attr))
    sql = {
        "sqlite_primary_key": "CREATE TABLE t(id INTEGER PRIMARY KEY)",
        "sqlite_foreign_key": "CREATE TABLE t(parent_id REFERENCES parent(id))",
        "sqlite_aggregate": "SELECT SUM(amount) FROM (SELECT 3 AS amount)",
        "sqlite_subquery": "SELECT (SELECT 3)",
        "sqlite_transaction": "BEGIN; CREATE TABLE t(x); ROLLBACK;",
    }
    if signal in sql:
        connection = sqlite3.connect(":memory:")
        try:
            connection.executescript(sql[signal])
        finally:
            connection.close()
        return True
    if signal == "local_node_runtime":
        return subprocess.run(["node", "-e", "process.exit(1 + 1 === 2 ? 0 : 1)"], check=False).returncode == 0
    if signal == "typescript_distribution":
        # The repo already pins TypeScript for its frontend. Confirm its JavaScript file support.
        package = (settings.computing_data_dir.parents[1] / "frontend" / "package.json").read_text(encoding="utf-8")
        return '"typescript"' in package
    return signal in {"mdn_html_course", "mdn_css_course", "postgresql_tutorial", "windows_tcpip_documentation"}


def main() -> None:
    directory = settings.computing_data_dir
    graph = CompetencyGraph.from_processed_data(
        settings.processed_data_dir, settings.seeds_dir / "prerequisites.csv",
        include_inferred_prerequisites=False, include_curriculum_prerequisites=True,
        computing_data_dir=directory, load_generated_evidence=False,
    )
    resolver = LexicalResolver(graph.skills)

    def resolve(label: str) -> str:
        uri = resolver.resolve(label, allow_fuzzy=False).skill_uri
        if uri is None:
            raise ValueError(f"Unknown or ambiguous skill {label!r}")
        return uri

    hard = graph.prerequisite_graph.copy()
    dag = nx.DiGraph(hard.edges())
    records = {}
    esco = read(settings.raw_data_dir / "skillSkillRelations_en.csv")
    esco_required = {(r["relatedSkillUri"], r["originalSkillUri"]) for r in esco if r["relationType"] == "essential"}
    overlay = {uri for uri, skill in graph.skills.items() if skill.get("computing_tracks")}
    domain = set().union(*(set(graph.requirement_graph.successors(uri)) for uri in graph.occupations))
    domain.update(uri for uri, skill in graph.skills.items() if skill.get("is_digital"))
    domain |= overlay
    labels = {uri: info["preferredLabel"] for uri, info in graph.skills.items()}

    def add(u: str, v: str, tier: str, rationale: str, signal: str, corroboration: str = "") -> None:
        if u == v or (u, v) in records or hard.has_edge(u, v):
            return
        if v in dag and u in dag and nx.has_path(dag, v, u):
            if tier == "T1":
                raise ValueError(f"Corroborated edge creates a cycle: {labels[u]} → {labels[v]}")
            return
        dag.add_edge(u, v)
        records[u, v] = (u, v, tier, "machine_authored", rationale[:140], signal, corroboration)

    for row in read(directory / "round2_corroboration.csv"):
        if None in row:
            raise ValueError(f"Invalid corroboration row: {row}")
        pair = (resolve(row["prerequisite"]), resolve(row["target"]))
        evidence = row["independent_signal"]
        corroborated = verifies(evidence, pair, esco_required)
        add(*pair, "T1" if corroborated else "T2", row["rationale"],
            "definition:" + row["knowledge_signal"], evidence if corroborated else "")

    hard_only = nx.DiGraph(hard.edges())
    hard_only.add_edges_from(pair for pair, row in records.items() if row[2] == "T1")
    reduced_hard = nx.transitive_reduction(hard_only)
    records = {pair: row for pair, row in records.items() if row[2] != "T1" or reduced_hard.has_edge(*pair)}
    dag = nx.DiGraph(hard.edges())
    dag.add_edges_from(records)
    group_pairs = set()
    for row in read(directory / "prerequisite_alternatives.csv"):
        pair = (resolve(row["prerequisite"]), resolve(row["target"]))
        group_pairs.add(pair)
        dag.add_edge(*pair)
    if not nx.is_directed_acyclic_graph(dag):
        raise ValueError("Corroborated edges and prerequisite alternatives introduce a cycle.")

    for row in read(directory / "prerequisite_sequences.csv"):
        add(resolve(row["prerequisite"]), resolve(row["target"]), "T2", row["rationale"], "instructor_sequence")

    # Preserve existing strong soft directions where acyclic. The legacy audit data remains in history.
    for u, v, evidence in sorted(graph.advisory_prerequisites.edges(data=True)):
        if evidence["edge_tier"] == "T2" and u != v:
            add(u, v, "T2", evidence["notes"], "retained_seed:" + evidence["evidence_source"])

    for family in read(directory / "prerequisite_families.csv"):
        foundation = resolve(family["foundation"])
        pattern = re.compile(family["topic_pattern"].casefold())
        for uri in sorted(overlay):
            skill = graph.skills[uri]
            if family["track"] not in skill["computing_tracks"]:
                continue
            if skill["computing_type"] not in family["include_types"].split("|"):
                continue
            if not pattern.search(normalize_text(" ".join([labels[uri], *skill["computing_terms"]]))):
                continue
            add(foundation, uri, "T2", f"Study {labels[foundation]} as background for {labels[uri]}.",
                f"overlay:{family['track']}:{skill['computing_level']}:{skill['computing_type']}")

    for row in esco:
        u, v = row["relatedSkillUri"], row["originalSkillUri"]
        if u not in domain or v not in domain:
            continue
        if graph.skills[u]["skillType"] != "knowledge":
            continue
        add(u, v, "T2", f"ESCO links {labels[u]} as associated knowledge for {labels[v]}.",
            "esco_skill_relation:" + row["relationType"])

    groups: dict[str, set[str]] = defaultdict(set)
    for target in sorted(domain):
        if target not in graph.taxonomy_graph:
            continue
        for parent in graph.taxonomy_graph.successors(target):
            parent_label = graph.taxonomy_graph.nodes[parent].get("preferredLabel")
            if parent_label in TRACK_POLICY:
                groups[parent_label].add(target)
            if parent in domain:
                add(parent, target, "T2", f"ESCO places {labels[target]} under {labels[parent]}.", "esco_hierarchy")

    for parent, targets in sorted(groups.items()):
        for foundation in TRACK_POLICY[parent]:
            u = resolve(foundation)
            for v in sorted(targets):
                if parent == "database and network design and administration":
                    text = normalize_text(labels[v])
                    network = bool(re.search(r"network|dns|dhcp|routing|ip addressing|protocol|packet|ethernet", text))
                    if (foundation == "Computer networking") != network:
                        continue
                add(u, v, "T2", f"Related foundation for the ESCO topic {parent}.", "esco_taxonomy_group:" + parent)

    # Rank structural signals over broad shared-topic hints when both already imply the same path.
    dag.remove_edges_from(group_pairs)
    reduced = nx.transitive_reduction(dag)
    records = {
        pair: row for pair, row in records.items()
        if row[2] == "T1" or reduced.has_edge(*pair)
    }
    with (directory / "generated_prerequisites.csv").open("w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow(FIELDS)
        writer.writerows(row for _, row in sorted(records.items()))
    print(dict(Counter(row[2] for row in records.values())))


if __name__ == "__main__":
    main()
