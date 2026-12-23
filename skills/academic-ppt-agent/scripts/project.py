"""Local project and version management for Academic PPT Agent (Python 3.10+)."""
import argparse
from decimal import Decimal, ROUND_HALF_UP, localcontext
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys


SCRIPTS = Path(__file__).resolve().parent
DEMO = SCRIPTS.parents[2] / "examples/dinov2" if SCRIPTS.parents[1].name == "skills" and (SCRIPTS.parents[2] / "ppt_agent.py").is_file() else None
ASSETS = set(".png .jpg .jpeg .svg .pdf .eps .tif .tiff .webp .gif .bmp .emf .csv .tsv .xlsx".split())
WPM = 130


def run(script, *args):
    subprocess.run([sys.executable, SCRIPTS / script, *args], check=True,
                   env={**os.environ, "PYTHONUTF8": "1"})


def write(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def inventory(project, slides=()):
    files = {p for d in ("source", "figures") for p in (project / d).glob("*")
             if p.is_file() and not p.is_symlink() and not p.name.startswith(".")}
    for slide in slides:
        for src in ([slide["image"]] if "image" in slide else slide.get("images", [])):
            image = (project / src).resolve()
            if not image.is_relative_to(project) or not image.is_file():
                raise ValueError(f"请把引用的图片放在项目目录中并核对路径 {src}")
            files.add(image)
    return {p.relative_to(project).as_posix(): sha256(p) for p in sorted(files)}


def init(project, paper=None, assets=None, minutes=5, language="en"):
    if not math.isfinite(minutes) or minutes <= 0 or not language.strip():
        raise ValueError("报告时长须为正数，请填写报告语言。")
    if paper and not paper.is_file():
        raise ValueError(f"找不到论文 {paper}")
    if assets and not assets.is_dir():
        raise ValueError(f"找不到素材目录 {assets}")
    project.mkdir(parents=True, exist_ok=False)
    (project / "source").mkdir()
    (project / "figures").mkdir()
    if paper:
        shutil.copyfile(paper, project / "source" / paper.name)
    if assets:
        for p in assets.iterdir():
            if (p.is_file() and not p.is_symlink() and not p.name.startswith(".")
                    and p.suffix.lower() in ASSETS):
                shutil.copyfile(p, project / "figures" / p.name)
    write(project / "brief.json", {"scene": "oral", "minutes": minutes,
                                  "language": language, "files": inventory(project)})


def read_slides(plan):
    if not plan.is_file():
        raise ValueError(f"请先让 Codex 按 brief.json 和论文编写 {plan}")
    snapshot = plan.read_bytes()
    slides = json.loads(snapshot)["slides"]
    if not isinstance(slides, list) or not slides or not all(isinstance(s, dict) for s in slides):
        raise ValueError("talk.json 需要非空的 slides 数组。")
    return snapshot, slides


def markdown_table(rows):
    lines = []
    for row in rows:
        cells = [str(v).replace("|", r"\|").replace("\n", "<br>") for v in row]
        lines.append("| " + " | ".join(cells) + " |")
    lines.insert(1, "|" + " --- |" * len(rows[0]))
    return "\n".join(lines)


def chart_label(value, fmt):
    match = re.fullmatch(r"0(?:\.(0+))?(%?)", fmt)
    if not match:
        return str(value)
    suffix = match[2]
    digits = len(match[1] or "")
    with localcontext() as context:
        context.rounding = ROUND_HALF_UP
        return format(Decimal(str(value)), f".{digits}{suffix or 'f'}")


def outline(slides):
    """Only audience-facing content from the plan, without opening any assets."""
    blocks = []
    for i, s in enumerate(slides, 1):
        title = " ".join(s.get("title", "").splitlines())
        blocks.append(f"## {i}. {title}".rstrip())
        for key in ("subtitle", "byline", "lead", "delta", "meaning"):
            if s.get(key):
                blocks.append(s[key].replace("\n", "  \n"))
        if s.get("labels"):
            blocks.append("  \n".join(s["labels"]))
        if s.get("rows"):
            blocks.append(markdown_table(s["rows"]))
        if s.get("series"):
            series = s["series"]
            values = zip(s["categories"], *(a["values"] for a in series), strict=True)
            rows = [["", *(a["name"] for a in series)]]
            for category, *points in values:
                rows.append([category, *(chart_label(v, s.get("format") or "0.0") for v in points)])
            blocks.append(markdown_table(rows))
        if s.get("kind") == "views":
            blocks.append(" / ".join(s["headers"]))
            blocks.extend(f"**{a}**  \n{b}" for a, b in s["pairs"])
        elif s.get("headers"):
            blocks.append(markdown_table([s["headers"], *s.get("pairs", [])]))
        else:
            blocks.extend(f"**{a}**  \n{b}" for a, b in s.get("pairs", []))
        for key in ("body", "caption", "aside", "credit"):
            if s.get(key):
                blocks.append(s[key].replace("\n", "  \n"))
    return "\n\n".join(blocks) + "\n"


def build(project):
    plan = project / "talk.json"
    snapshot, slides = read_slides(plan)
    brief = read(project / "brief.json")
    screen = outline(slides)
    files = inventory(project, slides)
    words = sum(len(re.findall(r"[A-Za-z0-9]+(?:['’-][A-Za-z0-9]+)*", note))
                for slide in slides for note in slide.get("notes", []))
    versions = project / "versions"
    versions.mkdir(exist_ok=True)
    prior = sorted((d for d in versions.iterdir() if re.fullmatch(r"v\d+", d.name)),
                   key=lambda d: int(d.name[1:]))
    latest = next((d / "manifest.json" for d in reversed(prior) if (d / "manifest.json").is_file()), None)
    previous = read(latest)["files"] if latest else brief["files"]
    changed = sorted(k for k in files.keys() | previous.keys() if files.get(k) != previous.get(k))
    if changed:
        print("请复核新增、删除或内容变更的文件", "，".join(changed), flush=True)
    n = int(prior[-1].name[1:]) + 1 if prior else 1
    out = versions / f"v{n:03d}"
    out.mkdir()
    run("build.py", plan, out)
    (out / "talk.json").write_bytes(snapshot)
    if plan.read_bytes() != snapshot or inventory(project, slides) != files:
        raise ValueError("生成期间稿件或素材发生变化，请核对后重新构建。")
    (out / "screen.md").write_text(screen, encoding="utf-8")
    estimate = round(words / WPM, 2)
    write(out / "manifest.json", {
        "files": files, "changed_files": changed, "talk_sha256": sha256(out / "talk.json"),
        "deck_sha256": sha256(out / "deck.pptx"), "target_minutes": brief["minutes"],
        "language": brief["language"], "english_words": words, "words_per_minute": WPM,
        "estimated_english_minutes": estimate,
    })
    print(f"英文备注约 {words} 词，按每分钟 {WPM} 词估计 {estimate:g} 分钟。"
          "不计来源、中文和停顿，实际时长以排练为准。")


def main(argv=None):
    parser = argparse.ArgumentParser(description="管理学术口头报告项目和 PPT 版本")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("doctor", help="检查本机 Codex 运行时")
    commands.add_parser("check", help="检查已有 PPTX").add_argument("file", type=Path)
    commands.add_parser("outline", help="按页预审屏幕文字与数据").add_argument("project", type=Path)
    commands.add_parser("build", help="生成新版本").add_argument("project", type=Path)
    if DEMO:
        commands.add_parser("demo", help="创建并生成样例项目").add_argument("project", type=Path)
    sub = commands.add_parser("init", help="创建报告项目")
    sub.add_argument("project", type=Path)
    sub.add_argument("--paper", type=Path)
    sub.add_argument("--assets", type=Path)
    sub.add_argument("--minutes", type=float, default=5)
    sub.add_argument("--language", default="en")
    args = parser.parse_args(argv)
    if args.command == "doctor":
        return run("build.py", "--doctor")
    if args.command == "check":
        return run("check_pptx.py", args.file.resolve())
    project = args.project.resolve()
    if args.command == "outline":
        _, slides = read_slides(project / "talk.json")
        print(outline(slides), end="")
        return
    if args.command == "init":
        init(project, args.paper, args.assets, args.minutes, args.language)
        print(f"已创建 {project}。请让 Codex 用 $academic-ppt-agent 阅读 brief.json 和原件，编写 talk.json。")
        return
    if args.command == "demo" and DEMO:
        init(project, assets=DEMO / "figures", minutes=read(DEMO / "talk.json").get("minutes", 5))
        shutil.copyfile(DEMO / "talk.json", project / "talk.json")
    build(project)


if __name__ == "__main__":
    if os.name == "nt" and not os.environ.get("PYTHONIOENCODING"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, KeyError, TypeError, ValueError, subprocess.CalledProcessError) as error:
        sys.exit(f"运行失败，{error}")
