"""Quest r1 concept: phyllotaxis enclosure. Build with: firform build THIS_FILE -o NEW_DIR"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from quest import write_design  # noqa: E402


def build(output: Path) -> None:
    write_design(output, "phyllotaxis", "r1")
