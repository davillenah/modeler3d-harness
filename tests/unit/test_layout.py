"""H-02: the layout of a project is decided in ``Project``; this fixes what each of the two layouts does.

``Characterization`` uses only what existed before H-02 and describes the behaviour that must not change. ``Facade`` tests the
methods that now carry the decision.
"""
import itertools
import tempfile
import unittest
from pathlib import Path

from modeler3d.core import migration, scaffold
from modeler3d.core.errors import ProjectError
from modeler3d.core.hidden import INTERNAL
from modeler3d.core.project import PROJECT_FILE, Project, home
from modeler3d.core.storage import write_json

COMBINATIONS = list(itertools.product((False, True), repeat=3))  # hidden folder, hidden project file, project file in view


def lay_out(directory, hidden_folder, hidden_file, view_file):
    if hidden_folder or hidden_file:
        (directory / INTERNAL).mkdir()
    if hidden_file:
        (directory / INTERNAL / PROJECT_FILE).write_text("{}", encoding="utf-8")
    if view_file:
        (directory / PROJECT_FILE).write_text("{}", encoding="utf-8")


def expected_home(directory, hidden_file, view_file):
    return directory if view_file and not hidden_file else directory / INTERNAL


class Base(unittest.TestCase):
    def fresh(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        return Path(folder.name).resolve()


class Characterization(Base):
    def test_home_in_every_combination_of_the_two_layouts(self):
        for hidden_folder, hidden_file, view_file in COMBINATIONS:
            with self.subTest(hidden_folder=hidden_folder, hidden_file=hidden_file, view_file=view_file):
                directory = self.fresh()
                lay_out(directory, hidden_folder, hidden_file, view_file)
                self.assertEqual(expected_home(directory, hidden_file, view_file), home(directory))
                self.assertEqual(home(directory) / PROJECT_FILE, Project.document_file(directory))
                self.assertEqual(home(directory) / "inputs" / "m.json", Project.inputs_file(directory, "m"))

    def test_migrate_in_every_combination_of_the_two_layouts(self):
        for hidden_folder, hidden_file, view_file in COMBINATIONS:
            with self.subTest(hidden_folder=hidden_folder, hidden_file=hidden_file, view_file=view_file):
                directory = self.fresh()
                lay_out(directory, hidden_folder, hidden_file, view_file)
                if view_file:
                    write_json(directory / "inputs" / "m.json", {})
                if not view_file:
                    with self.assertRaises(ProjectError) as raised:
                        migration.migrate(directory)
                    self.assertIn(f"no {PROJECT_FILE} in view; there is nothing to migrate", str(raised.exception))
                elif hidden_file:
                    with self.assertRaises(ProjectError) as raised:
                        migration.migrate(directory)
                    self.assertIn("already exists; the project is half migrated", str(raised.exception))
                else:
                    self.assertEqual([PROJECT_FILE, "inputs"], migration.migrate(directory))
                    self.assertEqual(directory / INTERNAL, home(directory))
                    self.assertFalse((directory / PROJECT_FILE).exists())

    def test_a_new_project_is_laid_out_in_the_hidden_folder(self):
        directory = self.fresh() / "new"
        scaffold.create(directory, "p", ["m"], {"m": {"a": 1}}, translations={("en", "m"): {"t": "x"}})
        files = sorted(p.relative_to(directory).as_posix() for p in directory.rglob("*") if p.is_file())
        self.assertEqual(sorted([f"{INTERNAL}/{PROJECT_FILE}", f"{INTERNAL}/inputs/m.json", f"{INTERNAL}/inputs/i18n/en/m.json",
                                 f"{INTERNAL}/{scaffold.PENDING_FILE}"]), files)

    def test_a_directory_that_is_not_empty_is_refused_and_left_alone(self):
        directory = self.fresh()
        (directory / "x.txt").write_text("x", encoding="utf-8")
        with self.assertRaises(ProjectError):
            scaffold.create(directory, "p", ["m"], {"m": {}})
        self.assertEqual(["x.txt"], sorted(p.name for p in directory.iterdir()))


class Facade(Base):
    def test_has_visible_document_is_true_exactly_when_the_project_file_is_in_view(self):
        for hidden_folder, hidden_file, view_file in COMBINATIONS:
            with self.subTest(hidden_folder=hidden_folder, hidden_file=hidden_file, view_file=view_file):
                directory = self.fresh()
                lay_out(directory, hidden_folder, hidden_file, view_file)
                self.assertEqual(view_file, Project.has_visible_document(directory))

    def test_new_home_creates_and_returns_the_hidden_folder(self):
        directory = self.fresh() / "new"
        self.assertEqual(directory / INTERNAL, Project.new_home(directory))
        self.assertTrue((directory / INTERNAL).is_dir())

    def test_translation_and_pending_files_follow_the_layout_in_every_combination(self):
        for hidden_folder, hidden_file, view_file in COMBINATIONS:
            with self.subTest(hidden_folder=hidden_folder, hidden_file=hidden_file, view_file=view_file):
                directory = self.fresh()
                lay_out(directory, hidden_folder, hidden_file, view_file)
                where = expected_home(directory, hidden_file, view_file)
                self.assertEqual(where / "inputs" / "i18n" / "en" / "m.json", Project.translation_file(directory, "en", "m"))
                self.assertEqual(where / "pending-data.md", Project.pending_file(directory))


if __name__ == "__main__":
    unittest.main()
