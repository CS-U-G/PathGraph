from pathlib import Path

import pytest

from lab import evaluation


@pytest.fixture(scope="module")
def runtime():
    from lab.pipeline import LabError, load_runtime

    try:
        return load_runtime()
    except LabError as exc:
        if exc.code == "DATASET_MISSING":
            pytest.skip("The checkout has no processed ESCO dataset")
        raise


def test_invalid_suite_and_repeat_count_are_reported():
    assert evaluation.evaluate("anything")['status'] == "invalid_input"
    assert evaluation.evaluate(evaluation.EXTRACTION, repeats=9)['status'] == "invalid_input"


@pytest.mark.usefixtures("runtime")
def test_labelled_extraction_and_matching_use_real_predictions():
    for suite, case_count in [(evaluation.EXTRACTION, 14), (evaluation.MATCHING, 32)]:
        report = evaluation.evaluate(suite)
        assert report['status'] == "completed", report
        assert len(report['cases']) == case_count
        assert report['summary']['failure_rate'] == 0.0
        assert report['summary']['reproducible_cases'] == case_count
        assert report['summary']['micro_precision'] is not None
        assert report['summary']['micro_recall'] is not None
        assert report['cases'][0]['predicted_uris']
        assert report['cases'][0]['metrics']['expected_uris']


@pytest.mark.usefixtures("runtime")
def test_benchmark_returns_actual_paths_and_scoped_ranking_metrics():
    report = evaluation.evaluate(evaluation.RECOMMENDATIONS)
    assert report['status'] == "completed", report
    assert len(report['cases']) == 5
    assert report['summary']['mean_ndcg_at_5'] is not None
    assert report['summary']['reproducible_cases'] == 5
    for case in report['cases']:
        metrics = case['metrics']
        assert len(case['predicted_uris']) == metrics['generated_path_length'] > 0
        assert metrics['label_provenance']
        if not metrics['prerequisites_checked_count']:
            assert metrics['prerequisite_violation_rate'] is None


@pytest.mark.usefixtures("runtime")
def test_benchmark_reports_the_selected_prerequisite_policy():
    from lab.pipeline import load_runtime

    report = evaluation.evaluate(evaluation.RECOMMENDATIONS, repeats=1, include_inferred=True)
    assert report['status'] == "completed", report
    assert report['summary']['prerequisite_policy'] == "strict including inferred"
    assert report['summary']['graph_prerequisite_edges'] == load_runtime(True).graph.prerequisite_graph.number_of_edges()
    assert report['summary']['cases_compared'] == 0


def test_missing_label_fixture_is_reported_without_fake_metrics(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(evaluation, "FIXTURE_DIR", tmp_path)
    report = evaluation.evaluate(evaluation.EXTRACTION)
    assert report['status'] == "unavailable"
    assert report['summary'] == {}
    assert report['cases'] == []


def test_core_tests_report_unavailable_without_pytest(monkeypatch):
    monkeypatch.setattr(evaluation, "find_spec", lambda name: None)
    report = evaluation.evaluate(evaluation.CORE_TESTS)
    assert report['status'] == "unavailable"
    assert "dev extras" in report['message']


def test_failure_rate_tracks_failed_attempts_and_hides_exception_details(monkeypatch, runtime):
    extractor = runtime.extractor
    extract = extractor.extract
    counter = 0

    def fail_first(text):
        nonlocal counter
        counter += 1
        if counter == 1:
            raise RuntimeError("private payload")
        return extract(text)

    monkeypatch.setattr(extractor, "extract", fail_first)
    report = evaluation.evaluate(evaluation.EXTRACTION)
    assert report['status'] == "partial"
    assert report['summary']['failed_attempts'] == 1
    assert report['summary']['failure_rate'] == 1 / 28
    assert report['summary']['cases_compared'] == 13
    assert report['cases'][0]['reproducible'] is None
    assert "private payload" not in str(report)
