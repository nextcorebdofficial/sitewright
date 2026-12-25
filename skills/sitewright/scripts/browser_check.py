#!/usr/bin/env python3
"""Open a site in a real browser and measure what a visitor gets. Needs: pip install playwright

  browser_check.py ./dist
  browser_check.py http://localhost:3000 --pages 8 --out .sitewright/screens

Uses the Chrome or Edge already installed. If there is neither: python -m playwright install chromium
Looks at each page at phone, tablet and desktop width, saves screenshots, and reports sideways scroll,
broken or stretched images, low text contrast, small tap targets, invisible keyboard focus, console
errors, failed requests, pages that are empty without JavaScript, and lab loading numbers.
It only looks: it follows links on the same site and never clicks buttons or submits forms.
Exit code: 1 if anything FAILs (or WARNs with --strict), 2 if the site cannot be opened.
"""
import argparse
import json
import re
import sys
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urldefrag, urljoin, urlsplit

WATCH = """
window.__lab = {lcp: 0, cls: 0};
new PerformanceObserver(l => { for (const e of l.getEntries()) __lab.lcp = e.startTime; }).observe({type: 'largest-contentful-paint', buffered: true});
new PerformanceObserver(l => { for (const e of l.getEntries()) if (!e.hadRecentInput) __lab.cls += e.value; }).observe({type: 'layout-shift', buffered: true});
"""

# Scroll through once so lazy images load, then return to the top.
SCROLL = """async () => {
  const step = innerHeight * 0.8;
  for (let y = 0, n = 0; y < document.documentElement.scrollHeight && n < 60; y += step, n++) {
    scrollTo(0, y); await new Promise(r => setTimeout(r, 40));
  }
  const lazy = [...document.images].filter(i => !i.complete);
  await Promise.race([Promise.all(lazy.map(i => new Promise(r => { i.onload = i.onerror = r; }))), new Promise(r => setTimeout(r, 4000))]);
  scrollTo(0, 0); await new Promise(r => setTimeout(r, 150));
}"""

MEASURE = r"""() => {
  const out = [], say = (level, message) => out.push([level, message]);
  const label = e => {
    const text = (e.innerText || e.alt || e.getAttribute('aria-label') || '').trim().replace(/\s+/g, ' ').slice(0, 40);
    const cls = typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/)[0] : '';
    return '<' + e.tagName.toLowerCase() + (e.id ? '#' + e.id : cls) + '>' + (text ? ' "' + text + '"' : '');
  };
  const shown = e => e.checkVisibility({checkOpacity: true, checkVisibilityCSS: true}) && e.getClientRects().length > 0;
  const some = (level, list, message) => { if (list.length) say(level, message + ': ' + list.slice(0, 4).join(' | ') + (list.length > 4 ? ' and ' + (list.length - 4) + ' more' : '')); };
  const width = document.documentElement.clientWidth, phone = width < 600;

  // Sideways scroll
  const root = document.documentElement;
  if (root.scrollWidth > width + 1 && getComputedStyle(root).overflowX !== 'hidden' && getComputedStyle(document.body).overflowX !== 'hidden') {
    const clipped = e => { for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) if (getComputedStyle(p).overflowX !== 'visible') return true; return false; };
    const wide = [...document.body.querySelectorAll('*')].filter(e => shown(e) && e.getBoundingClientRect().right > width + 1 && !clipped(e));
    say('FAIL', 'page scrolls sideways by ' + (root.scrollWidth - width) + 'px: ' + wide.slice(-3).map(label).join(' | '));
  }

  // Images
  const broken = [], stretched = [];
  for (const i of document.images) {
    if (!shown(i) || !(i.currentSrc || i.src)) continue;
    if (i.complete && !i.naturalWidth) { broken.push(i.src.split('/').pop().slice(0, 60)); continue; }
    const s = getComputedStyle(i), w = parseFloat(s.width), h = parseFloat(s.height);
    if (s.objectFit === 'fill' && w > 8 && h > 8 && i.naturalHeight) {
      const boxW = s.boxSizing === 'border-box' ? w - parseFloat(s.paddingLeft) - parseFloat(s.paddingRight) - parseFloat(s.borderLeftWidth) - parseFloat(s.borderRightWidth) : w;
      const boxH = s.boxSizing === 'border-box' ? h - parseFloat(s.paddingTop) - parseFloat(s.paddingBottom) - parseFloat(s.borderTopWidth) - parseFloat(s.borderBottomWidth) : h;
      const off = (boxW / boxH) / (i.naturalWidth / i.naturalHeight);
      if (off > 1.05 || off < 0.95) stretched.push(i.src.split('/').pop().slice(0, 60));
    }
  }
  some('FAIL', broken, 'image does not load');
  some('FAIL', stretched, 'image is stretched out of shape');

  // Contrast. Colours go through a canvas so oklch(), color-mix() and named colours all work.
  const canvas = document.createElement('canvas'); canvas.width = canvas.height = 1;
  const pen = canvas.getContext('2d', {willReadFrequently: true}), known = new Map();
  const rgba = c => {
    if (!known.has(c)) { pen.clearRect(0, 0, 1, 1); pen.fillStyle = '#000'; pen.fillStyle = c; pen.fillRect(0, 0, 1, 1); const d = pen.getImageData(0, 0, 1, 1).data; known.set(c, [d[0], d[1], d[2], d[3] / 255]); }
    return known.get(c);
  };
  const over = (top, under) => [0, 1, 2].map(k => top[k] * top[3] + under[k] * (1 - top[3])).concat(1);
  const light = c => { const [r, g, b] = c.map(v => (v /= 255) <= 0.04045 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4); return 0.2126 * r + 0.7152 * g + 0.0722 * b; };
  const behind = e => {
    const layers = [];
    for (let p = e; p; p = p.parentElement) {
      const s = getComputedStyle(p);
      if (s.backgroundImage !== 'none' || parseFloat(s.opacity) < 1 || s.mixBlendMode !== 'normal' || s.backdropFilter && s.backdropFilter !== 'none') return null;
      const c = rgba(s.backgroundColor); if (c[3] > 0) layers.push(c);
      if (c[3] === 1) break;
      if (s.position === 'absolute' || s.position === 'fixed') return null; // may sit on a picture
    }
    return layers.reverse().reduce((under, top) => over(top, under), [255, 255, 255, 1]);
  };
  const low = new Map(), tiny = []; let unknown = 0;
  const walker = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
  for (let n; (n = walker.nextNode());) {
    const e = n.parentElement;
    if (!n.data.trim() || !e || /^(SCRIPT|STYLE|NOSCRIPT|OPTION)$/.test(e.tagName) || !shown(e) || e.closest('[disabled],[aria-disabled="true"],[aria-hidden="true"]')) continue;
    const box = e.getBoundingClientRect(); if (box.width < 2 || box.height < 2) continue;
    const s = getComputedStyle(e), size = parseFloat(s.fontSize);
    if (size < 12) tiny.push(label(e) + ' ' + size + 'px');
    const back = behind(e);
    if (!back || s.webkitTextFillColor === 'rgba(0, 0, 0, 0)') { unknown++; continue; }
    const a = light(over(rgba(s.color), back)), b = light(back), ratio = (Math.max(a, b) + 0.05) / (Math.min(a, b) + 0.05);
    const need = size >= 24 || size >= 18.66 && parseInt(s.fontWeight) >= 700 ? 3 : 4.5;
    if (ratio < need - 0.01) low.set(label(e) + ' ' + ratio.toFixed(1) + ':1, needs ' + need, 1);
  }
  some('FAIL', [...low.keys()], 'text is too faint');
  some('WARN', [...new Set(tiny)], 'text smaller than 12px');

  // Touch
  if (phone) {
    const controls = [...document.querySelectorAll('a[href],button,input:not([type=hidden]),select,textarea,[role=button]')].filter(shown);
    const inText = e => e.tagName === 'A' && getComputedStyle(e).display === 'inline' && e.parentElement && e.parentElement.innerText.trim().length > e.innerText.trim().length + 3;
    const target = e => { const own = e.getBoundingClientRect(), l = /^(checkbox|radio)$/.test(e.type) && e.labels && e.labels[0]; if (!l) return own; const b = l.getBoundingClientRect(); return b.width * b.height > own.width * own.height ? b : own; };
    some('WARN', controls.filter(e => !inText(e) && (b => b.width > 1 && b.height > 1 && (b.width < 24 || b.height < 24))(target(e))).map(label), 'tap target under 24px');
    some('WARN', controls.filter(e => /^(INPUT|SELECT|TEXTAREA)$/.test(e.tagName) && !/^(checkbox|radio|range|color|file|submit|button)$/.test(e.type) && parseFloat(getComputedStyle(e).fontSize) < 16).map(label), 'field text under 16px makes iPhones zoom in');
  }
  return {found: out, unknown, text: document.body.innerText.trim().length};
}"""

FOCUS = """() => {
  const e = document.activeElement; if (!e || e === document.body || e === document.documentElement) return null;
  const look = n => { const s = getComputedStyle(n); return [s.outlineStyle === 'none' ? 'none' : s.outline, s.boxShadow, s.borderColor, s.backgroundColor, s.color, s.textDecorationLine, s.transform].join('|'); };
  const boxes = [e, e.parentElement, ...(e.labels || [])].filter(Boolean);
  const on = boxes.map(look), box = e.getBoundingClientRect();
  const off = (e.blur(), boxes.map(look)); e.focus({preventScroll: true, focusVisible: true});
  return {name: '<' + e.tagName.toLowerCase() + '> "' + (e.innerText || e.getAttribute('aria-label') || e.name || '').trim().slice(0, 40) + '"',
          seen: on.some((v, i) => v !== off[i]), box: box.width > 1 && box.height > 1, key: e.tagName + box.x + ',' + (box.y + scrollY)};
}"""


def serve(folder):
    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def translate_path(self, path):  # about.html also answers at /about, as static hosts do
            found = super().translate_path(path)
            return found + ".html" if not Path(found).exists() and Path(found + ".html").exists() else found

        def send_error(self, code, *more):  # a missing page shows the site's own 404.html, as static hosts do
            page = Path(folder) / "404.html"
            if code != 404 or not page.exists():
                return super().send_error(code, *more)
            body = page.read_bytes()
            self.send_response(404)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            if self.command != "HEAD":
                self.wfile.write(body)

    class Server(ThreadingHTTPServer):
        request_queue_size = 256  # several browsers ask at once; the default of 5 refuses some of them

        def handle_error(self, *args):  # a browser that closes a page early is not a fault
            pass

    server = Server(("127.0.0.1", 0), partial(Quiet, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/"


def launch(playwright, channel):
    tried = []
    for name in [channel] if channel else ["chrome", "msedge", None]:
        try:
            return playwright.chromium.launch(channel=name)
        except Exception as error:  # playwright has one broad error type for a missing browser
            tried.append(str(error).splitlines()[0])
    raise OSError("no browser found. Run: python -m playwright install chromium\n  " + "\n  ".join(tried))


def listen(page, problems):
    """Collect everything that goes wrong while a page loads."""
    page.on("console", lambda m: problems.append(("FAIL", f"console error: {m.text[:160]}"))
            if m.type == "error" and "Failed to load resource" not in m.text else None)
    page.on("pageerror", lambda e: problems.append(("FAIL", f"script crashed: {str(e)[:160]}")))
    page.on("response", lambda r: problems.append(("FAIL", f"request answered {r.status}: {r.url[:120]}"))
            if r.status >= 400 and r.request.resource_type != "document" else None)


def confirmed(browser, url, options, problems):
    """Open the page a second time. What does not come back is a WARN: a deploy during the check looks like a broken site."""
    second, context = [], browser.new_context(**options)
    try:
        page = context.new_page()
        listen(page, second)
        load(page, url)
        page.evaluate(SCROLL)
    except Exception:
        return problems
    finally:
        context.close()
    kept = [item for item in problems if item in second]
    if gone := len(set(problems) - set(second)):
        kept.append(("WARN", f"{gone} loading problem(s) appeared once and not on a second try, such as \"{next(m for l, m in problems if (l, m) not in second)[:110]}\". "
                             "A new version may have gone live during the check, or the server is unsteady; run it again"))
    return kept


def load(page, url):
    response = page.goto(url, wait_until="load", timeout=45_000)
    try:
        page.wait_for_load_state("networkidle", timeout=4_000)
    except Exception:
        pass  # sites with live connections never go quiet
    return response


def check(browser, start, widths, max_pages, out):
    if not urlsplit(start).path:
        start += "/"  # links on the page spell the home page this way
    found, numbers, shots, queue, seen = [], [], [], [start], {start}
    out.mkdir(parents=True, exist_ok=True)
    host, checked = urlsplit(start).netloc, 0
    while queue and checked < max_pages:
        url = queue.pop(0)
        path = urlsplit(url).path or "/"
        merged, text_length = {}, 0
        for width in widths:
            options = dict(viewport={"width": width, "height": 800 if width < 600 else 900}, has_touch=width < 600, is_mobile=width < 600)
            context = browser.new_context(**options)
            page = context.new_page()
            page.add_init_script(WATCH)
            problems = []
            listen(page, problems)
            try:
                response = load(page, url)
            except Exception as error:
                context.close()
                if not checked:
                    raise OSError(f"cannot open {url}: {str(error).splitlines()[0]}") from error
                merged.setdefault(("FAIL", "page does not open"), []).append(width)
                break
            if response and response.status >= 400:
                context.close()
                if not checked:
                    raise OSError(f"{url} answered {response.status}")
                merged.setdefault(("FAIL", f"page answered {response.status}"), []).append(width)
                break
            lab = page.evaluate("() => ({...window.__lab, kb: Math.round(performance.getEntriesByType('resource').concat(performance.getEntriesByType('navigation')).reduce((n, e) => n + (e.transferSize || 0), 0) / 1024)})")
            page.evaluate(SCROLL)
            result = page.evaluate(MEASURE)
            text_length = max(text_length, result["text"])
            if problems:
                problems = confirmed(browser, url, options, problems)
            problems += [tuple(item) for item in result["found"]]
            if lab["cls"] > 0.1:
                problems.append(("WARN", f"content jumps while loading (CLS {lab['cls']:.2f}, limit 0.1)"))
            if lab["lcp"] > 2500:
                problems.append(("WARN", f"main content appears after {lab['lcp'] / 1000:.1f}s (limit 2.5s)"))
            numbers.append({"page": path, "width": width, "lcp_ms": round(lab["lcp"]), "cls": round(lab["cls"], 3), "kb": lab["kb"],
                            "contrast_not_measured": result["unknown"]})
            name = (re.sub(r"[^\w-]+", "-", path.strip("/")) or "home") + f"-{width}.png"
            page.screenshot(path=str(out / name), full_page=True, animations="disabled")
            shots.append(name)
            if width == widths[-1]:
                hidden, keys = [], []
                for _ in range(25):
                    page.keyboard.press("Tab")
                    spot = page.evaluate(FOCUS)
                    if not spot or spot["key"] in keys:
                        break
                    keys.append(spot["key"])
                    if spot["box"] and not spot["seen"]:
                        hidden.append(spot["name"])
                if hidden:
                    problems.append(("FAIL", "keyboard focus cannot be seen on: " + " | ".join(hidden[:4])))
                for href in page.evaluate("() => [...document.querySelectorAll('a[href]')].map(a => a.href)"):
                    target = urldefrag(urljoin(url, href))[0]
                    file = urlsplit(target).path.rsplit("/", 1)[-1]
                    if urlsplit(target).netloc == host and target not in seen and (
                            "." not in file or file.lower().endswith((".html", ".htm", ".php"))):
                        seen.add(target)
                        queue.append(target)
            for item in dict.fromkeys(problems):
                merged.setdefault(item, []).append(width)
            context.close()
        else:
            # What a crawler that runs no scripts sees.
            context = browser.new_context(java_script_enabled=False)
            page = context.new_page()
            page.goto(url, wait_until="load", timeout=45_000)
            plain = len(page.locator("body").inner_text().strip())
            context.close()
            if text_length > 200 and plain < text_length * 0.3:
                merged[("WARN", f"only {plain} of {text_length} characters of text exist without JavaScript, so many AI crawlers see an empty page")] = []
            # Movement that ignores the visitor's "reduce motion" setting.
            context = browser.new_context(reduced_motion="reduce")
            page = context.new_page()
            load(page, url)
            moving = page.evaluate("() => document.getAnimations().filter(a => a.playState === 'running' && a.effect && a.effect.getTiming().iterations === Infinity).length")
            context.close()
            if moving:
                merged[("WARN", f"{moving} endless animation(s) keep running for visitors who asked for less motion")] = []
        checked += 1
        for (level, message), where in merged.items():
            found.append((level, path, message + (f" [{', '.join(map(str, where))}px]" if where and len(where) < len(widths) else "")))
    return checked, found, numbers, shots


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", help="folder with built HTML, or http(s) URL")
    parser.add_argument("--pages", type=int, default=6, help="how many pages to open (default 6)")
    parser.add_argument("--widths", default="360,768,1280")
    parser.add_argument("--out", default=".sitewright/screens", help="folder for screenshots")
    parser.add_argument("--channel", help="browser to use, such as chrome or msedge")
    parser.add_argument("--strict", action="store_true", help="warnings also fail the run")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Cannot check: install the browser driver first with: pip install playwright", file=sys.stderr)
        return 2
    server, url = None, args.target
    try:
        widths = sorted({int(w) for w in args.widths.split(",")})
        if not url.startswith(("http://", "https://")):
            if not (Path(url) / "index.html").exists():
                raise OSError(f"no index.html in {url}")
            server, url = serve(Path(url).resolve())
        with sync_playwright() as playwright:
            browser = launch(playwright, args.channel)
            try:
                pages, found, numbers, shots = check(browser, url, widths, args.pages, Path(args.out))
            finally:
                browser.close()
    except (OSError, ValueError) as error:
        print(f"Cannot check: {error}", file=sys.stderr)
        return 2
    finally:
        if server:
            server.shutdown()
    fails = sum(level == "FAIL" for level, _, _ in found)
    warns = len(found) - fails
    if args.json:
        print(json.dumps({"pages": pages, "fail": fails, "warn": warns, "numbers": numbers, "screenshots": shots,
                          "findings": [{"level": l, "page": p, "message": m} for l, p, m in found]}, indent=2))
    else:
        for level, path, message in sorted(found):
            print(f"{level}  {path}: {message}")
        for n in numbers:
            skipped = f", contrast not measured on {n['contrast_not_measured']} text(s) over pictures or gradients" if n["contrast_not_measured"] else ""
            print(f"      {n['page']} at {n['width']}px: main content {n['lcp_ms']} ms, layout shift {n['cls']}, {n['kb']} KB{skipped}")
        print(f"{pages} page(s) opened at {len(widths)} width(s), {fails} fail, {warns} warn. Screenshots: {args.out}")
        print("Lab numbers from this computer, not field data. Look at the screenshots too.")
    return 1 if fails or (args.strict and warns) else 0


if __name__ == "__main__":
    for stream in (sys.stdout, sys.stderr):
        stream.reconfigure(errors="replace")
    sys.exit(main())
