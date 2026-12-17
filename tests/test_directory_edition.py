"""Checks directory-edition/ against the rules Claude's plugin directory applies to
organizations that aren't Verified: text and images only, no scripts, no shell commands."""
import json
import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
EDITION = ROOT / "directory-edition"
SKILL = EDITION / "skills" / "dev-security"
FILES = [p for p in EDITION.rglob("*") if p.is_file() and p.name != ".DS_Store"]
TEXT = [p for p in FILES if p.suffix != ".png"]
PLUGIN_FIELDS = {"name", "displayName", "version", "description", "author", "homepage", "repository", "license", "keywords"}


def jobs(folder, name):
    parts = re.split(r"(?m)^(?=## [BF]\d\d · )", (folder / "references" / name).read_text(encoding="utf-8"))[1:]
    return [p.splitlines()[0] for p in parts]


class DirectoryEdition(unittest.TestCase):
    def test_only_text_and_images(self):
        for p in FILES:
            self.assertFalse(p.is_symlink(), p)
            self.assertTrue(p.suffix in {".md", ".json", ".png"} or p.name == "LICENSE", p)
            self.assertNotIn(p.name.lower(), {"claude.md", "claude.local.md", "agents.md", "package.json"}, p)
            self.assertFalse(p.stat().st_mode & 0o111, f"{p} is marked as a program")
        self.assertLess(sum(p.stat().st_size for p in TEXT), 500 * 1024)

    def test_no_commands_secrets_or_downloads(self):
        banned = {
            "shell or code block": r"(?m)^\s*```(?!markdown\s*$|text\s*$|\s*$)\S*",
            "script name": r"\w\.(?:py|sh|js|mjs|ts)\b(?<!app\.js)(?<!orders\.js)",
            "secret setting": r"process\.env|os\.environ|\$\{?[A-Z][A-Z0-9_]{2,}",
            "download or install command": r"\b(?:npx|npm|pip|pipx|uvx|bunx|curl|wget|python3?) ",
            "plugin install line": r"/plugin ",
            "file import": r"(?m)(?:^|\s)@[\w./~]",
            "shell line": r"!`",
        }
        for p in TEXT:
            body = p.read_bytes()
            self.assertNotIn(b"\0", body, p)
            self.assertFalse(body.startswith(b"#!"), p)
            for what, pattern in banned.items():
                hit = re.search(pattern, body.decode("utf-8"))
                self.assertIsNone(hit, f"{p.relative_to(ROOT)} has a {what}: {hit and hit.group()!r}")

    def test_manifest(self):
        manifest = json.loads((EDITION / ".claude-plugin" / "plugin.json").read_text())
        self.assertEqual(set(manifest) - PLUGIN_FIELDS, set())
        self.assertEqual(manifest["name"], "dev-security")
        self.assertGreater(len((EDITION / "README.md").read_text().split()), 40)

    def test_same_jobs_as_the_full_version(self):
        for name in ("backend-agents.md", "frontend-agents.md"):
            self.assertEqual(jobs(SKILL, name), jobs(ROOT / "dev-security", name))
            self.assertEqual(len(jobs(SKILL, name)), 15)

    def test_files_named_in_the_skill_exist(self):
        for name in set(re.findall(r"references/([\w-]+\.md)", (SKILL / "SKILL.md").read_text())):
            self.assertTrue((SKILL / "references" / name).is_file(), name)


if __name__ == "__main__":
    unittest.main()
