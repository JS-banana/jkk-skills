#!/usr/bin/env python3
"""to-excalidraw 单元测试与无头 Chrome 冒烟验证（仅标准库，不污染全局缓存目录）。"""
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


class _IsolatedCacheTestCase(unittest.TestCase):
    def setUp(self):
        self._cache_td = tempfile.TemporaryDirectory(prefix='excal-test-cache-')
        self._prev_cache = os.environ.get('EXCAL_CACHE_DIR')
        os.environ['EXCAL_CACHE_DIR'] = self._cache_td.name

    def tearDown(self):
        if self._prev_cache is None:
            os.environ.pop('EXCAL_CACHE_DIR', None)
        else:
            os.environ['EXCAL_CACHE_DIR'] = self._prev_cache
        self._cache_td.cleanup()


class TestMeasureAndWrap(unittest.TestCase):
    def test_measure_cjk_ambiguous_and_ascii(self):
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
    def test_zone_wrap_stack_row_grid_and_port_ordering(self):
        cv = excal.Canvas(seed=42)
        with cv.zone_wrap(40, 40, 340, '① 纵向流', bg=excal.SOFT_BG['gray']) as z1:
            st = cv.stack(z1.x, z1.y, z1.w, gap=12)
            c1 = st.card('blue', '卡片一', '说明内容会自动折行并自动计算卡片高度')
            c2 = st.card('green', '卡片二', '第二张卡片自动接在第一张下方')

        with cv.zone_wrap(440, 40, 420, '② 横向与网格') as z2:
            r = cv.row(z2.x, z2.y, z2.w, cols=2, gap=24)
            n1 = r.ellipse(54, label='入口A', stroke=excal.PALETTE['violet'][0], bg='#ffffff')
            n2 = r.ellipse(54, label='入口B', stroke=excal.PALETTE['violet'][0], bg='#ffffff')
            g = cv.grid(z2.x, r.bottom + 24, z2.w, cols=2, gap_x=20, gap_y=18)
            g1 = g.card('orange', '格一', '内容一')
            g2 = g.card('gray', '格二', '内容二')
            g3 = g.card('blue', '格三', '第二行自动折行卡片')

        # 刻意先连下方的 g3 再连上方的 g1：端口排序后 g1 仍应占上端口、g3 占下端口，避免交叉
        a_lower = cv.connect(c1, g3, side_a='right', side_b='left', label='路由下')
        a_upper = cv.connect(c1, g1, side_a='right', side_b='left', label='路由上')
        cv.connect(n1, g1, side_a='bottom', side_b='top')
        cv.connect(n2, g2, side_a='bottom', side_b='top')

        self.assertGreater(c2['y'], c1['y'] + c1['height'])
        self.assertGreater(g3['y'], g1['y'] + g1['height'])
        self.assertLess(a_upper['y'], a_lower['y'])
        # 两条正交折线的竖向折弯 x 应错开不共线
        self.assertNotAlmostEqual(a_upper['x'] + a_upper['points'][1][0], a_lower['x'] + a_lower['points'][1][0])
        self.assertIsNone(a_lower['roundness'])

        doc = excal.new_doc(cv.elements)
        self.assertEqual(excal.check(doc), [])

    def test_card_surface_tiers_and_highlight(self):
        cv = excal.Canvas(seed=31)
        tint_card = cv.card(40, 40, 260, None, 'orange', '默认浅彩卡', '关键要点', highlight='边界提示')
        clean_card = cv.card(340, 40, 260, None, 'blue', '白底卡', '放在浅底大容器内', surface='clean')
        muted_card = cv.card(640, 40, 260, None, 'gray', '次要卡', '补充信息', surface='muted')
        self.assertEqual(tint_card['backgroundColor'], excal.PALETTE['orange'][1])
        self.assertEqual(tint_card['strokeWidth'], 2.0)
        self.assertEqual(tint_card['roughness'], 1)
        self.assertEqual(clean_card['backgroundColor'], '#ffffff')
        self.assertEqual(clean_card['strokeWidth'], 2.0)
        self.assertEqual(clean_card['roughness'], 1)
        self.assertEqual(muted_card['backgroundColor'], excal.SOFT_BG['gray'])
        self.assertEqual(muted_card['strokeWidth'], 1.5)
        self.assertEqual(excal.check(excal.new_doc(cv.elements)), [])


class TestCheckBlindSpots(unittest.TestCase):
    def test_check_catches_reverse_binding_diamond_text_target_overlap_and_unsupported(self):
        cv = excal.Canvas(seed=7)
        # 1. 菱形内文字超出可用内接区（宽 200，0.55× 为 110）
        dia = cv.diamond(40, 40, 200, 120)
        dia_lbl = cv.label(dia, '这段文字在菱形里必然折行', 16)

        # 2. 两张卡片部分重叠（告警）+ 长标题撞 tag（错误）
        cv.card(300, 40, 220, 90, 'blue', '非常非常长的一段标题撞标签', tag='超长标签')
        cv.rect(460, 70, 160, 90)

        # 3. 箭头穿过无关中间节点（告警）
        left = cv.rect(40, 280, 100, 60)
        mid = cv.rect(240, 280, 100, 60)
        right = cv.rect(440, 280, 100, 60)
        cv.connect(left, right, route='straight')

        # 4. 形状单方面声明绑定某箭头，但箭头未回指（错误）
        ghost_arr = cv.arrow(40, 420, 140, 420)
        mid['boundElements'] = [{'type': 'arrow', 'id': ghost_arr['id']}]

        # 5. 手工构造箭头误绑到容器内文字（错误）
        bad_arr = cv.arrow(100, 100, 200, 100, start=dia_lbl)
        self.assertEqual(bad_arr['startBinding']['elementId'], dia_lbl['id'])

        doc = excal.new_doc(cv.elements)
        # 6. 加入不支持的 freedraw 元素（告警），而 frame 为已支持类型（不告警）
        doc['elements'].append({
            'id': 'fd1', 'type': 'freedraw', 'x': 40, 'y': 460, 'width': 80, 'height': 40,
            'points': [[0, 0], [80, 40]], 'isDeleted': False, 'strokeColor': '#1e1e1e',
        })
        doc['elements'].append({
            'id': 'fr1', 'type': 'frame', 'name': '第一页', 'x': 20, 'y': 20, 'width': 640, 'height': 400,
            'isDeleted': False,
        })

        rep = excal.check_report(doc)
        err_text = '\n'.join(rep['errors'])
        warn_text = '\n'.join(rep['warnings'])
        self.assertIn('菱形内文字超出可用区', err_text)
        self.assertIn('文字重叠', err_text)
        self.assertIn('但箭头未回指该形状', err_text)
        self.assertIn('错误绑定到了容器内文字', err_text)
        self.assertIn('形状部分重叠', warn_text)
        self.assertIn('穿过无关形状', warn_text)
        self.assertIn('freedraw×1', warn_text)
        self.assertNotIn('frame×', warn_text)


class TestIncrementalEditingAndSnapshots(_IsolatedCacheTestCase):
    def test_open_commit_guards_group_dedup_style_inherit_and_find_node(self):
        with tempfile.TemporaryDirectory() as td:
            path = os.path.join(td, 'board.excalidraw')
            # 原画布刻意用 roughness=0, font=2 模拟第三方规整风格
            cv1 = excal.Canvas(seed=1, font=2, roughness=0)
            c1 = cv1.card(40, 40, 240, None, 'blue', '已有卡片', '原有说明')
            cv1.save(path)

            # 用户未修改文件：允许重跑 save() 覆盖
            cv1.save(path)

            # 模拟用户在 Excalidraw 中修改并保存：save() 必须拦截
            doc = excal.load(path)
            doc['elements'][1]['text'] = '用户改过的标题'
            doc['elements'][1]['originalText'] = '用户改过的标题'
            doc['elements'][1]['version'] += 1
            excal.dump(doc, path, record_snapshot=False)

            with self.assertRaises(FileExistsError):
                cv1.save(path)

            # Canvas.open 继承原画布主风格，禁止误调 save()，且即使复用 seed=1 也不得撞 groupIds
            inc = excal.Canvas.open(path, seed=1)
            self.assertEqual(inc.font, 2)
            self.assertEqual(inc.roughness, 0)
            with self.assertRaises(RuntimeError):
                inc.save(path)

            # find_node() 与 connect() 自动把标题文字解析为卡片外框
            found_nodes = inc.find_node('用户改过的标题')
            self.assertEqual(len(found_nodes), 1)
            self.assertEqual(found_nodes[0]['id'], c1['id'])
            c2 = inc.card(380, 40, 240, None, 'green', '新增卡片', '增量追加')
            self.assertFalse(set(c1['groupIds']) & set(c2['groupIds']))
            # 即使把文字元素直接传给 connect，也应自动绑到所属卡片外框
            title_el = inc.find(text='用户改过的标题', type='text')[0]
            arr = inc.connect(title_el, c2, label='新增连线')
            self.assertEqual(arr['startBinding']['elementId'], c1['id'])

            # 若提交前磁盘文件被外部修改，commit() 应中止防覆盖
            inc_stale = excal.Canvas.open(path, seed=99)
            bak = inc.commit()
            self.assertTrue(os.path.exists(bak))
            with self.assertRaises(RuntimeError):
                inc_stale.commit()

            merged = excal.load(path)
            self.assertEqual(excal.check(merged), [])

            # 旧入口 append_to 复用 seed=1 也不得撞元素 ID 或 groupIds
            extra = excal.Canvas(seed=1)
            c3 = extra.card(720, 40, 220, None, 'orange', '追加卡片', '验证组去重')
            extra.append_to(path)
            after_append = excal.load(path)
            self.assertEqual(excal.check(after_append), [])
            cards = [e for e in after_append['elements'] if e['type'] == 'rectangle']
            group_sets = [tuple(e['groupIds']) for e in cards]
            self.assertEqual(len(group_sets), len(set(group_sets)))
            self.assertIsNotNone(c3)

    def test_patch_texts_matches_original_text_and_recenters_arrow_label(self):
        cv = excal.Canvas(seed=5)
        a = cv.rect(40, 40, 160, 80)
        b = cv.rect(320, 40, 160, 80)
        lbl = cv.label(a, '容器原词', 16)
        lbl['text'] = '容器\n原词'
        cv.connect(a, b, label='旧线标')
        doc = excal.new_doc(cv.elements)

        n = excal.patch_texts(doc, [
            {'old': '容器原词', 'new': '容器新词'},
            {'old': '旧线标', 'new': '较长的新线标'},
        ])
        self.assertEqual(n, 2)
        self.assertEqual(excal.check(doc), [])


class TestSecurityAndExports(_IsolatedCacheTestCase):
    def test_svg_sanitizes_injection_renders_image_frame_and_transparent_placeholder(self):
        cv = excal.Canvas(seed=9)
        r = cv.rect(40, 40, 240, 80, link='javascript:alert(1)')
        r['strokeWidth'] = '2" /><script>alert(1)</script><rect x="0'
        doc = excal.new_doc(cv.elements)
        doc['appState']['viewBackgroundColor'] = 'url(http://evil.example/x.png)'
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
            'id': 'el-frame', 'type': 'frame', 'name': '主画框', 'x': 20, 'y': 20, 'width': 420, 'height': 140,
            'isDeleted': False,
        })
        doc['elements'].append({
            'id': 'el-fd', 'type': 'freedraw', 'x': 460, 'y': 40, 'width': 100, 'height': 50,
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
            self.assertIn('主画框', svg)
            self.assertIn('fill="none" stroke="#adb5bd"', svg)
            self.assertIn('fill="none" stroke="#e8590c"', svg)
            self.assertIn('[暂不支持: freedraw]', svg)

    def test_render_html_escapes_html_comment_and_honors_embed_fonts_modes(self):
        cv = excal.Canvas(seed=11)
        box = cv.rect(40, 40, 360, 100, link='./docs/spec.md')
        dangerous = '<!-- comment <script>alert(1)</script> & <b> 手绘'
        cv.label(box, dangerous, 16)
        doc = excal.new_doc(cv.elements)

        with tempfile.TemporaryDirectory() as td:
            html_path = os.path.join(td, 'viewer.html')
            excal.render_html(doc, html_path, title='安全 <Demo>', padding=72, embed_fonts='auto')
            with open(html_path, encoding='utf-8') as f:
                html = f.read()

            self.assertNotRegex(html, r'<script[^>]+src=')
            self.assertNotRegex(html, r'<link[^>]+href=["\']https?://')
            self.assertIn('data-padding="72"', html)
            self.assertIn('id="embedded-fonts"', html)
            self.assertIn('SIL OFL 1.1', html)
            self.assertIn("font-family:'Excalifont'", html)
            if excal.find_cjk_font() and excal.find_pyftsubset():
                self.assertIn("font-family:'Xiaolai'", html)

            m = re.search(r'<script id="excalidraw-data" type="application/json">(.*?)</script>', html, re.S)
            self.assertIsNotNone(m)
            payload = m.group(1)
            self.assertNotIn('<!--', payload)
            self.assertNotIn('<script', payload)
            self.assertEqual(json.loads(payload)['elements'][1]['text'], dangerous)

            none_path = os.path.join(td, 'none.html')
            excal.render_html(doc, none_path, embed_fonts='none')
            with open(none_path, encoding='utf-8') as f:
                self.assertNotIn('id="embedded-fonts"', f.read())


class TestHeadlessChromeSmoke(_IsolatedCacheTestCase):
    @unittest.skipUnless(excal.find_chrome(), '本机未检测到 Chrome/Chromium，跳过无头浏览器冒烟测试')
    def test_chrome_renders_frame_transparent_and_narrow_preview_zero_shift(self):
        chrome = excal.find_chrome()
        # 构造窄画布（< 500px）+ frame 在子元素之后（验证不遮挡）+ 空格与危险注释
        cv = excal.Canvas(seed=19)
        box = cv.rect(20, 20, 260, 100, stroke=excal.PALETTE['blue'][0], bg='#ffffff', link='https://example.com')
        cv.label(box, '    return 1\n<!-- <script>safe</script>', 15)
        doc = excal.new_doc(cv.elements)
        doc['elements'].append({
            'id': 'fr-after', 'type': 'frame', 'name': '容器框', 'x': 10, 'y': 10, 'width': 280, 'height': 120,
            'isDeleted': False,
        })
        doc['elements'].append({
            'id': 'fd-smoke', 'type': 'freedraw', 'x': 20, 'y': 150, 'width': 120, 'height': 40,
            'points': [[0, 0], [120, 40]], 'isDeleted': False,
        })

        with tempfile.TemporaryDirectory() as td:
            preview_html = os.path.join(td, 'preview-smoke.html')
            excal.render_html(doc, preview_html, title='Chrome Smoke', preview_mode=True, preview_scale=1.0)
            cmd = [chrome, '--headless=new', '--disable-gpu', '--virtual-time-budget=2000', '--dump-dom']
            if hasattr(os, 'geteuid') and os.geteuid() == 0:
                cmd.append('--no-sandbox')
            cmd.append(f'file://{preview_html}')
            res = subprocess.run(cmd, capture_output=True, text=True, timeout=25, check=False)
            self.assertEqual(res.returncode, 0, res.stderr)
            dom = res.stdout
            self.assertIn('id="layer-content"', dom)
            self.assertIn('stroke-linecap="round"', dom)
            self.assertIn('white-space:pre', dom)
            # preview 模式固定左上角 0,0，不被 500px 视口向右推移裁切（Chrome 会规范化 0.0px -> 0px）
            self.assertRegex(dom, r'id="canvas-layer"[^>]*style="[^"]*translate\(0(?:\.0)?px,\s*0(?:\.0)?px\)\s*scale\(1(?:\.0+)?\)')
            # frame 渲染为透明虚线框，不遮挡框内子元素
            self.assertIn('容器框', dom)
            self.assertIn('fill="none" stroke="#adb5bd"', dom)
            self.assertIn('占位元素: freedraw×1', dom)

            png_path = excal.render_preview(doc, td, name='chrome-narrow', engine='chrome')
            self.assertTrue(png_path.endswith('.png'))
            self.assertGreater(os.path.getsize(png_path), 1000)


if __name__ == '__main__':
    unittest.main()
