"""Texts of the intake report."""
from modeler3d.core.formatting import cells, number

WORDS = {"es": dict(none="Ninguno.", header=("Disciplina", "Elementos"), request="se solicita a {d}: `{n}` ({r})"),
         "en": dict(none="None.", header=("Discipline", "Elements"), request="requested from {d}: `{n}` ({r})")}


VIEWS = {"es": dict(plan="Planta del modelo", elevation="Elevación del modelo (vista desde el sur)",
                    plan_axes=("Este (m)", "Norte (m)"), elevation_axes=("Este (m)", "Altura (m)")),
         "en": dict(plan="Plan of the model", elevation="Elevation of the model (seen from the south)",
                    plan_axes=("East (m)", "North (m)"), elevation_axes=("East (m)", "Height (m)"))}


def bullets(items, none):
    return "\n".join(f"- {item}" for item in items) or none


def source_table(counts, header):
    rows = [f"| {cells(header)} |", "|---|---|"]
    return "\n".join(rows + [f"| {cells([d, number(n, 0)])} |" for d, n in counts])


def markers(results, language_code):
    words = WORDS[language_code]
    asked = [words["request"].format(d=r.from_discipline, n=r.name, r=r.reason) for r in results.requests]
    return {"ELEMENT_COUNT": number(len(results.model.elements), 0), "PART_COUNT": number(len(results.model.parts), 0),
            "SOURCE_TABLE": source_table(results.counts, words["header"]),
            "OPEN_MATTERS": bullets(results.matters, words["none"]), "REQUESTS": bullets(asked, words["none"])}
