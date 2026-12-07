"""Plugin facade of the SolidCraft script."""
from dataclasses import replace

from modeler3d.backends import solidcraft
from modeler3d.contracts.envelope import Output
from modeler3d.core import language
from modeler3d.core.module import Module
from modeler3d.modules.solidcraft_script import domain, parameters, presenter, record


class SolidCraftScriptModule(Module):
    def parse(self, raw):
        return parameters.parse(raw)

    def acquire(self, p, services):
        """The tool is reached here, through the injected service; without it the script is not verified."""
        return replace(p, measure=services.measure)

    def compute(self, p, requirements):
        model = requirements["model.neutral"]
        script, expected = solidcraft.script(model), solidcraft.expected(model)
        measured = domain.summarize(p.measure(script) if p.measure and model["elements"] else None)
        return {"script": script, "expected": expected, "measured": measured,
                "problems": domain.problems(expected, measured, p.volume_tolerance_pct, p.extent_tolerance_mm)}

    def outputs(self, p, results):
        return [Output("solid.script", results["script"], "-"), Output("solid.expected", results["expected"], "mm3"),
                Output("solid.measured", results["measured"], "mm3")]

    def markers(self, p, results):
        return presenter.markers(results, p.volume_tolerance_pct, p.extent_tolerance_mm, language.current())

    def serialize(self, p, results):
        return record.record(p, results)

    def blockers(self, p, results):
        return list(results["problems"])

    def warnings(self, p, results):
        return [] if results["measured"]["run"] else [presenter.WORDS[language.current()]["not_run"]]
