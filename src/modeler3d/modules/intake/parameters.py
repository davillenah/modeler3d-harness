"""Validated inputs of the intake: which disciplines feed the model and how their data is read."""
from dataclasses import dataclass

from modeler3d.core.errors import ParameterError
from modeler3d.core.parameters import ParameterReader
from modeler3d.shared.kits.registry import kit_named


@dataclass(frozen=True)
class Source:
    discipline: str
    kit: str
    material: str
    mount_height_reference: object  # what the discipline's mount height measures; None when not declared
    post_material: object = None  # material of the posts; None when not declared


def _source(reader):
    kit = reader.text("kit")
    kit_named(kit)
    return Source(reader.text("discipline"), kit, reader.text("material"),
                  reader.raw("mount_height_reference", None), reader.raw("post_material", None))


@dataclass(frozen=True)
class Intake:
    sources: tuple
    base: object = None  # survey of what exists (ADR 0007), or None when the project has no base layer
    design: object = None  # ``{discipline, members}`` placed on the anchors of the base, or None
    support: object = None  # panels leaning on the truss with their support and fasteners, or None


def parse(raw):
    reader = ParameterReader(raw, "intake")
    base = reader.raw("base", None)
    if base is not None and not isinstance(base, dict):
        raise ParameterError("intake.base: expected an object")
    design = reader.raw("design", None)
    if design is not None and not (isinstance(design, dict) and isinstance(design.get("members"), list)
                                   and isinstance(design.get("discipline"), str)
                                   and isinstance(design.get("mounts", []), list)):
        raise ParameterError("intake.design: expected {discipline: text, members: list, mounts: list (optional)}")
    support = reader.raw("support", None)
    if support is not None and not isinstance(support, dict):
        raise ParameterError("intake.support: expected an object")
    listed = reader.raw("sources", []) if base is not None else None
    items = [] if listed == [] else reader.items("sources")  # a project with a base layer may have no source yet
    return Intake(tuple(_source(item) for item in items), base, design, support)
