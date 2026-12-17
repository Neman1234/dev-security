# Dev Security

Dev Security sends 30 agents to check your own website or web app for security risks and glitches. Each agent has one job: 15 cover the back end (logins, access control, injection, secrets, payments, server setup) and 15 cover the front end (XSS, leaked keys, browser security, broken forms, crashes, layout bugs).

They share a board, pass leads to each other, and try to prove each other's findings wrong. You get one ranked report with the evidence and a fix for each problem.

Use it only on sites you own or have permission to test. It reads code, and it doesn't attack running sites. It can miss things and it can be wrong, so a clean report doesn't prove that a site is secure.

## Install in Claude Code

```
/plugin install dev-security --marketplace Neman1234/dev-security
```

## Use it

Open your project and ask, for example:

- "Run dev security on my site."
- "Send just the front end agents. My buttons keep acting weird."
- "Only check logins and payments before I launch."

You need Python 3.8 or newer. A full run uses far more of your plan than a normal request. If the app can't start separate agents, Claude works through the same 30 checks one at a time.

## What it runs, writes and sends

The plugin has two Python scripts. Both use only Python's standard library, so nothing is downloaded or installed, and neither one starts other programs. The plugin has no hooks, no MCP servers and no pre-approved permissions, so your usual Claude permission settings apply to everything it does.

| Script | What it does | What it writes | Network |
|---|---|---|---|
| `scripts/board.py` | Keeps the shared board: findings, hand-offs, checks and the final report | Small JSON files, `report.md` and `findings.json`, all in one results folder | None |
| `scripts/snapshot.py` | Takes one look at a live site, only if you give an address and say you may test it | The page, the site's own scripts and a `summary.json`, in the same results folder | Only the site you name |

**What Claude may ask you to allow**

- **Run `python3`**, for the two scripts above.
- **Read your project**, so the agents can review it.
- **Start subagents**, one for each job.
- **Write to `.dev-security/`** in your project. The folder has its own `.gitignore`, so Git skips it.

**Exactly what `snapshot.py` sends**

- Ordinary GET requests, half a second apart, with no logins and no cookies: the page, up to 10 of the site's own scripts, and the `http://` version of the address. Redirects are followed only within the same site. That is 17 requests at most.
- It won't start without the `--i-have-permission` flag, which Claude adds only after you confirm the site is yours or that you may test it.
- `--exposed-files` also looks for seven files that should never be public, such as `/.env` and `/.git/HEAD`. On a live site this works only after you publish a one-time code at `/.well-known/dev-security.txt`, which proves the site is yours. It records whether each file is exposed and doesn't keep the contents.
- For cookies, it records the name and safety settings, never the value.

**Your data**

- The scripts send nothing to the author or to anyone else. There is no tracking.
- Claude reads your code the same way it does in any other session.
- Agents are told to report where a password or key is, not what it is. The board also hides common key formats as a safety net.
- Results stay on your computer until you delete them. A snapshot is a copy of your public page, so treat it like the rest of your project.

## Help

Report problems at https://github.com/Neman1234/dev-security/issues. The license is MIT.
