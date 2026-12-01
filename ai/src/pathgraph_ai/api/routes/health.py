"""Health check and service diagnostic endpoint."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, Request, status

from pathgraph_ai.domain.computing import RELEASE_CAREERS
from pathgraph_ai.settings import settings

router = APIRouter(tags=["Health"])


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Service Health Check",
    description="Returns service availability, version, and loaded ESCO taxonomy metrics.",
)
async def health_check(request: Request) -> dict[str, Any]:
    """Inspects service status and returns runtime graph metadata."""
    graph = getattr(request.app.state, "graph", None)
    occupations_count = sum(row.get("taxonomy") != "overlay" for row in graph.occupations.values()) if graph else 0
    skills_count = len(graph.skills) if graph is not None else 0

    return {
        "status": "healthy",
        "service": "PathGraph AI Recommendation Service",
        "version": "0.1.0",
        "esco_version": settings.esco_version,
        "graph_version": settings.graph_version,
        "occupations_count": occupations_count,
        "featured_careers": [
            {"id": uri, "label": label} for label, uri in RELEASE_CAREERS.items()
            if graph is not None and uri in graph.occupations
        ],
        "skills_count": skills_count,
        "strict_prerequisite_edges": graph.prerequisite_graph.number_of_edges() if graph is not None else 0,
        "advisory_prerequisite_edges": graph.advisory_prerequisites.number_of_edges() if graph is not None else 0,
        "includes_inferred_prerequisites": graph.include_inferred_prerequisites if graph is not None else None,
        "graph_input_sha256": graph.input_sha256 if graph is not None else {},
    }
