"""Regressions for extracting explicit canonical skills from unstructured text."""

import pytest

from pathgraph_ai.adapters.lexical_resolver import LexicalResolver
from pathgraph_ai.adapters.skill_extractor import SkillExtractor
from pathgraph_ai.settings import AI_DIR


SQL_URI = "http://data.europa.eu/esco/skill/598de5b0-5b58-4ea7-8058-a4bc4d18c742"
CV_CLAIMS = (
    "My teammate built Java while I used SQL.",
    "I watched a tutorial on Python, and I used SQL.",
)


@pytest.fixture
def claim_resolver():
    return LexicalResolver({
        SQL_URI: {"preferredLabel": "SQL"},
        "pg:skill/java": {"preferredLabel": "Java"},
        "http://data.europa.eu/esco/skill/ccd0a1d9-afda-43d9-b901-96344886e14d": {"preferredLabel": "Python"},
    })


@pytest.mark.parametrize("text", CV_CLAIMS, ids=("teammate-contrast", "tutorial-first-person-reset"))
def test_extracts_only_the_first_person_skill_claim(claim_resolver, text):
    extractor = SkillExtractor(claim_resolver, learner_claims=True)
    assert [result.skill_uri for result in extractor.extract(text)] == [SQL_URI]


def test_external_comparison_applies_claim_filter_only_to_cv_candidate(claim_resolver, monkeypatch):
    monkeypatch.syspath_prepend(str(AI_DIR / "scripts"))
    from compare_external_skills import observations

    rows = [{"sentence": text, "label": "SQL"} for text in CV_CLAIMS]
    generic, generic_nil = observations(rows, claim_resolver, claim_resolver, context="generic")
    cv, cv_nil = observations(rows, claim_resolver, claim_resolver, context="cv")
    assert generic == [(1, 3, 1, 3)] * len(rows)
    assert cv == [(1, 3, 1, 2)] * len(rows)
    assert cv_nil == generic_nil


@pytest.fixture
def extractor():
    return SkillExtractor(
        LexicalResolver(
            {
                "python": {"preferredLabel": "Python (computer programming)", "altLabels": ["Python"]},
                "java": {"preferredLabel": "Java (computer programming)", "altLabels": "Java"},
                "js": {"preferredLabel": "JavaScript"},
                "cpp": {"preferredLabel": "C++"},
                "csharp": {"preferredLabel": "C#", "altLabels": ["C Sharp"]},
                "sql": {"preferredLabel": "SQL"},
                "git": {"preferredLabel": "tools for software configuration management", "altLabels": "Git"},
                "r": {"preferredLabel": "R"},
                "ux": {"preferredLabel": "user experience"},
                "search": {"preferredLabel": "search engine optimisation", "altLabels": "SEO"},
                "programming": {"preferredLabel": "computer programming"},
                "dialing": {"preferredLabel": "direct inward dialing", "altLabels": "DID"},
                "one": {"preferredLabel": "mobile video", "altLabels": "media design"},
                "two": {"preferredLabel": "digital media", "altLabels": "media design"},
            }
        )
    )


def test_extracts_explicit_distinct_mentions_in_order(extractor) -> None:
    text = "Skills: Python, C++, C#, JavaScript, SQL, C Sharp, Git\n\nI improved user experience and SEO."
    results = extractor.extract(text)
    assert [result.skill_uri for result in results] == ["python", "cpp", "csharp", "js", "sql", "git", "ux", "search"]
    assert all(result.confidence > 0 for result in results)


def test_extracts_short_language_in_skills_list(extractor) -> None:
    assert [result.skill_uri for result in extractor.extract("Programming languages: R, SQL")] == ["r", "sql"]


def test_handles_inline_heading_and_geographic_name(extractor) -> None:
    text = "Consulted in Java (Indonesia). Skills: R and SQL."
    assert [result.skill_uri for result in extractor.extract(text)] == ["r", "sql"]


def test_rejects_unsupported_tokens_and_unrelated_contexts(extractor) -> None:
    text = "Met R. Smith and Pythons at JavaScripted. Contact Java@example.com or https://example.org/python."
    assert extractor.extract(text) == []


def test_rejects_ambiguous_negated_and_aspirational_mentions(extractor) -> None:
    text = "No experience with Java or Python, but I use SQL. I want to learn C++. Media design."
    assert [result.skill_uri for result in extractor.extract(text)] == ["sql"]


def test_handles_parenthesized_catalog_names_and_local_negation(extractor) -> None:
    text = "Skills: Python (computer programming), SQL (no production experience), C#."
    assert [result.skill_uri for result in extractor.extract(text)] == ["python", "csharp"]


def test_distinguishes_negative_claims_from_affirmative_prose(extractor) -> None:
    text = "I don't know Python. I have never coded in C++. I did fine and have no trouble using SQL."
    assert [result.skill_uri for result in extractor.extract(text)] == ["sql"]


def test_skills_heading_does_not_turn_an_initial_into_a_language(extractor) -> None:
    text = "Skills: SQL. I met R. Smith."
    assert [result.skill_uri for result in extractor.extract(text)] == ["sql"]


def test_does_not_assemble_phrases_across_boundaries(extractor) -> None:
    assert extractor.extract("I interviewed a user.\nExperience in marketing.") == []


def test_inflected_job_text_mentions_require_a_unique_multiword_match() -> None:
    resolver = LexicalResolver({
        "risk": {"preferredLabel": "assess risk factors"},
        "other": {"preferredLabel": "approve release plans"},
        "duplicate": {"preferredLabel": "approving release plan"},
    })
    extractor = SkillExtractor(resolver, inflected_terms=True)
    result, = extractor.extract("Assessing risk factors and approving release plans are part of the job.")
    assert result.skill_uri == "risk" and not result.can_carry_proficiency
    assert extractor.extract("Assessing risk. Factors include cost.") == []
    assert extractor.extract("No experience assessing risk factors.") == []


@pytest.mark.parametrize(
    "text", ["", "   ", "Python\x00", "x" * 100_001],
    ids=["empty", "blank", "null-byte", "oversize"],
)
def test_rejects_empty_malformed_and_oversize_input(extractor, text: str) -> None:
    with pytest.raises(ValueError):
        extractor.extract(text)


@pytest.mark.parametrize("text", [
    "I am learning Python but use SQL.",
    "I'm still learning Python; I use SQL.",
    "I plan to learn Python but use SQL.",
    "Skills: Python (still learning), SQL.",
    "Learning: Python. Skills: SQL.",
])
def test_ongoing_or_planned_study_does_not_supply_skill_evidence(extractor, text):
    assert [result.skill_uri for result in extractor.extract(text)] == ["sql"]
