"""Multi-stage lexical skill resolver grounded in ESCO v1.2.1."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterable
from dataclasses import dataclass
from itertools import chain
from typing import Any

from rapidfuzz import fuzz, process


SKILL_TOKEN = re.compile(r"(?<!\w)\.[^\W_]+|[^\W_]+(?:\.[^\W_]+)*(?:[+#]+)?")
_MAX_FUZZY_QUERY_LENGTH = 256
_RELEASE = re.compile(
    r"(?P<name>.+?)\s*(?:(?<=\+)v?\d{2}|\s+v?\d{1,3}(?:\.(?:\d{1,3}|x)){0,2})",
    re.IGNORECASE,
)
_SKILL_QUALIFIER = re.compile(
    r"(?P<name>.+?)\s+(?:programming|development|scripting|framework|runtime|language|administration)",
    re.IGNORECASE,
)

# ESCO v1.2.1 includes aliases that denote related concepts. Visual Studio and
# .NET are broader than Visual Basic. CSS is a particular style sheet language.
_UNSAFE_ALIASES = {
    "http://data.europa.eu/esco/skill/13bdd41a-2a18-441f-96db-41252c519413": {
        ".net", "visual studio", "visual studio .net",
    },
    "http://data.europa.eu/esco/skill/c2999f0c-eb37-4cdf-b9b0-82107b628794": {
        "cascading style sheets", "css",
    },
}


def fold_unicode(text: str) -> str:
    """Normalizes compatibility forms and accents while preserving case."""
    if text.isascii():
        return text
    decomposed = unicodedata.normalize("NFKD", text)
    return "".join(char for char in decomposed if not unicodedata.combining(char))


def normalize_text(text: str) -> str:
    """Normalizes skill labels while retaining symbols in technical names."""
    return " ".join(SKILL_TOKEN.findall(fold_unicode(text or "").casefold()))


def _token_sort_key(term: str) -> str:
    if " " not in term:
        return term
    sorted_term = " ".join(sorted(term.split()))
    return term if sorted_term == term else sorted_term


@dataclass(frozen=True)
class ResolutionResult:
    """Result of resolving a skill label or identifier against ESCO."""

    query: str
    status: str  # EXACT_ID | NORMALIZED_LABEL | NORMALIZED_ALIAS | FUZZY_MATCH | AMBIGUOUS | UNRESOLVED
    skill_uri: str | None
    preferred_label: str | None
    confidence: float
    matched_term: str | None = None
    candidates: list[tuple[str, str, float]] | None = None  # (uri, label, score)

    @property
    def can_carry_proficiency(self) -> bool:
        """A score can be assigned to a canonical or exact-taxonomy match."""
        return self.status in {"EXACT_ID", "NORMALIZED_LABEL", "NORMALIZED_ALIAS"} and self.skill_uri is not None


class LexicalResolver:
    """Deterministic lexical resolver cascade with exact, normalized, and fuzzy matching."""

    def __init__(
        self,
        skills: dict[str, dict[str, Any]],
        fuzzy_threshold: float = 88.0,
        ambiguity_margin: float = 3.0,
    ) -> None:
        self.skills = skills
        self.fuzzy_threshold = fuzzy_threshold
        self.ambiguity_margin = ambiguity_margin

        self.uri_index = skills
        self.norm_pref_index: dict[str, set[str]] = {}
        self.norm_alt_index: dict[str, set[str]] = {}
        self.computing_terms: dict[str, set[str]] = {}
        self._technical_product_terms: set[str] = set()
        self.overlay_identifiers: dict[str, str] = {}

        for uri, skill in skills.items():
            for name in skill.get("computing_terms", ()):
                term = normalize_text(name)
                self.computing_terms.setdefault(term, set()).add(uri)
                if skill.get("computing_type") in {"language", "framework", "platform", "tool"} and len(term) >= 2:
                    self._technical_product_terms.add(term)
            pref = normalize_text(skill.get("preferredLabel", ""))
            if pref:
                self.norm_pref_index.setdefault(pref, set()).add(uri)

            alt_raw = skill.get("altLabels", "")
            if isinstance(alt_raw, list):
                alt_list = alt_raw
            elif isinstance(alt_raw, str):
                alt_list = alt_raw.splitlines()
            else:
                alt_list = []

            for alt in alt_list:
                term = normalize_text(alt) if isinstance(alt, str) else ""
                if term and term not in _UNSAFE_ALIASES.get(uri, ()):
                    self.norm_alt_index.setdefault(term, set()).add(uri)

        # token_sort_ratio is ratio applied to sorted tokens. Cache catalog
        # sort keys once and retain original terms by matching choice index.
        self._fuzzy_terms = [term for term in self.iter_exact_terms() if not any(char in term for char in ".+#")]
        self._fuzzy_choices = [_token_sort_key(term) for term in self._fuzzy_terms]

    def iter_exact_terms(self) -> Iterable[str]:
        """Yields distinct normalized preferred labels and aliases."""
        return chain(
            self.norm_pref_index,
            (term for term in self.norm_alt_index if term not in self.norm_pref_index),
        )

    def _label(self, uri: str) -> str:
        return self.uri_index[uri].get("preferredLabel", "")

    def _exact_result(self, query: str, term: str, uris: set[str], preferred: bool) -> ResolutionResult:
        confidence = 0.98 if preferred else 0.92
        if len(uris) != 1:
            candidates = [(uri, self._label(uri), confidence) for uri in sorted(uris)]
            return ResolutionResult(query, "AMBIGUOUS", None, None, 0.0, candidates=candidates)
        uri = next(iter(uris))
        status = "NORMALIZED_LABEL" if preferred else "NORMALIZED_ALIAS"
        return ResolutionResult(query, status, uri, self._label(uri), confidence, matched_term=term)

    def _fuzzy_result(self, query: str, term: str) -> ResolutionResult:
        if not (4 <= len(term) <= _MAX_FUZZY_QUERY_LENGTH) or any(char in term for char in ".+#"):
            return ResolutionResult(query, "UNRESOLVED", None, None, 0.0)
        matches = process.extract(
            _token_sort_key(term),
            self._fuzzy_choices,
            scorer=fuzz.ratio,
            score_cutoff=max(0.0, self.fuzzy_threshold - self.ambiguity_margin),
            limit=None,
        )
        if not matches or matches[0][1] < self.fuzzy_threshold:
            return ResolutionResult(query, "UNRESOLVED", None, None, 0.0)

        best_score = matches[0][1]
        concept_scores: dict[str, float] = {}
        best_term = self._fuzzy_terms[matches[0][2]]
        for _, score, index in matches:
            if best_score - score > self.ambiguity_margin:
                break
            matched_term = self._fuzzy_terms[index]
            if score == best_score:
                best_term = min(best_term, matched_term)
            for uri in chain(self.norm_pref_index.get(matched_term, ()), self.norm_alt_index.get(matched_term, ())):
                concept_scores.setdefault(uri, score)

        if len(concept_scores) > 1:
            ranked = sorted(concept_scores.items(), key=lambda item: (-item[1], item[0]))
            candidates = [(uri, self._label(uri), score) for uri, score in ranked[:5]]
            return ResolutionResult(query, "AMBIGUOUS", None, None, 0.0, candidates=candidates)

        uri = next(iter(concept_scores))
        return ResolutionResult(query, "FUZZY_MATCH", uri, self._label(uri), round(best_score / 100, 4), best_term)

    def resolve(
        self, query: str, skill_id: str | None = None, *, allow_fuzzy: bool = True
    ) -> ResolutionResult:
        """Resolves a claimed skill label or canonical identifier."""
        query = (query or "").strip()
        identifier = (skill_id or "").strip() or query
        identifier = self.overlay_identifiers.get(identifier, identifier)
        if identifier in self.uri_index:
            return ResolutionResult(query or identifier, "EXACT_ID", identifier, self._label(identifier), 1.0, identifier)

        term = normalize_text(query)
        if term in self.computing_terms:
            return self._exact_result(query, term, self.computing_terms[term], preferred=False)
        if term in self.norm_pref_index:
            return self._exact_result(query, term, self.norm_pref_index[term], preferred=True)
        if term in self.norm_alt_index:
            return self._exact_result(query, term, self.norm_alt_index[term], preferred=False)
        if allow_fuzzy:
            for pattern in (_RELEASE, _SKILL_QUALIFIER):
                match = pattern.fullmatch(query)
                normalized_name = normalize_text(match.group("name")) if match else ""
                if normalized_name in self._technical_product_terms:
                    # Canonicalize a bounded version or role qualifier only on known computing products.
                    return self._exact_result(
                        query, normalized_name, self.computing_terms[normalized_name], preferred=False,
                    )
            return self._fuzzy_result(query, term)
        return ResolutionResult(query, "UNRESOLVED", None, None, 0.0)
