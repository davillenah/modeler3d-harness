"""Panels rest on a horizontal member of the design layer; what cannot be resolved is an open matter."""
import math
import unittest

from modeler3d.backends import solidcraft
from modeler3d.modules.intake import domain
from modeler3d.modules.intake.parameters import Intake
from tests.unit.test_kit_base_structure import SETTINGS, SPEC
from tests.unit.test_kit_members import BEAM

MODEL_SETTINGS = {"decimals": 3, "materials": SETTINGS["materials"] + [{"id": "glass"}]}
MOUNT = {"id": "row", "on": "structure.beam.rail", "count": 5, "first_along_m": 1.2, "pitch_m": 2.4, "size_along_m": 2.0,
         "slope_length_m": 1.0, "thickness_m": 0.03, "tilt_deg": 28, "facing_deg": 180, "material": "glass"}


def run(*mounts, beam=BEAM):
    design = {"discipline": "structure", "members": [beam], "mounts": list(mounts)}
    return domain.assemble(Intake((), SPEC, design), {}, MODEL_SETTINGS)


def panels(results):
    return [e for e in results.model.elements if e.ifc_class == "IfcSolarDevice"]


class MountsTest(unittest.TestCase):
    def test_the_panels_share_one_part_and_follow_the_member(self):
        results = run(MOUNT)
        built = panels(results)
        self.assertEqual(results.matters, ())
        self.assertEqual((len(built), len({p.part for p in built})), (5, 1))
        self.assertEqual({p.layer for p in built}, {"design"})
        rail = next(e for e in results.model.elements if e.id == "structure.beam.rail")
        self.assertAlmostEqual(built[0].placement.x_m, rail.placement.x_m - 6.0 + 1.2)
        self.assertAlmostEqual(built[4].placement.x_m - built[0].placement.x_m, 4 * 2.4)

    def test_the_low_edge_lies_on_the_top_of_the_member(self):
        built = panels(run(MOUNT))[0]
        tilt = math.radians(28)
        self.assertAlmostEqual(built.placement.z_m, 6.1 + 0.075 + 0.5 * math.sin(tilt) + 0.015 * math.cos(tilt))

    def test_a_face_that_does_not_look_across_the_member_is_reported(self):
        results = run(dict(MOUNT, facing_deg=90))
        self.assertEqual(panels(results), [])
        self.assertTrue(any("right angle" in m for m in results.matters))

    def test_panels_beyond_the_end_of_the_member_are_reported(self):
        results = run(dict(MOUNT, count=6))
        self.assertEqual(panels(results), [])
        self.assertTrue(any("beyond" in m for m in results.matters))

    def test_an_unknown_member_a_missing_number_or_an_unknown_material_add_nothing(self):
        for change, word in (({"on": "structure.beam.none"}, "none"), ({"tilt_deg": None}, "tilt_deg"),
                             ({"material": "wood"}, "wood")):
            results = run(dict(MOUNT, **change))
            self.assertEqual(panels(results), [], word)
            self.assertTrue(any(word in m for m in results.matters), word)

    def test_the_model_is_valid_and_the_script_has_every_body(self):
        results = run(MOUNT)
        self.assertEqual(results.model.problems(), [])
        model = results.model.to_dict()
        self.assertEqual(solidcraft.expected(model)["bodies"], 25 + 1 + 5)


if __name__ == "__main__":
    unittest.main()
