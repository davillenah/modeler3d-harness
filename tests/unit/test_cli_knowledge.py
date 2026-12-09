"""library, standards and knowledge import through the command line: refusals, rejections and what is written where."""
import contextlib
import io
import tempfile
import unittest
from pathlib import Path

from modeler3d import cli
from modeler3d.core.storage import read_json, write_json


def command(*arguments):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main([str(a) for a in arguments])
    return code, out.getvalue(), err.getvalue()


class LibraryTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name) / "lib"
        command("library", "--root", self.root)
        (self.root / "standards").mkdir(exist_ok=True)
        (self.root / "standards" / "a.txt").write_text("one" + chr(10) + "two" + chr(10), encoding="utf-8")

    def library(self, *arguments):
        return command("library", "--root", self.root, *arguments)

    def test_the_document_is_listed_as_new_then_studied_after_done(self):
        self.assertIn("[new] standards/a.txt", self.library()[1])
        code, out, _ = self.library("done", "standards/a.txt", "--by", "expert")
        self.assertEqual((code, out.strip()), (0, "studied: standards/a.txt (expert)"))
        listing = self.library()[1]
        self.assertIn("[studied] standards/a.txt expert", listing)
        self.assertIn("0 to study", listing)

    def test_a_document_that_changed_is_to_study_again(self):
        self.library("done", "standards/a.txt", "--by", "expert")
        (self.root / "standards" / "a.txt").write_text("changed" + chr(10), encoding="utf-8")
        self.assertIn("[changed]", self.library()[1])

    def test_done_asks_which_expert(self):
        code, _, err = self.library("done", "standards/a.txt", "--by", " ")
        self.assertEqual(code, 1)
        self.assertIn("which expert", err)

    def test_split_writes_blocks_in_the_hidden_folder_only(self):
        code, out, _ = self.library("split", "standards/a.txt", "--pages", "1")
        self.assertEqual(code, 0)
        self.assertIn("1 blocks", out)
        blocks = [Path(line) for line in out.splitlines() if line.endswith(".txt")]
        self.assertTrue(blocks and all(p.is_file() for p in blocks))
        self.assertTrue(all(any(part.startswith(".") for part in p.relative_to(self.root).parts) for p in blocks))

    def test_split_refuses_a_block_size_that_is_not_positive(self):
        for pages in ("0", "-3"):
            with self.subTest(pages=pages):
                code, _, err = self.library("split", "standards/a.txt", "--pages", pages)
                self.assertEqual(code, 1)
                self.assertIn("at least 1", err)

    def test_a_document_outside_the_library_is_an_error_not_a_trace(self):
        for action in (("done", "none.pdf", "--by", "e"), ("split", "none.pdf")):
            code, _, err = self.library(*action)
            self.assertEqual(code, 1)
            self.assertIn("no such document", err)


class StandardsTest(unittest.TestCase):
    def test_a_table_that_does_not_exist_is_an_error_not_a_trace(self):
        code, _, err = command("standards", "show", "no-standard", "no-table")
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("error:"))


class KnowledgeImportTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.file = self.root / "base.json"

    def imported(self, data):
        results = self.root / "results.json"
        write_json(results, data)
        return command("knowledge", "--file", self.file, "import", results)

    def result(self, question="a question nobody has asked before about wiring"):
        return dict(topic="t", question=question, finding="f", status="verified", sources=["s"])

    def test_a_repeated_question_is_rejected_and_the_base_keeps_one_entry(self):
        self.assertIn("added 1, rejected 0", self.imported([self.result()])[1])
        again = self.imported([self.result()])[1]
        self.assertIn("added 0, rejected 1", again)
        self.assertIn("already answered", again)
        self.assertEqual(len(read_json(self.file)["entries"]), 1)

    def test_a_batch_with_a_good_and_a_bad_result_adds_the_good_one(self):
        out = self.imported([self.result(), {"topic": "t"}])[1]
        self.assertIn("added 1, rejected 1", out)
        self.assertIn("missing field 'question'", out)

    def test_a_result_that_is_not_an_object_is_rejected_in_plain_words(self):
        out = self.imported([5, "text"])[1]
        self.assertIn("added 0, rejected 2", out)
        self.assertNotIn("subscriptable", out)
        self.assertNotIn("string indices", out)

    def test_results_that_are_not_a_list_are_an_error_not_a_trace(self):
        code, _, err = self.imported({"a": 1})
        self.assertEqual(code, 1)
        self.assertIn("give a list of results", err)

    def test_a_finding_without_a_source_is_an_error_and_writes_nothing(self):
        code, _, err = command("knowledge", "--file", self.file, "add", "--topic", "t", "--question", "q",
                               "--finding", "f", "--status", "verified")
        self.assertEqual(code, 1)
        self.assertIn("needs at least one source", err)
        self.assertFalse(self.file.exists())

    def test_a_base_that_is_not_json_is_an_error_not_a_trace(self):
        self.file.write_text("{broken", encoding="utf-8")
        code, _, err = command("knowledge", "--file", self.file, "list")
        self.assertEqual(code, 1)
        self.assertIn("invalid JSON", err)


if __name__ == "__main__":
    unittest.main()
