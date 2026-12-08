"""The models of every layer sit in one folder with their own names; scripts, pictures and parts stay hidden."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from modeler3d.core import exporting
from modeler3d.core.storage import write_json
from tests.unit.test_kit_leaning_support import assemble


class FakeTool:
    """Stands in for SolidCraft and BIMCraft: writes the files it is asked for and remembers where it ran."""

    def __init__(self):
        self.runs = []

    def build(self, script_path, outputs):
        self.runs.append((Path(script_path).parent, Path(script_path).name, [Path(p).name for p in outputs]))
        for path in outputs:
            Path(path).write_bytes(b"x")
        return ""

    def snapshot(self, design_path, image_path):
        Path(image_path).write_bytes(b"x")
        return ""


class ExportLayoutTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.out = Path(directory.name)
        model = assemble().model.to_dict()
        write_json(self.out / ".modeler3d" / "build" / "exchange.json",
                   {"modules": [{"outputs": [{"name": "model.neutral", "value": model}]}]})
        self.project = SimpleNamespace(build_path=self.out / ".modeler3d" / "build")
        self.tool = FakeTool()

    def visible(self):
        return sorted(p.name for p in self.out.iterdir() if p.name != ".modeler3d")

    def hidden(self):
        return sorted(p.name for p in (self.out / ".modeler3d").iterdir() if p.is_file())

    def export(self, layer, xref_sc=None, xref_bim=None):
        stem = exporting.stem_of(layer)
        script = exporting.layer_script(self.project, layer, xref_sc)
        exporting.export_solidcraft(self.project, self.out, self.tool, script, stem)
        exporting.export_bimcraft(self.project, self.out, self.tool, layer, xref_bim, None, stem)

    def test_each_layer_has_its_own_name(self):
        self.assertEqual([exporting.stem_of(k) for k in (None, "base", "design")],
                         ["model", "model-base", "model-con-panel"])

    def test_the_user_sees_only_the_models_of_both_layers(self):
        self.export("base")
        self.export("design", "model-base.sc", "model-base.bimc")
        self.assertEqual(self.visible(), [f"{stem}.{ext}" for stem in ("model-base", "model-con-panel")
                                          for ext in ("bimc", "ifc", "sc", "step")])

    def test_scripts_and_pictures_are_hidden(self):
        self.export("design", "model-base.sc", "model-base.bimc")
        self.assertEqual(self.hidden(), ["model-con-panel-iso.png", "model-con-panel.bimcraft.txt",
                                         "model-con-panel.solidcraft.json"])

    def test_the_tool_runs_from_the_folder_of_the_models_so_the_link_keeps_its_path(self):
        self.export("design", "model-base.sc", "model-base.bimc")
        self.assertEqual({folder for folder, _, _ in self.tool.runs}, {self.out})

    def test_the_design_links_the_base_by_a_name_in_the_same_folder(self):
        self.export("design", "model-base.sc", "model-base.bimc")
        script = json.loads((self.out / ".modeler3d" / "model-con-panel.solidcraft.json").read_text(encoding="utf-8"))
        self.assertEqual(script["commands"][0]["params"]["path"], "model-base.sc")
        bim = (self.out / ".modeler3d" / "model-con-panel.bimcraft.txt").read_text(encoding="utf-8").splitlines()
        self.assertEqual(json.loads(bim[1].split(" ", 1)[1])["path"], "model-base.bimc")

    def test_exporting_the_design_never_touches_the_files_of_the_base(self):
        self.export("base")
        before = {p.name: p.read_bytes() for p in self.out.iterdir() if p.is_file()}
        self.export("design", "model-base.sc", "model-base.bimc")
        self.assertEqual({name: (self.out / name).read_bytes() for name in before}, before)

    def test_the_parts_go_into_the_hidden_folder(self):
        folder = self.out / ".modeler3d" / exporting.PARTS_FOLDER
        written = exporting.export_parts(self.project, folder, self.tool, "design")
        self.assertTrue(written and all(folder in p.parents for p in written))
        self.assertEqual(self.visible(), [])

    def test_without_the_tool_only_hidden_scripts_are_written(self):
        exporting.export_solidcraft(self.project, self.out, None, exporting.layer_script(self.project, "base"), "model-base")
        exporting.export_bimcraft(self.project, self.out, None, "base", None, None, "model-base")
        self.assertEqual(self.visible(), [])
        self.assertEqual(self.hidden(), ["model-base.bimcraft.txt", "model-base.solidcraft.json"])


if __name__ == "__main__":
    unittest.main()
