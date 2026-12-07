"""The optional requirements of the intake are exactly what the kits read."""
import unittest

from modeler3d.core.registry import Registry
from modeler3d.shared.kits.registry import published_names


class IntakeManifestTest(unittest.TestCase):
    def test_optional_names_match_the_kits(self):
        manifest = Registry.discover().get("intake")
        self.assertEqual(sorted(manifest.optional), published_names())


if __name__ == "__main__":
    unittest.main()
