"""Contract and publication regressions. Run: python3 -m unittest discover -s scripts."""

import copy
import json
import re
from html.parser import HTMLParser
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

import render


class StudyRenderingTests(unittest.TestCase):
    def setUp(self):
        self.study = {
            "version": 1,
            "project": {"name": "Example", "revision": "working tree", "scope": "Static source only"},
            "title": "How does it work?", "summary": "A selective explanation.",
            "overview": {"body": ["Start with a request."], "nodes": [], "edges": []},
            "mechanisms": [], "evidence": [], "next": [],
        }

    def test_orientation_does_not_require_fabricated_mechanisms(self):
        render.validate(self.study)
        page = render.render(self.study)
        self.assertIn("How does it work?", page)
        self.assertNotIn('class="step-panel"', page)
        self.assertNotIn('src="http', page)
        self.assertIn('<link rel="icon" href="data:image/svg+xml,', page)
        self.assertIn('data-nav="overview"><span class="nav-number"', page)

    def test_broken_relationships_and_sources_are_rejected(self):
        cases = []
        source_ref = copy.deepcopy(self.study)
        source_ref["overview"]["nodes"] = [{"id": "entry", "title": "Entry", "summary": "Entry", "evidence": ["missing"]}]
        cases.append(source_ref)
        bad_edge = copy.deepcopy(self.study)
        bad_edge["overview"]["edges"] = [{"from": "missing", "to": "unknown", "label": "Calls"}]
        cases.append(bad_edge)
        bad_branch = copy.deepcopy(self.study)
        bad_branch["mechanisms"] = [{"id": "path", "title": "Path", "question": "Why?", "answer": "Because.", "steps": [{"id": "entry", "title": "Entry", "body": [], "branches": [{"condition": "Ready", "effect": "Continue", "target": "missing"}]}]}]
        cases.append(bad_branch)
        for case in cases:
            with self.subTest(case=case), self.assertRaises(ValueError):
                render.validate(case)

    def test_repository_text_cannot_escape_into_executable_html(self):
        attack = '</script><img src=x onerror="alert(1)"> & `code`'
        self.study["summary"] = attack
        self.study["overview"]["nodes"] = [{"id": "entry", "title": attack, "summary": attack, "evidence": ["source"]}]
        self.study["evidence"] = [{"id": "source", "label": attack, "kind": "implementation", "supports": attack, "excerpt": attack}]
        page = render.render(render.validate(self.study))
        self.assertNotIn('<img src=x', page)
        self.assertIn('&lt;/script&gt;&lt;img', page)
        self.assertEqual(page.count('</script>'), 1)
        exported = render.markdown(self.study)
        self.assertNotIn('<img src=x', exported.split('\n```\n')[0])
        self.assertIn('\n```\n' + attack + '\n```', exported)
        for url in ('javascript:alert(1)', 'data:text/html,hello', '//evil.example/', 'https://good.example/\nx'):
            self.study["evidence"][0]["url"] = url
            with self.subTest(url=url), self.assertRaises(ValueError):
                render.validate(self.study)

    def test_excerpt_range_must_match_rendered_line_numbers(self):
        self.study["evidence"] = [{"id": "source", "label": "Source", "kind": "implementation", "supports": "A statement", "lines": [8, 9], "excerpt": "one line"}]
        with self.assertRaises(ValueError):
            render.validate(self.study)
        self.study["evidence"][0]["excerpt"] = "one line\nsecond line\n"
        render.validate(self.study)

    def test_semantic_prose_is_safe_and_portable(self):
        self.study["terms"] = [{"id": "rpc", "label": "RPC", "definition": "A remote call."}]
        self.study["summary"] = 'Call `<img onerror=x>` with **care** using [[rpc|协议]].'
        self.study["frontmatter"] = {"title": 'A: "quoted" title', "tags": ["study"]}
        page = render.render(render.validate(self.study))
        self.assertIn('<code>&lt;img onerror=x&gt;</code>', page)
        self.assertNotIn('<img onerror=x>', page)
        self.assertIn('href="#term/rpc"', page)
        self.assertIn('id="term/rpc"', page)
        export = render.markdown(self.study)
        self.assertTrue(export.startswith('---\n'))
        self.assertIn('A remote call.', export)
        self.assertNotIn('[[rpc', export)
        self.study["summary"] = 'Unknown [[missing]].'
        with self.assertRaises(ValueError):
            render.validate(self.study)

    def test_group_and_journey_references_are_checked(self):
        self.study["overview"]["groups"] = [{"id": "host", "title": "Host"}]
        self.study["overview"]["nodes"] = [{"id": "entry", "title": "Entry", "summary": "Receives input", "group": "host"}]
        self.study["overview"]["journey"] = [{"title": "Input", "body": "Receives a request"}]
        page = render.render(render.validate(self.study))
        self.assertIn('Receives a request', page)
        self.study["overview"]["nodes"][0]["group"] = "missing"
        with self.assertRaises(ValueError):
            render.validate(self.study)
        self.study["overview"]["nodes"][0]["group"] = "host"
        self.study["overview"]["journey"][0]["evidence"] = ["missing"]
        with self.assertRaises(ValueError):
            render.validate(self.study)

    def test_read_fingerprint_changes_with_supporting_evidence(self):
        self.study["evidence"] = [{"id": "source", "label": "Source", "kind": "implementation", "supports": "Original claim"}]
        self.study["overview"]["nodes"] = [{"id": "entry", "title": "Entry", "summary": "Receives input", "evidence": ["source"]}]
        before = render.render(render.validate(self.study))
        self.study["evidence"][0]["supports"] = "Corrected claim"
        after = render.render(render.validate(self.study))
        pattern = r'data-fingerprint="([a-f0-9]+)"'
        self.assertNotEqual(re.search(pattern, before)[1], re.search(pattern, after)[1])

    def test_map_terms_do_not_nest_links_and_source_focus_is_bounded(self):
        class Links(HTMLParser):
            def __init__(self):
                super().__init__()
                self.depth = 0
                self.nested = False
            def handle_starttag(self, tag, attrs):
                if tag == "a":
                    self.nested |= self.depth > 0
                    self.depth += 1
            def handle_endtag(self, tag):
                if tag == "a":
                    self.depth -= 1
        self.study["terms"] = [{"id": "rpc", "label": "RPC", "definition": "A remote call"}]
        self.study["overview"]["nodes"] = [{"id": "entry", "title": "Entry", "summary": "Uses [[rpc]]", "evidence": ["source"]}]
        self.study["evidence"] = [{"id": "source", "label": "Source", "kind": "implementation", "supports": "A call", "lines": [4, 4], "excerpt": "call()", "focus_lines": [4]}]
        page = render.render(render.validate(self.study))
        parser = Links()
        parser.feed(page)
        self.assertFalse(parser.nested)
        self.assertIn('code-line is-highlight', page)
        self.study["evidence"][0]["focus_lines"] = [5]
        with self.assertRaises(ValueError):
            render.validate(self.study)

    def test_graph_routes_and_annotation_bounds(self):
        self.study["overview"]["nodes"] = [
            {"id": "entry", "title": "Entry", "summary": "Input", "position": [0, 0]},
            {"id": "worker", "title": "Worker", "summary": "Execute", "position": [1, 0]}]
        self.study["overview"]["edges"] = [{"from": "entry", "to": "worker", "label": "Send <request>", "role": "primary"}]
        self.study["overview"]["paths"] = [{"id": "request", "title": "Request", "summary": "Static path", "edges": [0]}]
        self.study["evidence"] = [{"id": "source", "label": "Guard", "kind": "implementation", "supports": "A guard",
            "path": "guard.kt", "lines": [10, 11], "excerpt": 'if (ready) {\n    run("<script>")',
            "reading_goal": "Find the guard", "annotations": [{"lines": [10, 10], "body": "Only when ready"}]}]
        self.study["overview"]["nodes"][0]["evidence"] = ["source"]
        page = render.render(render.validate(self.study))
        self.assertIn('id="relationship/0"', page)
        self.assertIn('href="#relationship/0"', page)
        self.assertIn('Only when ready', render.markdown(self.study))
        self.assertNotIn('<request>', page)
        self.study["evidence"][0]["annotations"][0]["lines"] = [9, 10]
        with self.assertRaises(ValueError):
            render.validate(self.study)
        self.study["evidence"][0]["annotations"][0]["lines"] = [10, 10]
        self.study["overview"]["paths"][0]["edges"] = [1]
        with self.assertRaises(ValueError):
            render.validate(self.study)
        self.study["overview"]["paths"][0]["edges"] = [0]
        self.study["overview"]["nodes"][1]["position"] = [0, 0]
        with self.assertRaises(ValueError):
            render.validate(self.study)

    def test_lexical_colors_preserve_original_source(self):
        from source_reading import highlight_lines
        class Text(HTMLParser):
            def __init__(self):
                super().__init__()
                self.parts = []
            def handle_data(self, data):
                self.parts.append(data)
        samples = [
            ('kotlin', '/* comment\ncontinued */ val x = "</script>&"\n'),
            ('javascript', 'const x = `first\n<script>${value}`;\n// note'),
            ('python', 's = """one\ntwo"""\nif s: print(s)'),
            ('shell', '# note\nprintf "%s" "$HOME"'),
            ('json', '{"name":"<img>","value":12}'),
            ('plain', '<tag> & text')]
        for language, excerpt in samples:
            with self.subTest(language=language):
                lines = highlight_lines(excerpt, language)
                self.assertEqual(len(lines), len(excerpt.splitlines()))
                for actual, expected in zip(lines, excerpt.splitlines()):
                    parser = Text()
                    parser.feed(actual)
                    self.assertEqual(''.join(parser.parts), expected)
                    self.assertNotIn('<script>', actual)
                    self.assertNotIn('<img>', actual)

    def test_unknown_language_is_readable_and_keeps_its_name(self):
        self.study["evidence"] = [{"id": "source", "label": "Source", "kind": "implementation", "supports": "A function", "language": "elixir", "excerpt": "def main, do: :ok"}]
        self.study["overview"]["nodes"] = [{"id": "entry", "title": "Entry", "summary": "Input", "evidence": ["source"]}]
        page = render.render(render.validate(self.study))
        self.assertIn('elixir · Plain text fallback', page)
        self.assertIn('def main, do: :ok', page)
        for invalid in ([], None, " "):
            self.study["evidence"][0]["language"] = invalid
            with self.subTest(invalid=invalid), self.assertRaises(ValueError):
                render.validate(self.study)

    def test_go_highlighting_handles_raw_backtick_strings_nil_and_exported_names(self):
        from source_reading import highlight_lines
        class Text(HTMLParser):
            def __init__(self):
                super().__init__()
                self.parts = []
            def handle_data(self, data):
                self.parts.append(data)
        excerpt = 'func ServeHTTP(p string) error {\n\tdir := `C:\\dir\\`\n\treturn nil\n}'
        lines = highlight_lines(excerpt, "go")
        self.assertEqual(len(lines), 4)
        self.assertIn('<span class="token keyword">func</span>', lines[0])
        self.assertNotIn('class="token class-name">ServeHTTP', lines[0])
        # Raw backtick ending with backslash must close on line 2, not leak into line 3.
        self.assertIn('<span class="token keyword">return</span>', lines[2])
        self.assertIn('<span class="token null">nil</span>', lines[2])
        for actual, expected in zip(lines, excerpt.splitlines()):
            parser = Text()
            parser.feed(actual)
            self.assertEqual("".join(parser.parts), expected)

    def test_check_advisories_catches_url_anchor_commit_and_orphan_evidence(self):
        self.study["project"]["revision"] = "872ad960de7ec172591f7e1952f7849229f94521 (main)"
        self.study["evidence"] = [
            {"id": "used", "label": "Used", "kind": "implementation", "supports": "S",
             "path": "a.py", "lines": [10, 12],
             "url": "https://github.com/org/repo/blob/1111111111111111111111111111111111111111/a.py#L10-L15"},
            {"id": "orphan", "label": "Orphan", "kind": "execution", "supports": "Ran it"},
        ]
        self.study["overview"]["nodes"] = [{"id": "n", "title": "N", "summary": "S", "evidence": ["used"]}]
        notes = render.check_advisories(render.validate(self.study))
        joined = "\n".join(notes)
        self.assertIn("Orphan evidence `orphan`", joined)
        self.assertIn("URL anchor mismatch on `used`", joined)
        self.assertIn("URL commit mismatch on `used`", joined)

    def test_source_root_verifies_excerpts_trailing_newlines_shifts_and_indentation(self):
        with tempfile.TemporaryDirectory() as folder:
            src_root = Path(folder) / "src"
            src_root.mkdir()
            (src_root / "app.py").write_text("line1\nline2\n  indented\nline4\n", encoding="utf-8")
            self.study["evidence"] = [
                {"id": "ok-trailing", "label": "OK", "kind": "implementation", "supports": "S",
                 "path": "app.py", "lines": [1, 2], "excerpt": "line1\nline2\n"},
                {"id": "shifted", "label": "Shift", "kind": "implementation", "supports": "S",
                 "path": "app.py", "lines": [1, 2], "excerpt": "line2\n  indented"},
                {"id": "bad-indent", "label": "Indent", "kind": "implementation", "supports": "S",
                 "path": "app.py", "lines": [3, 3], "excerpt": "    indented"},
            ]
            self.study["overview"]["nodes"] = [
                {"id": "n", "title": "N", "summary": "S", "evidence": ["ok-trailing", "shifted", "bad-indent"]}
            ]
            errors, _ = render.verify_sources(render.validate(self.study), src_root)
            self.assertEqual(len(errors), 2, errors)
            self.assertTrue(any("`shifted`" in e and "[2, 3]" in e for e in errors), errors)
            self.assertTrue(any("`bad-indent`" in e and "indentation" in e for e in errors), errors)

    def test_markdown_preserves_inline_code_underscores_headings_and_step_titles(self):
        self.study["summary"] = 'Check `x === \'length\'` and `page("a")` with RETRIEVE_DRIVER.'
        self.study["terms"] = [{"id": "rag", "label": "RAG", "definition": "Retrieval augmented."}]
        self.study["mechanisms"] = [{
            "id": "loop", "title": "Main loop", "question": "How?", "answer": "Loops.",
            "steps": [
                {"id": "first-step", "title": "Start cycle", "body": ["Begins."],
                 "branches": [{"condition": "Retry", "effect": "Loops back", "target": "second-step"}]},
                {"id": "second-step", "title": "Retry handler", "body": ["Handles retry."]},
            ],
        }]
        exported = render.markdown(render.validate(self.study))
        self.assertIn("`x === 'length'`", exported)
        self.assertIn('`page("a")`', exported)
        self.assertNotIn("&#x27;", exported)
        self.assertNotIn("&quot;", exported)
        self.assertIn("RETRIEVE_DRIVER", exported)
        self.assertIn("## Overview", exported)
        self.assertIn("## Glossary", exported)
        self.assertIn("→ Retry handler", exported)
        self.assertNotIn("→ second-step", exported)

    def test_svg_label_avoidance_separates_bidirectional_edges_and_preserves_words(self):
        import xml.etree.ElementTree as ET
        from architecture import render_architecture, wrapped
        self.assertEqual(wrapped("Uses GraphRAG engine", 14), ["Uses GraphRAG", "engine"])
        overview = {
            "nodes": [
                {"id": "a", "title": "Client", "summary": "A", "position": [0, 0]},
                {"id": "b", "title": "Server", "summary": "B", "position": [1, 0]},
            ],
            "edges": [
                {"from": "a", "to": "b", "label": "Send request"},
                {"from": "b", "to": "a", "label": "Stream response"},
            ],
        }
        tree = ET.fromstring(render_architecture(overview, False))
        ns = {"s": "http://www.w3.org/2000/svg"}
        coords = []
        for a in tree.findall("s:a", ns):
            if "architecture-edge-label" in a.get("class", ""):
                t = a.find("s:text", ns)
                coords.append((float(t.get("x")), float(t.get("y"))))
        self.assertEqual(len(coords), 2)
        self.assertNotEqual(coords[0], coords[1])

    def test_study_key_includes_title_for_sub_studies(self):
        self.study["project"]["url"] = "https://github.com/org/repo"
        self.study["title"] = "Main overview"
        p1 = render.render(render.validate(self.study))
        self.study["title"] = "Submodule deep dive"
        p2 = render.render(render.validate(self.study))
        k1 = re.search(r'data-study-key="([^"]+)"', p1)[1]
        k2 = re.search(r'data-study-key="([^"]+)"', p2)[1]
        self.assertNotEqual(k1, k2)

    def test_literal_fields_and_inline_terms_have_one_contract(self):
        self.study["title"] = "Literal [[undefined]]"
        self.study["summary"] = "Code `[[undefined]]` is literal."
        self.study["terms"] = [{"id": "rpc", "label": "Remote call", "definition": "Literal [[undefined]]"}]
        self.study["overview"]["nodes"] = [{"id": "a", "title": "A", "summary": "A"}, {"id": "b", "title": "B", "summary": "B"}]
        self.study["overview"]["edges"] = [{"from": "a", "to": "b", "label": "Uses [[rpc]]"}]
        page = render.render(render.validate(self.study))
        self.assertIn('<h1 tabindex="-1">Literal [[undefined]]</h1>', page)
        self.assertIn('Uses <a class="term" href="#term/rpc">Remote call</a>', page)
        self.assertIn('>Uses Remote call</tspan>', page)
        self.assertIn('Uses Remote call', render.markdown(self.study))
        self.study["overview"]["edges"][0]["label"] = "Uses [[unknown]]"
        with self.assertRaises(ValueError):
            render.validate(self.study)

    def test_source_term_changes_invalidate_read_state_and_sources_have_unique_anchors(self):
        self.study["terms"] = [{"id": "rpc", "label": "RPC", "definition": "Original definition"}]
        self.study["evidence"] = [{"id": "source", "label": "Source", "kind": "implementation", "supports": "Uses [[rpc]]"}]
        self.study["overview"]["nodes"] = [{"id": "a", "title": "A", "summary": "A", "evidence": ["source"]}, {"id": "b", "title": "B", "summary": "B", "evidence": ["source"]}]
        before = render.render(render.validate(self.study))
        self.assertIn('id="source/source/1"', before)
        self.assertIn('id="source/source/2"', before)
        self.study["terms"][0]["definition"] = "Corrected definition"
        after = render.render(render.validate(self.study))
        pattern = r'data-fingerprint="([a-f0-9]+)"'
        self.assertNotEqual(re.search(pattern, before)[1], re.search(pattern, after)[1])

    def test_graph_viewport_contains_long_connection_labels_and_self_loops(self):
        import xml.etree.ElementTree as ET
        from architecture import render_architecture
        for start, end in ((0, 2), (2, 0), (0, 0)):
            nodes = [{"id": "a", "title": "A", "summary": "A", "position": [0, start]}]
            if start != end:
                nodes.append({"id": "b", "title": "B", "summary": "B", "position": [0, end]})
            overview = {"nodes": nodes, "edges": [{"from": "a", "to": "b" if start != end else "a", "label": "Long supporting connection"}]}
            tree = ET.fromstring(render_architecture(overview, False))
            left, top, width, height = map(float, tree.get("viewBox").split())
            ns = {"s": "http://www.w3.org/2000/svg"}
            label = next(a for a in tree.findall('s:a', ns) if 'architecture-edge-label' in a.get('class', ''))
            text = label.find('s:text', ns)
            x, y = float(text.get('x')), float(text.get('y'))
            # This real label needs substantially more than the old 8px remainder.
            self.assertGreater(left + width - x, 100)
            self.assertGreater(height + top, y + 20)
            self.assertLess(top, y - 35)

    def test_ungrouped_default_layout_is_a_balanced_grid(self):
        from architecture import estimated_width, placements
        nodes = [{"id": f"n{i}", "title": f"Node {i}", "summary": "s"} for i in range(4)]
        overview = {"nodes": nodes, "edges": []}
        positions = placements(overview)
        # Four nodes balance 2x2; a single column would leave the board mostly empty.
        self.assertEqual([positions[f"n{i}"] for i in range(4)], [[0, 0], [1, 0], [0, 1], [1, 1]])
        self.assertGreater(estimated_width(overview), 600)
        self.assertLess(estimated_width(overview), 1050)
        # Three nodes stay on one row.
        three = {"nodes": nodes[:3], "edges": []}
        self.assertEqual([placements(three)[f"n{i}"][1] for i in range(3)], [0, 0, 0])

    def test_many_groups_wrap_into_bands(self):
        from architecture import COMFORTABLE_WIDTH, MAX_GROUP_COLUMNS, estimated_width, placements
        groups = [{"id": f"g{i}", "title": f"Group {i}"} for i in range(6)]
        nodes = [{"id": f"n{i}-{j}", "title": f"N{i}{j}", "summary": "s", "group": f"g{i}"}
                 for i in range(6) for j in range(2)]
        overview = {"nodes": nodes, "edges": [], "groups": groups}
        positions = placements(overview)
        columns = {col for col, row in positions.values()}
        # A fourth group column would push the diagram past the reading column.
        self.assertEqual(max(columns), MAX_GROUP_COLUMNS - 1)
        self.assertLessEqual(estimated_width(overview), COMFORTABLE_WIDTH)
        # The second band sits below the first, not beside it.
        self.assertEqual(positions["n3-0"], [0, 3])

    def test_check_reports_a_diagram_wider_than_the_reading_column(self):
        self.study["overview"]["nodes"] = [
            {"id": f"n{i}", "title": f"Node {i}", "summary": "s", "position": [i, 0]} for i in range(4)]
        self.study["overview"]["edges"] = []
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "study.json"
            source.write_text(json.dumps(self.study))
            result = subprocess.run([sys.executable, str(Path(render.__file__)), str(source), "--check"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("Layout note", result.stdout)
        # A compact default layout stays silent.
        self.study["overview"]["nodes"] = [
            {"id": f"n{i}", "title": f"Node {i}", "summary": "s"} for i in range(3)]
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / "study.json"
            source.write_text(json.dumps(self.study))
            result = subprocess.run([sys.executable, str(Path(render.__file__)), str(source), "--check"],
                                    capture_output=True, text=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("Layout note", result.stdout)

    def test_markdown_edges_use_reader_facing_titles(self):
        self.study["overview"]["nodes"] = [
            {"id": "entry", "title": "Entry point", "summary": "s"},
            {"id": "worker", "title": "Worker", "summary": "s"}]
        self.study["overview"]["edges"] = [{"from": "entry", "to": "worker", "label": "sends work"}]
        exported = render.markdown(render.validate(self.study))
        self.assertIn("Entry point — sends work → Worker", exported)
        self.assertNotIn("entry — sends work → worker", exported)

    def test_invalid_input_preserves_existing_exports(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            source, page, markdown = root / 'study.json', root / 'study.html', root / 'study.md'
            page.write_text('previous page')
            markdown.write_text('previous markdown')
            source.write_text(json.dumps({**self.study, "version": 2}))
            result = subprocess.run([sys.executable, str(Path(render.__file__)), str(source), '-o', str(page)], capture_output=True)
            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(page.read_text(), 'previous page')
            self.assertEqual(markdown.read_text(), 'previous markdown')
            source.write_text(json.dumps(self.study))
            result = subprocess.run([sys.executable, str(Path(render.__file__)), str(source), '-o', str(page)], capture_output=True)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(self.study['title'], page.read_text())
            self.assertIn(self.study['title'], markdown.read_text())


if __name__ == '__main__':
    unittest.main()
