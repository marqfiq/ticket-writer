"""Tests for skills/ticket-writer/scripts/check_ticket.py. Run: python3 -m unittest discover tests"""
import io
import json
import sys
import unittest
from contextlib import redirect_stdout
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "ticket-writer" / "scripts"))

import check_ticket as ct  # noqa: E402

FIXTURES = ROOT / "tests" / "fixtures"
EXAMPLES = ROOT / "examples"


def ids(report):
    return {f.id for f in report.findings}


class TestExamples(unittest.TestCase):
    """Every finished example ticket in the repo must pass. This keeps the docs honest."""

    def test_example_tickets_are_ready(self):
        files = [p for p in EXAMPLES.rglob("*.md")
                 if p.name.startswith("ticket") or p.name == "after.md"]
        self.assertGreaterEqual(len(files), 5)
        for path in files:
            with self.subTest(path=path.relative_to(ROOT)):
                r = ct.check(path.read_text())
                self.assertEqual(r.verdict, "ready", ct.format_text(r))
                self.assertGreaterEqual(r.score, 90)

    def test_before_example_is_not_ready(self):
        r = ct.check((EXAMPLES / "05-refine-csv-export" / "before.md").read_text())
        self.assertEqual(r.verdict, "not_ready")
        self.assertIn("acceptance-criteria", ids(r))
        self.assertIn("vague-language", ids(r))


class TestTitle(unittest.TestCase):
    def test_generic_titles(self):
        for t in ["Fix bug", "Update", "Improvements", "bug report", "Feature request"]:
            with self.subTest(title=t):
                r = ct.check("Some body text " * 10, title=t)
                self.assertIn("title", ids(r))

    def test_plain_text_first_line_is_title(self):
        r = ct.check("Add dark mode to the settings page\n\nUsers asked for it.")
        self.assertEqual(r.title, "Add dark mode to the settings page")

    def test_h1_is_title(self):
        r = ct.check("# Add dark mode to settings\n\n## Why\nUsers work at night.")
        self.assertEqual(r.title, "Add dark mode to settings")

    def test_missing_title(self):
        r = ct.check("## Why\nBecause.\n")
        self.assertIn("title", ids(r))


class TestTypeDetection(unittest.TestCase):
    def test_type_comment_wins(self):
        r = ct.check("<!-- ticket-writer: type=spike -->\n## Steps to reproduce\n1. a\n2. b", title="Investigate x")
        self.assertEqual((r.ticket_type, r.type_source), ("spike", "type comment"))

    def test_type_line(self):
        r = ct.check("Type: Bug\n\nsomething", title="Export fails for big files")
        self.assertEqual(r.ticket_type, "bug")

    def test_labels(self):
        r = ct.check("body", title="Do the thing", labels=["enhancement"])
        self.assertEqual(r.ticket_type, "feature")
        r = ct.check("body", title="Do the thing", labels=["type::bug"])
        self.assertEqual(r.ticket_type, "bug")

    def test_sections_bug(self):
        r = ct.check("## Expected behavior\nx\n## Actual behavior\ny", title="Export broken")
        self.assertEqual(r.ticket_type, "bug")

    def test_title_heuristics(self):
        cases = {
            "Investigate moving exports to a queue": "spike",
            "Fix login redirect loop": "bug",
            "Checkout crashes on Safari": "bug",
            "Upgrade React to 19": "task",
            "Add CSV export": "feature",
        }
        for title, expected in cases.items():
            with self.subTest(title=title):
                self.assertEqual(ct.check("text", title=title).ticket_type, expected)

    def test_bug_keywords_in_body(self):
        r = ct.check("some people can't log in since this morning", title="Login is weird")
        self.assertEqual((r.ticket_type, r.type_source), ("bug", "keywords"))

    def test_explicit_type_argument(self):
        self.assertEqual(ct.check("x", title="Add y", ticket_type="epic").ticket_type, "epic")
        with self.assertRaises(ValueError):
            ct.check("x", title="Add y", ticket_type="nonsense")


class TestBug(unittest.TestCase):
    def test_github_issue_form_bug(self):
        r = ct.check((FIXTURES / "github_form_bug.md").read_text(),
                     title="Export to PDF fails with 500 for retros over 5k cards")
        self.assertEqual(r.ticket_type, "bug")
        self.assertNotIn("repro", ids(r))
        self.assertNotIn("expected", ids(r))
        # "_No response_" sections count as empty
        self.assertIn("env", ids(r))

    def test_bug_missing_repro(self):
        r = ct.check("<!-- ticket-writer: type=bug -->\n## Summary\nIt breaks sometimes for some users.\n",
                     title="Fix export failure")
        self.assertIn("repro", ids(r))
        self.assertIn("expected", ids(r))
        self.assertEqual(r.verdict, "not_ready")


class TestSpikeAndEpic(unittest.TestCase):
    def test_spike_without_timebox(self):
        body = ("<!-- ticket-writer: type=spike -->\n## Question\nCan we move PDF export to a queue "
                "without making it slower?\n## Deliverable\nA recommendation doc.\n")
        r = ct.check(body, title="Investigate PDF export queue")
        self.assertIn("timebox", ids(r))

    def test_spike_timebox_needs_duration(self):
        body = ("<!-- ticket-writer: type=spike -->\n## Question\nCan we?\n## Timebox\nShort\n"
                "## Deliverable\nDoc\n")
        r = ct.check(body, title="Investigate PDF export queue")
        self.assertTrue(any(f.id == "timebox" and "duration" in f.message for f in r.findings))

    def test_epic_fixture(self):
        r = ct.check((FIXTURES / "epic.md").read_text())
        self.assertEqual(r.ticket_type, "epic")
        self.assertEqual(r.verdict, "ready", ct.format_text(r))


class TestAcceptanceCriteria(unittest.TestCase):
    def test_vague_criteria_flagged(self):
        body = ("## Why\nPeople need to export reports for finance reviews every month.\n"
                "## Acceptance criteria\n- Export is fast\n- Works properly for big teams\n"
                "- Shows an error when the export fails\n")
        r = ct.check(body, title="Add CSV export to reports")
        msgs = [f.message for f in r.findings if f.id == "acceptance-criteria"]
        self.assertTrue(any("unmeasurable" in m for m in msgs), msgs)

    def test_measurable_criteria_not_flagged(self):
        body = ("## Why\nPeople need to export reports for finance reviews every month.\n"
                "## Acceptance criteria\n- Export of 10k rows completes in under 3 seconds\n"
                "- Shows \"Export failed, try again\" when the request fails\n")
        r = ct.check(body, title="Add CSV export to reports")
        self.assertFalse(any("unmeasurable" in f.message for f in r.findings))

    def test_regression_phrase_not_vague(self):
        body = "## Acceptance criteria\n- The old export still works\n- Error shows when it fails\n"
        r = ct.check(body, title="Add CSV export to reports")
        self.assertFalse(any("unmeasurable" in f.message for f in r.findings))

    def test_given_when_then(self):
        body = ("## Why\nAdmins need control over defaults for their whole team.\n"
                "## Acceptance criteria\nGiven an admin\nWhen they pick a template\nThen new retros use it\n"
                "Given a member\nWhen they open settings\nThen the option is not shown\n")
        r = ct.check(body, title="Let admins set a default template")
        self.assertNotIn("Only", " ".join(f.message for f in r.findings))

    def test_too_many_criteria(self):
        items = "\n".join(f"- Field {i} shows value {i}" for i in range(12))
        r = ct.check(f"## Acceptance criteria\n{items}\n", title="Add a big settings page")
        self.assertTrue(any("12 acceptance criteria" in f.message for f in r.findings))

    def test_edge_cases_required_for_features(self):
        body = "## Acceptance criteria\n- A button appears\n- Clicking it downloads a file\n"
        r = ct.check(body, title="Add CSV export to reports")
        self.assertIn("edge-cases", ids(r))

    def test_done_when_counts_for_tasks(self):
        body = ("<!-- ticket-writer: type=task -->\n## Why\nThe library is end of life in March.\n"
                "## Done when\n- [ ] Version 16 is installed\n- [ ] All 412 tests pass\n")
        r = ct.check(body, title="Upgrade Postgres client to 16")
        self.assertNotIn("acceptance-criteria", ids(r))


class TestPlaceholdersAndQuestions(unittest.TestCase):
    def test_placeholders(self):
        r = ct.check("## Why\nTBD\n## What\n<describe the change>\n", title="Add a thing to the page")
        f = [f for f in r.findings if f.id == "placeholders"]
        self.assertTrue(f)
        self.assertIn("TBD", f[0].message)
        self.assertIn("<describe the change>", f[0].message)

    def test_placeholders_ignored_in_code_and_open_questions(self):
        body = ("## Why\nA reason that is long enough to count here.\n"
                "```\n// TODO: not a placeholder\n<div>html</div>\n```\n"
                "## Open questions\n- TBD who owns this\n")
        r = ct.check(body, title="Add a thing to the page")
        self.assertNotIn("placeholders", ids(r))

    def test_html_tags_and_emails_not_placeholders(self):
        body = "## Why\nSee <details> and <br> and <https://example.com> and <a@b.com> for the reasoning.\n"
        r = ct.check(body, title="Add a thing to the page")
        self.assertNotIn("placeholders", ids(r))

    def test_blocking_questions(self):
        text = (EXAMPLES / "01-feature-recurring-retros" / "ticket.md").read_text()
        text = text.replace("[non-blocking]", "[blocking]")
        r = ct.check(text)
        self.assertEqual(r.verdict, "blocked")
        self.assertEqual(r.blocking_questions, 1)


class TestHeadings(unittest.TestCase):
    def test_bold_and_colon_headings(self):
        body = ("**Why**\nTeams lose track of action items between retros every sprint.\n\n"
                "Acceptance criteria:\n- Items carry over with their owner\n- Deleted items do not carry over\n")
        r = ct.check(body, title="Carry open action items into the next retro")
        self.assertIn("Why", r.sections_found)
        self.assertIn("Acceptance criteria", r.sections_found)

    def test_heading_normalization(self):
        self.assertEqual(ct.classify_heading("Acceptance Criteria (required)"), "ac")
        self.assertEqual(ct.classify_heading("✅ Acceptance criteria"), "ac")
        self.assertEqual(ct.classify_heading("Steps to Reproduce:"), "repro")
        self.assertEqual(ct.classify_heading("Non-goals"), "out_of_scope")
        self.assertIsNone(ct.classify_heading("Next steps"))
        self.assertIsNone(ct.classify_heading("Random heading"))

    def test_required_sections(self):
        r = ct.check("## Why\nreason reason reason reason reason reason reason reason\n",
                     title="Add a thing to the page", required=["Rollout plan"])
        self.assertIn("required-section", ids(r))


class TestCli(unittest.TestCase):
    def run_cli(self, *args):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = ct.main(list(args))
        return code, buf.getvalue()

    def test_json_output(self):
        code, out = self.run_cli(str(EXAMPLES / "02-bug-duplicate-emails" / "ticket.md"), "--format", "json")
        self.assertEqual(code, 0)
        data = json.loads(out)
        self.assertEqual(data["ticket_type"], "bug")
        self.assertIn("score", data)

    def test_min_score_exit_code(self):
        code, _ = self.run_cli(str(EXAMPLES / "05-refine-csv-export" / "before.md"), "--min-score", "80")
        self.assertEqual(code, 1)
        code, _ = self.run_cli(str(EXAMPLES / "05-refine-csv-export" / "after.md"), "--min-score", "80")
        self.assertEqual(code, 0)

    def test_missing_file(self):
        code, _ = self.run_cli("/nonexistent/file.md")
        self.assertEqual(code, 2)

    def test_markdown_output(self):
        _, out = self.run_cli(str(EXAMPLES / "05-refine-csv-export" / "before.md"), "--format", "markdown")
        self.assertIn("Ticket readiness", out)


if __name__ == "__main__":
    unittest.main()
