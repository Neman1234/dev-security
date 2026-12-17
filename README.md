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

In Claude Code, run:

```
/plugin install dev-security --marketplace Neman1234/dev-security
```

On Claude Code older than 2.1.275, use two commands instead:

```
/plugin marketplace add Neman1234/dev-security
/plugin install dev-security@neman1234
```

Or copy the skill in by hand:

```bash
git clone https://github.com/Neman1234/dev-security.git
mkdir -p ~/.claude/skills
cp -r dev-security/dev-security ~/.claude/skills/
```

For the Claude app, zip the inner `dev-security` folder (the one with `SKILL.md` in it) and upload it where you manage your skills.

It needs Python 3.8 or newer, and nothing else to install.

## Use

Open your project and ask:

> Run dev security on my site.

You can also ask for one side ("just the front end agents") or for a few jobs ("only check logins and payments").

Thirty agents use far more of your plan than a normal request. Start with one team if you want to try it out.

## What it will and won't do

- It only checks sites you own or have permission to test.
- It reads your code. It doesn't attack a running site, guess passwords or send floods of traffic.
- If you give it a live address, it makes a handful of ordinary page requests. Looking for exposed files such as `/.env` on a live site first needs proof that the site is yours.
- It doesn't change your code during the review. Fixes are offered afterwards.
- Results are saved in `.dev-security/` in your project, which git ignores.

It can miss things, and it can be wrong. A clean report doesn't prove that a site is secure. If yours handles money, health or other sensitive data, get a professional test as well.

## Change it

Each agent's job is a short section in [`backend-agents.md`](dev-security/references/backend-agents.md) or [`frontend-agents.md`](dev-security/references/frontend-agents.md). Edit the text to change what that agent looks for.

Run the tests with:

```bash
python3 -m unittest discover tests
```

`dev-security/evals/` holds test cases and a small, deliberately broken shop to practise on. Never put that shop online.
