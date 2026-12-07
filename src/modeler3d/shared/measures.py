"""Measures of a neutral model written as a dict (``Model.to_dict``): volume, extent and the outline of each element.

Pure geometry shared by the backends and the checks, so that every one of them agrees on what the model measures.
"""
import math

from modeler3d.shared.transform import axes

CIRCLE_POINTS = 24  # points of a circle in an outline: enough to draw, never used for a measure


def _section_area(section):
    wall = section.get("wall_m") or 0.0
    if section["kind"] == "circle":
        radius = section["diameter_m"] / 2
        return math.pi * (radius ** 2 - ((radius - wall) ** 2 if wall else 0.0))
    return section["width_m"] * section["height_m"] - (
        (section["width_m"] - 2 * wall) * (section["height_m"] - 2 * wall) if wall else 0.0)


def part_volume_m3(part):
    shape = part["shape"]
    if shape["kind"] == "box":
        return shape["size_x_m"] * shape["size_y_m"] * shape["size_z_m"]
    return _section_area(shape["section"]) * shape["length_m"]


def volume_m3(model):
    """Total volume of every element: each part counted once for every use."""
    volumes = {part["id"]: part_volume_m3(part) for part in model["parts"]}
    return sum(volumes[element["part"]] for element in model["elements"])


def _local_half_sizes(shape):
    """Half the sides of the box that holds a part, along its local axes."""
    if shape["kind"] == "box":
        return (shape["size_x_m"] / 2, shape["size_y_m"] / 2, shape["size_z_m"] / 2)
    section, half = shape["section"], shape["length_m"] / 2
    width = section["diameter_m"] if section["kind"] == "circle" else section["width_m"]
    height = section["diameter_m"] if section["kind"] == "circle" else section["height_m"]
    if shape["axis"] == "x":
        return (half, width / 2, height / 2)
    return (width / 2, height / 2, half)


def _half_extent(part, placement):
    """Half the size of the part along the world axes. A round section is exact: it is a circle, not its square."""
    local = axes(placement)
    shape = part["shape"]
    if shape["kind"] == "extrusion" and shape["section"]["kind"] == "circle":
        axis = local["xyz".index(shape["axis"])]
        radius, half = shape["section"]["diameter_m"] / 2, shape["length_m"] / 2
        return [half * abs(a) + radius * math.sqrt(max(0.0, 1 - a * a)) for a in axis]
    sizes = _local_half_sizes(shape)
    return [sum(abs(local[j][i]) * sizes[j] for j in range(3)) for i in range(3)]


def extent(model):
    """``{"min_m": [x, y, z], "max_m": [x, y, z]}`` of every element, or None when there is none."""
    parts = {part["id"]: part for part in model["parts"]}
    low, high = [math.inf] * 3, [-math.inf] * 3
    for element in model["elements"]:
        place = element["placement"]
        centre = (place["x_m"], place["y_m"], place["z_m"])
        half = _half_extent(parts[element["part"]], place)
        low = [min(a, c - h) for a, c, h in zip(low, centre, half)]
        high = [max(a, c + h) for a, c, h in zip(high, centre, half)]
    return None if not model["elements"] else {"min_m": low, "max_m": high}


def _corners(shape):
    """Points that outline a part in its local axes: the corners of its box, or points around each end of a circle."""
    sx, sy, sz = _local_half_sizes(shape)
    if shape["kind"] == "extrusion" and shape["section"]["kind"] == "circle":
        radius, half, along = shape["section"]["diameter_m"] / 2, shape["length_m"] / 2, "xyz".index(shape["axis"])
        points = []
        for end in (-half, half):
            for step in range(CIRCLE_POINTS):
                angle = 2 * math.pi * step / CIRCLE_POINTS
                around = [radius * math.cos(angle), radius * math.sin(angle)]
                points.append(tuple(end if i == along else around.pop(0) for i in range(3)))
        return points
    return [(a * sx, b * sy, c * sz) for a in (-1, 1) for b in (-1, 1) for c in (-1, 1)]


def outline_points(model, element):
    """Points of one element in the world, to draw its silhouette."""
    part = next(p for p in model["parts"] if p["id"] == element["part"])
    place = element["placement"]
    x_axis, y_axis, z_axis = axes(place)
    centre = (place["x_m"], place["y_m"], place["z_m"])
    return [tuple(centre[i] + x * x_axis[i] + y * y_axis[i] + z * z_axis[i] for i in range(3))
            for x, y, z in _corners(part["shape"])]
