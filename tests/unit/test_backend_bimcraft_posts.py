"""A post of the photovoltaic discipline (vertical extrusion, no pitch) is a structural column in BIMCraft, not a beam."""
import json
import unittest

from modeler3d.backends import bimcraft
from modeler3d.shared.model import Circle, Element, Extrusion, Model, Part, Placement


def model_with_post(axis, pitch=0.0):
    part = Part("pv.post", "post", Extrusion(Circle(0.1143, 0.004), 2.458, axis), "steel")
    element = Element("pv.post.m1-1", "photovoltaic", "pv-structure", "IfcColumn", part.id,
                      Placement(1.0, 2.0, 0.029, 90.0, pitch_deg=pitch), "structure.posts", {})
    return {"parts": [part.to_dict(3)], "elements": [element.to_dict(3)]}


def commands(model):
    return [(l.split(" ", 1)[0], json.loads(l.split(" ", 1)[1])) for l in bimcraft.script(model).splitlines()]


class PostsAreColumnsTest(unittest.TestCase):
    def test_a_vertical_extrusion_is_a_column_with_its_height_and_base(self):
        found = [p for n, p in commands(model_with_post("z")) if n == "structural_column"]
        self.assertEqual(len(found), 1)
        self.assertEqual((found[0]["at"], found[0]["height"]), ([1000.0, 2000.0], 2458.0))
        self.assertAlmostEqual(found[0]["base_offset"], 0.029 * 1000 - 2458 / 2)

    def test_no_beam_is_written_for_it(self):
        self.assertFalse([n for n, _ in commands(model_with_post("z")) if n == "beam"])

    def test_a_horizontal_extrusion_stays_a_beam(self):
        self.assertTrue([n for n, _ in commands(model_with_post("x")) if n == "beam"])


if __name__ == "__main__":
    unittest.main()
