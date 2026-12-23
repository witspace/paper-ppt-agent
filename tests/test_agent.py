"""Exercise project creation and revisions with a local stub for the renderer."""
import hashlib
import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


spec = importlib.util.spec_from_file_location("ppt_agent", Path(__file__).resolve().parents[1] / "skills/academic-ppt-agent/scripts/project.py")
agent = importlib.util.module_from_spec(spec)
spec.loader.exec_module(agent)


def fake_render(script, plan, out):
    assert script == "build.py" and plan.is_file() and not any(out.iterdir())
    (out / "deck.pptx").write_bytes(b"mock")


class ProjectTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()
        self.project = self.root / "报告 v1"
        self.assets = self.root / "figures"
        self.assets.mkdir()
        (self.assets / "A.png").write_bytes(b"one")
        self.plan = {"slides": [{"title": "First title", "image": "figures/A.png", "notes": ["A mock-up", "we’re ready"],
                                "sources": ["Exclude these words"]}]}
        quiet = patch("builtins.print")
        quiet.start()
        self.addCleanup(quiet.stop)

    def test_init_preserves_originals_and_is_nonrecursive(self):
        paper = self.root / "论文.pdf"
        paper.write_bytes(b"paper")
        (self.assets / ".env").write_bytes(b"skip")
        (self.assets / "nested").mkdir()
        (self.assets / "nested/B.png").write_bytes(b"skip")
        agent.main(["init", str(self.project), "--assets", str(self.assets),
                    "--paper", str(paper), "--minutes", "7.5", "--language", "zh"])
        brief = agent.read(self.project / "brief.json")
        self.assertEqual((brief["scene"], brief["minutes"], brief["language"]), ("oral", 7.5, "zh"))
        self.assertEqual(brief["files"], {"source/论文.pdf": hashlib.sha256(b"paper").hexdigest(),
                                          "figures/A.png": hashlib.sha256(b"one").hexdigest()})
        self.assertFalse((self.project / "talk.json").exists())
        with self.assertRaises(FileExistsError):
            agent.main(["init", str(self.project)])
        with self.assertRaisesRegex(ValueError, "talk.json"):
            agent.main(["build", str(self.project)])
        self.assertEqual(paper.read_bytes(), b"paper")

    @patch.object(agent, "run", side_effect=fake_render)
    def test_demo_version_diff_and_timing(self, runner):
        agent.write(self.root / "talk.json", self.plan)
        with patch.object(agent, "DEMO", self.root):
            agent.main(["demo", str(self.project)])
        v1 = self.project / "versions/v001"
        first = agent.read(v1 / "manifest.json")
        self.assertEqual(first["target_minutes"], 5)
        self.assertEqual(first["english_words"], 4)
        self.assertEqual(first["estimated_english_minutes"], 0.03)
        self.assertFalse(first["changed_files"])
        self.assertEqual(first["talk_sha256"], agent.sha256(self.root / "talk.json"))
        (self.project / "figures/A.png").write_bytes(b"two")
        self.plan["slides"][0]["notes"] = ["New text"]
        self.plan["slides"][0]["title"] = "Second title"
        agent.write(self.project / "talk.json", self.plan)
        agent.main(["build", str(self.project)])
        second = agent.read(self.project / "versions/v002/manifest.json")
        self.assertEqual(second["changed_files"], ["figures/A.png"])
        self.assertNotEqual(first["talk_sha256"], second["talk_sha256"])
        self.assertEqual((v1 / "talk.json").read_bytes(), (self.root / "talk.json").read_bytes())
        self.assertEqual((v1 / "screen.md").read_text(encoding="utf-8"), "## 1. First title\n")
        self.assertEqual((self.project / "versions/v002/screen.md").read_text(encoding="utf-8"),
                         "## 1. Second title\n")
        self.assertEqual((self.assets / "A.png").read_bytes(), b"one")
        self.assertEqual(runner.call_count, 2)

    @patch.object(agent, "run", side_effect=fake_render)
    def test_demo_target_minutes(self, runner):
        self.plan["minutes"] = 9.5
        agent.write(self.root / "talk.json", self.plan)
        with patch.object(agent, "DEMO", self.root):
            agent.main(["demo", str(self.project)])
        manifest = agent.read(self.project / "versions/v001/manifest.json")
        self.assertEqual(manifest["target_minutes"], 9.5)
        self.assertEqual(agent.read(self.project / "brief.json")["minutes"], 9.5)

    @patch.object(agent, "run")
    def test_outline_shows_screen_only_without_runtime_or_assets(self, runner):
        slides = [
            {"title": "演讲标题", "subtitle": "主题", "byline": "作者", "notes": ["private cue"],
             "image": "private.png", "alt": "private alt", "sources": ["private URL"]},
            {"title": "对照", "images": ["private-a.png", "private-b.png"], "labels": ["甲", "乙"],
             "caption": "图注", "credit": "图源", "aside": "观察"},
            {"title": "表格", "rows": [["A|B", "C"], ["A", "42"]], "align": ["private"]},
            {"title": "图表", "series": [{"name": "Baseline", "values": [0.8345, 0]},
                                      {"name": "Model", "values": [0.87, 1]}],
             "categories": ["Top-1", "Recall"], "format": "0.0%", "delta": "+3.5", "meaning": "pp"},
            {"title": "解释", "headers": ["列甲", "列乙"], "pairs": [["左", "右"]]},
            {"title": "结论", "lead": "42%", "body": "限制条件"},
            {"title": "比较", "pairs": [["实验组", "92%"], ["对照组", "82%"]], "body": "实验条件"},
        ]
        self.project.mkdir()
        agent.write(self.project / "talk.json", {"slides": slides, "font": "private font"})
        with patch("builtins.print") as output:
            agent.main(["outline", str(self.project)])
        text = output.call_args.args[0]
        for expected in ("## 1. 演讲标题", "主题", "作者", "甲  \n乙", "图注", "图源", "观察",
                         r"| A\|B | C |", "| A | 42 |", "Baseline", "Model", "| Top-1 | 83.5% | 87.0% |",
                         "| Recall | 0.0% | 100.0% |", "+3.5", "pp", "| 列甲 | 列乙 |",
                         "| 左 | 右 |", "## 6. 结论", "42%", "限制条件", "实验组", "92%", "对照组", "82%"):
            self.assertIn(expected, text)
        self.assertLess(text.index("对照组"), text.index("实验条件"))
        self.assertNotIn("private", text)
        self.assertFalse((self.project / "versions").exists())
        runner.assert_not_called()

    def test_invalid_minutes_and_external_asset(self):
        with self.assertRaises(ValueError):
            agent.main(["init", str(self.project), "--minutes", "nan"])
        agent.main(["init", str(self.project)])
        self.plan["slides"][0]["image"] = "../figures/A.png"
        agent.write(self.project / "talk.json", self.plan)
        with self.assertRaisesRegex(ValueError, "A.png"):
            agent.main(["build", str(self.project)])
        self.assertFalse((self.project / "versions").exists())

    @patch.object(agent, "run")
    def test_tool_dispatch(self, runner):
        agent.main(["doctor"])
        runner.assert_called_once_with("build.py", "--doctor")
        agent.main(["check", str(self.root / "foo.pptx")])
        runner.assert_called_with("check_pptx.py", self.root / "foo.pptx")
