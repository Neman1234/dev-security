# Contributing to [Repository Name]

Thank you for helping grow this collection of Claude Skills! Whether you are submitting a new skill, refining trigger descriptions, or fixing bugs in helper scripts, your contributions are welcome.

---

## What You Can Contribute

* **New Skills:** Reusable workflows, domain expertise, or tool integrations packaged as a self-contained skill folder.
* **Skill Improvements:** Sharper trigger descriptions, clearer step-by-step instructions, edge-case handling, or token-efficiency refactors.
* **Scripts & References:** Helper utilities, validation checks, or reference documentation that support an existing skill.
* **Documentation & Fixes:** Typo fixes, broken links, or updated usage examples.

---

## Skill Directory Structure

Every skill must live in its own lowercase, hyphenated directory (e.g., `skills/my-skill-name/`):

```text
skills/
└── my-skill-name/
    ├── SKILL.md          # Required: YAML frontmatter + core instructions
    ├── scripts/          # Optional: Executable helper scripts (Python, Bash, etc.)
    ├── references/       # Optional: Detailed docs loaded only when needed
    └── assets/           # Optional: Templates, schemas, or static files
```

---

## `SKILL.md` Standards

To ensure Claude discovers and executes skills reliably without wasting context tokens, all submissions must meet these standards:

1. **Valid YAML Frontmatter:** Include `name` (matching the folder name, max 64 chars, lowercase and hyphens only) and `description` (max 1,024 chars).
2. **Actionable Trigger Description:** Write the `description` in the third person. Clearly state **what** the skill does and **when** to use it (e.g., *"Generates database migrations from schema diffs. Use when asked to create, review, or update SQL migrations."*).
3. **Progressive Disclosure:** Keep `SKILL.md` concise (**under 500 lines**). Move heavy reference tables, long examples, or edge-case docs into `references/` and link to them from `SKILL.md`.
4. **Clear, Imperative Instructions:** Use numbered steps, explicit constraints, and concrete examples rather than vague guidance.
5. **Composability:** Do not assume your skill is the only one active; avoid instructions that override global user preferences or conflict with standard Claude behavior.

---

## Security & Safety Rules

Because skills can instruct Claude to run commands or scripts, all contributions undergo strict safety review:

* **No Hardcoded Secrets:** Never commit API keys, tokens, credentials, or internal URLs.
* **Safe Destructive Actions:** Any skill that deletes files, modifies production data, or alters system configurations must explicitly instruct Claude to ask for user confirmation first.
* **Minimal Dependencies:** Keep `scripts/` lightweight and prefer standard libraries. Clearly document any required CLI tools or packages.
* **No Obfuscated Code:** All scripts and prompts must be human-readable and transparent.

---

## How to Submit a Contribution

1. **Fork & Clone:** Fork this repository and clone it locally.
   ```bash
   git clone https://github.com/<your-username>/<repo-name>.git
   cd <repo-name>
   ```
2. **Create a Branch:** Use a descriptive branch name (`feat/add-skill-name`, `fix/skill-trigger`, `docs/update-readme`).
   ```bash
   git checkout -b feat/add-my-skill
   ```
3. **Test Locally:** Install and test your skill in Claude Code (`~/.claude/skills/` or `.claude/skills/`) or Claude.ai across at least 3 realistic prompts to verify it triggers accurately and completes the task.
4. **Keep PRs Focused:** Submit **one skill or logical change per Pull Request**.
5. **Open a Pull Request:** Include a brief summary of what the skill does, example trigger prompts, and any dependencies required.

---

## PR Checklist

Before submitting your PR, please verify:

- [ ] Folder name is lowercase with hyphens and matches `name` in `SKILL.md`
- [ ] `SKILL.md` has valid YAML frontmatter with a clear `"Use when..."` trigger description
- [ ] `SKILL.md` is under 500 lines, with heavy docs split into `references/`
- [ ] Tested locally with realistic prompts in Claude Code / Claude.ai
- [ ] No secrets, API keys, or unsafe unconfirmed commands included
- [ ] `README.md` index updated (if applicable)


