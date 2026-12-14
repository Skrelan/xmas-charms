"""Quest r3: r2 cage and sea with the reworked galleon (braced square sails with
yards, jib, staysails, spanker, laid-rope topmast, longer hull).

Build with: uv run firform build designs/quest/r3/quest_r3.py -o NEW_DIR
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from quest import write_design  # noqa: E402


def build(output: Path) -> None:
    write_design(output, "phyllotaxis", "r3")
