#!/usr/bin/env python3
"""Shared board that the dev-security agents use to coordinate.

Every entry is its own small JSON file, written under a name only one agent can
claim, so 30 agents can post at the same time without overwriting each other.
Standard library only. Run `board.py --help` for the commands.
"""
import argparse
import json
import os
import re
import sys
import time
from datetime import datetime
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parent.parent
SEVERITIES = ["critical", "high", "medium", "low"]
KINDS = ["security", "glitch"]
CONFIDENCE = ["high", "medium", "low"]
VERDICTS = ["confirmed", "rejected", "duplicate", "unsure"]
REQUIRED = ["title", "kind", "severity", "file", "evidence", "impact", "fix"]

# Agents are told to leave secret values out. This is the safety net.
SECRET_PATTERNS = [
    re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?(?:-----END [A-Z ]*PRIVATE KEY-----|$)", re.S),
    re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b"),
    re.compile(r"\bgh[pousr]_[A-Za-z0-9]{20,}\b"),
    re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"),
    re.compile(r"\b(?:sk|rk)_(?:live|test)_[A-Za-z0-9]{8,}\b"),
    re.compile(r"\bwhsec_[A-Za-z0-9+/=]{8,}"),
    re.compile(r"\bsk-[A-Za-z0-9_-]{16,}"),
    re.compile(r"\bxox[abeprs]-[A-Za-z0-9-]{10,}"),
    re.compile(r"\bAIza[0-9A-Za-z_-]{30,}"),
    re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}"),
]
URL_PASSWORD = re.compile(r"(\b[a-z][a-z0-9+.-]*://[^\s:/@]*:)([^\s@/]+)(@)", re.I)
ASSIGNED_SECRET = re.compile(
    r"((?:password|passwd|pwd|secret|token|api[_-]?key|private[_-]?key)[\"']?\s*(?::|=|\|\|)\s*)([\"'])([^\"'\n]{6,})\2",
    re.I,
)


def fail(message):
    sys.exit("board: " + message)


def mask(text):
    for pattern in SECRET_PATTERNS:
        text = pattern.sub("[secret hidden]", text)
    text = URL_PASSWORD.sub(r"\1[secret hidden]\3", text)
    return ASSIGNED_SECRET.sub(r"\1\2[secret hidden]\2", text)


# ---------- agent jobs ----------

def load_roles():
    roles = {}
    for name in ("backend-agents.md", "frontend-agents.md"):
        text = (SKILL_DIR / "references" / name).read_text(encoding="utf-8")
        for part in re.split(r"(?m)^(?=## [BF]\d\d · )", text)[1:]:
            heading, _, body = part.partition("\n")
            role_id, _, title = heading[3:].partition(" · ")
            roles[role_id] = {"name": title.strip(), "body": body.strip()}
    return roles


def check_agent(agent, roles):
    agent = agent.upper()
    if agent not in roles:
        fail(f"no agent called {agent}. Use B01 to B15 or F01 to F15.")
    return agent


def team(agent):
    return agent[0]


# ---------- storage ----------

class Board:
    def __init__(self, path):
        if not path:
            fail("say which board with --board, or set DEV_SECURITY_BOARD.")
        self.path = Path(path).expanduser().resolve()
        if not (self.path / "scope.json").is_file():
            fail(f"no board at {self.path}. Run `board.py init` first.")
        self.entries = self.path / "entries"

    def scope(self):
        return json.loads((self.path / "scope.json").read_text(encoding="utf-8"))

    def write(self, name, data, replace=False):
        """Write one entry. Returns False if the name is taken."""
        data = dict(data, at=datetime.now().astimezone().isoformat(timespec="seconds"))
        target = self.entries / (name + ".json")
        temp = self.entries / f".{name}.{os.getpid()}.{time.time_ns()}.tmp"
        temp.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
        try:
            if replace:
                os.replace(temp, target)
                return True
            try:
                os.link(temp, target)  # appears complete, and fails if taken
            except FileExistsError:
                return False
            except OSError:  # file system without hard links
                try:
                    with open(target, "x", encoding="utf-8") as handle:
                        handle.write(temp.read_text(encoding="utf-8"))
                except FileExistsError:
                    return False
            return True
        finally:
            if temp.exists():
                temp.unlink()

    def write_numbered(self, kind, prefix, data):
        number = 1
        while True:
            entry_id = f"{prefix}{number}"
            if self.write(f"{kind}-{entry_id}", dict(data, id=entry_id)):
                return entry_id
            number += 1

    def read(self, kind):
        items = []
        for path in self.entries.glob(kind + "-*.json"):
            try:
                items.append(json.loads(path.read_text(encoding="utf-8")))
            except (json.JSONDecodeError, OSError):
                print(f"board: skipped unreadable entry {path.name}", file=sys.stderr)
        return items

    def get(self, kind, entry_id):
        path = self.entries / f"{kind}-{entry_id}.json"
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None


def natural(entry_id):
    return [int(p) if p.isdigit() else p for p in re.split(r"(\d+)", entry_id)]


def place(item):
    line = item.get("line")
    return f"{item['file']}:{line}" if line else item["file"]


# ---------- working out where each finding stands ----------

def duplicate_root(finding_id, duplicate_of):
    """Follow duplicate links to the finding that should be kept."""
    seen = [finding_id]
    while seen[-1] in duplicate_of:
        following = duplicate_of[seen[-1]]
        if following in seen:  # two findings point at each other: keep the first
            return min(seen[seen.index(following):], key=natural)
        seen.append(following)
    return seen[-1]


def judged_findings(board):
    findings = {f["id"]: f for f in board.read("finding")}
    reviews = {}
    for review in board.read("review"):
        reviews.setdefault(review["finding"], []).append(review)

    duplicate_of = {}
    for finding_id, items in reviews.items():
        for review in sorted(items, key=lambda r: r["by"]):
            if review["verdict"] == "duplicate" and review["of"] in findings:
                duplicate_of.setdefault(finding_id, review["of"])

    for finding_id, finding in findings.items():
        items = sorted(reviews.get(finding_id, []), key=lambda r: r["by"])
        yes = [r for r in items if r["verdict"] == "confirmed"]
        no = [r for r in items if r["verdict"] == "rejected"]
        if yes and no:
            state = "disputed"
        elif yes:
            state = "confirmed"
        elif no:
            state = "rejected"
        else:
            state = "unchecked"
        finding["reviews"] = items
        finding["state"] = state
        suggested = [r["severity"] for r in yes if r.get("severity")]
        finding["final_severity"] = (
            min(suggested, key=SEVERITIES.index) if suggested else finding["severity"]
        )

    for finding_id, finding in findings.items():
        root = duplicate_root(finding_id, duplicate_of)
        if root != finding_id:
            # If the one it repeats was thrown out, keep this one visible.
            if findings[root]["state"] == "rejected":
                finding["state"] = "disputed"
            else:
                finding["state"] = "duplicate"
                finding["duplicate_of"] = root
    return sorted(
        findings.values(),
        key=lambda f: (SEVERITIES.index(f["final_severity"]), KINDS.index(f["kind"]), natural(f["id"])),
    )


def open_leads(board):
    closed = {c["lead"] for c in board.read("closed")}
    leads = [l for l in board.read("lead") if l["id"] not in closed]
    return sorted(leads, key=lambda l: natural(l["id"]))


def open_reviews(board):
    finished = {(r["finding"], r["by"]) for r in board.read("review")}
    waiting = [a for a in board.read("assign") if (a["finding"], a["reviewer"]) not in finished]
    return sorted(waiting, key=lambda a: natural(a["finding"]))


# ---------- commands ----------

def cmd_init(args):
    target = Path(args.target).expanduser().resolve()
    if not target.is_dir():
        fail(f"{target} is not a folder.")
    if args.board_root:
        root = Path(args.board_root).expanduser().resolve() / "dev-security-results"
    else:
        root = target / ".dev-security"
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    path, extra = root / f"run-{stamp}", 1
    while path.exists():
        extra += 1
        path = root / f"run-{stamp}-{extra}"
    try:
        (path / "entries").mkdir(parents=True)
        ignore = root / ".gitignore"
        if not ignore.exists():
            ignore.write_text("*\n", encoding="utf-8")
    except OSError as error:
        fail(f"can't write to {root} ({error.strerror}). Choose a folder with --board-root.")
    scope = {
        "target": str(target),
        "url": args.url,
        "started": datetime.now().astimezone().isoformat(timespec="seconds"),
    }
    (path / "scope.json").write_text(json.dumps(scope, indent=2), encoding="utf-8")
    print(path)


def cmd_roles(args, roles):
    for role_id, role in roles.items():
        print(f"{role_id}  {role['name']}")


def cmd_brief(args, roles):
    agent = check_agent(args.agent, roles)
    board = Board(args.board)
    scope = board.scope()
    command = f'python3 "{Path(__file__).resolve()}"'
    protocol = (SKILL_DIR / "references" / "protocol.md").read_text(encoding="utf-8")
    protocol = re.sub(r"\bBOARD (?=[a-z])", lambda _: command + " ", protocol)
    protocol = re.sub(r"(?<=[ `])ID(?=[ `])", agent, protocol)
    print(f"# You are {agent} · {roles[agent]['name']}\n")
    print(roles[agent]["body"])
    print("\n## Where things are\n")
    print(f"- Project to read: {scope['target']}")
    if scope.get("url"):
        print(f"- Live address (don't contact it yourself): {scope['url']}")
    print(f"- Board folder: {board.path}")
    print(f"- Set this first in every shell: export DEV_SECURITY_BOARD=\"{board.path}\"\n")
    print(protocol)


def cmd_start(args, roles):
    agent = check_agent(args.agent, roles)
    Board(args.board).write(f"start-{agent}", {"agent": agent}, replace=True)
    print(f"{agent} started")


def cmd_done(args, roles):
    agent = check_agent(args.agent, roles)
    board = Board(args.board)
    board.write(
        f"done-{agent}",
        {"agent": agent, "checked": mask(args.checked), "skipped": mask(args.skipped or "")},
        replace=True,
    )
    print(f"{agent} done")
    waiting = [l["id"] for l in open_leads(board) if l["to"] == agent]
    if waiting:
        print(f"You still have open leads: {', '.join(waiting)}. Run `inbox {agent}`.")


def cmd_finding(args, roles):
    agent = check_agent(args.agent, roles)
    board = Board(args.board)
    try:
        data = json.loads(sys.stdin.read())
    except json.JSONDecodeError as error:
        fail(f"that isn't valid JSON ({error}). Nothing was posted.")
    if not isinstance(data, dict):
        fail("post one finding at a time, as a JSON object.")
    missing = [k for k in REQUIRED if not str(data.get(k) or "").strip()]
    if missing:
        fail("missing: " + ", ".join(missing) + ". Nothing was posted.")
    for key, allowed in (("kind", KINDS), ("severity", SEVERITIES), ("confidence", CONFIDENCE)):
        value = str(data.get(key) or "medium").lower()
        if value not in allowed:
            fail(f"{key} must be one of: {', '.join(allowed)}. Nothing was posted.")
        data[key] = value
    line = data.get("line")
    if line is not None:
        try:
            line = int(line)
        except (TypeError, ValueError):
            fail("line must be a number. Nothing was posted.")
    entry = {k: mask(str(data[k]).strip()) for k in REQUIRED}
    entry["title"] = " ".join(entry["title"].split())
    entry.update(confidence=data["confidence"], line=line, agent=agent)

    near = [
        f for f in board.read("finding")
        if f["file"] == entry["file"]
        and (line is None or f.get("line") is None or abs(f["line"] - line) <= 5)
    ]
    finding_id = board.write_numbered("finding", agent + "-", entry)
    print(f"posted {finding_id}")
    for other in near:
        print(f"  note: {other['id']} is close by, in case it is the same problem: {other['title']}")


def cmd_lead(args, roles):
    agent, to = check_agent(args.agent, roles), check_agent(args.to, roles)
    if agent == to:
        fail("that lead is for you. Look into it yourself.")
    lead_id = Board(args.board).write_numbered(
        "lead", agent + "-L", {"from": agent, "to": to, "file": args.file, "note": mask(args.note)}
    )
    print(f"handed {lead_id} to {to} ({roles[to]['name']})")


def cmd_close(args, roles):
    agent = check_agent(args.by, roles)
    board = Board(args.board)
    lead_id = args.lead.upper()
    lead = board.get("lead", lead_id)
    if not lead:
        fail(f"no lead called {lead_id}.")
    if lead["to"] != agent:
        fail(f"{lead_id} belongs to {lead['to']}, not {agent}.")
    board.write(f"closed-{lead_id}", {"lead": lead_id, "by": agent, "outcome": mask(args.outcome)}, replace=True)
    print(f"closed {lead_id}")


def cmd_inbox(args, roles):
    agent = check_agent(args.agent, roles)
    board = Board(args.board)
    leads = [l for l in open_leads(board) if l["to"] == agent]
    reviews = [a for a in open_reviews(board) if a["reviewer"] == agent]
    if not leads and not reviews:
        print("Inbox empty.")
        return
    for lead in leads:
        where = f" [{lead['file']}]" if lead.get("file") else ""
        print(f"LEAD {lead['id']} from {lead['from']}{where}\n  {lead['note']}\n")
    for item in reviews:
        f = board.get("finding", item["finding"])
        print(f"REVIEW {f['id']} ({f['severity']} {f['kind']}) {f['title']}")
        print(f"  Where: {place(f)}\n  Evidence: {f['evidence']}\n  Impact: {f['impact']}\n  Fix: {f['fix']}\n")


def cmd_review(args, roles):
    agent = check_agent(args.by, roles)
    board = Board(args.board)
    finding_id = args.finding.upper()
    finding = board.get("finding", finding_id)
    if not finding:
        fail(f"no finding called {finding_id}.")
    if finding["agent"] == agent:
        fail("an agent can't check its own finding.")
    if not args.reason.strip():
        fail("give a reason.")
    other = (args.of or "").upper()
    if args.verdict == "duplicate" and (not board.get("finding", other) or other == finding_id):
        fail("say which other finding it repeats with --of, such as --of B05-2.")
    board.write(
        f"review-{finding_id}-by-{agent}",
        {
            "finding": finding_id, "by": agent, "verdict": args.verdict, "reason": mask(args.reason),
            "severity": args.severity, "of": other or None,
        },
        replace=True,
    )
    print(f"{finding_id}: {args.verdict}")


def cmd_assign(args, roles):
    """Give each finding to agents who didn't write it, sharing the load evenly."""
    board = Board(args.board)
    existing = board.read("assign")
    load = {agent: 0 for agent in roles}
    taken = {}
    for item in existing:
        load[item["reviewer"]] += 1
        taken.setdefault(item["finding"], set()).add(item["reviewer"])
    # Only use agents that took part, so a 15-agent run stays at 15.
    active = {e["agent"] for e in board.read("start") + board.read("done") + board.read("finding")}
    active = [a for a in roles if a in active]

    for finding in judged_findings(board):
        have = taken.setdefault(finding["id"], set())
        author = finding["agent"]
        same = [a for a in active if team(a) == team(author)]
        other = [a for a in active if team(a) != team(author)]
        wanted = [same, other] if finding["severity"] in ("critical", "high") else [same]
        for group in wanted:
            if group and any(team(r) == team(group[0]) for r in have):
                continue
            choices = [a for a in (group or active) if a != author and a not in have]
            choices = choices or [a for a in active if a != author and a not in have]
            if not choices:
                continue
            reviewer = min(choices, key=lambda a: (load[a], natural(a)))
            board.write(f"assign-{finding['id']}-to-{reviewer}", {"finding": finding["id"], "reviewer": reviewer})
            have.add(reviewer)
            load[reviewer] += 1

    waiting = {}
    for item in open_reviews(board):
        waiting.setdefault(item["reviewer"], []).append(item["finding"])
    if not waiting:
        print("Nothing left to check.")
    for reviewer in sorted(waiting, key=natural):
        print(f"{reviewer}: {', '.join(waiting[reviewer])}")


def cmd_list(args, roles):
    for f in judged_findings(Board(args.board)):
        print(f"{f['id']:<8} {f['final_severity']:<8} {f['kind']:<8} {f['state']:<9} {place(f)}  {f['title']}")


def progress(board, roles):
    done = {d["agent"]: d for d in board.read("done")}
    started = {s["agent"] for s in board.read("start")}
    return {a: "done" if a in done else "working" if a in started else "not started" for a in roles}, done


def cmd_status(args, roles):
    board = Board(args.board)
    states, _ = progress(board, roles)
    for wanted in ("done", "working", "not started"):
        names = [a for a, s in states.items() if s == wanted]
        print(f"{wanted} ({len(names)}): {' '.join(names) or '-'}")
    leads = open_leads(board)
    print(f"open leads ({len(leads)}): " + (" ".join(f"{l['id']}->{l['to']}" for l in leads) or "-"))
    waiting = open_reviews(board)
    print(f"reviews waiting ({len(waiting)}): " + (" ".join(f"{a['finding']}->{a['reviewer']}" for a in waiting) or "-"))
    counts = {}
    for f in judged_findings(board):
        counts[f["state"]] = counts.get(f["state"], 0) + 1
    print("findings: " + (", ".join(f"{n} {s}" for s, n in counts.items()) or "none yet"))


def fenced(text):
    longest = max([len(m) for m in re.findall(r"`+", text)] + [2])
    fence = "`" * (longest + 1)
    return f"{fence}text\n{text}\n{fence}"


def plain(text):
    """Keep site-controlled text from turning into links, images or HTML."""
    return re.sub(r"([\\`*_\[\]<>|])", r"\\\1", " ".join(text.split()))


def cell(text):
    return plain(text) or "-"


def code(text):
    return "`" + text.replace("`", "'").replace("\n", " ") + "`"


def render_finding(f, roles):
    lines = [f"### {f['id']}: {plain(f['title'])}", ""]
    severity = f["final_severity"].capitalize()
    if f["final_severity"] != f["severity"]:
        severity += f" (first rated {f['severity']})"
    lines += [
        f"**{severity}** · {code(place(f))} · found by {f['agent']} {roles[f['agent']]['name']}", "",
        f"**What could happen:** {plain(f['impact'])}", "",
        f"**Fix:** {plain(f['fix'])}", "",
        "**Evidence:**", "", fenced(f["evidence"]), "",
    ]
    for review in f["reviews"]:
        lines.append(f"- {review['by']} says {review['verdict']}: {plain(review['reason'])}")
    if f["reviews"]:
        lines.append("")
    return lines


def cmd_report(args, roles):
    board = Board(args.board)
    scope = board.scope()
    findings = judged_findings(board)
    states, done = progress(board, roles)
    by_state = lambda *wanted: [f for f in findings if f["state"] in wanted]
    confirmed = by_state("confirmed")
    security = [f for f in confirmed if f["kind"] == "security"]
    glitches = [f for f in confirmed if f["kind"] == "glitch"]
    doubtful = by_state("disputed", "unchecked")
    unfinished = [a for a, s in states.items() if s != "done"]

    count = lambda items, level: sum(1 for f in items if f["final_severity"] == level)
    out = ["# Dev Security report", "", f"- **Project:** {code(scope['target'])}"]
    if scope.get("url"):
        out.append(f"- **Live address:** {code(scope['url'])}")
    out += [
        f"- **Date:** {scope['started'][:10]}",
        f"- **Agents that finished:** {len(roles) - len(unfinished)} of {len(roles)}", "",
        "| | " + " | ".join(s.capitalize() for s in SEVERITIES) + " |",
        "|---|" + "---|" * len(SEVERITIES),
        "| Security risks | " + " | ".join(str(count(security, s)) for s in SEVERITIES) + " |",
        "| Glitches | " + " | ".join(str(count(glitches, s)) for s in SEVERITIES) + " |", "",
        "The table counts findings that a second agent checked and confirmed.", "",
    ]
    if doubtful:
        out += [f"{len(doubtful)} more need a person to decide; they are listed separately below.", ""]
    if unfinished:
        out += ["**Not fully checked:** " + ", ".join(f"{a} {roles[a]['name']}" for a in unfinished), ""]

    urgent = [f for f in confirmed if f["final_severity"] in ("critical", "high")]
    if urgent:
        out += ["## Fix first", ""]
        out += [f"{n}. **{plain(f['title'])}** ({f['id']}, {f['final_severity']}): {plain(f['fix'])}" for n, f in enumerate(urgent, 1)]
        out.append("")

    for title, items, empty in (
        ("Security risks", security, "No confirmed security risks."),
        ("Glitches", glitches, "No confirmed glitches."),
    ):
        out += [f"## {title}", ""]
        for f in items:
            out += render_finding(f, roles)
        if not items:
            out += [empty, ""]
    if doubtful:
        out += ["## Needs a person to decide", "", "The agents disagreed about these, or nobody could confirm them.", ""]
        for f in doubtful:
            out += render_finding(f, roles)

    dropped, repeated = by_state("rejected"), by_state("duplicate")
    if dropped or repeated:
        out += ["## Set aside", ""]
        for f in dropped:
            why = next(r["reason"] for r in f["reviews"] if r["verdict"] == "rejected")
            out.append(f"- {f['id']} {plain(f['title'])}. Not a problem: {plain(why)}")
        out += [f"- {f['id']} {plain(f['title'])}. Same as {f['duplicate_of']}." for f in repeated]
        out.append("")

    leads = open_leads(board)
    if leads:
        out += ["## Leads nobody finished", ""]
        out += [f"- {l['id']} ({l['from']} to {l['to']}): {plain(l['note'])}" for l in leads]
        out.append("")

    out += ["## What each agent checked", "", "| Agent | Job | Checked | Couldn't check |", "|---|---|---|---|"]
    for agent, role in roles.items():
        entry = done.get(agent)
        checked = cell(entry["checked"]) if entry else f"Not finished ({states[agent]})"
        out.append(f"| {agent} | {cell(role['name'])} | {checked} | {cell(entry['skipped']) if entry else '-'} |")
    out += [
        "", "## Limits", "",
        "This is a review by AI agents reading code and, where given, one snapshot of the live site. "
        "It can miss things and it can be wrong. It doesn't prove the site is secure, and it doesn't replace "
        "a professional security test for sites that handle money, health or other sensitive data.", "",
    ]
    report = board.path / "report.md"
    report.write_text("\n".join(out), encoding="utf-8")
    (board.path / "findings.json").write_text(json.dumps(findings, indent=2, ensure_ascii=False), encoding="utf-8")
    print(report)
    print(f"{len(confirmed)} confirmed, {len(doubtful)} need a decision, {len(dropped)} not a problem, {len(repeated)} repeats")
    if unfinished:
        print(f"not finished: {' '.join(unfinished)}")


def main():
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    shared = argparse.ArgumentParser(add_help=False)
    shared.add_argument("--board", default=os.environ.get("DEV_SECURITY_BOARD"), help="board folder printed by init")
    parser = argparse.ArgumentParser(description="Shared board for the dev-security agents")
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name, help_text, run):
        sub = commands.add_parser(name, help=help_text, parents=[shared])
        sub.set_defaults(run=run)
        return sub

    p = add("init", "start a new review", None)
    p.add_argument("--target", required=True, help="the project folder")
    p.add_argument("--url", help="the live address, if there is one")
    p.add_argument("--board-root", help="where to keep results, if not in the project")
    add("roles", "list the 30 agents", cmd_roles)
    add("brief", "print one agent's job and the team rules", cmd_brief).add_argument("agent")
    add("start", "mark an agent as started", cmd_start).add_argument("agent")
    p = add("done", "mark an agent as finished", cmd_done)
    p.add_argument("agent")
    p.add_argument("--checked", required=True)
    p.add_argument("--skipped")
    add("finding", "post a finding (JSON on standard input)", cmd_finding).add_argument("agent")
    p = add("lead", "hand something to another agent", cmd_lead)
    p.add_argument("agent")
    p.add_argument("--to", required=True)
    p.add_argument("--note", required=True)
    p.add_argument("--file")
    p = add("close", "answer a lead", cmd_close)
    p.add_argument("lead")
    p.add_argument("--by", required=True)
    p.add_argument("--outcome", required=True)
    add("inbox", "show an agent's open leads and reviews", cmd_inbox).add_argument("agent")
    add("assign", "share out findings for checking", cmd_assign)
    p = add("review", "record a check of someone else's finding", cmd_review)
    p.add_argument("finding")
    p.add_argument("--by", required=True)
    p.add_argument("--verdict", required=True, choices=VERDICTS)
    p.add_argument("--reason", required=True)
    p.add_argument("--severity", choices=SEVERITIES)
    p.add_argument("--of")
    add("list", "list all findings", cmd_list)
    add("status", "show who is done and what is waiting", cmd_status)
    add("report", "write report.md and findings.json", cmd_report)

    args = parser.parse_args()
    if args.command == "init":
        cmd_init(args)
    else:
        args.run(args, load_roles())


if __name__ == "__main__":
    main()
