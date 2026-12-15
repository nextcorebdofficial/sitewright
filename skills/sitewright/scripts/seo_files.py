#!/usr/bin/env python3
"""Write sitemap.xml, robots.txt and llms.txt for a built site. Standard library only.

  seo_files.py ./dist https://example.com

Pages marked noindex and 404 pages are left out. Existing files are kept unless --force.

  --ai-crawlers allow|block-training|block-all   what robots.txt says to AI crawlers (default allow)
  --indexnow                                     also write an IndexNow key file and print the request

Check the crawler names against each vendor's current documentation before launch. They change.
"""
import argparse
import json
import secrets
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


# Crawlers that gather training data, and crawlers that fetch pages to answer a user's question.
TRAINING = ["GPTBot", "ClaudeBot", "Google-Extended", "CCBot", "Applebot-Extended"]
ANSWERING = ["OAI-SearchBot", "ChatGPT-User", "Claude-SearchBot", "Claude-User", "PerplexityBot", "Perplexity-User"]


def robots(base, ai_crawlers="allow"):
    text = "User-agent: *\nAllow: /\n"
    blocked = {"allow": [], "block-training": TRAINING, "block-all": TRAINING + ANSWERING}[ai_crawlers]
    for bot in blocked:
        text += f"\nUser-agent: {bot}\nDisallow: /\n"
    return text + f"\nSitemap: {base}sitemap.xml\n"


def indexnow(root, base, pages):
    """Write the key file IndexNow needs and return the request body. Nothing is sent."""
    key = secrets.token_hex(16)
    (Path(root) / f"{key}.txt").write_text(key, encoding="utf-8", newline="\n")
    host = base.split("//", 1)[1].split("/", 1)[0]
    return key, {"host": host, "key": key, "keyLocation": f"{base}{key}.txt", "urlList": [url for url, _, _ in pages]}


def build(root, base, force=False, ai_crawlers="allow"):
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
        "robots.txt": robots(base, ai_crawlers),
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
    parser.add_argument("--ai-crawlers", choices=["allow", "block-training", "block-all"], default="allow")
    parser.add_argument("--indexnow", action="store_true", help="write an IndexNow key file and print the request")
    args = parser.parse_args(argv)
    if not args.base_url.startswith(("http://", "https://")):
        parser.error("base_url must start with http:// or https://")
    try:
        written = build(args.folder, args.base_url, args.force, args.ai_crawlers)
        if args.indexnow:
            base = args.base_url.rstrip("/") + "/"
            key, body = indexnow(args.folder, base, collect(args.folder, base))
            written.append(f"{key}.txt")
    except (OSError, ValueError) as error:
        sys.exit(str(error))
    print("written: " + (", ".join(written) or "nothing (files exist; use --force)"))
    if args.indexnow:
        print("After the site is live, send this once (it tells Bing and other IndexNow engines about the pages):")
        print("curl -X POST https://api.indexnow.org/indexnow -H 'Content-Type: application/json; charset=utf-8' -d '" + json.dumps(body) + "'")


if __name__ == "__main__":
    main()
