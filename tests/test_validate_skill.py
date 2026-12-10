"""Tests for scripts/validate_skill.py."""
import io
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import validate_skill  # noqa: E402


def run(path):
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = validate_skill.main(str(path))
    return code, buf.getvalue()


def make_skill(frontmatter: str, name: str = "demo-skill") -> Path:
    d = Path(tempfile.mkdtemp()) / name
    d.mkdir()
    (d / "SKILL.md").write_text(f"---\n{frontmatter}\n---\n\n# Demo\n")
    return d


class ValidateSkillTest(unittest.TestCase):
    def test_repo_skill_is_valid(self):
        code, out = run(ROOT / "skills" / "ticket-writer")
        self.assertEqual(code, 0, out)

    def test_description_under_limit_and_imperative(self):
        fm, _ = validate_skill.parse_frontmatter((ROOT / "skills/ticket-writer/SKILL.md").read_text())
        self.assertLessEqual(len(fm["description"]), 1024)
        self.assertTrue(fm["description"].startswith("Use this skill"))

    def test_folded_description(self):
        code, out = run(make_skill("name: demo-skill\ndescription: >-\n  Use this skill when a: b.\n  More."))
        self.assertEqual(code, 0, out)

    def test_unquoted_colon_is_rejected(self):
        code, out = run(make_skill("name: demo-skill\ndescription: Use this: it breaks YAML"))
        self.assertEqual(code, 1)
        self.assertIn("invalid YAML", out)

    def test_name_must_match_folder(self):
        code, out = run(make_skill("name: other-name\ndescription: Use this skill when testing."))
        self.assertEqual(code, 1)
        self.assertIn("must match the folder name", out)

    def test_bad_name(self):
        code, out = run(make_skill("name: Bad--Name\ndescription: Use this skill when testing.", name="Bad--Name"))
        self.assertEqual(code, 1)


if __name__ == "__main__":
    unittest.main()
