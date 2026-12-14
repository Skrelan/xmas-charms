"""Parametric closed twisted surface, authored directly with NumPy and Trimesh."""

from pathlib import Path

import numpy as np
import trimesh

from firform import Design


def build(output: Path) -> None:
    n, layers = 96, 40
    vertices = []
    for j in range(layers):
        z = j * 40 / (layers - 1)
        theta = np.arange(n) * 2 * np.pi / n
        radius = 10 + 2 * np.cos(5 * theta + z * 0.15)
        vertices.extend(
            np.column_stack((radius * np.cos(theta), radius * np.sin(theta), np.full(n, z)))
        )
    vertices.extend([[0, 0, 0], [0, 0, 40]])
    faces = []
    for j in range(layers - 1):
        for i in range(n):
            a, b = j * n + i, j * n + (i + 1) % n
            c, d = a + n, b + n
            faces.extend([[a, b, c], [b, d, c]])
    for i in range(n):
        faces.extend(
            [
                [layers * n, (i + 1) % n, i],
                [layers * n + 1, (layers - 1) * n + i, (layers - 1) * n + (i + 1) % n],
            ]
        )
    mesh = trimesh.Trimesh(vertices=vertices, faces=faces, process=False)
    design = Design("twisted-surface")
    design.add("surface", mesh, color="#339999")
    design.write(output)
