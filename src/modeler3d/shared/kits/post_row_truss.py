"""Base layer: a row of lattice posts on pad footings carrying a long lattice truss (a pipe or cable rack).

Not a discipline: every value comes from the project inputs (a survey) and nothing is built from a declaration that is
not complete (rule 25). The number of posts and their spacing are parameters: the length of the truss follows from
them (``end_overhang_m`` at both ends), and the panels of posts and truss are counted from the heights and lengths, so
changing a count or a distance rebuilds the whole structure. Elements carry the layer ``base``; the top chords carry an
``anchor`` port where later layers (panel mounts) can rest (ADR 0007).
"""
import math

from modeler3d.shared.kits import KitResult
from modeler3d.shared.kits.base_structure import DISCIPLINE, _frame, _group, _number
from modeler3d.shared.kits.members import _line
from modeler3d.shared.kits.posts import section_code
from modeler3d.shared.model import Box, Element, Extrusion, Part, Placement, Port
from modeler3d.shared.sections import depth as depth_of
from modeler3d.shared.sections import profile_from

LAYOUT = "post-row-truss"
SYSTEM = "existing-structure"
SOURCE = "inputs.base"
GROUPS = {"origin": ("east_m", "north_m"), "footing": ("length_m", "width_m", "height_m"),
          "post": ("plan_along_m", "plan_across_m", "panel_height_m"),
          "truss": ("width_m", "depth_m", "panel_length_m")}
NUMBERS = ("axis_bearing_deg", "height_m", "post_spacing_m", "end_overhang_m")
POSITIVE = {"height_m", "post_spacing_m", "length_m", "width_m", "plan_along_m", "plan_across_m", "panel_height_m",
            "depth_m", "panel_length_m"}


def _whole(spec, key):
    value = spec.get(key)
    return isinstance(value, int) and not isinstance(value, bool) and value >= 1


def gaps(spec, material_ids):
    """What the survey lacks or gets wrong, in words."""
    found = [f"base: {key} is missing or not a valid number" for key in NUMBERS
             if not _number(spec.get(key)) or (key in POSITIVE and spec[key] <= 0)
             or (key == "end_overhang_m" and spec[key] < 0)]
    found += [] if _whole(spec, "post_count") else ["base: post_count must be a whole number of one or more"]
    for name, keys in GROUPS.items():
        group = _group(spec, name)
        found += [f"base: {name}.{key} is missing or not a valid number" for key in keys
                  if not _number(group.get(key)) or (name != "origin" and group[key] <= 0)]
    for key in ("steel", "concrete"):
        if _group(spec, "materials").get(key) not in material_ids:
            found.append(f"base: material {key} {_group(spec, 'materials').get(key)!r} is not defined in the model basis")
    return found


class _Builder:
    """Collects parts (one per distinct shape) and elements; a member is a line between two points of the model."""

    def __init__(self, spec, at, sections, prefix="base", discipline=DISCIPLINE, layer="base", system=SYSTEM,
                 source=SOURCE, label="existing"):
        self.spec, self.at, self.sections = spec, at, sections
        self.prefix, self.discipline, self.layer, self.system, self.source, self.label =             prefix, discipline, layer, system, source, label
        self.parts, self.elements = {}, []

    def point(self, along, across, z):
        east, north = self.at(along, across)
        return (east, north, z)

    def member(self, identifier, ifc_class, start, end, kind, ports=(), properties=None, material=None):
        section = self.sections[kind]
        length, bearing, pitch = _line(start, end)
        code = f"{self.prefix}.{kind}-{section_code(section)}-{round(length * 1000)}"
        if code not in self.parts:
            material = material or self.spec["materials"]["steel"]
            self.parts[code] = Part(code, f"{self.label} {kind}", Extrusion(section, length, "x"), material)
        mid = [(a + b) / 2 for a, b in zip(start, end)]
        where = Placement(mid[0], mid[1], mid[2], bearing, pitch_deg=pitch)
        self.elements.append(Element(identifier, self.discipline, self.system, ifc_class, code, where, self.source,
                                     properties or {}, ports, self.layer))

    def box(self, identifier, ifc_class, name, size, centre, material):
        code = f"{self.prefix}.{name}-{'x'.join(str(round(s * 1000)) for s in size)}"
        if code not in self.parts:
            self.parts[code] = Part(code, f"{self.label} {name}", Box(*size), material)
        east, north = self.at(centre[0], centre[1])
        self.elements.append(Element(identifier, self.discipline, self.system, ifc_class, code,
                                     Placement(east, north, centre[2], self.spec["axis_bearing_deg"]), self.source, {}, (),
                                     self.layer))


def _frames(builder, prefix, corners, z0, z1, panels):
    """A rectangular lattice face: ``corners`` are two ``(along, across)`` ends; ties at each level and zig-zag diagonals."""
    (a0, c0), (a1, c1) = corners
    step = (z1 - z0) / panels
    for level in range(panels + 1):
        z = z0 + level * step
        builder.member(f"{prefix}.tie-{level}", "IfcMember", builder.point(a0, c0, z), builder.point(a1, c1, z), "tie")
    for panel in range(panels):
        low, high = z0 + panel * step, z0 + (panel + 1) * step
        start, end = ((a0, c0), (a1, c1)) if panel % 2 == 0 else ((a1, c1), (a0, c0))
        builder.member(f"{prefix}.diagonal-{panel}", "IfcMember", builder.point(*start, low), builder.point(*end, high),
                       "diagonal")


def _post(builder, spec, index, along, base_z, top_z):
    post, a, b = spec["post"], spec["post"]["plan_along_m"], spec["post"]["plan_across_m"]
    panels = max(1, round((top_z - base_z) / post["panel_height_m"]))
    footing = spec["footing"]
    concrete = spec["materials"]["concrete"]
    name = f"base.post-{index}"
    builder.box(f"{name}.footing", "IfcFooting", "footing", (footing["length_m"], footing["width_m"], footing["height_m"]),
                (along, 0.0, footing["height_m"] / 2), concrete)
    for number, (da, db) in enumerate(((-a / 2, -b / 2), (a / 2, -b / 2), (-a / 2, b / 2), (a / 2, b / 2)), start=1):
        top = Port("top", "anchor", (0.0, 0.0, 0.0))
        builder.member(f"{name}.leg-{number}", "IfcColumn", builder.point(along + da, db, base_z),
                       builder.point(along + da, db, top_z), "leg", (top,), {"post": index})
    faces = {"front": ((along - a / 2, -b / 2), (along + a / 2, -b / 2)), "back": ((along - a / 2, b / 2), (along + a / 2, b / 2)),
             "left": ((along - a / 2, -b / 2), (along - a / 2, b / 2)), "right": ((along + a / 2, -b / 2), (along + a / 2, b / 2))}
    for face, corners in faces.items():
        _frames(builder, f"{name}.{face}", corners, base_z, top_z, panels)


def _truss(builder, spec, length, z0, z1):
    truss = spec["truss"]
    chord = depth_of(builder.sections["chord"])
    brace = depth_of(builder.sections["tie"])
    half, panels = truss["width_m"] / 2 - chord / 2, max(1, round(length / truss["panel_length_m"]))
    start, z0, z1 = -spec["end_overhang_m"], z0 + chord / 2, z1 - chord / 2  # centre lines: the outside is the survey's
    for number, (across, z) in enumerate(((-half, z0), (half, z0), (-half, z1), (half, z1)), start=1):
        top = (Port("top", "anchor", (0.0, 0.0, 0.0)),) if z == z1 else ()
        builder.member(f"base.truss.chord-{number}", "IfcBeam", builder.point(start, across, z),
                       builder.point(start + length, across, z), "chord", top)
    start, step = start + brace / 2, (length - brace) / panels
    for station in range(panels + 1):
        along = start + station * step
        for side, across in (("a", -half), ("b", half)):
            builder.member(f"base.truss.upright-{station}-{side}", "IfcMember", builder.point(along, across, z0),
                           builder.point(along, across, z1), "tie")
        for level, z in (("bottom", z0), ("top", z1)):
            builder.member(f"base.truss.cross-{level}-{station}", "IfcMember", builder.point(along, -half, z),
                           builder.point(along, half, z), "tie")
    for panel in range(panels):
        a0, a1 = start + panel * step, start + (panel + 1) * step
        forward = panel % 2 == 0
        for side, across in (("a", -half), ("b", half)):
            low, high = (a0, a1) if forward else (a1, a0)
            builder.member(f"base.truss.web-{panel}-{side}", "IfcMember", builder.point(low, across, z0),
                           builder.point(high, across, z1), "diagonal")
        for level, z in (("bottom", z0), ("top", z1)):
            builder.member(f"base.truss.plan-{level}-{panel}", "IfcMember", builder.point(a0, -half, z),
                           builder.point(a1, half, z), "diagonal")


def build(spec, material_ids):
    """The existing structure as a ``KitResult``; ``spec`` is the ``base`` block of the intake inputs."""
    matters = gaps(spec, material_ids)
    sections, requests = {}, ()
    for kind, source in (("leg", "post.leg"), ("tie", "post.tie"), ("diagonal", "post.diagonal"), ("chord", "truss.chord")):
        owner, name = source.split(".")
        section, found, _ = profile_from(_group(_group(spec, owner), name), f"base.{source}", DISCIPLINE)
        sections[kind] = section
        matters += list(found)
    if not matters:
        post_count, drop = spec["post_count"], spec["footing"]["height_m"]
        depth = spec["truss"]["depth_m"]
        if spec["height_m"] <= drop + depth:
            matters.append("base: height_m does not clear the footing and the truss depth")
    if matters:
        return KitResult(matters=tuple(matters))
    builder = _Builder(spec, _frame(dict(spec, origin=spec["origin"])), sections)
    base_z, top_z = spec["footing"]["height_m"], spec["height_m"] - spec["truss"]["depth_m"]
    length = (post_count - 1) * spec["post_spacing_m"] + 2 * spec["end_overhang_m"]
    for index in range(post_count):
        _post(builder, spec, index, index * spec["post_spacing_m"], base_z, top_z)
    _truss(builder, spec, length, top_z, spec["height_m"])
    return KitResult(tuple(builder.parts.values()), tuple(builder.elements))


def truss_geometry(spec):
    """Key coordinates of the truss, in the frame of the rack (along, across, up), shared with the layers on top of it.

    ``stations``: along positions of the uprights; ``outer``: across position of the outer face of the chords;
    ``low`` and ``high``: the underside of the bottom chords and the top of the top chords.
    """
    truss, chord, brace = spec["truss"], spec["truss"]["chord"]["side_m"], spec["post"]["tie"]["side_m"]
    length = (spec["post_count"] - 1) * spec["post_spacing_m"] + 2 * spec["end_overhang_m"]
    panels = max(1, round(length / truss["panel_length_m"]))
    start, step = -spec["end_overhang_m"] + brace / 2, (length - brace) / panels
    return {"stations": [start + k * step for k in range(panels + 1)], "outer": truss["width_m"] / 2, "chord_m": chord,
            "low": spec["height_m"] - truss["depth_m"], "high": spec["height_m"], "start_m": -spec["end_overhang_m"],
            "length_m": length}
