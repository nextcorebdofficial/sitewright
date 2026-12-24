import importlib.util
import threading
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

SCRIPTS = Path(__file__).parents[1] / "skills" / "sitewright" / "scripts"


def load(name):
    spec = importlib.util.spec_from_file_location(name, SCRIPTS / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


audit = load("site_audit")

GOOD = """<!doctype html><html lang="en"><head><title>Shop</title>
<meta name="viewport" content="width=device-width, initial-scale=1"><meta name="description" content="Bread.">
<meta property="og:title" content="Shop"><meta property="og:image" content="https://x.example/a.png"><link rel="icon" href="a.png">
<link rel="canonical" href="https://x.example/"><script type="application/ld+json">{"@type":"Organization","name":"Shop"}</script>
</head><body><h1>Bread</h1><img src="a.png" alt="" width="1" height="1">
<label>Name <input name="n"></label><label for="p">Phone</label><input id="p">
<a href="about.html#x">About</a> <a href="mailto:a@b.c">Mail</a> <a href="https://example.com/x">Out</a></body></html>"""

BAD = """<html><head></head><body><h1>Elevate your mornings \U0001F680</h1><p>Lorem ipsum</p>
<img src="gone.png"><input name="q"><a href="missing.html">x</a></body></html>"""


def site(tmp_path, html):
    (tmp_path / "a.png").write_bytes(b"x")
    (tmp_path / "index.html").write_text(html, encoding="utf-8")
    (tmp_path / "about.html").write_text(GOOD.replace("<title>Shop", "<title>About").replace("Bread.", "Who we are."), encoding="utf-8")
    return tmp_path


def messages(found, level):
    return " | ".join(m for l, _, m in found if l == level)


def test_clean_site_passes(tmp_path):
    pages, found = audit.audit_folder(site(tmp_path, GOOD), 300)
    assert pages == 2 and found == []
    assert audit.main([str(tmp_path), "--strict"]) == 0


def test_bad_page_is_caught(tmp_path):
    _, found = audit.audit_folder(site(tmp_path, BAD), 300)
    fails, warns = messages(found, "FAIL"), messages(found, "WARN")
    for text in ("no <title>", "lang", "viewport", "no alt", "no label: q", "lorem ipsum", "missing.html", "gone.png"):
        assert text in fails
    for text in ("meta description", "elevate your", "emoji", "width and height", "favicon"):
        assert text in warns
    assert audit.main([str(tmp_path)]) == 1


def test_unreadable_target(tmp_path):
    assert audit.main([str(tmp_path / "nothing")]) == 2


def test_url_mode(tmp_path):
    site(tmp_path, GOOD.replace("about.html#x", "nope.html"))
    handler = partial(SimpleHTTPRequestHandler, directory=str(tmp_path))
    handler.func.log_message = lambda *a: None
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        _, found = audit.audit_url(f"http://127.0.0.1:{server.server_port}/", 10, 300)
    finally:
        server.shutdown()
    assert "404" in messages(found, "FAIL")
    assert "Content-Security-Policy" in messages(found, "WARN")


def test_slice_sheet(tmp_path):
    Image = pytest.importorskip("PIL.Image")
    slicer = load("slice_sheet")
    Image.new("RGB", (300, 200), "red").save(tmp_path / "s.png")
    out = slicer.slice_sheet(tmp_path / "s.png", tmp_path / "o", 3, 2, list("abcdef"), width=64)
    assert len(out) == 6 and Image.open(out[0]).size == (64, 48)
    tall = slicer.slice_sheet(tmp_path / "s.png", tmp_path / "c", 3, 1, list("abc"), width=64, contain=True)
    assert Image.open(tall[0]).size == (64, 48)
    with pytest.raises(ValueError):
        slicer.slice_sheet(tmp_path / "s.png", tmp_path / "o", 2, 1, ["a", "../b"])


def test_seo_files(tmp_path):
    import sys
    sys.path.insert(0, str(SCRIPTS))
    seo = load("seo_files")
    site(tmp_path, GOOD)
    (tmp_path / "private.html").write_text('<meta name="robots" content="noindex">', encoding="utf-8")
    assert seo.build(tmp_path, "https://x.example") == ["sitemap.xml", "robots.txt", "llms.txt"]
    sitemap = (tmp_path / "sitemap.xml").read_text()
    assert "<loc>https://x.example/</loc>" in sitemap and "about.html" in sitemap and "private" not in sitemap
    assert "Sitemap: https://x.example/sitemap.xml" in (tmp_path / "robots.txt").read_text()
    assert seo.build(tmp_path, "https://x.example") == []


def test_extract_tokens():
    tokens = load("extract_tokens")
    result = tokens.analyse('/* #000 */ #add{color:#FFF} a{color:#ffffff;border-radius:8px;font-family:"Inter",sans-serif;background:rgb(255, 0, 0)}')
    assert result["colours"] == [("#ffffff", 2), ("#ff0000", 1)]
    assert result["fonts"] == [("Inter", 1)] and result["radii"] == [("8px", 1)]


def test_broken_structured_data_fails(tmp_path):
    bad = GOOD.replace("</head>", '<script type="application/ld+json">{"a":1,}</script></head>')
    _, found = audit.audit_folder(site(tmp_path, bad), 300)
    assert "JSON-LD" in messages(found, "FAIL")


def test_skill_headers_are_valid_yaml():
    """An unquoted ': ' or ' #' in a description breaks strict YAML readers."""
    skills = sorted((Path(__file__).parents[1] / "skills").glob("*/SKILL.md"))
    assert skills
    for skill in skills:
        header = skill.read_text(encoding="utf-8").split("---")[1]
        for line in header.splitlines():
            key, _, value = line.partition(": ")
            if key == "description" and value[:1] not in ("'", '"', ">", "|"):
                assert ": " not in value and " #" not in value, skill.parent.name


def test_search_checks(tmp_path):
    bare = GOOD.replace('<link rel="canonical" href="https://x.example/">', "").replace(
        '<script type="application/ld+json">{"@type":"Organization","name":"Shop"}</script>', "")
    extra = bare.replace("</head>", '<script type="application/ld+json">{"@type":"BlogPosting","headline":"x"}</script>'
        '<script type="application/ld+json">{"@type":"FAQPage","mainEntity":[{"@type":"Question","name":"Is it hidden?"}]}</script></head>')
    _, found = audit.audit_folder(site(tmp_path, extra), 300)
    warned = messages(found, "WARN")
    assert "no canonical link" in warned
    assert "no author or date" in warned
    assert "not visible on the page" in warned
    assert "no Organization, LocalBusiness or WebSite" in warned
    (tmp_path / "ok").mkdir()
    graph = GOOD.replace('{"@type":"Organization","name":"Shop"}', '{"@graph":[{"@type":"WebSite","name":"Shop"}]}')
    _, found = audit.audit_folder(site(tmp_path / "ok", graph), 300)
    assert found == []


def test_ai_crawlers_and_indexnow(tmp_path):
    import sys
    sys.path.insert(0, str(SCRIPTS))
    seo = load("seo_files")
    site(tmp_path, GOOD)
    seo.build(tmp_path, "https://x.example", ai_crawlers="block-training")
    robots = (tmp_path / "robots.txt").read_text()
    assert "User-agent: GPTBot\nDisallow: /" in robots and "OAI-SearchBot" not in robots
    key, body = seo.indexnow(tmp_path, "https://x.example/", seo.collect(tmp_path, "https://x.example"))
    assert (tmp_path / f"{key}.txt").read_text() == key and body["host"] == "x.example"
    assert "https://x.example/" in body["urlList"]


def test_accessibility_floor_checks(tmp_path):
    zoom_blocked = GOOD.replace("initial-scale=1", "initial-scale=1, maximum-scale=1")
    root = site(tmp_path, zoom_blocked)
    (root / "style.css").write_text("a:focus{outline:none} .x{transition:all .3s}", encoding="utf-8")
    _, found = audit.audit_folder(root, 300)
    warned = messages(found, "WARN")
    assert "blocks pinch zoom" in warned and "focus outline" in warned and "prefers-reduced-motion" in warned
    (root / "style.css").write_text("a:focus-visible{outline:2px solid} .x{transition:all .3s}"
                                    "@media (prefers-reduced-motion:reduce){.x{transition:none}}", encoding="utf-8")
    _, found = audit.audit_folder(site(tmp_path, GOOD), 300)
    assert found == []


def serve(folder, handler=SimpleHTTPRequestHandler):
    class Quiet(handler):
        def log_message(self, *args):
            pass
    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    return server, f"http://127.0.0.1:{server.server_port}/"


def test_one_dead_file_does_not_stop_the_audit(tmp_path):
    class Hangs(SimpleHTTPRequestHandler):
        def do_GET(self):
            if "hang" in self.path:
                return self.connection.close()
            super().do_GET()
    site(tmp_path, GOOD.replace("</body>", '<script src="/hang.js"></script></body>'))
    server, url = serve(tmp_path, Hangs)
    try:
        pages, found = audit.audit_url(url, 10, 300)
    finally:
        server.shutdown()
    assert pages == 2 and "missing file (no answer)" in messages(found, "FAIL")


def test_home_page_is_counted_once():
    assert audit.page_address("https://a.example") == audit.page_address("https://a.example/#top") == "https://a.example/"
    assert audit.page_address("https://a.example/x?p=1#y") == "https://a.example/x?p=1"


def test_live_home_page_gets_the_home_checks(tmp_path):
    bare = GOOD.replace('{"@type":"Organization","name":"Shop"}', '{"@type":"Thing"}')
    (site(tmp_path, bare) / "style.css").write_text("a{transition:all .3s}", encoding="utf-8")
    (tmp_path / "index.html").write_text(bare.replace("</head>", '<link rel="stylesheet" href="style.css"></head>'), encoding="utf-8")
    server, url = serve(tmp_path)
    try:
        _, found = audit.audit_url(url, 10, 300, own_site=True)
    finally:
        server.shutdown()
    warned = messages(found, "WARN")
    assert "no Organization" in warned and "reduced-motion" in warned and "HTTPS" not in warned
    assert "file is missing" in warned and "answers 200" not in warned


def test_secrets_and_private_files(tmp_path):
    import base64
    claims = base64.urlsafe_b64encode(b'{"role":"service_role"}').decode().rstrip("=")
    key = "sk_" + "live_" + "a" * 24
    site(tmp_path, GOOD)
    (tmp_path / "app.js").write_text(f'const a="{key}", b="eyJhbGciOiJIUzI1NiJ9.{claims}.c2lnbmF0dXJl"', encoding="utf-8")
    (tmp_path / ".env").write_text("A=1", encoding="utf-8")
    _, found = audit.audit_folder(tmp_path, 300)
    failed = messages(found, "FAIL")
    assert "Stripe live secret key" in failed and "service_role" in failed and "private file" in failed
    assert key not in failed


def test_names_anchors_and_repeats(tmp_path):
    html = GOOD.replace("</body>", '<a href="/"><svg><title>Home</title></svg></a><button><svg></svg></button>'
                        '<a href="#gone">x</a><h3>Late</h3><i id="p"></i><img srcset="a.png 1x, nope.png 2x" src="a.png" alt="" width="1" height="1"></body>')
    site(tmp_path, html)
    (tmp_path / "copy.html").write_text(GOOD, encoding="utf-8")
    _, found = audit.audit_folder(tmp_path, 300)
    failed, warned = messages(found, "FAIL"), messages(found, "WARN")
    assert "button has no text" in failed and "a has no text" not in failed and "nope.png" in failed
    for text in ("#gone", "h1 to h3", "used more than once: p", "same title as 1 other"):
        assert text in warned


def test_clean_addresses_resolve(tmp_path):
    _, found = audit.audit_folder(site(tmp_path, GOOD.replace("about.html#x", "/about")), 300)
    assert found == []


def test_browser_check(tmp_path):
    pytest.importorskip("playwright")
    Image = pytest.importorskip("PIL.Image")
    browser = load("browser_check")
    Image.new("RGB", (200, 100), "red").save(tmp_path / "w.png")
    page = """<!doctype html><html lang="en"><head><title>x</title><meta name="viewport" content="width=device-width"><style>{}</style></head>
    <body><h1>Bread</h1><p class="p">Some words about bread</p><a class="a" href="/">Home</a><img src="w.png" alt="" class="i" width="200" height="100"></body></html>"""
    def run(css):
        (tmp_path / "index.html").write_text(page.format(css), encoding="utf-8")
        server, url = browser.serve(tmp_path)
        try:
            with __import__("playwright.sync_api", fromlist=["x"]).sync_playwright() as p:
                try:
                    b = browser.launch(p, None)
                except OSError:
                    pytest.skip("no browser on this machine")
                return browser.check(b, url, [360], 1, tmp_path / "shots")
        finally:
            server.shutdown()
    _, found, _, shots = run("a{display:inline-block;padding:12px}")
    assert found == [] and (tmp_path / "shots" / shots[0]).stat().st_size > 1000
    _, found, _, _ = run(".p{color:#aaa;width:700px} a{display:inline-block;font-size:10px} a:focus{outline:none} .i{width:100px;height:100px}")
    text = messages(found, "FAIL") + messages(found, "WARN")
    for part in ("scrolls sideways", "too faint", "stretched", "focus cannot be seen", "tap target", "smaller than 12px"):
        assert part in text, part


def test_recipes_run():
    import re
    import sqlite3
    text = (SCRIPTS.parent / "references" / "recipes.md").read_text(encoding="utf-8")
    sell, unique, once, recent = re.findall(r"```sql\n(.*?)```", text, re.S)
    db = sqlite3.connect(":memory:")
    db.executescript("CREATE TABLE products(id, stock); INSERT INTO products VALUES (1, 1);"
                     "CREATE TABLE bookings(staff_id, starts_at, status); CREATE TABLE webhook_events(id PRIMARY KEY); CREATE TABLE attempts(who, at);")
    assert [db.execute(sell, {"qty": 1, "id": 1}).rowcount for _ in range(2)] == [1, 0]
    db.execute(unique)
    book = "INSERT INTO bookings VALUES (1, '09:00', ?)"
    db.execute(book, ("cancelled",))
    db.execute(book, ("booked",))
    with pytest.raises(sqlite3.IntegrityError):
        db.execute(book, ("booked",))
    assert [db.execute(once, {"id": "e1"}).rowcount for _ in range(2)] == [1, 0]
    assert db.execute(recent, {"who": "a", "since": 0}).fetchone() == (0,)
    space = {}
    exec(re.search(r"```python\n(.*?)```", text, re.S).group(1), space)
    import hashlib
    import hmac
    good = hmac.new(b"k", b"body", hashlib.sha256).hexdigest()
    assert space["is_genuine"](b"body", good, "k") and not space["is_genuine"](b"body2", good, "k")


def test_every_named_file_exists():
    import re
    skill = SCRIPTS.parent
    for page in [*skill.rglob("*.md"), *(skill.parents[1] / "commands").glob("*.md")]:
        text = page.read_text(encoding="utf-8")
        for name in re.findall(r"(?<![\w/.-])((?:references|scripts|assets)/[\w-]+\.\w+)", text):
            assert (skill / name).exists(), f"{page.name}: {name}"
        if page.parent.name == "references":
            for name in re.findall(r"`([\w-]+\.md)`", text):
                assert (skill / "references" / name).exists() or name in {"brief.md", "decisions.md", "progress.md", "notes.md", "README.md", "SKILL.md", "THIRD_PARTY_NOTICES.md"}, f"{page.name}: {name}"


@pytest.fixture
def faulty_site():
    """A small live site with one planted fault for each thing the two live checks look for."""
    pages = {}

    class Handler(SimpleHTTPRequestHandler):
        def do_GET(self):
            soft = self.path.startswith("/page-that")
            body = pages.get(self.path)
            self.send_response(200 if body or soft else 404)
            self.send_header("Content-Type", "text/html")
            self.end_headers()
            self.wfile.write((body or "nothing here").encode())

        do_HEAD = do_GET

        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), Handler)
    base = f"http://127.0.0.1:{server.server_port}"
    pages["/sitemap.xml"] = "".join(f"<url><loc>{base}{p}</loc></url>" for p in ("/", "/a", "/dead"))
    pages["/a"] = "<title>Same</title><h1>A</h1>"
    pages["/"] = f"""<html><head><title>Same</title><link rel="canonical" href="{base}/other"><meta property="og:image" content="/og.png">
<style>#dot{{position:relative;width:30px;height:6px;padding:0;border:0;margin:60px}}#dot::after{{content:'';position:absolute;inset:-20px -8px}}</style></head>
<body style="margin:0"><header><button aria-expanded="false" style="width:20px;height:20px" onclick="let n=document.getElementById('m');n.hidden=false;setTimeout(()=>n.hidden=true,1200)">M</button></header>
<nav id="m" hidden><a href="/a">A</a><a href="/a?b">B</a></nav><h1>One</h1><h1>Two</h1><button id="dot" aria-label="Slide"></button>
<div style="width:700px">wide</div><div aria-hidden="true"><input name="trap"></div><a href="/gone">gone</a><a href="tel:+15550000000">call</a><a href="mailto:x@wrong.example">mail</a>
<p>Trusted by 500+ happy clients. We cannot guarantee a first page ranking. Now 20% off.</p></body></html>"""
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield base
    server.shutdown()


@pytest.fixture
def facts(tmp_path):
    path = tmp_path / "facts.json"
    path.write_text('{"phones": ["+1 555 123 4567"], "emails": ["hello@shop.example"], "watch": {"old discount": "20% off"}}', encoding="utf-8")
    return str(path)


def test_sweep_reads_the_whole_sitemap(faulty_site, facts, capsys):
    assert load("site_sweep").main([faulty_site, "--facts", facts]) == 1
    out = capsys.readouterr().out
    for text in ("/dead: page in the sitemap answered 404", "share image answered 404", "broken link (404)", "canonical link points at another",
                 "2 pages share one title", "2 h1 headings", "500+ happy clients", "old discount?"):
        assert text in out
    assert "ranking promise" not in out  # an honest "we cannot guarantee" is not a promise


def test_live_checks_work_in_a_subfolder_without_a_sitemap(tmp_path, capsys):
    (tmp_path / "sub").mkdir()
    site(tmp_path / "sub", GOOD)

    class Quiet(SimpleHTTPRequestHandler):
        def log_message(self, *args):
            pass

    server = ThreadingHTTPServer(("127.0.0.1", 0), partial(Quiet, directory=str(tmp_path)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    try:
        load("site_sweep").main([f"http://127.0.0.1:{server.server_port}/sub", "--max-external", "0"])
    finally:
        server.shutdown()
    out = capsys.readouterr().out
    assert "/sub/sitemap.xml: sitemap answered 404" in out and "site_sweep: 2 pages" in out


def test_sweep_explains_what_it_cannot_read(tmp_path, capsys):
    sweep = load("site_sweep")
    assert sweep.main(["http://127.0.0.1:9"]) == 2
    (tmp_path / "bad.json").write_text("[1]", encoding="utf-8")
    assert sweep.main(["http://127.0.0.1:9", "--facts", str(tmp_path / "bad.json")]) == 2


def test_use_check_acts_like_a_visitor(faulty_site, facts, tmp_path, capsys):
    pytest.importorskip("playwright")
    assert load("use_check").main([faulty_site, "--facts", facts, "--out", str(tmp_path / "s")]) == 1
    out = capsys.readouterr().out
    for text in ("scrolls sideways", "phone menu closes by itself", "answers 200 instead of 404", "wrong phone", "wrong email", "M 20x20"):
        assert text in out
    assert "Slide" not in out and "trap" not in out  # a large invisible press area counts, a hidden spam trap does not
