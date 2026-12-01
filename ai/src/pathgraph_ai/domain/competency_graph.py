"""Four-layer Competency Graph architecture for PathGraph AI."""

from __future__ import annotations

import json
import logging
import math
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path
from typing import Any

import networkx as nx

from pathgraph_ai.domain.computing import (
    FULL_STACK, HISTORICAL_TRACKS, MOBILE_DEVELOPER, SCOPED_TRACKS, SOFTWARE_DEVELOPER, SPECIALIZATIONS,
    WEB_DEVELOPER, advisory_only_relationship,
    load_rows, merge_computing_skills, product_prerequisite,
)
from pathgraph_ai.domain.prerequisite_review import apply_reviews, has_independent_signals, load_hard_edge_signals
from pathgraph_ai.domain.prerequisites import (
    PrerequisiteValidationError,
    parse_prerequisites_csv,
)
from pathgraph_ai.settings import PACKAGE_DIR, settings

logger = logging.getLogger(__name__)


@dataclass(frozen=True)
class SkillRequirement:
    """Occupation requirement for a specific skill."""

    occupation_uri: str
    skill_uri: str
    relation_type: str  # 'essential' | 'optional'
    target_proficiency: float
    requirement_weight: float


class CompetencyGraph:
    """Multi-layer competency and curriculum dependency graph grounded in ESCO.

    Features:
    - 4 distinct NetworkX layers (Requirement, Taxonomy, Association, Prerequisite).
    - Internal integer indexing for graph traversal performance, with canonical URIs at boundaries.
    - Read-only helper queries for learning path recommendations.
    """

    def __init__(self) -> None:
        # Entities & Indexing
        self.occupations: dict[str, dict[str, Any]] = {}
        self.skills: dict[str, dict[str, Any]] = {}
        self.uri_to_int: dict[str, int] = {}
        self.int_to_uri: dict[int, str] = {}

        # 4 Separate Graph Layers
        self.requirement_graph = nx.DiGraph()  # Bipartite: occupation_uri -> skill_uri
        self.taxonomy_graph = nx.DiGraph()  # Skill hierarchy DAG: narrower_uri -> broader_uri
        self.association_graph = nx.Graph()  # Associative relations: skill_uri <-> skill_uri
        self.prerequisite_graph = nx.DiGraph()  # Strict prerequisite DAG: prereq_uri -> target_uri
        self.advisory_prerequisites = nx.DiGraph()

        # Prerequisite unknown tracking & precomputed depths
        self.unknown_prerequisite_skills: set[str] = set()
        self.prerequisite_depths: dict[str, int] = {}

        # Centrality: transitive downstream skill counts and log-impact scores
        # Impact(u) = 1.0 + ln(1 + |TransitiveDescendants(u) ∩ skills|)
        self.transitive_descendant_counts: dict[str, int] = {}
        self.unblocking_impact: dict[str, float] = {}

        self._is_frozen: bool = False
        self.include_inferred_prerequisites: bool | None = None
        self.input_sha256: dict[str, str] = {}
        self.computing_aliases: dict[str, str] = {}
        self.scoped_prerequisites: dict[str, nx.DiGraph] = {}
        self.scoped_advisory: dict[str, nx.DiGraph] = {}
        self.scoped_exclusions: dict[str, set[tuple[str, str]]] = {}
        self.scoped_demotions: dict[str, set[tuple[str, str]]] = {}
        self.r6a_demotions: dict[tuple[str, str], tuple[set[str], str]] = {}
        self.hard_edge_signals: dict[tuple[str, str, str], list[dict[str, str]]] = {}
        self.source_track_skills: dict[str, set[str]] = {}
        self.computing_profiles: dict[str, dict[str, int]] = {}
        self.occupation_tracks: dict[str, str] = {}
        self.first_language_defaults: dict[str, str] = {}
        self.curriculum_order: dict[str, set[tuple[str, str]]] = {}
        self.taxonomy_order: set[tuple[str, str]] = set()
        self.foundation_predecessors: set[str] = set()
        self.alternative_prerequisites: dict[str, dict[str, dict[str, dict[str, Any]]]] = {}

    @classmethod
    def from_processed_data(
        cls,
        processed_dir: Path,
        prerequisites_csv_path: Path,
        *,
        include_inferred_prerequisites: bool = True,
        include_curriculum_prerequisites: bool = False,
        computing_data_dir: Path | None = None,
        load_generated_evidence: bool = True,
    ) -> CompetencyGraph:
        """Build the four graph layers and enforce only admitted strict prerequisite edges.

        Computing serving admits only corroborated edges. The base graph keeps
        the historical inferred mode for analyses that use the legacy seed.
        """
        if not prerequisites_csv_path.is_file():
            raise FileNotFoundError(f"Prerequisite seed file not found: {prerequisites_csv_path}")
        graph = cls()
        # The historical inferred switch remains available on the base graph.
        include_inferred_prerequisites = include_inferred_prerequisites and computing_data_dir is None
        graph.include_inferred_prerequisites = include_inferred_prerequisites
        current_idx = 0

        def read_json(path: Path) -> Any:
            contents = path.read_bytes()
            graph.input_sha256[path.name] = sha256(contents).hexdigest()
            return json.loads(contents.decode("utf-8"))

        def register_entity(row: dict[str, Any], kind: str) -> str:
            nonlocal current_idx
            uri = row.get("conceptUri")
            if not isinstance(uri, str) or not uri.strip() or uri != uri.strip():
                raise ValueError(f"Invalid canonical identifier for {kind}: {uri!r}")
            if uri in graph.uri_to_int:
                raise ValueError(f"Duplicate canonical identifier for {kind}: {uri}")
            graph.uri_to_int[uri] = current_idx
            graph.int_to_uri[current_idx] = uri
            current_idx += 1
            return uri

        # 1. Load 96 Tier 1 Occupations
        occs_file = processed_dir / "occupations.json"
        occupations = read_json(occs_file)
        if computing_data_dir is not None:
            occupations.append({"conceptUri": FULL_STACK, "preferredLabel": "Full-Stack Developer",
                                "iscoGroup": "2513", "taxonomy": "overlay", "retired": True})
        for occ in occupations:
            uri = register_entity(occ, "occupation")
            graph.occupations[uri] = occ

            graph.requirement_graph.add_node(
                uri,
                node_id=graph.uri_to_int[uri],
                node_type="occupation",
                preferredLabel=occ.get("preferredLabel", ""),
                iscoGroup=occ.get("iscoGroup", ""),
            )

        # 2. Load 13,939 Unique Skills
        skills_file = processed_dir / "skills.json"
        skill_rows = read_json(skills_file)
        if computing_data_dir is not None:
            graph.computing_aliases = merge_computing_skills(skill_rows, computing_data_dir, graph.input_sha256)
        for skill in skill_rows:
            uri = register_entity(skill, "skill")
            graph.skills[uri] = skill

            idx = graph.uri_to_int[uri]
            versatility = float(skill.get("skill_versatility", 0.0))
            lbl = skill.get("preferredLabel", "")

            graph.requirement_graph.add_node(
                uri,
                node_id=idx,
                node_type="skill",
                preferredLabel=lbl,
                skill_versatility=versatility,
            )
            graph.taxonomy_graph.add_node(
                uri,
                node_id=idx,
                node_type="skill",
                preferredLabel=lbl,
            )
            graph.association_graph.add_node(
                uri,
                node_id=idx,
                node_type="skill",
                preferredLabel=lbl,
            )
            graph.prerequisite_graph.add_node(
                uri,
                node_id=idx,
                node_type="skill",
                preferredLabel=lbl,
                skill_versatility=versatility,
            )

        # 3. Layer 1: Occupation-Skill Requirements (G_req)
        req_file = processed_dir / "occupation_skill_edges.json"
        for edge in read_json(req_file):
            occ_uri = edge["occupationUri"]
            skill_uri = edge["skillUri"]
            rel_type = edge.get("relationType", "optional").strip().lower()
            if occ_uri not in graph.occupations or skill_uri not in graph.skills:
                raise ValueError(f"Unknown requirement endpoint: {occ_uri} -> {skill_uri}")
            if rel_type not in {"essential", "optional"}:
                raise ValueError(f"Invalid requirement relation {rel_type!r}: {occ_uri} -> {skill_uri}")
            previous = graph.requirement_graph.get_edge_data(occ_uri, skill_uri)
            if previous is not None:
                if previous["relation_type"] != rel_type:
                    raise ValueError(f"Conflicting requirement relations: {occ_uri} -> {skill_uri}")
                raise ValueError(f"Duplicate requirement relation: {occ_uri} -> {skill_uri}")

            target_p = (
                settings.essential_target_proficiency
                if rel_type == "essential"
                else settings.optional_target_proficiency
            )
            weight = (
                settings.essential_requirement_weight
                if rel_type == "essential"
                else settings.optional_requirement_weight
            )

            graph.requirement_graph.add_edge(
                occ_uri,
                skill_uri,
                relation_type=rel_type,
                esco_relation=rel_type,
                target_proficiency=target_p,
                requirement_weight=weight,
            )

        if computing_data_dir is not None:
            for uri, (_, esco_label, _) in SPECIALIZATIONS.items():
                if graph.occupations.get(uri, {}).get("preferredLabel") != esco_label:
                    raise ValueError(f"Missing or mismatched ESCO specialization: {uri} ({esco_label})")
            profiles = load_rows(computing_data_dir / "career_profiles.csv", graph.input_sha256)
            mobile = load_rows(PACKAGE_DIR / "data" / "mobile_curriculum.csv", graph.input_sha256)
            for track, target, source in (
                *((track, uri, uri) for uri, (_, _, track) in SPECIALIZATIONS.items()),
                ("full-stack", FULL_STACK, WEB_DEVELOPER),
            ):
                source_edges = graph.requirement_graph[source]
                if not source_edges:
                    raise ValueError(f"Missing ESCO requirements for curriculum source: {source}")
                graph.source_track_skills[track] = set(source_edges)
                if target != source:
                    for skill, evidence in source_edges.items():
                        graph.requirement_graph.add_edge(
                            target, skill, **{**evidence, "relation_type": "optional",
                                             "target_proficiency": settings.optional_target_proficiency,
                                             "requirement_weight": settings.optional_requirement_weight,
                                             "source_occupation": source, "source_relation": evidence["relation_type"]},
                        )

            profiles = [profile for profile in profiles if profile["occupation_id"] != MOBILE_DEVELOPER]
            profiles.extend({**row, "occupation_id": MOBILE_DEVELOPER, "track": "mobile"} for row in mobile)
            for profile in profiles:
                occupation = profile["occupation_id"]
                skill = graph.computing_aliases.get(profile["skill_id"], profile["skill_id"])
                relation = profile["relation"]
                rank = int(profile["rank"])
                level = float(profile["target_level"])
                if (
                    occupation not in graph.occupations or skill not in graph.skills
                    or relation not in {"essential", "optional"}
                    or rank < 1 or not 0 < level <= 1 or profile["provenance"] != "machine_authored"
                    or (occupation in SPECIALIZATIONS and profile["track"] != SPECIALIZATIONS[occupation][2])
                ):
                    raise ValueError(f"Invalid computing profile for {occupation} and {skill}")
                if graph.occupation_tracks.setdefault(occupation, profile["track"]) != profile["track"]:
                    raise ValueError(f"Inconsistent computing track for {occupation}")
                ranking = graph.computing_profiles.setdefault(occupation, {})
                if skill in ranking:
                    raise ValueError(f"Duplicate computing requirement: {occupation} and {skill}")
                ranking[skill] = rank
                previous = graph.requirement_graph.get_edge_data(occupation, skill)
                if previous is None or (relation == "essential" and previous["relation_type"] == "optional"):
                    graph.requirement_graph.add_edge(
                        occupation, skill, relation_type=relation, target_proficiency=level,
                        requirement_weight=(settings.essential_requirement_weight if relation == "essential"
                                            else settings.optional_requirement_weight),
                        computing_profile=True,
                    )
            for uri, (_, _, track) in SPECIALIZATIONS.items():
                if graph.occupation_tracks.get(uri) != track:
                    raise ValueError(f"Missing curriculum for ESCO specialization: {uri}")

        # 4. Layer 2: Taxonomy Hierarchy (G_tax)
        tax_file = processed_dir / "skill_hierarchy.json"
        if tax_file.exists():
            taxonomy_edges = read_json(tax_file)
            for edge in taxonomy_edges:
                concept_uri = edge["conceptUri"]
                broader_uri = edge["broaderUri"]
                for uri, kind in ((concept_uri, edge.get("conceptType")), (broader_uri, edge.get("broaderType"))):
                    if not isinstance(uri, str) or not uri.strip() or uri != uri.strip():
                        raise ValueError(f"Invalid canonical identifier for taxonomy: {uri!r}")
                    if uri in graph.occupations:
                        raise ValueError(f"Occupation used as taxonomy endpoint: {uri}")
                    if kind == "KnowledgeSkillCompetence" and uri not in graph.skills:
                        raise ValueError(f"Unknown taxonomy skill: {uri}")
                if graph.taxonomy_graph.has_edge(concept_uri, broader_uri):
                    raise ValueError(f"Duplicate taxonomy relation: {concept_uri} -> {broader_uri}")
                if broader_uri not in graph.uri_to_int:
                    graph.uri_to_int[broader_uri] = current_idx
                    graph.int_to_uri[current_idx] = broader_uri
                    current_idx += 1

                graph.taxonomy_graph.add_node(
                    broader_uri,
                    node_id=graph.uri_to_int[broader_uri],
                    node_type=edge.get("broaderType", "SkillGroup"),
                    preferredLabel=edge.get("broaderLabel", ""),
                )
                graph.taxonomy_graph.add_edge(
                    concept_uri,
                    broader_uri,
                    concept_type=edge.get("conceptType", ""),
                    broader_type=edge.get("broaderType", ""),
                )
            for uri in graph.taxonomy_graph:
                if uri not in graph.uri_to_int:
                    raise ValueError(f"Unregistered taxonomy endpoint: {uri}")

        # 5. Layer 3: Skill Associations (G_assoc)
        assoc_file = processed_dir / "skill_associations.json"
        if assoc_file.exists():
            for edge in read_json(assoc_file):
                u = edge["originalSkillUri"]
                v = edge["relatedSkillUri"]
                rel_type = edge.get("relationType", "optional")
                if u not in graph.skills or v not in graph.skills:
                    raise ValueError(f"Unknown association endpoint: {u} <-> {v}")
                if graph.association_graph.has_edge(u, v):
                    raise ValueError(f"Duplicate association relation: {u} <-> {v}")
                graph.association_graph.add_edge(u, v, relation_type=rel_type)

        # 6. Layer 4: Prerequisite Dependencies (G_prereq)
        seed_contents = prerequisites_csv_path.read_bytes()
        prereq_edges = parse_prerequisites_csv(seed_contents, set(graph.skills), prerequisites_csv_path)
        if not prereq_edges:
            raise PrerequisiteValidationError(f"Seed file contains no prerequisite rows: {prerequisites_csv_path}")
        graph.input_sha256["prerequisites.csv"] = sha256(seed_contents).hexdigest()
        edges = {(e.prerequisite_skill_uri, e.target_skill_uri): e for e in prereq_edges}
        if include_curriculum_prerequisites:
            curriculum_path = PACKAGE_DIR / "data" / "curriculum_prerequisites.csv"
            curriculum_contents = curriculum_path.read_bytes()
            graph.input_sha256[curriculum_path.name] = sha256(curriculum_contents).hexdigest()
            for edge in parse_prerequisites_csv(curriculum_contents, set(graph.skills), curriculum_path):
                pair = (edge.prerequisite_skill_uri, edge.target_skill_uri)
                previous = edges.get(pair)
                if previous is None or previous.provenance.casefold() == "inferred":
                    reverse = edges.get(pair[::-1])
                    if reverse and (include_inferred_prerequisites or reverse.provenance.casefold() != "inferred"):
                        raise PrerequisiteValidationError(f"Conflicting seed and curriculum directions for {pair}")
                    edges[pair] = edge
        for e in edges.values():
            provenance = e.provenance.casefold()
            reviewed = provenance in {"manual", "validated"} and e.reviewer and e.evidence_source
            inferred_allowed = include_inferred_prerequisites and provenance == "inferred"
            if e.relation_type == "recommended":
                graph.advisory_prerequisites.add_edge(
                    e.prerequisite_skill_uri, e.target_skill_uri,
                    confidence=e.confidence, provenance=e.provenance, evidence_source=e.evidence_source,
                    reviewer=e.reviewer, notes=e.notes, edge_tier="T3",
                )
                continue
            if not (reviewed or inferred_allowed):
                if computing_data_dir is not None and provenance == "inferred":
                    graph.advisory_prerequisites.add_edge(
                        e.prerequisite_skill_uri, e.target_skill_uri, edge_tier="T2",
                        provenance="machine_authored", notes=e.notes, evidence_source=e.evidence_source, confidence=e.confidence,
                    )
                continue
            graph.prerequisite_graph.add_edge(
                e.prerequisite_skill_uri,
                e.target_skill_uri,
                relation_type=e.relation_type,
                provenance=e.provenance,
                confidence=e.confidence,
                evidence_source=e.evidence_source,
                reviewer=e.reviewer,
                notes=e.notes,
                edge_tier="T0" if reviewed else "T2",
            )
        if computing_data_dir is not None:
            graph._load_computing_prerequisites(computing_data_dir)
            if load_generated_evidence:
                graph._load_generated_prerequisites(computing_data_dir)
                graph._load_alternative_prerequisites(computing_data_dir)
                graph._load_curriculum_order(computing_data_dir)
                graph._load_two_track_prerequisites(computing_data_dir)

        admitted = graph.prerequisite_graph.number_of_edges()
        logger.info(
            "prerequisite_edges_loaded",
            extra={
                "admitted_count": admitted,
                "excluded_count": len(edges) - admitted,
                "include_inferred_prerequisites": include_inferred_prerequisites,
            },
        )
        is_acyclic, cycles = graph.check_prerequisite_acyclicity()
        if not is_acyclic:
            raise PrerequisiteValidationError(f"Strict prerequisite cycle detected: {cycles}")

        # 7. Identify skills with unknown prerequisite status
        active_prereq_nodes = {
            n
            for n, d in graph.prerequisite_graph.degree()
            if d > 0
        }
        for s_uri in graph.skills:
            if s_uri not in active_prereq_nodes:
                graph.unknown_prerequisite_skills.add(s_uri)
                graph.prerequisite_graph.nodes[s_uri]["prerequisites_unknown"] = True
            else:
                graph.prerequisite_graph.nodes[s_uri]["prerequisites_unknown"] = False

        # 8. Precompute depths in prerequisite DAG
        if active_prereq_nodes:
            sub = graph.prerequisite_graph.subgraph(active_prereq_nodes)
            for n in nx.topological_sort(sub):
                preds = list(sub.predecessors(n))
                if not preds:
                    graph.prerequisite_depths[n] = 0
                else:
                    graph.prerequisite_depths[n] = 1 + max(graph.prerequisite_depths[p] for p in preds)

        # 9. Precompute transitive descendant counts & unblocking impact scores
        #    Scoped only to skill nodes so occupation nodes don't pollute the metric.
        #    Impact(u) = 1.0 + ln(1 + |TransitiveDescendants(u)|)
        #    O(N²) in the worst case over the prerequisite graph, but N ≈ 125 curated
        #    prerequisite edges, making this negligible compared to graph load time.
        for s_uri in graph.skills:
            count = len(nx.descendants(graph.prerequisite_graph, s_uri)) if s_uri in active_prereq_nodes else 0
            graph.transitive_descendant_counts[s_uri] = count
            graph.unblocking_impact[s_uri] = round(1.0 + math.log(1.0 + count), 4)

        graph._is_frozen = True
        return graph

    def _load_computing_prerequisites(self, directory: Path) -> None:
        from pathgraph_ai.adapters.lexical_resolver import LexicalResolver

        rows = load_rows(directory / "prerequisite_evidence.csv", self.input_sha256)
        resolver = LexicalResolver(self.skills)
        candidates: dict[tuple[str, str], dict[str, Any]] = {}
        for row in rows:
            u = resolver.resolve(row["prerequisite"], allow_fuzzy=False).skill_uri
            v = resolver.resolve(row["target"], allow_fuzzy=False).skill_uri
            rationale = row["rationale"]
            sources = tuple(source for source in (row["source_1"], row["source_2"]) if source)
            if (
                not u or not v or u == v or (u, v) in candidates
                or not 0 < len(rationale) <= 140 or row["provenance"] != "machine_authored"
                or len(sources) == 2 and sources[0].split("/")[2] == sources[1].split("/")[2]
            ):
                raise PrerequisiteValidationError(f"Invalid computing edge: {row}")
            tier = "T1" if len(sources) == 2 else "T2"
            candidates[u, v] = {
                "edge_tier": tier, "provenance": "machine_authored", "notes": rationale,
                "confidence": 0.5 if tier == "T2" else 0.75,
                "evidence_source": sources[0] if sources else "machine_authored:pedagogical_order",
                "evidence_sources": sources,
            }

        hard = self.prerequisite_graph
        new_hard = {
            pair: evidence for pair, evidence in candidates.items()
            if evidence["edge_tier"] <= settings.edge_min_tier and not hard.has_edge(*pair)
        }
        hard.add_edges_from((u, v, evidence) for (u, v), evidence in new_hard.items())
        active = hard.subgraph([node for node, degree in hard.degree() if degree])
        if not nx.is_directed_acyclic_graph(active):
            raise PrerequisiteValidationError("Computing prerequisites introduce a strict cycle.")
        reduced = nx.transitive_reduction(active)
        hard.remove_edges_from(pair for pair in new_hard if not reduced.has_edge(*pair))

        for (u, v), evidence in candidates.items():
            if not hard.has_edge(u, v) and evidence["edge_tier"] > settings.edge_min_tier:
                self.advisory_prerequisites.add_edge(u, v, **evidence)

    def _load_generated_prerequisites(self, directory: Path) -> None:
        # Prefer the generated, reduced evidence over conflicting legacy T2 candidates.
        self.advisory_prerequisites.remove_edges_from([
            (u, v) for u, v, data in self.advisory_prerequisites.edges(data=True) if data["edge_tier"] == "T2"
        ])
        structural = nx.DiGraph(self.prerequisite_graph.edges())
        structural.add_edges_from(
            (u, v) for u, v, evidence in self.advisory_prerequisites.edges(data=True)
            if evidence["edge_tier"] == "T1"
        )
        for row in load_rows(directory / "generated_prerequisites.csv", self.input_sha256):
            u, v = row["prerequisite"], row["target"]
            tier = row["tier"]
            if (
                u not in self.skills or v not in self.skills or u == v or structural.has_edge(u, v)
                or row["provenance"] != "machine_authored" or not 0 < len(row["rationale"]) <= 140
                or tier not in {"T1", "T2"} or not row["signal_1"]
                or (tier == "T1" and (not row["signal_2"] or row["signal_1"] == row["signal_2"]))
            ):
                raise PrerequisiteValidationError(f"Invalid prerequisite evidence: {u} -> {v}")
            structural.add_edge(u, v)
            graph = self.prerequisite_graph if tier <= settings.edge_min_tier else self.advisory_prerequisites
            graph.add_edge(
                u, v, edge_tier=tier, provenance=row["provenance"], notes=row["rationale"],
                evidence_source=row["signal_1"], evidence_sources=tuple(filter(None, (row["signal_1"], row["signal_2"]))),
                confidence=0.75 if tier == "T1" else 0.5,
            )
        if not nx.is_directed_acyclic_graph(structural):
            raise PrerequisiteValidationError("Generated prerequisite graph contains a cycle.")

    def _load_alternative_prerequisites(self, directory: Path) -> None:
        from pathgraph_ai.adapters.lexical_resolver import LexicalResolver

        resolver = LexicalResolver(self.skills)
        topology = nx.DiGraph(self.prerequisite_graph.edges())
        topology.add_edges_from(
            (u, v) for u, v, evidence in self.advisory_prerequisites.edges(data=True) if evidence["edge_tier"] == "T2"
        )
        identities: dict[str, tuple[str, str]] = {}
        for row in load_rows(directory / "prerequisite_alternatives.csv", self.input_sha256):
            group, tier = row["group_id"], row["tier"]
            u = resolver.resolve(row["prerequisite"], allow_fuzzy=False).skill_uri
            v = resolver.resolve(row["target"], allow_fuzzy=False).skill_uri
            if (
                not u or not v or u == v or not group or not 0 < len(row["rationale"]) <= 140
                or tier not in {"T1", "T2"} or not row["signal_1"]
                or (tier == "T1" and (not row["signal_2"] or row["signal_1"] == row["signal_2"]))
                or identities.setdefault(group, (v, tier)) != (v, tier)
            ):
                raise PrerequisiteValidationError(f"Invalid alternative prerequisite: {group}")
            members = self.alternative_prerequisites.setdefault(v, {}).setdefault(group, {})
            if u in members or self.prerequisite_graph.has_edge(u, v):
                raise PrerequisiteValidationError(f"Duplicated or required alternative member: {group}")
            members[u] = {
                "edge_tier": tier, "provenance": "machine_authored", "notes": row["rationale"],
                "evidence_sources": tuple(filter(None, (row["signal_1"], row["signal_2"]))),
            }
            topology.add_edge(u, v)
        if any(len(self.alternative_prerequisites[v][group]) < 2 for group, (v, _) in identities.items()):
            raise PrerequisiteValidationError("Each prerequisite group needs multiple alternatives.")
        if not nx.is_directed_acyclic_graph(topology):
            raise PrerequisiteValidationError("Alternative prerequisite graph contains a cycle.")

    def _load_curriculum_order(self, directory: Path) -> None:
        from pathgraph_ai.adapters.lexical_resolver import LexicalResolver

        resolver = LexicalResolver(self.skills)
        for row in load_rows(directory / "first_language_defaults.csv", self.input_sha256):
            uri = resolver.resolve(row["prerequisite"], allow_fuzzy=False).skill_uri
            if not uri or row["track"] in self.first_language_defaults:
                raise PrerequisiteValidationError("Invalid default first language.")
            if any(
                uri not in members for groups in self.alternative_prerequisites.values()
                for group, members in groups.items() if group.startswith("first-language-")
            ):
                raise PrerequisiteValidationError("Default first language is missing from a group.")
            self.first_language_defaults[row["track"]] = uri

        for row in load_rows(directory / "curriculum_order.csv", self.input_sha256):
            earlier, later = (resolver.resolve(row[name], allow_fuzzy=False).skill_uri for name in ("earlier", "later"))
            if not earlier or not later or earlier == later:
                raise PrerequisiteValidationError("Invalid curriculum ordering pair.")
            self.curriculum_order.setdefault(row["track"], set()).add((earlier, later))
        # Historical demotions retain teaching order when both endpoints are already in the plan.
        demotions = directory / "r6a_demotions.csv"
        if demotions.is_file():
            for row in load_rows(demotions, self.input_sha256):
                pair = row["prerequisite_id"], row["dependent_id"]
                tracks = set(row["tracks"].split("|"))
                if (pair[0] == pair[1] or not all(uri in self.skills for uri in pair)
                        or pair in self.r6a_demotions or not tracks <= {"ai", "full-stack"}
                        or not row["reason"].strip()):
                    raise PrerequisiteValidationError(f"Invalid R6A demotion: {row}")
                self.r6a_demotions[pair] = tracks, row["reason"]
        shared_order = self.curriculum_order.pop("featured", set()) | self.r6a_demotions.keys()
        for track in {"ai"} | HISTORICAL_TRACKS:
            self.curriculum_order.setdefault(track, set()).update(shared_order)
        full_stack_order = self.curriculum_order.get("full-stack", set())
        self.curriculum_order["full-stack-django"] = full_stack_order | self.curriculum_order.get("full-stack-django", set())
        self.taxonomy_order = {
            (broader, narrower) for narrower, broader in self.taxonomy_graph.edges()
            if broader in self.skills and narrower in self.skills
        }
        self.foundation_predecessors = {child for _, child in self.taxonomy_order}
        self.foundation_predecessors.update(
            child for pairs in self.curriculum_order.values() for _, child in pairs
        )

    def _load_two_track_prerequisites(self, directory: Path) -> None:
        from urllib.parse import urlsplit

        from pathgraph_ai.adapters.lexical_resolver import LexicalResolver

        load_hard_edge_signals(self, directory / "hard-edge-signals.csv")
        source = directory / "two_track_prerequisites.csv"
        if source.is_file():
            resolver = LexicalResolver(self.skills)
            for row in load_rows(source, self.input_sha256):
                track = row["track"]
                u, v = (resolver.resolve(row[key], allow_fuzzy=False).skill_uri
                        for key in ("prerequisite", "dependent"))
                sources = tuple(filter(None, (row["source_1"], row["source_2"])))
                urls = [urlsplit(url) for url in sources]
                rationale, tier = row["rationale"], row.get("tier") or "T1"
                if (
                    track not in {"ai", "full-stack"} or not u or not v or u == v
                    or tier not in {"T1", "T2"} or not 0 < len(rationale) <= 140
                    or any(url.scheme != "https" or not url.hostname for url in urls)
                    or not (urls or self.hard_edge_signals.get((track, u, v)))
                ):
                    raise PrerequisiteValidationError(f"Invalid scoped prerequisite: {row}")
                hard = self.scoped_prerequisites.setdefault(track, nx.DiGraph())
                advisory = self.scoped_advisory.setdefault(track, nx.DiGraph())
                shared = self.prerequisite_graph.get_edge_data(u, v)
                # An existing hard edge can receive scoped corroboration while retaining its original tier.
                if shared and (tier != "T1" or shared["evidence_source"] not in sources):
                    raise PrerequisiteValidationError(f"Scoped evidence conflicts with a shared edge: {track}: {u} -> {v}")
                if hard.has_edge(u, v) or advisory.has_edge(u, v):
                    raise PrerequisiteValidationError(f"Duplicate scoped prerequisite: {track}: {u} -> {v}")
                if shared:
                    tier = shared["edge_tier"]
                graph = hard if tier in {"T0", "T1"} else advisory
                graph.add_edge(u, v, edge_tier=tier, provenance="machine_authored",
                               notes=rationale, evidence_sources=sources,
                               evidence_source=sources[0] if sources else "hard-edge-signals.csv")

        audit = directory / "review_sheet_exclusions.csv"
        if audit.is_file():
            for row in load_rows(audit, self.input_sha256):
                if row["track"] in {"ai", "full-stack"}:
                    u, v = row["prerequisite_id"], row["dependent_id"]
                    if u not in self.skills or v not in self.skills or not row["reason"].strip():
                        raise PrerequisiteValidationError(f"Invalid track review exclusion: {u} -> {v}")
                    track = row["track"]
                    self.scoped_exclusions.setdefault(track, set()).add((u, v))
                    for scoped in (self.scoped_prerequisites, self.scoped_advisory):
                        if track in scoped and scoped[track].has_edge(u, v):
                            scoped[track].remove_edge(u, v)
        for track in ("ai", "full-stack"):
            hard = self.scoped_prerequisites.setdefault(track, nx.DiGraph())
            advisory = self.scoped_advisory.setdefault(track, nx.DiGraph())
            shared = self.prerequisite_graph
            audited_exclusions = set(self.scoped_exclusions.get(track, ()))
            for u, v in set(hard.edges()) | set(shared.edges()):
                evidence = hard.get_edge_data(u, v) or shared[u][v]
                exercise = hard.has_edge(u, v) and track == "full-stack" and v == "pg:skill/docker"
                weak = not has_independent_signals(self.hard_edge_signals.get((track, u, v), ()))
                # A tool or vendor implementation may contextualise a lesson, but cannot block it.
                if (weak or product_prerequisite(self.skills[u])
                        or (advisory_only_relationship(self.skills[u], self.skills[v]) and not exercise)):
                    if hard.has_edge(u, v):
                        hard.remove_edge(u, v)
                    if shared.has_edge(u, v):
                        self.scoped_demotions.setdefault(track, set()).add((u, v))
                    if (u, v) not in audited_exclusions:
                        advisory.add_edge(u, v, **{**evidence, "edge_tier": "T2"})
        apply_reviews(self, directory / "review_verdicts.csv")
        # Reuse generic edges corroborated in both reviewed curricula. Other shared
        # edges remain advice until their applicability to these pathways is verified.
        reviewed = {
            (u, v) for scope, u, v in self.hard_edge_signals if scope == "ai"
            and u in self.hard_predecessors(v, "ai") and u in self.hard_predecessors(v, "full-stack")
            and not product_prerequisite(self.skills[u])
            and not advisory_only_relationship(self.skills[u], self.skills[v])
        }
        track = SPECIALIZATIONS[MOBILE_DEVELOPER][2]
        relevant = self.source_track_skills[track] | self.computing_profiles[MOBILE_DEVELOPER].keys()
        pairs = {(u, v) for u, v in reviewed if u in relevant and v in relevant}
        scoped = self.scoped_prerequisites.setdefault(track, nx.DiGraph())
        scoped.add_edges_from((u, v, self.hard_predecessors(v, "ai")[u]) for u, v in sorted(pairs))
        demoted = set(self.prerequisite_graph.edges()) - pairs
        self.scoped_demotions[track] = demoted
        advisory = self.scoped_advisory.setdefault(track, nx.DiGraph())
        advisory.add_edges_from((u, v, {**self.prerequisite_graph[u][v], "edge_tier": "T2"})
                                for u, v in sorted(demoted))
        for u, v in pairs:
            self.hard_edge_signals[track, u, v] = self.hard_edge_signals["ai", u, v]
        self.first_language_defaults[track] = self.computing_aliases["pg:skill/java"]

        self._load_software_prerequisites()
        for occupation in (MOBILE_DEVELOPER, SOFTWARE_DEVELOPER):
            _, _, active_track = SPECIALIZATIONS[occupation]
            relevant = self.source_track_skills[active_track] | self.computing_profiles[occupation].keys()
            advisory = self.scoped_advisory.setdefault(active_track, nx.DiGraph())
            for row in load_rows(PACKAGE_DIR / "data" / f"{active_track}_advisory.csv", self.input_sha256):
                u, v = (self.computing_aliases.get(row[key], row[key]) for key in ("earlier", "later"))
                if u not in relevant or v not in relevant or u == v or not row["rationale"]:
                    raise PrerequisiteValidationError(f"Invalid {active_track} recommendation: {row}")
                advisory.add_edge(u, v, edge_tier="T2", provenance="machine_authored",
                                  evidence_source=row["source"], notes=row["rationale"])
                self.curriculum_order.setdefault(active_track, set()).add((u, v))
        for track in sorted(self.scoped_prerequisites.keys() | self.scoped_exclusions.keys()):
            topology = nx.DiGraph()
            topology.add_edges_from(
                (u, v) for v in self.skills for u in self.hard_predecessors(v, track)
            )
            topology.add_edges_from(
                (u, v) for v, groups in self.alternative_prerequisites.items()
                for group in groups for u in self.alternative_members(v, group, track)
                if self.alternative_members(v, group, track)[u]["edge_tier"] <= settings.edge_min_tier
            )
            if not nx.is_directed_acyclic_graph(topology):
                raise PrerequisiteValidationError(f"Scoped prerequisites introduce a cycle: {track}")

    def _load_software_prerequisites(self) -> None:
        track = SPECIALIZATIONS[SOFTWARE_DEVELOPER][2]
        load_hard_edge_signals(self, PACKAGE_DIR / "data" / "software_hard_edge_signals.csv", allowed_tracks={track})
        relevant = self.source_track_skills[track] | self.computing_profiles[SOFTWARE_DEVELOPER].keys()
        hard = self.scoped_prerequisites.setdefault(track, nx.DiGraph())
        advisory = self.scoped_advisory.setdefault(track, nx.DiGraph())
        demoted = self.scoped_demotions.setdefault(track, set())
        for u, v, edge in self.prerequisite_graph.edges(data=True):
            signals = self.hard_edge_signals.get(("full-stack", u, v), ())
            # Reuse corroborated generic foundations shared by both curricula.
            if (u in relevant and v in relevant and u in self.hard_predecessors(v, "full-stack")
                    and has_independent_signals(signals) and not product_prerequisite(self.skills[u])
                    and not advisory_only_relationship(self.skills[u], self.skills[v])):
                hard.add_edge(u, v, **edge)
                self.hard_edge_signals[track, u, v] = signals
            else:
                demoted.add((u, v))
                advisory.add_edge(u, v, **{**edge, "edge_tier": "T2"})

    @staticmethod
    def _scope(track: str) -> str:
        return "full-stack" if track == "full-stack-django" else track

    def scoped_predecessors(self, skill: str, track: str) -> dict[str, dict[str, Any]]:
        scoped = self.scoped_prerequisites.get(self._scope(track))
        return {
            u: edge for u, edge in scoped.pred.get(skill, {}).items()
            if edge["edge_tier"] <= settings.edge_min_tier
        } if scoped is not None else {}

    def hard_predecessors(self, skill: str, track: str) -> dict[str, dict[str, Any]]:
        scope = self._scope(track)
        excluded = self.scoped_exclusions.get(scope, set()) | self.scoped_demotions.get(scope, set())
        shared = {u: edge for u, edge in self.prerequisite_graph.pred.get(skill, {}).items()
                  if (u, skill) not in excluded}
        return {**shared, **self.scoped_predecessors(skill, track)}

    def advisory_predecessors(self, skill: str, track: str) -> dict[str, dict[str, Any]]:
        scope = self._scope(track)
        scoped = self.scoped_advisory.get(scope)
        excluded = self.scoped_exclusions.get(scope, ())
        shared = {u: edge for u, edge in self.advisory_prerequisites.pred.get(skill, {}).items()
                  if (u, skill) not in excluded}
        return {**shared, **(scoped.pred.get(skill, {}) if scoped is not None else {})}

    def alternative_members(self, target: str, group: str, track: str) -> dict[str, dict[str, Any]]:
        members = self.alternative_prerequisites[target][group]
        if track in ({"ai"} | HISTORICAL_TRACKS) and group.startswith("first-language-"):
            members = {uri: evidence for uri, evidence in members.items()
                       if uri != self.computing_aliases.get("pg:skill/c-sharp")}
        if track in SCOPED_TRACKS:
            scope = self._scope(track)
            if any(product_prerequisite(self.skills[uri])
                   or not has_independent_signals(self.hard_edge_signals.get((scope, uri, target), ()))
                   for uri in members):
                # Keep the choices available for practice when the group cannot constrain eligibility.
                return {uri: {**evidence, "edge_tier": "T2"} for uri, evidence in members.items()}
        return members

    def select_alternatives(
        self, target: str, known: set[str], track: str = "",
    ) -> list[tuple[str, str, dict[str, Any]]]:
        """Choose one known member if possible, otherwise a stable default, for each group."""
        result = []
        for group in sorted(self.alternative_prerequisites.get(target, {})):
            members = self.alternative_members(target, group, track)
            eligible = known.intersection(members) or members.keys()
            default = self.first_language_defaults.get(track) if group.startswith("first-language-") else None
            selected = default if default in eligible else min(eligible)
            result.append((group, selected, members[selected]))
        return result

    def effective_prerequisites(self, target: str, known: set[str], track: str = "") -> set[str]:
        return self.hard_predecessors(target, track).keys() | {
            member for _, member, evidence in self.select_alternatives(target, known, track)
            if evidence["edge_tier"] <= settings.edge_min_tier
        }

    def get_occupation(self, uri: str) -> dict[str, Any] | None:
        return self.occupations.get(uri)

    def get_skill(self, uri: str) -> dict[str, Any] | None:
        return self.skills.get(uri)

    def get_occupation_requirements(self, occupation_uri: str) -> list[SkillRequirement]:
        """Returns all skill requirements for the specified occupation target."""
        if occupation_uri not in self.requirement_graph:
            return []

        requirements: list[SkillRequirement] = []
        for _, skill_uri, data in self.requirement_graph.out_edges(occupation_uri, data=True):
            requirements.append(
                SkillRequirement(
                    occupation_uri=occupation_uri,
                    skill_uri=skill_uri,
                    relation_type=data.get("relation_type", "optional"),
                    target_proficiency=data.get("target_proficiency", 0.50),
                    requirement_weight=data.get("requirement_weight", 0.40),
                )
            )
        return requirements

    def get_prerequisites(self, skill_uri: str, transitive: bool = False) -> set[str]:
        """Returns direct or transitive ancestors (prerequisites) for a skill."""
        if skill_uri not in self.prerequisite_graph:
            return set()
        if transitive:
            return nx.ancestors(self.prerequisite_graph, skill_uri)
        return set(self.prerequisite_graph.predecessors(skill_uri))

    def get_unmet_prerequisites(
        self, skill_uri: str, satisfied_skill_uris: set[str], track: str = "",
    ) -> set[str]:
        """Collect required ancestors, stopping at each already satisfied prerequisite."""
        unmet: set[str] = set()
        pending = list(self.effective_prerequisites(skill_uri, satisfied_skill_uris, track))
        while pending:
            uri = pending.pop()
            if uri in satisfied_skill_uris or uri in unmet:
                continue
            if uri not in self.skills:
                raise PrerequisiteValidationError(f"Unknown prerequisite skill '{uri}' for '{skill_uri}'")
            unmet.add(uri)
            pending.extend(self.effective_prerequisites(uri, satisfied_skill_uris, track))
        return unmet

    def get_dependents(self, skill_uri: str, transitive: bool = False) -> set[str]:
        """Returns direct or transitive descendants (dependents) unlocked by a skill."""
        if skill_uri not in self.prerequisite_graph:
            return set()
        if transitive:
            return nx.descendants(self.prerequisite_graph, skill_uri)
        return set(self.prerequisite_graph.successors(skill_uri))

    def get_prerequisite_depth(self, skill_uri: str) -> int:
        """Returns the prerequisite depth of a skill (0 for roots or unknown)."""
        return self.prerequisite_depths.get(skill_uri, 0)

    def get_transitive_descendant_count(self, skill_uri: str) -> int:
        """Returns the number of transitive downstream skills in the prerequisite graph."""
        return self.transitive_descendant_counts.get(skill_uri, 0)

    def get_unblocking_impact(self, skill_uri: str) -> float:
        """Returns the logarithmic unblocking centrality: 1.0 + ln(1 + |descendants|).

        Foundational bottleneck skills with many transitive descendants receive
        higher impact scores, prioritising them in gap analysis and path generation.
        Minimum value is 1.0 (skill with no descendants).
        """
        return self.unblocking_impact.get(skill_uri, 1.0)

    def get_prerequisite_impact(self, skill_uri: str) -> float:
        """Alias for get_unblocking_impact conforming to ACE graph metrics interface."""
        return self.get_unblocking_impact(skill_uri)

    def get_taxonomy_cluster(self, skill_uri: str) -> list[str]:
        """Return broader taxonomy nodes, nearest first with deterministic URI ties."""
        if skill_uri not in self.taxonomy_graph:
            return []
        distances = nx.single_source_shortest_path_length(self.taxonomy_graph, skill_uri)
        del distances[skill_uri]
        return sorted(distances, key=lambda uri: (distances[uri], uri))

    def get_taxonomy_siblings(self, skill_uri: str) -> set[str]:
        """Returns skills sharing immediate broader parents in the taxonomy."""
        if skill_uri not in self.taxonomy_graph:
            return set()
        parents = set(self.taxonomy_graph.successors(skill_uri))
        siblings: set[str] = set()
        for p in parents:
            for child in self.taxonomy_graph.predecessors(p):
                if child != skill_uri and child in self.skills:
                    siblings.add(child)
        return siblings

    def get_associations(self, skill_uri: str) -> set[str]:
        """Returns associated skills in the association graph."""
        if skill_uri not in self.association_graph:
            return set()
        return set(self.association_graph.neighbors(skill_uri))

    def is_prerequisite_satisfied(self, skill_uri: str, learner_skill_uris: set[str]) -> bool:
        """Checks if all immediate prerequisites for a skill are present in learner skills."""
        direct_prereqs = self.get_prerequisites(skill_uri, transitive=False)
        if not direct_prereqs:
            return True
        return direct_prereqs.issubset(learner_skill_uris)

    def is_prerequisites_unknown(self, skill_uri: str) -> bool:
        """Returns True if the skill has no documented prerequisite edges."""
        return skill_uri in self.unknown_prerequisite_skills

    def check_prerequisite_acyclicity(self) -> tuple[bool, list[list[str]]]:
        """Verifies that the prerequisite layer is a DAG.

        On failure, returns False and the cyclic strongly connected components,
        including any self-loops.
        """
        is_dag = nx.is_directed_acyclic_graph(self.prerequisite_graph)
        if is_dag:
            return True, []

        sccs = sorted(
            sorted(c)
            for c in nx.strongly_connected_components(self.prerequisite_graph)
            if len(c) > 1 or any(self.prerequisite_graph.has_edge(uri, uri) for uri in c)
        )
        return False, sccs
