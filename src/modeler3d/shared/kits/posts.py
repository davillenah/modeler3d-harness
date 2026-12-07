"""Posts under the tables of the photovoltaic array.

The photovoltaic harness declares where the posts stand along a table, how deep they are buried and their section; the
modeller works out their height from the table above, and asks back when the declaration is incomplete.
"""
import math

from modeler3d.contracts.envelope import Request
from modeler3d.shared.model import Element, Extrusion, Part, Placement, slug
from modeler3d.shared.sections import profile_from

DISCIPLINE = "photovoltaic"
NAME = "structure.posts"
SYSTEM = "pv-structure"
IFC_CLASS = "IfcColumn"
REASON = ("posts under the tables: along_offsets_m (from the centre of the table, along its rows), embedment_m "
          "(buried depth) and the section (section and its measures)")


def _numbers(value):
    return isinstance(value, list) and bool(value) and all(isinstance(v, (int, float)) for v in value)


def declaration_gaps(spec):
    """What the declaration lacks, in words. The section is checked apart by ``profile_from``."""
    found = []
    if not _numbers(spec.get("along_offsets_m")):
        found.append("along_offsets_m must list the positions of the posts along the table")
    embedment = spec.get("embedment_m")
    if not isinstance(embedment, (int, float)) or embedment < 0:
        found.append("embedment_m must be zero or more")
    return found


def section_code(section):
    """A short, stable text for the identifier of a part: ``c100`` round 100 mm, ``r50x40w3`` hollow rectangle."""
    data = section.to_dict(3)
    sizes = [data[k] for k in ("diameter_m", "width_m", "height_m") if k in data]
    code = ("c" if data["kind"] == "circle" else "r") + "x".join(str(round(s * 1000)) for s in sizes)
    return code + (f"w{round(data['wall_m'] * 1000)}" if "wall_m" in data else "")


def underside_m(table, thickness_m):
    """Height of the underside of a table straight under its centre."""
    tilt = math.radians(table.placement.tilt_deg)
    return table.placement.z_m - thickness_m / 2 / math.cos(tilt)


def _post(table, index, offset_m, part, top_m, embedment_m):
    bearing = math.radians(table.placement.yaw_deg)
    where = Placement(table.placement.x_m + offset_m * math.sin(bearing),
                      table.placement.y_m + offset_m * math.cos(bearing), (top_m - embedment_m) / 2,
                      table.placement.yaw_deg)
    return Element(f"{DISCIPLINE}.post.{slug(table.id.rsplit('.', 1)[1])}-{index}", DISCIPLINE, SYSTEM, IFC_CLASS,
                   part.id, where, NAME, {"table": table.id, "index": index})


def build_posts(tables, thickness_m, spec, material):
    """``(parts, elements, matters, requests)``: nothing is built from a declaration that is not complete."""
    gaps = declaration_gaps(spec)
    section, matters, requests = profile_from(spec, NAME, DISCIPLINE)
    if gaps:
        requests += (Request(NAME, DISCIPLINE, "; ".join(gaps)),)
        matters += tuple(f"{NAME}: {gap}" for gap in gaps)
    if gaps or section is None:
        return (), (), matters, requests
    parts, elements = {}, []
    for table in tables:
        top = underside_m(table, thickness_m)
        length = top + spec["embedment_m"]
        if length <= 0:
            return (), (), (f"{NAME}: the table {table.id} is not above the ground",), ()
        part = Part(f"{DISCIPLINE}.post-{section_code(section)}-{round(length * 1000)}", "post",
                    Extrusion(section, length, "z"), material)
        parts.setdefault(part.id, part)
        elements += [_post(table, i + 1, offset, part, top, spec["embedment_m"])
                     for i, offset in enumerate(spec["along_offsets_m"])]
    return tuple(parts.values()), tuple(elements), (), ()
