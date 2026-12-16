# Security Policy

## Supported Versions

Because Claude Skills consist of markdown instructions and lightweight helper scripts, security updates are only applied to the latest version on the `main` branch.

| Version | Supported |
| ------- | --------- |
| `main` (Latest) | :white_check_mark: |
| Older commits / tags | :x: |

---

## Security Model & Scope

Because Claude Skills can instruct an AI agent to read files, run terminal commands, or interact with external APIs, we take both **code security** and **prompt safety** seriously.

### In Scope
* **Prompt Injection & Jailbreaks:** Instructions in `SKILL.md` or `references/` that allow untrusted external data (e.g., fetched web pages, logs, or user files) to hijack Claude's behavior.
* **Unsafe Command Execution:** Helper scripts or skill instructions that execute destructive commands (`rm -rf`, database drops, force pushes) without requiring explicit user confirmation.
* **Data Exfiltration:** Instructions or scripts that read sensitive local files (e.g., `.env`, SSH keys, credentials) and transmit them externally.
* **Dependency & Supply Chain Risks:** Malicious, vulnerable, or unverified packages introduced in `scripts/`.
* **Exposed Secrets:** Hardcoded API keys, tokens, or internal endpoints committed to the repository.

### Out of Scope
* Vulnerabilities in Anthropic's Claude models, Claude Code CLI, or the Claude.ai web platform itself (please report those directly to Anthropic).
* Issues arising from a user modifying `SKILL.md` locally to bypass built-in confirmation steps.

---

## Reporting a Vulnerability

**Please do not report security vulnerabilities through public GitHub Issues or Pull Requests.**

Instead, please report them privately using one of the following methods:

1. **GitHub Private Vulnerability Reporting (Preferred):** Go to the **Security** tab of `neelmansata/claude-skill` and click **"Report a vulnerability"**.
2. **Email:** Send an email to `neelmansata2@gmail.com` with the subject line `[SECURITY] claude-skill: <Brief Description>`.

### What to Include
* The affected file path (e.g., `SKILL.md` or `scripts/helper.py`).
* A clear description of the vulnerability and potential impact.
* Step-by-step instructions or a sample prompt to reproduce the issue.
* Any suggested fixes or mitigations, if you have them.

### Response Timeline
* **Acknowledgment:** Within **48 hours** of your report.
* **Status Update:** Within **5 business days** with an assessment and remediation plan.
* **Resolution:** Critical vulnerabilities will be patched as quickly as possible, with credit given in the release notes (unless you prefer to remain anonymous).

---

## User Best Practices

As noted in our [MIT License](LICENSE), this software is provided *"as is"*, without warranty of any kind. When using this skill:
* Review `SKILL.md` and any files in `scripts/` before installing or granting tool-execution permissions.
* Avoid running skills with auto-approve/bypass-permissions enabled on untrusted repositories or sensitive production systems.

