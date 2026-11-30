# Reproduce preparation and validation

Run in the repository's `ai/` directory with the existing Python environment. Use PowerShell. The workflow checks use artificial software-test fixtures with toy IDs in temporary storage. They give no PathGraph labels. The real collection and submissions are deliberately absent from this checkout.

```powershell
Set-Location -LiteralPath 'D:/Center/Github_Profile/PathGraph/ai'
$phase3 = 'reports/phase-3-review-preparation/run-20261126-windows'
$phase2 = (Get-ChildItem reports -Recurse -Filter PHASE_2_REPORT.md | Select-Object -First 1).Directory.FullName
$phase1 = (Get-ChildItem reports -Recurse -Filter BASELINE_REPORT.md | Select-Object -First 1).Directory.FullName
$env:PYTHONPATH = 'src'
.venv/Scripts/python.exe -B "$phase2/validate.py" $phase1
.venv/Scripts/python.exe -B "$phase3/validate_submissions.py" check-packets --packet-a "$phase2/review/reviewer-A/packet.json" --packet-b "$phase2/review/reviewer-B/packet.json"
.venv/Scripts/python.exe -B "$phase3/workflow_checks.py"
.venv/Scripts/python.exe -B "$phase3/integrity.py"
.venv/Scripts/python.exe -B "$phase3/verify.py" $phase2
```

[Phase 2 recheck](phase2-recheck.json) and [packet verification](packet-verification.json) tie the recovered assertions to frozen bytes. [Repository integrity](repository-after.json) covers existing working-tree source, modified and untracked files, historical reports, data, and the original archive. [Manifest](manifest.json) records Phase 3 file hashes and the Phase 2 manifest identity. For future actual judgments use the [private-workspace commands](JUDGMENT_INGESTION.md).

