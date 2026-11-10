"""Allow lab tests to run from the repository root or the AI directory."""

import sys
from pathlib import Path

AI_DIR = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(AI_DIR), str(AI_DIR / "src")]
