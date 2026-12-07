"""Pure rules of the model basis: what is shared with the other modules, and what is wrong with it."""

LENGTH_UNIT = "m"


def duplicated_materials(materials):
    ids = [m.id for m in materials]
    return sorted({i for i in ids if ids.count(i) > 1})


def settings(parameters):
    """The conventions published to the modules that build the model."""
    return {"decimals": parameters.decimals, "length_unit": LENGTH_UNIT,
            "materials": [{"density_kg_m3": m.density_kg_m3, "id": m.id, "name": m.name}
                          for m in sorted(parameters.materials, key=lambda m: m.id)]}


def problems(parameters):
    return [f"material {name} is defined more than once" for name in duplicated_materials(parameters.materials)]
