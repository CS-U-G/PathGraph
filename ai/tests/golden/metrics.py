"""Measure declared-skill linking and current graph scale at the serving boundary."""
import json
from pathlib import Path

from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app


def main():
    fixture = json.loads(Path(__file__).with_name("vocabulary.json").read_text(encoding="utf-8"))
    with TestClient(create_app()) as client:
        resolver = client.app.state.resolver
        graph = client.app.state.graph
        missing = [term for term in fixture["technical"] if not resolver.resolve(term).can_carry_proficiency]
        accepted = [term for term in fixture["negative"] if resolver.resolve(term).can_carry_proficiency]
        print(json.dumps({
            "exact_linked": len(fixture["technical"]) - len(missing),
            "technical_terms": len(fixture["technical"]),
            "unresolved": missing,
            "false_accepts": accepted,
            "negative_terms": len(fixture["negative"]),
            "strict_edges": graph.prerequisite_graph.number_of_edges(),
            "advisory_edges": graph.advisory_prerequisites.number_of_edges(),
        }, indent=2))


if __name__ == "__main__":
    main()
