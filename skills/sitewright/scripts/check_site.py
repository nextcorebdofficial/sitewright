#!/usr/bin/env python3
"""Check a whole site with one command: runs the four checks, sorts the findings, and compares with the last run.

  check_site.py https://example.com [--own-site] [--facts facts.json] [--paths contact,pricing]
  check_site.py ./dist

A live address gets site_audit, site_sweep, browser_check and use_check; a folder gets all but site_sweep. The report is
saved as .sitewright/check.md, so the next run can say what was fixed and what is new. .sitewright/facts.json is used if it exists.
If the site does not open, it says which step fails: name, connection, certificate or server.
Exit code: 1 if anything FAILs, 2 if a check could not run, 0 otherwise.
"""
import argparse
import datetime
import importlib.util
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import time
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import urlsplit

HERE = Path(__file__).parent
FINDING = re.compile(r"^(FAIL|WARN|READ)  (.*)$")
SUMMARY = re.compile(r"\d+ fail, \d+ warn")
TITLES = {"FAIL": "Must be fixed", "WARN": "Fix or explain", "READ": "A person has to judge"}
AGENT = "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/140.0 Safari/537.36"


def certificate_days(host, port):
    """Days until the certificate ends. Raises ssl.SSLError when browsers would refuse it."""
    with socket.create_connection((host, port), timeout=10) as raw:
        with ssl.create_default_context().wrap_socket(raw, server_hostname=host) as secure:
            return int((ssl.cert_time_to_seconds(secure.getpeercert()["notAfter"]) - datetime.datetime.now().timestamp()) // 86400)


def diagnose(url):
    """Walk the same steps a browser does. Returns (opens, findings)."""
    parts, found = urlsplit(url), []
    host, port = parts.hostname or "", parts.port or (443 if parts.scheme == "https" else 80)
    try:
        socket.getaddrinfo(host, port)
    except OSError:
        return False, [("FAIL", f"{host}: the name does not lead anywhere. Check the spelling, whether the domain has expired, and its DNS records")]
    try:
        socket.create_connection((host, port), timeout=10).close()
    except OSError as error:
        return False, [("FAIL", f"{host}: the name works but nothing answers on port {port} ({error}). The server is off, blocked, or the DNS record points at an old address. Try another network too")]
    if parts.scheme == "https":
        try:
            days = certificate_days(host, port)
            if days < 14:
                found.append(("WARN", f"{host}: the HTTPS certificate ends in {days} day(s); check that it renews itself"))
        except ssl.SSLCertVerificationError as error:
            found.append(("WARN", f"{host}: this computer does not accept the HTTPS certificate ({error.verify_message}); open the site in a browser to see if visitors get a warning"))
        except OSError as error:
            found.append(("WARN", f"{host}: the secure connection failed ({error})"))
    try:
        with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": AGENT}), timeout=25) as answer:
            answer.read(1000)
        return True, found
    except urllib.error.HTTPError as error:
        hint = {401: "it asks for a password", 403: "it refuses this visitor, or a firewall blocks scripts", 404: "the server runs but has no page here; look at the last deploy",
                429: "it limits visitors who ask too often", 500: "the site's own code crashed; read the server log", 502: "the app behind the web server is not running",
                503: "it is overloaded, paused or in maintenance; check the hosting plan's limits", 504: "the app is too slow to answer"}.get(error.code, "read the server log")
        return False, found + [("FAIL", f"{url}: the server answers {error.code}: {hint}")]
    except (OSError, ValueError) as error:
        return False, found + [("FAIL", f"{url}: connected, but no usable answer ({error})")]


def run(name, *arguments):
    """Returns (name, findings, summary line, reason it could not run)."""
    began = time.monotonic()
    try:
        done = subprocess.run([sys.executable, str(HERE / f"{name}.py"), *arguments], capture_output=True, text=True,
                              encoding="utf-8", errors="replace", timeout=900, env={**os.environ, "PYTHONIOENCODING": "utf-8"})
    except subprocess.TimeoutExpired:
        return name, [], "", "took longer than 15 minutes"
    lines, took = done.stdout.splitlines(), f" ({time.monotonic() - began:.0f}s)"
    found = [m.groups() for m in map(FINDING.match, lines) if m]
    summary = next((line for line in lines if SUMMARY.search(line) and not FINDING.match(line)), "")
    if done.returncode not in (0, 1) or not summary:
        return name, found, "", (done.stderr.strip().splitlines() or ["stopped without a reason"])[-1][:200]
    summary = summary.removeprefix(name + ": ").split(" Screenshots:")[0]
    scope = next((" - " + line.strip() for line in lines if "Not checked:" in line), "")  # what nobody looked at belongs in the report
    return name, found, summary + took + scope, ""


def serve(folder):
    spec = importlib.util.spec_from_file_location("browser_check", HERE / "browser_check.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module.serve(folder)


def same(finding):
    """A finding keeps its identity when only a measured number or the local port changes."""
    return re.sub(r"\d+(?:\.\d+)?", "#", finding)


def report(target, results, before):
    found, told = {level: [] for level in TITLES}, set()
    for name, findings, _, _ in results:
        for level, text in findings:
            address = re.search(r"https?://\S+$", text) if level == "FAIL" and "404" in text else None
            if address and address[0] in told:
                continue  # two checks met the same dead address; say it once
            told.add(address[0] if address else "")
            found[level].append((name, text))
    lines = [f"# Check of {target}", "", f"{datetime.datetime.now():%Y-%m-%d %H:%M}", ""]
    lines += [f"- {name}: {summary or 'COULD NOT RUN: ' + reason}" for name, _, summary, reason in results]
    if before:
        # A check that did not run this time says nothing about whether its old findings are fixed.
        ran = {name for name, _, _, reason in results if not reason}
        old = {(n, same(t)): t for n, l, t in before if l != "READ" and n in ran}
        new = {(n, same(t)): t for l in ("FAIL", "WARN") for n, t in found[l] if n in {n for n, _, _ in before} or l == "FAIL"}
        gone, fresh = [old[k] for k in old if k not in new], [new[k] for k in new if k not in old]
        lines += ["", f"Since the last check: {len(gone)} gone, {len(fresh)} new"]
        lines += [f"- gone: {t}" for t in gone[:20]] + [f"- new: {t}" for t in fresh[:20]]
    for level, title in TITLES.items():
        if found[level]:
            lines += ["", f"## {level}: {title} ({len(found[level])})", ""] + [f"- [{name}] {text}" for name, text in found[level]]
    return "\n".join(lines) + "\n", [(n, l, t) for l in found for n, t in found[l]]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("target", help="http(s) address, or a folder with built HTML")
    parser.add_argument("--own-site", action="store_true", help="the owner asked for this check: also look for leaked files")
    parser.add_argument("--facts", help="JSON file with the owner's facts (default: .sitewright/facts.json if it exists)")
    parser.add_argument("--paths", default="", help="pages to use like a visitor, such as contact,pricing (default: chosen from the home page)")
    parser.add_argument("--out", default=".sitewright", help="folder for the report and screenshots")
    args = parser.parse_args(argv)
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    out, live = Path(args.out), args.target.startswith(("http://", "https://"))
    facts = args.facts or next((str(p) for p in [Path(".sitewright/facts.json")] if p.exists()), "")
    with_facts = ["--facts", facts] if facts else []
    server, address = None, args.target
    if not live:
        if not (Path(args.target) / "index.html").is_file():
            hint = f"; for a live site write https://{args.target}" if re.match(r"[\w-]+(\.[\w-]+)+(/|$)", args.target) and not Path(args.target).exists() else ""
            print(f"Cannot check: no index.html in {args.target}{hint}. For an app without built pages, start it and give its local address", file=sys.stderr)
            return 2
        server, address = serve(Path(args.target).resolve())
    out.mkdir(parents=True, exist_ok=True)
    try:
        opens, first = diagnose(address)
        results = [("connection", first, f"{'opens' if opens else 'does not open'}: {sum(l == 'FAIL' for l, _ in first)} fail, {sum(l == 'WARN' for l, _ in first)} warn", "")]
        if opens:
            visitor = ["--out", str(out / "screens"), *with_facts, *(["--paths", args.paths] if args.paths else [])]
            quick = [("site_audit", args.target, *(["--own-site"] if args.own_site and live else []))]
            if live:
                quick.append(("site_sweep", args.target, *with_facts))
            with ThreadPoolExecutor(2) as pool:
                results += pool.map(lambda job: run(*job), quick)
            # One browser at a time: two at once spoil the speed numbers.
            results.append(run("browser_check", address, "--out", str(out / "screens")))
            results.append(run("use_check", address, *visitor))
    finally:
        if server:
            server.shutdown()
    saved, before = out / "check.json", []
    try:
        last = json.loads(saved.read_text(encoding="utf-8"))
        before = last["findings"] if last["target"] == args.target else []
    except (OSError, ValueError, KeyError, TypeError):
        pass
    text, findings = report(args.target, results, before)
    if opens:  # an outage must not wipe the list the next run compares with
        saved.write_text(json.dumps({"target": args.target, "findings": findings}, indent=1, ensure_ascii=False), encoding="utf-8")
    (out / "check.md").write_text(text, encoding="utf-8")
    print(text)
    print(f"Saved: {out / 'check.md'}. Open the pictures in {out / 'screens'} before judging the look.")
    if any(level == "FAIL" for _, level, _ in findings):
        return 1
    return 2 if any(reason for *_, reason in results) else 0


if __name__ == "__main__":
    sys.exit(main())
