#!/usr/bin/env python3
"""to-excalidraw 单元测试与无头 Chrome 冒烟验证（仅标准库）。"""
import copy
import json
import os
import re
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

import excal  # noqa: E402


class TestMeasureAndWrap(unittest.TestCase):
    def test_measure_cjk_ambiguous_and_ascii(self):
        # ① 为东亚歧义宽度（按 1.0 字号），两个汉字(40) + ①(20) + A(12) + 空格(7) = 79
        w, h = excal.measure('①架构A ', 20)
        self.assertAlmostEqual(w, 79.0)
        self.assertAlmostEqual(h, 25.0)

    def test_wrap_text_preserves_indent_and_blank_lines(self):
        src = '    return value_with_long_name_for_wrapping_check\n\n第一段正常内容。'
        wrapped = excal.wrap_text(src, 140, 16)
        lines = wrapped.split('\n')
        self.assertTrue(lines[0].startswith('    '))
        self.assertIn('', lines)
        self.assertEqual(lines[-1], '第一段正常内容。')

    def test_wrap_text_breaks_overlong_token(self):
        wrapped = excal.wrap_text('SuperLongIdentifierWithoutAnySpacesAtAll', 100, 16)
        for line in wrapped.split('\n'):
            self.assertLessEqual(excal.measure(line, 16)[0], 100.01)


class TestFlowLayoutAndConnect(unittest.TestCase):
    def test_zone_wrap_stack_row_grid_and_port_stagger(self):
        cv = excal.Canvas(seed=42)
        with cv.zone_wrap(40, 40, 340, '① 纵向流') as z1:
            st = cv.stack(z1.x, z1.y, z1.w, gap=12)
            c1 = st.card('blue', '卡片一', '说明内容会自动折行并自动计算卡片高度')
            c2 = st.card('green', '卡片二', '第二张卡片自动接在第一张下方')

        with cv.zone_wrap(420, 40, 420, '② 横向与网格') as z2:
            r = cv.row(z2.x, z2.y, z2.w, cols=2, gap=24)
            n1 = r.ellipse(54, label='入口A', stroke=excal.PALETTE['violet'][0], bg='#ffffff')
            n2 = r.ellipse(54, label='入口B', stroke=excal.PALETTE['violet'][0], bg='#ffffff')
            g = cv.grid(z2.x, r.bottom + 24, z2.w, cols=2, gap_x=20, gap_y=18)
            g1 = g.card('orange', '格一', '内容一')
            g2 = g.card('gray', '格二', '内容二')
            g3 = g.card('blue', '格三', '第二行自动折行卡片')

        # 同一侧出发两条连线应自动错开端口，且错位端点走正交折线（roundness=None）
        a1 = cv.connect(c1, g1, side_a='right', side_b='left', label='路由1')
        a2 = cv.connect(c1, g3, side_a='right', side_b='left', label='路由2')
        cv.connect(n1, g1, side_a='bottom', side_b='top')
        cv.connect(n2, g2, side_a='bottom', side_b='top')

        self.assertGreater(c2['y'], c1['y'] + c1['height'])
        self.assertGreater(g3['y'], g1['y'] + g1['height'])
        self.assertGreaterEqual(z1.frame['height'], c2['y'] + c2['height'] - z1.frame['y'])
        self.assertNotAlmostEqual(a1['y'], a2['y'])
        self.assertGreaterEqual(len(a2['points']), 3)
        self.assertIsNone(a2['roundness'])

        doc = excal.new_doc(cv.elements)
        self.assertEqual(excal.check(doc), [])

    def test_card_surface_tiers_and_highlight(self):
        cv = excal.Canvas(seed=31)
        clean_card = cv.card(40, 40, 260, None, 'blue', '白底卡', '深黑正文', highlight='红字边界提示')
        tint_card = cv.card(340, 40, 260, None, 'orange', '强调卡', '关键枢纽', surface='tint')
        muted_card = cv.card(640, 40, 260, None, 'gray', '次要卡', '补充信息', surface='muted')
        self.assertEqual(clean_card['backgroundColor'], '#ffffff')
        self.assertEqual(clean_card['strokeWidth'], 1.5)
        self.assertEqual(clean_card['roughness'], 0)
        self.assertEqual(tint_card['backgroundColor'], excal.PALETTE['orange'][1])
        self.assertEqual(tint_card['strokeWidth'], 2.0)
        self.assertEqual(muted_card['backgroundColor'], excal.SOFT_BG['gray'])
        self.assertEqual(excal.check(excal.new_doc(cv.elements)), [])


class TestCheckBlindSpots(unittest.TestCase):
    def test_check_catches_reverse_binding_diamond_overlap_crossing_and_unsupported(self):
        cv = excal.Canvas(seed=7)
        # 1. 菱形内文字超出可用内接区（宽 160，菱形可用约 104）
        dia = cv.diamond(40, 40, 160, 120)
        cv.label(dia, '这段文字在菱形里会折行', 16)

        # 2. 两张卡片部分重叠 + 长标题撞 tag
        cv.card(300, 40, 220, 90, 'blue', '非常非常长的一段标题撞标签', tag='超长标签')
        cv.rect(460, 70, 160, 90)

        # 3. 箭头穿过无关中间节点
        left = cv.rect(40, 280, 100, 60)
        mid = cv.rect(240, 280, 100, 60)
        right = cv.rect(440, 280, 100, 60)
        cv.connect(left, right, route='straight')

        # 4. 形状单方面声明绑定某箭头，但箭头未回指
        ghost_arr = cv.arrow(40, 420, 140, 420)
        mid['boundElements'] = [{'type': 'arrow', 'id': ghost_arr['id']}]

        doc = excal.new_doc(cv.elements)
        # 5. 加入一个不支持的 freedraw 元素
        doc['elements'].append({
            'id': 'fd1', 'type': 'freedraw', 'x': 40, 'y': 460, 'width': 80, 'height': 40,
            'points': [[0, 0], [80, 40]], 'isDeleted': False, 'strokeColor': '#1e1e1e',
        })

        rep = excal.check_report(doc)
        err_text = '\n'.join(rep['errors'])
        warn_text = '\n'.join(rep['warnings'])
        self.assertIn('菱形内文字超出可用区', err_text)
        self.assertIn('文字重叠', err_text)
        self.assertIn('形状部分重叠', err_text)
        self.assertIn('但箭头未回指该形状', err_text)
        self.assertIn('穿过无关形状', warn_text)
        self.assertIn('freedraw×1', warn_text)


class TestIncrementalEditingAndSnapshots(unittest.TestCase):
    def test_save_snapshot_guard_and_open_commit_and_append_dedup(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, 'board.excalidraw')
            cv1 = excal.Canvas(seed=1)
            box1 = cv1.rect(40, 40, 200, 80)
            cv1.label(box1, '已有节点', 18)
            cv1.save(path)

            # 用户未修改文件：允许重跑脚本覆盖
            cv1.save(path)

            # 模拟用户在 Excalidraw 中修改并保存：覆盖保护生效
            doc = excal.load(path)
            doc['elements'][1]['text'] = '用户改过的文字'
            doc['elements'][1]['originalText'] = '用户改过的文字'
            doc['elements'][1]['version'] += 1
            excal.dump(doc, path, record_snapshot=False)

            with self.assertRaises(FileExistsError):
                cv1.save(path)

            # edits(doc, path=path) 自动对比上次交付快照，只报告用户改动
            diff = excal.edits(excal.load(path), path=path)
            self.assertEqual(len(diff), 1)
            self.assertEqual(diff[0][0], 'changed')

            # 用 Canvas.open(path) 查找并连接已有元素，commit() 同步写回 boundElements
            inc = excal.Canvas.open(path, seed=1)
            found_texts = inc.find(text='用户改过的文字', type='text')
            self.assertEqual(len(found_texts), 1)
            existing_box = inc.find(id=found_texts[0]['containerId'])
            new_box = inc.rect(340, 40, 200, 80)
            inc.label(new_box, '新增节点', 18)
            inc.connect(existing_box, new_box, label='新增连线')
            bak = inc.commit()
            self.assertTrue(os.path.exists(bak))

            merged = excal.load(path)
            self.assertEqual(excal.check(merged), [])

            # 即使调用旧的 append_to 且复用 seed=1，也不得撞 ID
            extra = excal.Canvas(seed=1)
            eb = extra.rect(620, 40, 180, 80)
            extra.label(eb, '追加节点', 18)
            extra.append_to(path)
            after_append = excal.load(path)
            self.assertEqual(excal.check(after_append), [])

    def test_patch_texts_matches_original_text_and_recenters_arrow_label(self):
        cv = excal.Canvas(seed=5)
        a = cv.rect(40, 40, 160, 80)
        b = cv.rect(320, 40, 160, 80)
        lbl = cv.label(a, '容器原词', 16)
        # 模拟 Excalidraw 在 text 中插入软换行，而 originalText 保持原样
        lbl['text'] = '容器\n原词'
        cv.connect(a, b, label='旧线标')
        doc = excal.new_doc(cv.elements)

        n = excal.patch_texts(doc, [
            {'old': '容器原词', 'new': '容器新词'},
            {'old': '旧线标', 'new': '较长的新线标'},
        ])
        self.assertEqual(n, 2)
        self.assertEqual(excal.check(doc), [])


class TestSecurityAndExports(unittest.TestCase):
    def test_svg_sanitizes_injection_and_renders_image_and_placeholder(self):
        cv = excal.Canvas(seed=9)
        r = cv.rect(40, 40, 240, 80, link='javascript:alert(1)')
        # 注入恶意 strokeWidth 与外部 URL 背景色
        r['strokeWidth'] = '2" /><script>alert(1)</script><rect x="0'
        doc = excal.new_doc(cv.elements)
        doc['appState']['viewBackgroundColor'] = 'url(http://evil.example/x.png)'
        # 合法内嵌 PNG dataURL（1x1 透明像素）
        doc['files']['img1'] = {
            'id': 'img1',
            'mimeType': 'image/png',
            'dataURL': 'data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAQAAAC1HAwCAAAAC0lEQVR42mNkYAAAAAYAAjCB0C8AAAAASUVORK5CYII=',
        }
        doc['elements'].append({
            'id': 'el-img', 'type': 'image', 'x': 320, 'y': 40, 'width': 60, 'height': 60,
            'fileId': 'img1', 'isDeleted': False, 'angle': 0, 'opacity': 100,
        })
        doc['elements'].append({
            'id': 'el-fd', 'type': 'freedraw', 'x': 420, 'y': 40, 'width': 100, 'height': 50,
            'points': [[0, 0], [100, 50]], 'isDeleted': False,
        })

        with tempfile.TemporaryDirectory() as td:
            svg_path = os.path.join(td, 'safe.svg')
            excal.export_svg(doc, svg_path, padding=20)
            with open(svg_path, encoding='utf-8') as f:
                svg = f.read()

            self.assertNotIn('<script>', svg)
            self.assertNotIn('evil.example', svg)
            self.assertNotIn('javascript:alert', svg)
            self.assertIn('<image ', svg)
            self.assertIn('[暂不支持: freedraw]', svg)

    def test_render_html_escapes_html_comment_and_script_and_honors_padding(self):
        cv = excal.Canvas(seed=11)
        box = cv.rect(40, 40, 360, 100, link='./docs/spec.md')
        dangerous = '<!-- comment <script>alert(1)</script> & <b>'
        cv.label(box, dangerous, 16)
        doc = excal.new_doc(cv.elements)

        with tempfile.TemporaryDirectory() as td:
            html_path = os.path.join(td, 'viewer.html')
            excal.render_html(doc, html_path, title='安全 <Demo>', padding=72)
            with open(html_path, encoding='utf-8') as f:
                html = f.read()

            self.assertNotRegex(html, r'<script[^>]+src=')
            self.assertNotRegex(html, r'<link[^>]+href=["\']https?://')
            self.assertIn('data-padding="72"', html)
            m = re.search(r'<script id="excalidraw-data" type="application/json">(.*?)</script>', html, re.S)
            self.assertIsNotNone(m)
            payload = m.group(1)
            self.assertNotIn('<!--', payload)
            self.assertNotIn('<script', payload)
            parsed = json.loads(payload)
            self.assertEqual(parsed['elements'][1]['text'], dangerous)

    def test_render_html_embed_fonts_modes(self):
        cv = excal.Canvas(seed=13)
        box = cv.rect(40, 40, 260, 80)
        cv.label(box, 'Excalidraw 手绘字体', 16)
        doc = excal.new_doc(cv.elements)

        with tempfile.TemporaryDirectory() as td:
            none_path = os.path.join(td, 'none.html')
            excal.render_html(doc, none_path, embed_fonts='none')
            with open(none_path, encoding='utf-8') as f:
                none_html = f.read()
            self.assertNotIn('id="embedded-fonts"', none_html)

            auto_path = os.path.join(td, 'auto.html')
            excal.render_html(doc, auto_path, embed_fonts='auto')
            with open(auto_path, encoding='utf-8') as f:
                auto_html = f.read()
            self.assertIn('id="embedded-fonts"', auto_html)
            self.assertIn("font-family:'Excalifont'", auto_html)
            if excal.find_cjk_font() and excal.find_pyftsubset():
                self.assertIn("font-family:'Xiaolai'", auto_html)


class TestHeadlessChromeSmoke(unittest.TestCase):
    @unittest.skipUnless(excal.find_chrome(), '本机未检测到 Chrome/Chromium，跳过无头浏览器冒烟测试')
    def test_chrome_renders_rough_svg_preserves_spaces_and_handles_comment_payload(self):
        chrome = excal.find_chrome()
        cv = excal.Canvas(seed=19)
        box = cv.rect(40, 40, 380, 120, stroke=excal.PALETTE['blue'][0], bg=excal.PALETTE['blue'][1],
                      link='https://example.com')
        cv.label(box, '    return 1\n<!-- <script>safe</script>', 16)
        doc = excal.new_doc(cv.elements)
        doc['elements'].append({
            'id': 'fd-smoke', 'type': 'freedraw', 'x': 460, 'y': 40, 'width': 120, 'height': 60,
            'points': [[0, 0], [120, 60]], 'isDeleted': False,
        })

        with tempfile.TemporaryDirectory() as td:
            html_path = os.path.join(td, 'smoke.html')
            excal.render_html(doc, html_path, title='Chrome Smoke')
            res = subprocess.run(
                [
                    chrome,
                    '--headless=new',
                    '--disable-gpu',
                    '--no-sandbox',
                    '--dump-dom',
                    f'file://{html_path}',
                ],
                capture_output=True,
                text=True,
                timeout=25,
                check=False,
            )
            self.assertEqual(res.returncode, 0, res.stderr)
            dom = res.stdout
            self.assertIn('id="layer-content"', dom)
            self.assertIn('<path ', dom)
            self.assertIn('white-space:pre', dom)
            self.assertIn('占位元素: freedraw×1', dom)
            self.assertIn('[暂不支持: freedraw]', dom)

            # 同步验证 preview(engine='chrome') 输出真实 PNG
            png_path = excal.render_preview(doc, td, name='chrome-check', engine='chrome')
            self.assertTrue(png_path.endswith('.png'))
            self.assertGreater(os.path.getsize(png_path), 1000)


if __name__ == '__main__':
    unittest.main()
