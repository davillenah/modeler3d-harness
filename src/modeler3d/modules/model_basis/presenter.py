"""Texts of the model basis report."""
from modeler3d.core.formatting import cells, grouped, number


def material_table(settings, header):
    rows = [f"| {cells(header)} |", "|---|---|---|"]
    rows += [f"| {cells([m['id'], m['name'], grouped(m['density_kg_m3'])])} |" for m in settings["materials"]]
    return "\n".join(rows)


def markers(parameters, settings, header):
    return {"PROJECT_NAME": parameters.identity.name, "LENGTH_UNIT": settings["length_unit"],
            "DECIMALS": number(settings["decimals"], 0), "MATERIAL_COUNT": number(len(settings["materials"]), 0),
            "MATERIAL_TABLE": material_table(settings, header)}
