"""Fact-based templated reasoning and explanation fidelity verification."""

from __future__ import annotations

from typing import Any

from pathgraph_ai.api.schemas import ReasonCode
from pathgraph_ai.domain.competency_graph import CompetencyGraph

def generate_skill_explanation(
    skill_uri: str,
    skill_label: str,
    is_directly_required: bool,
    relation_type: str | None,
    gap: float,
    dependent_label: str | None,
    all_prereqs_met: bool,
    reuse_level: str | None,
    relevance: float,
    versatility: float,
    high_relevance_threshold: float = 0.70,
    high_demand_threshold: float = 0.50,
    *,
    proficiency: float | None = None,
    evidence_source: str | None = None,
) -> tuple[str, list[ReasonCode]]:
    """Builds a deterministic fact-based explanation string and assigns contract reason codes."""
    codes: list[ReasonCode] = []

    # Reason codes assignment
    if is_directly_required:
        codes.append(ReasonCode.REQUIRED_BY_TARGET)
    else:
        codes.append(ReasonCode.STEPPING_STONE)

    if gap > 1e-4:
        codes.append(ReasonCode.MASTERY_GAP)

    if all_prereqs_met:
        codes.append(ReasonCode.PREREQ_SATISFIED)

    if reuse_level in ("transversal", "cross-sector"):
        codes.append(ReasonCode.TRANSVERSAL_FOUNDATION)

    if relevance >= high_relevance_threshold:
        codes.append(ReasonCode.HIGH_RELEVANCE)

    if versatility >= high_demand_threshold:
        codes.append(ReasonCode.HIGH_DEMAND)

    # Ensure at least one code is present
    if not codes:
        codes.append(ReasonCode.REQUIRED_BY_TARGET if is_directly_required else ReasonCode.STEPPING_STONE)

    source_desc = "an assessment-derived" if evidence_source == "assessment" else "a self-reported"
    if gap > 1e-4 and proficiency is None:
        detail = (
            ". Recognised in the CV. Proficiency is unknown. Assess this skill to confirm the gap."
            if evidence_source in {"cv", "cv_mention"}
            else ". Proficiency is unknown. Assess this skill to confirm the gap."
        )
    elif evidence_source == "assumed_known_confirm":
        detail = f" with a gap of {gap:.2f}. Confirm your provisionally recorded skill level."
    elif gap > 1e-4:
        detail = f" with a gap of {gap:.2f} based on {source_desc} proficiency of {proficiency:.2f}."
    else:
        detail = f". Current proficiency meets the target ({source_desc} {proficiency:.2f})." if proficiency is not None else ". Current proficiency meets the target."

    if is_directly_required:
        rel_str = relation_type or "essential"
        reason = f"Directly required by target occupation as an {rel_str} competency{detail}"
    else:
        dep_str = dependent_label or "target skills"
        reason = f"Foundational prerequisite required to unlock '{dep_str}'{detail}"

    return reason, codes


def verify_explanation_fidelity(
    item_payload: dict[str, Any],
    graph: CompetencyGraph,
    occupation_uri: str,
) -> tuple[bool, str]:
    """Check graph-backed role claims and structured fields in a generated explanation."""
    s_uri = item_payload.get("skill_id")
    if not s_uri or s_uri not in graph.skills:
        return False, f"Skill {s_uri} does not exist in graph"

    skill_info = graph.skills[s_uri]
    codes = set(item_payload.get("reason_codes", []))
    reason = item_payload.get("reason", "")
    gap = float(item_payload.get("gap", 0.0))
    demand = float(item_payload.get("demand", 0.0))

    # 1. Directly required vs Stepping stone
    is_direct = ReasonCode.REQUIRED_BY_TARGET.value in codes
    is_stepping_stone = ReasonCode.STEPPING_STONE.value in codes
    if is_direct == is_stepping_stone:
        return False, "Explanation must identify one curriculum role"

    if is_direct:
        relation = graph.requirement_graph.get_edge_data(occupation_uri, s_uri, {}).get("relation_type")
        if relation not in {"essential", "optional"} or not reason.startswith(
            f"Directly required by target occupation as an {relation} competency"
        ):
            return False, "Explained requirement does not match the occupation relation"
    else:
        dependents = graph.get_dependents(s_uri, transitive=True)
        if not any(
            reason.startswith(
                f"Foundational prerequisite required to unlock '{graph.skills[dependent].get('preferredLabel')}'"
            )
            for dependent in dependents
            if dependent in graph.skills and graph.requirement_graph.has_edge(occupation_uri, dependent)
        ):
            return False, "Explained stepping stone has no matching strict path to a named occupation requirement"

    # 2. Mastery gap fidelity
    if gap > 1e-4 and ReasonCode.MASTERY_GAP.value not in codes:
        return False, f"Gap of {gap} present but MASTERY_GAP reason code missing"

    # 3. Transversal foundation fidelity
    reuse = skill_info.get("reuseLevel", "")
    if reuse in ("transversal", "cross-sector") and ReasonCode.TRANSVERSAL_FOUNDATION.value not in codes:
        return False, f"Skill reuseLevel is '{reuse}' but TRANSVERSAL_FOUNDATION missing"

    # 4. Demand fidelity
    stored_vers = float(skill_info.get("skill_versatility", 0.0))
    if abs(demand - stored_vers) > 1e-4:
        return False, f"Demand {demand} does not match stored skill_versatility {stored_vers}"

    return True, "Fidelity verified"
