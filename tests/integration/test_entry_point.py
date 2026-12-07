import subprocess
import sys
import unittest

from tests.support import ROOT


class EntryPointTest(unittest.TestCase):
    def test_launcher_works_without_installation(self):
        result = subprocess.run([sys.executable, "-B", str(ROOT / "harness.py"), "modules"], capture_output=True,
                                text=True, cwd=ROOT.parent, timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)


if __name__ == "__main__":
    unittest.main()
