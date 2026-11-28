#!/usr/bin/env bash
set -euo pipefail
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
if [[ -n "${PATHGRAPH_PYTHON:-}" ]]; then
    python_bin=$PATHGRAPH_PYTHON
elif [[ -n "${VIRTUAL_ENV:-}" ]]; then
    python_bin=python
elif [[ -x "$script_dir/../.venv/bin/python" ]]; then
    python_bin="$script_dir/../.venv/bin/python"
else
    python_bin=python3
fi
exec "$python_bin" -B "$script_dir/run_local_verification.py"
