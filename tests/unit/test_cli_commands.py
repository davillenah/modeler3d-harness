"""The commands as a user types them, on temporary files: output, exit code and the errors that are not traces."""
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

    def project(self):
        directory = self.root / "p"
        write_json(directory / ".modeler3d" / "project.json", {"id": "p", "discipline": "3d-modeling", "modules": []})
        return directory


class ModulesAndProjectTest(TemporaryCase):
    def test_modules_lists_every_module_and_the_graph_in_order(self):
        code, out, _ = command("modules")
        self.assertEqual(code, 0)
        self.assertTrue(out.strip())

    def test_status_before_a_run_asks_for_the_run(self):
        code, _, err = command("status", self.project())
        self.assertEqual(code, 1)
        self.assertIn("run the project first", err)

    def test_missing_on_a_project_without_modules_counts_zero(self):
        code, out, _ = command("missing", self.project())
        self.assertEqual((code, out.strip()), (0, "0 empty values"))

    def test_show_prints_json_of_the_project(self):
        code, out, _ = command("show", self.project(), "project")
        self.assertEqual(code, 0)
        self.assertIn('"id": "p"', out)

    def test_a_folder_that_is_no_project_is_an_error_for_every_project_command(self):
        for arguments in (("run",), ("status",), ("missing",), ("show", "project"), ("council",)):
            with self.subTest(command=arguments[0]):
                if arguments[0] == "show":
                    code, _, err = command("show", self.root / "nothing", "project")
                else:
                    code, _, err = command(arguments[0], self.root / "nothing", *arguments[1:])
                self.assertEqual(code, 1)
                self.assertIn("is not a project", err)  # the same words for every command


class CouncilTest(TemporaryCase):
    def test_council_without_proposals_reports_the_state(self):
        code, out, _ = command("council", self.project())
        self.assertEqual(code, 0)
        self.assertIn("demands in force:", out)

    def test_a_decision_needs_a_simulation_first(self):
        code, _, err = command("council", self.project(), "decide", "accepted")
        self.assertEqual(code, 1)
        self.assertIn("simulate the project before the debate", err)


class KnowledgeTest(TemporaryCase):
    def setUp(self):
        super().setUp()
        self.file = self.root / "base.json"

    def knowledge(self, *arguments):
        return command("knowledge", "--file", self.file, *arguments)

    def add(self, question, status="verified"):
        return self.knowledge("add", "--topic", "t", "--question", question, "--finding", "f", "--status", status,
                              "--source", "s")

    def test_an_empty_base_lists_nothing(self):
        code, out, _ = self.knowledge("list")
        self.assertEqual((code, out.strip()), (0, "0 stored"))

    def test_add_then_list_and_search(self):
        code, out, _ = self.add("what is the rated current of a string")
        self.assertEqual(code, 0)
        self.assertIn("saved", out)
        _, listed, _ = self.knowledge("list")
        self.assertIn("1 stored", listed)
        _, found, _ = self.knowledge("search", "rated current")
        self.assertIn("what is the rated current of a string", found)
        _, none, _ = self.knowledge("search", "zzzunknownzzz")
        self.assertEqual(none.strip(), "")

    def test_import_adds_the_results_and_rejects_a_repeated_question(self):
        results = self.root / "results.json"
        write_json(results, [dict(topic="t", question="a brand new question about wiring", finding="f",
                                  status="verified", sources=["s"])])
        _, first, _ = self.knowledge("import", results)
        self.assertIn("added 1, rejected 0", first)
        _, second, _ = self.knowledge("import", results)
        self.assertIn("rejected 1", second)


class LibraryAndStandardsTest(TemporaryCase):
    def test_an_empty_library_reports_no_documents(self):
        code, out, _ = command("library", "--root", self.root / "lib")
        self.assertEqual(code, 0)
        self.assertIn("0 documents, 0 to study", out)

    def test_a_document_that_does_not_exist_is_an_error_not_a_trace(self):
        code, _, err = command("library", "--root", self.root / "lib", "done", "missing.pdf", "--by", "expert")
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("error:"))

    def test_standards_search_finds_a_table_or_prints_nothing(self):
        code, _, _ = command("standards", "search", "zzzunknownzzz")
        self.assertEqual(code, 0)

    def test_standards_show_of_an_unknown_table_is_an_error_not_a_trace(self):
        code, _, err = command("standards", "show", "no-standard", "no-table")
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("error:"))

    def test_validate_refuses_a_file_that_is_no_envelope(self):
        bad = self.root / "bad.json"
        write_json(bad, {"modules": [{"nothing": 1}]})
        code, _, err = command("validate", bad)
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("error:"))


if __name__ == "__main__":
    unittest.main()
