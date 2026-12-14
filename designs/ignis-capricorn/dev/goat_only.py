import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import goat  # noqa: E402
from ignis_lib import to_trimesh  # noqa: E402

from cadkit import Design  # noqa: E402


def build(output: Path) -> None:
    g = goat.solid(clip=lambda p: -p[..., 2], step=0.3)
    d = Design("ignis-goat-draft")
    d.add("goat", to_trimesh(g), color="#f3ecdc")
    d.write(output)
