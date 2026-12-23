"""Repository entry point for Paper PPT Agent."""
from pathlib import Path
import runpy

if __name__ == "__main__":
    runpy.run_path(str(Path(__file__).resolve().parent / "skills/academic-ppt-agent/scripts/project.py"),
                   run_name="__main__")
