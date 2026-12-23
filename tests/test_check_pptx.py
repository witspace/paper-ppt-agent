import io
import os
import json
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from zipfile import ZipFile

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "skills" / "academic-ppt-agent" / "scripts"))
from check_pptx import audit, main


NS = ('xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" '
      'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" '
      'xmlns:c="http://schemas.openxmlformats.org/drawingml/2006/chart" '
      'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships"')


def links(*items):
    rows = "".join(
        f'<Relationship Id="{key}" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/{kind}" Target="{target}" {mode}/>'
        for key, kind, target, mode in items
    )
    return f'<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">{rows}</Relationships>'


def package(body="", relations=(), extra=None):
    # Only the XML parts read by the auditor. The slide number intentionally differs from its order.
    parts = {
        "[Content_Types].xml": '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types"/>',
        "_rels/.rels": links(("root", "officeDocument", "ppt/presentation.xml", "")),
        "ppt/presentation.xml": f'<p:presentation {NS}><p:sldIdLst><p:sldId id="256" r:id="s1"/></p:sldIdLst>'
                                '<p:sldSz cx="12192000" cy="6858000"/></p:presentation>',
        "ppt/_rels/presentation.xml.rels": links(("s1", "slide", "/ppt/slides/slide7.xml", "")),
        "ppt/slides/slide7.xml": f'<p:sld {NS}><p:cSld><p:spTree>{body}</p:spTree></p:cSld></p:sld>',
        "ppt/slides/_rels/slide7.xml.rels": links(*relations),
    }
    stream = io.BytesIO()
    with ZipFile(stream, "w") as z:
        for name, data in {**parts, **(extra or {})}.items():
            z.writestr(name, data)
    stream.seek(0)
    return stream


def shape(label="实验结果", x=None, style=""):
    geo = "" if x is None else (f'<a:xfrm><a:off x="{x}" y="20000"/>'
                                '<a:ext cx="1100000" cy="1000000"/></a:xfrm>')
    return ('<p:sp><p:nvSpPr><p:cNvPr id="2" name="标题"/><p:nvPr><p:ph type="title" idx="5"/>'
            f'</p:nvPr></p:nvSpPr><p:spPr>{geo}{style}</p:spPr>'
            f'<p:txBody><a:p><a:r><a:t>{label}</a:t></a:r></a:p></p:txBody></p:sp>')


@patch.dict(os.environ, {"PAPER_PPT_LANG": "en"})
class AuditTests(unittest.TestCase):
    def test_simple_cover_with_external_link(self):
        result = audit(package(shape(), [("url", "hyperlink", "https://example.org", 'TargetMode="External"')]))
        self.assertFalse(result["errors"] + result["warnings"])
        self.assertEqual(result["summary"]["text_boxes"], 1)
        self.assertEqual(result["summary"]["slides"], 1)

    def test_inherited_bounds_and_explicit_override(self):
        links_ = [("layout", "slideLayout", "../slideLayouts/layout1.xml", "")]
        extra = {"ppt/slideLayouts/layout1.xml": f'<p:sldLayout {NS}><p:cSld><p:spTree>'
                 f'{shape(x=12192000)}</p:spTree></p:cSld></p:sldLayout>'}
        inherited = audit(package(shape(), links_, extra))
        self.assertFalse(inherited["errors"])
        self.assertIn("outside the slide", str(inherited["warnings"]))
        self.assertFalse(audit(package(shape(x=0), links_, extra))["warnings"])

    def test_master_inheritance_and_rotation(self):
        rels = [("layout", "slideLayout", "../slideLayouts/layout1.xml", "")]
        extra = {"ppt/slideLayouts/layout1.xml": f'<p:sldLayout {NS}><p:cSld><p:spTree>'
                 f'{shape()}</p:spTree></p:cSld></p:sldLayout>',
                 "ppt/slideLayouts/_rels/layout1.xml.rels": links(("m", "slideMaster", "../slideMasters/m.xml", "")),
                 "ppt/slideMasters/m.xml": f'<p:sldMaster {NS}><p:cSld><p:spTree>'
                 f'{shape(x=12192000)}</p:spTree></p:cSld></p:sldMaster>'}
        self.assertIn("outside the slide", str(audit(package(shape(), rels, extra))["warnings"]))
        rotated = shape(x=12192000).replace("<a:xfrm>", '<a:xfrm rot="5400000">')
        self.assertFalse(audit(package(rotated, rels, extra))["warnings"])

    def test_broken_target_and_unknown_id(self):
        missing = audit(package(shape(), [("img", "image", "../media/missing.png", "")]))
        self.assertIn("missing.png", str(missing["errors"]))
        self.assertIn("unknown", str(audit(package('<p:pic><a:blip r:embed="unknown"/></p:pic>'))["errors"]))

    def test_slide_bitmap_and_encoded_path(self):
        image = ('<p:pic><p:blipFill><a:blip r:embed="img"/></p:blipFill><p:spPr>'
                 '<a:xfrm><a:off x="0" y="0"/><a:ext cx="12192000" cy="6858000"/></a:xfrm>'
                 '</p:spPr></p:pic>')
        result = audit(package(image, [("img", "image", "../media/test%20img.png", "")],
                               {"ppt/media/test img.png": b"sample"}))
        self.assertFalse(result["errors"])
        self.assertIn("full-slide bitmap", str(result["warnings"]))
        self.assertEqual(result["summary"]["pictures"], 1)
        self.assertEqual(result["summary"]["text_boxes"], 0)

    def test_notes_and_evidence(self):
        body = shape() + '<p:graphicFrame><a:graphic><a:graphicData><a:tbl/></a:graphicData></a:graphic></p:graphicFrame>'
        body += '<p:graphicFrame><a:graphic><a:graphicData><c:chart r:id="fig"/></a:graphicData></a:graphic></p:graphicFrame>'
        rels = [("note", "notesSlide", "../notesSlides/note.xml", ""),
                ("fig", "chart", "../charts/chart1.xml", "")]
        extra = {"ppt/notesSlides/note.xml": f'<p:notes {NS}><p:cSld><p:spTree>'
                 f'{shape("说明").replace("title", "body")}</p:spTree></p:cSld></p:notes>',
                 "ppt/charts/chart1.xml": f'<c:chartSpace {NS}/>'}
        result = audit(package(body, rels, extra))
        self.assertFalse(result["errors"])
        for metric in ("tables", "charts", "notes", "text_boxes"):
            self.assertEqual(result["summary"][metric], 1)
        extra["ppt/notesSlides/note.xml"] = extra["ppt/notesSlides/note.xml"].replace("body", "sldNum")
        self.assertEqual(audit(package(body, rels, extra))["summary"]["notes"], 0)

    def test_chinese_warnings(self):
        with patch.dict(os.environ, {"PAPER_PPT_LANG": "zh-CN"}):
            result = audit(package(shape("单击此处添加标题", style="<a:gradFill/>")))
        self.assertIn("模板", str(result["warnings"]))
        self.assertIn("渐变", str(result["warnings"]))

    def test_warning_only(self):
        result = audit(package(shape("单击此处添加标题", style="<a:gradFill/>")))
        self.assertFalse(result["errors"])
        self.assertIn("template", str(result["warnings"]))
        self.assertIn("gradient", str(result["warnings"]))

    def test_corrupt_inputs(self):
        self.assertTrue(audit(io.BytesIO(b"bad data"))["errors"])
        self.assertTrue(audit(package(extra={"ppt/slides/slide7.xml": "<broken>"}))["errors"])
        self.assertTrue(audit(package(extra={"ppt/presentation.xml": f'<p:presentation {NS}/>'}))["errors"])

    @patch("sys.stdout", new_callable=io.StringIO)
    @patch("sys.stderr", new_callable=io.StringIO)
    @patch.object(Path, "write_text")
    def test_cli_report_and_source_guard(self, write, err, out):
        with patch("sys.argv", ["check", "sample.pptx", "--json", "sample.pptx"]):
            with self.assertRaises(SystemExit):
                main()
        write.assert_not_called()
        with patch("sys.argv", ["check", "sample.pptx", "--json", "report.json"]), \
             patch("check_pptx.ZipFile", return_value=ZipFile(package(shape("Lorem ipsum")))):
            self.assertEqual(main(), 0)
            report = json.loads(write.call_args.args[0])
            self.assertEqual(report["summary"]["slides"], 1)
            self.assertEqual(len(report["warnings"]), 1)


if __name__ == "__main__":
    unittest.main()
