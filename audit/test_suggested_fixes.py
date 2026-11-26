"""Regression checks intended for the isolated patched source tree."""
import gc
import inspect
import os
import weakref
import networkx as nx
import pytest
from pydantic import ValidationError
from starlette.testclient import TestClient
from pathgraph_ai.api.schemas import LearnerSkill, RecommendationRequest
from pathgraph_ai.api.service import create_app
from pathgraph_ai.api.routes.recommendations import generate_recommendations
from pathgraph_ai.adapters.lexical_resolver import LexicalResolver
from pathgraph_ai.domain.competency_graph import CompetencyGraph
from pathgraph_ai.domain.graph_metrics import get_graph_metrics
from pathgraph_ai.recommenders.path_engine import PathEngine

pytestmark = pytest.mark.skipif(
    os.environ.get('PATHGRAPH_AUDIT_PATCHED') != '1',
    reason='Run through audit/verify_patch.py against the unapplied proposed fixes',
)

@pytest.mark.parametrize('value', [[], {}, 'bad', float('nan'), float('inf')])
def test_invalid_proficiency_is_validation_error(value):
    with pytest.raises(ValidationError):
        LearnerSkill(label='x', proficiency=value)

def test_sync_compute_route():
    assert not inspect.iscoroutinefunction(generate_recommendations)

def test_resolver_distinguishes_punctuation():
    resolver = LexicalResolver({'a': {'preferredLabel': 'C++'}, 'b': {'preferredLabel': 'C#'}})
    assert resolver.resolve('C++').skill_uri == 'a'
    assert resolver.resolve('C#').skill_uri == 'b'
    assert resolver.resolve('c').status == 'AMBIGUOUS'

def test_metrics_collect_and_invalidate():
    graph = nx.DiGraph([('a', 'b')])
    metrics = get_graph_metrics(graph)
    assert get_graph_metrics(graph) is metrics
    graph.add_edge('b', 'c')
    assert get_graph_metrics(graph).get_depth('c') == 2
    reference = weakref.ref(graph)
    del graph, metrics
    gc.collect()
    assert reference() is None

def test_duplicate_proficiency_consistent():
    graph = CompetencyGraph()
    graph.occupations['o'] = {'preferredLabel': 'o'}
    graph.skills = {'p': {'preferredLabel': 'p'}, 't': {'preferredLabel': 't'}}
    graph.prerequisite_graph.add_edge('p', 't')
    graph.requirement_graph.add_edge('o', 't', relation_type='essential')
    for profs in ([0.9, 0.1], [0.1, 0.9]):
        request = RecommendationRequest.model_validate({'learner': {'target': {'occupation_id': 'o'}, 'skills': [{'skill_id': 'p', 'label': 'p', 'proficiency': p} for p in profs]}})
        assert [s.skill_id for s in PathEngine(graph).recommend(request).learning_path] == ['p', 't']

def test_legacy_closure_unknown_and_error_redaction():
    with TestClient(create_app(), raise_server_exceptions=False) as client:
        graph = client.app.state.graph
        occ = next(iter(graph.occupations))
        dependent = next(v for _, v in graph.prerequisite_graph.edges)
        response = client.post('/api/v1/learning-path/generate', json={'target_occupation_uri': occ, 'missing_skill_uris': [dependent]})
        steps = [s['skill_uri'] for s in response.json()['steps']]
        assert graph.get_prerequisites(dependent, True).issubset(steps)
        assert steps.index(dependent) > 0
        bad = client.post('/api/v1/learning-path/generate', json={'target_occupation_uri': occ, 'missing_skill_uris': ['unknown']})
        assert bad.status_code == 422
        invalid = client.post('/v1/recommendations', json={'learner': {'target': {'occupation_id': occ}, 'skills': [{'label': 'x', 'proficiency': []}]}})
        assert invalid.status_code == 422
