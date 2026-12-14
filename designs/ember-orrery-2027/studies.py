from pathlib import Path

from design import (
    Design,
    colors,
    cos,
    mesh,
    names,
    np,
    oval,
    poly,
    rect,
    sin,
    slab,
    stroke,
    twin,
)

from cadkit.visualization import render


def ring(w, h):
    return oval(0, 48, w, h) - oval(0, 48, w - 3, h - 3)


for i, name in enumerate(["arcane-sanctum", "hidden-kingdom", "celestial-guardian"]):
    frame = [
        ring(34, 42) + twin(ring(28, 41).rotate(12).translate((10, 1))),
        poly((0, 92), (34, 71), (34, 17), (0, 3), (-34, 17), (-34, 71)).offset(2)
        - poly((0, 92), (34, 71), (34, 17), (0, 3), (-34, 17), (-34, 71)).offset(-2),
        ring(36, 36) + ring(26, 44).rotate(-26).translate((-21, 5)),
    ][i]
    horns = stroke(
        [
            (12 + (12 - 1.3 * t) * cos(t + 2.7), 50 + (12 - 1.3 * t) * sin(t + 2.7), 3 - 0.22 * t)
            for t in np.linspace(0, -5.3, 30)
        ]
    )
    head = poly((-9, 53), (9, 53), (4, 32), (-4, 32))
    goat = [
        oval(-4, 39, 16, 8)
        + oval(10, 49, 7, 10)
        + oval(16, 47, 6, 4)
        + (oval(5, 56, 9) - oval(5, 56, 5))
        + twin(rect(9, 29, 5, 14)),
        head + twin(horns) + poly((-13, 26), (0, 47), (13, 26)),
        oval(0, 38, 15, 10)
        + rect(-11, 47, 8, 19)
        + oval(-15, 54, 8, 5)
        + twin(rect(10, 28, 5, 16))
        + stroke([(-14, 56, 3), (-6, 65, 2), (4, 65, 1.7)]),
    ][i]
    palace = rect(0, 19, 42, 13) + twin(
        rect(19, 31, 7, 28) + (oval(19, 45, 5, 8) if i == 1 else poly((13, 45), (25, 45), (19, 57)))
    )
    if i == 2:
        palace = oval(0, 18, 27, 11)
    fire = twin(poly((0, 9), (18, 17), (23, 37), (13, 24), (12, 32), (0, 19)))
    sky = [
        ring(26, 33),
        ring(28, 31) + twin(rect(27, 43, 3, 43)),
        ring(33, 10).rotate(18).translate((15, 2)),
    ][i]
    design = Design(name)
    mass = 0
    for part, color, shape, y in zip(
        names, colors, [frame, goat, palace, fire, sky, rect(0, 6, 40, 8)], [-6, 0, 4, -3, 8, 10]
    ):
        a = slab(shape, y, 3 if y != 10 else 20)
        mass += a.volume() * 0.00124
        design.add(part, mesh(a), color=color)
    path = design.write(Path("concepts") / name)
    print(name, mass)
    render(path, path.parent / "study.png", camera=(8, -73), size=420)
