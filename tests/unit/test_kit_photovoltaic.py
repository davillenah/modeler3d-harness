"""The photovoltaic kit builds only from what the discipline published and never guesses the rest."""
import math
import unittest

from modeler3d.shared.kits import photovoltaic
from modeler3d.shared.kits.registry import kit_named, published_names

OPTIONS = {"material": "pv-module", "mount_height_reference": "low-edge"}


def published():
    tables = [dict(module=f"M-{n}", row=1, east_m=n * 7.0, north_m=0.0, size_along_m=6.0, size_across_m=3.0)
              for n in (1, 2)]
    return {"layout.placements": tables, "layout.frame": {"row_bearing_deg": 90.0},
            "pv_module.datasheet": {"id": "m", "thickness_m": 0.03}, "array.tilt": 30.0, "array.azimuth": 0.0,
            "site.mount_height": 1.0}


class PhotovoltaicKitTest(unittest.TestCase):
    def test_equal_tables_share_one_part(self):
        built = photovoltaic.build(published(), OPTIONS)
        self.assertEqual((len(built.parts), len(built.elements)), (1, 2))
        self.assertAlmostEqual(built.parts[0].shape.size_y_m, 3 / math.cos(math.radians(30)))

    def test_the_height_follows_what_the_mount_height_measures(self):
        low = photovoltaic.build(published(), OPTIONS).elements[0].placement.z_m
        centre = photovoltaic.build(published(), dict(OPTIONS, mount_height_reference="centre")).elements[0].placement.z_m
        self.assertEqual(centre, 1.0)
        self.assertAlmostEqual(low, 1.0 + 3 / math.cos(math.radians(30)) / 2 * 0.5)

    def test_missing_data_is_requested_and_nothing_is_built(self):
        values = published()
        del values["array.tilt"]
        built = photovoltaic.build(values, OPTIONS)
        self.assertEqual(built.elements, ())
        self.assertEqual((built.requests[0].name, built.requests[0].from_discipline), ("array.tilt", "photovoltaic"))

    def test_an_undeclared_height_reference_is_an_open_matter(self):
        built = photovoltaic.build(published(), dict(OPTIONS, mount_height_reference=None))
        self.assertEqual(built.elements, ())
        self.assertIn("low edge or the centre", built.matters[0])

    def test_a_face_that_does_not_look_across_the_rows_is_asked_back(self):
        values = dict(published(), **{"array.azimuth": 45.0})
        built = photovoltaic.build(values, OPTIONS)
        self.assertEqual(built.elements, ())
        self.assertEqual(built.requests[0].name, "array.azimuth")
        self.assertIn("right angle", built.matters[0])

    def test_an_area_with_its_own_slope_keeps_its_tilt_azimuth_and_rows(self):
        values = published()
        values["layout.placements"][0]["area"], values["layout.placements"][1]["area"] = "S1", "S2"
        values["layout.areas"] = [{"id": "S1"}, {"id": "S2", "tilt_deg": 20.0, "azimuth_deg": 90.0}]
        first, second = photovoltaic.build(values, OPTIONS).elements
        self.assertEqual((first.placement.tilt_deg, first.placement.facing_deg), (30.0, 0.0))
        self.assertEqual((second.placement.tilt_deg, second.placement.facing_deg, second.placement.yaw_deg), (20.0, 90.0, 180.0))

    def test_the_registry_knows_the_kit_and_its_names(self):
        self.assertIs(kit_named("photovoltaic"), photovoltaic)
        self.assertEqual(published_names(), sorted(photovoltaic.NAMES))


if __name__ == "__main__":
    unittest.main()
