"""Plugin facade of the model basis."""
from modeler3d.contracts.envelope import Output
from modeler3d.core import language
from modeler3d.core.module import Module
from modeler3d.modules.model_basis import domain, parameters, presenter, record

HEADERS = {"es": ("Identificador", "Material", "Densidad (kg/m³)"), "en": ("Identifier", "Material", "Density (kg/m³)")}


class ModelBasisModule(Module):
    def parse(self, raw):
        return parameters.parse(raw)

    def compute(self, p, requirements):
        return domain.settings(p)

    def outputs(self, p, results):
        return [Output("basis.settings", results, "-", "input")]

    def markers(self, p, results):
        return presenter.markers(p, results, HEADERS[language.current()])

    def serialize(self, p, results):
        return record.record(p, results)

    def blockers(self, p, results):
        return domain.problems(p)
