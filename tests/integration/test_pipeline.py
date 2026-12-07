"""The engine runs end to end with a stub plugin that consumes data of another discipline."""
import contextlib
import io
import json
import textwrap
import unittest

from modeler3d.cli import main
from modeler3d.contracts.envelope import Envelope, Output
from modeler3d.core.pipeline import Pipeline
from modeler3d.core.project import Project
from modeler3d.core.registry import Registry
from modeler3d.core.services import OfflineTransport
from modeler3d.core.storage import write_json
from tests.support import TemporaryFolderCase

PLUGIN = '''
from modeler3d.contracts.envelope import Output
from modeler3d.core.module import Module


class AreaModule(Module):
    def parse(self, raw):
        return raw

    def compute(self, parameters, requirements):
        return requirements["external.length"] * parameters["width"]

    def outputs(self, parameters, results):
        return [Output("model.area", results, "m2")]

    def markers(self, parameters, results):
        return {"AREA": str(results)}

    def serialize(self, parameters, results):
        return {"area": results}
'''


class StubPluginTest(TemporaryFolderCase):
    def setUp(self):
        super().setUp()
        addon = self.folder / "addons" / "area_plugin"
        addon.mkdir(parents=True)
        (addon / "__init__.py").write_text("", encoding="utf-8")
        (addon / "module.py").write_text(textwrap.dedent(PLUGIN), encoding="utf-8")
        for language, word in (("es", "Area"), ("en", "Area")):
            (addon / f"template.{language}.md").write_text(f"{word}: @@AREA@@", encoding="utf-8")
        write_json(addon / "manifest.json", {
            "id": "area", "version": "1.0.0", "title": "Area", "template": "template.es.md",
            "entry_point": "area_plugin.module:AreaModule",
            "requires": ["external.length"], "publishes": ["model.area"]})
        self.project_directory = self.folder / "project"
        write_json(self.project_directory / "project.json", dict(
            id="p", discipline="3d-modeling", modules=["area"], imports=["other.json"],
            plugin_directories=["../addons"], publish={}))
        write_json(self.project_directory / "inputs" / "area.json", {"width": 2})
        other = Envelope.create("fire-protection", "p", "survey", "1.0.0", [Output("external.length", 10, "m")])
        write_json(self.project_directory / "other.json", other.to_dict())

    def run_project(self):
        project = Project.load(self.project_directory)
        pipeline = Pipeline(project, Registry.discover(*project.plugin_directories), draw_figures=False,
                            transport=OfflineTransport())
        return pipeline, pipeline.run()

    def test_a_plugin_consumes_the_envelope_of_another_discipline(self):
        _, reports = self.run_project()
        self.assertEqual(reports[0].envelope.values(), {"model.area": 20})
        build = self.project_directory / ".modeler3d" / "build"
        exchange = json.loads((build / "exchange.json").read_text(encoding="utf-8"))
        self.assertEqual(exchange["discipline"], "3d-modeling")
        self.assertIn("20", (build / "area" / "report.md").read_text(encoding="utf-8"))

    def test_an_unchanged_module_is_reused(self):
        first, _ = self.run_project()
        second, _ = self.run_project()
        self.assertEqual(first.recalculated, ["area"])
        self.assertEqual(second.reused, ["area"])


class CliTest(unittest.TestCase):
    def call(self, *arguments):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main(list(arguments))
        return code, out.getvalue(), err.getvalue()

    def test_lists_modules_even_when_there_are_none(self):
        self.assertEqual(self.call("modules")[0], 0)

    def test_expected_failures_return_an_error_code(self):
        code, _, err = self.call("run", "missing-project")
        self.assertEqual(code, 1)
        self.assertIn("error:", err)


if __name__ == "__main__":
    unittest.main()
