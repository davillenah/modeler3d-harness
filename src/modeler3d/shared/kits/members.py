"""Design layer: linear members (beams, cables) that join anchors of the base, or the ground below an anchor.

Not a discipline: the members are declared in the project inputs and placed by reference to the anchor ports of the
base elements, never by absolute coordinates (ADR 0007). A member that cannot be resolved adds nothing and is named
as an open matter. The modeller works out the length, the bearing and the pitch.
"""
import math

from modeler3d.shared.kits import KitResult
from modeler3d.shared.kits.posts import section_code
from modeler3d.shared.model import Circle, Element, Extrusion, Part, Placement, slug
from modeler3d.shared.sections import profile_from
from modeler3d.shared.transform import axes

KINDS = {"beam": "IfcBeam", "cable": "IfcCableCarrierSegment"}
SOURCE = "inputs.members"


def _number(value):
    return isinstance(value, (int, float)) and not isinstance(value, bool)


def anchor_point(base_elements, end):
    """World point of an end, ``(point, problem)``: anchor port plus offset (east, north, up); ``to_ground`` drops it."""
    element = next((e for e in base_elements if e.id == end.get("anchor")), None)
    port = None if element is None else next((p for p in element.ports if p.id == end.get("port", "top")), None)
    offset = end.get("offset_m", [0.0, 0.0, 0.0])
    if port is None:
        return None, f"anchor {end.get('anchor')!r} (port {end.get('port', 'top')!r}) is not in the base"
    if not isinstance(offset, list) or len(offset) != 3 or not all(_number(v) for v in offset):
        return None, "offset_m must list three numbers"
    x_axis, y_axis, z_axis = axes(element.placement.to_dict(9))
    centre = (element.placement.x_m, element.placement.y_m, element.placement.z_m)
    port_at = [centre[i] + port.offset_m[0] * x_axis[i] + port.offset_m[1] * y_axis[i] + port.offset_m[2] * z_axis[i]
               for i in range(3)]
    point = [a + o for a, o in zip(port_at, offset)]  # the offset is in world axes: east, north, up
    return ((point[0], point[1], 0.0 if end.get("to_ground") else point[2]), "")


def _line(start, end):
    """Length, bearing and pitch of the member that runs from ``start`` to ``end``."""
    dx, dy, dz = (e - s for s, e in zip(start, end))
    horizontal = math.hypot(dx, dy)
    return (math.sqrt(horizontal ** 2 + dz ** 2), math.degrees(math.atan2(dx, dy)) % 360,
            math.degrees(math.atan2(dz, horizontal)))


def _shape(member, materials):
    """``(section, problems)``: a cable has a diameter, a beam a section of the closed vocabulary."""
    problems = [] if member.get("material") in materials else \
        [f"material {member.get('material')!r} is not defined in the model basis"]
    if member.get("kind") == "cable":
        diameter = member.get("diameter_m")
        if not _number(diameter) or diameter <= 0:
            return None, problems + ["a cable needs diameter_m, above zero"]
        return Circle(diameter), problems
    section, matters, _ = profile_from(member.get("section") if isinstance(member.get("section"), dict) else {},
                                       f"members.{member.get('id')}", "members")
    return section, problems + [m.split(": ", 1)[-1] for m in matters]


def _build_one(member, base_elements, materials, discipline):
    """``(part, element, problems)`` of one member; the part and the element are None when anything is open."""
    identifier = slug(member.get("id", ""))
    problems = [] if identifier else ["a member needs an id"]
    problems += [] if member.get("kind") in KINDS else [f"kind must be one of {sorted(KINDS)}"]
    points = [anchor_point(base_elements, member.get(key) or {}) for key in ("from", "to")]
    problems += [problem for _, problem in points if problem]
    section, shape_problems = _shape(member, materials)
    problems += shape_problems
    if problems:
        return None, None, [f"member {identifier or '?'}: {problem}" for problem in problems]
    (start, _), (end, _) = points
    length, bearing, pitch = _line(start, end)
    if length <= 0:
        return None, None, [f"member {identifier}: both ends are the same point"]
    part = Part(f"{discipline}.{member['kind']}-{section_code(section)}-{round(length * 1000)}", member["kind"],
                Extrusion(section, length, "x"), member["material"])
    centre = [(a + b) / 2 for a, b in zip(start, end)]
    where = Placement(centre[0], centre[1], centre[2], bearing, pitch_deg=pitch)
    element = Element(f"{discipline}.{member['kind']}.{identifier}", discipline, f"{discipline}-structure",
                      KINDS[member["kind"]], part.id, where, SOURCE, {"from": member["from"].get("anchor")},
                      layer="design")
    return part, element, []


def build(members, base_elements, material_ids, discipline):
    """The members as a ``KitResult``. ``members``: list of ``{id, kind, from, to, section|diameter_m, material}``."""
    parts, elements, matters = {}, [], []
    for member in members:
        part, element, problems = _build_one(member, base_elements, material_ids, discipline)
        matters += problems
        if part is not None:
            parts.setdefault(part.id, part)
            elements.append(element)
    return KitResult(tuple(parts.values()), tuple(elements), tuple(matters))
