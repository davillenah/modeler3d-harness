"""What a discipline says about a section, and what the modeller makes of it.

The disciplines do not know geometry: they declare a kind of section from a closed vocabulary and its measures. The
modeller builds the solid, and asks back when the declaration is incomplete or contradicts itself. It never decides
the shape for them.
"""
from modeler3d.contracts.envelope import Request
from modeler3d.shared.model import Circle, Rectangle

KINDS = ("circular", "square", "rectangular")
MEASURES = {"circular": ("diameter_m",), "square": ("side_m",), "rectangular": ("width_m", "height_m")}
ALL_MEASURES = {name for names in MEASURES.values() for name in names}


def _contradictions(kind, spec):
    """Measures that do not belong to the declared kind, or two sides of a square that differ."""
    foreign = sorted((ALL_MEASURES - set(MEASURES[kind])) & set(spec))
    found = [f"a {kind} section does not take {name}" for name in foreign]
    if kind == "square" and "side_m" in spec and "width_m" in spec and spec["width_m"] != spec["side_m"]:
        found.append("a square section has equal sides")
    return found


def _missing(kind, spec):
    return [f"a {kind} section needs {name}" for name in MEASURES[kind] if not isinstance(spec.get(name), (int, float))]


def _build(kind, spec):
    wall = spec.get("wall_m")
    if kind == "circular":
        return Circle(spec["diameter_m"], wall)
    side = spec["side_m"] if kind == "square" else None
    return Rectangle(side or spec["width_m"], side or spec["height_m"], wall)


def profile_from(spec, name, discipline):
    """``(section, matters, requests)``: the section when the declaration is complete and consistent."""
    kind = spec.get("section")
    if kind not in KINDS:
        reason = f"{name}: which kind of section is it?"
        return None, (reason,), (Request(f"{name}_section", discipline, reason, KINDS),)
    problems = _contradictions(kind, spec) or _missing(kind, spec)
    if problems:
        matters = tuple(f"{name}: {problem}" for problem in problems)
        return None, matters, (Request(f"{name}_section", discipline, "; ".join(problems), KINDS),)
    return _build(kind, spec), (), ()


def depth(section):
    """Height of a section: the side of a rectangle or the diameter of a circle, in metres."""
    data = section.to_dict(6)
    return data.get("height_m", data.get("diameter_m"))
