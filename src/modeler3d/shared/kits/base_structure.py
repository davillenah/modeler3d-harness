"""Base layer: an existing portal structure (posts, footings, base plates, beams) built from a survey.

Not a discipline: the values come from the project inputs, never from an envelope. A value that was not surveyed is an
open matter and nothing is built from a declaration that is not complete (rule 25). The elements carry the layer
``base`` and an ``anchor`` port at the top of every post, where later layers can rest (ADR 0007).
"""
import math

from modeler3d.shared.kits import KitResult
from modeler3d.shared.kits.posts import section_code
from modeler3d.shared.model import Box, Element, Extrusion, Part, Placement, Port
from modeler3d.shared.sections import depth as section_depth
from modeler3d.shared.sections import profile_from

DISCIPLINE = "base"
SYSTEM = "existing-structure"
SOURCE = "inputs.base"
NUMBERS = ("axis_bearing_deg", "width_m", "height_m", "portal_spacing_m")
GROUPS = {"origin": ("east_m", "north_m"), "footing": ("length_m", "width_m", "height_m"),
          "plate": ("side_m", "thickness_m")}
POSITIVE = {"width_m", "height_m", "portal_spacing_m", "length_m", "side_m", "thickness_m"}


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _group(spec, name):
    value = spec.get(name)
    return value if isinstance(value, dict) else {}


def _bad(key, value):
    return not _number(value) or (key in POSITIVE and value <= 0) or (key == "height_m" and value <= 0)


def gaps(spec, material_ids):
    """What the survey lacks or gets wrong, in words."""
    found = [f"base: {key} is missing or not a valid number" for key in NUMBERS if _bad(key, spec.get(key))]
    count = spec.get("portal_count")
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        found.append("base: portal_count must be a whole number of one or more")
    for name, keys in GROUPS.items():
        found += [f"base: {name}.{key} is missing or not a valid number" for key in keys
                  if _bad(key, _group(spec, name).get(key))]
    for key in ("steel", "concrete"):
        material = _group(spec, "materials").get(key)
        if material not in material_ids:
            found.append(f"base: material {key} {material!r} is not defined in the model basis")
    return found


def _frame(spec):
    """Positions in the model frame: along the rack axis (bearing, clockwise from north) and across it."""
    bearing = math.radians(spec["axis_bearing_deg"])
    origin = spec["origin"]

    def at(along_m, across_m):
        return (origin["east_m"] + along_m * math.sin(bearing) + across_m * math.cos(bearing),
                origin["north_m"] + along_m * math.cos(bearing) - across_m * math.sin(bearing))
    return at


def _element(identifier, ifc_class, part, point, z_m, yaw, properties=None, ports=()):
    where = Placement(point[0], point[1], z_m, yaw)
    return Element(identifier, DISCIPLINE, SYSTEM, ifc_class, part.id, where, SOURCE, properties or {}, ports, "base")


def _parts(spec, post, beam):
    footing, plate = spec["footing"], spec["plate"]
    post_length = spec["height_m"] - footing["height_m"] - plate["thickness_m"]
    mm = lambda value: round(value * 1000)  # noqa: E731 - identifier text only
    steel, concrete = spec["materials"]["steel"], spec["materials"]["concrete"]
    return {
        "post": Part(f"base.post-{section_code(post)}-{mm(post_length)}", "existing post",
                     Extrusion(post, post_length, "z"), steel),
        "footing": Part(f"base.footing-{mm(footing['length_m'])}x{mm(footing['width_m'])}x{mm(footing['height_m'])}",
                        "existing footing",
                        Box(footing["length_m"], footing["width_m"], footing["height_m"]), concrete),
        "plate": Part(f"base.plate-{mm(plate['side_m'])}x{mm(plate['thickness_m'])}", "existing base plate",
                      Box(plate["side_m"], plate["side_m"], plate["thickness_m"]), steel),
        "cross": Part(f"base.cross-{section_code(beam)}-{mm(spec['width_m'])}", "existing cross beam",
                      Extrusion(beam, spec["width_m"]), steel),
        "chord": Part(f"base.chord-{section_code(beam)}-{mm(spec['portal_spacing_m'])}", "existing chord",
                      Extrusion(beam, spec["portal_spacing_m"]), steel)}, post_length


def _portal(index, spec, parts, post_length, at, depth):
    footing, plate, bearing = spec["footing"], spec["plate"], spec["axis_bearing_deg"]
    along = index * spec["portal_spacing_m"]
    elements, top_beam_z = [], spec["height_m"] - depth / 2
    base_z = footing["height_m"] + plate["thickness_m"]
    for side, across in ((1, -spec["width_m"] / 2), (2, spec["width_m"] / 2)):
        point, name = at(along, across), f"base.portal-{index}"
        top = Port("top", "anchor", (0.0, 0.0, post_length / 2))
        elements += [
            _element(f"{name}.footing-{side}", "IfcFooting", parts["footing"], point, footing["height_m"] / 2, bearing),
            _element(f"{name}.plate-{side}", "IfcPlate", parts["plate"], point,
                     footing["height_m"] + plate["thickness_m"] / 2, bearing),
            _element(f"{name}.post-{side}", "IfcColumn", parts["post"], point, base_z + post_length / 2, bearing,
                     properties={"portal": index}, ports=(top,))]
    cross = _element(f"base.portal-{index}.cross", "IfcBeam", parts["cross"], at(along, 0), top_beam_z, bearing + 90,
                     properties={"portal": index})
    return elements + [cross]


def _bays(spec, parts, at, depth):
    z_m, bearing, width = spec["height_m"] - depth / 2, spec["axis_bearing_deg"], spec["width_m"]
    return [_element(f"base.bay-{i}.chord-{side}", "IfcBeam", parts["chord"],
                     at((i + 0.5) * spec["portal_spacing_m"], across), z_m, bearing, properties={"bay": i})
            for i in range(spec["portal_count"] - 1) for side, across in ((1, -width / 2), (2, width / 2))]


def build(spec, material_ids):
    """The existing structure as a ``KitResult``; ``spec`` is the ``base`` block of the intake inputs."""
    matters = gaps(spec, material_ids)
    post, post_matters, _ = profile_from(_group(spec, "post"), "base.post", DISCIPLINE)
    beam, beam_matters, _ = profile_from(_group(spec, "beam"), "base.beam", DISCIPLINE)
    matters += list(post_matters + beam_matters)
    if not matters and spec["height_m"] <= spec["footing"]["height_m"] + spec["plate"]["thickness_m"]:
        matters.append("base: height_m does not clear the footing and the base plate")
    if matters:
        return KitResult(matters=tuple(matters))
    parts, post_length = _parts(spec, post, beam)
    at, depth = _frame(spec), section_depth(beam)
    elements = [e for i in range(spec["portal_count"]) for e in _portal(i, spec, parts, post_length, at, depth)]
    elements += _bays(spec, parts, at, depth)
    return KitResult(tuple(parts.values()), tuple(elements))
