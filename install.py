"""Install this project's Codex agent and skill without replacing local changes."""
from pathlib import Path
import os
import shutil
import sys


def install(root, home):
    root, home = Path(root), Path(home)
    agent = Path("agents/paper_ppt.toml")
    skill = Path("skills/academic-ppt-agent")
    src = root / skill
    pairs = [(root / ".codex" / agent, home / agent)]
    pairs.extend((p, home / skill / p.relative_to(src)) for p in src.rglob("*")
                 if p.is_file() and not p.is_symlink() and p.suffix in {".py", ".mjs", ".md", ".yaml"})
    if not (src / "SKILL.md").is_file():
        raise FileNotFoundError(src / "SKILL.md")
    different = [str(b) for a,b in pairs if b.exists() and (not b.is_file() or a.read_bytes()!=b.read_bytes())]
    if different:
        zh = os.getenv("PAPER_PPT_LANG", "").lower().replace("_", "-").split("-")[0] == "zh"
        msg = ("已有不同版本，请先比较并备份本地修改。" if zh else
               "Existing files differ. Compare and back up local edits before installing.")
        raise FileExistsError(msg + "\n" + "\n".join(different))
    for a, b in pairs:
        if not b.exists():
            b.parent.mkdir(parents=True, exist_ok=True)
            with a.open("rb") as source, b.open("xb") as dest:
                shutil.copyfileobj(source, dest)
    print("Agent", home / agent)
    print("Skill", home / skill)


if __name__ == "__main__":
    if os.name == "nt":
        sys.stdout.reconfigure(encoding="utf-8")
    try:
        install(Path(__file__).resolve().parent, Path(os.getenv("CODEX_HOME") or Path.home() / ".codex"))
    except OSError as exc:
        sys.exit(str(exc))
