"""BIMCraft backend: a command script (``bimcraft-cli run --script``) written from the neutral model.

Pure: it returns the script text and never runs the tool (rule 23). Footings become footings, vertical members
structural columns and every other linear member a beam, so the IFC file carries a class for each. Any other box (a
panel, a stop) is a family: its shape is drawn once, in the frame of its instances, and every use of the part is a
component placed with a position, a turn and a height. BIMCraft lengths are millimetres; the neutral model is in
metres. One type is made for each distinct section.
"""
import json
import math
import re

from modeler3d.shared.palette import FIXED
from modeler3d.shared.transform import axes

MM = 1000.0
LEVEL = "Terreno"
VERTICAL_FROM_DEG = 75.0  # BIMCraft slopes a beam up to 75 degrees; steeper members are columns
STEEL, CONCRETE = "Metal", "Concrete"
HORIZONTAL_TOL = 1e-6  # a part whose x axis rises more than this is not drawn as a family


def _line(command, params):
    return f"{command} {json.dumps(params, ensure_ascii=False, sort_keys=True)}"


def _mm(value):
    return round(value * MM, 3) + 0.0


def _size(section):
    """Width and depth of a section in millimetres, and whether it is round."""
    if section["kind"] == "circle":
        return _mm(section["diameter_m"]), _mm(section["diameter_m"]), True
    return _mm(section["width_m"]), _mm(section["height_m"]), False


def _ends(element, length, axis="x"):
    """Start and end points (metres) of a linear member from its placement; ``axis`` "z" is a vertical member (a post)."""
    place = element["placement"]
    yaw, pitch = math.radians(place["yaw_deg"]), math.radians(place["pitch_deg"])
    direction = (0.0, 0.0, 1.0) if axis == "z" else (
        math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch))
    centre = (place["x_m"], place["y_m"], place["z_m"])
    return (tuple(c - d * length / 2 for c, d in zip(centre, direction)),
            tuple(c + d * length / 2 for c, d in zip(centre, direction)))


def _look(element, materials):
    """How an element is seen: the suffix of its types and its material. A system with a colour of its own (the panels,
    the support, the fasteners) gets a material of that colour, named as the system, so it reads at a glance."""
    system = element["system"]
    if system not in FIXED:
        return "", STEEL
    materials.setdefault(system, _line("material", {"name": system, "color": FIXED[system]}))
    return f" {system}", system


def _type_name(prefix, width, depth, round_):
    return f"{prefix} {width:g}" + ("" if round_ else f"x{depth:g}")


def _box_beam(element, shape, types, materials):
    """A box that is not a footing (a panel, a stop) as a beam along its longest side; BIMCraft has no panel element."""
    sizes = [shape[f"size_{axis}_m"] for axis in "xyz"]
    local = axes(element["placement"])
    long_axis = max(range(3), key=lambda i: sizes[i])
    others = [i for i in range(3) if i != long_axis]
    vertical = max(others, key=lambda i: abs(local[i][2]))
    flat = next(i for i in others if i != vertical)
    width, depth = _mm(sizes[flat]), _mm(sizes[vertical])
    suffix, steel = _look(element, materials)
    name = _type_name("Plate", width, depth, False) + suffix
    types.setdefault(name, _line("type", {"category": "beam", "name": name, "width": width, "depth": depth,
                                          "material": steel}))
    place, direction = element["placement"], local[long_axis]
    centre = (place["x_m"], place["y_m"], place["z_m"])
    start = [c - d * sizes[long_axis] / 2 for c, d in zip(centre, direction)]
    end = [c + d * sizes[long_axis] / 2 for c, d in zip(centre, direction)]
    return _line("beam", {"points": [[_mm(start[0]), _mm(start[1])], [_mm(end[0]), _mm(end[1])]], "type": name,
                          "level": LEVEL, "offset": _mm(start[2]), "end_offset": _mm(end[2]), "justify": "centre"})


def _profile(local, sizes, side):
    """The rectangle of the part seen along its x axis, in the plane y-z of the family, in millimetres."""
    corners = []
    for sign_y, sign_z in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
        vector = [sign_y * sizes[1] / 2 * local[1][i] + sign_z * sizes[2] / 2 * local[2][i] for i in range(3)]
        corners.append([_mm(vector[0] * side[0] + vector[1] * side[1]), _mm(vector[2])])
    return corners


def _family(element, part, sizes, profile, local, families, steel):
    """The family of a part with this profile, made once: its name, its type and the line that makes it."""
    key = (part["id"], tuple(map(tuple, profile)))
    if key not in families:
        tilt = round(math.degrees(math.asin(min(1.0, abs(local[1][2])))), 3)
        base = part["name"] + ("" if tilt == 0 else f" {tilt:g}deg")
        taken = {entry[0] for entry in families.values()}
        name = next(n for n in (base, *(f"{base} {i}" for i in range(2, 10_000))) if n not in taken)
        kind = "x".join(f"{_mm(size):g}" for size in sizes)
        made = {"name": name, "category": "generic", "types": {kind: {}}, "ifc": {"class": element["ifc_class"].upper()},
                "forms": [{"plane": "yz", "profile": profile, "from": _mm(-sizes[0] / 2), "to": _mm(sizes[0] / 2),
                           **({} if steel == STEEL else {"material": steel})}]}
        families[key] = (name, kind, _line("family", made))
    return families[key][:2]


def _box_family(element, part, shape, families, types, materials):
    """A box that is not a footing as an instance of a family; the family holds the shape, tilt included.

    The frame of the family is the one of the part turned about the vertical: x along the horizontal x axis of the
    part, y a quarter turn counter-clockwise from it, z up. The profile is drawn in the plane y-z and pushed along x, so
    a tilted panel is one family and its instances differ only in where they stand and how they are turned. A box whose
    x axis is not horizontal cannot be drawn that way and goes on as a beam.
    """
    local = axes(element["placement"])
    if abs(local[0][2]) > HORIZONTAL_TOL:
        return _box_beam(element, shape, types, materials)
    sizes = [shape[f"size_{axis}_m"] for axis in "xyz"]
    profile = _profile(local, sizes, (-local[0][1], local[0][0]))
    name, kind = _family(element, part, sizes, profile, local, families, _look(element, materials)[1])
    place = element["placement"]
    return _line("component", {"family": name, "type": kind, "at": [_mm(place["x_m"]), _mm(place["y_m"])], "level": LEVEL,
                               "angle": round(math.degrees(math.atan2(local[0][1], local[0][0])), 6) + 0.0,
                               "offset": _mm(place["z_m"])})


def _footing(element, shape, types):
    place = element["placement"]
    size_x, size_y, size_z = (shape[f"size_{axis}_m"] for axis in "xyz")
    name = _type_name("Footing", _mm(size_x), _mm(size_y), False)
    types.setdefault(name, _line("type", {"category": "footing", "name": name, "width": _mm(size_x),
                                          "depth": _mm(size_y), "material": CONCRETE}))
    return _line("footing", {"at": [_mm(place["x_m"]), _mm(place["y_m"])], "type": name, "thickness": _mm(size_z),
                             "offset": _mm(place["z_m"] + size_z / 2), "angle": round(90 - place["yaw_deg"], 6) + 0.0,
                             "level": LEVEL})


def file_name(family, size):
    """The file of a family in the library of components: its name and the size of its box (mm), in lower case, words
    joined by hyphens, so two families of one name and another size never take the same file."""
    return re.sub(r"[^a-z0-9]+", "-", f"{family} {size}".lower()).strip("-") + ".bimf"


def _compose(model, xref):
    """The lines of the script, and the families it makes, each with its own line, type names and IFC class."""
    parts = {part["id"]: part for part in model["parts"]}
    types, families, materials, body = {}, {}, {}, []
    for element in model["elements"]:
        part = parts[element["part"]]
        shape = part["shape"]
        place = element["placement"]
        if shape["kind"] == "box" and element["ifc_class"] != "IfcFooting":
            body.append(_box_family(element, part, shape, families, types, materials))
            continue
        if shape["kind"] == "box":
            body.append(_footing(element, shape, types))
            continue
        width, depth, round_ = _size(shape["section"])
        start, end = _ends(element, shape["length_m"], shape.get("axis", "x"))
        suffix, steel = _look(element, materials)
        if shape.get("axis") == "z" or abs(place["pitch_deg"]) >= VERTICAL_FROM_DEG:
            name = _type_name("Column", width, depth, round_) + suffix
            types.setdefault(name, _line("type", {"category": "structuralcolumn", "name": name, "width": width,
                                                  "depth": depth, "round": round_, "material": steel}))
            low, high = min(start[2], end[2]), max(start[2], end[2])
            body.append(_line("structural_column", {"at": [_mm(start[0]), _mm(start[1])], "type": name, "level": LEVEL,
                                                    "base_offset": _mm(low), "height": _mm(high - low)}))
            continue
        name = _type_name("Beam", width, depth, round_) + suffix
        types.setdefault(name, _line("type", {"category": "beam", "name": name, "width": width, "depth": depth,
                                              "round": round_, "material": steel}))
        body.append(_line("beam", {"points": [[_mm(start[0]), _mm(start[1])], [_mm(end[0]), _mm(end[1])]], "type": name,
                                   "level": LEVEL, "offset": _mm(start[2]), "end_offset": _mm(end[2]),
                                   "justify": "centre"}))
    head = [_line("level", {"name": LEVEL, "elevation": 0})]
    head += [] if xref is None else [_line("link", {"path": xref, "name": "base"})]
    made = sorted(line for _, _, line in families.values())
    return head + sorted(materials.values()) + sorted(types.values()) + made + body, families


def script(model, xref=None, library=None):
    """The BIMCraft script of a neutral model (``Model.to_dict``): level, types, then one command per element.

    With ``xref`` (path of a project) it is linked first as a reference that cannot be edited and is never changed.
    With ``library`` (a folder, as the tool will reach it) every family is also saved there as its own file.
    """
    lines, families = _compose(model, xref)
    saved = [] if library is None else [_line("family", {"name": name, "save": f"{library}/{file_name(name, size)}"})
                                        for name, size, _ in sorted(families.values())]
    return "\n".join(lines + saved) + "\n"


def catalog(model):
    """What the library keeps about each family of the model: its name, file, class, type and the size of its box."""
    families = _compose(model, None)[1]
    entries = []
    for (part_id, _), (name, kind, line) in sorted(families.items(), key=lambda item: item[1][0]):
        made = json.loads(line.split(" ", 1)[1])
        used = {form["material"] for form in made["forms"] if form.get("material") in FIXED}
        entries.append({"name": name, "file": file_name(name, kind), "ifc_class": made["ifc"]["class"], "category": made["category"],
                        "types": sorted(made["types"]), "size_mm": kind, "source_part": part_id,
                        "materials": [{"name": m, "color": FIXED[m]} for m in sorted(used)]})
    return entries


def load_script(entries, library):
    """The script that brings families of the library into a project: their materials first, then each family, which
    a project that has the family already keeps as it is. ``library`` is the folder as the tool will reach it."""
    materials = {m["name"]: m for entry in entries for m in entry.get("materials", [])}
    lines = [_line("material", materials[name]) for name in sorted(materials)]
    lines += [_line("family", {"path": f"{library}/{entry['file']}", "overwrite": "no"}) for entry in entries]
    return "\n".join(lines) + "\n"
