"""Hybrid deterministic learning path recommendation engine (Kahn DAG + priority queue)."""

from __future__ import annotations

import heapq
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from functools import cache
from typing import Any, Self

import networkx as nx

from pathgraph_ai.api.schemas import (
    LearnerQuickCheck,
    LearningPathResponse,
    LearningPathStepResponse,
    PathPrerequisite,
    PathSkillRecommendation,
    RecommendationMetadata,
    RecommendationPlan,
    RecommendationRequest,
    RecommendationResponse,
    RoadmapStage,
    TargetType,
)
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.domain.computing import (
    AI_ENGINEER, FULL_STACK, LEVELS, MOBILE_DEVELOPER, RETIRED_CAREER_MESSAGE, SCOPED_TRACKS,
    SOFTWARE_DEVELOPER, SPECIALIZATIONS,
)
from pathgraph_ai.domain.prerequisite_review import evidence_label_for
from pathgraph_ai.explain.reasoning import generate_skill_explanation
from pathgraph_ai.recommenders.gap_analyser import GapAnalyser, LearnerCompetency
from pathgraph_ai.recommenders.hybrid_rank import load_career_similarity
from pathgraph_ai.recommenders.next_steps import (
    CONFIRMATION_SOURCES, PROGRESSION_SIGNALS, STUDY_POLICIES, RankingSignals, StudyRankingWeights, rank_next_steps,
)
from pathgraph_ai.settings import settings


class OrderingStrategy(str, Enum):
    """Named topological tie-breaking ordering strategies."""

    GAP_FIRST = "gap_first"  # Default: higher weighted gap first
    UNLOCK_FIRST = "unlock_first"  # More dependents unlocked first
    VERSATILITY_FIRST = "versatility_first"  # Higher versatility first
    BLOCKING = "blocking"  # Cluster-adjacent: finish taxonomy cluster first
    INTERLEAVED = "interleaved"  # Cluster-alternating: rotate between clusters


class InvalidTargetOccupationError(ValueError):
    """Raised when the requested target occupation does not exist in Tier 1 computing graph."""


class RetiredTargetOccupationError(InvalidTargetOccupationError):
    """Raised when a saved target points to a retired specialization."""


class PrerequisiteCycleError(RuntimeError):
    """Raised when an induced prerequisite subgraph contains a cycle."""


class UnsupportedTargetTypeError(ValueError):
    """Raised when target_type is not 'occupation'."""


@dataclass
class ScheduledStep:
    """Internal representation of a sequenced learning milestone."""

    skill_uri: str
    label: str
    is_directly_required: bool
    relation_type: str | None
    gap: float
    relevance: float
    demand: float
    level: int
    prerequisite_depth: int
    taxonomy_cluster: str
    dependent_uri: str | None = None
    prerequisites_unknown: bool = False


_STAGES = ("Foundations", "Core", "Specialisation", "Professional practice", "Additional ESCO requirements")
_LEVEL_LABELS = ("foundation", "core", "advanced", "practice")
_BASE_HOURS = (6, 12, 20, 8)


class PathEngine:
    """Deterministic, graph-grounded recommendation engine."""

    def __init__(
        self,
        graph: CompetencyGraph,
        gap_analyser: GapAnalyser | None = None,
        default_strategy: OrderingStrategy = OrderingStrategy.GAP_FIRST,
        prereq_satisfaction_threshold: float = 0.50,
        relevance_decay: float = 0.80,
        max_path_length: int | None = 50,
        max_depth: int = 10,
        enable_soft_fallback: bool = False,
        max_optional_skills: int | None = None,
        essential_first: bool | None = None,
        next_step_policy: str = "serving-v1",
        ranking_signals: RankingSignals | None = None,
        allow_retired: bool = False,
    ) -> None:
        self.graph = graph
        self.gap_analyser = gap_analyser or GapAnalyser(graph)
        self.default_strategy = default_strategy
        self.prereq_satisfaction_threshold = prereq_satisfaction_threshold
        self.relevance_decay = relevance_decay
        self.max_path_length = max_path_length
        self.max_depth = max_depth
        self.enable_soft_fallback = enable_soft_fallback
        self.next_step_policy = next_step_policy
        self.allow_retired = allow_retired
        if next_step_policy == "hybrid-rrf-v1":
            similarity = load_career_similarity(settings.skills_embeddings_path, settings.occupations_embeddings_path)
            esco_occupations = {uri for uri, row in graph.occupations.items() if row.get("taxonomy") != "overlay"}
            if esco_occupations - similarity.occupations.keys():
                raise ValueError("Hybrid ranking requires embeddings for all served occupations.")
        self.ranking_signals = ranking_signals or (
            PROGRESSION_SIGNALS if next_step_policy == "progression-v1" else RankingSignals()
        )
        self.study_ranking_weights = StudyRankingWeights()
        self.max_optional_skills = (
            max_optional_skills if max_optional_skills is not None else settings.max_optional_skills
        )
        self.essential_first = (
            essential_first if essential_first is not None else settings.essential_first
        )

    @classmethod
    def for_serving(
        cls,
        graph: CompetencyGraph,
        *,
        gap_analyser: GapAnalyser | None = None,
        max_optional_skills: int | None = None,
        max_path_length: int | None = None,
    ) -> Self:
        """Use service defaults, with explicit limits for workbench experiments."""
        return cls(
            graph,
            gap_analyser=gap_analyser,
            max_optional_skills=max_optional_skills,
            max_path_length=max_path_length,
            next_step_policy=settings.next_step_policy,
        )

    def recommend(
        self,
        request: RecommendationRequest,
        unresolved_skills: list[str] | None = None,
        strategy: OrderingStrategy | None = None,
        learner_competencies_override: dict[str, LearnerCompetency] | None = None,
    ) -> RecommendationResponse:
        """Return the existing curriculum-only response."""
        return self.recommend_plan(
            request, unresolved_skills, strategy, learner_competencies_override,
        ).curriculum

    def recommend_plan(
        self,
        request: RecommendationRequest,
        unresolved_skills: list[str] | None = None,
        strategy: OrderingStrategy | None = None,
        learner_competencies_override: dict[str, LearnerCompetency] | None = None,
    ) -> RecommendationPlan:
        """Executes the deterministic path generation pipeline."""
        target = request.learner.target

        # 1. Target Validation
        if target.target_type == TargetType.CUSTOM_GOAL:
            raise UnsupportedTargetTypeError(
                "target_type 'custom_goal' is not currently supported in v1.0.0; reserved for v1.1.0."
            )

        occ_uri = target.occupation_id.strip()
        if occ_uri == FULL_STACK and not self.allow_retired:
            raise RetiredTargetOccupationError(RETIRED_CAREER_MESSAGE)
        if occ_uri not in self.graph.occupations:
            raise InvalidTargetOccupationError(
                f"Target occupation '{occ_uri}' is not a valid Tier 1 core computing occupation."
            )

        track = self.graph.occupation_tracks.get(occ_uri, "")
        ranks = self.graph.computing_profiles.get(occ_uri, {})
        if track == "full-stack":
            is_django = target.stack == "python-django"
            if is_django:
                track = "full-stack-django"
            tokens = ("python", "django", "fastapi") if is_django else ("node-js", "express-js", "typescript")
            ranks = {**ranks, **{self.graph.computing_aliases["pg:skill/" + token]: 5 + index
                                for index, token in enumerate(tokens)}}
        active_strategy = strategy or self.default_strategy
        unresolved = set(unresolved_skills or [])

        # 2. Parse Learner Competencies
        learner_competencies: dict[str, LearnerCompetency] = {}
        conflicting_claims: set[str] = set()
        if learner_competencies_override is not None:
            for uri, competency in learner_competencies_override.items():
                if uri not in self.graph.skills or uri != competency.skill_uri:
                    raise ValueError(f"Invalid competency override skill ID: {uri}")
            learner_competencies.update(learner_competencies_override)

        for s in request.learner.skills:
            uri = (s.skill_id or "").strip()
            # If skill not in graph, add to unresolved
            if uri not in self.graph.skills:
                unresolved_skill = s.label.strip() or uri
                if unresolved_skill:
                    unresolved.add(unresolved_skill)
                continue

            previous = learner_competencies.get(uri)
            if previous is not None and previous.evidence_source == "assessment":
                continue
            if s.source == "cv_mention":
                if previous is None:
                    learner_competencies[uri] = LearnerCompetency(uri, evidence_source="cv_mention")
                continue
            provisional = s.proficiency is None
            proficiency = settings.provisional_proficiency if provisional else s.proficiency
            if previous is not None and previous.proficiency is not None:
                previous_provisional = previous.evidence_source == "assumed_known_confirm"
                if not provisional and previous.evidence_source == "self_reported":
                    low, high = sorted((previous.proficiency, proficiency))
                    readiness_conflict = low < self.prereq_satisfaction_threshold <= high
                    requirement = self.graph.requirement_graph.get_edge_data(occ_uri, uri)
                    target_conflict = False
                    if requirement and occ_uri in SPECIALIZATIONS:
                        target_level = (requirement["target_proficiency"] if requirement.get("computing_profile")
                                        else self.gap_analyser.essential_target if requirement["relation_type"] == "essential"
                                        else self.gap_analyser.optional_target)
                        target_conflict = low + 1e-4 < target_level <= high + 1e-4
                    if readiness_conflict or target_conflict:
                        conflicting_claims.add(uri)
                if provisional or (not previous_provisional and previous.proficiency <= proficiency):
                    continue
            learner_competencies[uri] = LearnerCompetency(
                uri, proficiency, "assumed_known_confirm" if provisional else "self_reported",
                settings.assumed_evidence_confidence if provisional else settings.self_reported_evidence_confidence,
            )
        satisfied_skill_uris = {
            uri
            for uri, skill in learner_competencies.items()
            if (skill.proficiency is not None and skill.proficiency >= self.prereq_satisfaction_threshold
                and uri not in conflicting_claims)
        }

        # 3. Gap Analysis
        gaps = self.gap_analyser.analyse_target(occ_uri, learner_competencies)
        gaps_by_uri = {g.skill_uri: g for g in gaps}

        # Partition unmet requirements into essential and optional
        unmet_essential_uris = {
            g.skill_uri for g in gaps if g.is_unmet and g.relation_type == "essential"
        }
        unmet_optional_uris = {
            g.skill_uri for g in gaps if g.is_unmet and g.relation_type == "optional"
        }

        # 4. Prerequisite Closure over Strict Edges
        # Determine stepping stone skills required to unlock unmet essential skills
        essential_needed: set[str] = set(unmet_essential_uris)
        direct_to_prereq_map: dict[str, str] = {}  # prereq_uri -> dependent_uri

        # Sort unmet essential by priority descending so prerequisites inherit highest dependent priority
        sorted_essential = sorted(
            unmet_essential_uris,
            key=lambda u: (-gaps_by_uri[u].priority_weight, u),
        )

        for target_skill in sorted_essential:
            ancestors = self.graph.get_unmet_prerequisites(target_skill, satisfied_skill_uris, track)
            for anc in ancestors:
                essential_needed.add(anc)
                direct_to_prereq_map.setdefault(anc, target_skill)

        # Curriculum budgeting: select top-priority optional skills within configured budget
        budgeted_optional: list[str] = []
        if self.max_optional_skills > 0:
            sorted_optional = sorted(
                (g.skill_uri for g in gaps if g.relation_type == "optional"),
                key=lambda u: (
                    ranks.get(u, float("inf")),
                    -gaps_by_uri[u].unblocking_impact, u,
                ),
            )
            budgeted_optional = [
                uri for uri in sorted_optional[: self.max_optional_skills] if uri in unmet_optional_uris
            ]

        optional_needed: set[str] = set(budgeted_optional)
        for target_skill in budgeted_optional:
            ancestors = self.graph.get_unmet_prerequisites(target_skill, satisfied_skill_uris, track)
            for anc in ancestors:
                if anc not in essential_needed:
                    optional_needed.add(anc)
                    direct_to_prereq_map.setdefault(anc, target_skill)

        needed_skills: set[str] = essential_needed | optional_needed

        # 5. Build Induced Prerequisite Subgraph & Cycle Check
        induced_subgraph = nx.DiGraph()
        for s in needed_skills:
            induced_subgraph.add_node(s)

        for v in needed_skills:
            for u in self.graph.effective_prerequisites(v, satisfied_skill_uris, track):
                if u in needed_skills and u not in satisfied_skill_uris:
                    induced_subgraph.add_edge(u, v)

        # Check for cycles
        if not nx.is_directed_acyclic_graph(induced_subgraph):
            sccs = sorted(
                sorted(c)
                for c in nx.strongly_connected_components(induced_subgraph)
                if len(c) > 1 or any(induced_subgraph.has_edge(u, u) for u in c)
            )
            raise PrerequisiteCycleError(
                f"Prerequisite subgraph for target '{occ_uri}' contains cyclic dependencies: {sccs}"
            )

        extras = {
            uri for uri in unmet_essential_uris
            if occ_uri in {AI_ENGINEER, MOBILE_DEVELOPER} and uri not in ranks
            and not self.graph.skills[uri].get("computing_type")
        }
        for target_skill in needed_skills - extras:
            # A hard predecessor belongs with the core step it unlocks.
            extras.difference_update(nx.ancestors(induced_subgraph, target_skill))
        track_order = self.graph.curriculum_order.get(track, set())
        if ranks and active_strategy == OrderingStrategy.GAP_FIRST:
            # Taxonomy order guides teaching without treating a broader label as a hard dependency.
            preferred_order = track_order | self.graph.taxonomy_order
            if track in SCOPED_TRACKS:
                taxonomy = self.graph.taxonomy_graph
                preferred_order |= {
                    (parent, child) for child in needed_skills if child in taxonomy
                    for parent in nx.descendants(taxonomy, child) & needed_skills
                }
            local_order = {
                (u, v) for u, v in preferred_order
                if u in needed_skills and v in needed_skills
                # A planned refresher can satisfy eligibility and still precede its related lesson.
                and (u not in satisfied_skill_uris or (track in SCOPED_TRACKS and (u, v) in track_order))
                and (u not in extras or v in extras)
            }
            for u, v in sorted(local_order):
                if not nx.has_path(induced_subgraph, v, u):
                    induced_subgraph.add_edge(u, v)
        early_language = {
            member for uri in needed_skills
            for group, member, _ in self.graph.select_alternatives(uri, satisfied_skill_uris, track)
            if group.startswith("first-language-") and member not in satisfied_skill_uris
        }
        stages: dict[str, int] = {}
        depths: dict[str, int] = {}
        inherited_rank = dict(ranks)
        if ranks:
            ordered = list(nx.topological_sort(induced_subgraph))
            stage_targets = {uri for uri in ordered if uri in ranks or uri in early_language}
            for uri in reversed(ordered):
                if uri in stage_targets:
                    for prerequisite in induced_subgraph.predecessors(uri):
                        stage_targets.add(prerequisite)
                        if prerequisite not in ranks:
                            inherited_rank[prerequisite] = min(
                                inherited_rank.get(prerequisite, float("inf")),
                                inherited_rank.get(uri, float("inf")),
                            )
            for uri in ordered:
                prereqs = list(induced_subgraph.predecessors(uri))
                skill = self.graph.skills[uri]
                level = skill.get("computing_level")
                base_stage = 4 if uri in extras else LEVELS.get(level, 3)
                if (
                    uri not in ranks and skill.get("computing_type") == "language"
                    and self.graph.occupation_tracks[occ_uri] not in skill["computing_tracks"]
                    and not induced_subgraph.out_degree(uri)
                ):
                    base_stage = 3
                if level is None and uri in stage_targets and uri not in extras:
                    base_stage = 0  # Explain an untyped ancestor alongside the track work it supports.
                stages[uri] = max(base_stage, max((stages[p] for p in prereqs), default=0))
                depths[uri] = max((depths[p] + 1 for p in prereqs), default=0)

        # 6. Topological Sequencing with Priority Queue (Kahn-style)
        in_degrees = {n: induced_subgraph.in_degree(n) for n in induced_subgraph.nodes()}
        ready_queue: list[tuple[Any, ...]] = []

        # Helper to compute effective priority weight with stepping-stone propagation
        def get_effective_priority(skill_uri: str) -> float:
            gap_rec = gaps_by_uri.get(skill_uri)
            if gap_rec is not None:
                return gap_rec.priority_weight
            # Transitive stepping stone: derive priority from unlocked dependents with relevance decay
            dep_uri = direct_to_prereq_map.get(skill_uri)
            if dep_uri and dep_uri in gaps_by_uri:
                return round(gaps_by_uri[dep_uri].priority_weight * self.relevance_decay, 4)
            return 0.05

        @cache
        def priority_components(skill_uri: str) -> tuple[int, float, int, float]:
            p_weight = get_effective_priority(skill_uri)
            tier_flag = 1 if (self.essential_first and skill_uri in essential_needed) else 0
            unlocked = induced_subgraph.out_degree(skill_uri)
            skill_info = self.graph.get_skill(skill_uri) or {}
            vers = float(skill_info.get("skill_versatility", 0.0))
            return tier_flag, p_weight, unlocked, vers

        primary_cluster = cache(self._get_primary_cluster)
        cluster_strategy = active_strategy in (OrderingStrategy.BLOCKING, OrderingStrategy.INTERLEAVED)
        last_cluster: str | None = None

        advisory_penalty = {
            uri: sum(
                u in needed_skills and u not in satisfied_skill_uris
                and evidence.get("evidence_source") == "instructor_sequence"
                for u, evidence in self.graph.advisory_predecessors(uri, track).items()
            ) + sum(
                evidence["edge_tier"] == "T2" and option in needed_skills and option not in satisfied_skill_uris
                for _, option, evidence in self.graph.select_alternatives(uri, satisfied_skill_uris, track)
            )
            for uri in needed_skills if uri not in ranks
        }

        def serving_priority(skill_uri: str) -> tuple[Any, ...]:
            tier_flag, p_weight, _, _ = priority_components(skill_uri)
            return (
                stages[skill_uri], skill_uri not in inherited_rank and skill_uri not in early_language,
                skill_uri in learner_competencies
                and learner_competencies[skill_uri].evidence_source == "assumed_known_confirm",
                3.5 if skill_uri in early_language else inherited_rank.get(skill_uri, float("inf")),
                depths[skill_uri],
                advisory_penalty.get(skill_uri, 0), -tier_flag, -p_weight, skill_uri,
            )

        def strategy_priority(skill_uri: str) -> tuple[Any, ...]:
            tier_flag, p_weight, unlocked, vers = priority_components(skill_uri)
            if active_strategy == OrderingStrategy.UNLOCK_FIRST:
                return (-tier_flag, -unlocked, -p_weight, -vers, skill_uri)
            if active_strategy == OrderingStrategy.VERSATILITY_FIRST:
                return (-tier_flag, -vers, -p_weight, -unlocked, skill_uri)
            if cluster_strategy:
                same_cluster = primary_cluster(skill_uri) == last_cluster
                penalty = not same_cluster if active_strategy == OrderingStrategy.BLOCKING else same_cluster
                return (-tier_flag, penalty, -p_weight, -unlocked, skill_uri)
            return (-tier_flag, -p_weight, -unlocked, -vers, skill_uri)

        priority = strategy_priority
        if ranks and active_strategy == OrderingStrategy.GAP_FIRST and not self.enable_soft_fallback:
            priority = serving_priority

        def make_priority_key(skill_uri: str) -> tuple[Any, ...]:
            return (skill_uri in extras, priority(skill_uri))

        # Initial available skills (in-degree == 0)
        for n, deg in in_degrees.items():
            if deg == 0:
                key = make_priority_key(n)
                heapq.heappush(ready_queue, (key, n))

        scheduled_sequence: list[str] = []
        node_levels: dict[str, int] = {}

        while ready_queue and (
            self.max_path_length is None or len(scheduled_sequence) < self.max_path_length
        ):
            _, chosen = heapq.heappop(ready_queue)
            scheduled_sequence.append(chosen)

            # Compute longest-path level in scheduled subgraph
            if self.enable_soft_fallback:
                node_levels[chosen] = 1 + max(
                    (node_levels[p] for p in induced_subgraph.predecessors(chosen)),
                    default=-1,
                )
            if cluster_strategy and primary_cluster(chosen) != last_cluster:
                last_cluster = primary_cluster(chosen)
                ready_queue = [(make_priority_key(uri), uri) for _, uri in ready_queue]
                heapq.heapify(ready_queue)

            # Decrement in-degree of successors
            for succ in induced_subgraph.successors(chosen):
                in_degrees[succ] -= 1
                if in_degrees[succ] == 0:
                    succ_key = make_priority_key(succ)
                    heapq.heappush(ready_queue, (succ_key, succ))

        # Soft fallback (R4, off by default): cluster-adjacent within the same level
        if self.enable_soft_fallback:
            scheduled_sequence = self._apply_soft_fallback(
                scheduled_sequence, node_levels, essential_needed if self.essential_first else set()
            )

        # 7. Build Output PathSkillRecommendation list
        recommendation_items: list[PathSkillRecommendation] = []
        already_scheduled: set[str] = set(satisfied_skill_uris)
        confirmed_skill_uris = {uri for uri in satisfied_skill_uris
                                if learner_competencies[uri].evidence_source not in CONFIRMATION_SOURCES}
        sql_id = self.graph.computing_aliases.get("pg:skill/sql")
        prerequisites: dict[str, set[str]] = {}
        blocked_by: dict[str, list[str]] = {}
        effective = {v: self.graph.effective_prerequisites(v, satisfied_skill_uris, track) for v in scheduled_sequence}
        unlocked_targets: dict[str, list[str]] = {}
        for target_id in sorted(effective):
            for prerequisite in effective[target_id]:
                unlocked_targets.setdefault(prerequisite, []).append(target_id)
        edges: list[PathPrerequisite] = []
        scheduled_set = set(scheduled_sequence)

        for priority_idx, s_uri in enumerate(scheduled_sequence, start=1):
            skill_info = self.graph.get_skill(s_uri) or {}
            lbl = skill_info.get("preferredLabel", s_uri)
            vers = float(skill_info.get("skill_versatility", 0.0))
            reuse = skill_info.get("reuseLevel")

            gap_rec = gaps_by_uri.get(s_uri)
            is_direct = gap_rec is not None and gap_rec.is_unmet
            competency = learner_competencies.get(s_uri)
            proficiency = competency.proficiency if competency is not None else None
            prereq_gap = max(0.0, self.prereq_satisfaction_threshold - (proficiency or 0.0))

            if is_direct and gap_rec:
                gap_val = max(gap_rec.gap, prereq_gap) if s_uri in direct_to_prereq_map else gap_rec.gap
                rel_val = gap_rec.requirement_weight  # 1.0 or 0.4
                rel_type = gap_rec.relation_type
                dep_lbl = None
            else:
                # Stepping stone prerequisite
                gap_val = prereq_gap
                dep_uri = direct_to_prereq_map.get(s_uri)
                dep_info = self.graph.get_skill(dep_uri) if dep_uri else {}
                dep_lbl = dep_info.get("preferredLabel") if dep_info else None
                dep_gap = gaps_by_uri.get(dep_uri) if dep_uri else None
                dep_weight = dep_gap.requirement_weight if dep_gap else 1.0
                # Discount the relevance inherited from the target skill.
                rel_val = round(dep_weight * self.relevance_decay, 4)
                rel_type = None

            # Prerequisite satisfaction check
            direct_prereqs = effective[s_uri]
            prerequisites[s_uri] = direct_prereqs
            missing = direct_prereqs - satisfied_skill_uris
            if missing:
                blocked_by[s_uri] = sorted(missing)
            prereqs_satisfied = direct_prereqs.issubset(already_scheduled)
            already_scheduled.add(s_uri)

            # Templated reason & codes
            reason, codes = generate_skill_explanation(
                skill_uri=s_uri,
                skill_label=lbl,
                is_directly_required=is_direct,
                relation_type=rel_type,
                gap=gap_val,
                dependent_label=dep_lbl,
                all_prereqs_met=prereqs_satisfied,
                reuse_level=reuse,
                relevance=rel_val,
                versatility=vers,
                proficiency=proficiency,
                evidence_source=competency.evidence_source if competency is not None else None,
            )

            stage = stages.get(s_uri)
            dependents = unlocked_targets.get(s_uri, [])
            first_requirement = min(direct_prereqs, default=None)
            why_now = (f"Builds on {self.graph.skills[first_requirement]['preferredLabel']}."
                       if first_requirement else "Foundation.")
            hard_predecessors = self.graph.hard_predecessors(s_uri, track)
            explanation_evidence = hard_predecessors.get(first_requirement, {})
            advisory = self.graph.advisory_predecessors(s_uri, track)
            if occ_uri in {MOBILE_DEVELOPER, SOFTWARE_DEVELOPER} and first_requirement is None:
                requirement = self.graph.requirement_graph.get_edge_data(occ_uri, s_uri, {})
                earlier = next((u for u in sorted(advisory) if (u, s_uri) in track_order
                                and u in already_scheduled), None)
                if earlier:
                    label = self.graph.skills[earlier]["preferredLabel"]
                    why_now = (f"Builds on your reported {label}." if earlier in confirmed_skill_uris
                               else f"Suggested after {label}.")
                    explanation_evidence = advisory[earlier]
                elif requirement.get("esco_relation") == "essential":
                    why_now = f"ESCO lists this as essential for {SPECIALIZATIONS[occ_uri][0].lower()}s."
                elif s_uri in ranks:
                    why_now = f"Included in the {SPECIALIZATIONS[occ_uri][0]} curriculum."
            if (occ_uri == MOBILE_DEVELOPER and s_uri == "pg:skill/mobile-app-persistence"
                    and sql_id in confirmed_skill_uris):
                # SQL applies to structured local storage. Device lifecycle and
                # storage choices remain a separate competency (Android Room).
                why_now += " Apply your SQL knowledge to storing structured data on a device."
            for predecessors, hard in ((hard_predecessors, True), (advisory, False)):
                for u, evidence in sorted(predecessors.items()):
                    if not hard and u in hard_predecessors:
                        continue
                    if hard or u in scheduled_set or u in satisfied_skill_uris:
                        edges.append(PathPrerequisite(
                            prerequisite_skill_id=u, target_skill_id=s_uri, hard=hard,
                            prerequisite_label=self.graph.skills[u]["preferredLabel"],
                            edge_tier=evidence.get("edge_tier", "T3"), provenance=evidence.get("provenance"),
                            evidence_label=evidence_label_for(evidence),
                            rationale=(evidence.get("notes") or "")[:140] or None,
                        ))

            for group, selected, selected_evidence in self.graph.select_alternatives(s_uri, satisfied_skill_uris, track):
                if selected == first_requirement and selected not in hard_predecessors:
                    explanation_evidence = selected_evidence
                members = self.graph.alternative_members(s_uri, group, track)
                for member, evidence in sorted(members.items()):
                    edges.append(PathPrerequisite(
                        prerequisite_skill_id=member, target_skill_id=s_uri, group_id=group,
                        selected=member == selected, group_satisfied=selected in satisfied_skill_uris,
                        prerequisite_label=self.graph.skills[member]["preferredLabel"],
                        hard=evidence["edge_tier"] <= settings.edge_min_tier, edge_tier=evidence["edge_tier"],
                        provenance=evidence["provenance"], evidence_label=evidence_label_for(evidence),
                        rationale=evidence["notes"],
                    ))

            item = PathSkillRecommendation(
                skill_id=s_uri,
                label=lbl,
                priority=priority_idx,
                gap=round(gap_val, 4),
                prerequisite_satisfied=prereqs_satisfied,
                relevance=round(rel_val, 4),
                demand=round(vers, 4),
                estimated_cost=None,  # Stays null until resource catalog exists
                reason=reason,
                taxonomy=skill_info.get("taxonomy", "esco"),
                stage=_STAGES[stage] if stage is not None else None,
                level=skill_info.get("computing_level", _LEVEL_LABELS[min(stage, len(_LEVEL_LABELS) - 1)]) if stage is not None else None,
                extra=s_uri in extras,
                root_foundation=(
                    skill_info.get("computing_level") == "foundation" and not direct_prereqs
                    and not advisory
                    and not self.graph.alternative_prerequisites.get(s_uri)
                    and (s_uri not in self.graph.foundation_predecessors
                         or track in {"full-stack", "full-stack-django"} and s_uri == "pg:skill/git")
                    and not induced_subgraph.in_degree(s_uri)
                ),
                why_now=why_now,
                evidence_label=evidence_label_for(explanation_evidence),
                unlocks_skill_ids=dependents,
                estimated_effort_hours=round(max(0.5, _BASE_HOURS[min(stage, len(_BASE_HOURS) - 1)] * gap_val), 1) if stage is not None else None,
                reason_codes=codes,
            )
            recommendation_items.append(item)

        checks = []
        for uri, competency in sorted(learner_competencies.items()):
            if uri in conflicting_claims:
                action = "confirm_first"
                text = "You entered conflicting levels for this skill. Confirm your current level to revise the plan."
            elif competency.evidence_source == "assumed_known_confirm":
                action = "confirm_first"
                text = "Confirm your current level before following the dependent steps."
            elif competency.evidence_source in {"cv", "cv_mention"}:
                action = "verify_cv"
                text = "Confirm this CV mention and enter your current level to update the plan."
            else:
                continue
            checks.append(LearnerQuickCheck(
                skill_id=uri, label=self.graph.skills[uri]["preferredLabel"], action=action, instruction=text,
                dependent_skill_ids=unlocked_targets.get(uri, []),
            ))
        meta = RecommendationMetadata(
            quick_checks=checks,
            roadmap_stages=[
                RoadmapStage(label="Confirm first", skill_ids=[check.skill_id for check in checks]),
                RoadmapStage(label="Core path", skill_ids=[step.skill_id for step in recommendation_items if not step.extra]),
                RoadmapStage(label="Additional ESCO requirements",
                             skill_ids=[step.skill_id for step in recommendation_items if step.extra]),
            ],
            target_occupation_id=occ_uri,
            unresolved_skills=sorted(unresolved),
            estimated_effort_hours=round(sum(item.estimated_effort_hours or 0 for item in recommendation_items), 1)
            if stages else None,
            assumed_known_confirm=sorted(
                uri for uri, competency in learner_competencies.items()
                if competency.evidence_source == "assumed_known_confirm"
            ),
            omitted_essential_skill_ids=sorted(unmet_essential_uris - set(scheduled_sequence)),
            generated_at=datetime.now(timezone.utc),
        )

        study_prerequisites = prerequisites
        study_blockers = blocked_by
        confirmed = satisfied_skill_uris
        if self.next_step_policy in STUDY_POLICIES:
            # The roadmap can be conditional on a level-free claim. Study Now requires evidence.
            unconfirmed = satisfied_skill_uris - confirmed_skill_uris
            if unconfirmed:
                confirmed = confirmed_skill_uris
                study_prerequisites = {
                    uri: self.graph.effective_prerequisites(uri, confirmed, track) if required & unconfirmed else required
                    for uri, required in prerequisites.items()
                }
                study_blockers = {uri: sorted(required - confirmed) for uri, required in study_prerequisites.items()
                                  if required - confirmed}

        return RecommendationPlan(
            policy=self.next_step_policy,
            curriculum=RecommendationResponse(learning_path=recommendation_items, meta=meta),
            next_steps=rank_next_steps(
                self.graph, occ_uri, recommendation_items, study_prerequisites, study_blockers,
                essential_needed, learner_competencies, self.next_step_policy, self.ranking_signals,
                study_weights=self.study_ranking_weights, profile=ranks, track=track, confirmed=confirmed,
                pending_confirmation=frozenset(conflicting_claims) if occ_uri in SPECIALIZATIONS else frozenset(),
            ),
            blocked_by=blocked_by,
            prerequisite_edges=edges,
            prerequisite_edges_checked=sum(map(len, prerequisites.values())),
        )

    def sequence_explicit(
        self, occupation: str, requested: set[str], possessed: set[str],
    ) -> LearningPathResponse:
        """Sequence the legacy route's selected skills with the serving graph."""
        track = self.graph.occupation_tracks.get(occupation, "")
        needed = requested.union(*(self.graph.get_unmet_prerequisites(uri, possessed, track) for uri in requested))
        subgraph = nx.DiGraph()
        subgraph.add_nodes_from(needed)
        for target in needed:
            subgraph.add_edges_from(
                (u, target) for u in self.graph.effective_prerequisites(target, possessed, track) & needed
            )
        requirements = {req.skill_uri: req.relation_type for req in self.graph.get_occupation_requirements(occupation)}
        labels = {uri: self.graph.skills[uri]["preferredLabel"] for uri in needed}
        ordered = nx.lexicographical_topological_sort(
            subgraph, key=lambda uri: (requirements.get(uri) != "essential", labels[uri], uri),
        )
        steps = [
            LearningPathStepResponse(
                step_number=index, skill_uri=uri, skill_label=labels[uri],
                relation_type=requirements.get(uri, "optional"),
                prerequisites=sorted(subgraph.predecessors(uri)),
            )
            for index, uri in enumerate(ordered, 1)
        ]
        return LearningPathResponse(
            target_occupation_uri=occupation, target_occupation_label=self.graph.occupations[occupation]["preferredLabel"],
            total_steps=len(steps), steps=steps, has_prerequisite_cycles=False,
        )

    def _get_primary_cluster(self, skill_uri: str) -> str:
        """Finds primary broader taxonomy cluster for a skill."""
        clusters = self.graph.get_taxonomy_cluster(skill_uri)
        return clusters[0] if clusters else "unclustered"

    def _apply_soft_fallback(
        self,
        sequence: list[str],
        levels: dict[str, int],
        essential_tier: set[str],
    ) -> list[str]:
        """Group by cluster within a topological level and essential tier."""
        return sorted(
            sequence,
            key=lambda uri: (uri not in essential_tier, levels[uri], self._get_primary_cluster(uri), uri),
        )
