"""The commands given files that do not exist, are folders, are empty, or are not what they should be: an error, never a trace."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from modeler3d import cli
from modeler3d.core.storage import write_json


def command(*arguments):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main([str(a) for a in arguments])
    return code, out.getvalue(), err.getvalue()


class TemporaryCase(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)

    def file(self, name, text):
        path = self.root / name
        path.write_text(text, encoding="utf-8")
        return path

    def assertCleanError(self, result, words=""):
        code, out, err = result
        self.assertEqual(code, 1, (out, err))
        self.assertTrue(err.startswith("error:"), err)
        self.assertNotIn("Traceback", err)
        self.assertNotIn("Error(", err)  # no repr of an internal exception
        self.assertIn(words, err)


class ValidateTest(TemporaryCase):
    def test_what_is_not_an_envelope_is_refused_in_plain_words(self):
        for name, text, words in (("list.json", "[1, 2]", "JSON object"), ("text.json", '"text"', "JSON object"),
                                  ("null.json", "null", "JSON object"), ("empty.json", "", "invalid JSON"),
                                  ("modules.json", '{"modules": 5}', "list of envelopes"),
                                  ("item.json", '{"modules": [5]}', "must be an object"),
                                  ("version.json", '{"contract_version": "9.9"}', "unsupported contract version"),
                                  ("field.json", '{"contract_version": "1.0"}', "missing field 'discipline'")):
            with self.subTest(file=name):
                self.assertCleanError(command("validate", self.file(name, text)), words)

    def test_a_missing_file_and_a_folder_are_errors(self):
        self.assertCleanError(command("validate", self.root / "none.json"), "file not found")
        self.assertCleanError(command("validate", self.root), "cannot read")


class UnwritableOrUnreadableTest(TemporaryCase):
    def test_a_project_file_that_is_a_folder_is_an_error(self):
        (self.root / "p" / ".modeler3d" / "project.json").mkdir(parents=True)
        (self.root / "p" / "project.json").mkdir(parents=True, exist_ok=True)
        self.assertCleanError(command("status", self.root / "p"))

    def test_a_project_cannot_be_created_under_a_file(self):
        blocker = self.file("blocker", "x")
        self.assertCleanError(command("new", blocker / "child"))

    def test_results_given_as_a_folder_are_an_error(self):
        self.assertCleanError(command("knowledge", "--file", self.root / "k.json", "import", self.root))


class DamagedProjectTest(TemporaryCase):
    def project(self, document):
        from modeler3d.core.registry import Registry
        registry = Registry.discover()
        module = next(m for m in registry.ids() if not registry.get(m).requires)
        directory = self.root / "p"
        write_json(directory / ".modeler3d" / "project.json", {**dict(id="p", discipline="d", modules=[module]), **document})
        return directory, module

    def test_a_project_file_with_the_wrong_kind_of_value_is_an_error_for_every_command(self):
        for document in ({"modules": None}, {"modules": "design-basis"}, {"modules": [5]}, {"publish": []}, {"system_type": 5}):
            directory, _ = self.project(document)
            for arguments in (("run", "--no-figures", "--offline"), ("status",), ("missing",), ("council",)):
                with self.subTest(document=document, command=arguments[0]):
                    self.assertCleanError(command(arguments[0], directory, *arguments[1:]))

    def test_a_project_file_that_is_not_an_object_is_an_error_in_show(self):
        directory, _ = self.project({})
        (directory / ".modeler3d" / "project.json").write_text("[1]", encoding="utf-8")
        self.assertCleanError(command("show", directory, "project"), "JSON object")

    def test_an_inputs_file_that_is_not_an_object_is_an_error_not_a_trace(self):
        directory, module = self.project({})
        for text in ("null", "[]", "5"):
            with self.subTest(text=text):
                (directory / ".modeler3d" / "inputs").mkdir(exist_ok=True)
                (directory / ".modeler3d" / "inputs" / f"{module}.json").write_text(text, encoding="utf-8")
                self.assertCleanError(command("run", directory, "--no-figures", "--offline"), "JSON object")


class FailedWriteTest(TemporaryCase):
    def test_a_write_that_fails_leaves_the_file_and_the_folder_as_they_were(self):
        import os
        import stat

        from modeler3d.core.storage import write_text
        target = self.file("kept.json", "{}")
        os.chmod(target, stat.S_IREAD)
        self.addCleanup(os.chmod, target, stat.S_IWRITE | stat.S_IREAD)
        before = sorted(p.name for p in self.root.iterdir())
        with self.assertRaises(OSError):
            write_text(target, "changed")
        self.assertEqual(target.read_text(encoding="utf-8"), "{}")
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), before)


if __name__ == "__main__":
    unittest.main()
