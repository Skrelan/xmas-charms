"""Quest r2: Fibonacci 5x8 laid-rope lattice, scroll collar, spinning galleon.

The ship geometry is shared with r3, so this now builds the r3 galleon; the original
r2 ship is in commit dde5f00.

Build with: uv run firform build designs/quest/r2/quest_r2.py -o NEW_DIR
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from quest import write_design  # noqa: E402


def build(output: Path) -> None:
    write_design(output, "phyllotaxis", "r2")
