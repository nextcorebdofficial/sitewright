#!/usr/bin/env python3
"""Read every page in a site's sitemap: search tags, links, share images, and claims a person should verify.

  site_sweep.py https://example.com [--facts facts.json] [--max-pages 400] [--max-external 150]

Standard library only, and only GET and HEAD requests. READ lines are for a person to judge; they are not errors.
The facts file is optional; see references/checks.md for its form.
Exit code: 1 if anything FAILs, 2 if the site or the facts file cannot be read.
"""
import argparse
import collections
import datetime
import html
import io
import json
import re
import struct
import sys
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit

AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"
BLOCKED = {401, 403, 405, 406, 429, 451, 503, 520, 999}  # the other site refuses scripts; not proof of a dead link
CLAIMS = re.compile(
    r"\b\d[\d,.]*\s?\+\s?(?:\w+\s){0,2}(?:clients?|customers?|business(?:es)?|countries|projects?|reviews?|years?|users?|websites?|orders?)\b"
    r"|\b\d[\d,.]*\s?(?:five|5)[- ]star\b|\baward[- ]winning\b|\b(?:certified|official)\s(?:\w+\s){0,2}partner\b|\b(?:Meta|Google|Microsoft|Shopify|AWS)\s(?:\w+\s)?Partner\b"
    r"|\b100\s?%\s(?:satisfaction|guarantee\w*|uptime|secure)|\b24/7\b|(?:#1|number one|no\.\s?1)\s(?:in|agency|company)"
    r"|[০-৯]+\s?\+\s?(?:জন|টি|ক্লায়েন্ট|দেশ|প্রজেক্ট|বছর)", re.I)
RANK = re.compile(r"guarantee\w*[^.]{0,40}\b(?:rank\w*|first page|page one|#1)|\b(?:rank\w*|first page)[^.]{0,30}\bguarantee", re.I)
DENIED = re.compile(r"\b(?:not|never|no|cannot|without|warning)\b[^.]{0,60}$", re.I)  # "we cannot guarantee a ranking" is honest, not a promise
LEFTOVER = re.compile(r"lorem ipsum|\bTODO\b|\bFIXME\b|\bcoming soon\b|\bundefined\b|\[object Object\]|\bNaN\b")

ORDER = {"FAIL": 0, "WARN": 1, "READ": 2}


def load_facts(path):
    """The owner's own facts: phones, emails, addresses never to link, phrases to watch for."""
    facts = json.loads(Path(path).read_text(encoding="utf-8")) if path else {}
    if not isinstance(facts, dict):
        raise ValueError("the facts file must hold a JSON object")
    return facts


def finish(found, done):
    """Print findings, worst first, with the same message on many pages folded into one line."""
    folded = {}
    for level, where, message in found:
        folded.setdefault((level, message), []).append(where)
    for (level, message), places in sorted(folded.items(), key=lambda item: ORDER[item[0][0]]):
        places = list(dict.fromkeys(places))
        more = f" (+{len(places) - 3} more)" if len(places) > 3 else ""
        print(f"{level}  {', '.join(places[:3])}{more}: {message}")
    count = {level: sum(key[0] == level for key in folded) for level in ORDER}
    print(f"{done}: {count['FAIL']} fail, {count['WARN']} warn, {count['READ']} to read")
    return 1 if count["FAIL"] else 0


class Page(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.title, self.meta, self.canonical, self.h1, self.links, self.words = "", {}, "", 0, [], []
        self.alternates, self.forms, self._skip, self._title = [], 0, 0, False

    def handle_starttag(self, tag, attrs):
        a = {k: v or "" for k, v in attrs}
        if tag in ("script", "style", "template", "noscript", "svg"):
            self._skip += tag != "svg"
        elif tag == "title" and not self.title:
            self._title = True
        elif tag == "meta":
            self.meta.setdefault((a.get("name") or a.get("property", "")).lower(), a.get("content", ""))
        elif tag == "link" and a.get("rel") == "canonical":
            self.canonical = a.get("href", "")
        elif tag == "h1":
            self.h1 += 1
        elif tag == "a" and a.get("href"):
            self.links.append(a["href"])
        elif tag == "form":
            self.forms += 1

    def handle_endtag(self, tag):
        if tag in ("script", "style", "template", "noscript"):
            self._skip = max(0, self._skip - 1)
        elif tag == "title":
            self._title = False

    def handle_data(self, data):
        if self._title:
            self.title += data
        elif not self._skip and data.strip():
            self.words.append(data.strip())


def get(url, method="GET", limit=3_000_000, wait=15, tries=2):
    request = urllib.request.Request(url, method=method, headers={"User-Agent": AGENT, "Accept": "*/*"})
    for last in (n == tries - 1 for n in range(tries)):  # one retry, so a dropped connection is not reported as a dead page
        try:
            with urllib.request.urlopen(request, timeout=wait) as r:
                return r.status, r.read(limit), r.geturl()
        except urllib.error.HTTPError as error:
            if error.code < 500 or last:
                return error.code, b"", url
        except Exception as error:
            if last:
                return 0, str(error).encode(), url


def link_state(url):
    status, body, _ = get(url, "HEAD", wait=8, tries=1)
    if status in BLOCKED or status in (0, 400, 404, 500, 501):  # some servers mishandle HEAD
        status, body, _ = get(url, limit=2000, wait=12, tries=1)
    return status, body.decode("utf-8", "replace")[:160] if not status else ""


def picture_size(data):
    """Width and height of a PNG, JPEG or WebP, or None."""
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return struct.unpack(">II", data[16:24])
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        kind = data[12:16]
        if kind == b"VP8X":
            return 1 + int.from_bytes(data[24:27], "little"), 1 + int.from_bytes(data[27:30], "little")
        if kind == b"VP8L":
            bits = int.from_bytes(data[21:25], "little")
            return 1 + (bits & 0x3FFF), 1 + (bits >> 14 & 0x3FFF)
        return tuple(v & 0x3FFF for v in struct.unpack("<HH", data[26:30]))
    if data[:2] == b"\xff\xd8":
        stream = io.BytesIO(data[2:])
        while len(head := stream.read(4)) == 4 and head[0] == 0xFF:
            size = int.from_bytes(head[2:], "big")
            if 0xC0 <= head[1] <= 0xCF and head[1] not in (0xC4, 0xC8, 0xCC):
                block = stream.read(5)
                return int.from_bytes(block[3:5], "big"), int.from_bytes(block[1:3], "big")
            stream.seek(size - 2, 1)
    return None


def sitemap(root, found):
    todo, pages = [urljoin(root, "sitemap.xml")], []
    seen = set()
    while todo and len(seen) < 30:
        url = todo.pop()
        seen.add(url)
        status, body, _ = get(url)
        if status != 200:
            found.append(("WARN", urlsplit(url).path, f"sitemap answered {status or 'nothing'}"))
            continue
        locs = [html.unescape(x.strip()) for x in re.findall(r"<loc>(.*?)</loc>", body.decode("utf-8", "replace"), re.S)]
        (todo if b"<sitemapindex" in body else pages).extend(x for x in locs if x not in seen)
    return list(dict.fromkeys(pages))


def around(text, match, width=45):
    return " ".join(text[max(0, match.start() - width):match.end() + width].split())


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url")
    parser.add_argument("--facts", help="JSON file with the owner's facts and rules")
    parser.add_argument("--max-pages", type=int, default=400)
    parser.add_argument("--max-external", type=int, default=150)
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        facts = load_facts(args.facts)
        watch = [(name, re.compile(rule, re.I)) for name, rule in facts.get("watch", {}).items()]
    except (OSError, ValueError, re.error) as error:
        print(f"Cannot read the facts file: {error}", file=sys.stderr)
        return 2
    root = args.url.rstrip("/") + "/"
    status, why, _ = get(root)
    if status != 200:
        print(f"Cannot check: {root} answered {status or why.decode('utf-8', 'replace')[:120]}", file=sys.stderr)
        return 2
    host = urlsplit(root).netloc.removeprefix("www.")
    found = []
    listed = sitemap(root, found)
    if not listed:  # no sitemap: read the pages the home page links to
        home = Page()
        home.feed(why.decode("utf-8", "replace"))
        near = [urldefrag(urljoin(root, h))[0] for h in home.links]
        listed = [u for u in near if u.startswith(root) and not re.search(r"\.(?!html?$|php$)\w{2,5}$", urlsplit(u).path)]
    urls = list(dict.fromkeys([root, *listed]))[:args.max_pages]
    if len(listed) >= args.max_pages:
        found.append(("READ", "/sitemap.xml", f"{len(listed)} pages listed, only {args.max_pages} read"))
    norm = lambda u: urldefrag(u)[0].rstrip("/")
    titles, descriptions, shares, links = (collections.defaultdict(list) for _ in range(4))
    claims, year = collections.defaultdict(list), datetime.date.today().year
    pool = ThreadPoolExecutor(12)
    for url, (status, body, final) in zip(urls, pool.map(get, urls)):
        path = urlsplit(url).path or "/"
        if status != 200:
            found.append(("FAIL", path, f"page in the sitemap answered {status or 'nothing'}"))
            continue
        if norm(final) != norm(url):
            found.append(("WARN", path, "page in the sitemap redirects; list the final address"))
        page = Page()
        page.feed(body.decode("utf-8", "replace"))
        text = " ".join(page.words)
        if "noindex" in page.meta.get("robots", ""):
            found.append(("FAIL", path, "page is in the sitemap but says noindex"))
        titles[page.title.strip()].append(path)
        descriptions[page.meta.get("description", "").strip()].append(path)
        if not page.canonical:
            found.append(("WARN", path, "no canonical link"))
        elif norm(urljoin(url, page.canonical)) != norm(final):
            found.append(("WARN", path, "canonical link points at another page"))
        if page.h1 != 1:
            found.append(("WARN", path, f"{page.h1} h1 headings, should be one"))
        if page.meta.get("og:image"):
            shares[urljoin(url, page.meta["og:image"])].append(path)
        else:
            found.append(("WARN", path, "no share image"))
        for href in page.links:
            target = urldefrag(urljoin(final, href))[0]
            if target.startswith("http"):
                links[target].append(path)
        if page.forms and not any("privacy" in h.lower() for h in page.links):
            found.append(("WARN", path, "has a form but no link to the privacy page"))
        for m in LEFTOVER.finditer(text):
            found.append(("READ", path, f"leftover text? \"{around(text, m, 25)}\""))
        for m in re.finditer(r"(?:©|copyright)\s*(?:\d{4}\s*[-–]\s*)?(\d{4})", text, re.I):
            if int(m[1]) < year:
                found.append(("WARN", path, f"copyright year is {m[1]}"))
        for m in CLAIMS.finditer(text):
            claims[" ".join(m[0].lower().split())].append((path, around(text, m)))
        for m in RANK.finditer(text):
            if DENIED.search(text[:m.start()][-90:]):
                continue
            found.append(("READ", path, f"ranking promise? \"{around(text, m)}\""))
        for name, rule in watch:
            if m := next((m for m in rule.finditer(text) if not DENIED.search(text[:m.start()][-90:])), None):
                found.append(("READ", path, f"{name}? \"{around(text, m)}\""))
    for label, table in (("title", titles), ("description", descriptions)):
        for value, paths in table.items():
            if not value:
                found += [("FAIL" if label == "title" else "WARN", p, f"no {label}") for p in paths]
            elif len(paths) > 1:
                found.append(("WARN", ", ".join(paths[:3]), f"{len(paths)} pages share one {label}: \"{value[:60]}\""))
    for claim, uses in sorted(claims.items(), key=lambda c: -len(c[1])):
        found.append(("READ", uses[0][0], f"claim on {len({u[0] for u in uses})} page(s), needs proof: \"{uses[0][1]}\""))
    for image, (status, body, _) in zip(shares, pool.map(get, shares)):
        size = picture_size(body) if status == 200 else None
        if status != 200:
            found.append(("FAIL", shares[image][0], f"share image answered {status or 'nothing'}: {image}"))
        elif not size or size[0] < 1200 or not 1.85 <= size[0] / size[1] <= 2.05:
            found.append(("WARN", shares[image][0], f"share image is {'x'.join(map(str, size)) if size else 'an unknown size'}, 1200x630 works everywhere: {urlsplit(image).path}"))
    status, body, _ = get(urljoin(root, "llms.txt"))
    if status == 200:
        for link in re.findall(r"https?://[^\s)>\]\"']+", body.decode("utf-8", "replace")):
            links[urldefrag(link.rstrip(".,;:"))[0]].append("/llms.txt")
    else:
        found.append(("WARN", "/llms.txt", "file is missing"))
    for link, paths in links.items():
        if urlsplit(link).netloc.removeprefix("www.") in facts.get("never_link", []):
            found.append(("FAIL", paths[0], f"links to an address the owner does not want used: {link}"))
    known = {norm(u) for u in urls}
    inside = [u for u in links if urlsplit(u).netloc.removeprefix("www.") == host and norm(u) not in known]
    outside = [u for u in links if urlsplit(u).netloc.removeprefix("www.") != host]
    if len(outside) > args.max_external:
        found.append(("READ", "/", f"{len(outside)} outside links, only {args.max_external} checked"))
    unsure = []
    batch = inside[:300] + outside[:args.max_external]
    for link, (status, why) in zip(batch, pool.map(link_state, batch)):
        if status in BLOCKED or "CERTIFICATE" in why:  # Python and browsers trust different certificate lists
            unsure.append(link)
        elif not 200 <= status < 400:
            ours = urlsplit(link).netloc.removeprefix("www.") == host
            level = "FAIL" if ours or status in (404, 410) else "WARN"
            found.append((level, links[link][0], f"broken link ({status or why}): {link}"))
    if unsure:
        found.append(("READ", links[unsure[0]][0], f"{len(unsure)} outside link(s) could not be judged by a script, open them by hand: " + " ".join(unsure[:6])))
    linked = {norm(u) for u, where in links.items() if where != ["/llms.txt"]}
    for url in urls[1:]:
        if norm(url) not in linked:
            found.append(("WARN", urlsplit(url).path, "no page on the site links here in its HTML"))
    return finish(found, f"site_sweep: {len(urls)} pages, {len(batch)} other links")


if __name__ == "__main__":
    sys.exit(main())
