"""DeepSeek's Blender Python runs on this PC only with explicit authorization."""
from contextlib import redirect_stderr
import io
from pathlib import Path
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"generation"))
import make_film


class GeneratedSourceTests(unittest.TestCase):
    def test_a_submitted_script_is_not_built_without_authorization(self):
        with TemporaryDirectory() as work:
            script = Path(work)/"script.txt"
            script.write_text("A Jeep crosses a ford.", encoding="utf8")
            refusal = io.StringIO()
            with patch.object(sys, "argv", ["make_film.py", str(script), "--submit", "--uncapped"]), \
                    patch("direct_guide.from_text") as submit, redirect_stderr(refusal), \
                    self.assertRaises(SystemExit):
                make_film.main()
            submit.assert_not_called()
            self.assertIn("--run-generated", refusal.getvalue())

    def test_stopping_at_the_source_needs_no_authorization(self):
        with TemporaryDirectory() as work:
            script = Path(work)/"script.txt"
            script.write_text("A Jeep crosses a ford.", encoding="utf8")
            with patch.object(sys, "argv", ["make_film.py", str(script), "--submit", "--uncapped",
                                            "--through", "plan"]), \
                    patch("direct_guide.from_text", return_value=None) as submit:
                make_film.main()
            submit.assert_called_once()


if __name__ == "__main__":
    unittest.main()
