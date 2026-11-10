"""Regression checks for source-tree and explicitly configured data layouts."""

from pathlib import Path

import pathgraph_ai.settings as settings_module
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
