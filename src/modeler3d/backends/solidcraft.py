"""SolidCraft backend: a command script (``solidcraft-cli run``) written from the neutral model.

Pure: it returns the script and what the model should measure, and never runs the tool. Every distinct part is built
once at the origin, every element is a rigid copy of it named with the identifier of the element, and the parts are
removed at the end. SolidCraft lengths are millimetres.
"""
from modeler3d.shared import measures, palette
from modeler3d.shared.transform import matrix_rows

MM = 1000.0
OVERRUN_MM = 1.0  # the inner cutter of a hollow section is longer than the solid, so no face coincides
PART_PREFIX = "part."


def _mm(value):
    return round(value * MM, 6)


def _box(name, length, width, height, operation="new", targets=None):
    params = {"length": _mm(length), "width": _mm(width), "height": _mm(height), "center": [0, 0, 0],
              "operation": operation, "body_name": name}
    return {"command": "solid.box", "params": params if targets is None else {**params, "targets": targets}}


def _cylinder(name, diameter, length, axis, operation="new", targets=None):
    centre = [-_mm(length) / 2 * flag + 0.0 for flag in axis]
    params = {"radius": _mm(diameter) / 2, "height": _mm(length), "base": centre, "axis": list(axis),
              "operation": operation, "body_name": name}
    return {"command": "solid.cylinder", "params": params if targets is None else {**params, "targets": targets}}


def _section_commands(name, section, length, axis):
    """A circle or a rectangle pushed along x or z, hollowed when it has a wall."""
    wall = section.get("wall_m")
    along = (1, 0, 0) if axis == "x" else (0, 0, 1)
    if section["kind"] == "circle":
        commands = [_cylinder(name, section["diameter_m"], length, along)]
        if wall:
            commands.append(_cylinder(name, section["diameter_m"] - 2 * wall, length + 2 * OVERRUN_MM / MM, along,
                                      "cut", [name]))
        return commands
    sides = (length, section["width_m"], section["height_m"]) if axis == "x" else \
        (section["width_m"], section["height_m"], length)
    commands = [_box(name, *sides)]
    if wall:
        inner = [side - 2 * wall if index != "xyz".index(axis) else side + 2 * OVERRUN_MM / MM
                 for index, side in enumerate(sides)]
        commands.append(_box(name, *inner, "cut", [name]))
    return commands


def part_commands(part):
    """The commands that build one part at the origin, named ``part.<id>``."""
    name = PART_PREFIX + part["id"]
    shape = part["shape"]
    if shape["kind"] == "box":
        return [_box(name, shape["size_x_m"], shape["size_y_m"], shape["size_z_m"])]
    return _section_commands(name, shape["section"], shape["length_m"], shape["axis"])


def script(model):
    """The whole command script of a neutral model (``Model.to_dict``)."""
    commands = [c for part in model["parts"] for c in part_commands(part)]
    for element in model["elements"]:
        commands.append({"command": "solid.move", "params": {
            "bodies": [PART_PREFIX + element["part"]], "copy": True, "body_names": [element["id"]],
            "matrix": [round(v, 9) + 0.0 for row in matrix_rows(element["placement"], MM) for v in row]}})
    if model["parts"]:
        commands.append({"command": "solid.remove", "params": {"bodies": [PART_PREFIX + p["id"] for p in model["parts"]]}})
    return {"commands": commands + _colours(model)}


def _colours(model):
    """One colour for each system, so that the model reads at a glance."""
    return [{"command": "appearance.assign", "params": {
        "bodies": [e["id"] for e in model["elements"] if e["system"] == system], "color": colour}}
        for system, colour in palette.by_system(model).items()]


def expected(model):
    """What the tool should measure: the bodies, the total volume in cubic millimetres and the extent in millimetres."""
    box = measures.extent(model)
    extent_mm = None if box is None else {key: [round(v * MM, 3) for v in box[key]] for key in ("min_m", "max_m")}
    return {"bodies": len(model["elements"]), "extent_mm": None if extent_mm is None else
            {"min": extent_mm["min_m"], "max": extent_mm["max_m"]},
            "volume_mm3": round(measures.volume_m3(model) * MM ** 3, 3)}
