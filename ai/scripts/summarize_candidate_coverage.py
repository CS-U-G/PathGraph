"""Summarize offline resource candidates for the two beginner curricula."""
from collections import Counter
import json

from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app
from pathgraph_ai.domain.computing import RELEASE_CAREERS
from pathgraph_ai.recommenders.resource_csv import load_resources
from pathgraph_ai.settings import settings


def summarize(rows, plans):
    sizes = Counter(row["url"] for row in rows)
    if any(count > 4 for count in sizes.values()):
        raise ValueError("A resource URL is assigned to more than four skills.")
    results = {}
    for career, steps in plans.items():
        ids = {step["skill_id"] for step in steps}
        matches = [row for row in rows if row["skill_id"] in ids]
        results[career] = {
            "beginner_steps": len(steps),
            "steps_with_candidate": len({row["skill_id"] for row in matches}),
            "distinct_urls": len({row["url"] for row in matches}),
        }
    return results


def main():
    resources = load_resources(settings.resources_dir / "candidates.csv", "unverified")
    plans = {}
    with TestClient(create_app()) as client:
        for career, uri in RELEASE_CAREERS.items():
            response = client.post("/v1/recommendation-plan", json={
                "learner": {"skills": [], "target": {"occupation_id": uri}},
            })
            response.raise_for_status()
            plans[career] = response.json()["curriculum"]["learning_path"]
    print(json.dumps(summarize(resources, plans), ensure_ascii=False))


if __name__ == "__main__":
    main()
