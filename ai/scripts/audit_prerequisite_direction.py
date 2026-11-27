"""Blind heuristic self-audit of stored prerequisite directions."""
import json
from random import Random

from fastapi.testclient import TestClient

from pathgraph_ai.adapters.lexical_resolver import normalize_text
from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import LEVELS


def guess(graph, pair):
    first, second = [graph.skills[uri] for uri in pair]
    a, b = [normalize_text(skill["preferredLabel"]) for skill in (first, second)]
    if a != b:
        if f" {a} " in f" {b} ":
            return pair
        if f" {b} " in f" {a} ":
            return pair[::-1]
    levels = [LEVELS.get(skill.get("computing_level")) for skill in (first, second)]
    if None not in levels and levels[0] != levels[1]:
        return pair if levels[0] < levels[1] else pair[::-1]
    return None


def main():
    with TestClient(create_app()) as client:
        graph = client.app.state.graph
        directions = set(graph.prerequisite_graph.edges)
        directions.update(
            (u, v) for u, v, evidence in graph.advisory_prerequisites.edges(data=True)
            if evidence["edge_tier"] == "T2"
        )
        pairs = sorted({tuple(sorted(edge)) for edge in directions if edge[::-1] not in directions})
        sample = Random(20261127).sample(pairs, min(100, len(pairs)))
        predictions = [guess(graph, pair) for pair in sample]
        guessed = [prediction for prediction in predictions if prediction is not None]
        correct = sum(prediction in directions for prediction in guessed)
        print(json.dumps({
            "method": "heuristic self-audit",
            "sampled": len(sample),
            "abstained": len(sample) - len(guessed),
            "guesses": len(guessed),
            "correct": correct,
            "agreement_if_guessed": correct / len(guessed) if guessed else None,
        }, indent=2))


if __name__ == "__main__":
    main()
