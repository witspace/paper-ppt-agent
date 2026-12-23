"""Exercise the CLI contract offline, without authoring a deck."""

from pathlib import Path
import runpy
import sys
import tempfile
import unittest
from unittest.mock import patch


SCRIPTS = Path(__file__).resolve().parents[1] / "skills/academic-ppt-agent/scripts"
launcher = runpy.run_path(str(SCRIPTS / "build.py"))


class LauncherTest(unittest.TestCase):
    def setUp(self):
        root = tempfile.TemporaryDirectory()
        self.addCleanup(root.cleanup)
        self.root = Path(root.name).resolve()
        self.plan = self.root / "组会 01.json"
        self.plan.write_text("{}", encoding="utf-8")
        self.paths = {"RUNTIME_NODE": "node"}

    def test_explicit_override(self):
        with patch.dict("os.environ", {"RUNTIME_NODE": str(self.plan)}):
            self.assertEqual(launcher["choose"]("RUNTIME_NODE", []), str(self.plan))
        with patch.dict("os.environ", {"RUNTIME_NODE": str(self.root / "missing")}):
            with self.assertRaisesRegex(ValueError, "RUNTIME_NODE"):
                launcher["choose"]("RUNTIME_NODE", [self.plan])

    @patch("subprocess.run")
    def test_existing_files_preserved(self, runner):
        with self.assertRaises(ValueError):
            launcher["build"](self.plan, self.root, self.paths)
        runner.assert_not_called()
        self.assertEqual(self.plan.read_text(encoding="utf-8"), "{}")

    @patch("builtins.print")
    @patch("subprocess.run")
    def test_syntax_render_and_check(self, runner, _):
        out = self.root / "版本 1"
        launcher["build"](self.plan, out, self.paths)
        self.assertTrue(out.is_dir())
        self.assertEqual([call.args[0] for call in runner.call_args_list], [
            ["node", "--check", SCRIPTS / "render.mjs"],
            ["node", SCRIPTS / "render.mjs", self.plan, out],
            [sys.executable, SCRIPTS / "check_pptx.py", out / "deck.pptx", "--json", out / "check.json"],
        ])
        for call in runner.call_args_list:
            self.assertEqual(call.kwargs["env"]["RUNTIME_NODE"], "node")
            self.assertTrue(call.kwargs["check"])
