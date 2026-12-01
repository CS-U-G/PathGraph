"""FastAPI application factory, lifespan management, and global error handling."""

from __future__ import annotations

import logging
from uuid import uuid4
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from pathgraph_ai.adapters.lexical_resolver import LexicalResolver
from pathgraph_ai.adapters.skill_extractor import SkillExtractor
from pathgraph_ai.api.routes.health import router as health_router
from pathgraph_ai.api.routes.recommendations import router as recommendations_router
from pathgraph_ai.api.routes.v1_endpoints import router as v1_router
from pathgraph_ai.api.schemas import ErrorDetail, ErrorResponse
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.domain.computing import esco_extraction_view
from pathgraph_ai.embeddings.local_minilm import ExperimentalSkillLinker, load_local_minilm
from pathgraph_ai.recommenders.path_engine import (
    InvalidTargetOccupationError,
    PathEngine,
    PrerequisiteCycleError,
    RetiredTargetOccupationError,
    UnsupportedTargetTypeError,
)
from pathgraph_ai.api.request_limits import RequestLimits
from pathgraph_ai.settings import settings

logger = logging.getLogger("pathgraph_ai")


def _utc_now() -> datetime:
    """Returns current UTC timestamp for contract error responses."""
    return datetime.now(timezone.utc)


def _format_error_loc(loc: tuple[Any, ...]) -> str:
    """Formats Pydantic error location tuple into standard dot/index notation."""
    parts = [str(x) for x in loc if x != "body"]
    res: list[str] = []
    for p in parts:
        if p.isdigit():
            if res:
                res[-1] = f"{res[-1]}[{p}]"
            else:
                res.append(f"[{p}]")
        else:
            res.append(p)
    return ".".join(res)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
    """Manages service lifespan: loads knowledge graph and caches into memory at boot."""
    logger.info(
        "graph_loading",
        extra={"processed_data_dir": str(settings.processed_data_dir),
               "include_inferred_prerequisites": settings.include_inferred_prerequisites},
    )
    prereqs_path = settings.seeds_dir / "prerequisites.csv"

    # Load 4-layer competency graph
    graph = CompetencyGraph.from_processed_data(
        processed_dir=settings.processed_data_dir,
        prerequisites_csv_path=prereqs_path,
        include_inferred_prerequisites=settings.include_inferred_prerequisites,
        include_curriculum_prerequisites=settings.include_curriculum_prerequisites,
        computing_data_dir=settings.computing_data_dir,
    )
    if not graph.occupations or not graph.skills:
        raise ValueError("The processed ESCO dataset must contain occupations and skills.")

    # Initialize lexical resolver and path recommendation engine
    resolver = LexicalResolver(skills=graph.skills)
    resolver.overlay_identifiers = graph.computing_aliases
    path_engine = PathEngine.for_serving(graph)

    # Attach to application state for zero-cost per-request access
    app.state.graph = graph
    app.state.resolver = resolver
    encoder = load_local_minilm() if settings.local_minilm_enabled else None
    if settings.local_minilm_enabled and encoder is None:
        logger.warning("MiniLM artifacts or runtime unavailable. Skill suggestions are using lexical resolution.")
    app.state.skill_suggester = ExperimentalSkillLinker(resolver, encoder) if encoder is not None else None
    generic_resolver = LexicalResolver(esco_extraction_view(graph.skills))
    app.state.skill_extractor = SkillExtractor(generic_resolver, max_text_length=settings.max_cv_chars,
                                              inflected_terms=True)
    app.state.cv_skill_extractor = SkillExtractor(resolver, max_text_length=settings.max_cv_chars, learner_claims=True)
    app.state.path_engine = path_engine

    logger.info(
        "graph_ready",
        extra={"occupation_count": len(graph.occupations), "skill_count": len(graph.skills),
               "next_step_policy": path_engine.next_step_policy,
               "strict_edge_count": graph.prerequisite_graph.number_of_edges()},
    )
    yield
    logger.info("Shutting down PathGraph AI Service")


def create_app() -> FastAPI:
    """Builds and configures the FastAPI application instance conforming to OpenAPI contract."""
    app = FastAPI(
        title="PathGraph AI Recommendation Service",
        version="1.0.0",
        description=(
            "Foundational contract for the PathGraph AI Recommendation Service. "
            "Computes personalized, skill-gap-driven, and prerequisite-aware learning paths "
            "for learners targeting specific canonical ESCO occupations."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(RequestLimits, maximum=settings.max_request_bytes)
    # This API accepts anonymous requests and does not use browser credentials.
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # Exception Handler: Request Schema Validation Errors (HTTP 422)
    @app.exception_handler(RequestValidationError)
    async def validation_exception_handler(
        request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        details = [
            ErrorDetail(
                field=_format_error_loc(err.get("loc", ())),
                issue=err.get("msg", "Validation error"),
            )
            for err in exc.errors()
        ]
        err_payload = ErrorResponse(
            code="VALIDATION_ERROR",
            message="Validation failed for one or more request fields.",
            details=details,
            timestamp=_utc_now(),
        )
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=err_payload.model_dump(mode="json"),
        )

    # Exception Handler: Invalid Target Occupation (HTTP 400)
    @app.exception_handler(InvalidTargetOccupationError)
    async def invalid_target_handler(
        request: Request, exc: InvalidTargetOccupationError
    ) -> JSONResponse:
        correlation_id = getattr(request.state, "correlation_id", None) or uuid4().hex
        logger.warning("request_rejected id=%s", correlation_id, exc_info=exc)
        err_payload = ErrorResponse(
            code="INVALID_TARGET_OCCUPATION",
            message=str(exc) if isinstance(exc, RetiredTargetOccupationError) else "The target occupation is unavailable.",
            correlation_id=correlation_id,
            details=None,
            timestamp=_utc_now(),
        )
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=err_payload.model_dump(mode="json"),
        )

    # Exception Handler: Unsupported Target Type (HTTP 400)
    @app.exception_handler(UnsupportedTargetTypeError)
    async def unsupported_target_type_handler(
        request: Request, exc: UnsupportedTargetTypeError
    ) -> JSONResponse:
        correlation_id = getattr(request.state, "correlation_id", None) or uuid4().hex
        logger.warning("request_rejected id=%s", correlation_id, exc_info=exc)
        err_payload = ErrorResponse(
            code="UNSUPPORTED_TARGET_TYPE",
            message="The requested target type is unsupported.",
            correlation_id=correlation_id,
            details=None,
            timestamp=_utc_now(),
        )
        return JSONResponse(
            status_code=status.HTTP_400_BAD_REQUEST,
            content=err_payload.model_dump(mode="json"),
        )

    # Exception Handler: Prerequisite Cycle Failure (HTTP 500)
    @app.exception_handler(PrerequisiteCycleError)
    async def prerequisite_cycle_handler(
        request: Request, exc: PrerequisiteCycleError
    ) -> JSONResponse:
        correlation_id = getattr(request.state, "correlation_id", None) or uuid4().hex
        logger.warning("request_rejected id=%s", correlation_id, exc_info=exc)
        err_payload = ErrorResponse(
            code="PREREQUISITE_CYCLE_DETECTED",
            message="A prerequisite error prevented planning.",
            correlation_id=correlation_id,
            details=None,
            timestamp=_utc_now(),
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=err_payload.model_dump(mode="json"),
        )

    # Exception Handler: Generic Unexpected Internal Server Error (HTTP 500)
    @app.exception_handler(Exception)
    async def generic_exception_handler(
        request: Request, exc: Exception
    ) -> JSONResponse:
        correlation_id = getattr(request.state, "correlation_id", None) or uuid4().hex
        logger.error(
            "request_failed id=%s", correlation_id, exc_info=exc,
            extra={"route": request.scope.get("route").path if request.scope.get("route") else None,
                   "error_type": type(exc).__name__, "correlation_id": correlation_id},
        )
        err_payload = ErrorResponse(
            code="INTERNAL_SERVER_ERROR",
            correlation_id=correlation_id,
            message="An unexpected internal error occurred.",
            details=None,
            timestamp=_utc_now(),
        )
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=err_payload.model_dump(mode="json"),
        )

    # Mount API routers
    app.include_router(health_router)
    app.include_router(recommendations_router)
    app.include_router(v1_router)

    return app


app = create_app()
