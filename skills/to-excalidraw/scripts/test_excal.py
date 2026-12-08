#!/usr/bin/env python3
"""to-excalidraw 单元测试（仅标准库）。"""
import copy
import json
import os
import re
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import excal  # noqa: E402


class TestMeasureAndWrap(unittest.TestCase):
    def test_measure_cjk_and_ascii(self):
        w, h = excal.measure('架构AB 1', 20)
        # 2 个汉字(40) + 3 个 ASCII(36) + 1 空格(6) = 82
        self.assertAlmostEqual(w, 82.0)
        self.assertAlmostEqual(h, 25.0)

    def test_wrap_text_cjk_and_words(self):
        wrapped = excal.wrap_text('统一策略声明与执行链路，支持 AlphaBetaGamma 长词自动折行。', 140, 16)
        lines = wrapped.split('\n')
        self.assertGreater(len(lines), 1)
        for line in lines:
            self.assertLessEqual(excal.measure(line, 16)[0], 140.01)

    def test_wrap_text_preserves_blank_lines_and_breaks_overlong_token(self):
        src = '第一段\n\nSuperLongIdentifierWithoutAnySpacesAtAll'
        wrapped = excal.wrap_text(src, 100, 16)
        lines = wrapped.split('\n')
        self.assertEqual(lines[0], '第一段')
        self.assertEqual(lines[1], '')
        for line in lines[2:]:
            self.assertLessEqual(excal.measure(line, 16)[0], 100.01)


class TestCanvasAndBindings(unittest.TestCase):
    def test_shapes_connect_and_check_ok(self):
        cv = excal.Canvas(seed=42)
        a = cv.ellipse(40, 60, 180, 64, stroke=excal.PALETTE['blue'][0], bg=excal.PALETTE['blue'][1])
        cv.label(a, '入口', 18)
        b = cv.diamond(300, 44, 150, 96, stroke=excal.PALETTE['green'][0], bg=excal.PALETTE['green'][1])
        cv.label(b, '放行?', 16)
        c = cv.card(
            540,
            40,
            260,
            None,
            'orange',
            '执行节点',
            '说明文字较长时会自动按卡片内宽折行，避免溢出卡片边界。',
            tag='控制',
            lean='倾向：幂等执行',
            link='https://example.com/docs',
        )
        arr1 = cv.connect(a, b, label='请求')
        arr2 = cv.connect(b, c, label='通过', dashed=True)
        # 反向箭头（从右向左）
        arr3 = cv.connect(c, a, side_a='bottom', side_b='bottom', label='回调')

        doc = excal.new_doc(cv.elements)
        self.assertEqual(excal.check(doc), [])
        self.assertEqual(c['link'], 'https://example.com/docs')
        self.assertGreaterEqual(c['height'], 72)
        # 验证双向绑定
        self.assertIn({'type': 'arrow', 'id': arr1['id']}, a['boundElements'])
        self.assertIn({'type': 'arrow', 'id': arr1['id']}, b['boundElements'])
        self.assertEqual(arr1['startBinding']['elementId'], a['id'])
        self.assertEqual(arr1['endBinding']['elementId'], b['id'])
        self.assertTrue(any(item['type'] == 'text' for item in arr1['boundElements']))
        self.assertEqual(arr2['strokeStyle'], 'dashed')
        self.assertLess(arr3['points'][1][0], 0)

    def test_check_catches_dangling_binding_and_overflow(self):
        cv = excal.Canvas(seed=7)
        box = cv.rect(100, 100, 120, 60)
        cv.label(box, '这段文字显然比一百二十像素宽很多很多')
        arr = cv.arrow(224, 130, 320, 130, start=box)
        # 人为制造单向悬空绑定与重复 ID
        arr['endBinding'] = {'elementId': 'missing-id', 'focus': 0, 'gap': 4}
        doc = excal.new_doc(cv.elements)
        dup = copy.deepcopy(box)
        doc['elements'].append(dup)

        problems = excal.check(doc)
        joined = '\n'.join(problems)
        self.assertIn('重复 id', joined)
        self.assertIn('endBinding 单向绑定', joined)
        self.assertIn('文字超出所在框', joined)


class TestIncrementalEditing(unittest.TestCase):
    def test_save_guard_append_patch_and_edits(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, 'board.excalidraw')
            cv1 = excal.Canvas(seed=1)
            box = cv1.rect(40, 40, 220, 80)
            cv1.label(box, '旧标题', 18)
            cv1.save(path)

            with self.assertRaises(FileExistsError):
                cv1.save(path)

            baseline = excal.load(path)
            cv2 = excal.Canvas(seed=2)
            cv2.rect(320, 40, 200, 80)
            bak = cv2.append_to(path)
            self.assertTrue(os.path.exists(bak))

            doc = excal.load(path)
            # 计数不匹配时整批不改
            with self.assertRaises(ValueError):
                excal.patch_texts(doc, [{'old': '旧标题', 'new': '新标题', 'count': 2}])
            self.assertEqual(doc['elements'][1]['text'], '旧标题')

            n = excal.patch_texts(doc, [{'old': '旧标题', 'new': '新标题'}])
            self.assertEqual(n, 1)
            self.assertEqual(doc['elements'][1]['text'], '新标题')
            self.assertEqual(doc['elements'][1]['version'], 2)

            diff = excal.edits(doc, baseline)
            states = {s for s, _ in diff}
            self.assertIn('added', states)
            self.assertIn('changed', states)


class TestExportsAndOfflineHtml(unittest.TestCase):
    def test_export_svg_tight_bounds_and_link_sanitization(self):
        cv = excal.Canvas(seed=9)
        r1 = cv.rect(100, 100, 400, 100, link='https://example.com/a?x=1&y=2')
        r2 = cv.rect(600, 100, 200, 100, link='javascript:alert(1)')
        cv.connect(r2, r1, label='回流')
        doc = excal.new_doc(cv.elements)

        with tempfile.TemporaryDirectory() as td:
            svg_path = os.path.join(td, 'tight.svg')
            excal.export_svg(doc, svg_path, padding=20)
            with open(svg_path, encoding='utf-8') as f:
                svg = f.read()

            m = re.search(r'width="(\d+)" height="(\d+)"', svg)
            self.assertIsNotNone(m)
            vw, vh = int(m.group(1)), int(m.group(2))
            # 紧边界非正方形（宽远大于高）
            self.assertGreater(vw, vh * 2)
            self.assertIn('href="https://example.com/a?x=1&amp;y=2"', svg)
            self.assertNotIn('javascript:alert', svg)

    def test_render_html_offline_and_xss_safe(self):
        cv = excal.Canvas(seed=11)
        box = cv.rect(40, 40, 320, 100, link='./docs/spec.md')
        cv.label(box, '安全测试 </script><img src=x onerror=1>', 16)
        doc = excal.new_doc(cv.elements)

        with tempfile.TemporaryDirectory() as td:
            html_path = os.path.join(td, 'viewer.html')
            excal.render_html(doc, html_path, title='离线白板 <Demo>')
            with open(html_path, encoding='utf-8') as f:
                html = f.read()

            # 零外部资源、内联 RoughJS 与原生 viewer
            self.assertNotRegex(html, r'<script[^>]+src=')
            self.assertNotRegex(html, r'<link[^>]+href=["\']https?://')
            self.assertIn('<title>离线白板 &lt;Demo&gt;</title>', html)
            self.assertIn('window.rough', html)
            self.assertIn('<noscript>', html)

            # JSON 载荷不可被 </script> 闭合截断，且可完整还原
            m = re.search(r'<script id="excalidraw-data" type="application/json">(.*?)</script>', html, re.S)
            self.assertIsNotNone(m)
            payload = m.group(1)
            self.assertNotIn('</script>', payload)
            parsed = json.loads(payload)
            self.assertEqual(parsed['elements'][1]['text'], '安全测试 </script><img src=x onerror=1>')

    def test_cli_check_export_render(self):
        with tempfile.TemporaryDirectory() as td:
            ex_path = os.path.join(td, 'demo.excalidraw')
            svg_path = os.path.join(td, 'demo.svg')
            html_path = os.path.join(td, 'demo.html')
            cv = excal.Canvas(seed=3)
            a = cv.rect(40, 40, 180, 80)
            cv.label(a, 'A', 18)
            b = cv.rect(300, 40, 180, 80)
            cv.label(b, 'B', 18)
            cv.connect(a, b, label='连线')
            cv.save(ex_path)

            self.assertEqual(excal._main(['check', ex_path]), 0)
            self.assertEqual(excal._main(['export-svg', ex_path, '-o', svg_path]), 0)
            self.assertEqual(excal._main(['render', ex_path, '-o', html_path]), 0)
            self.assertTrue(os.path.getsize(svg_path) > 200)
            self.assertTrue(os.path.getsize(html_path) > 20000)


if __name__ == '__main__':
    unittest.main()
