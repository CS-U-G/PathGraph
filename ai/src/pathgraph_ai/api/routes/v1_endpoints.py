"""Modular API v1 router exposing skill gap, learning path, and health endpoints."""

from __future__ import annotations

import logging

from fastapi import APIRouter, HTTPException, Request, status

from pathgraph_ai.adapters.skill_extractor import SkillExtractor
from pathgraph_ai.api.schemas import (
    HealthResponse,
    LearningPathRequest,
    LearningPathResponse,
    ResourceRecommendationRequest,
    ResourceRecommendationResponse,
    SkillExtractionRequest,
    SkillExtractionResponse,
    SkillItem,
    SkillGapRequest,
    SkillGapResponse,
    SkillMatchDetail,
    SkillResource,
)
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.domain.computing import FULL_STACK, RETIRED_CAREER_MESSAGE
from pathgraph_ai.recommenders.path_engine import RetiredTargetOccupationError
from pathgraph_ai.recommenders.resource_catalog import resources_for
from pathgraph_ai.recommenders.skill_gap import SkillGapAnalyzer

router = APIRouter(prefix="/api/v1", tags=["API v1"])
logger = logging.getLogger(__name__)


def _known_skills(graph: CompetencyGraph, uris: list[str]) -> set[str]:
    normalized = {graph.computing_aliases.get(uri.strip(), uri.strip()) for uri in uris}
    if any(uri not in graph.skills for uri in normalized):
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail="Every skill URI must be present in the ESCO knowledge graph.",
        )
    return normalized


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="API v1 Health Check",
)
async def v1_health_check(request: Request) -> HealthResponse:
    """Returns the operational health status and verifies ESCO dataset availability."""
    graph: CompetencyGraph | None = getattr(request.app.state, "graph", None)
    esco_available = graph is not None and len(graph.occupations) > 0 and len(graph.skills) > 0
    return HealthResponse(
        status="healthy",
        app_name="PathGraph AI Service",
        version="1.0.0",
        esco_data_available=esco_available,
    )


@router.post(
    "/skills/extract",
    response_model=SkillExtractionResponse,
    summary="Extract explicit ESCO skill mentions from text",
    tags=["Skills"],
)
def extract_skills(payload: SkillExtractionRequest, request: Request) -> SkillExtractionResponse:
    """Links explicit mentions in decoded text to canonical ESCO skills."""
    graph: CompetencyGraph = request.app.state.graph
    extractor: SkillExtractor = (
        request.app.state.cv_skill_extractor if payload.context == "cv" else request.app.state.skill_extractor
    )
    skills = []
    for result in extractor.extract(payload.text):
        if result.skill_uri is not None:
            skill = graph.skills[result.skill_uri]
            skills.append(SkillItem(
                uri=result.skill_uri,
                label=skill["preferredLabel"],
                skill_type=skill.get("skillType"),
            ))
    logger.info("skills_extracted", extra={"skill_count": len(skills)})
    return SkillExtractionResponse(extracted_skills=skills, total_extracted=len(skills))


@router.post(
    "/skills/gap-analysis",
    response_model=SkillGapResponse,
    summary="Analyze skill gap for target occupation",
    tags=["Skills"],
)
def analyze_skill_gap(
    payload: SkillGapRequest,
    request: Request,
) -> SkillGapResponse:
    """Compares canonical learner skills with the target's requirements."""
    graph: CompetencyGraph = request.app.state.graph
    occ_uri = payload.target_occupation_uri.strip()

    if occ_uri == FULL_STACK:
        raise RetiredTargetOccupationError(RETIRED_CAREER_MESSAGE)
    if occ_uri not in graph.occupations:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Target occupation '{occ_uri}' not found in ESCO knowledge graph.",
        )

    occ_info = graph.get_occupation(occ_uri) or {}
    occ_label = occ_info.get("preferredLabel", occ_uri)

    reqs = graph.get_occupation_requirements(occ_uri)
    required_skills = [
        {
            "skillUri": r.skill_uri,
            "skillLabel": (graph.get_skill(r.skill_uri) or {}).get("preferredLabel", r.skill_uri),
            "relationType": r.relation_type,
            "skillType": (graph.get_skill(r.skill_uri) or {}).get("skillType"),
        }
        for r in reqs
    ]

    analyzer = SkillGapAnalyzer()
    user_skill_set = _known_skills(graph, payload.user_skill_uris)

    report = analyzer.analyze_gap_exact(
        occupation_uri=occ_uri,
        occupation_label=occ_label,
        required_skills=required_skills,
        user_skill_uris=user_skill_set,
    )

    return SkillGapResponse(
        target_occupation_uri=report.occupation_uri,
        target_occupation_label=report.occupation_label,
        essential_match_percentage=round(report.essential_match_percentage, 2),
        overall_match_percentage=round(report.overall_match_percentage, 2),
        matched_essential_skills=[
            SkillMatchDetail(
                skill_uri=m.skill_uri,
                skill_label=m.skill_label,
                relation_type=m.relation_type,
                similarity_score=m.similarity_score,
            )
            for m in report.matched_essential
        ],
        missing_essential_skills=[
            SkillMatchDetail(
                skill_uri=m.skill_uri,
                skill_label=m.skill_label,
                relation_type=m.relation_type,
                similarity_score=0.0,
            )
            for m in report.missing_essential
        ],
        matched_optional_skills=[
            SkillMatchDetail(
                skill_uri=m.skill_uri,
                skill_label=m.skill_label,
                relation_type=m.relation_type,
                similarity_score=m.similarity_score,
            )
            for m in report.matched_optional
        ],
        missing_optional_skills=[
            SkillMatchDetail(
                skill_uri=m.skill_uri,
                skill_label=m.skill_label,
                relation_type=m.relation_type,
                similarity_score=0.0,
            )
            for m in report.missing_optional
        ],
    )


@router.post(
    "/learning-path/generate",
    response_model=LearningPathResponse,
    summary="Generate personalized learning path",
    tags=["Learning Path"],
)
def generate_learning_path(
    payload: LearningPathRequest,
    request: Request,
) -> LearningPathResponse:
    """Sequences missing skills into a pedagogical learning path using Kahn's topological sort."""
    graph: CompetencyGraph = request.app.state.graph
    occ_uri = payload.target_occupation_uri.strip()

    if occ_uri == FULL_STACK:
        raise RetiredTargetOccupationError(RETIRED_CAREER_MESSAGE)
    if occ_uri not in graph.occupations:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Target occupation '{occ_uri}' not found in ESCO knowledge graph.",
        )

    possessed = _known_skills(graph, payload.user_skill_uris)
    requested = _known_skills(graph, payload.missing_skill_uris) - possessed
    return request.app.state.path_engine.sequence_explicit(occ_uri, requested, possessed)


@router.post(
    "/resources/recommendations",
    response_model=ResourceRecommendationResponse,
    summary="Look up curated learning resources for path skills",
    tags=["Learning Path"],
)
def recommend_resources(
    payload: ResourceRecommendationRequest, request: Request
) -> ResourceRecommendationResponse:
    graph: CompetencyGraph = request.app.state.graph
    _known_skills(graph, payload.skill_uris)
    resources = []
    uncovered = []
    for uri in dict.fromkeys(graph.computing_aliases.get(raw.strip(), raw.strip()) for raw in payload.skill_uris):
        entries = resources_for(uri)
        if not entries:
            uncovered.append(uri)
        resources.extend(SkillResource(skill_uri=uri, title=title, url=url, publisher=publisher)
                         for title, url, publisher in entries)
    return ResourceRecommendationResponse(resources=resources, uncovered_skill_uris=uncovered)
