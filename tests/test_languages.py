"""Language defaults, independent UI selection and bilingual documentation."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
SKILL = ROOT / "skills/academic-ppt-agent"


class LanguageTests(unittest.TestCase):
    def run_cli(self, *args, lang=None):
        env = {**os.environ, "PYTHONUTF8": "1"}
        env.pop("PAPER_PPT_LANG", None)
        if lang:
            env["PAPER_PPT_LANG"] = lang
        return subprocess.check_output([sys.executable, "-B", ROOT / "ppt_agent.py", *args],
                                       env=env, encoding="utf-8")

    def test_default_english(self):
        self.assertIn("Create a talk project", self.run_cli("--help"))
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "first"
            self.assertIn("Created", self.run_cli("init", p))
            self.assertEqual(json.loads((p / "brief.json").read_text(encoding="utf-8"))["language"], "en")

    def test_ui_language_is_independent_of_content(self):
        self.assertIn("创建报告项目", self.run_cli("--help", lang="zh-CN"))
        with tempfile.TemporaryDirectory() as tmp:
            for lang, args, expected, feedback in [
                ("zh", [], "en", "已创建"),
                ("en", ["--language", "zh"], "zh", "Created"),
            ]:
                p = Path(tmp) / lang
                self.assertIn(feedback, self.run_cli("init", p, *args, lang=lang))
                brief = json.loads((p / "brief.json").read_text(encoding="utf-8"))
                self.assertEqual(brief["language"], expected)

    def test_docs_are_paired_and_relative_links_work(self):
        for base in [ROOT / "README", SKILL / "SKILL", SKILL / "references/build", SKILL / "references/oral"]:
            en, zh = base.with_suffix(".md"), base.with_suffix(".zh-CN.md")
            for local, other in [(en, zh), (zh, en)]:
                text = local.read_text(encoding="utf-8")
                self.assertIn(f"]({other.name})", text)
                for target in re.findall(r"\]\(([^)]+)\)", text):
                    if not target.startswith(("http://", "https://", "#")):
                        self.assertTrue((local.parent / target.split("#")[0]).is_file(), target)
