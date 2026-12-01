import csv

import pytest

from pathgraph_ai.recommenders.resource_csv import FIELDS, load_resources
from scripts.verify_catalog import promote


def write_csv(path, rows):
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def test_only_successful_fetches_are_promoted(tmp_path):
    candidate_path = tmp_path / "candidates.csv"
    catalog = tmp_path / "catalog.csv"
    metadata = dict(title="", provider="Publisher", level="foundation", type="reference",
                    cost="free", language="en", verified_at="", status="unverified")
    good = "https://example.com/available"
    bad = "https://example.com/missing"
    rows = [{**metadata, "skill_id": f"pg:skill/{skill}", "url": url}
            for skill, url in (("python", good), ("functions", good), ("git", bad))]
    write_csv(candidate_path, rows)
    calls = []

    def fetch(url):
        calls.append(url)
        if url == bad:
            raise OSError("404")
        return "Programming — Publisher"

    pending = load_resources(candidate_path, "unverified")
    with pytest.raises(ValueError):
        load_resources(candidate_path, "verified")
    assert promote(pending, catalog, fetch) == (0, 2, {bad: "404"})
    assert calls.count(good) == 1
    accepted = load_resources(catalog, "verified")
    assert [row["title"] for row in accepted] == ["Programming — Publisher"] * 2
    assert promote(pending, catalog, fetch) == (2, 0, {bad: "404"})
    assert calls.count(good) == 1
