import sys
from pathlib import Path

# The patch scripts import their shared modules the way `python3 tools/x.py` does.
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
