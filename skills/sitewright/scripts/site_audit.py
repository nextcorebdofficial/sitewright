#!/usr/bin/env python3
"""Launch check for any website: a built folder or a running URL. Standard library only.

  site_audit.py ./dist
  site_audit.py https://example.com [--max-pages 20]

FAIL lines are things that break the site or the launch; WARN lines are worth a look.
Exit code: 1 if anything FAILs (or WARNs with --strict), 2 if the target cannot be read.
"""
import argparse
import json
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import unquote, urldefrag, urljoin, urlsplit

PLACEHOLDERS = re.compile(r"lorem ipsum|\[NEEDED\b|\bTODO:|\bFIXME\b|your text here", re.I)
# Stock phrases that make a page read as machine-written.
STOCK = re.compile(r"elevate your|unlock the (?:power|potential)|in today'?s fast[- ]paced|seamless(?:ly)? "
                   r"|revolutioni[sz]e|game[- ]chang|cutting[- ]edge|take your .{0,30}to the next level|look no further", re.I)
EMOJI = re.compile("[\U0001F300-\U0001FAFF✨⭐⚡]")
SKIP_SCHEMES = ("mailto:", "tel:", "data:", "javascript:", "blob:")


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = self.title = self.base = ""
        self.meta, self.links, self.images, self.controls, self.headings, self.text = {}, [], [], [], [], []
        self.icon = False
        self.canonical = ""
        self.json_ld = []
        self._json = False
        self.label_for = set()
        self._stack = []  # open title, heading, label, script and style tags

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "html":
            self.lang = a.get("lang", "")
        elif tag == "base":
            self.base = a.get("href", "")
        elif tag == "meta":
            key = a.get("name") or a.get("property")
            if key:
                self.meta[key.lower()] = a.get("content", "")
        elif tag == "link":
            rel = a.get("rel", "").lower()
            self.icon |= "icon" in rel
            if rel == "canonical":
                self.canonical = a.get("href", "")
            if a.get("href") and rel not in ("preconnect", "dns-prefetch", "canonical", "alternate"):
                self.links.append(("asset", a["href"]))
        elif tag == "a" and a.get("href"):
            self.links.append(("page", a["href"]))
        elif tag == "img":
            self.images.append(a)
            if a.get("src"):
                self.links.append(("asset", a["src"]))
        elif tag in ("script", "source", "video", "audio", "iframe") and a.get("src"):
            self.links.append(("asset", a["src"]))
        if tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self._json = True
            self.json_ld.append("")
        if tag == "label" and a.get("for"):
            self.label_for.add(a["for"])
        if tag in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit", "button", "reset", "image"):
            named = a.get("aria-label") or a.get("aria-labelledby") or a.get("title") or "label" in self._stack
            self.controls.append((a.get("name") or a.get("id") or tag, a.get("id", ""), bool(named)))
        if tag in ("title", "h1", "h2", "h3", "label", "script", "style"):
            self._stack.append(tag)
            if tag in ("h1", "h2", "h3"):
                self.headings.append([tag, ""])

    def handle_endtag(self, tag):
        if tag == "script":
            self._json = False
        if tag in self._stack:
            while self._stack.pop() != tag:
                pass

    def handle_data(self, data):
        current = self._stack[-1] if self._stack else ""
        if self._json:
            self.json_ld[-1] += data
        if current in ("script", "style"):
            return
        if current == "title":
            self.title += data
            return
        if current in ("h1", "h2", "h3"):
            self.headings[-1][1] += data
        self.text.append(data)


def parse(html):
    page = Page()
    page.feed(html)
    page.close()
    return page


def schema_nodes(block):
    """Every JSON-LD object in a block, including the ones inside @graph."""
    try:
        data = json.loads(block)
    except ValueError:
        return []
    found, todo = [], [data]
    while todo:
        item = todo.pop()
        if isinstance(item, list):
            todo.extend(item)
        elif isinstance(item, dict):
            found.append(item)
            todo.append(item.get("@graph", []))
            todo.extend(v for v in item.values() if isinstance(v, (dict, list)))
    return found


def kinds(node):
    value = node.get("@type", [])
    return {value} if isinstance(value, str) else {v for v in value if isinstance(v, str)}


def check_page(name, page, found):
    def add(level, message):
        found.append((level, name, message))

    if not page.title.strip():
        add("FAIL", "no <title>")
    if not page.lang:
        add("FAIL", "<html> has no lang attribute")
    if "viewport" not in page.meta:
        add("FAIL", "no viewport meta tag, so phones will show a desktop layout")
    elif re.search(r"user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1(\.0)?\b", page.meta["viewport"], re.I):
        add("WARN", "the viewport blocks pinch zoom, which people with low vision need")
    for img in page.images:
        src = img.get("src", "?")[:80]
        if "alt" not in img:
            add("FAIL", f"image has no alt attribute: {src}")
        if not (img.get("width") and img.get("height")):
            add("WARN", f"image has no width and height, so the page can jump while loading: {src}")
    for label, ident, named in page.controls:
        if not named and ident not in page.label_for:
            add("FAIL", f"form field has no label: {label}")

    for block in page.json_ld:
        try:
            json.loads(block)
        except ValueError:
            add("FAIL", "JSON-LD structured data is not valid JSON, so search engines ignore it")
    text = " ".join(page.text)
    for match in sorted({m.group(0).lower() for m in PLACEHOLDERS.finditer(text)}):
        add("FAIL", f"placeholder text left on the page: {match}")

    if "noindex" in page.meta.get("robots", "").lower():
        return  # private pages do not need search or sharing checks
    title, description = page.title.strip(), page.meta.get("description", "")
    if len(title) > 65:
        add("WARN", f"title is {len(title)} characters; search results cut it near 60")
    if not description:
        add("WARN", "no meta description")
    elif len(description) > 170:
        add("WARN", f"meta description is {len(description)} characters; aim for 160 or fewer")
    h1 = sum(tag == "h1" for tag, _ in page.headings)
    if h1 != 1:
        add("WARN", f"expected one h1, found {h1}")
    if "og:title" not in page.meta or "og:image" not in page.meta:
        add("WARN", "no og:title or og:image, so shared links look bare")
    if not page.icon:
        add("WARN", "no favicon")
    check_search(name, page, text, add)
    for match in sorted({m.group(0).strip().lower() for m in STOCK.finditer(text)}):
        add("WARN", f"stock phrase, say something specific instead: {match!r}")
    if any(EMOJI.search(h) for _, h in page.headings):
        add("WARN", "emoji in a heading")


ENTITY = {"Organization", "LocalBusiness", "WebSite", "Person", "Corporation", "Store", "Restaurant", "MedicalBusiness"}
ARTICLE = {"Article", "BlogPosting", "NewsArticle", "TechArticle"}


def check_search(name, page, text, add):
    """Checks that help search engines and AI answers trust and quote a page."""
    if not page.canonical:
        add("WARN", "no canonical link, so search engines may treat duplicate addresses as separate pages")
    elif not page.canonical.startswith(("http://", "https://")):
        add("WARN", f"canonical link is not a full address: {page.canonical}")
    nodes = [n for block in page.json_ld for n in schema_nodes(block)]
    if (name == "index.html" or name.endswith("/index.html")) and not any(kinds(n) & ENTITY for n in nodes):
        add("WARN", "home page has no Organization, LocalBusiness or WebSite structured data, so search and AI tools get no clear picture of who runs the site")
    lowered = " ".join(text.split()).lower()
    for node in nodes:
        types = kinds(node)
        if types & ARTICLE and not (node.get("author") and (node.get("datePublished") or node.get("dateModified"))):
            add("WARN", "article structured data has no author or date, which weakens trust signals")
        if "FAQPage" in types:
            for question in node.get("mainEntity", []) if isinstance(node.get("mainEntity"), list) else [node.get("mainEntity", {})]:
                asked = " ".join(str(question.get("name", "")).split()).lower() if isinstance(question, dict) else ""
                if asked and asked not in lowered:
                    add("WARN", f"FAQ markup lists a question that is not visible on the page: {asked[:60]!r}")


def check_css(root, found):
    """Style rules that quietly exclude keyboard and motion-sensitive visitors."""
    sheets = [f for f in root.rglob("*.css") if "node_modules" not in f.parts]
    animated = reduced = False
    for sheet in sheets:
        css = re.sub(r"/\*.*?\*/", "", sheet.read_text(encoding="utf-8", errors="replace"), flags=re.S)
        name = sheet.relative_to(root).as_posix()
        if re.search(r"outline\s*:\s*(none|0)\b", css) and "focus-visible" not in css:
            found.append(("WARN", name, "removes the focus outline and has no :focus-visible style, so keyboard users cannot see where they are"))
        animated |= bool(re.search(r"@keyframes|animation\s*:|transition\s*:", css))
        reduced |= "prefers-reduced-motion" in css
    if animated and not reduced:
        found.append(("WARN", "css", "animations or transitions with no prefers-reduced-motion rule"))


def audit_folder(root, max_image_kb):
    root = Path(root).resolve()
    found = []
    pages = sorted(p for p in root.rglob("*.html") if "node_modules" not in p.parts)
    if not pages:
        raise ValueError(f"no .html files in {root}")
    for path in pages:
        name = path.relative_to(root).as_posix()
        page = parse(path.read_text(encoding="utf-8", errors="replace"))
        check_page(name, page, found)
        for _, href in page.links:
            target = unquote(urldefrag(href)[0].split("?")[0])
            if not target or href.lower().startswith(SKIP_SCHEMES) or urlsplit(href).scheme or href.startswith("//"):
                continue
            base = root if target.startswith("/") else path.parent
            file = (base / target.lstrip("/")).resolve()
            if file.is_dir():
                file = file / "index.html"
            if not file.exists():
                found.append(("FAIL", name, f"broken link: {href}"))
    check_css(root, found)
    for file in root.rglob("*"):
        if file.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif"} and "node_modules" not in file.parts:
            kb = file.stat().st_size // 1024
            if kb > max_image_kb:
                found.append(("WARN", file.relative_to(root).as_posix(), f"image is {kb} KB (limit {max_image_kb})"))
    return len(pages), found


def fetch(url, method="GET"):
    request = urllib.request.Request(url, method=method, headers={"User-Agent": "site-audit/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body = response.read(3_000_000) if method == "GET" else b""
            return response.status, {k.lower(): v for k, v in response.headers.items()}, body, response.url
    except urllib.error.HTTPError as error:
        return error.code, {}, b"", url


def audit_url(start, max_pages, max_image_kb):
    found, queue, seen, assets, count = [], [start], {start}, {}, 0
    while queue and count < max_pages:
        url = queue.pop(0)
        status, headers, body, final = fetch(url)
        if status >= 400:
            if count == 0:
                raise ValueError(f"{url} answered {status}")
            found.append(("FAIL", url, f"broken page, answered {status}"))
            continue
        if "text/html" not in headers.get("content-type", ""):
            continue
        if count == 0:
            start = final
            wanted = {"content-security-policy": "Content-Security-Policy", "x-content-type-options": "X-Content-Type-Options"}
            if final.startswith("https:"):
                wanted["strict-transport-security"] = "Strict-Transport-Security"
            else:
                found.append(("WARN", final, "not served over HTTPS"))
            for header, label in wanted.items():
                if header not in headers:
                    found.append(("WARN", final, f"missing response header {label}"))
        count += 1
        page = parse(body.decode("utf-8", errors="replace"))
        check_page(urlsplit(final).path or "/", page, found)
        base = urljoin(final, page.base)
        for kind, href in page.links:
            if href.lower().startswith(SKIP_SCHEMES):
                continue
            target = urldefrag(urljoin(base, href))[0]
            if urlsplit(target).netloc != urlsplit(start).netloc:
                continue
            if final.startswith("https:") and target.startswith("http:"):
                found.append(("FAIL", final, f"insecure address on a secure page: {href}"))
            if kind == "asset":
                assets.setdefault(target, final)
            elif target not in seen:
                seen.add(target)
                queue.append(target)
    for asset, where in list(assets.items())[:200]:
        status, headers, _, _ = fetch(asset, "HEAD")
        if status >= 400 and status != 405:
            found.append(("FAIL", urlsplit(where).path or "/", f"missing file ({status}): {asset}"))
        elif headers.get("content-type", "").startswith("image/"):
            kb = int(headers.get("content-length") or 0) // 1024
            if kb > max_image_kb:
                found.append(("WARN", urlsplit(asset).path, f"image is {kb} KB (limit {max_image_kb})"))
    return count, found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", help="folder with built HTML, or http(s) URL")
    parser.add_argument("--max-pages", type=int, default=20)
    parser.add_argument("--max-image-kb", type=int, default=300)
    parser.add_argument("--strict", action="store_true", help="warnings also fail the run")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.target.startswith(("http://", "https://")):
            pages, found = audit_url(args.target, args.max_pages, args.max_image_kb)
        else:
            pages, found = audit_folder(args.target, args.max_image_kb)
    except (OSError, ValueError) as error:
        print(f"Cannot audit: {error}", file=sys.stderr)
        return 2
    found = sorted(set(found))
    fails = sum(level == "FAIL" for level, _, _ in found)
    warns = len(found) - fails
    if args.json:
        print(json.dumps({"pages": pages, "fail": fails, "warn": warns,
                          "findings": [{"level": l, "page": p, "message": m} for l, p, m in found]}, indent=2))
    else:
        for level, page, message in found:
            print(f"{level}  {page}: {message}")
        print(f"{pages} page(s) checked, {fails} fail, {warns} warn")
    return 1 if fails or (args.strict and warns) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    sys.exit(main())
