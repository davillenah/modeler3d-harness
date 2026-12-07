"""Shared fixtures: the harness holds no project, so tests build their own small ones."""
import json
import shutil
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def edit_json(path, change):
    """Apply ``change`` to the JSON document at ``path`` and write it back."""
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    change(data)
    Path(path).write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")


class TemporaryFolderCase(unittest.TestCase):
    """A test case with a private folder that is removed afterwards."""

    def setUp(self):
        self.folder = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.folder, ignore_errors=True)


GOLDEN = ROOT / "tests" / "golden" / "files"
