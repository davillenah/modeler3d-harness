"""Ownership, step 1: whoever delivers an envelope or answers asks the harness to record them (it writes its own files)."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from modeler3d.cli import main
from modeler3d.core.errors import ProjectError
from modeler3d.core.project import PROJECT_FILE, add_import


class ImportTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        self.project = root / "es" / "discipline"
        self.project.mkdir(parents=True)
        (self.project / PROJECT_FILE).write_text(json.dumps({"id": "p", "keep": [1]}, indent=1), encoding="utf-8")
        self.envelope = root / "es" / "exchange" / "a-to-b" / "p.json"
        self.envelope.parent.mkdir(parents=True)
        self.envelope.write_text("{}", encoding="utf-8")

    def listed(self):
        return json.loads((self.project / PROJECT_FILE).read_text(encoding="utf-8"))

    def test_the_envelope_is_listed_once_and_the_rest_of_the_file_is_kept(self):
        self.assertTrue(add_import(self.project, self.envelope))
        self.assertFalse(add_import(self.project, self.envelope))
        self.assertEqual({"id": "p", "keep": [1], "imports": ["../exchange/a-to-b/p.json"]}, self.listed())

    def test_a_folder_without_a_project_file_is_refused(self):
        with self.assertRaises(ProjectError):
            add_import(self.project.parent, self.envelope)

    def test_the_command_line_does_the_same(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            main(["import", str(self.project), str(self.envelope)])
            main(["import", str(self.project), str(self.envelope)])
        self.assertEqual(["imported", "already imported"], out.getvalue().split("\n")[:2])
        self.assertEqual(["../exchange/a-to-b/p.json"], self.listed()["imports"])
