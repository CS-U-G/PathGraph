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


STAGE = {name: i for i, name in enumerate(("Foundations", "Core", "Specialisation", "Professional practice"))}


def profiles(graph, occupation):
    requirements = sorted(r.skill_uri for r in graph.get_occupation_requirements(occupation))
    samples = requirements[:5]
    values = ([], [None], [0.9], [0.1], [None, 0.1])
    for levels in values:
        yield [{"skill_id": skill, "label": skill, "proficiency": value}
               for skill in samples for value in levels]


def main():
    baseline = json.loads(Path("tests/golden/baseline.json").read_text(encoding="utf-8"))
    b0 = Counter()
    current = Counter()
    static = Counter()
    by_track = {}
    durations = []
    started = perf_counter()
    with TestClient(create_app()) as client:
        startup = perf_counter() - started
        graph = client.app.state.graph
        hard = graph.prerequisite_graph
        assert nx.is_directed_acyclic_graph(hard)
        for occupation, row in graph.occupations.items():
            target = row["preferredLabel"]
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
                for target_id in rank:
                    unmet = set(hard.predecessors(target_id)) - satisfied
                    current["violations"] += sum(
                        u not in rank or rank[u] >= rank[target_id] for u in unmet
                    )
                    current["blocker_mismatches"] += unmet != set(plan["blocked_by"].get(target_id, []))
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
                by_track[target] = {
                    "steps": len(steps),
                    "with_resources": sum(u in RESOURCES for u in ids),
                    "hard_incident_or_root": sum(bool(hard.degree(step["skill_id"])) or step["root_foundation"]
                                                 for step in steps),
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
        "B0_seed_beginner": b0, "B1_seed_beginner": static,
        "B2_seed_beginner": by_track, "B2_all_cases": current,
        "seed_declared_plan_changes": sensitive, "startup_s": round(startup, 3),
        "warm_plan_p95_ms": round(quantiles(durations, n=100, method="inclusive")[94], 2),
    }, indent=2))


if __name__ == "__main__":
    main()
