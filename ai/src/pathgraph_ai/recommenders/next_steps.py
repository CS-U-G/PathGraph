"""Deterministic ranking of curriculum skills eligible at the learner's current level."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, replace
from functools import lru_cache

import networkx as nx

from pathgraph_ai.api.schemas import NextStudyStep, PathSkillRecommendation, SkillResource
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.recommenders.gap_analyser import LearnerCompetency
from pathgraph_ai.recommenders.hybrid_rank import bm25_scores, load_career_similarity, reciprocal_rank_scores
from pathgraph_ai.domain.computing import RELEASE_CAREERS
from pathgraph_ai.recommenders.resource_catalog import resources_for
from pathgraph_ai.settings import settings


@dataclass(frozen=True)
class RankingSignals:
    """Fixed coefficients. The offline evaluator can zero each for ablation."""

    text: float = 0.60
    specificity: float = 0.20
    gap: float = 0.15
    unlock: float = 0.05
    progression: float = 0.15
    diversity: float = 0.10


# Selected on the development partition, where the raw gap favoured unassessed skills
# over the smaller gaps of learners already making progress.
PROGRESSION_SIGNALS = RankingSignals(gap=0.0)
HYBRID_POLICIES = frozenset({"hybrid-rrf-v1", "hybrid-lexical-only", "hybrid-semantic-only", "hybrid-without-readiness"})
ADAPTIVE_POLICIES = frozenset({"coverage-adaptive-v3", "continuity-adaptive-v3"})
STUDY_POLICIES = frozenset({"curriculum-ready-v2", "competency-v2", "prerequisite-v2"}) | ADAPTIVE_POLICIES
CONFIRMATION_SOURCES = frozenset({"assumed_known_confirm", "cv", "cv_mention"})


@dataclass(frozen=True)
class StudyRankingWeights:
    """Heuristic weights for Study Now. Setting a weight to zero supports ablation."""

    career: float = 0.40
    foundation: float = 0.10
    gap: float = 0.10
    learner: float = 0.10
    readiness: float = 0.10
    downstream: float = 0.25
    continuity: float = 0.22


_REUSE = {"occupation-specific": 1.0, "sector-specific": 0.8, "cross-sector": 0.5, "transversal": 0.0}
_FILLER = frozenset(
    "about also based being can develop development ensure includes into manage more provide "
    "related should skills such support than that their them these they this those through used "
    "using use various what when which where will with work".split()
)


@lru_cache(maxsize=4096)
def _terms(text: str) -> frozenset[str]:
    # Normalise simple English inflections in the ESCO English release.
    return frozenset(
        re.sub(r"(?:ing|ers?|s)$", "", token) if len(token) > 5 else token.rstrip("s")
        for token in re.findall(r"[a-z]{4,}", text.casefold())
    )


@lru_cache(maxsize=8192)
def content_terms(text: str) -> frozenset[str]:
    """Keep short technical terms such as SQL, CSS and API."""
    return frozenset(
        term for term in (
            re.sub(r"(?:ing|ers?|s)$", "", token) if len(token) > 5 else token
            for token in re.findall(r"[a-z][a-z0-9]+", text.casefold())
            if token not in _FILLER
        ) if len(term) > 2
    )


def _partial_mastery(evidence: LearnerCompetency | None) -> float:
    if evidence is None or evidence.proficiency is None:
        return 0.0
    return 4 * evidence.proficiency * (1 - evidence.proficiency) * evidence.evidence_confidence


def _career_fit(
    graph: CompetencyGraph, step: PathSkillRecommendation, profile: dict[str, int],
    profile_scale: int, role_terms: frozenset[str],
) -> tuple[float, str]:
    rank = profile.get(step.skill_id)
    if rank is not None:
        return 1.0 - 0.25 * (rank - 1) / profile_scale, "it is in the selected career's computing profile"

    skill = graph.skills[step.skill_id]
    label = content_terms(step.label)
    description = content_terms(skill.get("description") or "")
    overlap = 0.75 * len(label & role_terms) / max(1, len(label))
    overlap += 0.25 * len(description & role_terms) / max(1, len(description))
    specificity = _REUSE.get(skill.get("reuseLevel"), 0.5)
    score = 0.50 * step.relevance + 0.35 * overlap + 0.15 * specificity
    reason = "its competency description matches the selected career" if overlap else "it contributes to the selected career's curriculum"
    return score, reason


def _rank_study_options(
    graph: CompetencyGraph,
    occupation: str,
    ready: list[PathSkillRecommendation],
    prerequisites: dict[str, set[str]],
    blocked_by: dict[str, list[str]],
    essential: set[str],
    learner: dict[str, LearnerCompetency],
    weights: StudyRankingWeights,
    profile: dict[str, int],
    track: str,
    confirmed: set[str],
    policy: str,
    score_trace: dict[str, dict[str, float]] | None = None,
) -> tuple[list[PathSkillRecommendation], dict[str, str]]:
    role = graph.occupations[occupation]
    role_terms = content_terms(f"{role.get('preferredLabel', '')} {role.get('description') or ''}")
    profile_scale = max(profile.values(), default=1)
    # Count confirmed core evidence only. CV mentions and unrelated skills cannot
    # change the weighting or make an otherwise blocked candidate actionable.
    coverage = 0.0
    use_continuity = policy == "continuity-adaptive-v3"
    if policy in ADAPTIVE_POLICIES and profile:
        earned = sum(learner[uri].evidence_confidence for uri in sorted(confirmed & profile.keys()))
        coverage = min(1.0, 2 * earned / len(profile))
    prior_skills = {
        uri: content_terms(graph.skills[uri]["preferredLabel"]) for uri in sorted(confirmed & profile.keys())
    } if use_continuity and coverage else {}
    pending_preparation: dict[str, set[str]] = {}
    completed_preparation: dict[str, set[str]] = {}
    for earlier, later in graph.curriculum_order.get(track, ()):
        if earlier in confirmed and use_continuity:
            completed_preparation.setdefault(later, set()).add(earlier)
        elif earlier not in confirmed and earlier in prerequisites:
            pending_preparation.setdefault(later, set()).add(earlier)
    dependencies = nx.DiGraph()
    dependencies.add_nodes_from(prerequisites)
    if weights.downstream:
        dependencies.add_edges_from((uri, target) for target, missing in blocked_by.items() for uri in missing)

    scores = {}
    reasons = {}
    for step in ready:
        uri = step.skill_id
        career, career_reason = _career_fit(graph, step, profile, profile_scale, role_terms)
        evidence = learner.get(uri)
        assessed = evidence is not None and evidence.proficiency is not None
        # Unknown skills can still rank on curriculum relevance and dependency value.
        gap = step.gap * evidence.evidence_confidence if assessed else 0.0
        affected = nx.single_source_shortest_path_length(dependencies, uri)
        downstream = sorted((distance, target) for target, distance in affected.items() if distance and target in essential)
        # Credit shared blockers fractionally and discount dependencies farther into the roadmap.
        leverage = sum(0.65 ** (distance - 1) / len(blocked_by[target]) for distance, target in downstream)
        dependents = ", ".join(graph.skills[target]["preferredLabel"] for _, target in downstream[:2])
        required = sorted(graph.skills[required]["preferredLabel"] for required in prerequisites[uri])
        pending = len(pending_preparation.get(uri, ()))
        readiness = len(required) / (1 + len(required)) - pending / (1 + pending)
        continuity, continuity_reason = 0.0, ""
        if use_continuity and coverage:
            preparation = prerequisites[uri] | completed_preparation.get(uri, set())
            if preparation:
                supporting = min(preparation, key=lambda item: (item not in prerequisites[uri], item))
                continuity = 1.0 if supporting in prerequisites[uri] else 0.75
                continuity_reason = f"it builds on your confirmed {graph.skills[supporting]['preferredLabel']}"
            elif uri in profile and prior_skills:
                terms = content_terms(step.label)
                # Related labels affect ordering only. Shared words cannot imply
                # equivalent knowledge or stand in for prerequisite evidence.
                strongest = max(prior_skills, key=lambda item: len(terms & prior_skills[item]) /
                                max(1, len(terms | prior_skills[item])))
                continuity = 0.5 * len(terms & prior_skills[strongest]) / max(1, len(terms | prior_skills[strongest]))
                continuity_reason = f"its focus overlaps with your confirmed {graph.skills[strongest]['preferredLabel']}"
        contributions = (
            (weights.career * career, career_reason),
            (weights.foundation * (1 - coverage) * (step.root_foundation or step.level == "foundation"),
             "it is a foundation in this career roadmap"),
            (weights.gap * gap, "it addresses a proficiency gap in your supplied evidence"),
            (weights.learner * _partial_mastery(evidence), "it builds on your existing proficiency in this competency"),
            (weights.readiness * readiness,
             f"your evidence meets its prerequisite threshold for {', '.join(required[:2])}"),
            (weights.downstream * (1 - coverage) * leverage / (1 + leverage),
             f"it is on the hard-prerequisite path to {len(downstream)} essential competencies ({dependents}{', …' if len(downstream) > 2 else ''})"),
            (weights.continuity * coverage * continuity, continuity_reason),
        )
        scores[uri] = sum(value for value, _ in contributions)
        if score_trace is not None:
            keys = ("career", "foundation", "gap", "learner", "readiness", "downstream", "continuity")
            score_trace[uri] = {"total": scores[uri], **dict(zip(keys, (value for value, _ in contributions), strict=True))}
        selected = sorted(contributions, key=lambda item: -item[0])
        reasons[uri] = " and ".join(reason for value, reason in selected[:2] if value > 0)

    return sorted(ready, key=lambda step: (step.skill_id not in essential, -round(scores[step.skill_id], 8),
                                          step.priority, step.skill_id)), reasons


def _rank_hybrid(
    graph: CompetencyGraph,
    occupation: str,
    ready: list[PathSkillRecommendation],
    blocked_by: dict[str, list[str]],
    essential: set[str],
    learner: dict[str, LearnerCompetency],
    policy: str,
) -> tuple[list[PathSkillRecommendation], dict[str, str]]:
    role = graph.occupations[occupation]
    downstream: dict[str, float] = {}
    for dependent, missing in blocked_by.items():
        if dependent in essential:
            for uri in missing:
                downstream[uri] = downstream.get(uri, 0.0) + 1 / len(missing)

    semantic = (
        load_career_similarity(settings.skills_embeddings_path, settings.occupations_embeddings_path)
        if policy != "hybrid-lexical-only" else None
    )
    ranked = []
    reasons = {}
    for is_essential in (True, False):
        tier = [step for step in ready if (step.skill_id in essential) == is_essential]
        if not tier:
            continue
        ids = [step.skill_id for step in tier]
        lexical = bm25_scores(
            role.get("preferredLabel") or "", role.get("description") or "",
            {step.skill_id: (step.label, graph.skills[step.skill_id].get("description") or "") for step in tier},
        ) if policy != "hybrid-semantic-only" else {}
        dense = semantic.scores(occupation, ids) if semantic and occupation in semantic.occupations else {}
        progress = {
            uri: _partial_mastery(learner.get(uri)) + min(1.0, downstream.get(uri, 0.0))
            for uri in ids
        } if policy == "hybrid-rrf-v1" else {}
        sources = [
            ({uri: value for uri, value in lexical.items() if value > 0}, 1.0),
            (dense, 1.0),
            ({uri: value for uri, value in progress.items() if value > 0}, 0.25),
        ]
        scores = reciprocal_rank_scores(sources)
        for uri in scores:
            reasons[uri] = "its combined role relevance and readiness ranking is high"
        ranked.extend(sorted(tier, key=lambda step: (-scores.get(step.skill_id, 0.0), step.priority, step.skill_id)))
    return ranked, reasons


def _rank_progression(
    graph: CompetencyGraph,
    occupation: str,
    ready: list[PathSkillRecommendation],
    blocked_by: dict[str, list[str]],
    essential: set[str],
    learner: dict[str, LearnerCompetency],
    signals: RankingSignals,
    limit: int,
) -> tuple[list[PathSkillRecommendation], dict[str, str]]:
    role = graph.occupations[occupation]
    title = content_terms(role.get("preferredLabel") or "")
    context = content_terms(role.get("description") or "") | title
    downstream: dict[str, float] = {}
    for dependent, missing in blocked_by.items():
        if dependent in essential:
            for uri in missing:
                downstream[uri] = downstream.get(uri, 0.0) + 1 / len(missing)

    words = {}
    scores = {}
    reasons = {}
    for step in ready:
        uri = step.skill_id
        label = words[uri] = content_terms(step.label)
        details = content_terms(graph.skills[uri].get("description") or "")
        title_match = len(label & title) / math.sqrt(max(1, len(label) * len(title)))
        label_match = len(label & context) / max(1, len(label))
        description_match = len(details & context) / math.sqrt(max(1, len(details) * len(context)))
        career = 0.50 * title_match + 0.30 * label_match + 0.20 * description_match
        progress = _partial_mastery(learner.get(uri))
        advisory = graph.advisory_prerequisites
        preparation = max(
            (edge["confidence"] for _, dependent, edge in advisory.out_edges(uri, data=True)
             if dependent in essential),
            default=0.0,
        ) if uri in advisory else 0.0
        contributions = (
            (signals.text * career, "the skill matches the target occupation's ESCO description"),
            (signals.gap * step.gap, "it addresses an estimated proficiency gap"),
            (signals.progression * progress, "it builds on existing proficiency evidence"),
            (signals.unlock * (min(1.0, downstream.get(uri, 0.0)) + 0.5 * preparation),
             "it prepares you for other skills in the curriculum"),
        )
        scores[uri] = sum(weight for weight, _ in contributions)
        strongest, reason = max(contributions, key=lambda part: part[0])
        if strongest > 0:
            reasons[uri] = reason

    selected: list[PathSkillRecommendation] = []

    def priority(step: PathSkillRecommendation) -> tuple[bool, float, str]:
        uri = step.skill_id
        terms = words[uri]
        redundancy = max(
            (len(terms & words[item.skill_id]) / max(1, len(terms | words[item.skill_id]))
             for item in selected),
            default=0.0,
        )
        return uri not in essential, -round(scores[uri] - signals.diversity * redundancy, 8), uri

    while ready and len(selected) < limit:
        best = min(ready, key=priority)
        ready.remove(best)
        selected.append(best)
    return selected, reasons


def eligible_study_options(
    path: list[PathSkillRecommendation], blocked_by: dict[str, list[str]],
    learner: dict[str, LearnerCompetency], policy: str, *, pending_confirmation: frozenset[str] = frozenset(),
) -> list[PathSkillRecommendation]:
    """Select the ready slice of the curriculum, keeping confirmation out of study tasks."""
    return [step for step in path if step.skill_id not in blocked_by and step.skill_id not in pending_confirmation and (
        policy not in STUDY_POLICIES or step.skill_id not in learner
        or learner[step.skill_id].evidence_source not in CONFIRMATION_SOURCES
    )]


def rank_next_steps(
    graph: CompetencyGraph,
    occupation: str,
    path: list[PathSkillRecommendation],
    prerequisites: dict[str, set[str]],
    blocked_by: dict[str, list[str]],
    essential: set[str],
    learner: dict[str, LearnerCompetency],
    policy: str,
    signals: RankingSignals,
    *,
    study_weights: StudyRankingWeights = StudyRankingWeights(),
    profile: dict[str, int] | None = None,
    track: str = "",
    confirmed: set[str] | None = None,
    pending_confirmation: frozenset[str] = frozenset(),
    limit: int = 5,
    score_trace: dict[str, dict[str, float]] | None = None,
) -> list[NextStudyStep]:
    ready = eligible_study_options(path, blocked_by, learner, policy, pending_confirmation=pending_confirmation)
    unlocks: dict[str, list[str]] = {}
    for dependent, missing in blocked_by.items():
        if len(missing) == 1:
            unlocks.setdefault(missing[0], []).append(dependent)

    reasons: dict[str, str] = {}
    if policy in {"competency-v2", "prerequisite-v2"} | ADAPTIVE_POLICIES:
        if policy == "competency-v2":
            study_weights = replace(study_weights, readiness=0.0, downstream=0.0)
        ready, reasons = _rank_study_options(graph, occupation, ready, prerequisites, blocked_by,
                                             essential, learner, study_weights, profile or {}, track, confirmed or set(),
                                             policy, score_trace)
    elif policy == "alphabetical-v1":
        ready.sort(key=lambda step: (step.skill_id not in essential, step.label.casefold(), step.skill_id))
    elif policy == "gap-only":
        ready.sort(key=lambda step: (step.skill_id not in essential, -step.gap, step.skill_id))
    elif policy == "progression-v1":
        ready, reasons = _rank_progression(graph, occupation, ready, blocked_by, essential, learner, signals, limit)
    elif policy in HYBRID_POLICIES:
        ready, reasons = _rank_hybrid(graph, occupation, ready, blocked_by, essential, learner, policy)
    elif policy in {"occupation-gap-v1", "occupation-text-gap-v1"}:
        if policy == "occupation-text-gap-v1":
            signals = replace(signals, specificity=0.0)
        role = graph.occupations[occupation]
        role_terms = _terms(f"{role.get('preferredLabel') or ''} {role.get('description') or ''}")
        title_terms = _terms(role.get("preferredLabel") or "")
        max_frequency = math.log1p(max(1, len(graph.occupations)))

        def priority(step: PathSkillRecommendation) -> tuple[bool, float, str]:
            uri = step.skill_id
            skill = graph.skills[uri]
            label_terms = _terms(step.label)
            description_terms = _terms(skill.get("description") or "")
            label_matches = label_terms & role_terms
            # Give the role title extra weight. Normalise each field by its term count.
            label_match = (len(label_matches) + len(label_terms & title_terms)) / (2 * max(1, len(label_terms)))
            description_match = len(description_terms & role_terms) / max(1, len(description_terms))
            text = 0.70 * label_match + 0.30 * description_match
            specificity = 0.0
            if signals.specificity:
                frequency = graph.requirement_graph.in_degree(uri) if uri in graph.requirement_graph else 0
                specificity = (1 - math.log1p(frequency) / max_frequency) * _REUSE.get(skill.get("reuseLevel"), 0.5)
            essential_unlocks = sum(related in essential for related in unlocks.get(uri, []))
            contributions = (
                (signals.text * text, "its ESCO skill and role descriptions overlap"),
                (signals.specificity * specificity, "it is less widely reused across computing occupations"),
                (signals.gap * step.gap, "it addresses a larger estimated proficiency gap"),
                (signals.unlock * min(essential_unlocks, 4) / 4, "it clears the remaining prerequisite for essential work"),
            )
            contribution, explanation = max(contributions, key=lambda part: part[0])
            if contribution > 0:
                reasons[uri] = explanation
            return uri not in essential, -round(sum(value for value, _ in contributions), 8), uri

        ready.sort(key=priority)
    elif policy not in {"serving-v1", "curriculum-ready-v2"}:
        raise ValueError(f"Unsupported next-step policy: {policy}")

    next_steps = []
    for step in ready[:limit]:
        uri = step.skill_id
        reason = step.reason
        if policy in STUDY_POLICIES and reasons.get(uri):
            reason += f" Prioritized for study now because {reasons[uri]}."
        elif uri in reasons:
            reason += f" Its strongest next-step ranking signal is that {reasons[uri]}."
        entry = next(iter(resources_for(uri, verified_only=occupation in RELEASE_CAREERS.values())), None)
        resource = None
        if entry is not None:
            title, url, publisher = entry
            resource = SkillResource(skill_uri=uri, title=title, url=url, publisher=publisher)
        competency = learner.get(uri)
        next_steps.append(NextStudyStep(
            skill_id=uri,
            label=step.label,
            curriculum_priority=step.priority,
            stage=step.stage,
            taxonomy=step.taxonomy,
            reason=reason,
            evidence_source=competency.evidence_source if competency is not None else None,
            prerequisite_edges_checked=len(prerequisites[uri]),
            unlocks_skill_ids=sorted(unlocks.get(uri, [])),
            resource=resource,
        ))
    return next_steps
