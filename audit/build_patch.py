"""Generate reviewable fixes without editing application source."""
from pathlib import Path
import difflib

ROOT = Path(__file__).resolve().parents[1]
changes = {}

def edit(relative, old, new):
    path = ROOT / relative
    source = changes.get(relative, path.read_text(encoding='utf-8'))
    if source.count(old) != 1:
        raise RuntimeError(f'Expected one patch anchor in {relative}: {old[:60]!r}')
    changes[relative] = source.replace(old, new, 1)

schemas = 'ai/src/pathgraph_ai/api/schemas.py'
edit(schemas, '        return float(v)', '        return v  # Let Pydantic validate types and produce a field-level 422.')
service = 'ai/src/pathgraph_ai/api/service.py'
edit(service, 'message=f"An unexpected internal error occurred: {exc}"', 'message="An unexpected internal error occurred."')
edit(service, '            message=str(exc),\n            details=None,\n            timestamp=_utc_now(),\n        )\n        return JSONResponse(\n            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR', '            message="The prerequisite graph is invalid; contact the service operator.",\n            details=None,\n            timestamp=_utc_now(),\n        )\n        return JSONResponse(\n            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR')
for relative, functions in [
    ('ai/src/pathgraph_ai/api/routes/recommendations.py', ['generate_recommendations']),
    ('ai/src/pathgraph_ai/api/routes/v1_endpoints.py', ['analyze_skill_gap', 'generate_learning_path']),
]:
    for name in functions:
        edit(relative, f'async def {name}(', f'def {name}(')

engine = 'ai/src/pathgraph_ai/recommenders/path_engine.py'
edit(engine, '            prof = s.proficiency  # defaulted to 0.5 by schema if omitted\n', '''            prof = s.proficiency  # defaulted to 0.5 by schema if omitted
            # Multiple aliases can resolve to one URI. Use the least claimed
            # proficiency consistently rather than mixing first/last wins.
            previous = learner_competencies.get(uri)
            if previous is not None:
                prof = min(prof, previous.proficiency)
''')
edit(engine, '''            if prof is not None and prof >= self.prereq_satisfaction_threshold:
                satisfied_skill_uris.add(uri)
''', '''        satisfied_skill_uris = {
            uri for uri, competency in learner_competencies.items()
            if competency.proficiency is not None
            and competency.proficiency >= self.prereq_satisfaction_threshold
        }
''')

resolver = 'ai/src/pathgraph_ai/adapters/lexical_resolver.py'
edit(resolver, 'self.norm_pref_index: dict[str, str] = {}', 'self.norm_pref_index: dict[str, set[str]] = {}')
edit(resolver, 'self.norm_pref_index[norm_p] = uri', 'self.norm_pref_index.setdefault(norm_p, set()).add(uri)')
edit(resolver, '        # Stage 2: Normalized exact match on preferredLabel', '''        # Prefer the original spelling before destructive punctuation normalization.
        exact_uri = self.exact_pref_index.get(clean_q.lower())
        if exact_uri is not None:
            return ResolutionResult(
                query=clean_q, status="NORMALIZED_LABEL", skill_uri=exact_uri,
                preferred_label=self.uri_index[exact_uri].get("preferredLabel", ""),
                confidence=1.0, matched_term=clean_q,
            )

        # Stage 2: Normalized exact match on preferredLabel''')
edit(resolver, '            target_uri = self.norm_pref_index[norm_q]', '''            uris = self.norm_pref_index[norm_q]
            if len(uris) != 1:
                return ResolutionResult(
                    query=clean_q, status="AMBIGUOUS", skill_uri=None,
                    preferred_label=None, confidence=0.0,
                    candidates=[(u, self.uri_index[u].get("preferredLabel", ""), 0.98)
                                for u in sorted(uris)],
                )
            target_uri = next(iter(uris))''')
edit(resolver, '                # Confident unique fuzzy match\n                target_uri, _ = self.fuzzy_vocab[best_term][0]', '''                best_uris = {u for u, _ in self.fuzzy_vocab[best_term]}
                if len(best_uris) != 1:
                    return ResolutionResult(
                        query=clean_q, status="AMBIGUOUS", skill_uri=None,
                        preferred_label=None, confidence=0.0,
                        candidates=[(u, self.uri_index[u].get("preferredLabel", ""),
                                     best_score / 100.0) for u in sorted(best_uris)],
                    )
                # Confident unique fuzzy match
                target_uri = next(iter(best_uris))''')

metrics = 'ai/src/pathgraph_ai/domain/graph_metrics.py'
edit(metrics, '''_METRICS_CACHE: dict[int, PrerequisiteGraphMetrics] = {}


def get_graph_metrics(graph: nx.DiGraph) -> PrerequisiteGraphMetrics:
    """Retrieve or compute PrerequisiteGraphMetrics for a graph."""
    key = id(graph)
    if key not in _METRICS_CACHE:
        _METRICS_CACHE[key] = PrerequisiteGraphMetrics(graph)
    return _METRICS_CACHE[key]''', '''def get_graph_metrics(graph: nx.DiGraph) -> PrerequisiteGraphMetrics:
    """Cache on the graph itself, allowing graph and metrics to be collected.

    Recompute after topology changes. Node and edge attributes do not affect
    these structural metrics.
    """
    signature = (frozenset(graph.nodes), frozenset(graph.edges))
    cached = getattr(graph, "_pathgraph_metrics", None)
    if cached is None or cached[0] != signature:
        cached = (signature, PrerequisiteGraphMetrics(graph))
        graph._pathgraph_metrics = cached
    return cached[1]''')

legacy = 'ai/src/pathgraph_ai/api/routes/v1_endpoints.py'
edit(legacy, 'from typing import Any', 'from typing import Any\n\nimport networkx as nx')
edit(legacy, 'from pathgraph_ai.recommenders.skill_gap import SkillGapAnalyzer', 'from pathgraph_ai.recommenders.skill_gap import SkillGapAnalyzer\nfrom pathgraph_ai.recommenders.path_engine import PrerequisiteCycleError')
edit(legacy, '    # Build missing skills list with relation types', '''    # This API has no mastered-skill input: all prerequisite ancestors must
    # therefore be included, rather than silently assumed mastered.
    requested = set(payload.missing_skill_uris)
    unknown = requested - graph.skills.keys()
    if unknown:
        raise HTTPException(status_code=422, detail="One or more skill URIs are unknown.")
    needed = set(requested)
    for uri in requested:
        needed.update(graph.get_prerequisites(uri, transitive=True))
    if not nx.is_directed_acyclic_graph(graph.prerequisite_graph.subgraph(needed)):
        raise PrerequisiteCycleError("Requested prerequisite closure contains a cycle.")

    # Build missing skills list with relation types''')
# Both loops must use the expanded closure; do not alter the input model.
edit(legacy, '        for s_uri in payload.missing_skill_uris\n', '        for s_uri in sorted(needed)\n')
edit(legacy, '    for s_uri in payload.missing_skill_uris:\n', '    for s_uri in sorted(needed):\n')
edit('ai/tests/integration/test_service_endpoints.py', '        assert data["total_steps"] == 2', '''        # The two requested skills require three additional foundations.
        assert data["total_steps"] == 5
        positions = {step["skill_uri"]: i for i, step in enumerate(data["steps"])}
        assert set(payload["missing_skill_uris"]).issubset(positions)
        for step in data["steps"]:
            for prerequisite in step["prerequisites"]:
                assert positions[prerequisite] < positions[step["skill_uri"]]''')
edit('ai/tests/integration/test_service_endpoints.py', '        assert len(data["steps"]) == 2', '        assert len(data["steps"]) == data["total_steps"]')

patch = []
for relative, updated in changes.items():
    original = (ROOT / relative).read_text(encoding='utf-8')
    patch.extend(difflib.unified_diff(original.splitlines(True), updated.splitlines(True), fromfile='a/' + relative, tofile='b/' + relative))
Path(__file__).with_name('suggested-fixes.patch').write_bytes(''.join(patch).encode('utf-8'))
print(f'Generated patch for {len(changes)} files; application files unchanged.')
