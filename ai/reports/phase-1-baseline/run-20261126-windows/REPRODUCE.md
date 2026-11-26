# Reproduce Phase 1

Run from the Windows checkout's `ai/` directory. Keep the current working-tree inputs and local assets identified by [manifest.json](manifest.json), including processed ESCO v1.2.1, the seed CSV, packaged curriculum overlay, both MiniLM NPZ files and the supplied skill benchmark ZIP. A checkout of HEAD by itself does not reconstruct this run. Do not publish the third-party archive or its records with these reports.

Use the existing `.venv`. Recorded Python, platform, runtime package versions and process environment are in [environment.json](raw/environment.json). [commands.json](raw/commands.json) holds exact command argument lists, exit codes, timings and log paths. No dependency install, data build, source edit or remote service call was required.

```powershell
Set-Location -LiteralPath 'D:/Center/Github_Profile/PathGraph/ai'
$reference = 'reports/phase-1-baseline/run-20261126-windows'
$replay = 'reports/phase-1-baseline/replay-' + (Get-Date -Format 'yyyyMMdd-HHmmss-fff')
New-Item -ItemType Directory -Path $replay -ErrorAction Stop | Out-Null
.venv/Scripts/python.exe -B "$reference/measure.py" $replay
.venv/Scripts/python.exe -B "$reference/supplement.py" $replay
```

The runner sets `PYTHONPATH=src`, disables bytecode writes and pytest's cache plugin, uses UTF-8, disables Gradio analytics and model registry downloads, and clears proxy variables in the subprocess environment only. Localhost smoke uses an ephemeral port and stops subprocesses on exit. Pytest fixture scratch uses the OS temporary directory. Benchmarks use explicit report targets. The synthetic script's required `holdout` argument denotes an exposed replay. A failed command is logged and later independent checks continue.

Historical generators with fixed report paths were excluded to preserve existing artifacts. The legacy combined graph/strategy run is retained for reference. For current comparisons, use the same-graph Mission 4 tables rather than treating legacy mode as a ranking ablation.

Verify that repository inputs still match the original audit after this run. This command expects the original checkout state, with Phase 1 outputs and the canonical handoff excluded from the comparison.

```powershell
.venv/Scripts/python.exe -B "$reference/snapshot.py" $reference --verify
```

Timing interpretation: Mission 4 records sequential warm, in-process FastAPI HTTP/ASGI timings that include request/response serialization and response parsing, plus any comparator postprocessing. Each case has a warmup and fixed per-repeat policy shuffle. These timings exclude network, startup, model downloads and production load. Compare on matching host, inputs and configuration.



[Supplement commands](raw/supplement-commands.json) cover the initially captured extra commands and the older engineering harnesses. The initial HTTP count probe omitted required labels, and its source is retained in [probe-initial.py](probe-initial.py). The current [probe.py](probe.py) sends canonical labels with IDs and reproduces the corrected result. Its original rerun command is in [probe-correction-command.json](raw/probe-correction-command.json). On a fresh replay the supplement runs the corrected probe directly. The original run retains the initial malformed-request result for traceability.

The historical scripts include fixed-output Pareto and controlled baselines, a legacy simulated evaluation, and a fresh-encoder comparator. They were inventoried through source and prior reports. Their fixed historical paths or separate model/experiment setup put them outside the current-serving replay. The lab pytest suite checks workbench integration and the audit runs the corresponding current benchmarks directly. [Prior validation runs](../../validation) · [Model experiments](../../engineering-upgrade/models.md)
