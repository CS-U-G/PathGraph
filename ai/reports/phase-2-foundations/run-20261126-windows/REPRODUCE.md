# Reproduce Phase 2

From the repository's `ai/` directory, use the installed Python 3.13.7 environment. The data are the current processed ESCO assets and the exact supplied external ZIP recorded in [manifest.json](manifest.json). No model downloads, new packages or data builds are required. Historical reports and the source archive are read-only inputs.

```powershell
Set-Location -LiteralPath 'D:/Center/Github_Profile/PathGraph/ai'
$run = 'reports/phase-2-foundations/run-20261126-windows'
$phase1 = (Get-ChildItem reports/phase-1-baseline -Recurse -Filter BASELINE_REPORT.md | Select-Object -First 1).Directory.FullName
$replay = Join-Path ([System.IO.Path]::GetTempPath()) ('pathgraph-phase2-' + [guid]::NewGuid().ToString('N'))
New-Item -ItemType Directory -Path $replay | Out-Null
$env:PYTHONPATH = 'src'
$env:PYTHONDONTWRITEBYTECODE = '1'
$env:PYTHONUTF8 = '1'
$env:GRADIO_ANALYTICS_ENABLED = 'False'
$env:NO_PROXY = '127.0.0.1,localhost'
foreach ($proxyName in @('HTTP_PROXY','HTTPS_PROXY','ALL_PROXY')) {
    [Environment]::SetEnvironmentVariable($proxyName,$null,'Process')
}
.venv/Scripts/python.exe -B "$phase1/validate.py" $phase1
.venv/Scripts/python.exe -B "$phase1/snapshot.py" $phase1 --verify
.venv/Scripts/python.exe -B "$phase1/probe.py" "$replay/baseline-probe.json"
.venv/Scripts/python.exe -B run_benchmarks.py --mode serving --output-dir "$replay/baseline-spot-check"
.venv/Scripts/python.exe -B scripts/evaluate_mission4.py regression --repeats 1 --output "$replay/baseline-ready-now.json"
.venv/Scripts/python.exe -B -m pytest tests/graph tests/integration/test_source_backed_curriculum.py -q -p no:cacheprovider --junitxml "$replay/graph-tests.xml"
.venv/Scripts/python.exe -B "$run/build_packets.py" "$replay/review"
.venv/Scripts/python.exe -B "$run/check_prerequisites.py" "$replay/prerequisites"
.venv/Scripts/python.exe -B "$run/overlap.py" references/archives/Skill-Extraction-benchmark-main.zip --output "$replay/overlap-view.json"
.venv/Scripts/python.exe -B "$run/integrity.py"
.venv/Scripts/python.exe -B "$run/validate.py" $phase1
```

The Phase 1 working-tree verifier was run before the creation of Phase 2 artifacts. After Phase 2, it reports those new audit files as differences against its historical scope. Use the Phase 2 repository verifier to check preservation after this session. The Phase 2 verifier separately confirms that the saved Phase 1 hashes match where inputs are in scope, with its already-declared handoff exception.

To locally materialize filtered CSVs, give the overlap builder a fresh output path and add `--materialize "$replay/filtered-csvs"`. Retain the original ZIP separately. The filtered view can be used by an archive adapter or repackaged under the original internal member names in private scratch for the current evaluator. This phase did not publish filtered third-party text or rerun post-filter extraction scores. The validator regenerates the index, packets and prerequisite checks in scratch and compares their bytes.

The archived vector matrices are read by the existing ranking replay. Treat timing here as incidental. The freeze includes test logs as captured, so recomputing the tests is expected to produce different timestamps and timings. The manifest binds inputs and their technical version. Human independence and reserved access require the controls in [ADJUDICATION.md](ADJUDICATION.md).

