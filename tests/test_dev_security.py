"""Tests for the dev-security scripts. Run: python3 -m unittest discover tests"""
import http.server
import json
import os
import subprocess
import sys
import tempfile
import threading
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent.parent / "dev-security" / "scripts"
BACKEND = [f"B{n:02d}" for n in range(1, 16)]
FRONTEND = [f"F{n:02d}" for n in range(1, 16)]
FINDING = {
    "title": "Orders can be read by anyone logged in", "kind": "security", "severity": "high",
    "confidence": "high", "file": "server.js", "line": 46, "evidence": "no owner check",
    "impact": "Other people's orders are visible", "fix": "Check the owner",
}


def run(script, *args, stdin=None):
    env = {k: v for k, v in os.environ.items() if k != "DEV_SECURITY_BOARD"}
    return subprocess.run([sys.executable, str(SCRIPTS / script), *args],
                          input=stdin, capture_output=True, text=True, env=env)


class BoardCase(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.project = Path(self.temp.name) / "my site"
        self.project.mkdir()
        self.board = Path(self.ok("board.py", "init", "--target", str(self.project), with_board=False).strip())

    def ok(self, script, *args, stdin=None, with_board=True):
        result = run(script, *args, *(["--board", str(self.board)] if with_board else []), stdin=stdin)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout

    def refused(self, script, *args, stdin=None):
        result = run(script, *args, "--board", str(self.board), stdin=stdin)
        self.assertNotEqual(result.returncode, 0, result.stdout)
        self.assertNotIn("Traceback", result.stderr)
        return result.stderr

    def post(self, agent, **changes):
        out = self.ok("board.py", "finding", agent, stdin=json.dumps({**FINDING, **changes}))
        return out.split()[1]

    def review(self, finding, by, verdict, *extra):
        return self.ok("board.py", "review", finding, "--by", by, "--verdict", verdict, "--reason", "checked it", *extra)

    def states(self):
        self.ok("board.py", "report")
        return {f["id"]: f for f in json.loads((self.board / "findings.json").read_text())}


class Roles(BoardCase):
    def test_fifteen_backend_and_fifteen_frontend_jobs(self):
        roles = [line.split()[0] for line in self.ok("board.py", "roles").splitlines()]
        self.assertEqual(roles, BACKEND + FRONTEND)

    def test_every_brief_is_ready_to_use(self):
        briefs = set()
        for agent in BACKEND + FRONTEND:
            brief = self.ok("board.py", "brief", agent)
            self.assertIn(f"finding {agent} <<", brief)
            self.assertIn(f"inbox {agent}`", brief)
            self.assertNotIn("BOARD finding", brief)
            self.assertIn("**Job:**", brief)
            briefs.add(brief)
        self.assertEqual(len(briefs), 30)

    def test_results_are_hidden_from_git(self):
        self.assertEqual((self.project / ".dev-security" / ".gitignore").read_text(), "*\n")


class Coordination(BoardCase):
    def test_thirty_agents_can_post_at_once(self):
        with ThreadPoolExecutor(30) as pool:
            ids = list(pool.map(self.post, (BACKEND + FRONTEND) * 3))
        self.assertEqual(len(set(ids)), 90)
        self.assertEqual(len(self.states()), 90)

    def test_lead_reaches_its_owner_and_only_they_close_it(self):
        self.ok("board.py", "lead", "F07", "--to", "B05", "--note", "Is the role checked?")
        self.assertIn("Is the role checked?", self.ok("board.py", "inbox", "B05"))
        self.assertIn("belongs to B05", self.refused("board.py", "close", "F07-L1", "--by", "B04", "--outcome", "x"))
        self.ok("board.py", "close", "F07-L1", "--by", "B05", "--outcome", "Real")
        self.assertIn("empty", self.ok("board.py", "inbox", "B05"))

    def test_nearby_finding_is_pointed_out(self):
        self.post("B04")
        out = self.ok("board.py", "finding", "F07", stdin=json.dumps({**FINDING, "line": 50}))
        self.assertIn("B04-1 is close by", out)

    def test_bad_findings_are_refused(self):
        self.assertIn("missing: fix", self.refused("board.py", "finding", "B04", stdin=json.dumps({**FINDING, "fix": " "})))
        self.assertIn("severity must be", self.refused("board.py", "finding", "B04", stdin=json.dumps({**FINDING, "severity": "huge"})))
        self.assertIn("valid JSON", self.refused("board.py", "finding", "B04", stdin="nope"))
        self.assertIn("no agent", self.refused("board.py", "finding", "B99", stdin=json.dumps(FINDING)))

    def test_secret_values_are_hidden(self):
        samples = ["AKIA" + "A" * 16, "ghp_" + "a" * 36, "hunter2hunter2", "correcthorse"]
        self.post("B10", evidence=f"{samples[0]} {samples[1]} password = \"{samples[2]}\" postgres://app:{samples[3]}@db/x")
        self.post("B10", evidence="process.env.JWT_SECRET || 'shop-dev-secret'")
        stored = "".join(p.read_text() for p in (self.board / "entries").glob("*.json"))
        for value in samples + ["shop-dev-secret"]:
            self.assertNotIn(value, stored)


class CrossCheck(BoardCase):
    def test_nobody_checks_their_own_finding(self):
        self.post("B04")
        self.assertIn("own finding", self.refused(
            "board.py", "review", "B04-1", "--by", "B04", "--verdict", "confirmed", "--reason", "x"))

    def test_serious_findings_get_both_teams_and_the_load_is_shared(self):
        for agent in BACKEND + FRONTEND:
            self.ok("board.py", "start", agent)
        for agent in BACKEND:
            self.post(agent, severity="high")
            self.post(agent, severity="low")
        self.ok("board.py", "assign")
        self.ok("board.py", "assign")  # running it twice must not add more
        pairs = [json.loads(p.read_text()) for p in (self.board / "entries").glob("assign-*.json")]
        self.assertEqual(len(pairs), 45)
        for pair in pairs:
            self.assertNotEqual(pair["finding"][:3], pair["reviewer"])
        high = [p["reviewer"][0] for p in pairs if p["finding"] == "B01-1"]
        self.assertEqual(sorted(high), ["B", "F"])
        load = [sum(p["reviewer"] == a for p in pairs) for a in BACKEND]
        self.assertLessEqual(max(load) - min(load), 1)

    def test_one_team_run_stays_one_team(self):
        for agent in FRONTEND:
            self.ok("board.py", "start", agent)
        self.post("F01")
        self.ok("board.py", "assign")
        reviewers = [json.loads(p.read_text())["reviewer"] for p in (self.board / "entries").glob("assign-*.json")]
        self.assertTrue(reviewers and all(r in FRONTEND and r != "F01" for r in reviewers))

    def test_verdicts(self):
        for agent in ("B01", "B02", "B03", "B04", "B05"):
            self.post(agent)
        self.review("B01-1", "F01", "confirmed", "--severity", "medium")
        self.review("B02-1", "F01", "rejected")
        self.review("B03-1", "F01", "confirmed")
        self.review("B03-1", "F02", "rejected")
        self.review("B04-1", "F01", "duplicate", "--of", "B01-1")
        found = self.states()
        self.assertEqual([found[f"B0{n}-1"]["state"] for n in range(1, 6)],
                         ["confirmed", "rejected", "disputed", "duplicate", "unchecked"])
        self.assertEqual(found["B01-1"]["final_severity"], "medium")

    def test_two_findings_marked_as_each_others_repeat_dont_both_vanish(self):
        self.post("B04"), self.post("F07")
        self.review("B04-1", "F01", "duplicate", "--of", "F07-1")
        self.review("F07-1", "B01", "duplicate", "--of", "B04-1")
        states = [f["state"] for f in self.states().values()]
        self.assertEqual(sorted(states), ["duplicate", "unchecked"])

    def test_repeat_of_a_rejected_finding_stays_visible(self):
        self.post("B04"), self.post("F07")
        self.review("B04-1", "F01", "rejected")
        self.review("F07-1", "B01", "duplicate", "--of", "B04-1")
        self.assertEqual(self.states()["F07-1"]["state"], "disputed")


class Report(BoardCase):
    def test_gaps_are_stated(self):
        self.ok("board.py", "done", "B01", "--checked", "All routes", "--skipped", "No staging site")
        self.ok("board.py", "lead", "F07", "--to", "B05", "--note", "Never answered")
        self.ok("board.py", "report")
        text = (self.board / "report.md").read_text()
        self.assertIn("**Agents that finished:** 1 of 30", text)
        self.assertIn("No staging site", text)
        self.assertIn("Never answered", text)
        self.assertIn("**Not fully checked:** B02", text)

    def test_text_from_the_site_cant_break_the_report(self):
        self.post("F01", title="<img src=x onerror=alert(1)> [click](http://bad.example)", evidence="```\n# fake heading\n```")
        self.ok("board.py", "report")
        text = (self.board / "report.md").read_text()
        self.assertNotIn("<img", text.replace("\\<img", ""))
        self.assertNotIn("[click](", text)
        self.assertIn("````text", text)


class Site(http.server.BaseHTTPRequestHandler):
    catch_all = False
    hits = []

    def do_GET(self):
        type(self).hits.append(self.path)
        pages = {
            "/": b'<script src="/app.js"></script><script src="https://cdn.example/x.js"></script><img src="http://old.example/a.png">',
            "/app.js": b"let a=1\n//# sourceMappingURL=app.js.map",
            "/.env": b"DB_PASSWORD=do-not-save-me\n",
        }
        if self.path == "/away":
            self.send_response(302)
            self.send_header("Location", "https://elsewhere.example/")
            self.end_headers()
            return
        body = pages["/"] if self.catch_all else pages.get(self.path)
        self.send_response(200 if body else 404)
        if self.path == "/":
            self.send_header("Set-Cookie", "session=private-value; Path=/; HttpOnly")
            self.send_header("X-Powered-By", "Express")
        self.end_headers()
        self.wfile.write(body or b"")

    def log_message(self, *args):
        pass


class Snapshot(BoardCase):
    def serve(self, catch_all=False):
        handler = type("Handler", (Site,), {"catch_all": catch_all, "hits": []})
        server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
        threading.Thread(target=server.serve_forever, daemon=True).start()
        self.addCleanup(server.server_close)
        self.addCleanup(server.shutdown)
        return f"http://127.0.0.1:{server.server_port}", handler

    def summary(self):
        return json.loads((self.board / "snapshot" / "summary.json").read_text())

    def test_needs_permission(self):
        url, handler = self.serve()
        self.assertIn("own or may test", self.refused("snapshot.py", url))
        self.assertEqual(handler.hits, [])

    def test_plain_snapshot_is_small_and_keeps_no_cookie_values(self):
        url, handler = self.serve()
        self.ok("snapshot.py", url + "/", "--i-have-permission")
        self.assertEqual(handler.hits, ["/", "/app.js"])
        data = self.summary()
        self.assertEqual(data["cookies"], [{"name": "session", "httponly": True, "secure": False, "samesite": "not set"}])
        self.assertNotIn("private-value", json.dumps(data))
        self.assertEqual(data["headers"]["content-security-policy"], "not set")
        self.assertEqual(data["insecure_resources"], ["http://old.example/a.png"])
        self.assertTrue(data["scripts"][0]["source_map_listed"])
        self.assertFalse(data["scripts"][1]["own"])

    def test_exposed_file_is_reported_without_its_contents(self):
        url, _ = self.serve()
        out = self.ok("snapshot.py", url, "--i-have-permission", "--exposed-files")
        self.assertIn("EXPOSED: /.env ", out)
        saved = b"".join(p.read_bytes() for p in (self.board / "snapshot").iterdir())
        self.assertNotIn(b"do-not-save-me", saved)

    def test_site_that_answers_everything_with_its_home_page_isnt_a_false_alarm(self):
        url, _ = self.serve(catch_all=True)
        self.assertNotIn("EXPOSED", self.ok("snapshot.py", url, "--i-have-permission", "--exposed-files"))

    def test_redirect_off_the_site_isnt_followed(self):
        url, _ = self.serve()
        self.ok("snapshot.py", url + "/away", "--i-have-permission")
        self.assertIn("leaves the site", json.dumps(self.summary()["redirects"]))

    def test_exposed_files_on_a_live_site_need_proof(self):
        sys.path.insert(0, str(SCRIPTS))
        import snapshot
        self.assertTrue(snapshot.is_local("localhost"))
        for host in ("example.com", "localhost.example.com", "127.0.0.1.example.com"):
            self.assertFalse(snapshot.is_local(host))
        with self.assertRaises(SystemExit):
            snapshot.prove_ownership("http://example.com", self.board)  # stops before any request
        self.ok("snapshot.py", "--new-proof")
        url, _ = self.serve(catch_all=True)
        with self.assertRaises(SystemExit):
            snapshot.prove_ownership(url, self.board)


if __name__ == "__main__":
    unittest.main()
