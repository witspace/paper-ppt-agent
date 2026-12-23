"""Build a local deck with the Codex runtime. Requires Python 3.10+."""

import argparse
import os
from pathlib import Path
import re
import subprocess
import sys


HERE = Path(__file__).resolve().parent
HELPERS = ("native_layout_slots.mjs", "artifact_tool_utils.mjs", "runtime_helpers.mjs",
           "inspect_presentation_package_integrity.py", "inspect_presentation_layout_geometry.py")


def tr(en, zh):
    return zh if re.match(r"^zh(?:$|[-_])", os.getenv("PAPER_PPT_LANG", "").strip(), re.I) else en


def choose(name, candidates, required=()):
    """An explicit but unusable override is an error, never a silent fallback."""
    if os.environ.get(name):
        candidates = [Path(os.environ[name]).expanduser()]
    for candidate in candidates:
        if (all((candidate / item).is_file() for item in required)
                if required else candidate.is_file()):
            return str(candidate.resolve())
    raise ValueError(tr(f"Cannot locate {name}. Check the Codex runtime or set this environment variable.",
                        f"未找到可用的 {name}。请检查 Codex 运行时，或设置该环境变量。"))


def runtime():
    base = Path.home() / ".cache/codex-runtimes/codex-primary-runtime"
    roots = [base]
    pointer = base / "selected-framework"
    if pointer.is_file():
        selected = Path(pointer.read_text(encoding="utf-8-sig").strip())
        if selected.is_absolute() and selected.is_dir():
            roots.insert(0, selected)
    deps = [root / "dependencies" for root in roots]
    home = Path(os.getenv("CODEX_HOME") or Path.home() / ".codex").expanduser()
    cache = home / "plugins/cache/openai-primary-runtime/presentations"
    releases = sorted(cache.glob("*/skills/presentations"), reverse=True,
                      key=lambda p: tuple(map(int, re.findall(r"\d+", p.parents[1].name))))
    releases += [r / "plugins/openai-primary-runtime/plugins/presentations/skills/presentations"
                 for r in roots]
    node = "node/bin/node.exe" if os.name == "nt" else "node/bin/node"
    python = "python/python.exe" if os.name == "nt" else "python/bin/python3"
    return {
        "RUNTIME_NODE": choose("RUNTIME_NODE", [d / node for d in deps]),
        "RUNTIME_PYTHON": choose("RUNTIME_PYTHON", [d / python for d in deps]),
        "RUNTIME_NODE_MODULES": choose("RUNTIME_NODE_MODULES", [d / "node/node_modules" for d in deps],
                                       ["@oai/artifact-tool/package.json"]),
        "PRESENTATIONS_SKILL_DIR": choose("PRESENTATIONS_SKILL_DIR", releases,
                                           ["container_tools/" + f for f in HELPERS]),
    }


def doctor(paths):
    for key, value in paths.items():
        print(f"{key} = {value}", flush=True)
    subprocess.run([paths["RUNTIME_PYTHON"], "--version"], check=True)
    probe = """
        import { createRequire } from 'node:module';
        import { pathToFileURL } from 'node:url';
        const req = createRequire(process.env.RUNTIME_NODE_MODULES + '/probe.cjs');
        const mod = await import(pathToFileURL(req.resolve('@oai/artifact-tool')).href);
        if (typeof req('sharp') !== 'function') process.exit(1);
        if (!mod.Presentation?.create || !mod.PresentationFile?.exportPptx) process.exit(1);
    """
    subprocess.run([paths["RUNTIME_NODE"], "--input-type=module", "-e", probe],
                   check=True, env={**os.environ, **paths})
    print(tr("The Codex runtime and presentation tools are available.", "Codex 运行时和演示文稿工具可用。"))


def build(plan, out, paths):
    plan, out = plan.resolve(), out.resolve()
    if not plan.is_file():
        raise ValueError(tr(f"Input file not found: {plan}", f"找不到输入文件 {plan}"))
    if out.exists() and (not out.is_dir() or any(out.iterdir())):
        raise ValueError(tr(f"Choose a new or empty output directory. Existing files are preserved at {out}.",
                            f"请使用全新或空的输出目录，保留已有文件 {out}"))
    env = {**os.environ, **paths, "PYTHONUTF8": "1"}
    node, script = paths["RUNTIME_NODE"], HERE / "render.mjs"
    subprocess.run([node, "--check", script], check=True, env=env)
    out.mkdir(parents=True, exist_ok=True)
    subprocess.run([node, script, plan, out], check=True, env=env)
    deck = out / "deck.pptx"
    subprocess.run([sys.executable, HERE / "check_pptx.py", deck, "--json", out / "check.json"],
                   check=True, env=env)
    print(tr(f"Created {deck}\nReview each slide in {out / 'previews'} to check data, legends, and layout.",
             f"已生成 {deck}\n请逐页查看 {out / 'previews'}，核对数据、图例与排版。"))


def main():
    parser = argparse.ArgumentParser(description=tr("Build a minimalist academic presentation with Codex.",
                                                     "用 Codex 生成简约学术 PPT"))
    parser.add_argument("--doctor", action="store_true", help=tr("Check the Codex runtime and presentation tools",
                                                               "检查 Codex 运行时和演示工具"))
    parser.add_argument("plan", type=Path, nargs="?")
    parser.add_argument("out", type=Path, nargs="?")
    args = parser.parse_args()
    if args.doctor and not args.plan:
        doctor(runtime())
    elif args.plan and args.out and not args.doctor:
        build(args.plan, args.out, runtime())
    else:
        parser.error(tr("Pass PLAN.json OUT_DIR or use --doctor alone.", "请传入 PLAN.json OUT_DIR，或单独使用 --doctor"))


if __name__ == "__main__":
    if os.name == "nt" and not os.environ.get("PYTHONIOENCODING"):
        sys.stdout.reconfigure(encoding="utf-8")
        sys.stderr.reconfigure(encoding="utf-8")
    try:
        main()
    except (OSError, ValueError, subprocess.CalledProcessError) as error:
        print(tr(f"Build failed: {error}", f"运行失败，{error}"), file=sys.stderr)
        sys.exit(1)
