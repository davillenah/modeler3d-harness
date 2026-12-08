"""Panels leaning on the truss with their support and fasteners: tilt from the geometry, counts from the length."""
import math
import unittest

from modeler3d.modules.intake import domain
from modeler3d.modules.intake.parameters import Intake
from modeler3d.shared.kits import leaning_support
from tests.unit.test_kit_post_row_truss import SETTINGS, SPEC

M10 = {"diameter_m": 0.010, "head_diameter_m": 0.01777, "head_height_m": 0.0064, "washer_diameter_m": 0.020,
       "washer_thickness_m": 0.002}
M8 = {"diameter_m": 0.008, "head_diameter_m": 0.01443, "head_height_m": 0.0053, "washer_diameter_m": 0.016,
      "washer_thickness_m": 0.0016}
SUPPORT = {"facing_deg": 28.0, "foot_run_m": 0.9,
           "module": {"long_m": 2.382, "short_m": 1.134, "thickness_m": 0.033},
           "layout": {"module_gap_m": 0.015, "end_clearance_m": 0.5, "expansion_gap_m": 0.1, "rail_segment_max_m": 25.0},
           "arm": {"width_m": 0.10, "height_m": 0.05, "outboard_m": 0.10}, "rail": {"side_m": 0.05},
           "stop": {"along_m": 0.05, "across_m": 0.03, "height_m": 0.03}, "bolts": {"arm": M10, "stop": M8},
           "materials": {"steel": "steel", "module": "pv-module"}}
BASE = dict(SPEC, axis_bearing_deg=118.0)
SETTINGS_PV = {"decimals": 3, "materials": [{"id": "steel"}, {"id": "concrete"}, {"id": "pv-module"}]}


def assemble(base=BASE, support=SUPPORT):
    return domain.assemble(Intake((), base, None, support), {}, SETTINGS_PV)


def of(results, text):
    return [e for e in results.model.elements if text in e.id]


class LeaningSupportTest(unittest.TestCase):
    def test_it_builds_without_open_matters(self):
        results = assemble()
        self.assertEqual(results.matters, ())
        self.assertEqual(results.model.problems(), [])

    def test_the_tilt_follows_the_geometry(self):
        panel = of(assemble(), "support.panel-1")[0]
        rise = 6.0 - (5.0 + 0.05)
        self.assertAlmostEqual(panel.placement.tilt_deg, math.degrees(math.atan2(rise, 0.9)), places=2)
        self.assertEqual(panel.placement.facing_deg, 28.0)

    def test_the_back_of_the_panel_touches_the_top_chord_corner(self):
        panel = next(e for e in assemble().model.elements if e.id == "support.panel-1")
        tilt, slope, thick = math.radians(panel.placement.tilt_deg), 2.382, 0.033
        height_of_edge = panel.placement.z_m + slope / 2 * math.sin(tilt) - thick / 2 * math.cos(tilt)
        self.assertGreater(height_of_edge, 6.0)  # it rises above the chord it leans on

    def test_panels_fill_the_length_in_rail_segments_of_at_most_the_maximum(self):
        results = assemble()
        self.assertEqual(len([e for e in results.model.elements if e.ifc_class == "IfcSolarDevice"]), 28)
        self.assertEqual(len(of(results, "support.rail-")), 2)

    def test_more_posts_give_more_panels_and_segments(self):
        small = len([e for e in assemble().model.elements if e.ifc_class == "IfcSolarDevice"])
        long = len([e for e in assemble(dict(BASE, post_count=14)).model.elements if e.ifc_class == "IfcSolarDevice"])
        self.assertGreater(long, small)
        self.assertEqual(len(of(assemble(dict(BASE, post_count=14)), "support.rail-")), 6)

    def test_every_panel_has_two_stops_and_each_stop_a_bolt(self):
        results = assemble()
        self.assertEqual(len(of(results, ".stop-1")) + len(of(results, ".stop-2")),
                         2 * 28 + 2 * 28 * 3)  # the stop and its washer, head and shank
        arms = [e for e in results.model.elements if e.ifc_class == "IfcMember" and e.id.startswith("support.arm-")
                and e.id.count(".") == 1]
        self.assertEqual(len(of(results, ".bolt-1.shank")), len(arms))
        self.assertEqual(len(of(results, ".bolt-3.shank")), len(arms))

    def test_parts_are_defined_once(self):
        results = assemble()
        self.assertLess(len(results.model.parts), 60)
        self.assertLess(len(results.model.parts), len(results.model.elements) / 20)

    def test_every_element_of_the_support_is_design_layer(self):
        self.assertEqual({e.layer for e in assemble().model.elements if e.id.startswith("support.")}, {"design"})

    def test_the_panels_stand_on_the_side_the_face_looks_at(self):
        results = assemble()
        panel = of(results, "support.panel-1")[0].placement
        one, two = (next(e for e in results.model.elements if e.id == f"base.truss.chord-{n}").placement for n in (1, 2))
        axis = ((one.x_m + two.x_m) / 2, (one.y_m + two.y_m) / 2)
        offset = (panel.x_m - axis[0]) * math.sin(math.radians(28)) + (panel.y_m - axis[1]) * math.cos(math.radians(28))
        self.assertGreater(offset, 0.5)  # toward the facing bearing

    def test_the_support_publishes_its_tilt_and_count_for_the_energy_study(self):
        from modeler3d.modules.intake.module import IntakeModule
        published = {o.name: o.value for o in IntakeModule._panels(assemble().model)}
        self.assertAlmostEqual(published["support.panel_tilt"], math.degrees(math.atan2(0.95, 0.9)), places=2)
        self.assertEqual(published["support.panel_count"], 28)
        self.assertEqual(published["support.module_orientation"], "portrait")
        self.assertGreater(published["support.panel_projected_width"], 0)

    def test_without_panels_nothing_is_published(self):
        from modeler3d.modules.intake.module import IntakeModule
        self.assertEqual(IntakeModule._panels(domain.assemble(Intake((), BASE), {}, SETTINGS_PV).model), [])

    def test_the_colours_tell_panels_support_and_fasteners_apart(self):
        from modeler3d.shared import palette
        colours = palette.by_system(assemble().model.to_dict())
        self.assertEqual(len({colours["pv-panels"], colours["pv-support"], colours["pv-fasteners"]}), 3)

    def test_a_value_not_declared_is_an_open_matter(self):
        for key in ("foot_run_m", "module", "layout", "arm", "rail", "stop", "bolts", "facing_deg"):
            built = leaning_support.build(dict(SUPPORT, **{key: None}), BASE, {"steel", "concrete", "pv-module"})
            self.assertTrue(built.matters, key)
            self.assertEqual(built.elements, ())

    def test_it_needs_the_truss_base(self):
        built = leaning_support.build(SUPPORT, {"layout": "other"}, {"steel", "concrete", "pv-module"})
        self.assertTrue(any("post-row-truss" in m for m in built.matters))


if __name__ == "__main__":
    unittest.main()
