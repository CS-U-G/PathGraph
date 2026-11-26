"""Read-only, bounded audit probes; run with the AI virtual environment."""
import asyncio
import gc
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'ai' / 'src'))

from starlette.testclient import TestClient
from pathgraph_ai.api.service import create_app
from pathgraph_ai.api.schemas import RecommendationRequest, LearnerSkill
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.domain.graph_metrics import get_graph_metrics, _METRICS_CACHE
from pathgraph_ai.recommenders.path_engine import PathEngine
from pathgraph_ai.adapters.lexical_resolver import LexicalResolver
from pathgraph_ai.settings import settings
import networkx as nx

results = {}
graph = CompetencyGraph.from_processed_data(settings.processed_data_dir, settings.seeds_dir / 'prerequisites.csv')
occ = next(iter(graph.occupations))
results['unbounded_skills_accepted'] = len(RecommendationRequest.model_validate({'learner': {'skills': [{'label': 'x'}] * 51, 'target': {'occupation_id': occ}}}).learner.skills)
try:
    LearnerSkill(label='x', proficiency=[])
except Exception as exc:
    results['invalid_proficiency_exception'] = type(exc).__name__

with TestClient(create_app(), raise_server_exceptions=False) as client:
    results['unauthenticated_recommendation'] = client.post('/v1/recommendations', json={'learner': {'target': {'occupation_id': occ}}}).status_code
    bad = client.post('/v1/recommendations', json={'learner': {'skills': [{'label': 'x', 'proficiency': []}], 'target': {'occupation_id': occ}}})
    results['bad_proficiency_http'] = {'status': bad.status_code, 'body': bad.json()}
    unknown = client.post('/api/v1/learning-path/generate', json={'target_occupation_uri': occ, 'missing_skill_uris': ['unknown:skill']})
    results['unknown_skill_path'] = {'status': unknown.status_code, 'body': unknown.json()}
    dependent = next(v for u, v in graph.prerequisite_graph.edges)
    path = client.post('/api/v1/learning-path/generate', json={'target_occupation_uri': occ, 'missing_skill_uris': [dependent]})
    results['missing_prerequisites_path'] = {'expected_prerequisites': sorted(graph.get_prerequisites(dependent, True)), 'response': path.json()}
    cors = client.options('/v1/recommendations', headers={'Origin': 'https://untrusted.example', 'Access-Control-Request-Method': 'POST'})
    results['cors'] = {k: v for k, v in cors.headers.items() if k.startswith('access-control')}

truncated = []
engine = PathEngine(graph)
for occupation in graph.occupations:
    req = RecommendationRequest.model_validate({'learner': {'target': {'occupation_id': occupation}}})
    response = engine.recommend(req)
    essentials = {r.skill_uri for r in graph.get_occupation_requirements(occupation) if r.relation_type == 'essential'}
    missing = essentials - {s.skill_id for s in response.learning_path}
    if missing:
        truncated.append({'occupation': occupation, 'label': graph.occupations[occupation]['preferredLabel'], 'returned': len(response.learning_path), 'omitted_essentials': len(missing)})
results['truncated_occupations'] = truncated

small = CompetencyGraph()
small.occupations['o'] = {'preferredLabel': 'O'}
for skill in ('p', 't'):
    small.skills[skill] = {'preferredLabel': skill}
    small.prerequisite_graph.add_node(skill)
small.prerequisite_graph.add_edge('p', 't')
small.requirement_graph.add_edge('o', 't', relation_type='essential')
duplicate_results = []
for profs in ([0.9, 0.1], [0.1, 0.9]):
    req = RecommendationRequest.model_validate({'learner': {'skills': [{'skill_id': 'p', 'label': 'p', 'proficiency': p} for p in profs], 'target': {'occupation_id': 'o'}}})
    response = PathEngine(small).recommend(req)
    duplicate_results.append({'input': profs, 'path': [s.skill_id for s in response.learning_path]})
results['duplicate_prerequisite'] = duplicate_results
resolver = LexicalResolver({'a': {'preferredLabel': 'C++'}, 'b': {'preferredLabel': 'C#'}})
results['normalization_collision'] = resolver.resolve('C++').__dict__
before = len(_METRICS_CACHE)
for _ in range(20):
    get_graph_metrics(nx.DiGraph([('a', 'b')]))
gc.collect()
results['metrics_cache_growth_after_gc'] = len(_METRICS_CACHE) - before
results['prerequisite_relation_counts'] = {rel: sum(1 for _, _, d in graph.prerequisite_graph.edges(data=True) if d.get('relation_type') == rel) for rel in ('strict', 'recommended')}
print(json.dumps(results, indent=2, default=str))
