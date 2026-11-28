$ErrorActionPreference = 'Stop'
$localPython = Join-Path $PSScriptRoot '../.venv/Scripts/python.exe'
$python = if ($env:PATHGRAPH_PYTHON) {
    $env:PATHGRAPH_PYTHON
} elseif ($env:VIRTUAL_ENV) {
    'python'
} elseif (Test-Path -LiteralPath $localPython -PathType Leaf) {
    $localPython
} else {
    'python'
}
& $python -B (Join-Path $PSScriptRoot 'run_local_verification.py')
exit $LASTEXITCODE
