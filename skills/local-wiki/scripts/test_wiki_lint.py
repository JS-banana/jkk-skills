"""Unit and CLI regression tests for wiki_lint.py (standard library only)."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

SCRIPT = Path(__file__).with_name("wiki_lint.py").resolve()


class WikiLintTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, rel: str, content: str = "") -> Path:
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def run_lint(self, wiki_dir: Path, *args) -> tuple[subprocess.CompletedProcess, dict]:
        proc = subprocess.run(
            [sys.executable, "-B", str(SCRIPT), str(wiki_dir), "--json", *map(str, args)],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotIn("Traceback", proc.stderr, proc.stderr)
        data = json.loads(proc.stdout) if proc.stdout.strip() else {}
        return proc, data

    def git_init_and_commit(self, repo: Path, rel_file: str, content: str, commit_date: str):
        subprocess.run(["git", "init", "-q", str(repo)], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.email", "t@example.com"], check=True)
        subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test"], check=True)
        target = repo / rel_file
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(content, encoding="utf-8")
        subprocess.run(["git", "-C", str(repo), "add", rel_file], check=True)
        env = {
            "GIT_AUTHOR_DATE": f"{commit_date}T12:00:00Z",
            "GIT_COMMITTER_DATE": f"{commit_date}T12:00:00Z",
            "PATH": "/usr/bin:/bin:/usr/local/bin:/opt/homebrew/bin",
        }
        subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "init"], env=env, check=True)

    def make_minimal_wiki(self, wiki: Path | None = None) -> Path:
        w = wiki or self.root
        (w / "index.md").parent.mkdir(parents=True, exist_ok=True)
        (w / "index.md").write_text("# Index\n\n- [note.md](note.md)\n", encoding="utf-8")
        (w / "log.md").write_text("# Log\n\n## [2026-09-01] init | Initialized\n- Created\n", encoding="utf-8")
        return w

    def test_block_lists_inline_comments_block_scalars_and_quoted_commas(self):
        w = self.make_minimal_wiki()
        self.git_init_and_commit(w, "src/app.py", "print(1)\n", "2026-09-10")
        self.write(
            "note.md",
            """---
type: research  # page type
title: >-
  A folded title
  across two lines
updated: 2026-09-01  # agent updated
status: verified  # checked
tags: ["a, b", "c#d"]
sources:
  - https://example.com/spec#section-1
watch:
  - src/app.py
---

# Note
Body text.
""",
        )
        proc, data = self.run_lint(w, "--today", "2026-09-15")
        self.assertEqual(proc.returncode, 1)
        checks = [(f["check"], f["severity"], f["page"]) for f in data["findings"]]
        # Block-list `watch` must trigger real code-drift (not silent info),
        # and no frontmatter / provenance errors should fire.
        self.assertEqual(checks, [("code-drift", "warning", "note.md")])
        self.assertIn("2026-09-10", data["findings"][0]["detail"])

    def test_non_string_status_reports_error_without_crashing(self):
        w = self.make_minimal_wiki()
        self.write(
            "note.md",
            """---
type: reference
updated: 2026-09-01
status:
  - draft
  - verified
---

# Broken status
""",
        )
        proc, data = self.run_lint(w)
        self.assertEqual(proc.returncode, 1)
        fm_errors = [f for f in data["findings"] if f["check"] == "frontmatter" and f["severity"] == "error"]
        self.assertTrue(any("status" in f["detail"] for f in fm_errors), data["findings"])

    def test_code_blocks_inline_code_reference_links_and_external_relative_links(self):
        wiki = self.root / "knowledge"
        self.make_minimal_wiki(wiki)
        self.write("AGENTS.md", "# Root agents\n")
        self.write(
            "knowledge/index.md",
            """# Index

- [note.md](note.md)
- [ref-target.md][ref1]

[ref1]: ref-target.md
""",
        )
        self.write(
            "knowledge/note.md",
            """---
type: concept
updated: 2026-09-01
status: verified
---

See [agents](../AGENTS.md) and `[inline](missing-inline.md)`.

```markdown
[fenced](missing-fenced.md)
```

~~~~markdown
[tilde](missing-tilde.md)
~~~~

````markdown
```
nested
```
[quad](missing-quad.md)
````
""",
        )
        self.write(
            "knowledge/ref-target.md",
            """---
type: concept
updated: 2026-09-01
status: verified
---

Referenced only via reference-style link definition.
""",
        )
        proc, data = self.run_lint(wiki)
        self.assertEqual(proc.returncode, 0, data["findings"])
        self.assertEqual(data["findings"], [])

    def test_external_relative_missing_link_is_still_dead_link(self):
        wiki = self.root / "knowledge"
        self.make_minimal_wiki(wiki)
        self.write(
            "knowledge/note.md",
            """---
type: concept
updated: 2026-09-01
status: verified
---

See [missing](../DOES-NOT-EXIST.md).
""",
        )
        proc, data = self.run_lint(wiki)
        self.assertEqual(proc.returncode, 1)
        self.assertTrue(any(f["check"] == "dead-link" for f in data["findings"]))

    def test_nested_git_repo_skipped_in_scan_but_resolved_for_watch(self):
        w = self.make_minimal_wiki()
        # Upstream clone sits inside the workspace root with its own .git and docs.
        upstream = w / "upstream-repo"
        self.git_init_and_commit(upstream, "src/tool.ts", "export const x = 1;\n", "2026-09-12")
        self.write("upstream-repo/README.md", "# Upstream doc with [broken](nope.md)\n")
        self.write(
            "note.md",
            """---
type: study
updated: 2026-09-01
status: verified
watch:
  - upstream-repo/src/tool.ts
---

Study of upstream tool.
""",
        )
        proc, data = self.run_lint(w, "--today", "2026-09-15")
        self.assertEqual(proc.returncode, 1)
        # Upstream README must NOT be scanned as a wiki page.
        self.assertEqual(data["pages"], 3)
        checks = [(f["check"], f["page"]) for f in data["findings"]]
        self.assertEqual(checks, [("code-drift", "note.md")])

    def test_info_only_returns_exit_zero(self):
        w = self.make_minimal_wiki()
        long_body = "\n".join(f"Line {i}" for i in range(120))
        self.write(
            "note.md",
            f"""---
type: concept
updated: 2026-09-01
status: verified
---

# Long page

{long_body}
""",
        )
        proc, data = self.run_lint(w)
        self.assertEqual(proc.returncode, 0, data["findings"])
        self.assertEqual(data["counts"]["info"], 1)
        self.assertEqual(data["counts"]["warning"], 0)
        self.assertEqual(data["counts"]["error"], 0)

    def test_capture_and_exclude_options(self):
        w = self.make_minimal_wiki()
        self.write(
            "note.md",
            """---
type: concept
updated: 2026-09-01
status: verified
---
ok
""",
        )
        self.write(
            "capture/inbox.md",
            """---
type: capture
---
https://example.com — quick thought
""",
        )
        self.write("session-state.md", "# Unstructured handoff note\n")
        proc, data = self.run_lint(w, "--exclude", "session-state.md")
        self.assertEqual(proc.returncode, 0, data["findings"])
        self.assertEqual(data["findings"], [])

    def test_custom_index_no_log_no_frontmatter_flags(self):
        self.write("README.md", "# Hub\n\n- [a](docs/a.md)\n")
        self.write("docs/a.md", "# A\n\nNo frontmatter needed.\n")
        self.write("CLAUDE.md", "@AGENTS.md\n")
        proc, data = self.run_lint(
            self.root,
            "--index", "README.md",
            "--no-log",
            "--no-frontmatter",
            "--exclude", "CLAUDE.md",
        )
        self.assertEqual(proc.returncode, 0, data["findings"])
        self.assertEqual(data["findings"], [])

        # Dead link still caught in --no-frontmatter mode.
        self.write("docs/a.md", "# A\n\nBroken [x](missing.md).\n")
        proc2, data2 = self.run_lint(
            self.root,
            "--index", "README.md",
            "--no-log",
            "--no-frontmatter",
            "--exclude", "CLAUDE.md",
        )
        self.assertEqual(proc2.returncode, 1)
        self.assertTrue(any(f["check"] == "dead-link" for f in data2["findings"]))


if __name__ == "__main__":
    unittest.main()
