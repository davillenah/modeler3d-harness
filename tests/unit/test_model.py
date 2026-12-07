"""The neutral model: identifiers, references, fixed precision and determinism."""
import json
import unittest

from modeler3d.core.errors import ParameterError
from modeler3d.shared.model import Box, Element, Model, Part, Placement, fixed, slug


def element(identifier="pv.table.a", part="pv.part"):
    return Element(identifier, "pv", "array", "IfcSolarDevice", part, Placement(1.23456, 2, 3), "layout.placements")


class ModelTest(unittest.TestCase):
    def test_precision_is_fixed_and_negative_zero_never_appears(self):
        self.assertEqual(fixed(1.23456, 2), 1.23)
        self.assertEqual(json.dumps(fixed(-0.0001, 2)), "0.0")

    def test_a_box_needs_positive_sides(self):
        with self.assertRaises(ParameterError):
            Box(1, 0, 1)

    def test_an_identifier_is_dotted_lower_case(self):
        with self.assertRaises(ParameterError):
            element("Table A")
        self.assertEqual(slug("M 0001/B"), "m-0001-b")

    def test_references_and_repeats_are_reported(self):
        part = Part("pv.part", "table", Box(1, 1, 1), "glass")
        model = Model((part,), (element("pv.table.a"), element("pv.table.a"), element("pv.table.b", "pv.none")))
        found = model.problems()
        self.assertIn("element identifier repeated: pv.table.a", found)
        self.assertIn("pv.table.b: unknown part pv.none", found)

    def test_the_same_model_gives_the_same_text_whatever_the_order(self):
        part = Part("pv.part", "table", Box(1, 1, 1), "glass")
        first = Model((part,), (element("pv.table.a"), element("pv.table.b")), 2)
        second = Model((part,), (element("pv.table.b"), element("pv.table.a")), 2)
        self.assertEqual(json.dumps(first.to_dict()), json.dumps(second.to_dict()))
        self.assertEqual(first.to_dict()["elements"][0]["placement"]["x_m"], 1.23)


if __name__ == "__main__":
    unittest.main()
