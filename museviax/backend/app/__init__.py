"""Museviax backend. Makes the sibling `ai-engine/` folder importable (as `museviax_ai`) no matter
how the app is started (uvicorn, pytest, database scripts)."""
import sys
from pathlib import Path

_AI = Path(__file__).resolve().parents[2] / "ai-engine"
if str(_AI) not in sys.path:
    sys.path.insert(0, str(_AI))
