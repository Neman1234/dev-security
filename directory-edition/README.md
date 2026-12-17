# Dev Security

Dev Security sends 30 agents to review the code of your own website or web app for security risks and glitches. Each agent has one job: 15 cover the back end (logins, access control, injection, secrets, payments, server setup) and 15 cover the front end (XSS, leaked keys, browser security, broken forms, crashes, layout bugs).

They share a results folder, pass leads to each other, and try to prove each other's findings wrong. You get one ranked report with the evidence and a fix for each problem.

## Use it

Open your project and ask, for example:

- "Run dev security on my site."
- "Send just the front end agents. My buttons keep acting weird."
- "Only check logins and payments before I launch."

A full run uses far more of your plan than a normal request, so you may want to start with one team. If the app can't start separate agents, Claude works through the same 30 checks one at a time and tells you so.

## What it does and doesn't do

- **Reads your project's code.** It doesn't change your code during the review. Fixes are offered afterwards, and only made if you say yes.
- **Writes notes and a report** to a `.dev-security` folder in your project. Git ignores that folder. The files stay there until you delete them.
- **Doesn't visit or test live sites.** It only reads code.
- **Contains only text.** It has no scripts, hooks, connectors or pre-approved permissions, so your usual Claude permission settings apply.
- **Sends nothing to the author or to other services.** Claude reads your code the same way it does in any other session.
- **Keeps secrets out of the report.** Agents are told to say where a password or key is, not what it is.

Use it only on projects you own or have permission to review. It can miss things and it can be wrong, so a clean report doesn't prove that a site is secure. If yours handles money, health or other sensitive data, get a professional test as well.

## Help

Report problems on the [issues page](https://github.com/Neman1234/dev-security/issues). The license is MIT.
