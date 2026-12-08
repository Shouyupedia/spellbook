#!/usr/bin/env python3
"""Regression test for docs-style's lint_docs.py, run through its command line.

Usage: python3 tests/docs-style-lint.py
"""
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "skills" / "docs-style" / "scripts" / "lint_docs.py"


def run_linter(*args):
    """Run the linter and return its exit code and output."""
    result = subprocess.run(
        [sys.executable, "-I", str(SCRIPT), *map(str, args)],
        capture_output=True, text=True, encoding="utf-8",
    )
    return result.returncode, result.stdout


class LintDocsTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.dir = Path(tmp.name)

    def lint(self, text, *flags):
        """Lint text as one Markdown file and return the exit code and the JSON report."""
        doc = self.dir / "doc.md"
        doc.write_text(text, encoding="utf-8")
        code, out = run_linter(doc, "--json", *flags)
        return code, json.loads(out)

    def findings(self, text, *flags):
        """Return (rule ID, line number) for each finding in text."""
        _, report = self.lint(text, *flags)
        return [(issue["rule_id"], issue["line_number"]) for issue in report["issues"]]

    def test_finding_names_rule_line_match_and_guidance(self):
        code, report = self.lint("# Access\n\nAdd the host to the whitelist.\n")
        self.assertEqual(code, 1)
        self.assertEqual((report["scanned_files"], report["errors"], report["warnings"]), (1, 1, 0))
        issue = report["issues"][0]
        self.assertEqual(
            (issue["rule_id"], issue["severity"], issue["line_number"], issue["matched_text"]),
            ("GDG-010", "ERROR", 3, "whitelist"),
        )
        self.assertIn("allowlist", issue["guidance"])

    def test_text_output_gives_location_and_totals(self):
        doc = self.dir / "doc.md"
        doc.write_text("Add the host to the whitelist.\n", encoding="utf-8")
        code, out = run_linter(doc)
        self.assertEqual(code, 1)
        self.assertIn(f"{doc}:1 [GDG-010", out)
        self.assertIn("1 error(s), 0 warning(s).", out)

    def test_warnings_fail_only_with_strict(self):
        text = "This flag is currently ignored.\n"
        code, report = self.lint(text)
        self.assertEqual((code, report["warnings"]), (0, 1))
        code, _ = self.lint(text, "--strict")
        self.assertEqual(code, 1)

    def test_ignore_rules_drops_the_named_rules(self):
        text = "# Setup:\n\nThis flag is currently ignored.\n"
        self.assertEqual(self.findings(text), [("GDG-061", 1), ("GDG-020", 3)])
        self.assertEqual(self.findings(text, "--ignore-rules", "GDG-020, GDG-061"), [])

    def test_prose_that_depends_on_context_has_no_findings(self):
        text = (
            "# Use Visual Studio Code\n\n"
            "However, research and testing continue.\n"
            "For example, Linux and macOS are supported.\n"
            "You can not only read the file but also write it.\n"
        )
        self.assertEqual(self.findings(text), [])

    def test_can_not_is_reported(self):
        self.assertEqual(self.findings("You can not undo this.\n"), [("GDG-040", 1)])

    def test_frontmatter_is_skipped_only_at_the_top(self):
        self.assertEqual(self.findings("---\ndescription: simply the master copy\n---\n\nText.\n"), [])
        self.assertEqual(self.findings("Intro.\n\n---\nsimply\n---\n"), [("GDG-001", 4)])

    def test_fenced_code_is_skipped_until_a_bare_closing_fence(self):
        text = (
            "```text\n"
            "simply\n"
            "```python\n"
            "simply\n"
            "```\n"
            "Run it simply.\n"
            "~~~\n"
            "simply\n"
            "~~~\n"
        )
        self.assertEqual(self.findings(text), [("GDG-001", 6)])

    def test_fence_inside_a_blockquote_is_skipped(self):
        text = "> ```\n> simply\n> ```\n> Run it simply.\n"
        self.assertEqual(self.findings(text), [("GDG-001", 4)])

    def test_inline_code_is_skipped(self):
        text = (
            "Run `simply` or ``just ` easily`` here.\n"
            "```simply``` is inline code, not a fence.\n"
            "Run it simply.\n"
        )
        self.assertEqual(self.findings(text), [("GDG-001", 3)])

    def test_indented_fence_marker_outside_a_list_is_not_a_fence(self):
        self.assertEqual(self.findings("    ```\n\nUse a whitelist.\n"), [("GDG-010", 3)])

    def test_fence_indented_inside_a_list_item_is_skipped(self):
        text = "- Step:\n\n    ```text\n    whitelist\n    ```\n\nUse a whitelist.\n"
        self.assertEqual(self.findings(text), [("GDG-010", 7)])

    def test_fence_marker_four_columns_past_list_content_is_not_a_fence(self):
        self.assertEqual(self.findings("- Step:\n\n      ```\n\nUse a whitelist.\n"), [("GDG-010", 5)])

    def test_list_ends_at_a_line_left_of_its_content(self):
        text = "- item\n\n# Heading\n\n    ```\n\nUse a whitelist.\n"
        self.assertEqual(self.findings(text), [("GDG-010", 7)])

    def test_inline_code_does_not_cross_a_line_break(self):
        self.assertEqual(self.findings("The `whitelist\nand `x`.\n"), [("GDG-010", 1)])

    def test_indented_code_comment_is_not_a_heading(self):
        self.assertEqual(self.findings("    # set the port:\n"), [])

    def test_link_destination_is_skipped_but_generic_link_text_is_reported(self):
        self.assertEqual(self.findings("See the [setup guide](https://example.com/easy/master).\n"), [])
        self.assertEqual(self.findings("See [Guide](https://example.com/a(b(c))/blacklist).\n"), [])
        self.assertEqual(self.findings("Read more [here](https://example.com/guide).\n"), [("GDG-030", 1)])

    def test_directory_is_searched_for_markdown_files_only(self):
        (self.dir / "nested").mkdir()
        (self.dir / "nested" / "guide.MD").write_text("Use the whitelist.\n", encoding="utf-8")
        (self.dir / "notes.txt").write_text("Use the whitelist.\n", encoding="utf-8")
        (self.dir / "folder.md").mkdir()
        code, out = run_linter(self.dir, "--json")
        report = json.loads(out)
        self.assertEqual(code, 1)
        self.assertEqual(report["scanned_files"], 1)
        self.assertEqual([issue["rule_id"] for issue in report["issues"]], ["GDG-010"])

    def test_directory_without_markdown_passes(self):
        code, out = run_linter(self.dir, "--json")
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["scanned_files"], 0)

    def test_unusable_paths_are_errors(self):
        text_file = self.dir / "notes.txt"
        text_file.write_text("Plain text.\n", encoding="utf-8")
        latin1 = self.dir / "latin1.md"
        latin1.write_bytes("café\n".encode("latin-1"))
        for path, rule_name in (
            (text_file, "Path"),
            (self.dir / "missing.md", "Path"),
            (latin1, "File encoding"),
        ):
            with self.subTest(path=path.name):
                code, out = run_linter(path, "--json")
                issues = json.loads(out)["issues"]
                self.assertEqual(code, 1)
                self.assertEqual(
                    [(issue["rule_id"], issue["rule_name"]) for issue in issues],
                    [("GDG-ERR", rule_name)],
                )


if __name__ == "__main__":
    unittest.main()
