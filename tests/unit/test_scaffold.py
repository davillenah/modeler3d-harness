import tempfile
import unittest
from pathlib import Path

from modeler3d.core import scaffold
from modeler3d.core.errors import ProjectError
from modeler3d.core.project import Project
from modeler3d.core.registry import Registry
from modeler3d.core.storage import read_json, write_json
from tests.support import ROOT


class ScaffoldTest(unittest.TestCase):
    def test_a_copy_keeps_wording_and_drops_every_design_value(self):
        with tempfile.TemporaryDirectory() as directory:
            source, target = Path(directory) / "source", Path(directory) / "blank"
            write_json(source / "project.json", dict(id="s", discipline="d", modules=["m"], publish={"m": {}}))
            write_json(source / "inputs" / "m.json", dict(client="Someone", sizes=[1, 2], items=[{"a": 1}, {"a": 2}],
                                                          output_text=dict(title="Title")))
            scaffold.from_project(target, source)
            self.assertEqual(read_json(target / ".modeler3d" / "inputs" / "m.json"),
                             dict(client=None, sizes=[], items=[{"a": None}], output_text=dict(title="Title")))
            self.assertEqual(read_json(target / ".modeler3d" / "project.json")["publish"], {})
            self.assertIn("m.client", (target / ".modeler3d" / "pending-data.md").read_text(encoding="utf-8"))
            with self.assertRaises(ProjectError):
                scaffold.from_project(target, source)



if __name__ == "__main__":
    unittest.main()
