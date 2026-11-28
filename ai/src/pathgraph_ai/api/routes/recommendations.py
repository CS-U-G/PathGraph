"""Learning path recommendation route implementing POST /v1/recommendations."""

from __future__ import annotations

import logging

from fastapi import APIRouter, Request, status
from fastapi.exceptions import RequestValidationError

from pathgraph_ai.adapters.lexical_resolver import LexicalResolver
from pathgraph_ai.api.schemas import (
    ErrorResponse,
    LearnerProfile,
    LearnerSkill,
    RecommendationPlan,
    RecommendationRequest,
    RecommendationResponse,
    SkillSuggestion,
)
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.domain.computing import RELEASE_CAREERS
from pathgraph_ai.recommenders.path_engine import PathEngine
from pathgraph_ai.settings import settings

router = APIRouter(
    tags=["Recommendations"],
    responses={
        400: {"model": ErrorResponse},
        413: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
        500: {"model": ErrorResponse},
    },
)
logger = logging.getLogger(__name__)


@router.post(
    "/v1/recommendations",
    response_model=RecommendationResponse,
    status_code=status.HTTP_200_OK,
    summary="Generate personalized learning path recommendations",
    description=(
        "Analyzes a learner profile against a target canonical ESCO occupation, "
        "resolves free-text skill labels, evaluates prerequisite graph constraints, "
        "computes skill gaps, and returns a prioritized, multi-criteria-ranked learning path."
    ),
)
def generate_recommendations(
    payload: RecommendationRequest,
    request: Request,
) -> RecommendationResponse:
    """Serve the existing strict curriculum contract."""
    return generate_recommendation_plan(payload, request).curriculum


@router.post(
    "/v1/recommendation-plan",
    response_model=RecommendationPlan,
    summary="Get currently eligible study options and the full curriculum",
)
def generate_recommendation_plan(
    payload: RecommendationRequest, request: Request,
) -> RecommendationPlan:
    """Resolve learner claims and plan both views from the same evidence."""
    maximum = settings.max_skills_per_request
    if len(payload.learner.skills) > maximum:
        raise RequestValidationError([{
            "loc": ("body", "learner", "skills"),
            "msg": f"Submit at most {maximum} skill claims.",
            "type": "too_long",
        }])

    graph: CompetencyGraph = request.app.state.graph
    resolver: LexicalResolver = request.app.state.resolver
    path_engine: PathEngine = request.app.state.path_engine

    suggester = getattr(request.app.state, "skill_suggester", None)
    if payload.learner.target.occupation_id.strip() not in RELEASE_CAREERS.values():
        suggester = None
    suggestions = []
    unresolved_skills: list[str] = []
    seen_unresolved: set[str] = set()
    resolved_skills: list[LearnerSkill] = []

    for s in payload.learner.skills:
        skill_uri = s.skill_id.strip() if s.skill_id else None
        clean_label = s.label.strip() if s.label else ""

        # Case 1: skill_id is already a verified canonical ESCO URI
        if skill_uri and skill_uri in graph.skills:
            resolved_skills.append(
                LearnerSkill(
                    skill_id=skill_uri,
                    label=s.label,
                    proficiency=s.proficiency,
                    source=s.source,
                )
            )
            continue

        # Case 2: Resolve via LexicalResolver cascade
        res = resolver.resolve(
            query=clean_label, skill_id=skill_uri, allow_fuzzy=settings.allow_fuzzy_matching
        )
        if res.can_carry_proficiency and res.skill_uri in graph.skills:
            resolved_skills.append(
                LearnerSkill(
                    skill_id=res.skill_uri,
                    label=res.preferred_label or s.label,
                    proficiency=s.proficiency,
                    source=s.source,
                )
            )
            continue
        # Include unconfirmed numeric claims so clients can request an exact label or ID.
        unresolved = clean_label or skill_uri
        if unresolved and unresolved not in seen_unresolved:
            seen_unresolved.add(unresolved)
            unresolved_skills.append(unresolved)
            if suggester is not None and clean_label:
                candidate = suggester.suggest(clean_label, res)
                if candidate is not None:
                    suggestions.append(SkillSuggestion(
                        input_label=clean_label, skill_id=candidate.uri, label=candidate.label,
                        similarity=round(candidate.score, 4),
                    ))

    # Form resolved recommendation request for the path engine
    resolved_request = RecommendationRequest(
        learner=LearnerProfile(
            skills=resolved_skills,
            target=payload.learner.target,
        )
    )

    response = path_engine.recommend_plan(
        request=resolved_request,
        unresolved_skills=unresolved_skills,
    )
    response.curriculum.meta.skill_suggestions = suggestions
    logger.info(
        "recommendation_generated",
        extra={"submitted_skill_count": len(payload.learner.skills),
               "unresolved_skill_count": len(unresolved_skills),
               "step_count": len(response.curriculum.learning_path),
               "next_step_policy": response.policy,
               "eligible_returned": len(response.next_steps),
               "blocked_step_count": len(response.blocked_by),
               "prerequisite_edges_checked": response.prerequisite_edges_checked},
    )
    return response
