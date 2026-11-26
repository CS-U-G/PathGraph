"""Exercise proposed fixes in a temporary copy; never patch application files."""
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import build_patch

root = Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory(prefix='pathgraph-audit-') as temp:
    source = Path(temp) / 'src'
    shutil.copytree(root / 'ai/src', source, ignore=shutil.ignore_patterns('__pycache__'))
    for relative, updated in build_patch.changes.items():
        if not relative.startswith('ai/src/'):
            continue
        target = source / Path(relative).relative_to('ai/src')
        target.write_bytes(updated.encode('utf-8'))
    endpoint_tests = Path(temp) / 'test_service_endpoints.py'
    endpoint_source = build_patch.changes['ai/tests/integration/test_service_endpoints.py']
    endpoint_source = endpoint_source.replace('FIXTURES_DIR = Path(__file__).resolve().parent.parent.parent.parent / "contracts" / "fixtures"', 'FIXTURES_DIR = Path(' + repr(str(root / 'contracts/fixtures')) + ')')
    endpoint_tests.write_bytes(endpoint_source.encode('utf-8'))
    env = os.environ.copy()
    env.update({
        'PYTHONPATH': str(source),
        'PATHGRAPH_AUDIT_PATCHED': '1',
        'PATHGRAPH_AI_PROCESSED_DATA_DIR': str(root / 'ai/data/processed'),
        'PATHGRAPH_AI_SEEDS_DIR': str(root / 'knowledge/seeds'),
        'PATHGRAPH_AI_RAW_DATA_DIR': str(root / 'ai/data/raw/esco_v1.2.1_en_csv'),
        'PATHGRAPH_AI_SKILLS_EMBEDDINGS_PATH': str(root / 'ai/data/processed/skills_embeddings.npz'),
        'PATHGRAPH_AI_OCCUPATIONS_EMBEDDINGS_PATH': str(root / 'ai/data/processed/occupations_embeddings.npz'),
    })
    # Unit tests and HTTP integration tests avoid report-producing benchmark runs.
    command = [sys.executable, '-m', 'pytest', str(root / 'ai/tests/unit'), str(root / 'ai/tests/graph'), str(endpoint_tests), str(root / 'audit/test_suggested_fixes.py'), '-q', '-ra', '-p', 'no:cacheprovider', '-o', 'pythonpath=' + str(source)]
    result = subprocess.run(command, cwd=root, env=env, capture_output=True, text=True)
    (root / 'audit/patch-verification.txt').write_text(result.stdout + result.stderr, encoding='utf-8')
    print(result.stdout, result.stderr)
    sys.exit(result.returncode)
