"""Design layer: panels that lean against a lattice truss, with the support and the fasteners that hold them.

The panels stand on a foot rail that rests on cantilever arms under the bottom chord of the truss, and their back face
touches the outer top corner of the top chord (the solution drawn by the designer: the panel leans on the structure).
The tilt is not an input: it follows from the geometry, the rise from the rail to the top chord and the horizontal
distance ``foot_run_m`` between them. How many panels fit, in how many rail segments, follows from the module, the
length of the truss and the layout rules. Every part is modelled apart and defined once; the elements are the assembly.
A value that is not declared is an open matter and nothing is built from an incomplete declaration (rule 25).
"""
import math

from modeler3d.shared.kits import KitResult
from modeler3d.shared.kits.base_structure import _frame, _group, _number
from modeler3d.shared.kits.post_row_truss import LAYOUT, _Builder, truss_geometry
from modeler3d.shared.model import Box, Circle, Element, Part, Placement, Rectangle

DISCIPLINE = "photovoltaic"
SOURCE = "inputs.support"
GROUPS = {"module": ("long_m", "short_m", "thickness_m"),
          "layout": ("module_gap_m", "end_clearance_m", "expansion_gap_m", "rail_segment_max_m"),
          "arm": ("width_m", "height_m", "outboard_m"), "rail": ("side_m",), "stop": ("along_m", "across_m", "height_m"),
          "bolts": ()}
BOLT_KEYS = ("diameter_m", "head_diameter_m", "head_height_m", "washer_diameter_m", "washer_thickness_m")
STOP_CLEARANCE_M = 0.005  # between the foot of the panel and the stop
EMBED_M = 0.015  # how far a bolt goes into the part it holds


def gaps(spec, base, material_ids):
    """What the declaration lacks or gets wrong, in words."""
    found = [] if base.get("layout") == LAYOUT else ["support: it rests on a post-row-truss base, and the project has none"]
    for key in ("facing_deg", "foot_run_m"):
        if not _number(spec.get(key)) or (key == "foot_run_m" and spec[key] <= 0):
            found.append(f"support: {key} is missing or not a valid number")
    for name, keys in GROUPS.items():
        found += [f"support: {name}.{key} is missing or not a valid number" for key in keys
                  if not _number(_group(spec, name).get(key)) or _group(spec, name)[key] <= 0]
    for name in ("arm", "stop"):
        found += [] if _number(_group(spec, name).get("offset_m", 0.0)) else [f"support: {name}.offset_m is not a number"]
    for name in ("arm", "stop"):
        found += [f"support: bolts.{name}.{key} is missing or not a valid number" for key in BOLT_KEYS
                  if not _number(_group(_group(spec, "bolts"), name).get(key)) or _group(_group(spec, "bolts"), name)[key] <= 0]
    for key in ("steel", "module"):
        if _group(spec, "materials").get(key) not in material_ids:
            found.append(f"support: material {key} {_group(spec, 'materials').get(key)!r} is not defined in the model basis")
    return found


def _outward(base_bearing, facing):
    """+1 when the panels stand on the positive across side of the rack, -1 on the negative one."""
    return -1 if math.cos(math.radians(facing - (base_bearing - 90))) > 0 else 1


def _segments(spec, geometry):
    """Panels per rail segment and where each segment starts along the rack: as many panels as the length allows."""
    layout, module = spec["layout"], spec["module"]
    pitch, gap = module["short_m"] + layout["module_gap_m"], layout["module_gap_m"]
    free = geometry["length_m"] - 2 * layout["end_clearance_m"]
    count = 0
    for candidate in range(int(free / pitch) + 1, 0, -1):
        parts = math.ceil(candidate * pitch / layout["rail_segment_max_m"])
        if candidate * pitch - gap + (parts - 1) * layout["expansion_gap_m"] <= free:
            count, segments = candidate, parts
            break
    if not count:
        return [], pitch
    sizes = [count // segments + (1 if i < count % segments else 0) for i in range(segments)]
    starts, cursor = [], geometry["start_m"] + layout["end_clearance_m"]
    for size in sizes:
        starts.append(cursor)
        cursor += size * pitch - gap + layout["expansion_gap_m"]
    return list(zip(sizes, starts)), pitch


def _bolt(builder, name, point, direction, spec, grip_m):
    """A bolt, washer and head as separate elements. ``direction`` +1: the head is below the surface and the shank rises."""
    along, across, surface = point
    d, head_d, head_h = spec["diameter_m"], spec["head_diameter_m"], spec["head_height_m"]
    washer_d, washer_t = spec["washer_diameter_m"], spec["washer_thickness_m"]
    sign, system = (1 if direction > 0 else -1), builder.system
    builder.system = "pv-fasteners"
    at = lambda z: builder.point(along, across, z)  # noqa: E731
    z_washer, z_head = surface - sign * washer_t, surface - sign * (washer_t + head_h)
    builder.sections.update({"bolt-head": Circle(head_d), "bolt-washer": Circle(washer_d, (washer_d - d - 0.002) / 2),
                             "bolt-shank": Circle(d)})
    builder.member(f"{name}.washer", "IfcMechanicalFastener", at(surface), at(z_washer), "bolt-washer")
    builder.member(f"{name}.head", "IfcMechanicalFastener", at(z_washer), at(z_head), "bolt-head")
    builder.member(f"{name}.shank", "IfcMechanicalFastener", at(z_washer), at(surface + sign * (grip_m + EMBED_M)), "bolt-shank")
    builder.system = system


def _panel(builder, spec, tilt_deg, side, outer, run, rail_top, along, index):
    module = spec["module"]
    tilt, slope, thick = math.radians(tilt_deg), module["long_m"], module["thickness_m"]
    foot = outer + run
    across = side * (foot - slope / 2 * math.cos(tilt) + thick / 2 * math.sin(tilt))
    z_m = rail_top + slope / 2 * math.sin(tilt) + thick / 2 * math.cos(tilt)
    east, north = builder.at(along, across)
    part = Part(f"support.panel-{round(module['short_m'] * 1000)}x{round(slope * 1000)}x{round(thick * 1000)}",
                "photovoltaic module", Box(module["short_m"], slope, thick), spec["materials"]["module"])
    builder.parts.setdefault(part.id, part)
    where = Placement(east, north, z_m, builder.spec["axis_bearing_deg"], tilt_deg, spec["facing_deg"])
    builder.elements.append(Element(f"support.panel-{index}", DISCIPLINE, "pv-panels", "IfcSolarDevice", part.id, where,
                                    SOURCE, {"tilt_deg": round(tilt_deg, 3)}, (), "design"))


class _Layout:
    """Where everything stands, in the frame of the rack: worked out once from the spec and the truss."""

    def __init__(self, spec, base):
        self.spec, self.geometry = spec, truss_geometry(base)
        geometry, rail, arm = self.geometry, spec["rail"], spec["arm"]
        self.side = _outward(base["axis_bearing_deg"], spec["facing_deg"])
        self.outer, self.run = geometry["outer"], spec["foot_run_m"]
        self.rail_top = geometry["low"] + rail["side_m"]
        self.rise = geometry["high"] - self.rail_top
        self.tilt_deg = math.degrees(math.atan2(self.rise, self.run))
        self.foot = self.side * (self.outer + self.run)
        self.chord = self.side * (self.outer - geometry["chord_m"] / 2)  # centre line of the outer chord
        self.arm_end = self.foot + self.side * (rail["side_m"] / 2 + arm["outboard_m"])
        self.segments, self.pitch = _segments(spec, geometry)


def _rails_and_panels(builder, layout):
    spec = layout.spec
    rail, stop, module, gap = spec["rail"], spec["stop"], spec["module"], spec["layout"]["module_gap_m"]
    z_rail, index = layout.geometry["low"] + rail["side_m"] / 2, 0
    for number, (size, start) in enumerate(layout.segments, start=1):
        end, lip = start + size * layout.pitch - gap, spec["layout"]["expansion_gap_m"] / 2 - 0.005
        builder.member(f"support.rail-{number}", "IfcMember", builder.point(start - lip, layout.foot, z_rail),
                       builder.point(end + lip, layout.foot, z_rail), "rail")
        for panel in range(size):
            index += 1
            along = start + panel * layout.pitch + module["short_m"] / 2
            _panel(builder, spec, layout.tilt_deg, layout.side, layout.outer, layout.run, layout.rail_top, along, index)
            _stops(builder, spec, layout, along, index)


def _stops(builder, spec, layout, along, index):
    stop = spec["stop"]
    centre = layout.foot + layout.side * (STOP_CLEARANCE_M + stop["across_m"] / 2)
    for number, shift in enumerate((-0.25, 0.25), start=1):
        name = f"support.panel-{index}.stop-{number}"
        builder.box(name, "IfcMember", "stop", (stop["along_m"], stop["across_m"], stop["height_m"]),
                    (along + shift, centre, layout.rail_top + stop["height_m"] / 2), spec["materials"]["steel"])
        _bolt(builder, f"{name}.bolt", (along + shift, centre, layout.rail_top + stop["height_m"]), -1,
              spec["bolts"]["stop"], stop["height_m"])


def _arms(builder, layout):
    spec, geometry, arm = layout.spec, layout.geometry, layout.spec["arm"]
    covered = [(start - 0.05, start + size * layout.pitch + 0.05) for size, start in layout.segments]
    z_arm, bottom = geometry["low"] - arm["height_m"] / 2, geometry["low"] - arm["height_m"]
    for number, station in enumerate(geometry["stations"]):
        if not any(a <= station <= b for a, b in covered):
            continue
        builder.member(f"support.arm-{number}", "IfcMember", builder.point(station, layout.arm_end, z_arm),
                       builder.point(station, layout.chord, z_arm), "arm")
        holes = [(layout.chord, -0.03), (layout.chord, 0.03), (layout.foot, 0.0)]  # two into the chord, one into the rail
        for bolt_number, (across, shift) in enumerate(holes, start=1):
            _bolt(builder, f"support.arm-{number}.bolt-{bolt_number}", (station + shift, across, bottom), 1,
                  spec["bolts"]["arm"], arm["height_m"])


def build(spec, base, material_ids):
    """The support and the panels as a ``KitResult``; ``spec`` is the ``support`` block, ``base`` the base block."""
    matters = gaps(spec, base, material_ids)
    if matters:
        return KitResult(matters=tuple(matters))
    layout = _Layout(spec, base)
    if layout.rise <= 0:
        return KitResult(matters=("support: the rail is above the top chord, so the panels cannot lean on it",))
    sections = {"arm": Rectangle(spec["arm"]["width_m"], spec["arm"]["height_m"]),
                "rail": Rectangle(spec["rail"]["side_m"], spec["rail"]["side_m"])}
    builder = _Builder(dict(base, materials={"steel": base["materials"]["steel"]}), _frame(base), sections,
                       prefix="support", discipline=DISCIPLINE, layer="design", system="pv-support", source=SOURCE,
                       label="support")
    _rails_and_panels(builder, layout)
    _arms(builder, layout)
    return KitResult(tuple(builder.parts.values()), tuple(builder.elements))
