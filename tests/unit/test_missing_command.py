"""`missing` lists every empty input of a project at once and writes nothing."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from modeler3d import cli
from modeler3d.core.project import Project
from modeler3d.core.storage import read_json, write_json


class MissingCommandTest(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.directory = Path(self.folder.name) / "p"
        write_json(self.directory / ".modeler3d" / "project.json", {"id": "p", "discipline": "3d-modeling", "modules": ["a", "b"]})
        write_json(self.directory / ".modeler3d" / "inputs" / "a.json", {"x": None, "y": {"z": ""}, "w": 1})
        write_json(self.directory / ".modeler3d" / "inputs" / "b.json", {"k": 2})

    def run_command(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            cli.main(["missing", str(self.directory)])
        return out.getvalue()

    def test_lists_each_empty_value_by_module_and_counts_them(self):
        text = self.run_command()
        self.assertIn("a: 2", text)
        self.assertIn("  a.x", text)
        self.assertIn("  a.y.z", text)
        self.assertNotIn("b:", text)
        self.assertIn("2 empty values", text)

    def test_writes_nothing(self):
        before = {p: p.read_bytes() for p in self.directory.rglob("*") if p.is_file()}
        self.run_command()
        self.assertEqual(before, {p: p.read_bytes() for p in self.directory.rglob("*") if p.is_file()})


if __name__ == "__main__":
    unittest.main()
