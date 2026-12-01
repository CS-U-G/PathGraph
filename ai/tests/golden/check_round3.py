"""Guard the curriculum order and produce a disaggregated prerequisite audit."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

from fastapi.testclient import TestClient

from pathgraph_ai.api.service import create_app
from tests.golden.run import TRACKS, CVS, request_plan

LOW_VALUE = {
    "use an application-specific interface", "technical drawings", "use technical drawing software",
    "perform scientific research", "building systems monitoring technology", "Haskell", "KDevelop",
}
LANGUAGES = {"Python (computer programming)", "Java", "JavaScript", "C#"}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path(".work/round3-graph-audit.json"))
    args = parser.parse_args()
    counts = {}
    with TestClient(create_app()) as client:
        graph = client.app.state.graph
        occupations = {row["preferredLabel"]: uri for uri, row in graph.occupations.items()}
        for career in TRACKS:
            uri = occupations[career]
            plan = request_plan(client, uri, [])
            steps = plan["curriculum"]["learning_path"]
            position = {row["skill_id"]: idx for idx, row in enumerate(steps, 1)}
            names = {row["label"]: idx for idx, row in enumerate(steps, 1)}
            assert not LOW_VALUE & {row["label"] for row in steps[:20]}, career
            inversions = [(graph.skills[u]["preferredLabel"], graph.skills[v]["preferredLabel"])
                          for u, v in graph.taxonomy_order if u in position and v in position
                          and position[u] > position[v]]
            assert not inversions, (career, inversions)
            hard_ids, advisory_ids = set(), set()
            for edge in plan["prerequisite_edges"]:
                if edge["group_id"] is not None and not edge["selected"]:
                    continue
                bucket = hard_ids if edge["hard"] else advisory_ids
                bucket.update([edge["prerequisite_skill_id"], edge["target_skill_id"]])
            roots = [row for row in steps if row["root_foundation"]]
            for row in roots:
                skill = row["skill_id"]
                assert row["level"] == "foundation", (career, row)
                assert not graph.get_prerequisites(skill)
                assert not graph.advisory_prerequisites.pred.get(skill)
                assert not graph.alternative_prerequisites.get(skill)
                assert skill not in graph.foundation_predecessors
            counts[career] = {
                "steps": len(steps),
                "hard_incident": len(position.keys() & hard_ids),
                "advisory_only": len((position.keys() & advisory_ids) - hard_ids),
                "root_foundation": len(roots),
                "flagged_roots": [{"skill_id": row["skill_id"], "label": row["label"]} for row in roots],
                "taxonomy_inversions": len(inversions),
            }
            if career == "web developer":
                counts[career]["positions"] = {label: names[label] for label in (
                    "computer programming", "JavaScript", "Authentication", "Node.js",
                    "REST API", "Relational databases", "HTTP",
                )}
                assert names["computer programming"] < names["JavaScript"] < names["TypeScript"]
                assert names["CSS"] < names["Responsive web design"]
                assert all(names[label] < names["Authentication"]
                           for label in ("HTTP", "Node.js", "REST API", "Relational databases"))
                declared = request_plan(client, uri, [{"label": label} for label in TRACKS[career]])
                checks = declared["curriculum"]["meta"]["quick_checks"]
                assert {row["label"] for row in checks} == {"HTML", "CSS", "JavaScript"}
                assert all(row["action"] == "confirm_first" for row in checks)
                assert any(row["dependent_skill_ids"] for row in checks)
                counts[career]["confirm_first"] = [row["label"] for row in checks]
            if career == "ethical hacker":
                counts[career]["positions"] = {label: names[label] for label in ("operating systems", "Linux")}
                assert names["operating systems"] < names["Linux"]
            if career == "software developer":
                group = [edge for edge in plan["prerequisite_edges"]
                         if edge["group_id"] == "first-language-data-structures"]
                assert len(group) == 4 and all(edge["hard"] for edge in group)
                assert {edge["prerequisite_label"] for edge in group} == LANGUAGES
                selected, = [edge["prerequisite_label"] for edge in group if edge["selected"]]
                assert selected == "Python (computer programming)"
                assert names["computer programming"] < names[selected] < names["Data structures"]
                assert names[selected] < names["Object-oriented programming"]
                alternative = request_plan(client, uri, [{"label": "Java", "proficiency": 0.85}])
                actual, = [edge for edge in alternative["prerequisite_edges"] if edge["selected"]
                           and edge["group_id"] == "first-language-data-structures"]
                assert actual["prerequisite_label"] == "Java" and actual["group_satisfied"]
                counts[career]["first_language"] = selected
                counts[career]["positions"] = {label: names[label] for label in (
                    "computer programming", selected, "Data structures", "Object-oriented programming",
                )}
            if career == "data engineer":
                extracted = client.post("/api/v1/skills/extract", json={"context": "cv", "text": CVS[career]})
                extracted.raise_for_status()
                claims = [{"label": row["label"], "skill_id": row["uri"], "source": "cv_mention"}
                          for row in extracted.json()["extracted_skills"]]
                cv = request_plan(client, uri, claims)
                checks = cv["curriculum"]["meta"]["quick_checks"]
                assert len(checks) == len(claims) and all(row["action"] == "verify_cv" for row in checks)
                assert any(row["dependent_skill_ids"] for row in checks)
                confirmed = request_plan(client, uri, [
                    {**claim, "source": "declared", "proficiency": 0.85} for claim in claims
                ])
                assert not confirmed["curriculum"]["meta"]["quick_checks"]
                original_ids = {row["skill_id"] for row in cv["curriculum"]["learning_path"]}
                confirmed_ids = {row["skill_id"] for row in confirmed["curriculum"]["learning_path"]}
                assert original_ids - confirmed_ids
                counts[career]["cv_checks"] = [row["label"] for row in checks]
                counts[career]["skills_removed_on_confirmation"] = sorted(
                    graph.skills[skill]["preferredLabel"] for skill in original_ids - confirmed_ids
                )
    text = json.dumps(counts, indent=2)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(text + "\n", encoding="utf-8")
    print(text)


if __name__ == "__main__":
    main()
