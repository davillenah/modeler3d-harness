"""The modeller asks back instead of deciding the shape; a consistent declaration becomes a section."""
import unittest

from modeler3d.core.errors import ParameterError
from modeler3d.shared.model import Circle, Extrusion, Rectangle
from modeler3d.shared.sections import KINDS, profile_from


class SectionTest(unittest.TestCase):
    def test_a_circular_declaration_becomes_a_circle(self):
        section, matters, requests = profile_from({"section": "circular", "diameter_m": 0.05}, "pipe.main", "piping")
        self.assertEqual((section, matters, requests), (Circle(0.05), (), ()))

    def test_a_square_declaration_becomes_equal_sides(self):
        section, _, _ = profile_from({"section": "square", "side_m": 0.05, "wall_m": 0.003}, "structure.post", "pv")
        self.assertEqual(section, Rectangle(0.05, 0.05, 0.003))

    def test_circular_with_square_measures_is_a_contradiction_and_is_asked_back(self):
        section, matters, requests = profile_from(
            {"section": "circular", "width_m": 0.05, "height_m": 0.05}, "pipe.main", "piping")
        self.assertIsNone(section)
        self.assertIn("pipe.main: a circular section does not take height_m", matters)
        self.assertEqual((requests[0].name, requests[0].from_discipline, requests[0].options),
                         ("pipe.main_section", "piping", KINDS))

    def test_a_missing_kind_or_measure_is_asked_back(self):
        for spec in ({}, {"section": "rectangular", "width_m": 0.1}, {"section": "oval"}):
            with self.subTest(spec=spec):
                section, matters, requests = profile_from(spec, "pipe.main", "piping")
                self.assertEqual((section, bool(matters), len(requests)), (None, True, 1))

    def test_a_wall_must_fit_inside_the_section(self):
        with self.assertRaises(ParameterError):
            Circle(0.05, 0.03)

    def test_an_extrusion_is_written_with_fixed_precision(self):
        data = Extrusion(Circle(0.0504, 0.003), 3).to_dict(2)
        self.assertEqual(data, {"axis": "x", "kind": "extrusion", "length_m": 3.0,
                                "section": {"kind": "circle", "diameter_m": 0.05, "wall_m": 0.0}})


if __name__ == "__main__":
    unittest.main()
