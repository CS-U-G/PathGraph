"""Curated demo assessment items mapped to canonical ESCO skills with scoring logic."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class AssessmentOption:
    """A choice option in a multiple-choice assessment item."""

    key: str
    text: str


@dataclass(frozen=True)
class AssessmentItem:
    """A single diagnostic assessment item grounded in an ESCO skill."""

    item_id: str
    occupation_uri: str
    skill_uri: str
    skill_label: str
    question: str
    options: list[AssessmentOption]
    correct_key: str
    difficulty: int = 1  # 1 to 5 scale
    rationale: str = ""


# Target: Software Developer (Tier 1 core computing)
SOFTWARE_DEVELOPER_OCCUPATION_URI = "http://data.europa.eu/esco/occupation/f2b15a0e-e65a-438a-affb-29b9d50b77d1"

DEMO_ASSESSMENT_ITEMS: list[AssessmentItem] = [
    AssessmentItem(
        item_id="item_eng_principles_1",
        occupation_uri=SOFTWARE_DEVELOPER_OCCUPATION_URI,
        skill_uri="http://data.europa.eu/esco/skill/209a5498-3449-4689-8ed9-bd08cab4fd78",
        skill_label="engineering principles",
        question="Which design principle states that a software component should be open for extension but closed for modification?",
        options=[
            AssessmentOption("A", "Single Responsibility Principle"),
            AssessmentOption("B", "Open/Closed Principle"),
            AssessmentOption("C", "Liskov Substitution Principle"),
            AssessmentOption("D", "Dependency Inversion Principle"),
        ],
        correct_key="B",
        difficulty=2,
        rationale="The Open/Closed Principle (the 'O' in SOLID) requires that software entities be open for extension but closed for modification.",
    ),
    AssessmentItem(
        item_id="item_programming_1",
        occupation_uri=SOFTWARE_DEVELOPER_OCCUPATION_URI,
        skill_uri="http://data.europa.eu/esco/skill/21d2f96d-35f7-4e3f-9745-c533d2dd6e97",
        skill_label="computer programming",
        question="What is the average time complexity of searching for an element in a balanced binary search tree (AVL or Red-Black tree)?",
        options=[
            AssessmentOption("A", "O(1)"),
            AssessmentOption("B", "O(log n)"),
            AssessmentOption("C", "O(n)"),
            AssessmentOption("D", "O(n log n)"),
        ],
        correct_key="B",
        difficulty=2,
        rationale="A balanced binary search tree maintains a height of O(log n), providing O(log n) average and worst-case search complexity.",
    ),
    AssessmentItem(
        item_id="item_debug_tools_1",
        occupation_uri=SOFTWARE_DEVELOPER_OCCUPATION_URI,
        skill_uri="http://data.europa.eu/esco/skill/6014921e-1d25-4039-adc2-04852d61880e",
        skill_label="ICT debugging tools",
        question="When analyzing an unexpected exception in a running application, what debugging artifact inspects the active nested function invocations leading up to the failure?",
        options=[
            AssessmentOption("A", "The call stack / backtrace"),
            AssessmentOption("B", "The heap allocation profile"),
            AssessmentOption("C", "The assembly opcode trace"),
            AssessmentOption("D", "The CPU cache miss register"),
        ],
        correct_key="A",
        difficulty=1,
        rationale="The call stack (or backtrace) records active stack frames and nested function calls leading to the error point.",
    ),
    AssessmentItem(
        item_id="item_web_services_1",
        occupation_uri=SOFTWARE_DEVELOPER_OCCUPATION_URI,
        skill_uri="http://data.europa.eu/esco/skill/f84a433f-34f1-4083-b0a3-24802623509c",
        skill_label="web services",
        question="Under the REST architectural style, which HTTP method is specified as idempotent for replacing a resource state?",
        options=[
            AssessmentOption("A", "POST"),
            AssessmentOption("B", "PUT"),
            AssessmentOption("C", "PATCH"),
            AssessmentOption("D", "CONNECT"),
        ],
        correct_key="B",
        difficulty=2,
        rationale="RFC 9110 defines PUT as idempotent. Repeating the same PUT has the same intended effect as making it once.",
    ),
    AssessmentItem(
        item_id="item_technical_texts_1",
        occupation_uri=SOFTWARE_DEVELOPER_OCCUPATION_URI,
        skill_uri="http://data.europa.eu/esco/skill/85c11255-469f-41bd-a6d1-382bc4a87783",
        skill_label="interpret technical texts",
        question="According to RFC 2119 keyword standards in engineering specifications, what does the keyword 'MUST' or 'REQUIRED' signify?",
        options=[
            AssessmentOption("A", "An advisory recommendation that may be ignored based on business judgment"),
            AssessmentOption("B", "An absolute requirement of the specification for valid conformance"),
            AssessmentOption("C", "A deprecated feature maintained solely for backwards compatibility"),
            AssessmentOption("D", "An optional implementation detail left to developer discretion"),
        ],
        correct_key="B",
        difficulty=1,
        rationale="RFC 2119 defines 'MUST' and 'REQUIRED' as absolute requirements of the specification.",
    ),
]


def get_assessment_items_for_occupation(occupation_uri: str) -> list[AssessmentItem]:
    """Retrieve curated diagnostic assessment items for a given occupation URI."""
    clean_uri = occupation_uri.strip()
    return [item for item in DEMO_ASSESSMENT_ITEMS if item.occupation_uri == clean_uri]


def score_assessment_submission(
    answers: dict[str, str], items: list[AssessmentItem] | None = None
) -> dict[str, dict[str, Any]]:
    """Score a dictionary of {item_id: selected_key} against assessment items.

    Returns a mapping of item_id -> {
        'skill_id': str,
        'skill_label': str,
        'correct': bool,
        'score': float, # 1.0 or 0.0
        'item_id': str,
        'selected_key': str,
        'correct_key': str,
        'rationale': str,
        'difficulty': int,
    }
    """
    item_map = {item.item_id: item for item in (DEMO_ASSESSMENT_ITEMS if items is None else items)}
    results: dict[str, dict[str, Any]] = {}

    for item_id, selected_key in answers.items():
        item = item_map.get(item_id)
        if item is None:
            raise ValueError(f"Unknown assessment item: {item_id}")
        clean_key = selected_key.strip().upper()
        if clean_key not in {option.key for option in item.options}:
            raise ValueError(f"Select a valid answer for {item.skill_label}.")

        is_correct = clean_key == item.correct_key
        score = 1.0 if is_correct else 0.0

        results[item_id] = {
            "skill_id": item.skill_uri,
            "skill_label": item.skill_label,
            "correct": is_correct,
            "score": score,
            "item_id": item.item_id,
            "selected_key": clean_key,
            "correct_key": item.correct_key,
            "rationale": item.rationale,
            "difficulty": item.difficulty,
        }

    return results
