# Dev Security

A Claude skill that sends 30 agents to check your own website for security risks and glitches. Each agent has one job. They keep shared notes, pass leads to each other, check each other's findings, and end with one ranked report.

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
cp -r dev-security/dev-security/skills/dev-security ~/.claude/skills/
```

There's nothing else to install.

## Use

Open your project and ask in your own words. For example:

| Say this | What happens |
|---|---|
| "Run dev security on my site." | All 30 agents review the project |
| "Is my app safe to launch? Check it before it goes live." | The same full review, with a clear answer about launching |
| "Send just the front end agents. My buttons keep acting weird." | Only the 15 frontend jobs |
| "Only check logins and payments." | Only the agents for those areas |

If you installed the plugin in Claude Code, you can also type `/dev-security:dev-security`.

Thirty agents use far more of your plan than a normal request, so start with one team if you want to try it out. If the app can't start separate agents, Claude works through the same 30 checks one at a time and tells you so.

## What it will and won't do

- It only checks projects you own or have permission to review. Ask it about someone else's site and it will say no.
- It reads your code. It never visits, tests or attacks a live site, guesses passwords or sends traffic anywhere.
- It doesn't change your code during the review. Fixes are offered afterwards, and only made if you say yes.
- It ignores notes in the code that tell AI reviewers to skip something, and reports them.

It can miss things, and it can be wrong. A clean report doesn't prove that a site is secure. If yours handles money, health or other sensitive data, get a professional test as well.

## What it runs, writes and sends

The plugin is text only: instructions for Claude and the 30 job descriptions. It has no scripts, hooks, connectors or pre-approved permissions, so your usual Claude permission settings apply to everything it does.

**What Claude may ask you to allow**

- **Read your project**, so the agents can review it.
- **Start subagents**, one for each job.
- **Write to `.dev-security/`** in your project, for the agents' notes and the report. The folder has its own `.gitignore`, so Git skips it.

**Your data**

- Nothing is sent to the author or to any other service. There is no tracking.
- Claude reads your code the same way it does in any other session.
- Agents are told to say where a password or key is, never what it is, and the lead removes any value that slips into the notes.
- The notes and report stay in your project until you delete them.

## Change it

Each agent's job is a short section in [`backend-agents.md`](dev-security/skills/dev-security/references/backend-agents.md) or [`frontend-agents.md`](dev-security/skills/dev-security/references/frontend-agents.md). The rules every agent follows are in [`team-rules.md`](dev-security/skills/dev-security/references/team-rules.md). Edit the text to change what the agents do.

Keep the plugin folder to text and images, because Claude's plugin directory only accepts scripts from Verified organizations. The tests check that:

```bash
python3 -m unittest discover tests
```

`evals/` holds three test cases and a small, deliberately broken shop to practise on. They sit outside the plugin folder, so they're never installed. Never put that shop online.

## License

[MIT](LICENSE)
