"""Assemble the GitHub Pages folder: landing page at the root, the demo under demo/."""
import shutil
import sys
from pathlib import Path

repo = Path(__file__).parents[1]
out = Path(sys.argv[1] if len(sys.argv) > 1 else repo / "_pages")
shutil.rmtree(out, ignore_errors=True)
shutil.copytree(repo / "site", out, ignore=shutil.ignore_patterns("build.py", "__pycache__"))
shutil.copytree(repo / "examples" / "bakery-demo" / "static", out / "demo", ignore=shutil.ignore_patterns("admin.*"))
(out / ".nojekyll").touch()
print(out)
