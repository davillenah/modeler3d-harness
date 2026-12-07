"""Design layer: flat panels (tables, modules) resting on a horizontal member of the design layer.

The low edge of each panel lies on the top face of the member; the modeller works out the position along the member, the
height and the turn. Nothing is placed by absolute coordinates (ADR 0007). A mount that cannot be resolved adds nothing
and is named as an open matter.
"""
import math

from modeler3d.shared.kits import KitResult
from modeler3d.shared.model import Box, Element, Part, Placement, slug
from modeler3d.shared.sections import depth
from modeler3d.shared.transform import faces_across_the_rows

IFC_CLASS = "IfcSolarDevice"
SOURCE = "inputs.mounts"
NUMBERS = ("size_along_m", "slope_length_m", "thickness_m", "tilt_deg", "facing_deg", "first_along_m", "pitch_m")


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def _gaps(mount, materials):
    found = [f"{key} is missing or not a valid number" for key in NUMBERS if not _number(mount.get(key))]
    found += [f"{key} must be above zero" for key in ("size_along_m", "slope_length_m", "thickness_m")
              if _number(mount.get(key)) and mount[key] <= 0]
    count = mount.get("count")
    if not isinstance(count, int) or isinstance(count, bool) or count < 1:
        found.append("count must be a whole number of one or more")
    if mount.get("material") not in materials:
        found.append(f"material {mount.get('material')!r} is not defined in the model basis")
    return found


def _rail(mount, members, parts):
    """``(element, part, problem)`` of the member the panels rest on."""
    element = next((e for e in members if e.id == mount.get("on")), None)
    if element is None:
        return None, None, f"the member {mount.get('on')!r} is not in the design layer"
    if element.placement.pitch_deg:
        return None, None, f"the member {element.id} is not horizontal"
    return element, parts[element.part], ""


def _checks(mount, rail, part):
    """What cannot be built even with every number given: the face, the reach along the member."""
    found = []
    if mount["tilt_deg"] and not faces_across_the_rows(rail.placement.yaw_deg, mount["facing_deg"]):
        found.append(f"the face looks at {mount['facing_deg']:g} deg but the member runs along "
                     f"{rail.placement.yaw_deg:g} deg: they must be at a right angle")
    last = mount["first_along_m"] + (mount["count"] - 1) * mount["pitch_m"]
    low = mount["first_along_m"] - mount["size_along_m"] / 2
    if low < 0 or last + mount["size_along_m"] / 2 > part.shape.length_m:
        found.append("the panels reach beyond the ends of the member")
    return found


def _centre_z(rail, part, mount):
    """The low edge of the panel lies on the top face of the member."""
    tilt = math.radians(mount["tilt_deg"])
    top = rail.placement.z_m + depth(part.shape.section) / 2
    return top + mount["slope_length_m"] / 2 * math.sin(tilt) + mount["thickness_m"] / 2 * math.cos(tilt)


def _place(mount, rail, part, index, z_m):
    bearing, facing = math.radians(rail.placement.yaw_deg), math.radians(mount["facing_deg"])
    along = mount["first_along_m"] + index * mount["pitch_m"] - part.shape.length_m / 2
    offset = mount.get("across_offset_m", 0.0)
    return Placement(rail.placement.x_m + along * math.sin(bearing) + offset * math.sin(facing),
                     rail.placement.y_m + along * math.cos(bearing) + offset * math.cos(facing), z_m,
                     rail.placement.yaw_deg, mount["tilt_deg"], mount["facing_deg"])


def _build_one(mount, members, parts, materials, discipline):
    identifier = slug(mount.get("id", ""))
    rail, rail_part, problem = _rail(mount, members, parts)
    problems = ([] if identifier else ["a mount needs an id"]) + ([problem] if problem else [])
    problems += _gaps(mount, materials)
    if not problems:
        problems = _checks(mount, rail, rail_part)
    if problems:
        return None, [], [f"mount {identifier or '?'}: {text}" for text in problems]
    mm = round
    part = Part(f"{discipline}.panel-{mm(mount['size_along_m'] * 1000)}x{mm(mount['slope_length_m'] * 1000)}"
                f"x{mm(mount['thickness_m'] * 1000)}", "panel",
                Box(mount["size_along_m"], mount["slope_length_m"], mount["thickness_m"]), mount["material"])
    z_m = _centre_z(rail, rail_part, mount)
    elements = [Element(f"{discipline}.panel.{identifier}-{i + 1}", discipline, f"{discipline}-panels", IFC_CLASS,
                        part.id, _place(mount, rail, rail_part, i, z_m), SOURCE, {"on": rail.id, "index": i + 1},
                        layer="design") for i in range(mount["count"])]
    return part, elements, []


def build(mounts, members, member_parts, material_ids, discipline):
    """``mounts``: list of ``{id, on, count, first_along_m, pitch_m, size_along_m, slope_length_m, thickness_m,
    tilt_deg, facing_deg, material, across_offset_m?}``; ``members`` are the elements of the design layer."""
    parts, elements, matters = {}, [], []
    by_id = {part.id: part for part in member_parts}
    for mount in mounts:
        part, built, problems = _build_one(mount, members, by_id, material_ids, discipline)
        matters += problems
        if part is not None:
            parts.setdefault(part.id, part)
            elements += built
    return KitResult(tuple(parts.values()), tuple(elements), tuple(matters))
