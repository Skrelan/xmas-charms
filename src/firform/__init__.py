"""Local geometry infrastructure. Author geometry with upstream libraries."""

from .contracts import Assembly, Connection, Part, Profile
from .geometry import Design, as_mesh

__all__ = ["Assembly", "Connection", "Design", "Part", "Profile", "as_mesh"]
