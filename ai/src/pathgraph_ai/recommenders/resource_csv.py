"""Read verified and pending resource catalogue records."""
from __future__ import annotations

import csv
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

FIELDS = ("skill_id", "url", "title", "provider", "level", "type", "cost", "language", "verified_at", "status")


def load_resources(path: Path, status: str) -> list[dict[str, str]]:
    rows = []
    seen = set()
    with path.open(newline="", encoding="utf-8-sig") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError(f"Resource catalogue columns are invalid: {path.name}")
        for line, row in enumerate(reader, start=2):
            if None in row or any(value is None for value in row.values()):
                raise ValueError(f"Missing or extra columns at line {line}.")
            url = urlsplit(row["url"])
            key = (row["skill_id"], row["url"])
            if (
                row["status"] != status or key in seen or url.scheme != "https"
                or not url.hostname or url.username or url.password
                or not row["skill_id"].startswith(("pg:skill/", "http://data.europa.eu/esco/skill/"))
                or not all(row[field].strip() for field in ("provider", "type", "language"))
                or row["level"] not in {"foundation", "core", "advanced"}
                or row["cost"] not in {"free", "freemium", "paid"}
            ):
                raise ValueError(f"Invalid resource at line {line}.")
            if status == "verified":
                if not row["title"].strip() or date.fromisoformat(row["verified_at"]) > date.today():
                    raise ValueError(f"Missing title or invalid verification date at line {line}.")
            elif row["title"] or row["verified_at"]:
                raise ValueError(f"An unverified candidate contains verification metadata at line {line}.")
            seen.add(key)
            rows.append(row)
    return rows
