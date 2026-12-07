"""A layer on its own, with the other one linked as an external reference that is never copied or changed."""
import json
import unittest

from modeler3d.backends import bimcraft, solidcraft
from modeler3d.shared.layers import only_layer
from tests.unit.test_kit_leaning_support import assemble


class LayerXrefTest(unittest.TestCase):
    def setUp(self):
        self.model = assemble().model.to_dict()

    def test_a_layer_keeps_only_its_elements_and_the_parts_they_use(self):
        design = only_layer(self.model, "design")
        self.assertEqual({e["layer"] for e in design["elements"]}, {"design"})
        used = {e["part"] for e in design["elements"]}
        self.assertEqual({p["id"] for p in design["parts"]}, used)
        self.assertLess(len(design["elements"]), len(self.model["elements"]))

    def test_no_layer_keeps_the_whole_model(self):
        self.assertIs(only_layer(self.model, None), self.model)

    def test_the_base_layer_is_the_same_with_or_without_the_other_layer(self):
        base = only_layer(self.model, "base")
        self.assertTrue(all(e["layer"] == "base" for e in base["elements"]))
        self.assertEqual([e for e in self.model["elements"] if e["layer"] == "base"], base["elements"])

    def test_solidcraft_links_the_base_first_and_builds_none_of_it(self):
        script = solidcraft.script(only_layer(self.model, "design"), "../base/model.sc")["commands"]
        self.assertEqual(script[0], {"command": "component.insert_design", "params": {"path": "../base/model.sc", "name": "base"}})
        names = [c["params"].get("body_name", "") for c in script]
        self.assertFalse(any(n.startswith("part.base.") for n in names))

    def test_bimcraft_links_the_base_and_writes_no_base_element(self):
        lines = bimcraft.script(only_layer(self.model, "design"), "../base/model.bimc").splitlines()
        self.assertTrue(lines[1].startswith("link "))
        self.assertEqual(json.loads(lines[1].split(" ", 1)[1])["path"], "../base/model.bimc")
        self.assertEqual(len([l for l in lines if l.startswith("footing ")]), 0)  # the footings stay in the base

    def test_without_a_reference_the_scripts_are_as_before(self):
        self.assertNotIn("component.insert_design", [c["command"] for c in solidcraft.script(self.model)["commands"]])
        self.assertNotIn("link ", bimcraft.script(self.model))


if __name__ == "__main__":
    unittest.main()
