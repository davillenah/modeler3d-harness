"""The project file, the inputs and the checklist live in the hidden folder; an old project in view still works."""
import tempfile
import unittest
from pathlib import Path

from modeler3d.core import scaffold
from modeler3d.core.errors import ProjectError
from modeler3d.core.migration import migrate
from modeler3d.core.project import Project, home
from modeler3d.core.storage import read_json, write_json

RECORD = dict(id="p", discipline="d", modules=["m"], publish={})


def old_project(directory):
    write_json(Path(directory) / "project.json", RECORD)
    write_json(Path(directory) / "inputs" / "m.json", {"a": 1})
    (Path(directory) / "pending-data.md").write_text("- [ ] m.a\n", encoding="utf-8")


class HiddenLayoutTest(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.directory = Path(directory.name)

    def test_a_new_project_shows_nothing_but_the_hidden_folder(self):
        scaffold.create(self.directory / "new", "p", ["m"], {"m": {"a": None}})
        self.assertEqual([p.name for p in (self.directory / "new").iterdir()], [".modeler3d"])
        project = Project.load(self.directory / "new")
        self.assertEqual(project.inputs_path("m"), self.directory.resolve() / "new" / ".modeler3d" / "inputs" / "m.json")

    def test_a_project_laid_out_the_old_way_is_still_read(self):
        old_project(self.directory)
        project = Project.load(self.directory)
        self.assertEqual(project.inputs_path("m").parent.parent, self.directory.resolve())
        self.assertEqual(home(self.directory), self.directory)

    def test_migrating_moves_the_three_internal_items_and_loses_nothing(self):
        old_project(self.directory)
        self.assertEqual(migrate(self.directory), ["project.json", "inputs", "pending-data.md"])
        self.assertEqual([p.name for p in self.directory.iterdir()], [".modeler3d"])
        self.assertEqual(read_json(self.directory / ".modeler3d" / "inputs" / "m.json"), {"a": 1})
        self.assertEqual(Project.load(self.directory).id, "p")

    def test_a_half_migrated_project_is_not_overwritten(self):
        old_project(self.directory)
        write_json(self.directory / ".modeler3d" / "project.json", RECORD)
        with self.assertRaises(ProjectError):
            migrate(self.directory)
        self.assertTrue((self.directory / "inputs" / "m.json").is_file())

    def test_a_folder_without_a_project_file_has_nothing_to_migrate(self):
        with self.assertRaises(ProjectError):
            migrate(self.directory)


if __name__ == "__main__":
    unittest.main()
