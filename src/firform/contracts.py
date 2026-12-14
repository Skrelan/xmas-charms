"""Version 1 artifact contracts. Coordinates: millimeters, right-handed, Z up."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field, model_validator

Positive = Annotated[float, Field(gt=0, allow_inf_nan=False)]
Nonnegative = Annotated[float, Field(ge=0, allow_inf_nan=False)]


def identity() -> list[list[float]]:
    return np.eye(4).tolist()


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Part(Contract):
    id: str = Field(pattern=r"^[a-zA-Z0-9][a-zA-Z0-9_-]*$")
    geometry: str
    source: str | None = None
    exports: dict[str, str] = Field(default_factory=dict)
    color: str = Field(default="#c5b358", pattern=r"^#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?$")
    material: str = "PLA"
    quantity: int = Field(default=1, ge=1, le=10000)
    transform: list[list[float]] = Field(default_factory=identity)
    print_transform: list[list[float]] = Field(default_factory=identity)
    visible: bool = True

    @model_validator(mode="after")
    def rigid_transforms(self) -> Part:
        for value in (self.transform, self.print_transform):
            m = np.asarray(value)
            if m.shape != (4, 4) or not np.isfinite(m).all():
                raise ValueError("transforms must be finite 4x4 matrices")
            if not np.allclose(m[3], [0, 0, 0, 1], atol=1e-9):
                raise ValueError("last transform row must be [0,0,0,1]")
            if not np.allclose(m[:3, :3].T @ m[:3, :3], np.eye(3), atol=1e-7):
                raise ValueError("only rigid transforms are supported (no scaling)")
            if not np.isclose(np.linalg.det(m[:3, :3]), 1, atol=1e-7):
                raise ValueError("transform rotation must have determinant +1")
        return self


class Connection(Contract):
    parts: tuple[str, str]
    method: str
    intentional_intersection: bool = False
    clearance_mm: Nonnegative | None = None
    notes: str = ""


class Assembly(Contract):
    schema_version: Literal["1.0"] = "1.0"
    id: str = Field(min_length=1)
    revision: str = "1"
    units: Literal["mm"] = "mm"
    parts: list[Part] = Field(min_length=1)
    connections: list[Connection] = Field(default_factory=list)
    printer_profile: str | None = None
    assembly_sequence: list[str] = Field(default_factory=list)
    constraints: dict[str, Any] = Field(default_factory=dict)
    validation_status: Literal["unverified", "failed", "geometry_checked"] = "unverified"

    @model_validator(mode="after")
    def references(self) -> Assembly:
        ids = [p.id for p in self.parts]
        if len(set(ids)) != len(ids):
            raise ValueError("part ids must be unique")
        for connection in self.connections:
            if not set(connection.parts) <= set(ids) or len(set(connection.parts)) != 2:
                raise ValueError("connection must reference two distinct existing parts")
        if not set(self.assembly_sequence) <= set(ids):
            raise ValueError("assembly sequence references unknown parts")
        return self


class Profile(Contract):
    schema_version: Literal["1.0"] = "1.0"
    id: str = "generic-fdm-pla"
    technology: Literal["FDM"] = "FDM"
    material: str = "PLA"
    density_g_cm3: Positive = 1.24
    build_volume_mm: tuple[Positive, Positive, Positive] = (220, 220, 250)
    nozzle_mm: Positive = 0.4
    layer_height_mm: Positive = 0.2
    min_feature_mm: Positive = 1.2
    preferred_wall_mm: Positive = 1.6
    overhang_angle_deg: float = Field(default=45, ge=0, le=90)
    supports: Literal["avoid", "allowed", "required"] = "avoid"
    mating_clearance_mm: Nonnegative = 0.25
    max_dimensions_mm: tuple[Positive, Positive, Positive] | None = None
    max_weight_g: Positive | None = None
    max_colors: int | None = Field(default=None, ge=1)
    max_parts: int | None = Field(default=None, ge=1)
    allowed_joining_methods: list[str] = Field(default_factory=list)
    adhesives_allowed: bool = True
    cleaning_targets: list[str] = Field(default_factory=list)
    durability_targets: list[str] = Field(default_factory=list)
    print_duration_target_minutes: Positive | None = None
    notes: list[str] = Field(default_factory=list)


def safe_path(root: Path, relative: str) -> Path:
    path = (root / relative).resolve()
    if Path(relative).is_absolute() or not path.is_relative_to(root.resolve()):
        raise ValueError(f"artifact path must stay inside package: {relative}")
    return path


def load_assembly(path: Path) -> Assembly:
    assembly = Assembly.model_validate_json(path.read_text())
    for part in assembly.parts:
        for value in [part.geometry, part.source, *part.exports.values()]:
            if value is not None:
                safe_path(path.parent, value)
    if assembly.printer_profile:
        safe_path(path.parent, assembly.printer_profile)
    return assembly


def write_json(path: Path, data: Any) -> None:
    """Write a new artifact; existing files are never replaced."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("x") as stream:
        json.dump(data, stream, indent=2, allow_nan=False)
        stream.write("\n")
