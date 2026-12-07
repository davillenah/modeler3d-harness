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
    def test_a_part_is_one_component_and_each_element_is_an_occurrence_of_it(self):
        data = model(Part("pv.box", "box", Box(2, 1, 0.5), "steel"),
                     elements=(element("pv.a", "pv.box"), element("pv.b", "pv.box", 5)))
        commands = solidcraft.script(data)["commands"]
        self.assertEqual([c["command"] for c in commands], ["component.create", "solid.box", "component.activate",
                                                            "occurrence.copy", "occurrence.move", "occurrence.move",
                                                            "appearance.assign"])
        self.assertEqual(commands[0]["params"], {"name": "pv.box", "grounded": False})
        self.assertEqual(commands[1]["params"]["length"], 2000)
        self.assertEqual([c["params"]["occurrence"] for c in commands[4:6]], ["pv.box:1", "pv.box:2"])
        self.assertEqual(len(commands[5]["params"]["matrix"]), 16)
        self.assertEqual(commands[5]["params"]["matrix"][3], 5000)

    def test_every_copy_is_made_before_any_move_so_that_none_inherits_a_place(self):
        data = model(Part("pv.box", "box", Box(2, 1, 0.5), "steel"), Part("pv.bar", "bar", Box(1, 1, 1), "steel"),
                     elements=(element("pv.a", "pv.box"), element("pv.b", "pv.bar", 2), element("pv.c", "pv.box", 5),
                               element("pv.d", "pv.box", 9)))
        kinds = [c["command"] for c in solidcraft.script(data)["commands"] if c["command"].startswith("occurrence.")]
        self.assertEqual(kinds, ["occurrence.copy", "occurrence.copy"] + ["occurrence.move"] * 4)
        moved = [c["params"]["occurrence"] for c in solidcraft.script(data)["commands"] if c["command"] == "occurrence.move"]
        self.assertEqual(moved, ["pv.box:1", "pv.bar:1", "pv.box:2", "pv.box:3"])

    def test_the_geometry_of_a_part_is_never_repeated_however_many_times_it_is_used(self):
        parts = (Part("pv.box", "box", Box(2, 1, 0.5), "steel"),)
        few = model(*parts, elements=tuple(element(f"pv.e{i}", "pv.box", i) for i in range(2)))
        many = model(*parts, elements=tuple(element(f"pv.e{i}", "pv.box", i) for i in range(50)))
        count = lambda data: len([c for c in solidcraft.script(data)["commands"] if c["command"] == "solid.box"])  # noqa: E731
        self.assertEqual((count(few), count(many)), (1, 1))

    def test_the_colour_goes_to_the_body_of_the_part_so_every_occurrence_has_it(self):
        data = model(Part("pv.box", "box", Box(2, 1, 0.5), "steel"), elements=(element("pv.a", "pv.box"),))
        colour = solidcraft.script(data)["commands"][-1]
        self.assertEqual((colour["command"], colour["params"]["bodies"]), ("appearance.assign", ["part.pv.box"]))

    def test_a_hollow_section_is_cut_with_a_longer_cutter(self):
        data = model(Part("pv.tube", "tube", Extrusion(Circle(0.1, 0.01), 2, "z"), "steel"), elements=())
        solid, cut = solidcraft.script(data)["commands"][1:3]
        self.assertEqual((solid["command"], cut["params"]["operation"], cut["params"]["targets"]),
                         ("solid.cylinder", "cut", ["part.pv.tube"]))
        self.assertEqual((solid["params"]["height"], cut["params"]["height"]), (2000, 2002))
        self.assertEqual(cut["params"]["radius"], 40)

    def test_a_rectangular_extrusion_along_x_has_its_length_along_x(self):
        data = model(Part("pv.bar", "bar", Extrusion(Rectangle(0.05, 0.03), 4, "x"), "steel"), elements=())
        params = solidcraft.script(data)["commands"][1]["params"]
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
