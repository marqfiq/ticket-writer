"""Tests for skills/ticket-writer/scripts/local_tickets.py."""
import io
import json
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "skills" / "ticket-writer" / "scripts"))

import check_ticket  # noqa: E402
import local_tickets as lt  # noqa: E402

GOOD_BODY = (ROOT / "examples" / "05-refine-csv-export" / "after.md").read_text()


def run(*args, stdin=""):
    out, err = io.StringIO(), io.StringIO()
    with redirect_stdout(out), redirect_stderr(err), mock.patch.object(sys, "stdin", io.StringIO(stdin)):
        code = lt.main(list(args))
    return code, out.getvalue(), err.getvalue()


class LocalTicketsTest(unittest.TestCase):
    def setUp(self):
        self.repo = Path(tempfile.mkdtemp())
        subprocess.run(["git", "init", "-q"], cwd=self.repo, check=True)
        (self.repo / "src").mkdir()
        self.base = ["--cwd", str(self.repo / "src")]  # run from a subfolder: tickets go to the repo root

    def new(self, title, body=GOOD_BODY, type_="feature", *extra):
        code, out, err = run(*self.base, "new", "--title", title, "--type", type_, *extra, stdin=body)
        self.assertEqual(code, 0, err)
        return json.loads(out)

    def test_new_assigns_sequential_ids_at_repo_root(self):
        a = self.new("Add CSV export to reports")
        b = self.new("Fix duplicate invoice emails", type_="bug")
        self.assertEqual((a["id"], b["id"]), ("T-001", "T-002"))
        self.assertTrue(Path(a["path"]).resolve().is_relative_to((self.repo / "tickets").resolve()))
        self.assertTrue(Path(a["path"]).name.startswith("T-001-add-csv-export-to-reports"))

    def test_file_has_front_matter_title_and_no_duplicate_heading(self):
        info = self.new("Add CSV export to reports")
        text = Path(info["path"]).read_text()
        self.assertTrue(text.startswith("---\nid: T-001\ntitle: \"Add CSV export to reports\"\ntype: feature\nstatus: open\n"))
        self.assertEqual(text.count("# Add CSV export"), 1)  # the body's own H1 was replaced

    def test_saved_ticket_passes_the_checker(self):
        info = self.new("Add CSV export to each report on the reports page")
        r = check_ticket.check(Path(info["path"]).read_text())
        self.assertEqual(r.title, "Add CSV export to each report on the reports page")
        self.assertEqual(r.ticket_type, "feature")
        self.assertEqual(r.verdict, "ready", check_ticket.format_text(r))

    def test_index_lists_open_and_closed(self):
        self.new("Add CSV export to reports")
        self.new("Remove the legacy v1 webhook endpoints", type_="task")
        self.assertEqual(run(*self.base, "set-status", "T-002", "done")[0], 0)
        index = (self.repo / "tickets" / "README.md").read_text()
        open_part, closed_part = index.split("## Closed")
        self.assertIn("T-001", open_part)
        self.assertIn("T-002", closed_part)
        self.assertNotIn("T-002", open_part)

    def test_search_ranks_title_matches_first(self):
        self.new("Add CSV export to reports")
        self.new("Rate limit the public search API", body="## Why\nScrapers hit search. Mentions export once.\n")
        code, out, _ = run(*self.base, "search", "csv", "export")
        self.assertEqual(code, 0)
        self.assertTrue(out.startswith("T-001"))
        code, out, _ = run(*self.base, "search", "kubernetes")
        self.assertIn("No matching", out)

    def test_list_filters_by_status(self):
        self.new("Add CSV export to reports")
        self.new("Upgrade the Postgres client", type_="task")
        run(*self.base, "set-status", "T-001", "done")
        _, out, _ = run(*self.base, "list")
        self.assertNotIn("T-001", out)
        self.assertIn("T-002", out)
        _, out, _ = run(*self.base, "list", "--status", "all")
        self.assertIn("T-001", out)

    def test_set_status_keeps_body(self):
        info = self.new("Add CSV export to reports")
        before = Path(info["path"]).read_text().split("---", 2)[2]
        run(*self.base, "set-status", "T-001", "in-progress")
        after_text = Path(info["path"]).read_text()
        self.assertIn("status: in-progress", after_text)
        self.assertEqual(after_text.split("---", 2)[2], before)

    def test_custom_dir_and_prefix(self):
        code, out, err = run("--cwd", str(self.repo), "--dir", "docs/tickets", "new", "--title", "Add SSO",
                             "--type", "feature", "--prefix", "WEB", stdin="## Why\nEnterprise customers asked.\n")
        self.assertEqual(code, 0, err)
        self.assertEqual(json.loads(out)["id"], "WEB-001")
        self.assertTrue((self.repo / "docs" / "tickets" / "README.md").exists())

    def test_errors(self):
        self.assertEqual(run(*self.base, "new", "--title", "Empty", "--type", "bug", stdin="   ")[0], 2)
        self.assertEqual(run(*self.base, "set-status", "T-999", "done")[0], 1)
        self.assertEqual(run(*self.base, "show", "T-999")[0], 1)

    def test_titles_with_quotes_and_pipes(self):
        info = self.new('Show "Saved" | toast after export')
        meta = lt.parse(Path(info["path"]))
        self.assertEqual(meta["title"], 'Show "Saved" | toast after export')
        self.assertIn("\\|", (self.repo / "tickets" / "README.md").read_text())


if __name__ == "__main__":
    unittest.main()
