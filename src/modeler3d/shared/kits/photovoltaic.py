"""Kit of the photovoltaic discipline: one element for every table the layout places.

Reads only what the photovoltaic harness publishes (handoff profile ``cad-bim``). A missing value is never guessed:
it is named as an open matter and requested from its discipline.
"""
import math

from modeler3d.contracts.envelope import Request
from modeler3d.shared.kits import KitResult, posts
from modeler3d.shared.model import Box, Element, Part, Placement, slug
from modeler3d.shared.transform import faces_across_the_rows

DISCIPLINE = "photovoltaic"
SYSTEM = "pv-array"
IFC_CLASS = "IfcSolarDevice"
REFERENCES = ("low-edge", "centre")  # what site.mount_height measures
TABLE_NAMES = ("layout.placements", "layout.frame", "pv_module.datasheet", "array.tilt", "array.azimuth",
               "site.mount_height")
AREAS = "layout.areas"  # optional: an area may have a tilt and an azimuth of its own (another roof slope)
NAMES = (*TABLE_NAMES, AREAS, posts.NAME)
REASONS = {"layout.placements": "centre and size of every table", "layout.frame": "bearing of the rows",
           "pv_module.datasheet": "thickness of the module", "array.tilt": "tilt of the tables",
           "array.azimuth": "direction the tables face", "site.mount_height": "height of the tables above the ground"}


def missing_names(values):
    return [name for name in TABLE_NAMES if name not in values]


def _slope_length(placement, tilt_deg):
    """The tables are placed by their horizontal depth; the slope is longer by 1 / cos(tilt)."""
    return placement["size_across_m"] / math.cos(math.radians(tilt_deg))


def _centre_height(mount_height_m, reference, slope_m, tilt_deg):
    if reference == "centre":
        return mount_height_m
    return mount_height_m + slope_m / 2 * math.sin(math.radians(tilt_deg))


def _part(along_m, slope_m, thickness_m, material):
    return Part(f"{DISCIPLINE}.table-{round(along_m * 1000)}x{round(slope_m * 1000)}", "photovoltaic table",
                Box(along_m, slope_m, thickness_m), material)


def plane_of(placed, values, bearing_deg):
    """``(tilt, azimuth, bearing)`` of the table: the array's, or those of its area when the area has its own.

    A table of an area with its own azimuth looks at a right angle to its rows, so its rows run at that azimuth plus 90.
    """
    area = next((a for a in values.get(AREAS, ()) if a.get("id") == placed.get("area")), {})
    azimuth = area.get("azimuth_deg", values["array.azimuth"])
    own = "azimuth_deg" in area and area["azimuth_deg"] != values["array.azimuth"]
    return area.get("tilt_deg", values["array.tilt"]), azimuth, (azimuth + 90) % 360 if own else bearing_deg


def _element(placed, part, values, reference, bearing_deg):
    tilt, azimuth, bearing_deg = plane_of(placed, values, bearing_deg)
    slope = part.shape.size_y_m
    z_m = _centre_height(values["site.mount_height"], reference, slope, tilt)
    where = Placement(placed["east_m"], placed["north_m"], z_m, bearing_deg, tilt, azimuth)
    return Element(f"{DISCIPLINE}.table.{slug(placed['module'])}", DISCIPLINE, SYSTEM, IFC_CLASS, part.id, where,
                   "layout.placements", {"module_model": values["pv_module.datasheet"]["id"], "row": placed["row"]})


def _gaps(values, options):
    """Open matters and requests for what the kit cannot build without."""
    names = missing_names(values)
    matters = [f"photovoltaic: {name} is not published ({REASONS[name]})" for name in names]
    if options.get("mount_height_reference") not in REFERENCES:
        matters.append("photovoltaic: it is not declared whether site.mount_height measures the low edge or the centre")
    elif "layout.frame" in values and not isinstance(options["bearing"], (int, float)):
        matters.append("photovoltaic: layout.frame does not give the bearing of the rows")
    requests = [Request(name, DISCIPLINE, REASONS[name]) for name in names]
    return matters + _facing_matters(values, options, requests), requests


def _facing_matters(values, options, requests):
    """A tilted table looks at a right angle to its rows: otherwise the discipline is asked which one is right."""
    azimuth, tilt, bearing = values.get("array.azimuth"), values.get("array.tilt"), options.get("bearing")
    if None in (azimuth, tilt, bearing) or not tilt or faces_across_the_rows(bearing, azimuth):
        return []
    reason = f"the tables face {azimuth:g} deg but the rows run along {bearing:g} deg: they must be at a right angle"
    requests.append(Request("array.azimuth", DISCIPLINE, reason))
    return [f"photovoltaic: {reason}"]


def _with_posts(tables, values, options):
    """The tables, and the posts under them when the discipline declared them and the material is known."""
    thickness = values["pv_module.datasheet"]["thickness_m"]
    spec, material = values.get(posts.NAME), options.get("post_material")
    if spec is None:
        return KitResult(tables.parts, tables.elements, (f"photovoltaic: {posts.NAME} is not published",),
                         (Request(posts.NAME, DISCIPLINE, posts.REASON),))
    if material is None:
        return KitResult(tables.parts, tables.elements, ("photovoltaic: the material of the posts is not declared",))
    parts, elements, matters, requests = posts.build_posts(tables.elements, thickness, spec, material)
    return KitResult(tables.parts + parts, tables.elements + elements, matters, requests)


def build(values, options):
    """Tables and posts. ``options``: ``mount_height_reference``, ``material``, ``post_material``."""
    frame = values.get("layout.frame") or {}
    options = dict(options, bearing=frame.get("row_bearing_deg"))
    matters, requests = _gaps(values, options)
    if matters:
        return KitResult(matters=tuple(matters), requests=tuple(requests))
    thickness = values["pv_module.datasheet"]["thickness_m"]
    parts, elements = {}, []
    for placed in values["layout.placements"]:
        slope = _slope_length(placed, plane_of(placed, values, options["bearing"])[0])
        part = _part(placed["size_along_m"], slope, thickness, options["material"])
        parts.setdefault(part.id, part)
        elements.append(_element(placed, part, values, options["mount_height_reference"], options["bearing"]))
    return _with_posts(KitResult(tuple(parts.values()), tuple(elements)), values, options)
