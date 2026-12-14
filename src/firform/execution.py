"""Trusted Python execution in a subprocess. This is NOT a security sandbox."""

from __future__ import annotations

import os
import shutil
import signal
import subprocess
import sys
import tempfile
from pathlib import Path

from .contracts import load_assembly


def run_process(arguments: list[str], timeout: float, cwd: Path | None = None) -> dict:
    if timeout <= 0:
        raise ValueError("timeout must be positive")
    with tempfile.TemporaryFile() as log:
        process = subprocess.Popen(
            arguments,
            cwd=cwd,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=os.name != "nt",
        )
        timed_out = False
        try:
            process.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
            if os.name != "nt":
                os.killpg(process.pid, signal.SIGKILL)
            else:
                process.kill()
            process.wait()
        log.seek(0, 2)
        log.seek(max(0, log.tell() - 12000))
        tail = log.read().decode(errors="replace")
    if timed_out:
        raise TimeoutError(f"process exceeded {timeout:g}s; log tail: {tail}")
    if process.returncode:
        raise RuntimeError(f"process exited {process.returncode}; log tail: {tail}")
    return {"returncode": process.returncode, "log_tail": tail}


def build(script: Path, output: Path, timeout: float = 120) -> dict:
    script, output = script.resolve(), output.resolve()
    if not script.is_file():
        raise ValueError(f"design script not found: {script}")
    if output.exists():
        raise FileExistsError(f"output already exists: {output}; choose a new revision directory")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix=".firform-", dir=output.parent) as temporary:
        stage = Path(temporary) / "design"
        report = run_process(
            [sys.executable, "-m", "firform.worker", str(script), str(stage)],
            timeout,
            script.parent,
        )
        manifest = stage / "assembly.json"
        assembly = load_assembly(manifest)
        from .geometry import parts

        parts(manifest)  # Verify every declared geometry file can be read.
        if not (stage / "design.py").exists():
            shutil.copy2(script, stage / "design.py")
        stage.rename(output)
    return {
        "schema_version": "1.0",
        "assembly": str(output / "assembly.json"),
        "parts": len(assembly.parts),
        **report,
    }
