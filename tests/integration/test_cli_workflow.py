"""The documented commands of a project's life, typed as a user types them, in temporary copies of the example."""
import contextlib
import io
import os
import shutil
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from modeler3d import cli
from modeler3d.core.storage import read_json, write_json
from tests.support import ROOT

EXAMPLE = ROOT / "examples" / "photovoltaic"


def command(*arguments):
    out, err = io.StringIO(), io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main([str(a) for a in arguments])
    return code, out.getvalue(), err.getvalue()


class WorkflowTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.project = self.root / "p"
        shutil.copytree(EXAMPLE, self.project, ignore=shutil.ignore_patterns("simulations", ".modeler3d"))
        patch = mock.patch.dict(os.environ, {"MODELER3D_SIMULATIONS": str(self.root / "sims")})
        patch.start()
        self.addCleanup(patch.stop)

    def test_a_proposal_file_that_does_not_exist_is_an_error_not_a_trace(self):
        command("simulate", self.project, "--no-figures", "--no-tool", "--offline")
        code, _, err = command("council", self.project, "propose", self.root / "none.md")
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("error:"))

    def test_new_from_a_project_and_new_over_an_existing_one(self):
        target = self.root / "copy"
        self.assertEqual(command("new", target, "--from", self.project)[0], 0)
        code, _, err = command("new", self.project)
        self.assertEqual(code, 1)
        self.assertTrue(err.startswith("error:"))

    def test_schemas_are_written_where_asked_and_not_in_the_harness(self):
        target = self.root / "schemas"
        with mock.patch.object(cli, "INPUT_SCHEMAS", target):
            code, out, _ = command("schemas", self.project)
        self.assertEqual(code, 0)
        self.assertTrue(list(target.glob("*.schema.json")))

    def test_import_lists_an_envelope_once(self):
        envelope = self.root / "envelope.json"
        write_json(envelope, {"contract_version": "1.0"})
        first, second = command("import", self.project, envelope), command("import", self.project, envelope)
        self.assertEqual((first[0], second[0]), (0, 0))
        self.assertEqual((first[1].strip(), second[1].strip()), ("imported", "already imported"))




class ExportTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.project = shutil.copytree(EXAMPLE, self.root / "p", ignore=shutil.ignore_patterns("simulations", ".modeler3d"))

    def test_the_exchange_file_of_a_run_is_a_valid_envelope_set(self):
        command("run", self.project, "--no-figures", "--no-tool", "--offline")
        code, out, _ = command("validate", self.project / ".modeler3d" / "build" / "exchange.json")
        self.assertEqual(code, 0)
        self.assertIn("valid:", out)

    def test_export_before_a_run_asks_for_the_run(self):
        code, _, err = command("export", self.project, "--out", self.root / "o", "--no-tool")
        self.assertEqual(code, 1)
        self.assertIn("run the project first", err)

    def test_handoff_before_a_run_asks_for_the_run(self):
        code, _, err = command("handoff", self.project, "--profile", "photovoltaic")
        self.assertEqual(code, 1)
        self.assertIn("run the project first", err)

    def test_export_without_the_tool_writes_the_scripts_of_every_format(self):
        command("run", self.project, "--no-figures", "--no-tool", "--offline")
        code, out, _ = command("export", self.project, "--out", self.root / "o", "--no-tool")
        self.assertEqual(code, 0)
        self.assertIn("only the script was written", out)
        written = [Path(line.split("written:")[1].strip()) for line in out.splitlines() if line.startswith("written:")]
        self.assertTrue(written)
        for path in written:
            self.assertTrue(path.is_file() and path.stat().st_size > 0, path)

    def test_a_layer_exports_apart_and_writes_its_own_files(self):
        command("run", self.project, "--no-figures", "--no-tool", "--offline")
        code, out, _ = command("export", self.project, "--out", self.root / "o", "--no-tool", "--layer", "design")
        self.assertEqual(code, 0)
        self.assertIn("model-con-panel", out)


class MigrateTest(unittest.TestCase):
    def test_migrate_moves_a_project_laid_out_in_view_and_keeps_its_data(self):
        with tempfile.TemporaryDirectory() as temp:
            old = Path(temp) / "old"
            shutil.copytree(EXAMPLE, old, ignore=shutil.ignore_patterns("simulations", ".modeler3d"))
            before = {p.relative_to(old).as_posix(): p.read_bytes() for p in old.rglob("*") if p.is_file()
                      and p.relative_to(old).parts[0] in ("project.json", "inputs")}
            self.assertTrue(before)
            code, out, _ = command("migrate", old)
            self.assertEqual(code, 0)
            self.assertIn("moved into the hidden folder", out)
            for name, data in before.items():
                self.assertEqual((old / ".modeler3d" / name).read_bytes(), data, name)
            self.assertEqual(command("migrate", old)[0], 1)  # a second time there is nothing to move


class RevisionAndCouncilTest(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.project = shutil.copytree(EXAMPLE, self.root / "p", ignore=shutil.ignore_patterns("simulations", ".modeler3d"))
        patch = mock.patch.dict(os.environ, {"MODELER3D_SIMULATIONS": str(self.root / "sims")})
        patch.start()
        self.addCleanup(patch.stop)

    def simulate(self, *extra):
        return command("simulate", self.project, "--no-figures", *("--no-tool", "--offline",), *extra)

    def propose(self, text=None):
        nl = chr(10)
        text = text or ("Keep it." + nl + nl + "## Problem" + nl + "The data is invented." + nl + nl + "## New demands" + nl + "- state the real data" + nl)
        file = self.root / "proposal.md"
        file.write_text(text, encoding="utf-8")
        return command("council", self.project, "propose", file)

    def test_revising_a_simulation_keeps_its_number(self):
        self.assertIn("simulation 001", self.simulate()[1])
        code, out, _ = self.simulate("--revise", "1", "--reason", "new data")
        self.assertEqual(code, 0)
        self.assertIn("simulation 001", out)
        self.assertEqual([p.name for p in (self.root / "sims").iterdir() if p.name.startswith("sim-")], ["sim-001"])

    def test_a_reason_without_revise_is_refused(self):
        code, _, err = self.simulate("--reason", "why")
        self.assertEqual(code, 1)
        self.assertIn("--reason is only used with --revise", err)

    def test_council_needs_a_simulation_before_a_proposal(self):
        code, _, err = self.propose()
        self.assertEqual(code, 1)
        self.assertIn("simulate the project before the debate", err)

    def test_demands_are_in_force_only_once_accepted(self):
        self.simulate()
        self.assertEqual(self.propose()[0], 0)
        self.assertIn("demands in force: 0", command("council", self.project)[1])
        self.assertEqual(command("council", self.project, "decide", "accepted")[0], 0)
        self.assertIn("demands in force: 1", command("council", self.project)[1])

    def test_a_rejection_needs_its_reason_and_a_second_decision_is_refused(self):
        self.simulate()
        self.propose()
        code, _, err = command("council", self.project, "decide", "rejected")
        self.assertEqual((code, "needs its reason" in err), (1, True))
        self.assertEqual(command("council", self.project, "decide", "rejected", "--reason", "no")[0], 0)
        code, _, err = command("council", self.project, "decide", "accepted")
        self.assertEqual((code, "no proposal is waiting" in err), (1, True))

    def test_a_proposal_without_problem_or_empty_is_refused(self):
        self.simulate()
        for text, words in (("Keep it." + chr(10), "## Problem"), ("  ", "empty")):
            code, _, err = self.propose(text)
            self.assertEqual(code, 1)
            self.assertIn(words, err)


if __name__ == "__main__":
    unittest.main()
