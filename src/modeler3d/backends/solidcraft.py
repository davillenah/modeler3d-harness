"""SolidCraft backend: a command script (``solidcraft-cli run``) written from the neutral model.

Pure: it returns the script and what the model should measure, and never runs the tool. Every distinct part is built
once, as a component of its own, and every element is one more occurrence of that component, put in place with its
matrix: the geometry is shared, so the file does not grow with the number of uses. The occurrences of a component are
named ``<component>:<n>`` by SolidCraft, n counting the elements of that part in the order of the model. SolidCraft
lengths are millimetres.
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


def _occurrences(model):
    """The commands that place every element: the first use of a part is the occurrence the component came with.

    A copy takes the place of what it copies and a matrix is applied on top of the place an occurrence has, so every copy
    is made first, while they all stand at the origin, and only then each occurrence is moved to its own place.
    """
    copies, moves, used = [], [], {}
    for element in model["elements"]:
        part = element["part"]
        used[part] = used.get(part, 0) + 1
        if used[part] > 1:
            copies.append({"command": "occurrence.copy", "params": {"component": part}})
        rows = [[round(v, 12) + 0.0 for v in row] for row in matrix_rows(element["placement"], MM)] + [[0.0, 0.0, 0.0, 1.0]]
        moves.append({"command": "occurrence.move", "params": {
            "occurrence": f"{part}:{used[part]}", "matrix": [v for row in rows for v in row]}})
    return copies + moves


def script(model, xref=None):
    """The whole command script of a neutral model (``Model.to_dict``).

    With ``xref`` (path of a design) that design comes in first as a linked component: an external reference that the
    script never changes, so a layer can be drawn on top of another layer without touching it.
    """
    commands = [] if xref is None else [{"command": "component.insert_design", "params": {"path": xref, "name": "base"}}]
    for part in model["parts"]:
        commands.append({"command": "component.create", "params": {"name": part["id"], "grounded": False}})
        commands += part_commands(part)
        commands.append({"command": "component.activate", "params": {"component": "root"}})
    return {"commands": commands + _occurrences(model) + _colours(model)}


def _colours(model):
    """One colour for each system, given to the body of each part, so every occurrence of it carries it."""
    systems = palette.by_system(model)
    owner = {}
    for element in model["elements"]:
        owner.setdefault(element["part"], element["system"])
    return [{"command": "appearance.assign", "params": {
        "bodies": [PART_PREFIX + part for part, name in owner.items() if name == system], "color": colour}}
        for system, colour in systems.items()]


def expected(model):
    """What the tool should measure: the bodies, the total volume in cubic millimetres and the extent in millimetres."""
    box = measures.extent(model)
    extent_mm = None if box is None else {key: [round(v * MM, 3) for v in box[key]] for key in ("min_m", "max_m")}
    return {"bodies": len(model["elements"]), "extent_mm": None if extent_mm is None else
            {"min": extent_mm["min_m"], "max": extent_mm["max_m"]},
            "volume_mm3": round(measures.volume_m3(model) * MM ** 3, 3)}
