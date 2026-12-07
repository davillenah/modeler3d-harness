"""Design layer: beams and cables placed on the anchors of the base; what cannot be resolved is an open matter."""
import math
import unittest

from modeler3d.modules.intake import domain
from modeler3d.modules.intake.parameters import Intake
from modeler3d.shared import measures
from modeler3d.shared.model import Placement
from modeler3d.shared.transform import axes
from tests.unit.test_kit_base_structure import SETTINGS, SPEC

BEAM = {"id": "rail", "kind": "beam", "material": "steel", "section": {"section": "square", "side_m": 0.15},
        "from": {"anchor": "base.portal-0.post-1", "offset_m": [0, 0, 0.1]},
        "to": {"anchor": "base.portal-2.post-1", "offset_m": [0, 0, 0.1]}}
CABLE = {"id": "tie-1", "kind": "cable", "material": "steel", "diameter_m": 0.016,
         "from": {"anchor": "base.portal-0.post-1"},
         "to": {"anchor": "base.portal-0.post-1", "offset_m": [0, 3.0, 0], "to_ground": True}}


def model_with(*members):
    design = {"discipline": "structure", "members": list(members)}
    return domain.assemble(Intake((), SPEC, design), {}, SETTINGS)


class PitchTest(unittest.TestCase):
    def test_a_pitched_part_rises_along_its_bearing(self):
        x_axis, _, z_axis = axes(Placement(0, 0, 0, 90, pitch_deg=30).to_dict(6))
        self.assertAlmostEqual(x_axis[0], math.cos(math.radians(30)))
        self.assertAlmostEqual(x_axis[2], 0.5)
        self.assertAlmostEqual(sum(a * b for a, b in zip(x_axis, z_axis)), 0.0)

    def test_pitch_and_tilt_do_not_mix(self):
        with self.assertRaises(Exception):
            Placement(0, 0, 0, pitch_deg=10, tilt_deg=10)


class MembersTest(unittest.TestCase):
    def test_the_beam_rests_on_the_anchors_and_spans_between_them(self):
        results = model_with(BEAM)
        beam = next(e for e in results.model.elements if e.id == "structure.beam.rail")
        post = next(e for e in results.model.elements if e.id == "base.portal-0.post-1")
        self.assertEqual(results.matters, ())
        self.assertEqual(beam.layer, "design")
        self.assertAlmostEqual(beam.placement.x_m, post.placement.x_m + 6.0)
        self.assertAlmostEqual(beam.placement.z_m, 6.0 + 0.1)
        part = next(p for p in results.model.parts if p.id == beam.part)
        self.assertAlmostEqual(part.shape.length_m, 12.0)

    def test_the_cable_runs_from_the_anchor_down_to_the_ground(self):
        results = model_with(CABLE)
        cable = next(e for e in results.model.elements if e.layer == "design")
        self.assertEqual(results.matters, ())
        part = next(p for p in results.model.parts if p.id == cable.part)
        self.assertAlmostEqual(part.shape.length_m, math.hypot(3.0, 6.0))
        self.assertAlmostEqual(cable.placement.z_m, 6.0 / 2)
        self.assertLess(cable.placement.pitch_deg, 0)
        box = measures.extent(results.model.to_dict())
        self.assertAlmostEqual(box["min_m"][2], 0.0, places=2)

    def test_an_unknown_anchor_or_material_adds_nothing(self):
        results = model_with(dict(CABLE, **{"from": {"anchor": "base.portal-9.post-1"}}), dict(BEAM, material="wood"))
        self.assertEqual(len([e for e in results.model.elements if e.layer == "design"]), 0)
        self.assertTrue(any("portal-9" in m for m in results.matters))
        self.assertTrue(any("wood" in m for m in results.matters))

    def test_equal_cables_share_one_part(self):
        second = dict(CABLE, id="tie-2")
        results = model_with(CABLE, second)
        self.assertEqual(len([p for p in results.model.parts if p.id.startswith("structure.cable")]), 1)
        self.assertEqual(results.model.problems(), [])

    def test_a_design_without_a_base_is_an_open_matter(self):
        results = domain.assemble(Intake((), None, {"discipline": "structure", "members": [BEAM]}), {}, SETTINGS)
        self.assertTrue(any("no base" in m for m in results.matters))


if __name__ == "__main__":
    unittest.main()
