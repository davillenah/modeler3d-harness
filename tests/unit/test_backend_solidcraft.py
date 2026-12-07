"""The SolidCraft backend: a deterministic script, parts built once, and the volume the model should measure."""
import math
import unittest

from modeler3d.backends import solidcraft
from modeler3d.shared.model import Box, Circle, Element, Extrusion, Model, Part, Placement, Rectangle


def element(identifier, part, x=0.0):
    return Element(identifier, "pv", "array", "IfcColumn", part, Placement(x, 0, 0), "source")


def model(*parts, elements):
    return Model(parts, elements, 3).to_dict()


class SolidCraftBackendTest(unittest.TestCase):
    def test_a_part_is_built_once_and_each_element_is_a_named_copy(self):
        data = model(Part("pv.box", "box", Box(2, 1, 0.5), "steel"),
                     elements=(element("pv.a", "pv.box"), element("pv.b", "pv.box", 5)))
        commands = solidcraft.script(data)["commands"]
        self.assertEqual([c["command"] for c in commands], ["solid.box", "solid.move", "solid.move", "solid.remove", "appearance.assign"])
        self.assertEqual(commands[0]["params"]["length"], 2000)
        self.assertEqual([c["params"]["body_names"] for c in commands[1:3]], [["pv.a"], ["pv.b"]])
        self.assertEqual(commands[2]["params"]["matrix"][3], 5000)

    def test_a_hollow_section_is_cut_with_a_longer_cutter(self):
        data = model(Part("pv.tube", "tube", Extrusion(Circle(0.1, 0.01), 2, "z"), "steel"), elements=())
        solid, cut = solidcraft.script(data)["commands"][:2]
        self.assertEqual((solid["command"], cut["params"]["operation"], cut["params"]["targets"]),
                         ("solid.cylinder", "cut", ["part.pv.tube"]))
        self.assertEqual((solid["params"]["height"], cut["params"]["height"]), (2000, 2002))
        self.assertEqual(cut["params"]["radius"], 40)

    def test_a_rectangular_extrusion_along_x_has_its_length_along_x(self):
        data = model(Part("pv.bar", "bar", Extrusion(Rectangle(0.05, 0.03), 4, "x"), "steel"), elements=())
        params = solidcraft.script(data)["commands"][0]["params"]
        self.assertEqual((params["length"], params["width"], params["height"]), (4000, 50, 30))

    def test_the_expected_volume_follows_the_uses_of_each_part(self):
        data = model(Part("pv.box", "box", Box(2, 1, 0.5), "steel"),
                     Part("pv.tube", "tube", Extrusion(Circle(0.1, 0.01), 2, "z"), "steel"),
                     elements=(element("pv.a", "pv.box"), element("pv.b", "pv.box"), element("pv.c", "pv.tube")))
        tube = math.pi * (0.05 ** 2 - 0.04 ** 2) * 2
        self.assertAlmostEqual(solidcraft.expected(data)["volume_mm3"], (2 * 1.0 + tube) * 1e9, delta=1)
        self.assertEqual(solidcraft.expected(data)["bodies"], 3)

    def test_the_same_model_gives_the_same_script(self):
        data = model(Part("pv.box", "box", Box(2, 1, 0.5), "steel"), elements=(element("pv.a", "pv.box"),))
        self.assertEqual(solidcraft.script(data), solidcraft.script(data))


if __name__ == "__main__":
    unittest.main()
