"""Read-only adapters for the local PathGraph extraction and recommendation stack."""

from __future__ import annotations

import logging
from collections.abc import Iterator, Sequence
from contextlib import contextmanager
from dataclasses import asdict, dataclass
from functools import lru_cache
from pathlib import Path
from threading import Lock
from time import perf_counter
from typing import Any

import networkx as nx

from pathgraph_ai.adapters.lexical_resolver import LexicalResolver, ResolutionResult, normalize_text
from pathgraph_ai.adapters.skill_extractor import SkillExtractor
from pathgraph_ai.api.schemas import LearnerProfile, LearnerSkill, RecommendationRequest, RecommendationTarget
from pathgraph_ai.benchmarks.metrics import essential_curriculum_coverage
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.domain.computing import FULL_STACK, RELEASE_CAREERS, RETIRED_CAREER_MESSAGE
from pathgraph_ai.domain.prerequisites import PrerequisiteValidationError
from pathgraph_ai.recommenders.candidate_generator import CandidatePathwayGenerator
from pathgraph_ai.recommenders.gap_analyser import GapAnalyser, LearnerCompetency, SkillGap
from pathgraph_ai.recommenders.pareto import ParetoCandidate, ParetoOptimizer
from pathgraph_ai.recommenders.path_engine import OrderingStrategy, PathEngine, PrerequisiteCycleError
from pathgraph_ai.recommenders.scorer import MultiObjectivePathScorer
from pathgraph_ai.recommenders.skill_gap import SkillGapAnalyzer
from pathgraph_ai.settings import settings

try:
    from pathgraph_ai.recommenders.resource_catalog import resources_for as _resources_for
except ImportError:
    _resources_for = None

logger = logging.getLogger(__name__)
_RUNTIME_LOCK = Lock()
_REQUIRED_FILES = ("occupations.json", "skills.json", "occupation_skill_edges.json")
_MAX_CLAIMS = 200
_MAX_LABEL_LENGTH = 512


class LabError(Exception):
    """A diagnostic safe to display without including user input."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


@dataclass(frozen=True)
class Runtime:
    graph: CompetencyGraph
    resolver: LexicalResolver
    extractor: SkillExtractor
    prerequisites_path: Path
    include_inferred: bool


@lru_cache(maxsize=2)
def _build_runtime(
    processed: Path, prerequisites: Path, include_inferred: bool, max_cv_chars: int,
    include_curriculum: bool,
) -> Runtime:
    missing = [name for name in _REQUIRED_FILES if not (processed / name).is_file()]
    if missing:
        raise LabError(
            "DATASET_MISSING",
            f"Missing {', '.join(missing)} in {processed}. Build the ESCO dataset or configure PATHGRAPH_AI_PROCESSED_DATA_DIR.",
        )
    if not prerequisites.is_file():
        raise LabError("PREREQUISITES_MISSING", f"Missing prerequisite seed file at {prerequisites}.")
    try:
        graph = CompetencyGraph.from_processed_data(
            processed_dir=processed,
            prerequisites_csv_path=prerequisites,
            include_inferred_prerequisites=include_inferred,
            include_curriculum_prerequisites=include_curriculum,
            computing_data_dir=settings.computing_data_dir,
        )
        resolver = LexicalResolver(graph.skills)
        resolver.overlay_identifiers = graph.computing_aliases
    except PrerequisiteValidationError as exc:
        raise LabError("INVALID_PREREQUISITES", str(exc)) from exc
    except (OSError, ValueError, KeyError, TypeError) as exc:
        raise LabError("DATASET_INVALID", f"Could not load the processed ESCO dataset from {processed}.") from exc
    if not graph.occupations or not graph.skills:
        raise LabError("DATASET_INVALID", f"The processed ESCO dataset at {processed} has no occupations or skills.")
    return Runtime(graph, resolver, SkillExtractor(resolver, max_cv_chars, learner_claims=True), prerequisites, include_inferred)


def load_runtime(include_inferred: bool | None = None) -> Runtime:
    """Cache the read-only graph and matching indexes across sessions."""
    inferred = settings.include_inferred_prerequisites if include_inferred is None else include_inferred
    with _RUNTIME_LOCK:
        return _build_runtime(
            settings.processed_data_dir, settings.seeds_dir / "prerequisites.csv", inferred, settings.max_cv_chars,
            settings.include_curriculum_prerequisites,
        )


def occupation_choices(include_inferred: bool | None = None, *, featured: bool = False) -> list[tuple[str, str]]:
    graph = load_runtime(include_inferred).graph
    if featured:
        return [(label, uri) for label, uri in RELEASE_CAREERS.items() if uri in graph.occupations]
    return sorted(
        ((occupation.get("preferredLabel") or uri, uri) for uri, occupation in graph.occupations.items()
         if uri != FULL_STACK),
        key=lambda option: (option[0].casefold(), option[1]),
    )


class _Trace:
    def __init__(self) -> None:
        self.stages: list[dict[str, Any]] = []
        self.failed_stage: str | None = None

    @contextmanager
    def stage(self, name: str) -> Iterator[None]:
        row: dict[str, Any] = {"name": name, "status": "complete"}
        self.stages.append(row)
        start = perf_counter()
        try:
            yield
        except Exception as exc:
            row["status"] = "failed"
            row["error_type"] = exc.code if isinstance(exc, LabError) else type(exc).__name__
            self.failed_stage = self.failed_stage or name
            logger.warning("Lab stage %s failed (%s)", name, row["error_type"])
            raise
        finally:
            row["elapsed_ms"] = round((perf_counter() - start) * 1000, 3)

    def skipped(self, name: str, reason: str) -> None:
        self.stages.append({"name": name, "status": "skipped", "elapsed_ms": None, "reason": reason})

    def error(self, exc: Exception) -> dict[str, Any]:
        if isinstance(exc, LabError):
            return {"code": exc.code, "message": str(exc), "stage": self.failed_stage}
        if isinstance(exc, (PrerequisiteCycleError, PrerequisiteValidationError)):
            message = "PathGraph rejected the prerequisite graph. Inspect the configured prerequisite data."
            return {"code": "INVALID_PREREQUISITES", "message": message, "stage": self.failed_stage}
        return {
            "code": "PIPELINE_ERROR",
            "message": f"PathGraph could not complete {self.failed_stage or 'the run'} ({type(exc).__name__}).",
            "stage": self.failed_stage,
        }


def _empty_extraction() -> dict[str, Any]:
    return {"manual": [], "cv": [], "summary": {}}


def _manual_skills(text: str) -> Iterator[LearnerSkill]:
    if not isinstance(text, str) or len(text) > _MAX_CLAIMS * (_MAX_LABEL_LENGTH + 10):
        raise LabError("INVALID_COMPETENCIES", "Competency input is too long.")
    claims = 0
    for line_number, line in enumerate(text.splitlines(), start=1):
        if not line.strip():
            continue
        claims += 1
        if claims > _MAX_CLAIMS:
            raise LabError("INVALID_COMPETENCIES", f"Enter at most {_MAX_CLAIMS} competencies.")
        label, sep, proficiency = line.partition("|")
        label = label.strip()
        if not label or len(label) > _MAX_LABEL_LENGTH:
            raise LabError("INVALID_COMPETENCIES", f"Line {line_number} needs a competency label of 1–{_MAX_LABEL_LENGTH} characters.")
        try:
            yield LearnerSkill(label=label, proficiency=float(proficiency) if sep else None)
        except ValueError as exc:
            raise LabError("INVALID_COMPETENCIES", f"Line {line_number} needs a proficiency from 0 to 1 after |.") from exc


def _resolution_row(result: ResolutionResult, proficiency: float | None) -> dict[str, Any]:
    return {
        **asdict(result),
        "normalized": normalize_text(result.query),
        "proficiency": proficiency,
        "fuzzy_similarity": result.confidence if result.status == "FUZZY_MATCH" else None,
    }


def _extract(
    runtime: Runtime, trace: _Trace, result: dict[str, Any], competencies: str,
    cv_bytes: bytes | None, allow_fuzzy: bool, remembered_cv_skill_ids: Sequence[str] = (),
) -> tuple[list[LearnerSkill], list[str], dict[str, str]]:
    resolved: list[LearnerSkill] = []
    unresolved: list[str] = []
    sources: dict[str, str] = {}
    with trace.stage("Resolve manual competencies"):
        for claim in _manual_skills(competencies):
            match = runtime.resolver.resolve(claim.label, allow_fuzzy=allow_fuzzy)
            proficiency = claim.proficiency if match.can_carry_proficiency else None
            confirmation_required = (
                match.skill_uri is not None and (claim.proficiency is None or not match.can_carry_proficiency)
            )
            result["manual"].append({
                **_resolution_row(match, proficiency),
                "confirmation_required": confirmation_required,
            })
            if match.can_carry_proficiency:
                sources[match.skill_uri] = "manual"
                resolved.append(LearnerSkill(
                    skill_id=match.skill_uri, label=match.preferred_label or claim.label, proficiency=proficiency,
                    source="declared",
                ))
            if not match.can_carry_proficiency:
                unresolved.append(claim.label)

    matched_cv_ids: dict[str, None] = {}
    if cv_bytes is None:
        trace.skipped("Extract CV mentions", "No new CV supplied.")
        matched_cv_ids = dict.fromkeys(uri for uri in remembered_cv_skill_ids if uri in runtime.graph.skills)
    else:
        with trace.stage("Extract CV mentions"):
            if not isinstance(cv_bytes, bytes) or len(cv_bytes) > 4 * settings.max_cv_chars + 3:
                raise LabError("INVALID_CV", f"Upload a UTF-8 text file with at most {settings.max_cv_chars} characters.")
            try:
                matches = runtime.extractor.extract(cv_bytes.decode("utf-8-sig"))
            except UnicodeDecodeError as exc:
                raise LabError("INVALID_CV", "The CV must be a UTF-8 .txt file.") from exc
            except ValueError as exc:
                raise LabError("INVALID_CV", str(exc)) from exc
            for match in matches:
                uri = match.skill_uri
                if uri is None:
                    continue
                matched_cv_ids[uri] = None
                result["cv"].append(_resolution_row(match, None))

    for uri in matched_cv_ids:
        if uri not in sources:
            sources[uri] = "cv"
            resolved.append(LearnerSkill(skill_id=uri, label=runtime.graph.skills[uri]["preferredLabel"], source="cv_mention"))

    result["cv_skill_ids"] = list(matched_cv_ids)
    manual_matches = sum(row["skill_uri"] is not None for row in result["manual"])
    result["summary"] = {
        "manual_matches": manual_matches,
        "manual_unmatched": len(result["manual"]) - manual_matches,
        "cv_matches": len(result["cv"]),
        "cv_supplied": cv_bytes is not None,
        "unique_resolved": len(sources),
    }
    return resolved, unresolved, sources


def _matching_configuration(runtime: Runtime, allow_fuzzy: bool) -> dict[str, Any]:
    return {
        "resolver": "LexicalResolver",
        "extractor": "SkillExtractor (exact ESCO mentions in English text)",
        "esco_version": settings.esco_version,
        "graph_version": settings.graph_version,
        "graph_input_sha256": runtime.graph.input_sha256,
        "manual_fuzzy_matching": allow_fuzzy,
        "fuzzy_threshold_percent": runtime.resolver.fuzzy_threshold,
        "fuzzy_ambiguity_margin_points": runtime.resolver.ambiguity_margin,
        "include_inferred_prerequisites": runtime.include_inferred,
        "prerequisite_edge_count": runtime.graph.prerequisite_graph.number_of_edges(),
    }


def inspect_skills(
    competencies: str = "", cv_bytes: bytes | None = None, *, allow_fuzzy: bool | None = None,
) -> dict[str, Any]:
    """Inspect the same resolution and extraction functions used by the playground."""
    if allow_fuzzy is None:
        allow_fuzzy = getattr(settings, "allow_fuzzy_matching", True)
    trace = _Trace()
    result = {**_empty_extraction(), "stages": trace.stages, "warnings": [], "configuration": {}, "error": None}
    try:
        with trace.stage("Load AI runtime"):
            runtime = load_runtime()
            result["configuration"] = _matching_configuration(runtime, allow_fuzzy)
        _extract(runtime, trace, result, competencies, cv_bytes, allow_fuzzy)
        if cv_bytes is not None and not result["cv"]:
            result["warnings"].append("PathGraph found no supported ESCO mentions in this CV.")
    except Exception as exc:
        result["error"] = trace.error(exc)
    return result


class _ObservedGapAnalyser(GapAnalyser):
    """Capture the production engine's merged learner state and actual gap results."""

    def __init__(self, graph: CompetencyGraph, trace: _Trace) -> None:
        super().__init__(graph)
        self.trace = trace
        self.learner: dict[str, LearnerCompetency] = {}
        self.gaps: list[SkillGap] = []

    def analyse_target(self, occupation_uri: str, learner_skills: dict[str, LearnerCompetency]) -> list[SkillGap]:
        with self.trace.stage("Gap analysis"):
            self.learner = learner_skills.copy()
            self.gaps = super().analyse_target(occupation_uri, learner_skills)
        return self.gaps


def check_sequence_prerequisites(
    graph: CompetencyGraph, skill_ids: Sequence[str], satisfied: set[str], track: str = "",
) -> list[dict[str, Any]]:
    """Check the planner's effective prerequisites against prior steps and learner evidence."""
    scheduled = set(skill_ids)
    learned = satisfied.copy()
    violations = []
    for step, uri in enumerate(skill_ids, start=1):
        violations.extend(
            {"step": step, "prerequisite": prerequisite, "dependent": uri,
             "reason": "late" if prerequisite in scheduled else "absent"}
            for prerequisite in sorted(graph.effective_prerequisites(uri, satisfied, track) - learned)
        )
        learned.add(uri)
    return violations


def _path_metrics(
    graph: CompetencyGraph, skill_ids: Sequence[str], gaps: Sequence[SkillGap], satisfied: set[str],
    track: str,
) -> dict[str, Any]:
    unmet = {gap.skill_uri for gap in gaps if gap.is_unmet}
    unmet_essential = {gap.skill_uri for gap in gaps if gap.is_unmet and gap.relation_type == "essential"}
    scheduled = set(skill_ids)
    return {
        "coverage": {
            "covered": len(scheduled & unmet),
            "total": len(unmet),
            "fraction": essential_curriculum_coverage(skill_ids, unmet) if unmet else None,
            "essential_covered": len(scheduled & unmet_essential),
            "essential_total": len(unmet_essential),
            "essential_fraction": essential_curriculum_coverage(skill_ids, unmet_essential) if unmet_essential else None,
        },
        "prerequisite_checks": sum(len(graph.effective_prerequisites(uri, satisfied, track)) for uri in skill_ids),
        "prerequisite_violations": check_sequence_prerequisites(graph, skill_ids, satisfied, track),
    }


def _rank_candidates(
    graph: CompetencyGraph, target: str, skill_ids: list[str], gaps: list[SkillGap], satisfied: set[str],
    track: str,
) -> list[dict[str, Any]]:
    # The alternative ordering experiment holds the production curriculum fixed.
    # A prerequisite already satisfied by the learner does not constrain order.
    subgraph = nx.DiGraph()
    subgraph.add_nodes_from(skill_ids)
    pending = set(skill_ids) - satisfied
    subgraph.add_edges_from(
        (source, target_uri) for target_uri in skill_ids
        for source in sorted(graph.effective_prerequisites(target_uri, satisfied, track) & pending)
    )
    generator = CandidatePathwayGenerator(subgraph, target, graph, gaps)
    scorer = MultiObjectivePathScorer(subgraph, target, graph, gaps)
    optimizer = ParetoOptimizer()
    scored: list[ParetoCandidate] = []
    seen: set[tuple[str, ...]] = set()
    for generate in (
        generator.generate_foundational_first,
        generator.generate_goal_first,
        generator.generate_quick_wins,
        generator.generate_domain_clustered,
    ):
        candidate = generate()
        key = tuple(candidate.skill_ids)
        if key not in seen:
            seen.add(key)
            scored.append(ParetoCandidate(candidate.strategy, candidate.skill_ids, scorer.score_path(candidate.skill_ids)))

    frontier = optimizer.extract_frontier(scored)
    best = optimizer.select_best(frontier)
    tradeoffs = {row.strategy: row.to_dict() for row in optimizer.explain_tradeoffs(best, scored)}
    ordered = sorted(scored, key=lambda row: (row is not best, -row.scores.composite_score))
    return [
        {
            "rank": rank,
            "strategy": row.strategy,
            "skill_ids": row.skill_ids,
            "scores": row.scores.to_dict(),
            "selected": row is best,
            "frontier": row in frontier,
            "tradeoffs": tradeoffs[row.strategy],
            **_path_metrics(graph, row.skill_ids, gaps, satisfied, track),
        }
        for rank, row in enumerate(ordered, start=1)
    ]


@lru_cache(maxsize=2)
def _embedding_analyzer(path: Path) -> SkillGapAnalyzer:
    import numpy as np

    analyzer = SkillGapAnalyzer(artifact_path=path)
    artifact = analyzer.skills_artifact
    norms = np.linalg.norm(artifact.embeddings, axis=1)
    if not np.allclose(norms, 1.0, rtol=0, atol=1e-3):
        raise LabError("INVALID_EMBEDDINGS", "The skills embedding artifact is not unit normalized.")
    return analyzer


def _semantic_review(
    graph: CompetencyGraph, target: str, label: str, learner: set[str], gaps: list[SkillGap], threshold: float,
) -> dict[str, Any]:
    if not learner:
        return {"status": "skipped", "candidates": [], "message": "Resolve at least one learner competency to compare."}
    path = settings.skills_embeddings_path
    with _RUNTIME_LOCK:
        analyzer = _embedding_analyzer(path)
    artifact = analyzer.skills_artifact
    report = analyzer.analyze_gap_semantic(
        occupation_uri=target,
        occupation_label=label,
        user_skill_uris=learner,
        required_skills=[
            {"skillUri": gap.skill_uri, "skillLabel": gap.preferred_label, "relationType": gap.relation_type}
            for gap in gaps
        ],
        similarity_threshold=threshold,
    )
    rows = []
    for candidate in report.semantic_candidates:
        info = graph.get_skill(candidate.candidate_skill_uri) or {}
        rows.append({**asdict(candidate), "candidate_skill_label": info.get("preferredLabel") or candidate.candidate_skill_uri})
    return {
        "status": "complete",
        "candidates": rows,
        "message": "Cosine similarities compare absent target IDs with resolved learner IDs. They do not change the learning path.",
        "artifact": {
            "model_name": artifact.metadata.get("model_name"),
            "model_revision": artifact.metadata.get("model_revision", artifact.metadata.get("revision")),
            "dimension": artifact.dimension,
            "count": artifact.count,
            "unit_normalized": True,
        },
        "threshold": threshold,
    }


def _budget(value: int | None, minimum: int, maximum: int, name: str) -> int | None:
    if value is None:
        return None
    if isinstance(value, bool) or not isinstance(value, (int, float)) or value % 1 or not minimum <= value <= maximum:
        raise LabError("INVALID_CONFIGURATION", f"{name} must be a whole number from {minimum} to {maximum}.")
    return int(value)


def _learning_resources(skill_ids: Sequence[str], *, verified_only: bool = False) -> dict[str, Any]:
    if _resources_for is None:
        return {
            "status": "unavailable", "rows": [], "uncovered_skill_ids": [],
            "message": "This checkout has no curated PathGraph learning resource catalog.",
        }

    rows, uncovered = [], []
    for uri in dict.fromkeys(skill_ids):
        entry = next(iter(_resources_for(uri, verified_only=verified_only)), None)
        if entry is None:
            uncovered.append(uri)
        else:
            title, url, publisher = entry
            rows.append({"skill_id": uri, "title": title, "publisher": publisher, "url": url})
    return {"status": "complete", "rows": rows, "uncovered_skill_ids": uncovered}


def run_pipeline(
    occupation_id: str, competencies: str = "", cv_bytes: bytes | None = None, *,
    strategy: str = "gap_first", max_optional_skills: int | None = None, max_path_length: int | None = None,
    allow_fuzzy: bool | None = None, semantic_review: bool = False, similarity_threshold: float = 0.85,
    include_inferred: bool | None = None,
    learner_competencies_override: dict[str, LearnerCompetency] | None = None,
    remembered_cv_skill_ids: Sequence[str] = (),
) -> dict[str, Any]:
    """Run the actual engine and return JSON-safe outputs with per-stage diagnostics."""
    if allow_fuzzy is None:
        allow_fuzzy = getattr(settings, "allow_fuzzy_matching", True)
    trace = _Trace()
    result: dict[str, Any] = {
        "target": None, "extraction": _empty_extraction(), "learner": [], "gaps": [],
        "recommendation": None, "path_metrics": None, "candidates": [],
        "resources": {"status": "skipped", "rows": [], "uncovered_skill_ids": []},
        "semantic": {"status": "disabled", "candidates": []},
        "stages": trace.stages, "configuration": {}, "warnings": [], "error": None,
    }
    warnings: list[str] = result["warnings"]
    try:
        with trace.stage("Load AI runtime"):
            runtime = load_runtime(include_inferred)
            result["configuration"] = _matching_configuration(runtime, allow_fuzzy)
        with trace.stage("Validate scenario"):
            graph = runtime.graph
            if occupation_id == FULL_STACK:
                raise LabError("INVALID_TARGET", RETIRED_CAREER_MESSAGE)
            target = graph.get_occupation(occupation_id) if isinstance(occupation_id, str) else None
            if target is None:
                raise LabError("INVALID_TARGET", "Select a target occupation from the available ESCO catalog.")
            label = target.get("preferredLabel") or occupation_id
            result["target"] = {"id": occupation_id, "label": label}
            try:
                ordering = OrderingStrategy(strategy)
            except ValueError as exc:
                raise LabError("INVALID_CONFIGURATION", "Select a supported PathEngine ordering strategy.") from exc
            max_optional_skills = _budget(max_optional_skills, 0, 100, "Optional skill budget")
            max_path_length = _budget(max_path_length, 1, 500, "Maximum path length")
            if semantic_review and (not isinstance(similarity_threshold, (int, float)) or not 0 <= similarity_threshold <= 1):
                raise LabError("INVALID_CONFIGURATION", "The cosine similarity threshold must be from 0 to 1.")
        resolved, unresolved, sources = _extract(
            runtime, trace, result["extraction"], competencies, cv_bytes, allow_fuzzy, remembered_cv_skill_ids,
        )

        if cv_bytes is not None and not result["extraction"]["cv"]:
            warnings.append("PathGraph found no supported ESCO mentions in this CV.")
        if any(row["confirmation_required"] for row in result["extraction"]["manual"]):
            warnings.append("Re-enter the suggested exact skill labels to apply proficiency from fuzzy matches.")

        analyser = _ObservedGapAnalyser(graph, trace)
        engine = PathEngine.for_serving(
            graph,
            gap_analyser=analyser,
            max_optional_skills=max_optional_skills,
            max_path_length=max_path_length,
        )
        result["configuration"].update({
            "engine": "PathEngine",
            "strategy": ordering.value,
            "max_optional_skills": engine.max_optional_skills,
            "max_path_length": engine.max_path_length,
            "essential_first": engine.essential_first,
            "prereq_satisfaction_threshold": engine.prereq_satisfaction_threshold,
            "ranking_embeddings": engine.next_step_policy == "hybrid-rrf-v1",
        })
        request = RecommendationRequest(learner=LearnerProfile(
            skills=resolved, target=RecommendationTarget(occupation_id=occupation_id),
        ))
        overrides = {
            uri: LearnerCompetency(
                uri, evidence_source="cv_mention", evidence_confidence=settings.assumed_evidence_confidence,
            )
            for uri, source in sources.items() if source == "cv"
        }
        overrides.update(learner_competencies_override or {})
        with trace.stage("PathEngine recommendation"):
            plan = engine.recommend_plan(
                request,
                unresolved_skills=unresolved,
                strategy=ordering,
                learner_competencies_override=overrides,
            )

        recommendation = plan.curriculum
        track = graph.occupation_tracks.get(occupation_id, "")
        # The roadmap can use provisional levels, while disputed levels are excluded.
        disputed = {check.skill_id for check in recommendation.meta.quick_checks if check.action == "confirm_first"}
        disputed.difference_update(recommendation.meta.assumed_known_confirm)
        result["gaps"] = [asdict(gap) for gap in analyser.gaps]
        result["recommendation"] = recommendation.model_dump(mode="json")
        result["study_options"] = plan.model_dump(mode="json", exclude={"curriculum"})
        result["configuration"]["next_step_policy"] = plan.policy
        if recommendation.learning_path and not plan.prerequisite_edges_checked:
            warnings.append("This curriculum has zero active prerequisite checks. It may have undocumented prerequisites.")
        result["learner"] = [
            {
                "skill_id": uri,
                "label": (graph.get_skill(uri) or {}).get("preferredLabel") or uri,
                "proficiency": claim.proficiency,
                "source": claim.evidence_source if claim.evidence_source == "assessment" else sources.get(uri, claim.evidence_source),
                "evidence_confidence": claim.evidence_confidence,
                "prerequisite_satisfied": (
                    uri not in disputed and claim.proficiency is not None
                    and claim.proficiency >= engine.prereq_satisfaction_threshold
                ),
            }
            for uri, claim in analyser.learner.items()
        ]
        satisfied = {row["skill_id"] for row in result["learner"] if row["prerequisite_satisfied"]}
        skill_ids = [step.skill_id for step in recommendation.learning_path]
        result["path_metrics"] = _path_metrics(graph, skill_ids, analyser.gaps, satisfied, track)
        coverage = result["path_metrics"]["coverage"]
        if (max_path_length is not None and len(skill_ids) == max_path_length
                and coverage["essential_covered"] < coverage["essential_total"]):
            warnings.append(
                f"The step limit schedules {coverage['essential_covered']} of {coverage['essential_total']} "
                "essential gaps. Increase the limit to see more of the curriculum."
            )
        result["resources"] = _learning_resources(skill_ids, verified_only=occupation_id in RELEASE_CAREERS.values())
        if skill_ids:
            try:
                with trace.stage("Rank alternative orderings"):
                    result["candidates"] = _rank_candidates(graph, occupation_id, skill_ids, analyser.gaps, satisfied, track)
            except Exception as exc:
                warnings.append(f"Alternative ordering diagnostics are unavailable ({type(exc).__name__}).")
                trace.failed_stage = None
        else:
            trace.skipped("Rank alternative orderings", "PathEngine returned an empty learning path.")

        if semantic_review:
            try:
                with trace.stage("Review embedding similarity"):
                    result["semantic"] = _semantic_review(graph, occupation_id, label, set(sources), analyser.gaps, similarity_threshold)
            except Exception as exc:
                reason = str(exc) if isinstance(exc, LabError) else type(exc).__name__
                message = f"Cannot use the precomputed skills embeddings at {settings.skills_embeddings_path}. {reason}"
                warnings.append(message)
                result["semantic"] = {"status": "unavailable", "candidates": [], "message": message}
        else:
            trace.skipped("Review embedding similarity", "Semantic review is disabled.")
    except Exception as exc:
        result["error"] = trace.error(exc)
    return result
