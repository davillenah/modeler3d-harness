"""Volume, extent and outline of a model: the numbers every backend and check is held against."""
import math
import unittest

from modeler3d.shared.measures import extent, outline_points, volume_m3
from modeler3d.shared.model import Box, Circle, Element, Extrusion, Model, Part, Placement


def one(shape, **place):
    where = Placement(*(place.get(k, 0.0) for k in ("x_m", "y_m", "z_m")), place.get("yaw_deg", 0.0),
                      place.get("tilt_deg", 0.0), place.get("facing_deg", 0.0))
    return Model((Part("a.part", "p", shape, "steel"),),
                 (Element("a.one", "a", "s", "IfcWall", "a.part", where, "src"),), 4).to_dict()


class MeasuresTest(unittest.TestCase):
    def test_a_box_turned_by_the_tilt_has_the_extent_of_its_rotated_corners(self):
        model = one(Box(6, 4, 0.04), yaw_deg=90, tilt_deg=30, facing_deg=0, z_m=2)
        box = extent(model)
        high = 4 * math.cos(math.radians(30)) + 0.04 * math.sin(math.radians(30))
        self.assertAlmostEqual(box["max_m"][0] - box["min_m"][0], 6)
        self.assertAlmostEqual(box["max_m"][1] - box["min_m"][1], high)
        self.assertAlmostEqual((box["max_m"][2] + box["min_m"][2]) / 2, 2)

    def test_a_round_post_has_the_extent_of_a_circle_whatever_its_turn(self):
        model = one(Extrusion(Circle(0.1), 2, "z"), yaw_deg=45)
        box = extent(model)
        self.assertAlmostEqual(box["max_m"][0] - box["min_m"][0], 0.1)
        self.assertAlmostEqual(box["max_m"][2] - box["min_m"][2], 2)

    def test_an_empty_model_has_no_extent_and_no_volume(self):
        empty = Model().to_dict()
        self.assertEqual((extent(empty), volume_m3(empty)), (None, 0))

    def test_the_outline_of_a_box_is_its_eight_corners(self):
        model = one(Box(1, 1, 1), x_m=5)
        points = outline_points(model, model["elements"][0])
        self.assertEqual(len(points), 8)
        self.assertEqual({round(p[0], 6) for p in points}, {4.5, 5.5})


if __name__ == "__main__":
    unittest.main()
