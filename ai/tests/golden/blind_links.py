"""Score exact canonical matches on the frozen CV-style phrase fixture."""

import json
from pathlib import Path

from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app


def main():
    fixture = json.loads(Path(__file__).with_name("blind_skill_phrases.json").read_bytes())
    positives = negatives = hits = false_accepts = wrong_id = 0
    with TestClient(create_app()) as client:
        resolver = client.app.state.resolver
        for case in fixture["cases"]:
            match = resolver.resolve(case["text"])
            actual = match.skill_uri if match.can_carry_proficiency else None
            expected = case["canonical_id"]
            if expected is None:
                negatives += 1
                false_accepts += actual is not None
            else:
                positives += 1
                hits += actual == expected
                wrong_id += actual is not None and actual != expected
    print(json.dumps({
        "correct": hits, "positives": positives, "recall": hits / positives,
        "wrong_canonical_id": wrong_id, "false_accepts": false_accepts, "negatives": negatives,
        "false_accept_rate": false_accepts / negatives,
    }, indent=2))


if __name__ == "__main__":
    main()
