import unittest

from modeler3d.core import input_check


class InputCheckTest(unittest.TestCase):
    def test_a_module_without_schema_is_not_checked(self):
        self.assertEqual(input_check.mismatches("not-a-module", {}), [])


class IntakeSchemaTest(unittest.TestCase):
    """The base and the support are optional layers: a project that only receives panels from another discipline passes."""

    def test_a_project_with_only_sources_has_no_mismatch(self):
        raw = {"sources": [{"discipline": "photovoltaic", "kit": "photovoltaic", "material": "m",
                            "mount_height_reference": "low-edge", "post_material": "p"}]}
        self.assertEqual([], input_check.mismatches("intake", raw))

    def test_a_design_layer_is_known(self):
        raw = {"sources": [], "design": {"discipline": "x", "members": []}}
        self.assertEqual([], input_check.mismatches("intake", raw))


if __name__ == "__main__":
    unittest.main()
