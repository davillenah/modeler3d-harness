"""The neutral model: parts defined once, elements that use them, stable identifiers, fixed precision.

Pure data. Nothing here reads a file or knows a backend: SolidCraft scripts, IFC files and 2D views are generated
from ``Model.to_dict`` (ADR 0005).
"""
import re
from dataclasses import dataclass, field

from modeler3d.core.errors import ParameterError

IDENTIFIER = re.compile(r"^[a-z][a-z0-9_-]*(\.[a-z0-9][a-z0-9_-]*)+$")
DEFAULT_DECIMALS = 3
LAYERS = ("base", "design")  # base: what exists (ADR 0007); design: what a discipline adds


def slug(text):
    """A source name as part of an identifier: lower case, letters, digits and hyphens."""
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


def fixed(value, decimals=DEFAULT_DECIMALS):
    """A number with fixed precision; ``-0.0`` never appears, so equal models give equal files."""
    return round(value, decimals) + 0.0


@dataclass(frozen=True)
class Box:
    """Primitive shape: a box with its sides along the local axes (length x, width y, height z), in metres."""

    size_x_m: float
    size_y_m: float
    size_z_m: float

    def __post_init__(self):
        if min(self.size_x_m, self.size_y_m, self.size_z_m) <= 0:
            raise ParameterError(f"box sides must be positive: {self}")

    def to_dict(self, decimals):
        return {"kind": "box", "size_x_m": fixed(self.size_x_m, decimals), "size_y_m": fixed(self.size_y_m, decimals),
                "size_z_m": fixed(self.size_z_m, decimals)}


@dataclass(frozen=True)
class Circle:
    """Round section in the local y-z plane. With a wall it is a tube."""

    diameter_m: float
    wall_m: object = None

    def __post_init__(self):
        _check_section(self.diameter_m, self.wall_m, self.diameter_m)

    def to_dict(self, decimals):
        return _section("circle", {"diameter_m": self.diameter_m}, self.wall_m, decimals)


@dataclass(frozen=True)
class Rectangle:
    """Rectangular section: width along local y, height along local z. With a wall it is a hollow section."""

    width_m: float
    height_m: float
    wall_m: object = None

    def __post_init__(self):
        _check_section(self.width_m, self.wall_m, min(self.width_m, self.height_m))
        _check_section(self.height_m, self.wall_m, min(self.width_m, self.height_m))

    def to_dict(self, decimals):
        return _section("rectangle", {"height_m": self.height_m, "width_m": self.width_m}, self.wall_m, decimals)


@dataclass(frozen=True)
class Extrusion:
    """A section pushed along the local x axis (``axis`` "x") or the vertical (``axis`` "z", for posts).

    Only the modeller knows how a section becomes a solid.
    """

    section: object
    length_m: float
    axis: str = "x"

    def __post_init__(self):
        if self.length_m <= 0:
            raise ParameterError(f"the length must be positive: {self.length_m}")
        if self.axis not in ("x", "z"):
            raise ParameterError(f"the axis of an extrusion is x or z, not {self.axis!r}")

    def to_dict(self, decimals):
        return {"axis": self.axis, "kind": "extrusion", "length_m": fixed(self.length_m, decimals),
                "section": self.section.to_dict(decimals)}


def _check_section(size_m, wall_m, smallest_m):
    if size_m <= 0:
        raise ParameterError(f"section sizes must be positive: {size_m}")
    if wall_m is not None and not 0 < wall_m < smallest_m / 2:
        raise ParameterError(f"the wall {wall_m} must be positive and thinner than half the smallest side")


def _section(kind, sizes, wall_m, decimals):
    data = {"kind": kind, **{name: fixed(value, decimals) for name, value in sizes.items()}}
    return data if wall_m is None else {**data, "wall_m": fixed(wall_m, decimals)}


@dataclass(frozen=True)
class Part:
    """A distinct shape, defined once. ``material`` names a material of the model basis."""

    id: str
    name: str
    shape: Box
    material: str

    def to_dict(self, decimals):
        return {"id": self.id, "material": self.material, "name": self.name, "shape": self.shape.to_dict(decimals)}


@dataclass(frozen=True)
class Placement:
    """Where the centre of the part is, in the model frame (metres), and how it is turned.

    The local x axis of the part lies along ``yaw_deg``, a bearing measured clockwise from north. The part is then
    tilted ``tilt_deg`` about that axis, so that its face looks toward ``facing_deg``. A member or a cable is instead
    pitched: its local x axis rises ``pitch_deg`` above the horizontal along ``yaw_deg``.
    """

    x_m: float
    y_m: float
    z_m: float
    yaw_deg: float = 0.0
    tilt_deg: float = 0.0
    facing_deg: float = 0.0
    pitch_deg: float = 0.0  # rises the local x axis above the horizontal (members, cables); not combined with a tilt

    def __post_init__(self):
        if self.pitch_deg and self.tilt_deg:
            raise ParameterError("a placement is pitched or tilted, not both")

    def to_dict(self, decimals):
        return {name: fixed(getattr(self, name), decimals) for name in
                ("facing_deg", "pitch_deg", "tilt_deg", "x_m", "y_m", "yaw_deg", "z_m")}


@dataclass(frozen=True)
class Port:
    """A connection point of an element, at an offset from its centre, for the systems that run through it."""

    id: str
    kind: str
    offset_m: tuple = (0.0, 0.0, 0.0)

    def to_dict(self, decimals):
        return {"id": self.id, "kind": self.kind, "offset_m": [fixed(v, decimals) for v in self.offset_m]}


@dataclass(frozen=True)
class Element:
    """One use of a part. ``source`` names the published output it comes from, for traceability."""

    id: str
    discipline: str
    system: str
    ifc_class: str
    part: str
    placement: Placement
    source: str
    properties: dict = field(default_factory=dict)
    ports: tuple = ()
    layer: str = "design"

    def __post_init__(self):
        if not IDENTIFIER.match(self.id):
            raise ParameterError(f"invalid element identifier {self.id!r}: use dotted lower case words")
        if self.layer not in LAYERS:
            raise ParameterError(f"the layer of {self.id} is one of {LAYERS}, not {self.layer!r}")

    def to_dict(self, decimals):
        return {"discipline": self.discipline, "id": self.id, "ifc_class": self.ifc_class, "layer": self.layer,
                "part": self.part,
                "placement": self.placement.to_dict(decimals), "ports": [p.to_dict(decimals) for p in self.ports],
                "properties": dict(sorted(self.properties.items())), "source": self.source, "system": self.system}


@dataclass(frozen=True)
class Model:
    parts: tuple = ()
    elements: tuple = ()
    decimals: int = DEFAULT_DECIMALS

    def problems(self):
        """Broken references and repeated identifiers: a model with any of them is not written."""
        found = []
        for kind, items in (("part", self.parts), ("element", self.elements)):
            ids = [item.id for item in items]
            found += [f"{kind} identifier repeated: {name}" for name in sorted({i for i in ids if ids.count(i) > 1})]
        known = {part.id for part in self.parts}
        found += [f"{e.id}: unknown part {e.part}" for e in self.elements if e.part not in known]
        return found

    def to_dict(self):
        """Sorted by identifier, so the same design always gives the same text."""
        parts = sorted(self.parts, key=lambda p: p.id)
        elements = sorted(self.elements, key=lambda e: e.id)
        return {"elements": [e.to_dict(self.decimals) for e in elements], "length_unit": "m",
                "parts": [p.to_dict(self.decimals) for p in parts]}
