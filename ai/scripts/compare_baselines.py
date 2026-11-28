"""Compare curriculum behavior with frozen serving and an ESCO demand roadmap."""
from __future__ import annotations

from collections import Counter
import json
from pathlib import Path
from statistics import quantiles
from time import perf_counter

from fastapi.testclient import TestClient
import networkx as nx

from pathgraph_ai.api.service import create_app
from pathgraph_ai.recommenders.resource_catalog import RESOURCES
from pathgraph_ai.settings import settings
from tests.golden.run import TRACKS, request_plan


STAGE = {name: i for i, name in enumerate(("Foundations", "Core", "Specialisation", "Professional practice", "Additional ESCO requirements"))}


def profiles(graph, occupation):
    requirements = sorted(r.skill_uri for r in graph.get_occupation_requirements(occupation))
    samples = requirements[:5]
    values = ([], [None], [0.9], [0.1], [None, 0.1])
    for levels in values:
        yield [{"skill_id": skill, "label": skill, "proficiency": value}
               for skill in samples for value in levels]



def check_plan_dependencies(graph, track, rank, satisfied, blocked_by):
    """Independently reconstruct blockers from shared, scoped and alternative data."""
    scope_name = "full-stack" if track == "full-stack-django" else track
    scope = graph.scoped_prerequisites.get(scope_name)
    excluded = graph.scoped_exclusions.get(scope_name, set()) | graph.scoped_demotions.get(scope_name, set())
    counts = Counter(violations=0, blocker_mismatches=0)
    for target_id in rank:
        required = {u for u in graph.prerequisite_graph.predecessors(target_id)
                    if (u, target_id) not in excluded}
        if scope is not None and target_id in scope:
            required.update(u for u, evidence in scope.pred[target_id].items()
                            if evidence["edge_tier"] <= settings.edge_min_tier)
        for group in graph.alternative_prerequisites.get(target_id, {}):
            members = graph.alternative_members(target_id, group, track)
            evidence = next(iter(members.values()))
            if evidence["edge_tier"] <= settings.edge_min_tier and not (members.keys() & satisfied):
                default = graph.first_language_defaults.get(track) if group.startswith("first-language-") else None
                required.add(default if default in members else min(members))
        unmet = required - satisfied
        counts["violations"] += sum(u not in rank or rank[u] >= rank[target_id] for u in unmet)
        counts["blocker_mismatches"] += unmet != set(blocked_by.get(target_id, []))
    return counts

def main():
    baseline = json.loads(Path("tests/golden/baseline.json").read_text(encoding="utf-8"))
    b0 = Counter()
    current = Counter()
    static = Counter()
    by_track = {}
    by_career_edges = Counter()
    durations = []
    started = perf_counter()
    with TestClient(create_app()) as client:
        startup = perf_counter() - started
        graph = client.app.state.graph
        hard = graph.prerequisite_graph
        structural = nx.DiGraph(hard.edges())
        structural.add_edges_from(
            (u, v) for u, v, evidence in graph.advisory_prerequisites.edges(data=True)
            if evidence["edge_tier"] in {"T1", "T2", "T3"}
        )
        structural.add_edges_from(
            (u, v) for v, groups in graph.alternative_prerequisites.items()
            for members in groups.values() for u in members
        )
        assert nx.is_directed_acyclic_graph(structural)
        for scoped in graph.scoped_prerequisites.values():
            assert nx.is_directed_acyclic_graph(nx.compose(nx.DiGraph(hard.edges()), scoped))
        incident = {node for node, degree in structural.degree() if degree}
        for occupation, row in graph.occupations.items():
            target = row["preferredLabel"]
            track = graph.occupation_tracks.get(occupation, "")
            essential = {r.skill_uri for r in graph.get_occupation_requirements(occupation)
                         if r.relation_type == "essential"}
            for claims in profiles(graph, occupation):
                start = perf_counter()
                plan = request_plan(client, occupation, claims)
                durations.append((perf_counter() - start) * 1000)
                steps = plan["curriculum"]["learning_path"]
                metadata = plan["curriculum"]["meta"]
                ids = [step["skill_id"] for step in steps]
                rank = {uri: idx for idx, uri in enumerate(ids)}
                reported = set(metadata["omitted_essential_skill_ids"])
                mastered = {
                    claim["skill_id"] for claim in claims
                    if claim["proficiency"] is not None and claim["proficiency"] >= 0.75
                }
                current["cases"] += 1
                current["missing_essential"] += len(essential - (rank.keys() | reported | mastered))
                current["essential_total"] += len(essential - mastered)
                current["scheduled_essential"] += len((essential - mastered) & rank.keys())
                levels = {}
                engine = client.app.state.path_engine
                for claim in claims:
                    skill = claim["skill_id"]
                    value = claim["proficiency"]
                    if value is None:
                        value = settings.provisional_proficiency
                    levels[skill] = min(value, levels.get(skill, 1.0))
                satisfied = {uri for uri, value in levels.items() if value >= engine.prereq_satisfaction_threshold}
                current.update(check_plan_dependencies(graph, track, rank, satisfied, plan["blocked_by"]))
                by_career_edges[target] += plan["prerequisite_edges_checked"]
                current["edges_checked"] += plan["prerequisite_edges_checked"]
                current["stage_reversals"] += sum(
                    STAGE[a["stage"]] > STAGE[b["stage"]] for a, b in zip(steps, steps[1:])
                )
                if claims or target not in TRACKS:
                    continue
                frozen = baseline[f"{target}/beginner"]
                b0["steps"] += frozen["step_count"]
                b0["with_resources"] += frozen["curriculum_with_resource"]
                b0["edges_checked"] += frozen["edges_checked"]
                static_uris = sorted(
                    (u for u in essential if not graph.requirement_graph[occupation][u].get("computing_profile")),
                    key=lambda u: (-graph.skills[u].get("skill_versatility", 0), u),
                )
                static_ranks = {uri: index for index, uri in enumerate(static_uris)}
                static["steps"] += len(static_uris)
                static["with_resources"] += sum(u in RESOURCES for u in static_uris)
                static["missing_goal_essentials"] += len(essential - static_ranks.keys())
                for v in static_uris:
                    for u in hard.predecessors(v):
                        static["edges_checked"] += 1
                        static["violations"] += u not in static_ranks or static_ranks[u] >= static_ranks[v]
                visible_edges = {
                    edge[key] for edge in plan["prerequisite_edges"]
                    for key in ("prerequisite_skill_id", "target_skill_id")
                    if edge["group_id"] is None or edge["selected"]
                }
                by_track[target] = {
                    "steps": len(steps),
                    "with_resources": sum(u in RESOURCES for u in ids),
                    "hard_incident_or_root": sum(bool(hard.degree(step["skill_id"])) or step["root_foundation"]
                                                 for step in steps),
                    "incident_or_root": sum(step["skill_id"] in incident or step["root_foundation"] for step in steps),
                    "plan_incident_or_root": sum(step["skill_id"] in visible_edges or step["root_foundation"] for step in steps),
                    "edges_checked": plan["prerequisite_edges_checked"],
                }
        sensitive = 0
        for occupation, row in graph.occupations.items():
            label = row["preferredLabel"]
            if label not in TRACKS:
                continue
            empty = request_plan(client, occupation, [])["curriculum"]["learning_path"]
            declared = request_plan(client, occupation, [
                {"label": term} for term in TRACKS[label]
            ])["curriculum"]["learning_path"]
            sensitive += empty != declared
    print(json.dumps({
        "hard_edges": hard.number_of_edges(),
        "advisory_edges": graph.advisory_prerequisites.number_of_edges(),
        "structural_edges": structural.number_of_edges(), "cycles": 0,
        "B0_seed_beginner": b0, "B1_seed_beginner": static,
        "hard_edges_exercised_by_career": dict(sorted(by_career_edges.items())),
        "B2_seed_beginner": by_track, "B2_all_cases": current,
        "seed_declared_plan_changes": sensitive, "startup_s": round(startup, 3),
        "warm_plan_p95_ms": round(quantiles(durations, n=100, method="inclusive")[94], 2),
    }, indent=2))
    if current["violations"] or current["blocker_mismatches"] or current["stage_reversals"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
