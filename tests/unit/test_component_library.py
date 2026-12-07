"""Every family a model draws is saved on its own in the library of components, and the library keeps an index."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from modeler3d.backends import bimcraft
from modeler3d.core import exporting
from modeler3d.core.storage import read_json
from modeler3d.shared.layers import only_layer
from tests.unit.test_kit_leaning_support import assemble


class FakeBimCraft:
    """Stands in for the tool: it writes what the script asks it to save, from the folder of the script."""

    def build(self, script_path, outputs):
        for path in outputs:
            Path(path).write_text("project", encoding="utf-8")
        for line in Path(script_path).read_text(encoding="utf-8").splitlines():
            if line.startswith("family ") and '"save"' in line:
                target = Path(script_path).parent / json.loads(line.split(" ", 1)[1])["save"]
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("family", encoding="utf-8")
        return None


class ComponentLibraryTest(unittest.TestCase):
    def setUp(self):
        self.model = only_layer(assemble().model.to_dict(), "design")
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.root = Path(self.folder.name)

    def export(self, model=None, library="components"):
        with mock.patch.object(exporting, "neutral_model", return_value=model or self.model):
            return exporting.export_bimcraft(None, self.root / "out", FakeBimCraft(), None, None, self.root / library)

    def test_a_family_is_saved_under_its_name_in_lower_case_with_hyphens(self):
        self.assertEqual(bimcraft.file_name("photovoltaic module 46.548deg", "1134x2382x33"),
                         "photovoltaic-module-46-548deg-1134x2382x33.bimf")
        self.assertNotEqual(bimcraft.file_name("pv module", "1x2x3"), bimcraft.file_name("pv module", "1x2x4"))

    def test_the_script_saves_each_family_where_the_library_is_and_never_without_it(self):
        saves = [json.loads(line.split(" ", 1)[1]) for line in bimcraft.script(self.model, None, "../lib").splitlines()
                 if line.startswith("family ") and '"save"' in line]
        self.assertEqual(len(saves), 2)
        self.assertEqual(sorted(s["save"] for s in saves), sorted(f"../lib/{e['file']}" for e in bimcraft.catalog(self.model)))
        self.assertNotIn('"save"', bimcraft.script(self.model))

    def test_the_catalog_describes_each_family_without_the_instances(self):
        entries = bimcraft.catalog(self.model)
        self.assertEqual([e["ifc_class"] for e in entries], ["IFCSOLARDEVICE", "IFCMEMBER"])
        self.assertEqual(entries[0]["size_mm"], "1134x2382x33")
        self.assertTrue(all(set(e) == {"name", "file", "ifc_class", "category", "types", "size_mm", "source_part", "materials"}
                            for e in entries))
        self.assertEqual([m["name"] for m in entries[0]["materials"]], ["pv-panels"])

    def test_exporting_writes_one_file_for_each_family_and_the_index(self):
        written = self.export()
        names = sorted(p.name for p in (self.root / "components").iterdir())
        self.assertEqual(names, sorted(["index.json", *(e["file"] for e in bimcraft.catalog(self.model))]))
        self.assertIn(self.root / "components" / "index.json", written)
        self.assertEqual([c["name"] for c in read_json(self.root / "components" / "index.json")["components"]],
                         sorted(e["name"] for e in bimcraft.catalog(self.model)))

    def test_the_library_grows_and_a_second_export_does_not_duplicate_a_family(self):
        self.export()
        self.export()
        index = read_json(self.root / "components" / "index.json")["components"]
        self.assertEqual(len(index), 2)
        other = json.loads(json.dumps(self.model))
        for part in other["parts"]:
            if part["id"].startswith("support.panel"):
                part["shape"]["size_z_m"] = 0.040
        self.export(other)
        self.assertGreater(len(read_json(self.root / "components" / "index.json")["components"]), 2)

    def test_the_script_that_loads_the_library_makes_the_materials_before_the_families(self):
        entries = bimcraft.catalog(self.model)
        lines = bimcraft.load_script(entries, "components").splitlines()
        kinds = [line.split(" ", 1)[0] for line in lines]
        self.assertEqual(kinds, ["material", "material"][:len(entries[0]["materials"]) + len(entries[1]["materials"])] + ["family"] * 2)
        self.assertTrue(all(json.loads(l.split(" ", 1)[1])["path"].startswith("components/") for l in lines if l.startswith("family")))

    def test_without_a_library_nothing_is_saved(self):
        with mock.patch.object(exporting, "neutral_model", return_value=self.model):
            exporting.export_bimcraft(None, self.root / "out", FakeBimCraft(), None, None, None)
        self.assertFalse((self.root / "components").exists())


if __name__ == "__main__":
    unittest.main()
