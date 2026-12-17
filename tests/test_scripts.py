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
<meta property="og:title" content="Shop"><meta property="og:image" content="a.png"><link rel="icon" href="a.png">
<link rel="canonical" href="https://x.test/"><script type="application/ld+json">{"@type":"Organization","name":"Shop"}</script>
</head><body><h1>Bread</h1><img src="a.png" alt="" width="1" height="1">
<label>Name <input name="n"></label><label for="p">Phone</label><input id="p">
<a href="about.html#x">About</a> <a href="mailto:a@b.c">Mail</a> <a href="https://example.com/x">Out</a></body></html>"""

BAD = """<html><head></head><body><h1>Elevate your mornings \U0001F680</h1><p>Lorem ipsum</p>
<img src="gone.png"><input name="q"><a href="missing.html">x</a></body></html>"""


def site(tmp_path, html):
    (tmp_path / "a.png").write_bytes(b"x")
    (tmp_path / "index.html").write_text(html, encoding="utf-8")
    (tmp_path / "about.html").write_text(GOOD, encoding="utf-8")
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
    assert seo.build(tmp_path, "https://x.test") == ["sitemap.xml", "robots.txt", "llms.txt"]
    sitemap = (tmp_path / "sitemap.xml").read_text()
    assert "<loc>https://x.test/</loc>" in sitemap and "about.html" in sitemap and "private" not in sitemap
    assert "Sitemap: https://x.test/sitemap.xml" in (tmp_path / "robots.txt").read_text()
    assert seo.build(tmp_path, "https://x.test") == []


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
    bare = GOOD.replace('<link rel="canonical" href="https://x.test/">', "").replace(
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
    seo.build(tmp_path, "https://x.test", ai_crawlers="block-training")
    robots = (tmp_path / "robots.txt").read_text()
    assert "User-agent: GPTBot\nDisallow: /" in robots and "OAI-SearchBot" not in robots
    key, body = seo.indexnow(tmp_path, "https://x.test/", seo.collect(tmp_path, "https://x.test"))
    assert (tmp_path / f"{key}.txt").read_text() == key and body["host"] == "x.test"
    assert "https://x.test/" in body["urlList"]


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
