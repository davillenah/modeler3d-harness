"""BIMCraft backend: a command script (``bimcraft-cli run --script``) written from the neutral model.

Pure: it returns the script text and never runs the tool (rule 23). Footings become footings, vertical members
structural columns and every other linear member a beam, so the IFC file carries a class for each. BIMCraft lengths
are millimetres; the neutral model is in metres. One type is made for each distinct section.
"""
import json
import math

from modeler3d.shared.transform import axes

MM = 1000.0
LEVEL = "Terreno"
VERTICAL_FROM_DEG = 75.0  # BIMCraft slopes a beam up to 75 degrees; steeper members are columns
STEEL, CONCRETE = "Metal", "Concrete"


def _line(command, params):
    return f"{command} {json.dumps(params, ensure_ascii=False, sort_keys=True)}"


def _mm(value):
    return round(value * MM, 3) + 0.0


def _size(section):
    """Width and depth of a section in millimetres, and whether it is round."""
    if section["kind"] == "circle":
        return _mm(section["diameter_m"]), _mm(section["diameter_m"]), True
    return _mm(section["width_m"]), _mm(section["height_m"]), False


def _ends(element, length):
    """Start and end points (metres) of a linear member from its placement."""
    place = element["placement"]
    yaw, pitch = math.radians(place["yaw_deg"]), math.radians(place["pitch_deg"])
    direction = (math.sin(yaw) * math.cos(pitch), math.cos(yaw) * math.cos(pitch), math.sin(pitch))
    centre = (place["x_m"], place["y_m"], place["z_m"])
    return (tuple(c - d * length / 2 for c, d in zip(centre, direction)),
            tuple(c + d * length / 2 for c, d in zip(centre, direction)))


def _type_name(prefix, width, depth, round_):
    return f"{prefix} {width:g}" + ("" if round_ else f"x{depth:g}")


def script(model):
    """The BIMCraft script of a neutral model (``Model.to_dict``): level, types, then one command per element."""
    parts = {part["id"]: part for part in model["parts"]}
    types, body = {}, []
    for element in model["elements"]:
        part = parts[element["part"]]
        shape = part["shape"]
        place = element["placement"]
        if shape["kind"] == "box":
            size_x, size_y, size_z = (shape[f"size_{axis}_m"] for axis in "xyz")
            name = _type_name("Footing", _mm(size_x), _mm(size_y), False)
            types.setdefault(name, _line("type", {"category": "footing", "name": name, "width": _mm(size_x),
                                                  "depth": _mm(size_y), "material": CONCRETE}))
            body.append(_line("footing", {"at": [_mm(place["x_m"]), _mm(place["y_m"])], "type": name,
                                          "thickness": _mm(size_z), "offset": _mm(place["z_m"] + size_z / 2),
                                          "angle": round(90 - place["yaw_deg"], 6) + 0.0, "level": LEVEL}))
            continue
        width, depth, round_ = _size(shape["section"])
        start, end = _ends(element, shape["length_m"])
        steep = abs(place["pitch_deg"]) >= VERTICAL_FROM_DEG
        if steep:
            name = _type_name("Column", width, depth, round_)
            types.setdefault(name, _line("type", {"category": "structuralcolumn", "name": name, "width": width,
                                                  "depth": depth, "round": round_, "material": STEEL}))
            low, high = min(start[2], end[2]), max(start[2], end[2])
            body.append(_line("structural_column", {"at": [_mm(start[0]), _mm(start[1])], "type": name, "level": LEVEL,
                                                    "base_offset": _mm(low), "height": _mm(high - low)}))
            continue
        name = _type_name("Beam", width, depth, round_)
        types.setdefault(name, _line("type", {"category": "beam", "name": name, "width": width, "depth": depth,
                                              "round": round_, "material": STEEL}))
        body.append(_line("beam", {"points": [[_mm(start[0]), _mm(start[1])], [_mm(end[0]), _mm(end[1])]], "type": name,
                                   "level": LEVEL, "offset": _mm(start[2]), "end_offset": _mm(end[2]),
                                   "justify": "centre"}))
    head = [_line("level", {"name": LEVEL, "elevation": 0})]
    return "\n".join(head + sorted(types.values()) + body) + "\n"
