"""Plugin facade of the intake."""
import math
from pathlib import Path

from modeler3d.backends import views
from modeler3d.contracts.envelope import Output
from modeler3d.core import language
from modeler3d.core.module import Module
from modeler3d.shared import measures
from modeler3d.modules.intake import domain, parameters, presenter, record


class IntakeModule(Module):
    def parse(self, raw):
        return parameters.parse(raw)

    def compute(self, p, requirements):
        values = {k: v for k, v in requirements.items() if k != "basis.settings"}
        return domain.assemble(p, values, requirements["basis.settings"])

    def outputs(self, p, results):
        return [Output("model.neutral", results.model.to_dict(), "-"),
                Output("model.element_count", len(results.model.elements), "-"),
                Output("model.open_matters", list(results.matters), "-"),
                *self._measures(results.model.to_dict()), *self._panels(results.model)]

    @staticmethod
    def _panels(model):
        """What the support fixes for the energy study: the tilt the panels lean at and how many there are."""
        panels = [e for e in model.elements if e.ifc_class == "IfcSolarDevice" and e.layer == "design"]
        if not panels:  # no panels: no tilt, never a made-up one
            return []
        shape = next(part.shape for part in model.parts if part.id == panels[0].part)
        tilt = panels[0].placement.tilt_deg
        return [Output("support.panel_tilt", round(tilt, 3), "deg"),
                Output("support.panel_count", len(panels), "-"),
                Output("support.module_orientation", "portrait" if shape.size_y_m > shape.size_x_m else "landscape", "-"),
                Output("support.panel_projected_width", round(shape.size_y_m * math.cos(math.radians(tilt)), 3), "m")]

    @staticmethod
    def _measures(model):
        """Plain numbers of the model: what the debates and the checks of later simulations are held against."""
        box = measures.extent(model)
        size = [0.0] * 3 if box is None else [high - low for low, high in zip(box["min_m"], box["max_m"])]
        return [Output("model.part_count", len(model["parts"]), "-"),
                Output("model.volume", round(measures.volume_m3(model), 6), "m3"),
                Output("model.length", round(size[0], 3), "m"), Output("model.width", round(size[1], 3), "m"),
                Output("model.height", round(size[2], 3), "m")]

    def figures(self, p, results, directory):
        model, words = results.model.to_dict(), presenter.VIEWS[language.current()]
        if not model["elements"]:
            return []
        files = {"plan.png": views.plan_png(model, words["plan_axes"], words["plan"]),
                 "elevation.png": views.elevation_png(model, words["elevation_axes"], words["elevation"])}
        for name, content in files.items():
            (Path(directory) / name).write_bytes(content)
        return [Path(directory) / name for name in files]

    def requests(self, p, results):
        return list(results.requests)

    def markers(self, p, results):
        return presenter.markers(results, language.current())

    def serialize(self, p, results):
        return record.record(p, results)

    def blockers(self, p, results):
        return list(results.matters)
