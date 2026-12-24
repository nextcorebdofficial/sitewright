#!/usr/bin/env python3
"""Use a site the way a visitor does: seven widths, landscape, 200% zoom, the phone menu, contact links, a missing page, Edge.

  use_check.py https://example.com [--paths contact,pricing] [--facts facts.json] [--out folder]

Needs: pip install playwright, and Chrome or Edge. Every request that would send something is blocked, so no form is
submitted and no statistic is recorded. Exit code: 1 if anything FAILs, 2 if the check cannot run.
"""
import argparse
import json
import re
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import unquote, urljoin, urlsplit

WIDTHS = (320, 375, 414, 768, 1024, 1366, 1920)
TRACKERS = re.compile(r"google-analytics|googletagmanager|clarity\.ms|connect\.facebook|hotjar")
WIDE = """() => { const r = document.documentElement, w = r.clientWidth, extra = r.scrollWidth - w;
  const locked = [r, document.body].some(e => /hidden|clip/.test(getComputedStyle(e).overflowX));
  const cut = [...document.querySelectorAll('h1,h2,h3,p,a,button,input,label,li')].filter(e => { const b = e.getBoundingClientRect();
    if (!b.width || !b.height || !e.checkVisibility({opacityProperty: true, visibilityProperty: true}) || b.right <= w + 2 || b.left >= w) return false;
    for (let p = e.parentElement; p && p !== document.body; p = p.parentElement) if (/auto|scroll|hidden|clip/.test(getComputedStyle(p).overflowX)) return false;
    return true; }).slice(0, 3).map(e => (e.innerText || e.tagName).trim().slice(0, 30));
  return {extra: locked ? 0 : extra, cut}; }"""
# The real press area counts, not the drawing: a thin bar may carry a larger invisible area around it.
SMALL = """() => [...document.querySelectorAll('button,[role=button],nav a,input:not([type=hidden]),select,summary')].map(e => {
    if (!e.checkVisibility({opacityProperty: true, visibilityProperty: true}) || e.closest('[aria-hidden=true],[inert]') || e.matches('input') && e.tabIndex < 0) return null;
    if (/checkbox|radio/.test(e.type) && e.closest('label')?.getBoundingClientRect().height >= 44) return null;
    let b = e.getBoundingClientRect(); if (!b.width || !b.height || Math.min(b.width, b.height) >= 43.5) return null;
    e.scrollIntoView({block: 'center', inline: 'center', behavior: 'instant'}); b = e.getBoundingClientRect();
    const x = b.left + b.width / 2, y = b.top + b.height / 2, mine = (px, py) => { const h = document.elementFromPoint(px, py); return h && e.contains(h); };
    if (!mine(x, y)) return null;
    const reach = (dx, dy) => { let n = 0; while (n < 24 && mine(x + dx * (n + 1), y + dy * (n + 1))) n++; return n; };
    const w = Math.max(b.width, reach(-1, 0) + reach(1, 0) + 1), h = Math.max(b.height, reach(0, -1) + reach(0, 1) + 1);
    return Math.min(w, h) >= 43.5 ? null : (e.getAttribute('aria-label') || e.innerText || e.name || e.tagName).trim().slice(0, 28) + ' ' + Math.round(w) + 'x' + Math.round(h);
  }).filter(Boolean)"""
SEEN = "() => [...document.querySelectorAll('a[href]')].filter(e => { const b = e.getBoundingClientRect(); return b.width && b.height && b.top < innerHeight && b.bottom > 0 && b.left < innerWidth && b.right > 0 && e.checkVisibility({opacityProperty: true, visibilityProperty: true}); }).length"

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


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url")
    parser.add_argument("--paths", default="", help="more pages to use besides the home page, separated by commas: contact,pricing")
    parser.add_argument("--facts", help="JSON file with the owner's facts")
    parser.add_argument("--out", default=".sitewright/screens", help="folder for screenshots")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        facts = load_facts(args.facts)
    except (OSError, ValueError) as error:
        print(f"Cannot read the facts file: {error}", file=sys.stderr)
        return 2
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("Cannot check: install the browser driver first with: pip install playwright", file=sys.stderr)
        return 2
    root, out, found = args.url.rstrip("/") + "/", Path(args.out), []
    out.mkdir(parents=True, exist_ok=True)
    paths = list(dict.fromkeys(["/"] + ["/" + p.strip().lstrip("/") for p in args.paths.split(",") if p.strip()]))
    if any(re.match(r"/[A-Za-z]:", p) for p in paths):  # Git Bash on Windows turns "/contact" into "C:/Program Files/Git/contact"
        print("Cannot check: write --paths without the leading slash, such as contact,pricing", file=sys.stderr)
        return 2
    phones, mails = {}, {}

    def guard(route):
        r = route.request
        route.abort() if r.method not in ("GET", "HEAD", "OPTIONS") or TRACKERS.search(r.url) else route.continue_()

    def open_page(browser, path, width, height, settle=700, **more):
        context = browser.new_context(viewport={"width": width, "height": height}, service_workers="block", **more)
        context.route("**/*", guard)
        page = context.new_page()
        response = page.goto(urljoin(root, path.lstrip("/")), wait_until="load", timeout=40_000)
        page.wait_for_timeout(settle)
        return page, response

    def measure(page, path, label):
        state = page.evaluate(WIDE)
        if state["extra"] > 1:
            found.append(("FAIL", path, f"scrolls sideways by {state['extra']}px at {label}"))
        elif state["cut"]:
            found.append(("WARN", path, f"cut off at the right edge at {label}: " + " | ".join(state["cut"])))

    def launch(playwright):
        for channel in ("chrome", "msedge", None):
            try:
                return playwright.chromium.launch(channel=channel) if channel else playwright.chromium.launch(), channel or "chromium"
            except Exception:
                continue
        raise RuntimeError("no Chrome or Edge found")

    def check_path(chrome, path):
        page, response = open_page(chrome, path, WIDTHS[0], 800, settle=3500, has_touch=True)  # cookie banners often arrive late
        if response and response.status >= 400:
            found.append(("WARN", path, f"answered {response.status}, not checked; choose pages with --paths"))
            page.context.close()
            return
        for width in WIDTHS:  # resize the same page: this also shows layouts that do not adapt
            page.set_viewport_size({"width": width, "height": 800})
            page.wait_for_timeout(350)
            measure(page, path, f"{width}px")
            if width == 375:
                small = list(dict.fromkeys(page.evaluate(SMALL)))
                if small:
                    found.append(("WARN", path, f"{len(small)} control(s) under 44px on a phone: " + " | ".join(small[:6])))
        for link in page.evaluate("() => [...document.querySelectorAll('a[href]')].map(a => a.getAttribute('href'))"):
            link = unquote(link)
            if link.startswith("tel:"):
                phones.setdefault(re.sub(r"\D", "", link), []).append((path, link))
            elif m := re.search(r"(?:wa\.me/|whatsapp\.com/send/?\?(?:.*&)?phone=)\+?(\d+)", link):
                phones.setdefault(m[1], []).append((path, link))
            elif link.startswith("mailto:"):
                mails.setdefault(link[7:].split("?")[0].lower(), []).append((path, link))
        page.context.close()
        page, _ = open_page(chrome, path, 812, 375, has_touch=True)
        measure(page, path, "landscape phone (812x375)")
        page.screenshot(path=str(out / f"{path.strip('/').replace('/', '-') or 'home'}-landscape.png"))
        page.context.close()
        page, _ = open_page(chrome, path, 683, 384, device_scale_factor=2)  # what a 1366x768 screen shows at 200%
        measure(page, path, "200% zoom")
        page.context.close()

    def check_menu(chrome, _):
        page, _ = open_page(chrome, "/", 375, 800, has_touch=True)
        menu = page.locator("header button[aria-expanded], nav button[aria-expanded], button[aria-label*=menu i], button[aria-controls*=menu i]").filter(visible=True)
        if not menu.count():
            found.append(("READ", "/", "no menu button found on a phone; open the menu by hand"))
        else:
            before = page.evaluate(SEEN)
            button = menu.first.element_handle()
            try:
                button.click(timeout=4000)
                page.wait_for_timeout(700)
                opened = page.evaluate(SEEN)
                page.screenshot(path=str(out / "menu-open-375.png"))
                page.wait_for_timeout(1500)
                if opened <= before:
                    found.append(("WARN", "/", "pressing the menu button shows no new links; look at menu-open-375.png"))
                elif page.evaluate(SEEN) <= before:
                    found.append(("FAIL", "/", "the phone menu closes by itself"))
                else:
                    page.keyboard.press("Escape")
                    page.wait_for_timeout(600)
                    if page.evaluate(SEEN) >= opened:
                        found.append(("WARN", "/", "Esc does not close the phone menu"))
                        again = page.locator("button[aria-expanded=true], button[aria-label*=close i]").filter(visible=True)
                        if again.count():
                            again.first.click(timeout=4000)
                            page.wait_for_timeout(600)
                        if page.evaluate(SEEN) >= opened:
                            found.append(("WARN", "/", "could not close the phone menu; try it by hand"))
            except Exception as error:
                found.append(("FAIL", "/", f"the menu button cannot be pressed: {str(error).splitlines()[0][:120]}"))
        page.context.close()

    def check_missing_page(chrome, _):
        page, response = open_page(chrome, "/page-that-does-not-exist-4o4", 1366, 768)
        if response.status != 404:
            found.append(("FAIL", "/page-that-does-not-exist", f"a missing page answers {response.status} instead of 404"))
        if not page.locator(f"a[href='/'], a[href='{root}'], a[href='{root[:-1]}']").count():
            found.append(("WARN", "/page-that-does-not-exist", "the 404 page has no link home"))
        page.screenshot(path=str(out / "404-1366.png"))
        page.context.close()

    def check_edge(chrome, _):
        with_edge = chrome.browser_type.launch(channel="msedge")
        try:
            page, response = open_page(with_edge, "/", 1366, 768)
            measure(page, "/", "Edge 1366px")
            used.add("msedge")
        finally:
            with_edge.close()

    def job(work, value):
        with sync_playwright() as playwright:  # each job owns its browser, as Playwright requires per thread
            chrome, name = launch(playwright)
            used.add(name)
            try:
                work(chrome, value)
            except Exception as error:
                level = "READ" if work is check_edge else "FAIL"
                found.append((level, value or "/", f"{work.__name__} stopped: {str(error).splitlines()[0][:140]}"))
            finally:
                chrome.close()

    used = set()
    jobs = [(check_path, path) for path in paths] + [(check_menu, ""), (check_missing_page, ""), (check_edge, "")]
    with ThreadPoolExecutor(3) as pool:
        try:
            list(pool.map(lambda item: job(*item), jobs))
        except RuntimeError as error:
            print(f"Cannot check: {error}", file=sys.stderr)
            return 2

    right_phones = {re.sub(r"\D", "", p) for p in facts.get("phones", [])}
    right_mails = {m.lower() for m in facts.get("emails", [])}
    if len(phones) > 1 and not right_phones:
        found.append(("READ", "/", "different phone numbers in links: " + ", ".join(phones)))
    for number, uses in phones.items():
        if right_phones and number not in right_phones:
            found.append(("FAIL", uses[0][0], f"wrong phone or WhatsApp number in a link: {uses[0][1][:80]}"))
    for mail, uses in mails.items():
        if right_mails and mail not in right_mails:
            found.append(("FAIL", uses[0][0], f"wrong email in a link: {mail}"))
    for bad in [m for m in mails if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", m)]:
        found.append(("FAIL", mails[bad][0][0], f"broken email link: {bad!r}"))
    if not phones:
        found.append(("READ", "/", "no phone or WhatsApp link found on the checked pages"))
    print(f"      browsers: {', '.join(sorted(used))}. Not checked: Firefox, Safari, a real phone, sending a form")
    return finish(found, f"use_check: {len(paths)} pages, {len(WIDTHS)} widths")


if __name__ == "__main__":
    sys.exit(main())
