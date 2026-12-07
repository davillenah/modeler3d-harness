"""BIMCraft backend: footings, columns and beams from the neutral model; pure, the tool is never run."""
import json
import math
import unittest

from modeler3d.backends import bimcraft
from modeler3d.modules.intake import domain
from modeler3d.modules.intake.parameters import Intake
from tests.unit.test_kit_post_row_truss import SETTINGS, SPEC


def lines(model):
    return [(line.split(" ", 1)[0], json.loads(line.split(" ", 1)[1])) for line in bimcraft.script(model).splitlines()]


class BimCraftBackendTest(unittest.TestCase):
    def setUp(self):
        self.model = domain.assemble(Intake((), SPEC), {}, SETTINGS).model.to_dict()
        self.lines = lines(self.model)

    def test_one_command_per_element_after_the_level_and_the_types(self):
        kinds = [name for name, _ in self.lines]
        self.assertEqual(kinds[0], "level")
        built = [k for k in kinds if k in ("footing", "structural_column", "beam")]
        self.assertEqual(len(built), len(self.model["elements"]))

    def test_each_class_goes_to_its_command(self):
        count = lambda name: len([1 for n, _ in self.lines if n == name])  # noqa: E731
        self.assertEqual(count("footing"), SPEC["post_count"])
        self.assertGreaterEqual(count("structural_column"), 4 * SPEC["post_count"])

    def test_types_are_made_once_per_section(self):
        names = [p["name"] for n, p in self.lines if n == "type"]
        self.assertEqual(len(names), len(set(names)))

    def test_lengths_are_millimetres_and_the_script_is_deterministic(self):
        footing = next(p for n, p in self.lines if n == "footing")
        self.assertEqual(footing["thickness"], 300.0)
        self.assertEqual(bimcraft.script(self.model), bimcraft.script(self.model))


def kinds(text):
    return [(line.split(" ", 1)[0], json.loads(line.split(" ", 1)[1])) for line in text.splitlines()]


class BimCraftFamilyTest(unittest.TestCase):
    """A panel is drawn once, as a family, and every panel of the layout is a component of it."""

    @classmethod
    def setUpClass(cls):
        from tests.unit.test_kit_leaning_support import BASE, assemble
        cls.build = staticmethod(lambda **changes: assemble(dict(BASE, **changes)).model.to_dict())
        cls.model = cls.build()
        cls.lines = kinds(bimcraft.script(cls.model))

    def only(self, name, **match):
        return [p for n, p in self.lines if n == name and all(p.get(k) == v for k, v in match.items())]

    def test_the_panel_is_one_family_with_the_solar_device_class(self):
        panels = [p for p in self.only("family") if p["ifc"]["class"] == "IFCSOLARDEVICE"]
        self.assertEqual(len(panels), 1)
        self.assertEqual(len(panels[0]["types"]), 1)

    def test_each_panel_is_one_component_of_that_family(self):
        family = next(p for p in self.only("family") if p["ifc"]["class"] == "IFCSOLARDEVICE")
        components = self.only("component", family=family["name"])
        self.assertEqual(len(components), len([e for e in self.model["elements"] if e["ifc_class"] == "IfcSolarDevice"]))
        self.assertEqual({c["type"] for c in components}, set(family["types"]))

    def test_the_panels_are_no_longer_beams(self):
        self.assertEqual(self.only("beam", type="Plate 1134x33"), [])

    def test_more_panels_add_components_and_never_families(self):
        long = kinds(bimcraft.script(self.build(post_count=14)))
        count = lambda lines, name: len([1 for n, _ in lines if n == name])  # noqa: E731
        self.assertEqual(count(long, "family"), count(self.lines, "family"))
        self.assertGreater(count(long, "component"), count(self.lines, "component"))

    def test_the_tilt_is_in_the_profile_and_the_height_is_the_centre_of_the_panel(self):
        element = next(e for e in self.model["elements"] if e["ifc_class"] == "IfcSolarDevice")
        family = next(p for p in self.only("family") if p["ifc"]["class"] == "IFCSOLARDEVICE")
        profile, tilt = family["forms"][0]["profile"], math.radians(element["placement"]["tilt_deg"])
        slope, thick = 2382.0, 33.0
        rows = [b for _, b in profile]
        self.assertAlmostEqual(max(rows) - min(rows), slope * math.sin(tilt) + thick * math.cos(tilt), delta=0.01)
        self.assertEqual((family["forms"][0]["from"], family["forms"][0]["to"]), (-567.0, 567.0))
        component = next(p for p in self.only("component") if p["family"] == family["name"])
        self.assertAlmostEqual(component["offset"], element["placement"]["z_m"] * 1000, delta=0.001)

    def test_the_turn_of_the_component_is_the_bearing_of_the_part(self):
        element = next(e for e in self.model["elements"] if e["ifc_class"] == "IfcSolarDevice")
        component = next(p for p in self.only("component") if p["family"].startswith("photovoltaic"))
        self.assertAlmostEqual(component["angle"] % 360, (90 - element["placement"]["yaw_deg"]) % 360, places=3)

    def test_a_part_that_rises_along_its_length_is_not_drawn_as_a_family_but_as_a_beam(self):
        from modeler3d.shared.model import Box, Element, Model, Part, Placement
        part = Part("pv.slab", "slab", Box(2.0, 0.5, 0.1), "steel")
        rising = Element("pv.a", "pv", "array", "IfcMember", "pv.slab", Placement(0, 0, 1, 90.0, pitch_deg=30.0), "source")
        names = [n for n, _ in kinds(bimcraft.script(Model((part,), (rising,), 3).to_dict()))]
        self.assertIn("beam", names)
        self.assertNotIn("family", names)

    def test_panels_support_and_fasteners_each_have_a_material_of_their_own_colour(self):
        from modeler3d.shared.palette import FIXED
        materials = {p["name"]: p["color"] for p in self.only("material")}
        self.assertEqual(materials, FIXED)
        order = [name for name, _ in self.lines]
        self.assertLess(max(i for i, n in enumerate(order) if n == "material"), min(i for i, n in enumerate(order) if n == "family"))
        panel = next(p for p in self.only("family") if p["ifc"]["class"] == "IFCSOLARDEVICE")
        self.assertEqual(panel["forms"][0]["material"], "pv-panels")
        self.assertTrue(all("pv-fasteners" in p["name"] for p in self.only("type") if p["material"] == "pv-fasteners"))

    def test_the_base_keeps_the_plain_materials_and_makes_none(self):
        base = domain.assemble(Intake((), SPEC), {}, SETTINGS).model.to_dict()
        self.assertNotIn("material ", bimcraft.script(base))

    def test_the_script_is_deterministic(self):
        self.assertEqual(bimcraft.script(self.model), bimcraft.script(self.model))


if __name__ == "__main__":
    unittest.main()
