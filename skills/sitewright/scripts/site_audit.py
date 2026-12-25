#!/usr/bin/env python3
"""Launch check for any website: a built folder or a running URL. Standard library only.

  site_audit.py ./dist
  site_audit.py https://example.com [--max-pages 20]

FAIL lines are things that break the site or the launch; WARN lines are worth a look.
Exit code: 1 if anything FAILs (or WARNs with --strict), 2 if the target cannot be read.
"""
import argparse
import base64
import json
import re
import sys
import urllib.error
import urllib.request
from html.parser import HTMLParser
from http.client import HTTPException
from pathlib import Path
from urllib.parse import unquote, urldefrag, urljoin, urlsplit

PLACEHOLDERS = re.compile(r"lorem ipsum|\[NEEDED\b|\bTODO:|\bFIXME\b|your text here", re.I)
# Stock phrases that make a page read as machine-written.
STOCK = re.compile(r"elevate your|unlock the (?:power|potential)|in today'?s fast[- ]paced|seamless(?:ly)? "
                   r"|revolutioni[sz]e|game[- ]chang|cutting[- ]edge|take your .{0,30}to the next level|look no further", re.I)
EMOJI = re.compile("[\U0001F300-\U0001FAFF✨⭐⚡]")
IMAGES = {".png", ".jpg", ".jpeg", ".webp", ".gif", ".avif"}
MAX_SCRIPT_KB = 300
HEADINGS = ("h1", "h2", "h3", "h4", "h5", "h6")
# Credentials that must never reach a visitor's browser. Only the kind is reported, never the value.
SECRETS = {
    "Stripe live secret key": r"\b[sr]k_live_[0-9A-Za-z]{16,}",
    "AWS access key": r"\bAKIA[0-9A-Z]{16}\b",
    "private key": r"-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----",
    "GitHub token": r"\bgh[pousr]_[0-9A-Za-z]{30,}|\bgithub_pat_[0-9A-Za-z_]{40,}",
    "Slack token": r"\bxox[abprs]-[0-9A-Za-z-]{20,}",
    "AI provider key": r"\bsk-(?:proj|ant)-[0-9A-Za-z_-]{20,}",
    "SendGrid key": r"\bSG\.[\w-]{16,}\.[\w-]{16,}",
}
JWT = re.compile(r"\beyJ[\w-]{8,}\.(eyJ[\w-]{8,})\.[\w-]{8,}")
PRIVATE_FILES = re.compile(r"(^|/)(\.env(\.(?!example)[\w.-]+)?|\.git/config|id_rsa|[^/]+\.(sql|sqlite3?|db|pem|key|bak))$", re.I)
SKIP_SCHEMES = ("mailto:", "tel:", "data:", "javascript:", "blob:")


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.lang = self.title = self.base = ""
        self.meta, self.links, self.images, self.controls, self.headings, self.text = {}, [], [], [], [], []
        self.icon = False
        self.canonical = ""
        self.ids, self.double_ids = set(), set()
        self.unnamed, self.styles, self.sheets, self.scripts = [], [], [], []
        self._open = []  # open links and buttons: [tag, what, has a name]
        self._svg = 0
        self.json_ld = []
        self._json = False
        self.label_for = set()
        self.forms, self.dead, self._link = [], [], None
        self._stack = []  # open title, heading, label, script and style tags

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if a.get("id"):
            (self.double_ids if a["id"] in self.ids else self.ids).add(a["id"])
        if tag == "a" and a.get("name"):
            self.ids.add(a["name"])
        if tag == "svg":
            self._svg += 1
        name = (a.get("aria-label") or a.get("aria-labelledby") or a.get("title") or "").strip()
        if tag in ("a", "button") and (tag == "button" or a.get("href")):
            skip = name or a.get("aria-hidden") == "true" or "hidden" in a
            self._open.append([tag, a.get("href") or a.get("class") or a.get("id") or tag, bool(skip)])
        elif name or (tag == "img" and a.get("alt", "").strip()):
            for item in self._open:
                item[2] = True
        if tag == "a" and "href" in a:
            self._link = [a, name]
        elif self._link and tag == "img":
            self._link[1] += a.get("alt", "")
        if tag == "form":
            self.forms.append({"action": a.get("action", ""), "method": a.get("method", "get").lower(), "password": False})
        elif tag == "input" and a.get("type", "").lower() == "password" and self.forms:
            self.forms[-1]["password"] = True
        if a.get("onclick") and tag in ("div", "span", "li", "p", "td", "img", "section") and not (a.get("role") or a.get("tabindex")):
            self.dead.append(f"<{tag}> reacts to the mouse only, so keyboard and screen reader users cannot press it; use a button")
        if tag == "video" and "autoplay" in a and "muted" not in a:
            self.dead.append("video starts by itself with sound: browsers block it, and visitors leave; add muted")
        if tag == "iframe" and not name and "hidden" not in a:
            self.unnamed.append(("iframe", a.get("src", "iframe")))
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
            if "stylesheet" in rel and a.get("href"):
                self.sheets.append(a["href"])
        elif tag == "a" and a.get("href"):
            self.links.append(("page", a["href"]))
        elif tag == "img":
            self.images.append(a)
            if a.get("src"):
                self.links.append(("asset", a["src"]))
        elif tag in ("script", "source", "video", "audio", "iframe") and a.get("src"):
            self.links.append(("asset", a["src"]))
        if tag in ("img", "source") and a.get("srcset") and not a["srcset"].startswith("data:"):
            for part in re.split(r",\s+", a["srcset"].strip()):
                if part.split():
                    self.links.append(("asset", part.split()[0]))
        if tag == "video" and a.get("poster"):
            self.links.append(("asset", a["poster"]))
        if tag == "script" and a.get("src"):
            self.scripts.append(a["src"])
        if tag == "script" and a.get("type", "").lower() == "application/ld+json":
            self._json = True
            self.json_ld.append("")
        if tag == "label" and a.get("for"):
            self.label_for.add(a["for"])
        if tag in ("input", "select", "textarea") and a.get("type") not in ("hidden", "submit", "button", "reset", "image"):
            named = a.get("aria-label") or a.get("aria-labelledby") or a.get("title") or "label" in self._stack
            self.controls.append((a.get("name") or a.get("id") or tag, a.get("id", ""), bool(named)))
        if tag in HEADINGS + ("title", "label", "script", "style"):
            self._stack.append(tag)
            if tag == "style":
                self.styles.append("")
            if tag in HEADINGS:
                self.headings.append([tag, ""])

    def handle_endtag(self, tag):
        if tag == "svg":
            self._svg = max(0, self._svg - 1)
        if tag in ("a", "button") and self._open:
            item = self._open.pop()
            if not item[2]:
                self.unnamed.append((item[0], item[1]))
        if tag == "a" and self._link:
            self.judge_link(*self._link)
            self._link = None
        if tag == "script":
            self._json = False
        if tag in self._stack:
            while self._stack.pop() != tag:
                pass

    def judge_link(self, a, text):
        href, text = a["href"].strip(), " ".join(text.split())[:40]
        if re.fullmatch(r"(?:tel|mailto|sms):[\s+]*|https?://(?:wa\.me|api\.whatsapp\.com)/?", href, re.I):
            self.dead.append(f"FAIL contact link has no number or address in it: {text or href}")
        elif (href in ("", "#") or href.lower().startswith("javascript:")) and not (a.get("role") or a.get("onclick") or re.search(r"\btop\b", text, re.I)):
            self.dead.append(f"link leads nowhere: {text or 'no text'}")
        elif text.lower() in ("click here", "here"):
            self.dead.append(f"link text does not say where it goes: {text!r}")

    def handle_data(self, data):
        if self._link and not (self._stack and self._stack[-1] in ("script", "style")):
            self._link[1] += data
        current = self._stack[-1] if self._stack else ""
        if self._json:
            self.json_ld[-1] += data
        if current == "style":
            self.styles[-1] += data
        if current in ("script", "style"):
            return
        if data.strip():
            for item in self._open:
                item[2] = True
        if current == "title":
            if not self._svg:  # an icon's <title> is not the page title
                self.title += data
            return
        if current in HEADINGS:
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


def check_secrets(name, text, found):
    for kind, pattern in SECRETS.items():
        if re.search(pattern, text):
            found.append(("FAIL", name, f"{kind} is readable by every visitor: remove it, then replace the key"))
    for match in JWT.finditer(text):
        part = match.group(1)
        try:
            role = json.loads(base64.urlsafe_b64decode(part + "=" * (-len(part) % 4))).get("role")
        except (ValueError, AttributeError):
            continue
        if role == "service_role":
            found.append(("FAIL", name, "Supabase service_role key is readable by every visitor: remove it, then replace the key"))


def is_local(address):
    host = urlsplit(address).hostname or ""
    return host in ("localhost", "127.0.0.1", "::1") or host.endswith((".localhost", ".test"))


def check_page(name, page, found, home=False, local=False):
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
        if re.fullmatch(r"\S+\.(?:jpe?g|png|webp|gif|avif|svg)", img.get("alt", "").strip(), re.I):
            add("WARN", f"alt text is a file name, not a description: {img['alt'][:60]}")
        if "alt" not in img:
            add("FAIL", f"image has no alt attribute: {src}")
        if not (img.get("width") and img.get("height")):
            add("WARN", f"image has no width and height, so the page can jump while loading: {src}")
    for label, ident, named in page.controls:
        if not named and ident not in page.label_for:
            add("FAIL", f"form field has no label: {label}")

    for problem in sorted(set(page.dead)):
        add("FAIL" if problem.startswith("FAIL ") else "WARN", problem.removeprefix("FAIL "))
    for form in page.forms:
        if form["action"].lower().startswith("http://") and not is_local(form["action"]):
            add("FAIL", f"form sends what people type without encryption: {form['action'][:80]}")
        elif not local and form["action"].startswith("http") and is_local(form["action"]):
            add("FAIL", f"form sends to a development address, so nothing arrives: {form['action'][:80]}")
        if form["password"] and form["method"] == "get":
            add("WARN", "form with a password has no method=\"post\": if its script fails, the password lands in the address bar and logs")
    for kind, what in page.unnamed:
        add("WARN" if kind == "iframe" else "FAIL", f"{kind} has no text or label, so screen readers announce nothing useful: {what[:80]}")
    for ident in sorted(page.double_ids):
        add("WARN", f"id used more than once: {ident}")
    levels = [int(tag[1]) for tag, _ in page.headings]
    for before, after in zip(levels, levels[1:]):
        if after > before + 1:
            add("WARN", f"heading order jumps from h{before} to h{after}")
            break

    for block in page.json_ld:
        try:
            json.loads(block)
        except ValueError:
            add("FAIL", "JSON-LD structured data is not valid JSON, so search engines ignore it")
    text = " ".join(page.text)
    for match in sorted({m.group(0).lower() for m in PLACEHOLDERS.finditer(text)}):
        add("FAIL", f"placeholder text left on the page: {match}")

    if "noindex" in page.meta.get("robots", "").lower():
        if home:
            add("WARN", "home page is marked noindex, so it will not appear in search")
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
    elif not page.meta["og:image"].startswith(("http://", "https://")):
        add("WARN", "og:image is not a full address, so most apps show no picture when the link is shared")
    if not page.icon:
        add("WARN", "no favicon")
    check_search(page, text, add, home)
    for match in sorted({m.group(0).strip().lower() for m in STOCK.finditer(text)}):
        add("WARN", f"stock phrase, say something specific instead: {match!r}")
    if any(EMOJI.search(h) for _, h in page.headings):
        add("WARN", "emoji in a heading")


ENTITY = {"Organization", "LocalBusiness", "WebSite", "Person", "Corporation", "Store", "Restaurant", "MedicalBusiness"}
ARTICLE = {"Article", "BlogPosting", "NewsArticle", "TechArticle"}


def check_search(page, text, add, home):
    """Checks that help search engines and AI answers trust and quote a page."""
    if not page.canonical:
        add("WARN", "no canonical link, so search engines may treat duplicate addresses as separate pages")
    elif not page.canonical.startswith(("http://", "https://")):
        add("WARN", f"canonical link is not a full address: {page.canonical}")
    elif is_local(page.canonical):
        add("FAIL", f"canonical link points at a development address: {page.canonical}")
    nodes = [n for block in page.json_ld for n in schema_nodes(block)]
    if home and not any(kinds(n) & ENTITY for n in nodes):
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


def check_css(sheets, found):
    """Style rules that quietly exclude keyboard and motion-sensitive visitors. sheets: (name, css) pairs."""
    animated = reduced = False
    for name, css in sheets:
        css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
        if re.search(r"outline\s*:\s*(none|0)\b", css) and "focus-visible" not in css:
            found.append(("WARN", name, "removes the focus outline and has no :focus-visible style, so keyboard users cannot see where they are"))
        animated |= bool(re.search(r"@keyframes|animation\s*:|transition\s*:", css))
        reduced |= "prefers-reduced-motion" in css
    if animated and not reduced:
        found.append(("WARN", "css", "animations or transitions with no prefers-reduced-motion rule"))


def css_files(css):
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    return [m.strip("'\" ") for m in re.findall(r"url\(\s*(\"[^\"]*\"|'[^']*'|[^)\"']*)\s*\)", css)]


def check_repeats(pages, found):
    """pages: (name, page). The same title or description on two pages makes search engines guess which one to show."""
    for what, read in (("title", lambda p: p.title), ("meta description", lambda p: p.meta.get("description", ""))):
        seen = {}
        for name, page in pages:
            text = " ".join(read(page).split())
            if text and "noindex" not in page.meta.get("robots", "").lower() and not name.endswith("404.html"):
                seen.setdefault(text, []).append(name)
        for names in seen.values():
            if len(names) > 1:
                found.append(("WARN", names[0], f"same {what} as {len(names) - 1} other page(s): {', '.join(names[1:4])}"))


def check_anchors(name, page, found):
    lost = []
    for kind, href in page.links:
        anchor = unquote(href[1:]) if kind == "page" and href.startswith("#") else ""
        if anchor and anchor not in page.ids and anchor != "top" and not re.search(r"[/=!:]", anchor):
            lost.append(href)
    if lost := list(dict.fromkeys(lost)):
        more = f" (+{len(lost) - 4} more)" if len(lost) > 4 else ""
        found.append(("WARN", name, f"link jumps to a part of the page that is not in its HTML; if scripts add it, all is well: {', '.join(lost[:4])}{more}"))


def audit_folder(root, max_image_kb):
    root = Path(root).resolve()
    found, parsed, sheets = [], [], []
    files = sorted(p for p in root.rglob("*") if p.is_file() and "node_modules" not in p.parts)
    pages = [p for p in files if p.suffix.lower() in (".html", ".htm")]
    if not pages:
        raise ValueError(f"no .html files in {root}")

    def check_file(name, folder, href):
        target = unquote(urldefrag(href)[0].split("?")[0])
        if not target or href.lower().startswith(SKIP_SCHEMES) or urlsplit(href).scheme or href.startswith("//"):
            return
        file = ((root if target.startswith("/") else folder) / target.lstrip("/")).resolve()
        if file.is_dir():
            file = file / "index.html"
        # Most static hosts serve about.html at /about.
        if not file.exists() and not (file.suffix == "" and file.with_suffix(".html").exists()):
            found.append(("FAIL", name, f"broken link: {href}"))

    for path in pages:
        name = path.relative_to(root).as_posix()
        page = parse(path.read_text(encoding="utf-8", errors="replace"))
        parsed.append((name, page))
        check_page(name, page, found, home=name == "index.html")
        check_anchors(name, page, found)
        sheets += [(name, css) for css in page.styles]
        for _, href in page.links:
            check_file(name, path.parent, href)
    check_repeats(parsed, found)
    for file in files:
        name, kb, suffix = file.relative_to(root).as_posix(), file.stat().st_size // 1024, file.suffix.lower()
        if PRIVATE_FILES.search(name):
            if name == ".git/config":  # normal in a deploy branch, a leak when the folder is uploaded by hand
                found.append(("WARN", name, "the folder holds its Git history: leave .git out when uploading it by hand"))
            else:
                found.append(("FAIL", name, "private file inside the folder that will be published"))
        if suffix in IMAGES and kb > max_image_kb:
            found.append(("WARN", name, f"image is {kb} KB (limit {max_image_kb})"))
        if suffix in (".js", ".mjs") and kb > MAX_SCRIPT_KB:
            found.append(("WARN", name, f"script is {kb} KB (limit {MAX_SCRIPT_KB}); split it or load it only where needed"))
        if suffix in (".html", ".htm", ".js", ".mjs", ".json", ".map", ".css", ".txt", ".xml") and kb < 20_000:
            text = file.read_text(encoding="utf-8", errors="replace")
            check_secrets(name, text, found)
            if suffix == ".css":
                sheets.append((name, text))
                for href in css_files(text):
                    check_file(name, file.parent, href)
    check_css(sheets, found)
    return len(pages), found


def fetch(url, method="GET"):
    """Status 0 means there was no usable answer; the reason is in the third value."""
    request = urllib.request.Request(url, method=method, headers={"User-Agent": "site-audit/1.0"})
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            body = response.read(3_000_000) if method == "GET" else b""
            return response.status, {k.lower(): v for k, v in response.headers.items()}, body, response.url
    except urllib.error.HTTPError as error:
        return error.code, {}, b"", url
    except (OSError, ValueError, HTTPException) as error:
        return 0, {}, str(error).encode(), url


def page_address(url):
    """One spelling per page: no #part, and https://site.example is the same page as https://site.example/."""
    parts = urlsplit(urldefrag(url)[0])
    return parts._replace(path=parts.path or "/").geturl()


def check_own_site(start, found):
    """Extra requests that only make sense on a site you run: leaked files, missing pages, HTTP."""
    root = urljoin(start, "/")
    for path, sign in ((".env", rb"(?m)^\s*[A-Z][A-Z0-9_]+\s*="), (".git/HEAD", rb"^ref: refs/")):
        status, headers, body, _ = fetch(urljoin(root, path))
        if status == 200 and "text/html" not in headers.get("content-type", "") and re.search(sign, body):
            found.append(("FAIL", "/" + path, "private file is public: block it now and replace every key in it"))
    status, _, _, _ = fetch(urljoin(root, "page-that-does-not-exist-4o4"))
    if status == 200:
        found.append(("WARN", "/", "a missing page answers 200 instead of 404, so search engines index empty pages"))
    if urlsplit(start).path == "/":  # in a subfolder these files belong to whoever runs the domain
        for path in ("robots.txt", "sitemap.xml"):
            if fetch(urljoin(root, path), "HEAD")[0] == 404:
                found.append(("WARN", "/" + path, "file is missing"))
    if start.startswith("https:"):
        status, _, _, final = fetch("http" + start[5:], "HEAD")
        if status and not final.startswith("https:"):
            found.append(("FAIL", "/", "the http:// address does not redirect to https://"))


def audit_url(start, max_pages, max_image_kb, own_site=False):
    start = page_address(start)
    found, queue, seen, assets, parsed, sheets = [], [start], {start}, {}, [], []
    while queue and len(parsed) < max_pages:
        url = queue.pop(0)
        status, headers, body, final = fetch(url)
        path = urlsplit(final).path or "/"
        final = page_address(final)
        if final != url and final in seen:
            continue  # redirected to a page that is already on the list
        seen.add(final)
        if not 200 <= status < 400:
            reason = f"answered {status}" if status else f"gave no answer ({body.decode(errors='replace')[:80]})"
            if not parsed:
                raise ValueError(f"{url} {reason}")
            found.append(("FAIL", path, f"broken page, {reason}"))
            continue
        if urlsplit(final).netloc != urlsplit(start).netloc and parsed:
            continue  # redirected to somebody else's site
        if "text/html" not in headers.get("content-type", ""):
            if not parsed:
                raise ValueError(f"{url} is not an HTML page")
            continue
        home = not parsed
        if home:
            start = final
            wanted = {"content-security-policy": "Content-Security-Policy", "x-content-type-options": "X-Content-Type-Options"}
            if final.startswith("https:"):
                wanted["strict-transport-security"] = "Strict-Transport-Security"
            elif not is_local(final):
                found.append(("WARN", path, "not served over HTTPS"))
            for header, label in wanted.items():
                if header not in headers:
                    found.append(("WARN", path, f"missing response header {label}"))
        html = body.decode("utf-8", errors="replace")
        page = parse(html)
        parsed.append((path, page))
        check_page(path, page, found, home, is_local(final))
        check_anchors(path, page, found)
        check_secrets(path, html, found)
        sheets += [(path, css) for css in page.styles]
        if page.canonical.startswith("http") and not is_local(final) and urlsplit(page.canonical).netloc != urlsplit(final).netloc:
            found.append(("WARN", path, f"canonical link points at another site: {page.canonical}"))
        base = urljoin(final, page.base)
        for kind, href in page.links:
            if href.lower().startswith(SKIP_SCHEMES):
                continue
            target = page_address(urljoin(base, href))
            if final.startswith("https:") and target.startswith("http:") and (
                    kind == "asset" or urlsplit(target).netloc == urlsplit(start).netloc):
                found.append(("FAIL", path, f"insecure address on a secure page: {href}"))
            if urlsplit(target).netloc != urlsplit(start).netloc:
                continue
            if kind == "asset":
                assets.setdefault(target, path)
            elif target not in seen:
                seen.add(target)
                queue.append(target)
    for asset, where in list(assets.items())[:200]:
        readable = urlsplit(asset).path.lower().endswith((".css", ".js", ".mjs"))
        status, headers, body, _ = fetch(asset, "GET" if readable else "HEAD")
        name = urlsplit(asset).path
        if status in (405, 501):  # the server does not do HEAD
            status, headers, body, _ = fetch(asset)
        if not 200 <= status < 400:
            found.append(("FAIL", where, f"missing file ({status or 'no answer'}): {asset}"))
            continue
        if readable:
            text = body.decode("utf-8", errors="replace")
            check_secrets(name, text, found)
            if name.lower().endswith(".css"):
                sheets.append((name, text))
        elif headers.get("content-type", "").startswith("image/"):
            kb = int(headers.get("content-length") or 0) // 1024
            if kb > max_image_kb:
                found.append(("WARN", name, f"image is {kb} KB (limit {max_image_kb})"))
    check_css(sheets, found)
    check_repeats(parsed, found)
    if own_site:
        check_own_site(start, found)
    return len(parsed), found


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", help="folder with built HTML, or http(s) URL")
    parser.add_argument("--max-pages", type=int, default=20)
    parser.add_argument("--max-image-kb", type=int, default=300)
    parser.add_argument("--own-site", action="store_true",
                        help="URL only, and only for a site you run: also ask for /.env, /.git, a missing page, robots.txt and http://")
    parser.add_argument("--strict", action="store_true", help="warnings also fail the run")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        if args.target.startswith(("http://", "https://")):
            pages, found = audit_url(args.target, args.max_pages, args.max_image_kb, args.own_site)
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
