"""The 2D views are PNG bytes drawn from the model, nothing else."""
import unittest

from modeler3d.backends import views
from modeler3d.shared.model import Box, Circle, Element, Extrusion, Model, Part, Placement

PNG = b"\x89PNG\r\n\x1a\n"


def model():
    parts = (Part("a.table", "t", Box(4, 2, 0.04), "glass"), Part("a.post", "p", Extrusion(Circle(0.1), 2, "z"), "steel"))
    elements = (Element("a.table.1", "a", "array", "IfcSolarDevice", "a.table", Placement(0, 0, 2, 90, 20, 0), "s"),
                Element("a.post.1", "a", "structure", "IfcColumn", "a.post", Placement(1, 0, 0.5), "s"))
    return Model(parts, elements, 3).to_dict()


class ViewsTest(unittest.TestCase):
    def test_plan_and_elevation_are_png_images(self):
        labels = ("East (m)", "North (m)")
        self.assertTrue(views.plan_png(model(), labels, "Plan").startswith(PNG))
        self.assertTrue(views.elevation_png(model(), ("East (m)", "Height (m)"), "Elevation").startswith(PNG))


if __name__ == "__main__":
    unittest.main()
