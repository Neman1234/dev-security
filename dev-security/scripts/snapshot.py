#!/usr/bin/env python3
"""Take one gentle snapshot of a live site for the dev-security agents to share.

Normal use makes a few ordinary GET requests, like one person opening the page:
the page you name, its own scripts, and the http:// version. It saves what came
back in the board's snapshot/ folder so that 30 agents don't each visit the site.

Checking for exposed files (/.env, /.git and so on) goes further than opening a
page, so on a live site it needs proof that the site is yours:

  1. snapshot.py --board BOARD --new-proof
     prints a code and where to put it.
  2. Publish the code at https://your-site/.well-known/dev-security.txt
  3. snapshot.py https://your-site --board BOARD --i-have-permission --exposed-files

Sites on your own computer (localhost, 127.0.0.1) don't need the proof.
Standard library only.
"""
import argparse
import json
import re
import secrets
import sys
import time
import urllib.error
import urllib.request
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urljoin, urlsplit

AGENT = "dev-security-snapshot/1.0 (owner-requested check)"
PAUSE = 0.5
MAX_SCRIPTS = 10
MAX_BYTES = 3_000_000
MAX_REDIRECTS = 5
PROOF_PATH = "/.well-known/dev-security.txt"
WATCHED_HEADERS = [
    "content-security-policy", "strict-transport-security", "x-content-type-options",
    "x-frame-options", "referrer-policy", "permissions-policy", "cache-control",
    "access-control-allow-origin", "access-control-allow-credentials",
    "server", "x-powered-by",
]
# path, what a real one looks like. The check is on content, because many sites
# answer every address with their home page.
EXPOSED_FILES = [
    ("/.env", rb"(?m)^\s*(?:export\s+)?[A-Z][A-Z0-9_]+\s*="),
    ("/.env.local", rb"(?m)^\s*(?:export\s+)?[A-Z][A-Z0-9_]+\s*="),
    ("/.env.production", rb"(?m)^\s*(?:export\s+)?[A-Z][A-Z0-9_]+\s*="),
    ("/.git/HEAD", rb"^(?:ref: refs/|[0-9a-f]{40}\s*$)"),
    ("/.DS_Store", rb"^\x00\x00\x00\x01Bud1"),
    ("/phpinfo.php", rb"phpinfo\(\)|PHP Version"),
    ("/server-status", rb"Apache Server Status"),
]


def fail(message):
    sys.exit("snapshot: " + message)


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


OPENER = urllib.request.build_opener(NoRedirect)


def is_local(host):
    return host in ("localhost", "127.0.0.1", "::1") or host.endswith(".localhost")


def same_site(host, other):
    bare = lambda h: h[4:] if h.startswith("www.") else h
    return bare(host) == bare(other)


def get(url, limit=MAX_BYTES):
    """One GET, no redirects followed. Returns (status, headers, body)."""
    time.sleep(PAUSE)
    request = urllib.request.Request(url, headers={"User-Agent": AGENT})
    try:
        response = OPENER.open(request, timeout=15)
    except urllib.error.HTTPError as error:
        response = error
    with response:
        return response.status, response.headers, response.read(limit)


def open_page(url, host):
    """Follow redirects, but only within the site. Returns the trail and the last response."""
    trail = []
    for _ in range(MAX_REDIRECTS + 1):
        status, headers, body = get(url)
        trail.append({"url": url, "status": status})
        target = headers.get("Location")
        if status not in (301, 302, 303, 307, 308) or not target:
            return trail, url, status, headers, body
        url = urljoin(url, target)
        parts = urlsplit(url)
        if parts.scheme not in ("http", "https") or not same_site(host, parts.hostname or ""):
            trail.append({"url": url, "status": "not followed: leaves the site"})
            return trail, trail[-2]["url"], status, headers, body
    fail("too many redirects.")


def describe_cookies(headers):
    cookies = []
    for raw in headers.get_all("Set-Cookie") or []:
        first, *rest = [part.strip() for part in raw.split(";")]
        flags = {part.partition("=")[0].lower(): part.partition("=")[2] for part in rest}
        cookies.append({
            "name": first.partition("=")[0],  # never keep the value
            "httponly": "httponly" in flags,
            "secure": "secure" in flags,
            "samesite": flags.get("samesite") or "not set",
        })
    return cookies


class PageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts, self.insecure, self.iframes = [], [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        source = attrs.get("src") or (attrs.get("href") if tag == "link" else None)
        if source and source.startswith("http://"):
            self.insecure.append(source)
        if tag == "script" and source:
            self.scripts.append({"src": source, "integrity": bool(attrs.get("integrity"))})
        if tag == "iframe" and source:
            self.iframes.append({"src": source, "sandbox": attrs.get("sandbox")})


def prove_ownership(origin, board):
    proof_file = board / "owner-proof.txt"
    if not proof_file.is_file():
        fail("no proof code yet. Run this with --new-proof first (see --help).")
    status, _, body = get(origin + PROOF_PATH, limit=1000)
    if status != 200 or body.decode("utf-8", "replace").strip() != proof_file.read_text().strip():
        fail(f"{origin}{PROOF_PATH} doesn't contain the code from {proof_file}. Exposed files weren't checked.")


def check_exposed(origin):
    results = []
    for path, signature in EXPOSED_FILES:
        try:
            status, _, body = get(origin + path, limit=2000)
            exposed = status == 200 and bool(re.search(signature, body))
            results.append({"path": path, "status": status, "exposed": exposed})  # contents aren't kept
        except (urllib.error.URLError, OSError) as error:
            results.append({"path": path, "status": f"failed: {error}", "exposed": False})
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("url", nargs="?")
    parser.add_argument("--board", required=True, help="board folder printed by board.py init")
    parser.add_argument("--i-have-permission", action="store_true",
                        help="the user has said the site is theirs or that they may test it")
    parser.add_argument("--exposed-files", action="store_true", help="also look for exposed files (needs proof)")
    parser.add_argument("--new-proof", action="store_true", help="make a proof-of-ownership code")
    args = parser.parse_args()

    board = Path(args.board).expanduser().resolve()
    if not (board / "scope.json").is_file():
        fail(f"no board at {board}. Run `board.py init` first.")
    if args.new_proof:
        proof_file = board / "owner-proof.txt"
        if not proof_file.exists():
            proof_file.write_text("dev-security-" + secrets.token_hex(16) + "\n", encoding="utf-8")
        print(f"Publish this one line at {PROOF_PATH} on your site:\n{proof_file.read_text().strip()}")
        return
    if not args.url:
        fail("give the address of the site.")
    if not args.i_have_permission:
        fail("only for a site you own or may test. Once the user has confirmed that, add --i-have-permission.")
    parts = urlsplit(args.url)
    host = parts.hostname or ""
    if parts.scheme not in ("http", "https") or not host:
        fail("the address must start with http:// or https://")
    if parts.username or parts.password:
        fail("leave logins out of the address.")

    out = board / "snapshot"
    out.mkdir(exist_ok=True)
    try:
        trail, final_url, status, headers, body = open_page(args.url, host)
    except (urllib.error.URLError, OSError) as error:
        fail(f"couldn't open {args.url}: {error}")
    page = PageParser()
    page.feed(body.decode("utf-8", "replace"))
    (out / "page.html").write_bytes(body)

    final = urlsplit(final_url)
    origin = f"{final.scheme}://{final.netloc}"
    summary = {
        "requested": args.url, "final": final_url, "status": status, "redirects": trail,
        "headers": {name: headers.get(name) or "not set" for name in WATCHED_HEADERS},
        "cookies": describe_cookies(headers),
        "insecure_resources": page.insecure, "iframes": page.iframes, "scripts": [],
    }

    fetched = 0
    for script in page.scripts:
        address = urljoin(final_url, script["src"])
        target = urlsplit(address)
        own = same_site(final.hostname, target.hostname or "") and target.scheme in ("http", "https")
        entry = {"url": address, "own": own, "integrity": script["integrity"]}
        if own and fetched < MAX_SCRIPTS:
            fetched += 1
            try:
                code, _, content = get(address)
                name = f"script-{fetched:02d}.js"
                (out / name).write_bytes(content)
                marker = re.search(rb"sourceMappingURL=(\S+)", content[-2000:])
                entry.update(status=code, saved_as=name, source_map_listed=bool(marker))
            except (urllib.error.URLError, OSError) as error:
                entry["status"] = f"failed: {error}"
        summary["scripts"].append(entry)

    if final.scheme == "https" and not is_local(host):
        try:
            code, plain_headers, _ = get(f"http://{final.hostname}/", limit=1000)
            target = plain_headers.get("Location") or ""
            summary["http_goes_to_https"] = code in (301, 302, 307, 308) and target.startswith("https://")
        except (urllib.error.URLError, OSError) as error:
            summary["http_goes_to_https"] = f"not checked: {error}"

    if args.exposed_files:
        if not is_local(final.hostname):
            prove_ownership(origin, board)
        summary["exposed_files"] = check_exposed(origin)

    (out / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"saved to {out}")
    print(f"page status {status}, {fetched} of the site's own scripts saved")
    for item in summary.get("exposed_files", []):
        if item["exposed"]:
            print(f"EXPOSED: {item['path']} (contents not saved)")


if __name__ == "__main__":
    main()
