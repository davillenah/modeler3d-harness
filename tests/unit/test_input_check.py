import unittest

from modeler3d.core import input_check


class InputCheckTest(unittest.TestCase):
    def test_a_module_without_schema_is_not_checked(self):
        self.assertEqual(input_check.mismatches("not-a-module", {}), [])


if __name__ == "__main__":
    unittest.main()
