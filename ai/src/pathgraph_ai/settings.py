"""Typed configuration settings for PathGraph AI Recommendation Service."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Resolve data from the source checkout when present. A non-editable wheel has no
# repository tree, so use the working directory as the conventional data root;
# deployments can set PATHGRAPH_AI_HOME or the individual directory settings.
PACKAGE_DIR = Path(__file__).resolve().parent
def _default_ai_dir() -> Path:
    configured = os.environ.get("PATHGRAPH_AI_HOME")
    if configured:
        return Path(configured).expanduser().resolve()
    for candidate in PACKAGE_DIR.parents:
        if (candidate / "pyproject.toml").is_file() and (candidate / "data").is_dir():
            return candidate
    working_dir = Path.cwd().resolve()
    if (working_dir / "pyproject.toml").is_file():
        return working_dir
    if (working_dir / "ai" / "pyproject.toml").is_file():
        return working_dir / "ai"
    return working_dir


AI_DIR = _default_ai_dir()
REPO_ROOT = AI_DIR.parent


class Settings(BaseSettings):
    """Application and pipeline settings loaded from environment or defaults."""

    model_config = SettingsConfigDict(
        env_prefix="PATHGRAPH_AI_",
        env_file=".env",
        extra="ignore",
    )

    # Environment & Service
    environment: Literal["development", "staging", "production", "test"] = "development"
    host: str = "0.0.0.0"
    port: int = 8000
    log_level: str = "INFO"
    request_timeout_seconds: float = 5.0
    max_request_bytes: int = Field(default=2_097_152, ge=1)
    max_skills_per_request: int = 50
    max_cv_chars: int = Field(default=100_000, ge=1, le=100_000)

    # Data & Artifact Paths
    raw_data_dir: Path = AI_DIR / "data" / "raw" / "esco_v1.2.1_en_csv"
    interim_data_dir: Path = AI_DIR / "data" / "interim"
    processed_data_dir: Path = AI_DIR / "data" / "processed"
    artifacts_dir: Path = AI_DIR / "artifacts"
    seeds_dir: Path = REPO_ROOT / "knowledge" / "seeds"
    computing_data_dir: Path = REPO_ROOT / "knowledge" / "computing"
    resources_dir: Path = REPO_ROOT / "knowledge" / "resources"
    skills_embeddings_path: Path = AI_DIR / "data" / "processed" / "skills_embeddings.npz"
    occupations_embeddings_path: Path = AI_DIR / "data" / "processed" / "occupations_embeddings.npz"

    # Taxonomy & Rule Versions
    esco_version: str = "v1.2.1"
    filter_rule_version: str = "1.0.0"
    graph_version: str = "1.2.0"
    include_curriculum_prerequisites: bool = True
    include_inferred_prerequisites: bool = False
    edge_min_tier: Literal["T0", "T1"] = "T1"
    next_step_policy: Literal[
        "serving-v1", "curriculum-ready-v2", "competency-v2", "prerequisite-v2", "occupation-gap-v1", "occupation-text-gap-v1",
        "progression-v1", "hybrid-rrf-v1",
    ] = "prerequisite-v2"

    # Gap Analyser & Competency Target Thresholds (Configurable Project Conventions)
    # Target proficiencies on the contract's [0.0, 1.0] scale:
    essential_target_proficiency: float = Field(
        default=0.75,
        ge=0.0,
        le=1.0,
        description="Target proficiency requirement for essential skills (0.75 corresponds to level 3 of 4).",
    )
    optional_target_proficiency: float = Field(
        default=0.50,
        ge=0.0,
        le=1.0,
        description="Target proficiency requirement for optional skills (0.50 corresponds to level 2 of 4).",
    )

    # Requirement Weights (r)
    essential_requirement_weight: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Requirement weight multiplier r for essential skills.",
    )
    optional_requirement_weight: float = Field(
        default=0.4,
        ge=0.0,
        le=1.0,
        description="Requirement weight multiplier r for optional skills.",
    )

    # Curriculum Budgeting Settings
    max_optional_skills: int = Field(
        default=3,
        ge=0,
        description="Maximum optional specialization skills to budget into recommended learning path.",
    )
    essential_first: bool = Field(
        default=True,
        description="Whether to schedule all essential competencies and their prerequisites before optional competencies.",
    )

    # Evidence Confidence (q) by source
    provisional_proficiency: float = Field(default=0.60, ge=0.0, le=1.0)
    cv_gap_discount: float = Field(default=0.15, ge=0.0, le=0.25)

    assumed_evidence_confidence: float = Field(
        default=0.3,
        ge=0.0,
        le=1.0,
        description="Evidence weight used when learner proficiency is unknown.",
    )
    self_reported_evidence_confidence: float = Field(
        default=0.5,
        ge=0.0,
        le=1.0,
        description="Evidence confidence q for self-reported proficiencies without external verification.",
    )
    project_evidence_confidence: float = Field(
        default=0.8,
        ge=0.0,
        le=1.0,
        description="Evidence confidence q for project-backed competencies.",
    )
    assessed_evidence_confidence: float = Field(
        default=1.0,
        ge=0.0,
        le=1.0,
        description="Evidence confidence q for verified assessment test scores.",
    )

    # Embedding & Resolver Settings
    allow_fuzzy_matching: bool = True
    use_embeddings: bool = Field(
        default=False,
        description="Reserved for experimental embedding retrieval. Serving resolves skills lexically.",
    )
    embeddings_lazy: bool = Field(
        default=True,
        description="Lazily load embedding model on first retrieval request rather than at boot.",
    )
    model_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    local_minilm_enabled: bool = False
    local_model_revision: str = "1110a243fdf4706b3f48f1d95db1a4f5529b4d41"
    model_revision: str = "e4ce9877abf3ed59ced85d2278e763d47d74e44a"
    embedding_dim: int = 384
    max_seq_length: int = 64
    inference_threads: int = 2
    embedding_accept_threshold: float = 0.82
    embedding_ambiguity_threshold: float = 0.65


settings = Settings()
