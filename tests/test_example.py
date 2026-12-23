"""Checks on the actual exported conference sample, independent of the renderer."""
import io
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import importlib.util


ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples/dinov2"
TALK = json.loads((EXAMPLE / "talk.json").read_text(encoding="utf-8"))["slides"]


class ExampleTests(unittest.TestCase):
    def setUp(self):
        self.deck = ZipFile(EXAMPLE / "DINOv2-Oral.pptx")
        self.addCleanup(self.deck.close)

    def test_notes_and_titles(self):
        root = ET.fromstring(self.deck.read("ppt/presentation.xml"))
        self.assertEqual(len(root.find("{*}sldIdLst")), len(TALK))
        for i, item in enumerate(TALK, 1):
            slide = ET.fromstring(self.deck.read(f"ppt/slides/slide{i}.xml"))
            self.assertIn(item["title"], [x.text for x in slide.findall(".//{*}t")])
            note = ET.fromstring(self.deck.read(f"ppt/notesSlides/notesSlide{i}.xml"))
            paras = ["".join(x.text or "" for x in p.findall(".//{*}t")) for p in note.findall(".//{*}p")]
            self.assertEqual([p for p in paras if p], ["Notes", *item["notes"], "Sources", *item["sources"]])

    def test_native_tables(self):
        tables = []
        for i, item in enumerate(TALK, 1):
            if item["kind"] != "table":
                continue
            slide = ET.fromstring(self.deck.read(f"ppt/slides/slide{i}.xml"))
            rows = [["".join(x.text or "" for x in c.findall(".//{*}t"))
                     for c in row.findall("{*}tc")] for row in slide.findall(".//{*}tbl/{*}tr")]
            self.assertEqual(rows, item["rows"])
            tables.append(rows)
        ablation, distillation, comparison = tables
        for rows, expected in [(ablation, 2.9), (comparison, 9.7)]:
            self.assertAlmostEqual(float(rows[2][2]) - float(rows[2][1]), expected)
        teacher, scratch, distilled = (float(row[2].rstrip("%")) for row in distillation[1:])
        self.assertAlmostEqual(teacher - distilled, 0.2)
        self.assertAlmostEqual(distilled - scratch, 1.8)

    def test_training_views_and_qualitative_comparison(self):
        for kind, count in [("views", 4), ("strip", 1)]:
            i, = [i for i, item in enumerate(TALK, 1) if item["kind"] == kind]
            slide = ET.fromstring(self.deck.read(f"ppt/slides/slide{i}.xml"))
            self.assertEqual(len(slide.findall(".//{*}pic")), count)
            self.assertEqual(len(slide.findall(".//{*}srcRect")), count)
            labels = TALK[i-1].get("headers") or TALK[i-1]["labels"]
            for label in labels:
                self.assertIn(label, [x.text for x in slide.findall(".//{*}t")])

    def test_outline_and_rehearsal_notes(self):
        driver = ROOT / "skills/academic-ppt-agent/scripts/project.py"
        meta = importlib.util.spec_from_file_location("driver", driver)
        project = importlib.util.module_from_spec(meta)
        meta.loader.exec_module(project)
        screen = (EXAMPLE / "screen.md").read_text(encoding="utf-8")
        self.assertEqual(screen, project.outline(TALK))
        notes = (EXAMPLE / "speaker-notes.md").read_text(encoding="utf-8")
        for item in TALK:
            for paragraph in item["notes"]:
                self.assertIn(paragraph, notes)
                self.assertNotIn(paragraph, screen)

    def test_chart_and_embedded_sheet(self):
        spec, = [item for item in TALK if item["kind"] == "chart"]
        chart, = [f for f in self.deck.namelist() if f.endswith("/chart1.xml")]
        source, = [f for f in self.deck.namelist() if f.endswith(".xlsx")]
        chart_xml = ET.fromstring(self.deck.read(chart))
        all_series = chart_xml.findall(".//{*}ser")
        self.assertEqual(len(all_series), len(spec["series"]))
        with ZipFile(io.BytesIO(self.deck.read(source))) as book:
            sheet = ET.fromstring(book.read("xl/worksheets/sheet1.xml"))
            strings = [s.text for s in ET.fromstring(book.read("xl/sharedStrings.xml")).findall(".//{*}t")]
            self.assertIn("Source: " + spec["sources"][0], [t.text for t in sheet.findall(".//{*}t")])
            for i, series in enumerate(all_series):
                cache = [float(x.text) for x in series.findall(".//{*}val//{*}pt/{*}v")]
                self.assertEqual(cache, spec["series"][i]["values"])
                rows = sheet.findall(".//{*}row")[1:1+len(cache)]
                self.assertEqual([float(row[2*i+1].find("{*}v").text) for row in rows], cache)
                self.assertEqual([strings[int(row[2*i].find("{*}v").text)] for row in rows], spec["categories"])
        diff = spec["series"][1]["values"][0] - spec["series"][0]["values"][0]
        self.assertAlmostEqual(diff*100, float(spec["delta"]))

    def test_install_twice_and_protect_edits(self):
        meta = importlib.util.spec_from_file_location("install", ROOT / "install.py")
        installer = importlib.util.module_from_spec(meta)
        meta.loader.exec_module(installer)
        with tempfile.TemporaryDirectory() as home:
            installer.install(ROOT, home)
            installer.install(ROOT, home)
            role = Path(home) / "agents/paper_ppt.toml"
            role.write_text("user changes")
            with self.assertRaises(FileExistsError):
                installer.install(ROOT, home)
            self.assertEqual(role.read_text(), "user changes")
            self.assertTrue((Path(home) / "skills/academic-ppt-agent/scripts/render.mjs").is_file())
