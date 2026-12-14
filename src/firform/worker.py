"""Private entry point used by firform build."""

import runpy
import sys
from pathlib import Path


def main() -> None:
    script, output = map(Path, sys.argv[1:3])
    sys.path.insert(0, str(script.parent))
    namespace = runpy.run_path(str(script), run_name="firform_design")
    function = namespace.get("build")
    if not callable(function):
        raise ValueError("design script must define build(output: pathlib.Path) -> None")
    function(output)


if __name__ == "__main__":
    main()
