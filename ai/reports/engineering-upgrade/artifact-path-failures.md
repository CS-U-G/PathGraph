# Artifact path failure investigation

Date: 10 November 2026

## Failure A: ESCO input path

`settings.py` previously derived `AI_DIR` as two parents above `pathgraph_ai`. That is correct for the source layout `ai/src/pathgraph_ai`, but incorrect for a non-editable installation: from `.../site-packages/pathgraph_ai`, it resolves to `.../lib/python3.13`. `ESCOIngestionPipeline` then correctly appended `data/raw/esco_v1.2.1_en_csv/occupations_en.csv` to the wrong root, producing the reported `/usr/local/lib/python3.13/data/raw/...` path. The Dockerfile already copied the raw files to `/app/ai/data/raw/`; its package-location-derived default did not point there.

The settings now resolve the checked-out project root from its `pyproject.toml`, use the conventional working directory for a non-editable install, and support `PATHGRAPH_AI_HOME` plus the existing individual raw and processed directory environment settings. Docker sets `PATHGRAPH_AI_HOME=/app/ai`. Developer checkout paths remain `ai/data/...` by default.

## Failure B: BKT calibration

The reference artifact `data/processed/calibrated_bkt_params.json` contains the expected values (`0.2462`, `0.4`, `0.18`, `0.04`), but the AI `.gitignore` excludes `data/processed/*.json` except for three named files. The calibration JSON was therefore not a reliable checkout artifact, and it was also absent from the Docker build's copied files. `BKTModel.from_calibrated_file()` returned a default model when its file was missing, converting this packaging/path failure into the misleading `p_l0=0.1` test result.

The unchanged calibration values now live in `src/pathgraph_ai/data/calibrated_bkt_params.json`, which is included by setuptools package-data rules. The default loader reads that bundled artifact, while an explicit `path` takes precedence. Missing explicit files raise `FileNotFoundError`; incomplete files raise `ValueError`; invalid numeric values continue to fail parameter validation. No default substitution occurs for a requested calibration.

## Validation

| Check | Result |
| --- | --- |
| ESCO ingestion using repository raw CSVs, with outputs redirected to temporary directories | Passed: 3,043 occupation rows (3,039 unique), 13,960 skill rows (13,939 unique); dataset build completed |
| Unit and graph suites | Passed: 412 tests |
| BKT and data path regression tests | Passed: 14 tests |
| Full integration and Gradio suites | Not verified in this Windows workspace; test processes did not produce completion summaries. The previously confirmed loopback restriction remains relevant to socket-using checks. |
| Real localhost API and Gradio smoke tests | Not run here; use the socket-enabled CI runner. |
| Docker build and container smoke | Blocked: Docker CLI is installed, but the Docker Desktop Linux engine named pipe is unavailable. |
| Wheel artifact inspection | Blocked locally: the validation virtual environment lacks setuptools and build isolation could not be verified here. CI/Docker installation should verify the configured setuptools package-data inclusion. |
| Git tracking state | `.gitignore` exclusion of the old processed artifact is confirmed. Repository-level `git ls-files` is unavailable in this restricted workspace, so historical tracking state for raw ESCO files was not independently inspected. |

No recommendation scoring, graph policy, embedding, or calibration numbers were changed. No commit, push, or pull request was created.
