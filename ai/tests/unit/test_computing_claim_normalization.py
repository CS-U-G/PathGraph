from pathgraph_ai.adapters.lexical_resolver import LexicalResolver


def test_product_version_and_role_normalization_respects_exact_aliases_and_generic_text():
    skills = {
        "framework": {"preferredLabel": "FastAPI", "computing_terms": ["FastAPI"], "computing_type": "framework"},
        "concept": {"preferredLabel": "Routing", "computing_terms": ["Routing"], "computing_type": "concept"},
    }
    resolver = LexicalResolver(skills)
    for query in ("FastAPI 0.121.2", "FastAPI v0.108", "FastAPI framework"):
        result = resolver.resolve(query)
        assert result.skill_uri == "framework" and result.can_carry_proficiency
        assert resolver.resolve(query, allow_fuzzy=False).skill_uri is None
    assert not resolver.resolve("Routing 2026").can_carry_proficiency
    assert not resolver.resolve("FastAPI enthusiast").can_carry_proficiency
