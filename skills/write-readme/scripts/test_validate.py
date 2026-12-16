"""CLI regressions using real, isolated documents and assets (standard library only)."""

from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


SCRIPT = Path(__file__).with_name("validate.py").resolve()


class ValidateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name)

    def write(self, name, content=""):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")
        return path

    def run_cli(self, *args):
        return subprocess.run([sys.executable, str(SCRIPT), *map(str, args)], cwd=self.root,
                              capture_output=True, text=True, check=False)

    def readme(self, content):
        path = self.write("README.md", content)
        return self.run_cli("--readme", path)

    def assert_pass(self, result):
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertIn("PASS static checks only", result.stdout)
        self.assertIn("external URLs are not verified", result.stdout)
        self.assertNotIn("Traceback", result.stderr)

    def test_code_fences_comments_and_indented_examples_do_not_leak(self):
        result = self.readme('''# Real title

<!-- <h1>Hidden</h1> [bad](missing.md)
![bad](missing.png) -->
```html
<h1>Example</h1>
[bad](missing.md)
```
  ~~~~html
<h1>Example</h1>
<img src="missing.png">
  ~~~~
````markdown
```html
<h1>Nested example</h1>
```
[bad](missing.md)
````

    <h1>Indented example</h1>
    [bad](missing.md)

`[inline](missing.md)`
[real](#real-title)
''')
        self.assert_pass(result)
        self.assertNotIn("H1 headings", result.stdout)

    def test_code_example_headings_do_not_create_anchors(self):
        result = self.readme('# Real\n\n~~~html\n<h1>Example</h1>\n~~~\n[link](#example)\n')
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing document anchor '#example'", result.stdout)

    def test_mixed_html_markdown_encoded_paths_and_duplicate_anchors(self):
        self.write("docs/Usage guide.md", "# Usage\n## More\n## More\n")
        self.write("assets/icon one.png")
        self.write("assets/2.png")
        result = self.readme('''<h1 align="center">My Project</h1>

<p><a href="docs/Usage%20guide.md#more-1">Usage</a>
<img src="assets/icon%20one.png" srcset="assets/icon%20one.png 1x, assets/2.png 2x"></p>

[usage][guide]
[guide]: <docs/Usage guide.md#usage> "Guide"

![logo][]
[logo]: assets/2.png

[guide]
[home](#my-project)
[second](#repeat-1)
[third](#repeat-1-1)
[Chinese](#你好-世界)
[explicit](#custom)
[foot](#foot)
[query](docs/Usage%20guide.md?plain=1#more)
## Repeat
## Repeat
## Repeat-1
## 你好 世界
<a id="custom"></a><a name="foot"></a>
''')
        self.assert_pass(result)

    def test_every_common_reference_form_reports_missing_files(self):
        result = self.readme('''# Project
[inline](missing-inline.md) ![image](missing-image.png)
<a href="missing-href.md">link</a>
<img src="missing-src.png" srcset="missing-small.png 1x, missing-large.png 2x">
[reference][ref]
[ref]: missing-ref.md
![collapsed][]
[collapsed]: missing-collapsed.png
[shortcut]
[shortcut]: missing-shortcut.md
[![badge](missing-badge.svg)](missing-badge-target.md)
''')
        self.assertEqual(result.returncode, 1)
        for ref in ("inline.md", "image.png", "href.md", "src.png", "small.png", "large.png",
                    "ref.md", "collapsed.png", "shortcut.md", "badge.svg", "badge-target.md"):
            self.assertIn(f"'missing-{ref}'", result.stdout)

    def test_local_and_cross_document_anchors_fail_but_external_stay_offline(self):
        self.write("docs.md", "# Existing\n")
        result = self.readme('''# Project
[local](#absent)
[cross](docs.md#absent)
[external](https://nonexistent.invalid/page#absent)
''')
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing document anchor '#absent'", result.stdout)
        self.assertIn("missing document anchor 'docs.md#absent'", result.stdout)
        self.assertNotIn("nonexistent.invalid", result.stdout)

    def test_setext_inline_code_html_entities_and_punctuation_in_anchors(self):
        result = self.readme('''Project
=======

[one](#use-foo--bar)
[two](#hello-world)
[three](#café)
## Use `foo` &amp; bar!
Hello **world**
--------------
## Café
''')
        self.assert_pass(result)

    def test_parentheses_escaped_path_and_root_relative_path(self):
        self.write(".git/HEAD", "ref: refs/heads/main")
        self.write("docs/file(1).md", "# One\n")
        self.write("assets/hash#icon.png")
        path = self.write("sub/README.md", r'''# Project
[balanced](../docs/file(1).md#one)
[escaped](../docs/file\(1\).md)
[root](/docs/file(1).md#one)
![encoded](../assets/hash%23icon.png)
''')
        self.assert_pass(self.run_cli("--readme", path))

    def test_style_and_explained_placeholders_are_warnings(self):
        result = self.readme('''# One
# Two

Use {{name}} in your template; replace OWNER/REPO with your repository.
[template](https://github.com/OWNER/REPO)
![badge](https://img.shields.io/badge/test-pass-green?style=flat)
![badge](https://img.shields.io/badge/test-pass-green?style=plastic)
```
command
```
''')
        self.assert_pass(result)
        self.assertIn("WARN", result.stdout)

    def test_skill_checks_declared_files_without_historical_layout_rules(self):
        self.write("references/custom.md", "# Custom\n")
        self.write("references/README-anatomy.md", "historical filename is not forbidden")
        self.write("SKILL.md", '''---
name: write-readme
description: |
  Write grounded documentation.
---
# Skill
Read `references/custom.md`.
''' + "\n" * 120)
        self.assert_pass(self.run_cli("--skill", self.root))
        self.write("SKILL.md", "---\nname: write-readme\ndescription: Something\n---\n# Skill\nRead `references/missing.md`.\n")
        result = self.run_cli("--skill", self.root)
        self.assertEqual(result.returncode, 1)
        self.assertIn("references/missing.md", result.stdout)

    def test_frontmatter_errors_and_missing_input_are_controlled_failures(self):
        for text in ("# No frontmatter", "---\nname: x\ndescription: ''\n---\n", "---\nname: x\nname: y\ndescription: z\n---\n"):
            with self.subTest(text=text):
                self.write("SKILL.md", text)
                result = self.run_cli("--skill", self.root)
                self.assertEqual(result.returncode, 1)
                self.assertIn("frontmatter", result.stdout)
                self.assertNotIn("Traceback", result.stderr)
        result = self.run_cli("--readme", self.root / "missing.md")
        self.assertEqual(result.returncode, 1)
        self.assertNotIn("Traceback", result.stderr)

    def test_default_skill_location_does_not_depend_on_working_directory(self):
        self.assert_pass(self.run_cli())

    def test_inline_comment_example_does_not_hide_real_errors(self):
        result = self.readme('# Project\nExplain `<!-- comment -->` then [bad](missing.md).\n')
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing.md", result.stdout)

    def test_container_code_examples_warn_without_false_link_failures(self):
        result = self.readme('# Project\n\n> ```html\n> <h1>Example</h1>\n> [bad](missing.md)\n> ```\n\n[home](#project)\n')
        self.assert_pass(result)
        self.assertIn("not fully parsed", result.stdout)
        self.assertNotIn("H1 headings", result.stdout)

    def test_emphasis_code_underscores_and_escaped_link_examples(self):
        result = self.readme(r"""# Project
## A _good_ heading
## Use `_name_`
[one](#a-good-heading)
[two](#use-_name_)
\[example](missing.md)
""")
        self.assert_pass(result)

    def test_html_pre_code_examples_do_not_leak_or_open_markdown_fences(self):
        result = self.readme('''# Project
<pre
class="example"><code>
<h1>Example heading</h1>
[example](missing-markdown.md)
<a href="missing-html.md">Example</a>
```html
<!-- An example comment need not close.
</code></pre>
<code>[inline example](missing-inline.md)</code>
[real](#project)
''')
        self.assert_pass(result)
        self.assertNotIn("H1 headings", result.stdout)
        self.assertNotIn("unclosed", result.stdout)
        result = self.readme('# Project\n<pre><h1>Example</h1></pre>\n[real](missing-real.md)\n')
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing-real.md", result.stdout)
        result = self.readme('# Project\n<code><h1>Example</h1></code>\n[real](#example)\n')
        self.assertEqual(result.returncode, 1)
        self.assertIn("missing document anchor", result.stdout)

    def test_reference_link_combining_mark_and_emoji_heading_anchors_warn(self):
        self.write("guide.md", "# Guide\n")
        for heading, anchor in (("[Guide][ref]", "guide"), ("![Logo][ref]", "logo"),
                                ("Cafe\u0301", "cafe%CC%81"), ("Launch 🚀", "launch"),
                                ("Status :rocket:", "status")):
            with self.subTest(heading=heading):
                result = self.readme(f'# Project\n## {heading}\n[ref]: guide.md\n[section](#{anchor})\n')
                self.assert_pass(result)
                self.assertIn("not fully parsed", result.stdout)

    def test_complex_heading_warning_propagates_to_cross_document_anchors(self):
        self.write("guide.md", "# Guide\n## [More][ref]\n[ref]: https://example.invalid\n")
        result = self.readme('# Project\n[first](guide.md#more)\n[second](guide.md#more-again)\n')
        self.assert_pass(result)
        self.assertEqual(result.stdout.count("needs review"), 2)

    def test_basic_inline_link_image_and_code_heading_anchors_still_checked(self):
        self.write("guide.md", "# Guide\n")
        self.write("logo.png")
        result = self.readme('''# Project
## [Guide](guide.md) ![Logo](logo.png) `command`
[section](#guide-logo-command)
''')
        self.assert_pass(result)
        self.assertNotIn("not fully parsed", result.stdout)

    def test_html_code_in_heading_warns_without_masking_later_links(self):
        result = self.readme('''# Project
<h2>Use <code>name</code></h2>
[section](#use-name)
''')
        self.assert_pass(result)
        self.assertIn("HTML code inside a heading", result.stdout)
        self.assertIn("needs review", result.stdout)

    def test_uncertain_syntax_is_a_warning(self):
        result = self.readme('''# Project
[not-a-link][unknown]
<img srcset="data:image/png;base64,AAA 1x">
[broken syntax](unterminated
''')
        self.assert_pass(result)
        self.assertIn("undefined reference label", result.stdout)
        self.assertIn("not checked", result.stdout)
        self.assertIn("could not be fully parsed", result.stdout)

    def test_missing_image_alt_warns_without_failing(self):
        self.write("a.png")
        messages = ("<img> element has no alt attribute", "Markdown image has empty alt text")
        warned = self.readme('''# Project
<img src="a.png">
![](a.png)
''')
        self.assert_pass(warned)
        for message in messages:
            self.assertIn(message, warned.stdout)

        clean = self.readme('''# Project
<img src="a.png" alt="">
![App screenshot](a.png)
''')
        self.assert_pass(clean)
        for message in messages:
            self.assertNotIn(message, clean.stdout)


if __name__ == "__main__":
    unittest.main()
