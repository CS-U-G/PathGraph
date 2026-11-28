"""Computing taxonomy and occupation profiles layered over pinned ESCO data."""

from __future__ import annotations

import csv
import io
from hashlib import sha256
from pathlib import Path

from pathgraph_ai.adapters.lexical_resolver import normalize_text


AI_ENGINEER = "http://data.europa.eu/esco/occupation/35553663-deab-4d9a-bf22-15c1625d28e8"
FULL_STACK = "pg:career/full-stack-developer"
WEB_DEVELOPER = "http://data.europa.eu/esco/occupation/c40a2919-48a9-40ea-b506-1f34f693496d"
RELEASE_CAREERS = {"AI Engineer": AI_ENGINEER, "Full-Stack Developer": FULL_STACK}
RELEASE_TRACKS = {"ai", "full-stack", "full-stack-django"}


LEVELS = {"foundation": 0, "core": 1, "advanced": 2}


def load_rows(path: Path, checksums: dict[str, str]) -> list[dict[str, str]]:
    contents = path.read_bytes()
    checksums[path.name] = sha256(contents).hexdigest()
    return list(csv.DictReader(io.StringIO(contents.decode("utf-8"), newline="")))


def merge_computing_skills(
    rows: list[dict], directory: Path, checksums: dict[str, str],
) -> dict[str, str]:
    """Merge exact matches into ESCO and register local concepts when no match exists."""
    current = {row["conceptUri"]: row for row in rows}
    aliases: dict[str, str] = {}
    canonical: set[str] = set()
    for concept in load_rows(directory / "concepts.csv", checksums):
        overlay_id = concept["id"]
        esco_id = concept["esco_uri"]
        if (
            not overlay_id.startswith("pg:skill/") or overlay_id in aliases
            or concept["level"] not in LEVELS
            or not normalize_text(concept["label"])
            or concept["provenance"] != "machine_authored"
            or bool(esco_id) != bool(concept["match_type"])
            or concept["match_type"] not in {"", "exact", "close", "broader"}
            or (esco_id and esco_id not in current)
        ):
            raise ValueError(f"Invalid computing concept: {overlay_id}")
        is_exact = concept["match_type"] == "exact"
        uri = esco_id if is_exact else overlay_id
        if uri in canonical:
            raise ValueError(f"Duplicate computing concept: {uri}")
        canonical.add(uri)
        aliases[overlay_id] = uri
        terms = [concept["label"], *filter(None, concept["aliases"].split("|"))]
        if is_exact:
            row = current[uri]
            original_aliases = row.get("altLabels") or []
            if isinstance(original_aliases, str):
                original_aliases = original_aliases.splitlines()
            row["esco_alt_labels"] = original_aliases
            row["altLabels"] = sorted(set(original_aliases) | set(terms))
        else:
            row = {
                "conceptUri": uri, "preferredLabel": concept["label"], "altLabels": terms[1:],
                "skillType": "knowledge" if concept["type"] == "concept" else "skill/competence",
            }
            rows.append(row)
        row.update({
            "computing_terms": terms, "computing_level": concept["level"], "computing_type": concept["type"],
            "computing_tracks": concept["tracks"].split("|"), "taxonomy": "esco" if is_exact else "overlay",
        })
    return aliases


def esco_extraction_view(skills: dict[str, dict]) -> dict[str, dict]:
    """Retain the ESCO vocabulary for generic unstructured extraction."""
    catalogue = {}
    for uri, row in skills.items():
        if row.get("taxonomy") == "overlay":
            continue
        if "esco_alt_labels" in row:
            row = {**row, "altLabels": row["esco_alt_labels"], "computing_terms": ()}
        catalogue[uri] = row
    return catalogue


_PRODUCT_TYPES = {"platform", "tool", "framework", "library", "vendor_product"}
_PRODUCT_LANGUAGES = {"pl sql", "transact sql", "sass", "less css"}
_NON_REQUIRED_FORMAT_EDGES = {
    ("client-server architecture", "graphql"),
    ("client-server architecture", "websocket"),
    ("html", "websocket"),
    ("javascript", "json"),
    ("http", "urls"),
    ("rest api", "openapi"),
    ("relational databases", "data serialization"),
}


def product_prerequisite(skill: dict) -> bool:
    return (
        skill.get("computing_type") in _PRODUCT_TYPES
        or normalize_text(skill["preferredLabel"]) in _PRODUCT_LANGUAGES
    )


def advisory_only_relationship(source: dict, dependent: dict) -> bool:
    # Across both tracks, a product or vendor dialect is advisory at most, and a
    # format or protocol with no actual dependency is also advisory at most.
    # Both are omitted from review. The Docker deployment exercise has explicit
    # scoped prerequisites for its concrete workflow and stays out of review.
    before = normalize_text(source["preferredLabel"])
    after = normalize_text(dependent["preferredLabel"])
    return (
        dependent.get("computing_type") in _PRODUCT_TYPES
        or after in _PRODUCT_LANGUAGES
        or (before, after) in _NON_REQUIRED_FORMAT_EDGES
    )
