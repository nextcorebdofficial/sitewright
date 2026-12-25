#!/usr/bin/env python3
"""Use a site the way a visitor does: seven widths, landscape, 200% zoom, the phone menu, buttons, contact links, a missing page, other browsers.

  use_check.py https://example.com [--paths contact,pricing] [--facts facts.json] [--out folder]

Without --paths it picks up to three pages from the home page, contact and order pages first.
Needs: pip install playwright, and Chrome or Edge. Firefox and Safari's engine are tried too when installed:
python -m playwright install firefox webkit. Every request that would send something is blocked, so no form is
submitted and no statistic is recorded. Exit code: 1 if anything FAILs, 2 if the check cannot run.
"""
import argparse
import json
import queue
import re
import sys
import threading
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

# Buttons outside forms. One that is already chosen, or that copies or plays something, may rightly change nothing.
BUTTONS = """() => { const all = [...document.querySelectorAll('button,[role=button]')].filter(e => !e.form && !e.disabled && e.getAttribute('aria-disabled') !== 'true'
    && !['aria-pressed','aria-selected','aria-current','aria-checked'].some(n => /true|page/.test(e.getAttribute(n) || ''))
    && !e.closest('[aria-hidden=true],[inert]') && !/copy|play|mute|accept|reject|cookie|sign out|log ?out/i.test(e.innerText + (e.getAttribute('aria-label') || '')));
  all.forEach((e, i) => e.dataset.swPress = i); return all.map(e => (e.getAttribute('aria-label') || e.innerText || e.tagName).trim().replace(/\\s+/g, ' ').slice(0, 30)); }"""
WATCH = """() => { window.__sw = 0; const add = () => window.__sw++; window.__swo?.disconnect(); window.__swo = new MutationObserver(add);
  window.__swo.observe(document, {subtree: true, childList: true, attributes: true, characterData: true});
  addEventListener('scroll', add, {capture: true, once: true}); window.open = () => { add(); return null; }; window.print = add; }"""
IMPORTANT = re.compile(r"contact|book|order|shop|store|product|pric|checkout|cart|sign|login|appointment|reserv", re.I)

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
    parser.add_argument("--paths", default="", help="pages to use besides the home page, separated by commas: contact,pricing")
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
    phones, mails, homes = {}, {}, [root, root[:-1]]

    def guard(route):
        r = route.request
        route.abort() if r.method not in ("GET", "HEAD", "OPTIONS") or TRACKERS.search(r.url) else route.continue_()

    def open_page(browser, path, width, height, settle=700, **more):
        context = browser.new_context(viewport={"width": width, "height": height}, service_workers="block", **more)
        context.route("**/*", guard)
        page = context.new_page()
        for last in (False, True):  # one retry, so a dropped connection is not reported as a fault of the site
            try:
                response = page.goto(urljoin(root, path.lstrip("/")), wait_until="load", timeout=40_000)
                break
            except Exception as error:
                if last or "Timeout" in str(error):
                    raise
                page.wait_for_timeout(1000)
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

    def check_buttons(chrome, path):
        """Press every button once and see whether anything at all happens."""
        page, response = open_page(chrome, path, 1366, 768, settle=1500)
        reactions = []
        page.on("dialog", lambda d: (reactions.append(1), d.dismiss()))
        page.on("request", lambda r: reactions.append(1))
        names, silent = page.evaluate(BUTTONS) if response.status < 400 else [], []
        def again():
            page.goto(urljoin(root, path.lstrip("/")), wait_until="load", timeout=40_000)
            page.wait_for_timeout(700)
            page.evaluate(BUTTONS)

        for number, name in list(enumerate(names))[:12]:
            button = page.locator(f"[data-sw-press='{number}']")
            for fresh in (False, True):  # an earlier press may have covered or replaced this button: then start from a fresh page
                try:
                    if fresh:
                        again()
                    if not button.count() or not button.is_visible():
                        continue
                    button.scroll_into_view_if_needed(timeout=1500)
                    page.wait_for_timeout(150)
                    page.evaluate(WATCH)
                    page.wait_for_timeout(200)
                    if page.evaluate("window.__sw"):
                        break  # the page changes by itself, so a press proves nothing
                    reactions.clear()
                    address = page.url
                    button.click(timeout=1500)
                    page.wait_for_timeout(400)
                    if page.url != address:
                        again()
                    elif not reactions and not page.evaluate("window.__sw ?? 1"):
                        silent.append(name)
                    break
                except Exception:
                    continue
        if silent:
            found.append(("WARN", path, "nothing happens when pressed: " + " | ".join(dict.fromkeys(silent))))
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
        if not page.evaluate("homes => [...document.querySelectorAll('a[href]')].some(a => a.getAttribute('href') === '/' || homes.includes(a.href))", homes):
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

    def check_engine(playwright, engine):
        """Firefox, and WebKit, the engine inside Safari. Only when Playwright's copy is installed."""
        try:
            browser = getattr(playwright, engine).launch()
        except Exception:
            return  # not installed; the closing line says it was not checked
        try:
            for path in paths:
                crashes = []
                for width in (375, 1366):
                    context = browser.new_context(viewport={"width": width, "height": 800}, service_workers="block")
                    context.route("**/*", guard)
                    page = context.new_page()
                    page.on("pageerror", lambda e: crashes.append(str(e).splitlines()[0][:140]))
                    page.goto(urljoin(root, path.lstrip("/")), wait_until="load", timeout=40_000)
                    page.wait_for_timeout(1200)
                    measure(page, path, f"{engine} {width}px")
                    page.screenshot(path=str(out / f"{path.strip('/').replace('/', '-') or 'home'}-{engine}-{width}.png"))
                    context.close()
                for crash in dict.fromkeys(crashes):
                    found.append(("FAIL", path, f"script crashes in {engine}: {crash}"))
            used.add(engine)
        except Exception as error:
            found.append(("READ", "/", f"{engine} check stopped: {str(error).splitlines()[0][:140]}"))
        finally:
            browser.close()

    def choose_pages(chrome, _):
        """The pages where a visitor acts, taken from the home page's own links."""
        page, _ = open_page(chrome, "/", 1366, 768, settle=1500)
        homes.extend(page.evaluate("() => [...document.querySelectorAll('link[rel=canonical]')].map(a => a.href)"))  # a copy may link to its public address
        near = []
        for link in page.evaluate("() => [...document.querySelectorAll('a[href]')].map(a => a.href.split('#')[0].split('?')[0])"):
            if link.startswith(root) and link != root and not re.search(r"\.(?!html?$|php$)\w{2,5}$", urlsplit(link).path):
                near.append("/" + link[len(root):])
        near = list(dict.fromkeys(near))
        paths.extend(sorted(near, key=lambda p: not IMPORTANT.search(p))[:3])
        page.context.close()

    used, todo, chosen = set(), queue.SimpleQueue(), threading.Event()

    def worker(first):
        """One browser per thread, as Playwright requires, kept open for every job this thread takes."""
        with sync_playwright() as playwright:
            try:
                chrome, name = launch(playwright)
                used.add(name)
                if first:
                    try:
                        if not args.paths:
                            choose_pages(chrome, "")
                    except Exception as error:
                        found.append(("FAIL", "/", f"the home page does not open: {str(error).splitlines()[0][:140]}"))
                    for work in (check_path, check_buttons):
                        for path in paths:
                            todo.put((work, path))
                    for item in ((check_menu, ""), (check_missing_page, ""), (check_edge, ""), (check_engine, "firefox"), (check_engine, "webkit")):
                        todo.put(item)
            finally:
                if first:
                    chosen.set()
            chosen.wait()
            while True:
                try:
                    work, value = todo.get_nowait()
                except queue.Empty:
                    break
                try:
                    work(playwright if work is check_engine else chrome, value)
                except Exception as error:
                    level = "READ" if work is check_edge else "FAIL"
                    found.append((level, value or "/", f"{work.__name__} stopped: {str(error).splitlines()[0][:140]}"))
                for context in chrome.contexts:  # left open when a job stops halfway
                    context.close()
            chrome.close()

    with ThreadPoolExecutor(4) as pool:
        try:
            list(pool.map(worker, (True, False, False, False)))
        except RuntimeError as error:
            print(f"Cannot check: {error}", file=sys.stderr)
            return 2

    right_phones = {re.sub(r"\D", "", p) for p in facts.get("phones", [])}
    right_mails = {m.lower() for m in facts.get("emails", [])}
    if len(phones) > 1 and not right_phones:
        found.append(("READ", "/", "different phone numbers in links: " + ", ".join(phones)))
    for number, uses in phones.items():
        if right_phones and number and number not in right_phones:
            found.append(("FAIL", uses[0][0], f"wrong phone or WhatsApp number in a link: {uses[0][1][:80]}"))
    for mail, uses in mails.items():
        if right_mails and mail not in right_mails:
            found.append(("FAIL", uses[0][0], f"wrong email in a link: {mail}"))
    if "" in phones:
        found.append(("FAIL", phones[""][0][0], f"phone link has no number: {phones[''][0][1]}"))
    for bad in [m for m in mails if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[a-z]{2,}", m)]:
        found.append(("FAIL", mails[bad][0][0], f"broken email link: {bad!r}"))
    if not phones:
        found.append(("READ", "/", "no phone or WhatsApp link found on the checked pages"))
    missing = [label for engine, label in (("firefox", "Firefox"), ("webkit", "Safari's engine")) if engine not in used]
    print(f"      pages: {', '.join(paths)}. Browsers: {', '.join(sorted(used))}. Not checked: {', '.join(missing + ['a real phone', 'sending a form'])}")
    return finish(found, f"use_check: {len(paths)} pages, {len(WIDTHS)} widths")


if __name__ == "__main__":
    sys.exit(main())
