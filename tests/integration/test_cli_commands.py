"""The commands as a user types them: run, status and handoff in a temporary copy of the example."""
import contextlib
import io
import shutil
import tempfile
import unittest

from modeler3d import cli
from tests.support import ROOT


def command(*arguments):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main([str(a) for a in arguments])
    return code, out.getvalue(), err.getvalue()


class CommandLineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temp = tempfile.TemporaryDirectory()
        cls.project = shutil.copytree(ROOT / "examples" / "photovoltaic", f"{cls.temp.name}/p",
                                      ignore=shutil.ignore_patterns("simulations"))

    @classmethod
    def tearDownClass(cls):
        cls.temp.cleanup()

    def run_project(self):
        return command("run", self.project, "--no-figures", "--no-tool", "--offline")

    def test_modules_lists_the_registry(self):
        code, out, _ = command("modules")
        self.assertEqual(code, 0)
        self.assertTrue(out.strip())

    def test_run_then_status_and_a_second_run_reuses_the_result(self):
        code, out, _ = self.run_project()
        self.assertEqual((code, "[ok]" in out), (0, True))
        code, out, _ = command("status", self.project)
        self.assertEqual((code, out.startswith("state:")), (0, True))
        self.assertIn("unchanged", self.run_project()[1])

    def test_an_unknown_handoff_profile_names_the_ones_there_are(self):
        self.run_project()
        code, _, err = command("handoff", self.project, "--profile", "no-such-profile")
        self.assertEqual(code, 1)
        self.assertIn("no-such-profile", err)
        self.assertIn("photovoltaic", err)

    def test_missing_lists_nothing_wrong_for_a_complete_project(self):
        code, out, _ = command("missing", self.project)
        self.assertEqual(code, 0)
        self.assertIn("empty values", out)

    def test_a_folder_that_is_no_project_is_an_error_not_a_trace(self):
        code, _, err = command("status", ROOT / "docs")
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("error:"))


if __name__ == "__main__":
    unittest.main()
