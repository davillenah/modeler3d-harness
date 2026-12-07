"""Pure assembly of the neutral model from what the disciplines published."""
from dataclasses import dataclass

from modeler3d.shared.kits import base_structure, leaning_support, members, mounts, post_row_truss
from modeler3d.shared.kits.registry import kit_named
from modeler3d.shared.model import Model


@dataclass(frozen=True)
class Results:
    model: Model
    matters: tuple
    requests: tuple
    counts: tuple  # (discipline, elements)


def _options(source):
    return {"material": source.material, "mount_height_reference": source.mount_height_reference,
            "post_material": source.post_material}


def _unknown_material(source, material_ids):
    used = [m for m in (source.material, source.post_material) if m is not None]
    return [f"{source.discipline}: material {m} is not defined in the model basis" for m in used
            if m not in material_ids]


def assemble(intake, values, settings):
    """The base layer first, then one kit per source. What has an open matter adds nothing: nothing is guessed."""
    material_ids = {m["id"] for m in settings["materials"]}
    parts, elements, matters, requests, counts = {}, [], [], [], []
    if intake.base is not None:
        builder = post_row_truss if intake.base.get("layout") == post_row_truss.LAYOUT else base_structure
        base = builder.build(intake.base, material_ids)
        parts.update({part.id: part for part in base.parts})
        elements += base.elements
        matters += list(base.matters)
        counts.append((base_structure.DISCIPLINE, len(base.elements)))
        if intake.design is not None:
            added = members.build(intake.design["members"], base.elements, material_ids, intake.design["discipline"])
            parts.update({part.id: part for part in added.parts})
            elements += added.elements
            matters += list(added.matters)
            counts.append((intake.design["discipline"], len(added.elements)))
            panels = mounts.build(intake.design.get("mounts", []), added.elements, added.parts, material_ids,
                                  intake.design["discipline"])
            parts.update({part.id: part for part in panels.parts})
            elements += panels.elements
            matters += list(panels.matters)
            counts.append((f"{intake.design['discipline']} (panels)", len(panels.elements)))
        if intake.support is not None:
            held = leaning_support.build(intake.support, intake.base, material_ids)
            parts.update({part.id: part for part in held.parts})
            elements += held.elements
            matters += list(held.matters)
            counts.append((leaning_support.DISCIPLINE, len(held.elements)))
    elif intake.design is not None:
        matters.append("design: the members rest on the base, and the project has no base")
    elif intake.support is not None:
        matters.append("support: it rests on the base, and the project has no base")
    for source in intake.sources:
        problem = _unknown_material(source, material_ids)
        built = kit_named(source.kit).build(values, _options(source)) if not problem else None
        matters += problem + list(built.matters if built else ())
        requests += list(built.requests if built else ())
        if built:
            parts.update({part.id: part for part in built.parts})
            elements += built.elements
        counts.append((source.discipline, len(built.elements) if built else 0))
    model = Model(tuple(parts.values()), tuple(elements), settings["decimals"])
    return Results(model, tuple(matters + model.problems()), tuple(requests), tuple(counts))
