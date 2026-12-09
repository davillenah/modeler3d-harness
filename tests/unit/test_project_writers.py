"""Iteration 1 (H-11, H-12, H-15): the writes of project data go through ``Project``, in each layout the harness supports."""
import json
import tempfile
import unittest
from pathlib import Path

from modeler3d.core.hidden import INTERNAL
from modeler3d.core.project import Project
from modeler3d.core.storage import read_json



class ProjectWriters:
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.directory = Path(folder.name).resolve()
        self.lay_out()

    def test_inputs_translation_and_document_are_written_where_they_are_read(self):
        Project.write_document(self.directory, {"id": "p"})
        Project.write_inputs(self.directory, "m", {"a": 1})
        Project.write_translation(self.directory, "en", "m", {"t": "x"})
        self.assertEqual({"id": "p"}, read_json(Project.document_file(self.directory)))
        self.assertEqual({"a": 1}, read_json(Project.inputs_file(self.directory, "m")))
        self.assertEqual({"t": "x"}, read_json(Project.translation_file(self.directory, "en", "m")))
        self.assertEqual([Project.translation_file(self.directory, "en", "m")], list(Project.translation_files(self.directory)))

    def test_the_pending_list_is_written_where_it_is_looked_for(self):
        Project.write_pending(self.directory, "- [ ] x\n")
        self.assertEqual("- [ ] x\n", Project.pending_file(self.directory).read_text(encoding="utf-8"))

    def test_decisions_are_appended_in_order_at_the_root_of_the_project(self):
        Project.record_decision(self.directory, {"n": 1})
        Project.record_decision(self.directory, {"n": 2})
        self.assertEqual([{"n": 1}, {"n": 2}], json.loads((self.directory / "decisions.json").read_text(encoding="utf-8")))


class HiddenLayout(ProjectWriters, unittest.TestCase):
    """A new project: the project file and the inputs in the hidden folder."""

    def lay_out(self):
        (self.directory / INTERNAL).mkdir()


class ViewLayout(ProjectWriters, unittest.TestCase):
    """A project laid out the old way: the project file in view."""

    def lay_out(self):
        (self.directory / "project.json").write_text("{}", encoding="utf-8")


if __name__ == "__main__":
    unittest.main()
