"""What kind of model a project is, and which modules can work with it.

A module declares in its manifest the kinds of model its method covers and the ones its report wording assumes.
Outside the method the module is not run: no other method is borrowed. Outside the wording the report is produced
but stays an open matter.
"""
from dataclasses import dataclass

from modeler3d.core.errors import ProjectError
from modeler3d.core.parameters import ParameterReader

DIMENSIONS = {
    "detail": ("schematic", "design", "fabrication"),
    "frame": ("local", "georeferenced"),
}
METHOD, WORDING = "method", "wording"

NAMES = {"es": dict(detail="nivel de detalle", frame="marco de coordenadas", country="país"),
         "en": dict(detail="level of detail", frame="coordinate frame", country="country")}
MESSAGES = {
    "es": dict(method="No hay método para {cases}: el documento no se calculó.",
               needs="No se calculó porque necesita resultados de: {modules}.",
               generic="No hay redacción propia para «{value}»: se usa la genérica, que debe revisarse.",
               outdated="Queda un documento publicado antes, ahora desactualizado: {paths}.",
               wording="La redacción del documento supone otro modelo ({cases}): debe revisarse."),
    "en": dict(method="There is no method for {cases}: the document was not calculated.",
               needs="Not calculated because it needs results of: {modules}.",
               generic="There is no wording for «{value}»: the generic one is used and must be reviewed.",
               outdated="A document published earlier remains and is now outdated: {paths}.",
               wording="The wording of the document assumes another model ({cases}): it must be reviewed.")}


@dataclass(frozen=True)
class Installation:
    detail: str
    frame: str
    country: str

    def unmet(self, constraints):
        """Dimensions whose value is not among those a module accepts."""
        return [(name, getattr(self, name)) for name, accepted in constraints.items()
                if getattr(self, name) not in accepted]

    def describe(self):
        return ", ".join(f"{name} {getattr(self, name)}" for name in (*DIMENSIONS, "country"))


def parse(raw):
    """The model description of a project, or None when the project does not declare one."""
    if raw is None:
        return None
    reader = ParameterReader(raw, "project.installation")
    values = {}
    for name, allowed in DIMENSIONS.items():
        value = reader.text(name)
        if value not in allowed:
            raise ProjectError(f"project.installation.{name}: use one of {', '.join(map(str, allowed))}")
        values[name] = value
    return Installation(**values, country=reader.text("country"))


def check_constraints(constraints):
    """Names and values a manifest uses must exist. Returns the first problem found, or None."""
    for kind, dimensions in constraints.items():
        if kind not in (METHOD, WORDING):
            return f"unknown installation constraint {kind!r}"
        for name, accepted in dimensions.items():
            if name != "country" and name not in DIMENSIONS:
                return f"unknown installation dimension {name!r}"
            unknown = [v for v in accepted if name != "country" and v not in DIMENSIONS[name]]
            if unknown:
                return f"unknown {name}: {unknown}"
    return None


def _cases(unmet, language):
    return "; ".join(f"{NAMES[language][name]} «{value}»" for name, value in unmet)


def skip_reason(manifest, installation, missing, language):
    """Why a module cannot run: no method for the installation, or a result nobody could calculate."""
    if installation:
        unmet = installation.unmet(manifest.installation.get(METHOD, {}))
        if unmet:
            return MESSAGES[language]["method"].format(cases=_cases(unmet, language))
    lacking = [name for name in manifest.requires if name in missing]
    sources = [f"{module} ({', '.join(n for n in lacking if missing[n] == module)})"
               for module in sorted({missing[name] for name in lacking})]
    return MESSAGES[language]["needs"].format(modules=", ".join(sources)) if sources else None


def wording_matter(manifest, installation, language):
    unmet = installation.unmet(manifest.installation.get(WORDING, {})) if installation else []
    return MESSAGES[language]["wording"].format(cases=_cases(unmet, language)) if unmet else None
