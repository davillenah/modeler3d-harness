"""Base layer: an existing portal structure from a survey; a value not surveyed is an open matter, never guessed."""
import math
import unittest

from modeler3d.backends import solidcraft
from modeler3d.modules.intake import domain
from modeler3d.modules.intake.parameters import Intake, parse
from modeler3d.shared import measures
from modeler3d.shared.kits import base_structure

MATERIALS = {"steel", "concrete"}
SPEC = {"axis_bearing_deg": 90, "origin": {"east_m": 10.0, "north_m": 5.0}, "portal_count": 3, "portal_spacing_m": 6.0,
        "width_m": 1.5, "height_m": 6.0, "footing": {"length_m": 0.8, "width_m": 0.4, "height_m": 0.3},
        "plate": {"side_m": 0.5, "thickness_m": 0.02}, "post": {"section": "square", "side_m": 0.12},
        "beam": {"section": "square", "side_m": 0.1}, "materials": {"steel": "steel", "concrete": "concrete"}}
SETTINGS = {"decimals": 3, "materials": [{"id": "steel"}, {"id": "concrete"}]}


def build(spec=SPEC):
    return base_structure.build(spec, MATERIALS)


class BaseStructureTest(unittest.TestCase):
    def test_counts_and_one_part_per_distinct_shape(self):
        built = build()
        self.assertEqual(len(built.parts), 5)
        self.assertEqual(len(built.elements), 3 * 7 + 2 * 2)  # per portal: 2 posts, 2 footings, 2 plates, 1 cross; 2 bays
        self.assertEqual(built.matters, ())

    def test_every_element_is_base_layer_and_posts_carry_an_anchor(self):
        built = build()
        self.assertEqual({e.layer for e in built.elements}, {"base"})
        posts = [e for e in built.elements if e.ifc_class == "IfcColumn"]
        self.assertEqual(len(posts), 6)
        self.assertTrue(all(p.ports[0].kind == "anchor" for p in posts))

    def test_the_posts_stand_along_the_axis_and_across_it(self):
        built = build()
        by_id = {e.id: e for e in built.elements}
        first, last = by_id["base.portal-0.post-1"], by_id["base.portal-2.post-2"]
        self.assertAlmostEqual(first.placement.x_m, 10.0)  # at bearing 90 the across offset runs north-south
        self.assertAlmostEqual(first.placement.y_m, 5.0 + 0.75)
        self.assertAlmostEqual(last.placement.x_m, 10.0 + 12.0)
        self.assertAlmostEqual(last.placement.y_m, 5.0 - 0.75)

    def test_the_post_runs_from_the_plate_to_the_height(self):
        built = build()
        post = next(p for p in built.parts if p.id.startswith("base.post"))
        self.assertAlmostEqual(post.shape.length_m, 6.0 - 0.3 - 0.02)
        element = next(e for e in built.elements if e.id == "base.portal-0.post-1")
        self.assertAlmostEqual(element.placement.z_m, 0.32 + post.shape.length_m / 2)

    def test_beams_are_flush_with_the_top_height(self):
        built = build()
        cross = next(e for e in built.elements if e.id == "base.portal-1.cross")
        self.assertAlmostEqual(cross.placement.z_m, 6.0 - 0.05)
        self.assertAlmostEqual(math.fmod(cross.placement.yaw_deg, 360), 180.0)

    def test_a_missing_value_is_an_open_matter_and_nothing_is_built(self):
        for key in ("height_m", "footing", "origin", "portal_count"):
            built = build({k: v for k, v in SPEC.items() if k != key})
            self.assertEqual(built.elements, (), key)
            self.assertTrue(any(key in m for m in built.matters), key)

    def test_an_unknown_material_or_a_contradictory_section_is_reported(self):
        self.assertTrue(any("concrete" in m for m in
                            build(dict(SPEC, materials={"steel": "steel", "concrete": "stone"})).matters))
        built = build(dict(SPEC, post={"section": "circular", "diameter_m": 0.1, "width_m": 0.2}))
        self.assertEqual(built.elements, ())
        self.assertTrue(any("base.post" in m for m in built.matters))

    def test_a_structure_too_low_for_its_footing_is_reported(self):
        self.assertTrue(any("clear" in m for m in build(dict(SPEC, height_m=0.31)).matters))

    def test_the_intake_builds_the_base_first_and_the_model_is_valid(self):
        results = domain.assemble(Intake((), SPEC), {}, SETTINGS)
        self.assertEqual(results.matters, ())
        self.assertEqual(dict(results.counts), {"base": 25})
        self.assertEqual(results.model.problems(), [])

    def test_the_solidcraft_script_and_the_expected_volume_agree_with_the_model(self):
        model = domain.assemble(Intake((), SPEC), {}, SETTINGS).model.to_dict()
        script = solidcraft.script(model)
        moves = [c for c in script["commands"] if c["command"] == "occurrence.move"]
        self.assertEqual(len(moves), 25)
        self.assertEqual(solidcraft.expected(model)["bodies"], 25)
        self.assertGreater(measures.volume_m3(model), 0)

    def test_the_intake_inputs_accept_an_optional_base(self):
        raw = {"sources": [{"discipline": "photovoltaic", "kit": "photovoltaic", "material": "pv-module",
                            "mount_height_reference": "centre"}]}
        self.assertIsNone(parse(raw).base)
        self.assertEqual(parse(dict(raw, base=SPEC)).base, SPEC)


if __name__ == "__main__":
    unittest.main()
