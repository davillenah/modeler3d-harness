"""Base layer: a row of lattice posts under a lattice truss; counts and distances are parameters, nothing is guessed."""
import unittest

from modeler3d.modules.intake import domain
from modeler3d.modules.intake.parameters import Intake
from modeler3d.shared import measures
from modeler3d.shared.kits import post_row_truss

MATERIALS = {"steel", "concrete"}
ANGLE = {"section": "square", "side_m": 0.08}
SPEC = {"layout": "post-row-truss", "axis_bearing_deg": 90, "origin": {"east_m": 0.0, "north_m": 0.0},
        "post_count": 4, "post_spacing_m": 10.0, "end_overhang_m": 2.0, "height_m": 6.0,
        "footing": {"length_m": 0.4, "width_m": 0.8, "height_m": 0.3},
        "post": {"plan_along_m": 0.25, "plan_across_m": 0.4, "panel_height_m": 0.6, "leg": ANGLE, "tie": ANGLE,
                 "diagonal": ANGLE},
        "truss": {"width_m": 1.5, "depth_m": 1.0, "panel_length_m": 2.5, "chord": ANGLE},
        "materials": {"steel": "steel", "concrete": "concrete"}}
SETTINGS = {"decimals": 3, "materials": [{"id": "steel"}, {"id": "concrete"}]}


def build(**changes):
    return post_row_truss.build(dict(SPEC, **changes), MATERIALS)


def of(built, text):
    return [e for e in built.elements if text in e.id]


class PostRowTrussTest(unittest.TestCase):
    def test_it_builds_without_open_matters(self):
        built = build()
        self.assertEqual(built.matters, ())
        self.assertEqual({e.layer for e in built.elements}, {"base"})

    def test_one_footing_and_four_legs_per_post(self):
        built = build()
        self.assertEqual(len(of(built, ".footing")), 4)
        self.assertEqual(len(of(built, ".leg-")), 16)
        self.assertTrue(all(p.ports[0].kind == "anchor" for p in of(built, ".leg-")))

    def test_the_truss_length_follows_count_and_spacing(self):
        for count, spacing in ((4, 10.0), (6, 7.5), (1, 10.0)):
            built = build(post_count=count, post_spacing_m=spacing)
            chords = of(built, "truss.chord")
            ends = measures.extent(domain.assemble(Intake((), dict(SPEC, post_count=count, post_spacing_m=spacing)), {},
                                                   SETTINGS).model.to_dict())
            length = (count - 1) * spacing + 4.0
            self.assertEqual(len(chords), 4)
            self.assertAlmostEqual(ends["max_m"][0] - ends["min_m"][0], length, delta=0.5)

    def test_the_outside_is_the_surveyed_size(self):
        box = measures.extent(domain.assemble(Intake((), SPEC), {}, SETTINGS).model.to_dict())
        size = [round(box["max_m"][i] - box["min_m"][i], 3) for i in range(3)]
        self.assertEqual(size, [34.0, 1.5, 6.0])

    def test_more_posts_add_whole_posts_only(self):
        few, many = build(post_count=3), build(post_count=5)
        per_post = len([e for e in few.elements if ".post-0." in e.id])
        self.assertEqual(len([e for e in many.elements if ".post-" in e.id]) - len([e for e in few.elements if ".post-" in e.id]),
                         2 * per_post)

    def test_panels_follow_the_heights_and_lengths(self):
        built = build()
        self.assertEqual(len(of(built, ".post-0.front.diagonal-")), round((6.0 - 1.0 - 0.3) / 0.6))
        self.assertEqual(len(of(built, "truss.web-")), 2 * round(34.0 / 2.5))

    def test_parts_are_defined_once(self):
        built = build()
        self.assertLess(len(built.parts), len(built.elements) / 10)
        self.assertEqual(len({p.id for p in built.parts}), len(built.parts))

    def test_the_model_has_no_broken_reference(self):
        results = domain.assemble(Intake((), SPEC), {}, SETTINGS)
        self.assertEqual(results.model.problems(), [])
        self.assertEqual(results.matters, ())

    def test_a_value_not_surveyed_is_an_open_matter(self):
        for key in ("post_count", "post_spacing_m", "height_m", "truss", "footing", "post"):
            built = build(**{key: None})
            self.assertTrue(built.matters, key)
            self.assertEqual(built.elements, ())

    def test_an_undeclared_section_is_asked_back(self):
        bad = dict(SPEC["post"], leg={"section": "square"})
        built = build(post=bad)
        self.assertTrue(any("side_m" in m for m in built.matters))
        self.assertEqual(built.elements, ())

    def test_the_height_must_clear_footing_and_truss(self):
        self.assertTrue(any("clear" in m for m in build(height_m=1.2).matters))


if __name__ == "__main__":
    unittest.main()
