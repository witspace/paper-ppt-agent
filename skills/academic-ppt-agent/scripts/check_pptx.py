"""Read-only structural checks for academic PPTX files. Python 3.9+, no dependencies."""

import argparse
import json
import os
import posixpath
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path
from urllib.parse import unquote
from zipfile import BadZipFile, ZipFile


TEMPLATE = re.compile(r"单击(?:此处)?(?:添加|编辑)(?:标题|副标题|文本|母版)|"
                      r"点击(?:此处)?(?:添加|输入)(?:标题|副标题|正文)|"
                      r"click to (?:add|edit) (?:master )?(?:title|subtitle|text)|"
                      r"lorem ipsum|^\s*(?:TODO|TBD|待填[写充]?|在此输入标题)\s*$", re.I)
METRICS = ("text_boxes", "pictures", "charts", "tables", "notes")
PRESENTATION = "ppt/presentation.xml"


def tr(en, zh):
    return zh if re.match(r"^zh(?:$|[-_])", os.getenv("PAPER_PPT_LANG", "").strip(), re.I) else en


def xml(z, name):
    try:
        return ET.fromstring(z.read(name))
    except ET.ParseError as exc:
        raise ValueError(tr(f"Cannot parse XML in {name}: {exc}", f"{name} 的 XML 无法解析，{exc}")) from exc


def relationships(z, errors):
    """Index package relationships. Never open linked files or URLs."""
    names = set(z.namelist())
    result = {}
    for name in sorted(names):
        folder, filename = posixpath.split(name)
        if posixpath.basename(folder) != "_rels" or not filename.endswith(".rels"):
            continue
        source = posixpath.join(posixpath.dirname(folder), filename[:-5])
        base = posixpath.dirname(source)
        links = result[source] = {}
        for rel in xml(z, name):
            key, target = rel.get("Id"), rel.get("Target", "")
            if not key or key in links or not target:
                errors.append(tr(f"{name} has a missing or duplicate relationship ID or a missing target ({key!r}).",
                                 f"{name} 存在空白或重复的关系标识，或缺少目标 {key!r}"))
                continue
            if rel.get("TargetMode") == "External":
                links[key] = ("external", None)
                continue
            raw = target.split("#", 1)[0]
            path = posixpath.normpath(posixpath.join(base, raw)).lstrip("/") if raw else source
            if path not in names:
                path = unquote(path)
            if path not in names:
                errors.append(tr(f"Relationship {key} in {name} points to a missing file: {path}",
                                 f"{name} 的 {key} 指向缺失的文件 {path}"))
            links[key] = (rel.get("Type", "").rsplit("/", 1)[-1], path)
    return result


def related(rels, source, kind):
    return next((path for t, path in rels.get(source, {}).values() if t == kind), None)


def read_part(z, rels, path, errors):
    root = xml(z, path)
    for element in root.iter():
        for name, key in element.attrib.items():
            if "/relationships}" in name and key and key not in rels.get(path, {}):
                errors.append(tr(f"{path} refers to missing relationship {key}.", f"{path} 引用了不存在的关系 {key}"))
    return root


def shapes(root):
    return root.findall("./{*}cSld/{*}spTree/*") if root is not None else []


def placeholder(shape):
    return shape.find("./*/{*}nvPr/{*}ph")


def geometry(shape):
    xfrm = shape.find("./{*}spPr/{*}xfrm")
    if xfrm is None:
        xfrm = shape.find("./{*}xfrm")  # charts and tables
    if xfrm is None:
        return None
    if int(xfrm.get("rot", "0")) % 21600000:
        return ()  # The visual bounds of a rotated object differ from the stored box.
    off, ext = xfrm.find("{*}off"), xfrm.find("{*}ext")
    if off is None or ext is None:
        return ()
    return int(off.get("x")), int(off.get("y")), int(ext.get("cx")), int(ext.get("cy"))


def bounds(shape, layout, master):
    box = geometry(shape)
    ph = placeholder(shape)
    if box is not None or ph is None:
        return box
    # Slides inherit by placeholder index. Layouts inherit from the master's type.
    for parent in shapes(layout):
        candidate = placeholder(parent)
        if candidate is None or candidate.get("idx", "0") != ph.get("idx", "0"):
            continue
        box = geometry(parent)
        if box is not None:
            return box
        kind = candidate.get("type", "obj")
        kind = {"ctrTitle": "title", "obj": "body", "subTitle": "body"}.get(kind, kind)
        for item in shapes(master):
            field = placeholder(item)
            if field is not None and field.get("type", "obj") == kind:
                return geometry(item)
        break
    return None


def text_content(shape):
    return "".join(item.text or "" for item in shape.iterfind(".//{*}t")).strip()


def text_boxes(root):
    for shape in root.iterfind(".//{*}sp"):
        ph = placeholder(shape)
        if ph is None or ph.get("type") not in {"sldNum", "dt", "ftr", "hdr", "sldImg"}:
            text = text_content(shape)
            if text:
                yield text


def inspect_slide(z, rels, path, number, size, errors, warnings):
    def load(source, kind):
        target = related(rels, source, kind)
        if target and target in z.namelist():
            return read_part(z, rels, target, errors)
        return None

    def warn(message):
        warnings.append(tr(f"Slide {number}: {message}", f"第 {number} 页　{message}"))

    root = read_part(z, rels, path, errors)
    layout = load(path, "slideLayout")
    master = load(related(rels, path, "slideLayout"), "slideMaster")
    notes = load(path, "notesSlide")
    texts = list(text_boxes(root))
    tables = root.findall(".//{*}tbl")
    charts = root.findall(".//{*}chart")
    stats = dict(number=number, text_boxes=len(texts), pictures=len(root.findall(".//{*}pic")),
                 tables=len(tables), charts=len(charts),
                 notes=notes is not None and any(text_boxes(notes)))

    for text in texts + [text_content(cell) for table in tables for cell in table.iterfind(".//{*}tc")]:
        if TEMPLATE.search(text):
            warn(tr(f"Possible leftover template text: {text[:40]!r}", f"可能残留模板文字「{text[:40]}」"))
    if root.find(".//{*}gradFill") is not None:
        warn(tr("Check whether the gradient represents data or follows the requested template.",
                "存在渐变，请确认它是否表达数据或沿用指定模板"))
    if len(root.findall('.//{*}prstGeom[@prst="roundRect"]')) >= 3:
        warn(tr("Several rounded rectangles appear here. Consider using alignment and spacing instead.",
                "多处圆角矩形，请检查是否可以用对齐和留白替代卡片"))
    if not (texts or tables or charts):
        warn(tr("No editable text, tables, or charts found. Check whether this slide should contain only images.",
                "未发现可编辑的正文、表格或图表，请核实是否为纯图页"))

    if size is None:
        return stats
    width, height = size
    tolerance = 12700  # one PowerPoint point, in English Metric Units
    for shape in shapes(root):
        rect = bounds(shape, layout, master)
        if not rect:
            continue
        x, y, w, h = rect
        label = shape.find("./*/{*}cNvPr")
        name = label.get("name") if label is not None else shape.tag.split("}")[-1]
        if min(x, y, width - x - w, height - y - h) < -tolerance:
            warn(tr(f"{name!r} extends outside the slide. Check the intended crop.",
                    f"「{name}」边框越界，请核实是否为预期裁切"))
        if shape.tag.endswith("}pic") and not (charts or tables) and sum(map(len, texts)) < 12:
            area = max(0, min(x + w, width) - max(0, x)) * max(0, min(y + h, height) - max(0, y))
            if area >= width * height * 0.90 and shape.find(".//{*}svgBlip") is None:
                warn(tr("Possible full-slide bitmap. Check that the text and data are editable.",
                        "疑似整页位图，请检查文字与数据的可编辑性"))
    return stats


def audit(source):
    """Accept a filename or a seekable binary stream and return a JSON-ready dict."""
    errors, warnings, slides = [], [], []
    try:
        with ZipFile(source) as z:
            for required in ("[Content_Types].xml", "_rels/.rels", PRESENTATION):
                if required not in z.namelist():
                    raise ValueError(tr(f"Missing {required}", f"缺少 {required}"))
            xml(z, "[Content_Types].xml")
            rels = relationships(z, errors)
            presentation = read_part(z, rels, PRESENTATION, errors)
            page = presentation.find("{*}sldSz")
            size = None if page is None else (int(page.get("cx")), int(page.get("cy")))
            if size is None:
                warnings.append(tr("Slide dimensions are missing. Skipped bounds and full-slide bitmap checks.",
                                   "缺少幻灯片尺寸，已跳过越界和整页位图检查"))
            elif min(size) <= 0:
                raise ValueError(tr("Slide dimensions must be positive.", "幻灯片尺寸须为正数"))
            ids = presentation.findall("./{*}sldIdLst/{*}sldId")
            if not ids:
                errors.append(tr("The presentation contains no slides.", "演示文稿没有幻灯片"))
            for number, item in enumerate(ids, 1):
                rid = next((v for k, v in item.attrib.items() if k.endswith("}id")), None)
                kind, path = rels.get(PRESENTATION, {}).get(rid, (None, None))
                if kind != "slide" or path not in z.namelist():
                    errors.append(tr(f"Slide {number} has an invalid relationship {rid}.", f"第 {number} 页关系无效 {rid}"))
                    continue
                slides.append(inspect_slide(z, rels, path, number, size, errors, warnings))
    except (OSError, ValueError, TypeError, BadZipFile, RuntimeError, EOFError, LookupError) as exc:
        errors.append(tr(f"Could not read the complete PPTX: {exc}", f"无法完整读取 PPTX，{exc}"))
    summary = {key: sum(row[key] for row in slides) for key in METRICS}
    summary["slides"] = len(slides)
    return dict(summary=summary, slides=slides, errors=list(dict.fromkeys(errors)), warnings=warnings)


def main():
    parser = argparse.ArgumentParser(description=tr("Inspect PPTX structure, native objects, and layout without changing the file.",
                                                   "检查 PPTX 结构、原生对象和简约排版风险，不改动源文件。"))
    parser.add_argument("pptx", type=Path)
    parser.add_argument("--json", type=Path, metavar="PATH", help=tr("Save the report as JSON", "将检查结果保存为 JSON"))
    args = parser.parse_args()
    if args.json and (args.json.resolve() == args.pptx.resolve() or
                      (args.json.exists() and args.pptx.exists() and args.json.samefile(args.pptx))):
        parser.error(tr("Choose a report path different from the PPTX file.", "报告路径与 PPTX 相同，请另选路径"))
    result = audit(args.pptx)
    print(tr("Slides: {slides}, text boxes: {text_boxes}, pictures: {pictures}, charts: {charts}, "
             "tables: {tables}, slides with notes: {notes}",
             "{slides} 页，{text_boxes} 个文字框，{pictures} 张图片，{charts} 个图表，"
             "{tables} 个表格，{notes} 页含备注").format(**result["summary"]))
    for issue in result["errors"]:
        print(tr("Error: ", "错误　") + issue)
    for issue in result["warnings"]:
        print(tr("Warning: ", "提示　") + issue)
    if args.json:
        try:
            args.json.parent.mkdir(parents=True, exist_ok=True)
            args.json.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        except OSError as exc:
            print(tr(f"Could not write the report: {exc}", f"无法写入报告，{exc}"), file=sys.stderr)
            return 1
    return int(bool(result["errors"]))


if __name__ == "__main__":
    if sys.platform == "win32":
        for stream in (sys.stdout, sys.stderr):
            stream.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
