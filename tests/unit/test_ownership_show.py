"""Ownership, step 2: the harness says what it knows about a project, read-only, through ``show``."""
import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from modeler3d.cli import main
from modeler3d.core.errors import ProjectError
from modeler3d.core.hidden import INTERNAL
from modeler3d.core.show import read


class ShowTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.project = Path(self.tmp.name)
        self.home = self.project / ".modeler3d"
        self.home.mkdir(parents=True, exist_ok=True)

    def say(self, *arguments):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            code = main(["show", str(self.project), *arguments])
        return code, out.getvalue()

    def test_the_project_is_identified_and_a_missing_one_is_refused(self):
        with self.assertRaises(ProjectError):
            read("project", self.project)
        (self.home / "project.json").write_text(json.dumps({"id": "p", "discipline": "d", "modules": []}), encoding="utf-8")
        self.assertEqual({"id": "p", "discipline": "d"}, read("project", self.project))
        code, text = self.say("project")
        self.assertEqual((0, {"id": "p", "discipline": "d"}), (code, json.loads(text)))

    def test_a_project_without_file_fails_on_the_command_line(self):
        code, text = self.say("project")
        self.assertEqual(1, code)
        self.assertIn("is not a project", text)

    def test_requests_are_the_distinct_ones_of_the_last_run(self):
        self.assertIsNone(read("requests", self.project))
        build = self.project / INTERNAL / "build"
        build.mkdir(parents=True)
        request = {"name": "fire.access_width", "from_discipline": "fire", "reason": "x"}
        (build / "exchange.json").write_text(json.dumps({"discipline": "d", "modules": [{"requests": [request]}, {"requests": [request]}, {}]}), encoding="utf-8")
        self.assertEqual({"discipline": "d", "requests": [request]}, read("requests", self.project))
        code, text = self.say("requests")
        self.assertEqual((0, {"discipline": "d", "requests": [request]}), (code, json.loads(text)))

    def test_nothing_recorded_is_null_and_no_answers_are_an_empty_object(self):
        self.assertIsNone(read("questions", self.project))
        self.assertEqual({}, read("answers", self.project))
        self.assertEqual("null", self.say("questions")[1].strip())
