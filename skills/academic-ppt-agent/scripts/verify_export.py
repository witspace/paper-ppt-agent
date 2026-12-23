"""Check notes against the plan. Label embedded chart worksheets outside the plot."""
from io import BytesIO
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from xml.etree import ElementTree as ET
import json
import os
import posixpath
import re
import sys


def target(book, part, kind):
    base, name = posixpath.split(part)
    rels = ET.fromstring(book.read(posixpath.join(base, "_rels", name+".rels")))
    link, = [r.get("Target") for r in rels if r.get("Type").endswith("/"+kind)]
    return posixpath.normpath(posixpath.join(base, link)).lstrip("/")


def repack(book, changes):
    stream = BytesIO()
    with ZipFile(stream, "w", ZIP_DEFLATED) as dst:
        for name in book.namelist():
            dst.writestr(name, changes[name] if name in changes else book.read(name))
    return stream.getvalue()


def label_workbook(data, spec, font):
    ns = "http://schemas.openxmlformats.org/spreadsheetml/2006/main"
    ET.register_namespace("x", ns)
    def tag(name):
        return "{"+ns+"}"+name

    with ZipFile(BytesIO(data)) as book:
        table, styles = "xl/worksheets/sheet1.xml", "xl/styles.xml"
        root = ET.fromstring(book.read(table))
        sheet = root.find(tag("sheetData"))
        cols = root.find(tag("cols"))
        if cols is None:
            cols = ET.Element(tag("cols"))
            root.insert(list(root).index(sheet), cols)
        if not len(cols):
            ET.SubElement(cols, tag("col"), min="1", max=str(2*len(spec["series"])),
                          width="26", customWidth="1")
        def cell(row, address, value, idx):
            node = ET.Element(tag("c"), r=address, t="inlineStr")
            ET.SubElement(ET.SubElement(node, tag("is")), tag("t")).text = value
            row.insert(idx, node)
        # The exporter writes category/value pairs in A:B, C:D, ... .
        for i, point in enumerate(sheet[1]):
            addr = point.get("r")[:-1]+"1"
            if point.get("t") == "s" and not any(c.get("r")==addr for c in sheet[0]):
                cell(sheet[0], addr, "Category", i)
        line = str(int(sheet[-1].get("r"))+2)
        cell(ET.SubElement(sheet, tag("row"), r=line), "A"+line, "Source: "+spec["sources"][0], 0)
        style = ET.fromstring(book.read(styles))
        for face in style.find(tag("fonts")):
            name = face.find(tag("name"))
            if name is None:
                name = ET.SubElement(face, tag("name"))
            name.set("val", font)
        return repack(book, {table: ET.tostring(root, encoding="utf-8"),
                             styles: ET.tostring(style, encoding="utf-8")})


def verify(path, plan, font):
    changes = {}
    with ZipFile(path) as book:
        for i, s in enumerate(plan["slides"], 1):
            slide = f"ppt/slides/slide{i}.xml"
            notes = ET.fromstring(book.read(target(book, slide, "notesSlide")))
            body, = [sp for sp in notes.findall(".//{*}sp") if sp.find('.//{*}ph[@type="body"]') is not None]
            expected = [("Notes", "heading")] + [(x, "bullet") for x in s["notes"]]
            if s.get("sources"):
                expected += [("", "blank"), ("", "blank"), ("Sources", "heading")]
                expected += [(x, "bullet") for x in s["sources"]]
            actual = []
            for para in body.findall("./{*}txBody/{*}p"):
                text = "".join(el.text or "" for el in para.findall(".//{*}t"))
                role = "bullet" if para.find(".//{*}buChar") is not None else (
                    "heading" if para.find('.//{*}rPr[@b="1"]') is not None else "blank")
                actual.append((text, role))
            if actual != expected:
                zh = re.match(r"^zh(?:$|[-_])", os.getenv("PAPER_PPT_LANG", "").strip(), re.I)
                raise ValueError(f"第 {i} 页导出备注或来源与原稿不符" if zh else
                                 f"Slide {i}: exported notes or sources differ from the plan.")
            if s["kind"] == "chart":
                chart = target(book, slide, "chart")
                data = target(book, chart, "package")
                changes[data] = label_workbook(book.read(data), s, font)
        if changes:
            updated = repack(book, changes)
    if changes:
        Path(path).write_bytes(updated)


if __name__ == "__main__":
    verify(sys.argv[1], json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig")), sys.argv[3])
