"""Validate resource CSV metadata and optionally re-fetch each named HTML page."""
from __future__ import annotations

import argparse
import csv
from datetime import date
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit
from urllib.request import Request, urlopen


FIELDS = ("skill_id", "url", "title", "provider", "level", "type", "cost", "language", "verified_at")


class TitleReader(HTMLParser):
    def __init__(self):
        super().__init__()
        self.inside_title = False
        self.chunks = []

    def handle_starttag(self, tag, attrs):
        if tag == "title":
            self.inside_title = True

    def handle_endtag(self, tag):
        if tag == "title":
            self.inside_title = False

    def handle_data(self, data):
        if self.inside_title:
            self.chunks.append(data)


def load(path):
    with path.open(newline="", encoding="utf-8") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Resource catalogue columns are invalid.")
        seen = set()
        for line, row in enumerate(reader, start=2):
            if None in row or not all((row.get(name) or "").strip() for name in FIELDS):
                raise ValueError(f"Missing or extra metadata at line {line}.")
            url = urlsplit(row["url"])
            key = (row["skill_id"], row["url"])
            if (
                url.scheme != "https" or not url.hostname or url.username or url.password
                or key in seen or not row["skill_id"].startswith(("pg:skill/", "http://data.europa.eu/esco/skill/"))
                or row["level"] not in {"foundation", "core", "advanced"}
                or row["cost"] not in {"free", "freemium", "paid"}
                or date.fromisoformat(row["verified_at"]) > date.today()
            ):
                raise ValueError(f"Invalid resource at line {line}.")
            seen.add(key)
            yield row


def check_page(entry):
    request = Request(entry["url"], headers={"User-Agent": "PathGraph catalogue verification"})
    with urlopen(request, timeout=12) as response:
        if response.status != 200 or response.headers.get_content_type() != "text/html":
            raise ValueError(f"expected HTTP 200 and HTML, received {response.status}")
        page = response.read(1_000_000).decode(response.headers.get_content_charset() or "utf-8", errors="replace")
    title = TitleReader()
    title.feed(page)
    if " ".join(" ".join(title.chunks).split()) != " ".join(entry["title"].split()):
        raise ValueError("page title changed")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("catalog", type=Path)
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    entries = list(load(args.catalog))
    failures = []
    if args.fetch:
        for entry in entries:
            try:
                check_page(entry)
            except (OSError, ValueError) as exc:
                failures.append(f"{entry['url']}: {exc}")
    for failure in failures:
        print(failure)
    print(f"entries={len(entries)} urls_checked={len(entries) if args.fetch else 0} failures={len(failures)}")
    raise SystemExit(bool(failures))


if __name__ == "__main__":
    main()
