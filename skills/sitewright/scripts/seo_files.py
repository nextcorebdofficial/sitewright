#!/usr/bin/env python3
"""Write sitemap.xml, robots.txt and llms.txt for a built site. Standard library only.

  seo_files.py ./dist https://example.com

Pages marked noindex and 404 pages are left out. Existing files are kept unless --force.
"""
import argparse
import sys
from pathlib import Path
from urllib.parse import quote
from xml.sax.saxutils import escape

sys.path.insert(0, str(Path(__file__).parent))
from site_audit import parse  # noqa: E402


def collect(root, base):
    root, base = Path(root), base.rstrip("/") + "/"
    pages = []
    for path in sorted(root.rglob("*.html")):
        name = path.relative_to(root).as_posix()
        if "node_modules" in path.parts or path.name == "404.html":
            continue
        page = parse(path.read_text(encoding="utf-8", errors="replace"))
        if "noindex" in page.meta.get("robots", "").lower():
            continue
        if name == "index.html" or name.endswith("/index.html"):
            name = name[: -len("index.html")]
        pages.append((base + quote(name), page.title.strip(), page.meta.get("description", "").strip()))
    return pages


def build(root, base, force=False):
    pages = collect(root, base)
    if not pages:
        raise ValueError(f"no indexable .html files in {root}")
    base = base.rstrip("/") + "/"
    sitemap = "".join(f"  <url><loc>{escape(url)}</loc></url>\n" for url, _, _ in pages)
    home = next((p for p in pages if p[0] == base), pages[0])
    listing = "".join(f"- [{title or url}]({url}){': ' + text if text else ''}\n" for url, title, text in pages)
    files = {
        "sitemap.xml": '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
                       f"{sitemap}</urlset>\n",
        "robots.txt": f"User-agent: *\nAllow: /\n\nSitemap: {base}sitemap.xml\n",
        "llms.txt": f"# {home[1] or base}\n\n" + (f"> {home[2]}\n\n" if home[2] else "") + f"## Pages\n\n{listing}",
    }
    written = []
    for name, content in files.items():
        target = Path(root) / name
        if target.exists() and not force:
            continue
        target.write_text(content, encoding="utf-8", newline="\n")
        written.append(name)
    return written


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder")
    parser.add_argument("base_url")
    parser.add_argument("--force", action="store_true", help="overwrite existing files")
    args = parser.parse_args(argv)
    if not args.base_url.startswith(("http://", "https://")):
        parser.error("base_url must start with http:// or https://")
    try:
        written = build(args.folder, args.base_url, args.force)
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    print("written: " + (", ".join(written) or "nothing (files exist; use --force)"))


if __name__ == "__main__":
    main()
