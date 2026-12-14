"""Assemble the GitHub Pages folder: landing page at the root, one folder per demo."""
import shutil
import sys
from pathlib import Path

repo = Path(__file__).parents[1]
out = Path(sys.argv[1] if len(sys.argv) > 1 else repo / "_pages")
shutil.rmtree(out, ignore_errors=True)
shutil.copytree(repo / "site", out, ignore=shutil.ignore_patterns("build.py", "__pycache__"))
for folder, address in (("bakery-demo", "demo"), ("shop-demo", "shop"), ("clinic-demo", "clinic")):
    shutil.copytree(repo / "examples" / folder / "static", out / address, ignore=shutil.ignore_patterns("admin.*"))
(out / ".nojekyll").touch()
print(out)
