"""Promote official resource candidates that return HTTP 200 and a page title."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
from html.parser import HTMLParser
from pathlib import Path
from tempfile import NamedTemporaryFile
from urllib.parse import urlsplit
from urllib.request import Request, urlopen

from pathgraph_ai.recommenders.resource_csv import FIELDS, load_resources
from pathgraph_ai.settings import settings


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


def fetch_title(url):
    request = Request(url, headers={"User-Agent": "PathGraph catalogue verification"})
    with urlopen(request, timeout=12) as response:
        if (
            response.status != 200 or response.headers.get_content_type() != "text/html"
            or urlsplit(response.geturl()).scheme != "https"
        ):
            raise ValueError(f"expected HTTPS, HTTP 200 and HTML, received HTTP {response.status}")
        page = response.read(1_000_000).decode(response.headers.get_content_charset() or "utf-8", errors="replace")
    title = TitleReader()
    title.feed(page)
    found = " ".join("".join(title.chunks).split())
    if not found:
        raise ValueError("HTML page has no title")
    return found


def promote(candidates, catalog, fetch=fetch_title):
    verified = load_resources(catalog, "verified") if catalog.exists() else []
    previous = {(row["skill_id"], row["url"]) for row in verified}
    pending = [row for row in candidates if (row["skill_id"], row["url"]) not in previous]
    titles, failures = {}, {}
    for url in sorted({row["url"] for row in pending}):
        try:
            titles[url] = fetch(url)
        except (OSError, ValueError) as exc:
            failures[url] = str(exc)
    checked_at = datetime.now(timezone.utc).date().isoformat()
    promoted = [
        {**row, "title": titles[row["url"]], "verified_at": checked_at, "status": "verified"}
        for row in pending if row["url"] in titles
    ]
    if promoted:
        catalog.parent.mkdir(parents=True, exist_ok=True)
        with NamedTemporaryFile(mode="w", encoding="utf-8", newline="", dir=catalog.parent, delete=False) as output:
            staged = Path(output.name)
            writer = csv.DictWriter(output, fieldnames=FIELDS, lineterminator="\n")
            writer.writeheader()
            writer.writerows(sorted(verified + promoted, key=lambda row: (row["skill_id"], row["url"])))
        try:
            staged.replace(catalog)
        finally:
            staged.unlink(missing_ok=True)
    return len(previous), len(promoted), failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("candidates", nargs="?", type=Path, default=settings.resources_dir / "candidates.csv")
    parser.add_argument("--catalog", type=Path, default=settings.resources_dir / "catalog.csv")
    parser.add_argument("--fetch", action="store_true")
    args = parser.parse_args()
    if args.candidates.resolve() == args.catalog.resolve():
        if args.fetch:
            parser.error("Provide a candidates CSV to promote into the verified catalogue.")
        catalog = load_resources(args.catalog, "verified")
        print(f"verified_entries={len(catalog)}")
        return
    candidates = load_resources(args.candidates, "unverified")
    if not args.fetch:
        print(f"candidate_rows={len(candidates)} distinct_urls={len({r['url'] for r in candidates})}")
        return
    existing, promoted, failures = promote(candidates, args.catalog)
    for url, message in failures.items():
        print(f"{url}: {message}")
    print(f"candidates={len(candidates)} existing_verified={existing} promoted={promoted} failed_urls={len(failures)}")
    raise SystemExit(bool(failures))


if __name__ == "__main__":
    main()
