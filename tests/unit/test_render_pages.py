import importlib.util
import tempfile
import unittest

from tests.support import ROOT

spec = importlib.util.spec_from_file_location("render", ROOT / "tools" / "render_pdf_pages.py")
render = importlib.util.module_from_spec(spec)
spec.loader.exec_module(render)


class RenderPagesTest(unittest.TestCase):
    def test_every_page_is_asked_for_once(self):
        asked = []
        with tempfile.TemporaryDirectory() as out:
            code = render.main(["a.pdf", out, "3", "7"], run=lambda c, check: asked.append(c), find=lambda n: n)
        self.assertEqual((code, [c[c.index("-f") + 1] for c in asked]), (0, ["3", "7"]))

    def test_a_missing_program_is_said(self):
        self.assertEqual(render.main(["a.pdf", "o", "1"], find=lambda n: None), 1)


if __name__ == "__main__":
    unittest.main()
