"""Posts: the modeller works out their height; an incomplete or contradictory declaration is asked back."""
import math
import unittest

from modeler3d.shared.kits import photovoltaic
from tests.unit.test_kit_photovoltaic import OPTIONS, published

POSTS = {"along_offsets_m": [-2.0, 2.0], "embedment_m": 0.5, "section": "circular", "diameter_m": 0.1}
WITH_MATERIAL = dict(OPTIONS, post_material="steel")


def build(posts, options=WITH_MATERIAL):
    values = published()
    if posts is not None:
        values["structure.posts"] = posts
    return photovoltaic.build(values, options)


class PostsTest(unittest.TestCase):
    def test_every_table_gets_its_posts_with_one_shared_part(self):
        built = build(POSTS)
        posts = [e for e in built.elements if e.ifc_class == "IfcColumn"]
        self.assertEqual((len(posts), len(built.elements)), (4, 6))
        self.assertEqual(len({p.part for p in posts}), 1)
        self.assertEqual(built.matters, ())

    def test_the_height_runs_from_the_buried_end_to_the_underside_of_the_table(self):
        built = build(POSTS)
        table = built.elements[0]
        top = table.placement.z_m - 0.03 / 2 / math.cos(math.radians(30))
        part = next(p for p in built.parts if p.id.startswith("photovoltaic.post"))
        self.assertAlmostEqual(part.shape.length_m, top + 0.5)
        post = next(e for e in built.elements if e.ifc_class == "IfcColumn")
        self.assertAlmostEqual(post.placement.z_m, (top - 0.5) / 2)

    def test_posts_stand_along_the_rows_of_the_table(self):
        built = build(POSTS)
        table = built.elements[0]
        first = next(e for e in built.elements if e.ifc_class == "IfcColumn")
        self.assertAlmostEqual(first.placement.x_m, table.placement.x_m - 2.0)
        self.assertAlmostEqual(first.placement.y_m, table.placement.y_m)

    def test_without_the_declaration_the_tables_stay_and_the_posts_are_requested(self):
        built = build(None)
        self.assertEqual(len(built.elements), 2)
        self.assertEqual(built.requests[0].name, "structure.posts")

    def test_a_contradictory_section_is_asked_back_with_options(self):
        built = build(dict(POSTS, width_m=0.05))
        self.assertEqual(len(built.elements), 2)
        self.assertEqual(built.requests[0].name, "structure.posts_section")
        self.assertIn("circular", built.requests[0].options)

    def test_a_missing_embedment_is_asked_back(self):
        built = build({k: v for k, v in POSTS.items() if k != "embedment_m"})
        self.assertEqual(built.requests[0].name, "structure.posts")
        self.assertTrue(any("embedment_m" in m for m in built.matters))

    def test_without_a_post_material_nothing_is_guessed(self):
        built = build(POSTS, OPTIONS)
        self.assertEqual(len(built.elements), 2)
        self.assertTrue(any("material of the posts" in m for m in built.matters))


if __name__ == "__main__":
    unittest.main()
