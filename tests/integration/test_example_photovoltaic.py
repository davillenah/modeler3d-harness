"""The photovoltaic example runs the whole pipeline: basis, intake, both languages, golden model."""
import json
import shutil
import unittest

from modeler3d.contracts.envelope import Envelope, Output, load_envelope
from modeler3d.core.pipeline import Pipeline
from modeler3d.core.project import Project
from modeler3d.core.registry import Registry
from modeler3d.core.services import OfflineTransport, SolidCraftTool
from modeler3d.core.storage import read_json, write_json
from tests.support import GOLDEN, ROOT, TemporaryFolderCase

EXAMPLE = ROOT / "examples" / "photovoltaic"
PNG_SIGNATURE = bytes([137]) + b"PNG"
GOLDEN_MODEL = GOLDEN / "photovoltaic-model.json"
GOLDEN_SCRIPT = GOLDEN / "photovoltaic-solidcraft.json"


class FakeTool:
    """Measures what the model expects, scaled or shifted: the tests never need SolidCraft."""

    def __init__(self, expected, volume_scale=1.0, shift_mm=0.0):
        self.expected, self.volume_scale, self.shift_mm = expected, volume_scale, shift_mm

    def eval(self, script, directory):
        box = self.expected["extent_mm"]
        bbox = {"min": [v + self.shift_mm for v in box["min"]], "max": [v + self.shift_mm for v in box["max"]]}
        return {"body_count": self.expected["bodies"], "bodies": [{"bbox": bbox}],
                "total": {"volume_mm3": self.expected["volume_mm3"] * self.volume_scale}}


class ExamplePhotovoltaicTest(TemporaryFolderCase):
    def setUp(self):
        super().setUp()
        self.directory = self.folder / "example"
        shutil.copytree(EXAMPLE, self.directory, ignore=shutil.ignore_patterns(".modeler3d"))

    def run_example(self, language="es", tool=None):
        project = Project.load(self.directory)
        pipeline = Pipeline(project, Registry.discover(), draw_figures=False, transport=OfflineTransport(),
                            report_language=language, tool=tool)
        return pipeline, {r.module_id: r for r in pipeline.run()}

    def test_the_model_matches_the_golden_file(self):
        _, reports = self.run_example()
        model = reports["intake"].envelope.values()["model.neutral"]
        self.assertEqual(model, json.loads(GOLDEN_MODEL.read_text(encoding="utf-8")))

    def test_the_script_matches_the_golden_file(self):
        _, reports = self.run_example()
        script = reports["solidcraft-script"].envelope.values()["solid.script"]
        self.assertEqual(script, json.loads(GOLDEN_SCRIPT.read_text(encoding="utf-8")))

    def test_without_the_tool_the_script_is_not_verified_and_says_so(self):
        _, reports = self.run_example()
        report = reports["solidcraft-script"]
        self.assertEqual(report.envelope.values()["solid.measured"], {"run": False})
        self.assertTrue(report.warnings)

    def test_a_tool_that_builds_the_model_verifies_the_script(self):
        _, reports = self.run_example(tool=self.tool(1.0))
        report = reports["solidcraft-script"]
        self.assertEqual(report.envelope.values()["solid.measured"]["bodies"], 12)
        self.assertEqual(report.warnings, [])
        self.assertFalse([b for b in report.blockers if "SolidCraft" in b or "volume" in b])

    def test_a_script_that_builds_something_else_is_an_open_matter(self):
        _, reports = self.run_example(tool=self.tool(1.2))
        self.assertTrue(any("volume differs" in b for b in reports["solidcraft-script"].blockers))

    def test_a_model_that_is_built_in_another_place_is_an_open_matter(self):
        _, reports = self.run_example(tool=self.tool(1.0, shift_mm=50))
        self.assertTrue(any("extent differs" in b for b in reports["solidcraft-script"].blockers))

    def tool(self, scale, shift_mm=0.0):
        from modeler3d.backends import solidcraft
        _, reports = self.run_example()
        model = reports["intake"].envelope.values()["model.neutral"]
        return FakeTool(solidcraft.expected(model), scale, shift_mm)

    @unittest.skipUnless(SolidCraftTool.locate(), "SolidCraft is not installed")
    def test_the_installed_tool_builds_exactly_what_the_model_describes(self):
        _, reports = self.run_example(tool=SolidCraftTool.locate())
        report = reports["solidcraft-script"]
        self.assertFalse([b for b in report.blockers if "SolidCraft" in b or "volume" in b], report.blockers)
        self.assertEqual(report.envelope.values()["solid.measured"]["bodies"], 12)

    def test_the_script_is_exported_without_the_tool(self):
        from modeler3d.core.exporting import export_solidcraft
        self.run_example()
        written = export_solidcraft(Project.load(self.directory), self.folder / "out")
        self.assertEqual([p.name for p in written], ["model.solidcraft.json"])
        self.assertEqual(written[0].parent.name, ".modeler3d")  # the script is not for the user to read
        self.assertEqual(read_json(written[0]), json.loads(GOLDEN_SCRIPT.read_text(encoding="utf-8")))

    def test_the_intake_publishes_plain_numbers_for_the_debates(self):
        _, reports = self.run_example()
        values = reports["intake"].envelope.values()
        self.assertEqual(values["model.part_count"], 2)
        self.assertAlmostEqual(values["model.volume"], 3.638551, places=5)
        self.assertEqual((values["model.length"], values["model.width"]), (12.4, 8.415))
        self.assertAlmostEqual(values["model.height"], 3.434, places=3)

    def test_the_views_are_drawn_when_figures_are_asked(self):
        project = Project.load(self.directory)
        Pipeline(project, Registry.discover(), draw_figures=True, transport=OfflineTransport()).run()
        assets = project.build_path / "intake" / "assets"
        self.assertTrue((assets / "plan.png").read_bytes().startswith(PNG_SIGNATURE))
        self.assertTrue((assets / "elevation.png").is_file())

    def test_every_memo_has_a_name_of_delivery_in_both_languages(self):
        registry = Registry.discover()
        for module_id in ("model-basis", "intake", "solidcraft-script"):
            self.assertEqual(sorted(registry.get(module_id).delivery), ["en", "es"])

    def test_a_simulation_runs_the_tool_and_delivers_with_those_names(self):
        from modeler3d.core.simulation import simulate
        root = self.folder / "simulations"
        done = simulate(Project.load(self.directory), Registry.discover(), draw_figures=False,
                        transport=OfflineTransport(), root=root, tool=self.tool(1.0), languages=("es", "en"))
        folders = sorted(p.name for p in (done.directory / "es").iterdir() if p.is_dir())
        self.assertEqual(folders, ["01_Base_del_Modelo", "02_Incorporacion_de_Disciplinas", "03_Guion_SolidCraft"])
        self.assertTrue((done.directory / "en" / "03_SolidCraft_Script" / "M3D-MC-03-L_SolidCraft_Script.md").is_file())
        measured = read_json(done.directory / ".modeler3d" / "build" / "es" / "solidcraft-script" / "outputs.json")
        self.assertTrue(any(o["name"] == "solid.measured" and o["value"]["run"] for o in measured["outputs"]))

    def test_a_simulation_produces_only_the_language_of_the_project(self):
        from modeler3d.core.simulation import simulate
        done = simulate(Project.load(self.directory), Registry.discover(), draw_figures=False,
                        transport=OfflineTransport(), root=self.folder / "simulations", tool=self.tool(1.0))
        self.assertEqual(sorted(p.name for p in done.directory.iterdir() if not p.name.startswith(".")), ["es"])
        self.assertFalse((done.directory / ".modeler3d" / "build" / "en").exists())

    def test_both_languages_give_the_same_model(self):
        _, spanish = self.run_example("es")
        _, english = self.run_example("en")
        self.assertEqual(spanish["intake"].envelope.revision, english["intake"].envelope.revision)

    def test_an_unchanged_project_is_reused(self):
        self.run_example()
        second, _ = self.run_example()
        self.assertEqual(second.reused, ["model-basis", "intake", "solidcraft-script"])

    def test_the_example_is_invented_and_stays_a_draft(self):
        _, reports = self.run_example()
        self.assertTrue(all(report.blockers for report in reports.values()))

    def test_a_missing_value_is_requested_not_invented(self):
        path = self.directory / "handoff" / "photovoltaic.json"
        envelope = load_envelope(read_json(path))
        kept = [o for o in envelope.outputs if o.name != "array.tilt"]
        write_json(path, Envelope.create("photovoltaic", envelope.project, "design-handover", "1.0.0", kept).to_dict())
        _, reports = self.run_example()
        values = reports["intake"].envelope.values()
        self.assertEqual(values["model.element_count"], 0)
        self.assertEqual(reports["intake"].envelope.requests[0].name, "array.tilt")
        self.assertTrue(any("array.tilt" in m for m in values["model.open_matters"]))

    def change_posts(self, change):
        path = self.directory / "handoff" / "photovoltaic.json"
        envelope = load_envelope(read_json(path))
        outputs = [Output(o.name, change(o.value), o.unit, o.origin) if o.name == "structure.posts" else o
                   for o in envelope.outputs]
        write_json(path, Envelope.create("photovoltaic", envelope.project, "design-handover", "1.0.0",
                                         outputs).to_dict())

    def test_the_example_has_four_tables_and_eight_posts(self):
        _, reports = self.run_example()
        self.assertEqual(reports["intake"].envelope.values()["model.element_count"], 12)

    def test_the_modeller_asks_back_and_the_answer_completes_the_model(self):
        self.change_posts(lambda spec: dict(spec, width_m=0.05))
        _, reports = self.run_example()
        asked = reports["intake"].envelope.requests[0]
        self.assertEqual((asked.name, asked.options), ("structure.posts_section", ("circular", "square", "rectangular")))
        self.assertEqual(reports["intake"].envelope.values()["model.element_count"], 4)
        self.change_posts(lambda spec: {k: v for k, v in spec.items() if k != "width_m"})
        _, reports = self.run_example()
        self.assertEqual(reports["intake"].envelope.values()["model.element_count"], 12)
        self.assertEqual(reports["intake"].envelope.requests, ())


if __name__ == "__main__":
    unittest.main()
