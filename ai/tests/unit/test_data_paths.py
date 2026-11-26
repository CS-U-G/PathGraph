"""Regression checks for source-tree and explicitly configured data layouts."""

import json
from pathlib import Path
from types import SimpleNamespace

import pathgraph_ai.settings as settings_module
from pathgraph_ai.pipelines.build_dataset import ESCODatasetBuilder
from pathgraph_ai.settings import AI_DIR, Settings


def test_source_checkout_data_paths_resolve_from_ai_root():
    assert (AI_DIR / "pyproject.toml").is_file()
    assert Settings(_env_file=None).raw_data_dir == AI_DIR / "data/raw/esco_v1.2.1_en_csv"
    assert Settings(_env_file=None).processed_data_dir == AI_DIR / "data/processed"


def test_data_directories_can_be_configured_independently(tmp_path: Path):
    raw = tmp_path / "raw"
    processed = tmp_path / "processed"
    settings = Settings(_env_file=None, raw_data_dir=raw, processed_data_dir=processed)
    assert settings.raw_data_dir == raw
    assert settings.processed_data_dir == processed


def test_installed_package_uses_configured_home_not_site_packages(monkeypatch, tmp_path: Path):
    configured_home = tmp_path / "deployment-data"
    monkeypatch.setenv("PATHGRAPH_AI_HOME", str(configured_home))
    monkeypatch.setattr(settings_module, "PACKAGE_DIR", tmp_path / "venv/site-packages/pathgraph_ai")
    assert settings_module._default_ai_dir() == configured_home.resolve()


def test_installed_package_without_home_uses_project_working_directory(monkeypatch, tmp_path: Path):
    (tmp_path / "pyproject.toml").touch()
    (tmp_path / "data").mkdir()
    monkeypatch.delenv("PATHGRAPH_AI_HOME", raising=False)
    monkeypatch.setattr(settings_module, "PACKAGE_DIR", tmp_path / "venv/site-packages/pathgraph_ai")
    monkeypatch.chdir(tmp_path)
    assert settings_module._default_ai_dir() == tmp_path.resolve()


def test_dataset_hierarchy_is_exported_in_canonical_order(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(settings_module.settings, "processed_data_dir", tmp_path)
    builder = ESCODatasetBuilder()
    profile = SimpleNamespace(
        raw_occupation_rows=1, unique_occupations=1, duplicate_occupation_rows=0,
        raw_skill_rows=1, unique_skills=1, duplicate_skill_rows=0,
        total_alt_labels=0, unique_alt_labels=0,
    )
    builder.ingestion = SimpleNamespace(
        run_profiling=lambda: profile,
        skills={"skill": {"preferredLabel": "Skill"}},
        skill_versatility={}, digital_skills_uris=set(), transversal_skills_uris=set(),
        occupation_skill_relations=[
            {"occupationUri": "role", "skillUri": "skill", "relationType": "essential"},
        ],
        broader_skills=[
            {"conceptUri": "skill", "broaderUri": "group-z"},
            {"conceptUri": "skill", "broaderUri": "group-a"},
            {"conceptUri": "group-z", "broaderUri": "root"},
        ],
        skill_skill_relations=[],
    )
    audit_file = tmp_path / "audit.txt"
    audit_file.touch()
    builder.filter = SimpleNamespace(
        run_filter=lambda: None,
        computing_occupations={"role": {"preferredLabel": "Role"}},
        tier2_unvalidated=[], interdisciplinary_review=[], excluded_occupations=[],
        write_audit_log=lambda: audit_file,
        generate_validation_sample=lambda **_: audit_file,
    )
    monkeypatch.setattr(builder, "_write_quality_report", lambda *args: None)

    builder.run()

    hierarchy = json.loads((tmp_path / "skill_hierarchy.json").read_bytes())
    assert [(edge["conceptUri"], edge["broaderUri"]) for edge in hierarchy] == [
        ("group-z", "root"), ("skill", "group-a"), ("skill", "group-z"),
    ]
