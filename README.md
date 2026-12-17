# Dev Security

A Claude skill that sends 30 agents to check your own website for security risks and glitches. Each agent has one job. They share a board, pass leads to each other, check each other's findings, and end with one ranked report.

<picture>
  <source media="(prefers-reduced-motion: reduce) and (max-width: 600px)" srcset="assets/dev-security-tall-still.svg">
  <source media="(prefers-reduced-motion: reduce)" srcset="assets/dev-security-wide-still.svg">
  <source media="(max-width: 600px)" srcset="assets/dev-security-tall.svg">
  <img src="assets/dev-security-wide.svg" width="100%" alt="Animation: an example website breaks into 30 pieces, one for each agent, 15 on the front end and 15 on the back end. The agents search, flag problems, pass a lead from one to another and double-check each finding. The findings then become one ranked list of fixes.">
</picture>

## The team

| Backend (15) | Frontend (15) |
|---|---|
| B01 API surface | F01 Script injection (XSS) |
| B02 Login and accounts | F02 Third-party code |
| B03 Sessions and tokens | F03 Browser protections |
| B04 Object ownership | F04 Cross-site requests |
| B05 Roles and admin powers | F05 Leaked keys and source |
| B06 Database injection | F06 Browser storage and caching |
| B07 Code and command injection | F07 Checks only in the browser |
| B08 Server requests and webhooks | F08 Links and redirects |
| B09 Files | F09 Privacy leaks |
| B10 Secrets and encryption | F10 Forms |
| B11 Database and cloud rules | F11 State and timing |
| B12 Packages and build pipeline | F12 Errors and empty states |
| B13 Payments and business rules | F13 Pages and navigation |
| B14 Abuse and overload | F14 Layout, devices and accessibility |
| B15 Server setup, errors and logs | F15 Speed and memory |

F01 to F09 look for security risks. F10 to F15 look for glitches.

## How it works

1. **Map.** The lead agent reads the project once and writes a one-page map for the others.
2. **Search.** All 30 agents work through their own area and post what they find.
3. **Hand-offs.** An agent that spots something outside its job passes it to whoever owns that area.
4. **Cross-check.** A different agent tries to prove each finding wrong. Serious ones get two checkers, one from each team.
5. **Report.** You get a ranked list with the evidence, the fix, and what wasn't checked.

## Install

### Claude Code

Add the marketplace, then install the plugin:

```
/plugin marketplace add Neman1234/dev-security
/plugin install dev-security@neman1234
```

On Claude Code 2.1.275 or newer, one line does both:

```
/plugin install dev-security --marketplace Neman1234/dev-security
```

### Claude Cowork and claude.ai

1. Open **Customize > Plugins**.
2. Choose **Add > Add marketplace** and enter `Neman1234/dev-security`.
3. Find **Dev Security** in the list and add it.

### Other agents, with the `skills` tool

```bash
npx skills add Neman1234/dev-security
```

This installs the skill on its own, without the plugin. `npx skills` is a separate open source tool, not made by Anthropic or by this project.

### By hand

```bash
git clone https://github.com/Neman1234/dev-security.git
mkdir -p ~/.claude/skills
cp -r dev-security/dev-security ~/.claude/skills/
```

You need Python 3.8 or newer, and nothing else.

## Use

Open your project and ask in your own words. For example:

| Say this | What happens |
|---|---|
| "Run dev security on my site." | All 30 agents review the project |
| "Is my app safe to launch? Check it before it goes live." | The same full review, with a clear answer about launching |
| "Send just the front end agents. My buttons keep acting weird." | Only the 15 frontend jobs |
| "Only check logins and payments." | Only the agents for those areas |
| "Run dev security on my code and on https://my-site.example. It's my site." | The code review, plus one gentle look at the live site |

If you installed the plugin in Claude Code, you can also type `/dev-security:dev-security`.

Thirty agents use far more of your plan than a normal request, so start with one team if you want to try it out. If the app can't start separate agents, Claude works through the same 30 checks one at a time and tells you so.

## What it will and won't do

- It only checks sites you own or have permission to test. Ask it about someone else's site and it will say no.
- It reads your code. It doesn't attack a running site, guess passwords or send floods of traffic.
- It doesn't change your code during the review. Fixes are offered afterwards, and only made if you say yes.
- It ignores notes in the code that tell AI reviewers to skip something, and reports them.

It can miss things, and it can be wrong. A clean report doesn't prove that a site is secure. If yours handles money, health or other sensitive data, get a professional test as well.

## Scripts, permissions and data

The plugin has two Python scripts. Both use only Python's standard library, so nothing is downloaded or installed, and neither one starts other programs. The plugin has no hooks, no MCP servers and no pre-approved permissions, so your usual Claude permission settings apply to everything it does.

| Script | What it does | What it writes | Network |
|---|---|---|---|
| [`board.py`](dev-security/scripts/board.py) | Keeps the shared board: findings, hand-offs, checks and the final report | Small JSON files, `report.md` and `findings.json`, all in one results folder | None |
| [`snapshot.py`](dev-security/scripts/snapshot.py) | Takes one look at a live site, only if you give an address and say you may test it | The page, the site's own scripts and a `summary.json`, in the same results folder | Only the site you name |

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

## Change it

Each agent's job is a short section in [`backend-agents.md`](dev-security/references/backend-agents.md) or [`frontend-agents.md`](dev-security/references/frontend-agents.md). Edit the text to change what that agent looks for.

Run the tests with:

```bash
python3 -m unittest discover tests
```

`dev-security/evals/` holds test cases and a small, deliberately broken shop to practise on. Never put that shop online.

`directory-edition/` is the version for Claude's plugin directory. It has the same 30 jobs as plain text, with no scripts, so it reviews code only and doesn't look at live sites. If you change a job in one version, change it in both.

## License

[MIT](LICENSE)
