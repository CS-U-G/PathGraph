"""Inspect resolver output for local UTF-8 text excerpts without writing samples."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import re
from statistics import fmean

DEFAULT_DIRECTORY = Path(__file__).resolve().parents[1] / "tests" / "golden" / "real_text"
SKILL_SECTION = re.compile(r"^(?:technical\s+)?(?:skills|competencies|tools|technologies)\s*:", re.I)
NEXT_SECTION = re.compile(r"^\s*[A-Za-z][\w /&-]{0,50}:")
LIST_MARKER = re.compile(r"^\s*(?:[•*-]|\d+[.)])\s+")


def listed_phrases(text):
    """Only treat entries in explicit skill sections as unresolved candidates."""
    active = False
    for line in text.splitlines():
        line = line.lstrip()
        heading = SKILL_SECTION.match(line)
        if heading:
            active = True
            line = line[heading.end():]
        elif not line.strip() or NEXT_SECTION.match(line):
            active = False
        if active:
            for phrase in re.split(r"[,;|]", LIST_MARKER.sub("", line)):
                if phrase.strip():
                    yield phrase.strip()


def inspect_text(text, extractor):
    detected = {match.skill_uri: match for match in extractor.extract(text)} if text.strip() else {}
    unresolved = {}
    for phrase in dict.fromkeys(listed_phrases(text)):
        # Keep production extraction's evidence and polarity rules for detected skills.
        # The lexical result here diagnoses linkage of explicit list entries only.
        match = extractor.resolver.resolve(phrase, allow_fuzzy=False)
        if match.skill_uri is None:
            unresolved[phrase] = match.status
    scores = [match.confidence for match in detected.values()]
    return {
        "detected_skills": [{"label": match.preferred_label, "id": match.skill_uri,
                             "match": match.status, "confidence": match.confidence}
                            for match in detected.values()],
        "unresolved_phrases": [{"phrase": phrase, "status": status} for phrase, status in unresolved.items()],
        "confidence_summary": {
            "detected": len(scores), "unresolved_listed": len(unresolved),
            "min": min(scores) if scores else None,
            "mean": round(fmean(scores), 4) if scores else None,
            "max": max(scores) if scores else None,
        },
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--directory", type=Path, default=DEFAULT_DIRECTORY)
    args = parser.parse_args()
    if not args.directory.is_dir():
        parser.error(f"Text directory does not exist: {args.directory}")
    files = sorted(path for path in args.directory.iterdir() if path.is_file() and path.suffix.lower() == ".txt")
    if not files:
        print(f"No .txt files found in {args.directory}.")
        return 0

    from fastapi.testclient import TestClient
    from pathgraph_ai.api.service import create_app

    failed = False
    with TestClient(create_app()) as client:
        extractor = client.app.state.cv_skill_extractor
        for path in files:
            try:
                text = path.read_text(encoding="utf-8-sig")
                output = inspect_text(text, extractor)
            except (OSError, ValueError) as exc:
                output = {"error": str(exc)}
                failed = True
            print(json.dumps({"file": path.name, **output}, ensure_ascii=False))
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
