#!/usr/bin/env python3
"""Read the colours, fonts and corner radii a web page uses. Standard library only.

  extract_tokens.py https://example.com [--json]

A starting point for studying a design or recovering your own. It reads HTML and linked CSS,
so styles added by scripts are missed. Do not copy another brand's identity with the result.
"""
import argparse
import collections
import json
import re
import sys
import urllib.request
from html.parser import HTMLParser
from urllib.parse import urljoin

HEX = re.compile(r"#(?:[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})(?![0-9a-zA-Z_-])")
RGB = re.compile(r"rgba?\(\s*(\d{1,3})[\s,]+(\d{1,3})[\s,]+(\d{1,3})")
DECLARATION = re.compile(r"(?<![-\w])(font-family|border-radius)\s*:\s*([^;{}]+)", re.I)
# Only values: skips selectors such as #add that look like colours.
VALUE = re.compile(r":\s*([^;{}]+)(?=[;}])")


class Sources(HTMLParser):
    def __init__(self):
        super().__init__()
        self.sheets, self.css, self._style = [], [], False

    def handle_starttag(self, tag, attrs):
        a = {k: (v or "") for k, v in attrs}
        if tag == "link" and "stylesheet" in a.get("rel", "").lower() and a.get("href"):
            self.sheets.append(a["href"])
        if a.get("style"):
            self.css.append("x{" + a["style"] + ";}")
        self._style = tag == "style"

    def handle_endtag(self, tag):
        self._style = False

    def handle_data(self, data):
        if self._style:
            self.css.append(data)


def normal(colour):
    c = colour.lower()
    if len(c) in (4, 5):
        c = "#" + "".join(ch * 2 for ch in c[1:])
    return c[:7]


def analyse(css, top=10):
    colours, fonts, radii = collections.Counter(), collections.Counter(), collections.Counter()
    css = re.sub(r"/\*.*?\*/", "", css, flags=re.S)
    for value in VALUE.findall(css):
        colours.update(normal(m) for m in HEX.findall(value))
        colours.update("#%02x%02x%02x" % tuple(min(int(v), 255) for v in m) for m in RGB.findall(value))
    for name, value in DECLARATION.findall(css):
        value = value.replace("!important", "").strip()
        if value.startswith("var(") or value in ("inherit", "initial", "unset", "0"):
            continue
        if name.lower() == "font-family":
            fonts[value.split(",")[0].strip().strip("\"'")] += 1
        else:
            radii[value] += 1
    return {"colours": colours.most_common(top), "fonts": fonts.most_common(5), "radii": radii.most_common(5)}


def read(url):
    request = urllib.request.Request(url, headers={"User-Agent": "extract-tokens/1.0"})
    with urllib.request.urlopen(request, timeout=20) as response:
        return response.read(3_000_000).decode("utf-8", errors="replace"), response.url


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    if not args.url.startswith(("http://", "https://")):
        parser.error("url must start with http:// or https://")
    try:
        html, final = read(args.url)
    except (OSError, ValueError) as error:
        sys.exit(f"Cannot read {args.url}: {error}")
    sources = Sources()
    sources.feed(html)
    css = list(sources.css)
    for href in sources.sheets[:15]:
        address = urljoin(final, href)
        if address.startswith(("http://", "https://")):
            try:
                css.append(read(address)[0])
            except (OSError, ValueError) as error:
                print(f"skipped {address}: {error}", file=sys.stderr)
    result = analyse("\n".join(css))
    if args.json:
        print(json.dumps(result, indent=2))
    else:
        for group, values in result.items():
            print(f"{group}:")
            for value, count in values:
                print(f"  {value}  ({count})")


if __name__ == "__main__":
    main()
