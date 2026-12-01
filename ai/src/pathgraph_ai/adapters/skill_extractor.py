"""Conservative, taxonomy-grounded skill mentions in English CV or job text."""

from __future__ import annotations

import re
import unicodedata
from collections.abc import Iterator
from functools import lru_cache

from pathgraph_ai.adapters.lexical_resolver import LexicalResolver, ResolutionResult, SKILL_TOKEN, fold_unicode

MAX_EXTRACTION_TEXT_LENGTH = 100_000

_CONTACT = re.compile(
    r"\b(?:https?://|www\.)\S+|(?<![\w.%+-])[\w.%+-]+@[\w.-]+\.[a-z]{2,}", re.IGNORECASE
)
_CLAUSE_BOUNDARY = re.compile(r"[;!?]|\.(?=\s|$)|\b(?:but|however|whereas)\b", re.IGNORECASE)
_CLAIM_BOUNDARY = re.compile(
    rf"{_CLAUSE_BOUNDARY.pattern}|\b(?:although|though)\b|"
    r"(?:,|\b(?:and|while|then)\b)(?=\s+(?:I|we|my\s+(?:teammate|colleague|team))\b)", re.IGNORECASE,
)
_PHRASE_SEPARATOR = re.compile(r"[\s\-–—]+|\s*\(\s*")
_SKILL_HEADING = re.compile(
    r"^\s*(?:(?:technical|professional|core)\s+)?(?:skills|competencies|"
    r"(?:programming\s+)?languages|tools|technologies)(?:\s*:\s*|\s*$)",
    re.IGNORECASE,
)
_OTHER_HEADING = re.compile(r"^\s*[\w][\w /&-]{0,50}:\s*")
_LIST_PREFIX = re.compile(r"(?:^\s*(?:[•*+-]\s*)?|[,|/&]\s*|\band\s+)$", re.IGNORECASE)
_PARENTHESES = re.compile(r"\([^()]*\)")
_NO_EXPERIENCE = r"no\s+(?:[a-z]+\s+)?(?:experience|knowledge|exposure)"
_NEGATIVE_CUE = re.compile(
    r"^\s*(?:[•*-]\s*)?no\b(?!\s+(?:less|fewer|more)\b)|"
    r"^\s*(?:currently\s+)?learning\s*:|"
    rf"\b(?:{_NO_EXPERIENCE}|without|never\s+(?:used|worked|studied|learned|coded|programmed|implemented|built|tested)|"
    r"lack(?:s|ing)?\s+(?:of\s+)?(?:knowledge|experience)|unfamiliar\s+with|"
    r"(?:little|minimal)\s+(?:practical\s+)?(?:experience|knowledge|exposure)|"
    r"struggl(?:e|es|ed|ing)\s+with|"
    r"(?:do|does|did|have|has|had)(?:\s+not|n['’]t)\s+(?:use[ds]?|know|work(?:ed)?\s+with)|"
    r"not\s+(?:familiar\s+with|experienced\s+with|used|proficient\s+in)|"
    r"want(?:s)?\s+to\s+learn|hope(?:s)?\s+to\s+learn|interested\s+in\s+learning|"
    r"plan(?:s|ning)?\s+to\s+learn|currently\s+learning|"
    r"(?:am|is|are|i['’]m|we['’]re|they['’]re)\s+(?:still\s+)?learning)\b",
    re.IGNORECASE,
)
_NEGATIVE_SUFFIX = re.compile(
    rf"\s*\(\s*(?:{_NO_EXPERIENCE}|unfamiliar|never\s+used|(?:currently|still)\s+learning)\b",
    re.IGNORECASE,
)
_UNSUPPORTED_CLAIM = re.compile(
    r"\b(?:never\s+(?:written|wrote|trained|run)|"
    r"(?:did|have|has|had)(?:\s+not|n['’]t)\s+(?:write|written|train(?:ed)?|build|built|implement(?:ed)?|test(?:ed)?|run)|"
    r"(?:cannot|can['’]t|could\s+not|couldn['’]t)\s+(?:write|build|train|use|apply|implement|test)|"
    r"(?:would\s+like|intend|aim)\s+to\s+(?:learn|study|try)|"
    r"(?:watched|observed|shadowed)\s+(?:a\s+|my\s+|the\s+)?(?:tutorials?|demos?|team\s*mates?|colleagues?))\b|"
    r"(?:^|[,–—])\s*(?:my|our|a|another|the)\s+(?:team\s*mate|team|colleague|developer|engineer)"
    r"\s+(?:handled|owned|implemented|wrote|built|developed|maintained|tested|used)\b",
    re.IGNORECASE,
)
_JAVA_LOCATION_PREFIX = re.compile(
    r"\b(?:born|based|resided|lived|moved|travel(?:led|ed)|worked)\s+(?:in|on|to|from)\s*$"
    r"|\b(?:visited|from|island\s+of)\s*$",
    re.IGNORECASE,
)
_JAVA_LOCATION_SUFFIX = re.compile(r"\s*(?:[(,]\s*)?(?:island|indonesia)\b", re.IGNORECASE)
_SHORT_LANGUAGE_CONTEXT = re.compile(r"\s+(?:programming|language|software)\b", re.IGNORECASE)
_SPARK_FRAMEWORK_CONTEXT = re.compile(r"\s+(?:java\s+(?:micro)?framework|web\s+framework)\b", re.IGNORECASE)

# Some ESCO aliases or labels also occur as ordinary English words. Require an
# explicit skills list for these, and require uppercase for ambiguous acronyms.
_CONTEXTUAL_WORDS = {"agile", "access", "design", "email", "excel", "go", "lead", "mocha", "plan", "sequel"}
_AMBIGUOUS_ACRONYMS = {"call", "did"}
_COMMON_TECH_WORDS = {"react", "docker", "express", "flask", "flutter", "helm", "pandas", "redis", "rust", "spark"}
_SPECIFIC_SLASH_TERMS = {"ci cd", "tcp ip"}
_CONNECTORS = frozenset({"a", "an", "of", "the", "with"})


@lru_cache(maxsize=16384)
def _inflection_key(word: str) -> str:
    """Conflate regular English inflections without touching technical tokens."""
    if len(word) < 4 or not word.isascii() or not word.isalpha():
        return word
    if word.endswith("ies") and len(word) >= 5:
        return word[:-3] + "y"
    if word.endswith("ied") and len(word) >= 5:
        return word[:-3] + "y"
    if word.endswith("ing") and len(word) >= 6 and word not in {"spring", "string"}:
        word = word[:-3]
        if word[-1] == word[-2] and word[-1] in "bdgmnprt":
            word = word[:-1]
    elif word.endswith("ed") and len(word) >= 5:
        word = word[:-2]
        if word[-1] == word[-2] and word[-1] in "bdgmnprt":
            word = word[:-1]
    elif word.endswith(("ches", "shes", "xes", "sses", "zzes")):
        word = word[:-2]
    elif word.endswith("s") and not word.endswith(("ss", "us", "is", "ics")):
        word = word[:-1]
    return word[:-1] if len(word) > 3 and word.endswith("e") else word


def validate_extraction_text(text: str, max_length: int = MAX_EXTRACTION_TEXT_LENGTH) -> str:
    """Rejects input that cannot represent bounded, decoded plain text."""
    if not isinstance(text, str):
        raise ValueError("Skill extraction requires non-blank text.")
    if len(text) > max_length:
        raise ValueError(f"Skill extraction text exceeds {max_length} characters.")
    if not text.strip():
        raise ValueError("Skill extraction requires non-blank text.")
    if any(char not in "\t\r\n" and unicodedata.category(char) in {"Cc", "Cs"} for char in text):
        raise ValueError("Skill extraction text contains invalid control characters.")
    return text


class SkillExtractor:
    """Finds explicit mentions using the resolver's normalized ESCO terms.

    Scans whole tokens within clauses, preferring longest matches. It emits one
    result per canonical URI and never runs fuzzy matching against CV prose.
    """

    def __init__(
        self, resolver: LexicalResolver, max_text_length: int = MAX_EXTRACTION_TEXT_LENGTH,
        *, learner_claims: bool = False, inflected_terms: bool = False, flexible_phrases: bool = False,
    ) -> None:
        self.resolver = resolver
        self.max_text_length = max_text_length
        self.learner_claims = learner_claims
        self._max_words_by_first_token: dict[str, int] = {}
        self._inflected: dict[tuple[str, ...], str | None] = {}
        self._inflected_width: dict[str, int] = {}
        self._flexible_phrases = flexible_phrases
        for term in resolver.iter_exact_terms():
            first = term.split(" ", 1)[0]
            self._max_words_by_first_token[first] = max(
                term.count(" ") + 1, self._max_words_by_first_token.get(first, 0)
            )
            if inflected_terms:
                self._index_inflection(term)

    def _index_inflection(self, term: str) -> None:
        words = term.split()
        key = tuple(_inflection_key(word) for word in words
                    if not self._flexible_phrases or word not in _CONNECTORS)
        if len(key) < 2 or not all(word.isalpha() for word in key):
            return
        # Any collision across concepts disables this relaxed match.
        ids = self.resolver.norm_pref_index.get(term, set()) | self.resolver.norm_alt_index.get(term, set())
        if key not in self._inflected or self._inflected[key] in ids:
            self._inflected[key] = next(iter(ids)) if len(ids) == 1 else None
        else:
            self._inflected[key] = None
        self._inflected_width[key[0]] = max(self._inflected_width.get(key[0], 0), len(words))

    def _mentions(self, clause: str) -> Iterator[tuple[str, int, int, str | None]]:
        tokens = list(SKILL_TOKEN.finditer(clause))
        words = [token.group().casefold() for token in tokens]
        start = 0
        while start < len(words):
            first = _inflection_key(words[start]) if self._inflected else words[start]
            width = self._inflected_width.get(first, 0)
            max_words = max(self._max_words_by_first_token.get(words[start], 0),
                            width + int(bool(width and self._flexible_phrases)))
            last = min(len(words), start + max_words)
            found = start
            inflected_end, inflected_uri = start, None
            phrase = words[start]
            key = []
            for end in range(start, last):
                if end > start:
                    separator = clause[tokens[end - 1].end():tokens[end].start()]
                    extended = phrase + " " + words[end]
                    if not _PHRASE_SEPARATOR.fullmatch(separator) and (
                        separator != "/" or extended not in _SPECIFIC_SLASH_TERMS
                    ):
                        break
                    phrase = extended
                if phrase in self.resolver.norm_pref_index or phrase in self.resolver.norm_alt_index:
                    found = end + 1
                if width and (not self._flexible_phrases or words[end] not in _CONNECTORS):
                    key.append(_inflection_key(words[end]))
                    if uri := self._inflected.get(tuple(key)):
                        inflected_end, inflected_uri = end + 1, uri
            # A longer relaxed match can extend a one-token match. Preserve
            # an exact multiword match when both candidates describe the span.
            selected_uri = None
            if found <= start + 1 and inflected_end > found:
                found, selected_uri = inflected_end, inflected_uri
            if found > start:
                yield " ".join(words[start:found]), tokens[start].start(), tokens[found - 1].end(), selected_uri
            start = max(start + 1, found)

    @staticmethod
    def _supports_mention(
        clause: str, term: str, start: int, end: int, in_skill_list: bool, negative_start: int | None,
    ) -> bool:
        if negative_start is not None and negative_start <= start:
            return False
        if _NEGATIVE_SUFFIX.match(clause, end):
            return False
        if term == "java" and (
            _JAVA_LOCATION_PREFIX.search(clause, max(0, start - 64), start)
            or _JAVA_LOCATION_SUFFIX.match(clause, end)
        ):
            return False
        if term == "spark":
            # ESCO's SPARK is the Java web microframework, distinct from Apache Spark.
            return bool(_SPARK_FRAMEWORK_CONTEXT.match(clause, end))
        if term in _CONTEXTUAL_WORDS:
            return in_skill_list
        if term in _AMBIGUOUS_ACRONYMS:
            return in_skill_list and clause[start:end].isupper()
        if len(term) <= 2 and term.isalpha():
            return clause[start:end].isupper() and (
                bool(_SHORT_LANGUAGE_CONTEXT.match(clause, end))
                or (in_skill_list and bool(_LIST_PREFIX.search(clause, max(0, start - 64), start)))
            )
        return True

    def extract(self, text: str) -> list[ResolutionResult]:
        """Returns first supported mentions in document order."""
        text = fold_unicode(validate_extraction_text(text, self.max_text_length))
        results: dict[str, ResolutionResult] = {}
        in_skill_list = False
        boundary = _CLAIM_BOUNDARY if self.learner_claims else _CLAUSE_BOUNDARY
        for line in _CONTACT.sub(" ", text).splitlines():
            if not line.strip():
                in_skill_list = False

            for clause in boundary.split(line):
                heading = _SKILL_HEADING.match(clause)
                if heading:
                    in_skill_list = True
                    clause = clause[heading.end():]
                elif _OTHER_HEADING.match(clause):
                    in_skill_list = False
                # A parenthetical qualifier applies to its own mention, not to
                # later members of the same list. Preserve character positions.
                polarity_text = _PARENTHESES.sub(lambda match: " " * len(match[0]), clause)
                negative = _NEGATIVE_CUE.search(polarity_text)
                negative_start = negative.start() if negative else None
                if self.learner_claims and (unsupported := _UNSUPPORTED_CLAIM.search(polarity_text)):
                    negative_start = min(negative_start, unsupported.start()) if negative else unsupported.start()
                for term, start, end, inflected_uri in self._mentions(clause):
                    if not self._supports_mention(clause, term, start, end, in_skill_list, negative_start):
                        continue
                    if term in _COMMON_TECH_WORDS and term in self.resolver.computing_terms:
                        if not in_skill_list and not clause[start:end][0].isupper():
                            continue
                    result = (ResolutionResult(clause[start:end], "INFLECTED_MENTION", inflected_uri,
                                               self.resolver.skills[inflected_uri]["preferredLabel"], 0.0)
                              if inflected_uri else self.resolver.resolve(clause[start:end], allow_fuzzy=False))
                    if result.skill_uri:
                        results.setdefault(result.skill_uri, result)
        return list(results.values())
