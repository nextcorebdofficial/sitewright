"""Assemble the GitHub Pages folder: landing page at the root, one folder per demo."""
import html
import json
import re
import shutil
import sys
from pathlib import Path

repo = Path(__file__).parents[1]
BASE = "https://nextcorebdofficial.github.io/sitewright/"
out = Path(sys.argv[1] if len(sys.argv) > 1 else repo / "_pages")
shutil.rmtree(out, ignore_errors=True)
shutil.copytree(repo / "site", out, ignore=shutil.ignore_patterns("build.py", "__pycache__"))
for folder, address in (("bakery-demo", "demo"), ("shop-demo", "shop"), ("clinic-demo", "clinic")):
    shutil.copytree(repo / "examples" / folder / "static", out / address, ignore=shutil.ignore_patterns("admin.*"))
    # The demos do not know where they will be hosted, so the address-dependent head tags are added here.
    for file, tail in (("privacy.html", "privacy.html"), ("index.html", "")):
        page = out / address / file
        text = page.read_text(encoding="utf-8")
        name = html.unescape(re.search(r"<title>(.*?)</title>", text, re.S).group(1)).split(":")[0].strip()
        data = {"@context": "https://schema.org", "@type": "WebPage" if tail else "WebSite", "name": name, "url": f"{BASE}{address}/{tail}",
                "publisher": {"@type": "Organization", "name": "NextCore BD", "url": "https://nextcorebd.com"}}
        tags = '  <meta name="static-demo" content="1">\n' + f'  <link rel="canonical" href="{BASE}{address}/{tail}">\n  <script type="application/ld+json">{json.dumps(data)}</script>\n'
        page.write_text(text.replace("</head>", tags + "</head>", 1), encoding="utf-8", newline="\n")
(out / ".nojekyll").touch()
print(out)
