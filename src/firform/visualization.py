"""Offline rendering from actual model triangles; no display server required."""

from __future__ import annotations

import json
import os
from pathlib import Path

os.environ.setdefault("MPLCONFIGDIR", "/tmp/firform-matplotlib")
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from mpl_toolkits.mplot3d.art3d import Poly3DCollection

from .geometry import parts, scene

VIEWS = {
    "front": (0, -90),
    "rear": (0, 90),
    "left": (0, 180),
    "right": (0, 0),
    "top": (90, -90),
    "bottom": (-90, -90),
    "iso": (25, -55),
    "perspective": (25, -55),
}


def render(
    path: Path,
    output: Path,
    view: str = "iso",
    size: int = 768,
    explode: float = 0,
    wireframe: bool = False,
    camera: tuple[float, float] | None = None,
    dimensions: bool = False,
) -> None:
    if output.exists():
        raise FileExistsError(output)
    model = scene(path, explode)
    if not model.geometry:
        raise ValueError("no visible geometry")
    views = ["front", "rear", "left", "right", "top", "iso"] if view == "contact" else [view]
    columns, rows = (3, 2) if view == "contact" else (1, 1)
    fig = plt.figure(figsize=(size * columns / 100, size * rows / 100), dpi=100)
    bounds = model.bounds
    center = bounds.mean(axis=0)
    radius = max(float(np.ptp(bounds, axis=0).max()) * 0.58, 1)
    for index, name in enumerate(views):
        ax = fig.add_subplot(rows, columns, index + 1, projection="3d")
        ax.set_proj_type("persp" if name == "perspective" else "ortho")
        # Sort faces together so open cages can show parts inside them.
        meshes = list(model.geometry.values())
        collection = Poly3DCollection(
            np.concatenate([mesh.triangles for mesh in meshes]),
            facecolors=np.concatenate([mesh.visual.face_colors for mesh in meshes]) / 255,
            edgecolors="#333333" if wireframe else (0, 0, 0, 0),
            linewidths=0.25,
            shade=True,
            zsort="average",
        )
        ax.add_collection3d(collection)
        ax.set_xlim(center[0] - radius, center[0] + radius)
        ax.set_ylim(center[1] - radius, center[1] + radius)
        ax.set_zlim(center[2] - radius, center[2] + radius)
        ax.set_box_aspect([1, 1, 1])
        ax.view_init(*(camera or VIEWS[name]))
        ax.set_axis_off()
        title = name
        if dimensions:
            title += " | " + " × ".join(f"{v:.2f}" for v in np.ptp(bounds, axis=0)) + " mm"
        ax.set_title(title, fontsize=10)
    fig.subplots_adjust(left=0, right=1, bottom=0, top=0.95, wspace=0, hspace=0.1)
    output.parent.mkdir(parents=True, exist_ok=True)
    try:
        with output.open("xb") as stream:
            fig.savefig(stream, format="png", facecolor="#f4f4f1")
    finally:
        plt.close(fig)


def section(path: Path, output: Path, origin: list[float], normal: list[float]) -> dict:
    if output.exists():
        raise FileExistsError(output)
    vector = np.asarray(normal, dtype=float)
    if np.linalg.norm(vector) == 0:
        raise ValueError("section normal must be nonzero")
    vector /= np.linalg.norm(vector)
    helper = np.eye(3)[np.argmin(np.abs(vector))]
    u = np.cross(vector, helper)
    u /= np.linalg.norm(u)
    v = np.cross(vector, u)
    fig, ax = plt.subplots(figsize=(6, 6))
    segments = 0
    for part, mesh in parts(path):
        cut = mesh.section(plane_origin=origin, plane_normal=vector)
        if cut is not None:
            for line in cut.discrete:
                relative = line - origin
                ax.plot(relative @ u, relative @ v, color=part.color[:7], label=part.id)
                segments += 1
    ax.set_aspect("equal")
    ax.set_xlabel("section u (mm)")
    ax.set_ylabel("section v (mm)")
    ax.set_title("Model cross section")
    output.parent.mkdir(parents=True, exist_ok=True)
    with output.open("xb") as stream:
        fig.savefig(stream, format="png")
    plt.close(fig)
    return {
        "output": str(output),
        "polylines": segments,
        "origin_mm": origin,
        "normal": vector.tolist(),
    }


def viewer(path: Path, output: Path, *, rotate_z: tuple[str, ...] = ()) -> None:
    """Self-contained canvas viewer: no CDN, web server, or network dependencies."""
    payload = []
    for part, mesh in parts(path):
        payload.append(
            {
                "id": part.id,
                "color": part.color,
                "visible": part.visible,
                "rotates": part.id in rotate_z,
                "vertices": mesh.vertices.tolist(),
                "faces": mesh.faces.tolist(),
            }
        )
    if set(rotate_z) - {item["id"] for item in payload}:
        raise ValueError("unknown rotating part")
    template = (Path(__file__).parent / "assets" / "viewer.html").read_text()
    # Escaping '<' prevents geometry metadata from terminating a script element.
    data = json.dumps(payload, allow_nan=False).replace("<", "\\u003c")
    with output.open("x") as stream:
        stream.write(template.replace("__MODEL_DATA__", data))
