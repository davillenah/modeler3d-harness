"""BIMCraft backend: footings, columns and beams from the neutral model; pure, the tool is never run."""
import json
import unittest

from modeler3d.backends import bimcraft
from modeler3d.modules.intake import domain
from modeler3d.modules.intake.parameters import Intake
from tests.unit.test_kit_post_row_truss import SETTINGS, SPEC


def lines(model):
    return [(line.split(" ", 1)[0], json.loads(line.split(" ", 1)[1])) for line in bimcraft.script(model).splitlines()]


class BimCraftBackendTest(unittest.TestCase):
    def setUp(self):
        self.model = domain.assemble(Intake((), SPEC), {}, SETTINGS).model.to_dict()
        self.lines = lines(self.model)

    def test_one_command_per_element_after_the_level_and_the_types(self):
        kinds = [name for name, _ in self.lines]
        self.assertEqual(kinds[0], "level")
        built = [k for k in kinds if k in ("footing", "structural_column", "beam")]
        self.assertEqual(len(built), len(self.model["elements"]))

    def test_each_class_goes_to_its_command(self):
        count = lambda name: len([1 for n, _ in self.lines if n == name])  # noqa: E731
        self.assertEqual(count("footing"), SPEC["post_count"])
        self.assertGreaterEqual(count("structural_column"), 4 * SPEC["post_count"])

    def test_types_are_made_once_per_section(self):
        names = [p["name"] for n, p in self.lines if n == "type"]
        self.assertEqual(len(names), len(set(names)))

    def test_lengths_are_millimetres_and_the_script_is_deterministic(self):
        footing = next(p for n, p in self.lines if n == "footing")
        self.assertEqual(footing["thickness"], 300.0)
        self.assertEqual(bimcraft.script(self.model), bimcraft.script(self.model))


if __name__ == "__main__":
    unittest.main()
