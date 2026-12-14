"""Optional Mitsuba studio lighting for cadkit assembly meshes (visual approximation)."""

import sys
import tempfile
from pathlib import Path

import mitsuba as mi
import numpy as np

from cadkit.geometry import parts

mi.set_variant("scalar_rgb")
T = mi.ScalarTransform4f


def studio(path, output, az=-83, size=700, samples=12, *, angle=None, portrait=False, detail=False):
    theta = np.radians(az)
    turning = angle is not None
    items = parts(path)
    ivory = any(p.color.lower() == "#fff0cc" for p, _ in items)
    camera = [
        240 * np.cos(theta),
        240 * np.sin(theta),
        (68 if portrait else 53) if ivory else (19 if portrait else (50 if turning else 78)),
    ]
    scene = {
        "type": "scene",
        "integrator": {"type": "path", "max_depth": 5},
        "sensor": {
            "type": "perspective",
            "fov": 28 if turning else 26,
            "to_world": T.look_at(
                origin=camera, target=[0, 0, 51 if turning else 48], up=[0, 0, 1]
            ),
            "film": {
                "type": "hdrfilm",
                "width": size,
                "height": size,
                "rfilter": {"type": "gaussian"},
            },
            "sampler": {"type": "independent", "sample_count": samples},
        },
        "ambient": {"type": "constant", "radiance": {"type": "rgb", "value": [0.23, 0.24, 0.29]}},
        "floor": {
            "type": "rectangle",
            "to_world": T.translate([0, 0, -0.05]) @ T.scale(4500),
            "bsdf": {
                "type": "diffuse",
                "reflectance": {"type": "rgb", "value": [0.42, 0.32, 0.23]},
            },
        },
    }
    if detail:
        items = [(p, m) for p, m in items if p.id == "ship"]
        bounds = items[0][1].bounds
        camera[2] = 98
        scene["sensor"]["fov"] = 12.8
        scene["sensor"]["to_world"] = T.look_at(
            origin=camera, target=[0, 0, bounds[:, 2].mean()], up=[0, 0, 1]
        )
        scene["floor"]["to_world"] = T.translate([0, 0, bounds[0, 2] - 0.01]) @ T.scale(4500)
    if turning and not detail:
        margin = size // 10
        scene["sensor"]["film"].update(
            crop_width=size - 2 * margin, crop_height=size, crop_offset_x=margin, crop_offset_y=0
        )
    scene["wall"] = {
        "type": "rectangle",
        "to_world": T.translate([0, 125, 0]) @ T.rotate([1, 0, 0], 90) @ T.scale(600),
        "bsdf": {"type": "diffuse", "reflectance": {"type": "rgb", "value": [0.15, 0.105, 0.085]}},
    }
    if ivory:
        scene["wall"]["bsdf"]["reflectance"]["value"] = [0.04, 0.088, 0.145]
        scene["floor"]["bsdf"]["reflectance"]["value"] = [0.11, 0.155, 0.21]
    for i, (pos, scale, light) in enumerate(
        [
            ([-95, -85, 125], 58 if portrait else 65, [6, 5, 4]),
            ([105, 45, 115], 36 if portrait else 45, [8, 6, 4]),
            ([110, -40, 60], 30 if portrait else 43, [2, 2.4, 3.4]),
        ]
    ):
        if ivory:
            light = [[4.5, 4, 3.7], [5, 6, 8], [3.6, 3.9, 4.6]][i]
            scale = [50, 38, 34][i]
        scene[f"light{i}"] = {
            "type": "rectangle",
            "to_world": T.look_at(origin=pos, target=[0, 0, 45], up=[0, 0, 1]) @ T.scale(scale),
            "emitter": {"type": "area", "radiance": {"type": "rgb", "value": light}},
        }
    with tempfile.TemporaryDirectory() as tmp:
        for part, m in items:
            if turning and part.id in {"ship", "wheel"}:
                import trimesh

                m.apply_transform(trimesh.transformations.rotation_matrix(angle, [0, 0, 1]))
            dst = Path(tmp) / (part.id + ".ply")
            m.export(dst, vertex_normal=False, include_attributes=False)
            color = np.array(list(bytes.fromhex(part.color[1:]))) / 255
            if ivory and part.id == "ribbons":
                color *= 0.86
            scene[part.id] = {
                "type": "ply",
                "filename": str(dst),
                "face_normals": True,
                "bsdf": {
                    "type": "principled",
                    "base_color": {"type": "rgb", "value": (color**2.2).tolist()},
                    "metallic": 0.57
                    if part.id == "wheel" or part.color.lower() == "#edaf43"
                    else 0.08,
                    "roughness": 0.39,
                },
            }
        image = mi.render(mi.load_dict(scene), seed=71)
        mi.util.write_bitmap(str(output), image)


if __name__ == "__main__":
    folder = Path(sys.argv[1])
    if sys.argv[2:3] == ["detail"]:
        studio(
            folder / "assembly.json",
            folder / "galleon.png",
            -76,
            720,
            72,
            portrait=True,
            detail=True,
        )
    elif sys.argv[2:3] == ["portrait"]:
        studio(
            folder / "assembly.json",
            folder / "portrait.png",
            -93,
            1000,
            112,
            angle=0,
            portrait=True,
        )
    elif sys.argv[2:3] == ["motion"]:
        frames = folder / "frames"
        frames.mkdir()
        for i in range(48):
            studio(
                folder / "assembly.json",
                frames / f"{i:03d}.png",
                -95,
                440,
                12,
                angle=2 * np.pi * i / 48,
            )
    else:
        studio(folder / "assembly.json", folder / "studio.png", *map(int, sys.argv[2:]))
