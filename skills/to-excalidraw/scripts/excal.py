#!/usr/bin/env python3
"""Excalidraw 画布：代码生成、静态校验、SVG 导出、离线单文件 HTML 渲染与增量修改（仅 Python 标准库）。

作为库（生成脚本里 sys.path 加入本目录后导入）:
    from excal import (
        Canvas, PALETTE, TEXT, MUTED, DARK,
        measure, wrap_text, load, dump, new_doc, backup,
        check, patch_texts, edits, render_preview, export_svg, render_html,
    )

作为命令行:
    python3 -B excal.py check FILE                                      # 绑定完整性 + 文字越界
    python3 -B excal.py preview FILE [--region X Y SIZE] [--out DIR]    # 渲染 PNG 预览（macOS Quick Look）
    python3 -B excal.py export-svg FILE -o OUT.svg [--padding 40]       # 导出紧边界矢量 SVG（可嵌 Markdown / to-html）
    python3 -B excal.py render FILE -o OUT.html [--title "..."]         # 渲染离线单文件交互 HTML（Rough.js 手绘，零 React）
    python3 -B excal.py edits FILE [--baseline OLD_FILE]                # 列出被改过的元素
    python3 -B excal.py patch FILE CHANGES.json                         # 按原文精确替换文字（先备份再原子写）
    python3 -B excal.py backup FILE                                     # 备份到临时目录
"""
import argparse
import json
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
from html import escape
from urllib.parse import urlparse

PALETTE = {  # (描边, 浅底)
    'blue': ('#1971c2', '#e7f5ff'),
    'green': ('#2f9e44', '#ebfbee'),
    'orange': ('#e8590c', '#fff4e6'),
    'violet': ('#6741d9', '#f3f0ff'),
    'red': ('#e03131', '#fff5f5'),
    'gray': ('#868e96', '#f8f9fa'),
}
TEXT, MUTED, DARK = '#1e1e1e', '#495057', '#343a40'
_FULL_WIDTH = set('“”‘’·⚠✓✗☑└├→←↑↓↔⇒—…')
_SHAPE_TYPES = ('rectangle', 'ellipse', 'diamond')
_SAFE_LINK_SCHEMES = ('', 'http', 'https', 'mailto')
_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ASSETS_DIR = os.path.join(_SKILL_DIR, 'assets')


def char_w(c, fs):
    """估算单个字符宽度：中文及宽符号按 1.0 字号，空格 0.3，其余按 0.6。"""
    if ord(c) > 0x2E80 or c in _FULL_WIDTH:
        return fs
    if c == ' ':
        return fs * 0.3
    return fs * 0.6


def measure(s, fs, line_height=1.25):
    """估算多行文字宽高。"""
    lines = s.split('\n')
    width = max((sum(char_w(c, fs) for c in line) for line in lines), default=0)
    return width, len(lines) * fs * line_height


def _wrap_paragraph(para, max_width, fs):
    if not para or max_width <= 0:
        return [para]
    if sum(char_w(c, fs) for c in para) <= max_width:
        return [para]
    lines = []
    cur = ''
    cur_w = 0.0
    i = 0
    n = len(para)
    while i < n:
        ch = para[i]
        # 保留完整 ASCII 连续词（尽量在空格处折行，避免把英文标识符截断）
        if ord(ch) <= 0x2E80 and ch not in _FULL_WIDTH and not ch.isspace():
            j = i
            while j < n and ord(para[j]) <= 0x2E80 and para[j] not in _FULL_WIDTH and not para[j].isspace():
                j += 1
            token = para[i:j]
            tok_w = sum(char_w(c, fs) for c in token)
            if cur and cur_w + tok_w <= max_width:
                cur += token
                cur_w += tok_w
            elif not cur and tok_w <= max_width:
                cur = token
                cur_w = tok_w
            elif tok_w <= max_width:
                lines.append(cur.rstrip())
                cur = token
                cur_w = tok_w
            else:
                # 单个超长 token 超过行宽：逐字符切分，保证不溢出
                for tc in token:
                    tcw = char_w(tc, fs)
                    if cur and cur_w + tcw > max_width:
                        lines.append(cur.rstrip())
                        cur = tc
                        cur_w = tcw
                    else:
                        cur += tc
                        cur_w += tcw
            i = j
            continue

        cw = char_w(ch, fs)
        if ch.isspace():
            if not cur:
                i += 1
                continue
            if cur_w + cw <= max_width:
                cur += ch
                cur_w += cw
            else:
                lines.append(cur.rstrip())
                cur = ''
                cur_w = 0.0
            i += 1
            continue

        if cur and cur_w + cw > max_width:
            lines.append(cur.rstrip())
            cur = ch
            cur_w = cw
        else:
            cur += ch
            cur_w += cw
        i += 1

    if cur or not lines:
        lines.append(cur.rstrip())
    return lines


def wrap_text(text, max_width, fs):
    """按估算宽度自动换行，保留显式换行符与空行。"""
    if not text or max_width <= 0:
        return text
    out = []
    for para in text.split('\n'):
        out.extend(_wrap_paragraph(para, max_width, fs))
    return '\n'.join(out)


def _atomic_write_text(path, content):
    parent = os.path.dirname(os.path.abspath(path))
    os.makedirs(parent, exist_ok=True)
    fd, tmp_path = tempfile.mkstemp(prefix='.excal-', suffix='.tmp', dir=parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            f.write(content)
        os.chmod(tmp_path, 0o644)
        os.replace(tmp_path, path)
    except Exception:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)
        raise


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def dump(doc, path):
    _atomic_write_text(path, json.dumps(doc, ensure_ascii=False, indent=2) + '\n')


def new_doc(elements=None):
    return {
        'type': 'excalidraw',
        'version': 2,
        'source': 'https://excalidraw.com',
        'elements': elements or [],
        'appState': {'gridSize': None, 'viewBackgroundColor': '#ffffff'},
        'files': {},
    }


def backup(path, dest_dir=None):
    dest_dir = dest_dir or os.path.join(tempfile.gettempdir(), 'excalidraw-backups')
    os.makedirs(dest_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(path))[0]
    dest = os.path.join(dest_dir, f'{stem}-{time.strftime("%Y%m%d-%H%M%S")}.excalidraw')
    shutil.copy2(path, dest)
    return dest


def _safe_href(link):
    if not link or not isinstance(link, str):
        return None
    s = link.strip()
    if not s or s.startswith('//'):
        return None
    parsed = urlparse(s)
    if parsed.scheme.lower() not in _SAFE_LINK_SCHEMES:
        return None
    return s


class Canvas:
    """收集新元素。新文件用 save()；已有文件只能 append_to()（先备份再追加）。"""

    def __init__(self, seed=None, font=5):
        self.rng = random.Random(seed)
        self.font = font
        self.ts = int(time.time() * 1000)
        self.elements = []

    def _id(self):
        return ''.join(
            self.rng.choice('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')
            for _ in range(20)
        )

    def group(self):
        """返回一个新的 groupIds 列表，传给多个元素即可整体拖动。"""
        return [self._id()]

    def _base(
        self,
        t,
        x,
        y,
        w,
        h,
        stroke=TEXT,
        bg='transparent',
        sw=2,
        dashed=False,
        group=None,
        roundness=None,
        stroke_style=None,
        fill_style='solid',
        roughness=1,
        opacity=100,
        link=None,
    ):
        style = stroke_style if stroke_style is not None else ('dashed' if dashed else 'solid')
        e = dict(
            id=self._id(),
            type=t,
            x=x,
            y=y,
            width=w,
            height=h,
            angle=0,
            strokeColor=stroke,
            backgroundColor=bg,
            fillStyle=fill_style,
            strokeWidth=sw,
            strokeStyle=style,
            roughness=roughness,
            opacity=opacity,
            groupIds=list(group or []),
            frameId=None,
            roundness=roundness,
            seed=self.rng.randint(1, 2**31 - 1),
            version=1,
            versionNonce=self.rng.randint(1, 2**31 - 1),
            isDeleted=False,
            boundElements=None,
            updated=self.ts,
            link=link,
            locked=False,
        )
        self.elements.append(e)
        return e

    @staticmethod
    def _bind(shape, kind, eid):
        shape['boundElements'] = (shape['boundElements'] or []) + [{'type': kind, 'id': eid}]

    def text(self, x, y, s, fs=16, color=TEXT, group=None, container=None, align='left', link=None):
        w, h = measure(s, fs)
        e = self._base('text', x, y, w, h, stroke=color, sw=1, group=group, link=link)
        e.update(
            text=s,
            fontSize=fs,
            fontFamily=self.font,
            textAlign=align,
            verticalAlign='middle' if container else 'top',
            containerId=container,
            originalText=s,
            autoResize=True,
            lineHeight=1.25,
        )
        return e

    def rect(
        self,
        x,
        y,
        w,
        h,
        stroke=TEXT,
        bg='transparent',
        dashed=False,
        sw=2,
        group=None,
        rounded=True,
        link=None,
        stroke_style=None,
        fill_style='solid',
        roughness=1,
    ):
        return self._base(
            'rectangle',
            x,
            y,
            w,
            h,
            stroke=stroke,
            bg=bg,
            sw=sw,
            dashed=dashed,
            group=group,
            roundness={'type': 3} if rounded else None,
            stroke_style=stroke_style,
            fill_style=fill_style,
            roughness=roughness,
            link=link,
        )

    def ellipse(
        self,
        x,
        y,
        w,
        h,
        stroke=TEXT,
        bg='transparent',
        dashed=False,
        sw=2,
        group=None,
        link=None,
        stroke_style=None,
        fill_style='solid',
        roughness=1,
    ):
        """椭圆节点（常用于边界角色、入口、状态机节点）。"""
        return self._base(
            'ellipse',
            x,
            y,
            w,
            h,
            stroke=stroke,
            bg=bg,
            sw=sw,
            dashed=dashed,
            group=group,
            roundness={'type': 2},
            stroke_style=stroke_style,
            fill_style=fill_style,
            roughness=roughness,
            link=link,
        )

    def diamond(
        self,
        x,
        y,
        w,
        h,
        stroke=TEXT,
        bg='transparent',
        dashed=False,
        sw=2,
        group=None,
        link=None,
        stroke_style=None,
        fill_style='solid',
        roughness=1,
    ):
        """菱形判断节点。"""
        return self._base(
            'diamond',
            x,
            y,
            w,
            h,
            stroke=stroke,
            bg=bg,
            sw=sw,
            dashed=dashed,
            group=group,
            roundness={'type': 2},
            stroke_style=stroke_style,
            fill_style=fill_style,
            roughness=roughness,
            link=link,
        )

    def label(self, shape, s, fs=16, color=TEXT):
        """容器内居中文字（双向绑定，拖动容器时跟随）。"""
        w, h = measure(s, fs)
        t = self.text(
            shape['x'] + (shape['width'] - w) / 2,
            shape['y'] + (shape['height'] - h) / 2,
            s,
            fs,
            color,
            group=shape['groupIds'],
            container=shape['id'],
            align='center',
        )
        self._bind(shape, 'text', t['id'])
        return t

    def arrow(
        self,
        x1,
        y1,
        x2,
        y2,
        start=None,
        end=None,
        color=TEXT,
        dashed=False,
        sw=2,
        start_head=None,
        end_head='arrow',
        stroke_style=None,
        points=None,
    ):
        """直线或折线箭头；传 start/end 元素则双向绑定，拖动节点时箭头跟随。端点建议离边框 4px。"""
        abs_pts = list(points) if points else [(x1, y1), (x2, y2)]
        x0, y0 = abs_pts[0]
        xs = [p[0] for p in abs_pts]
        ys = [p[1] for p in abs_pts]
        e = self._base(
            'arrow',
            x0,
            y0,
            max(xs) - min(xs),
            max(ys) - min(ys),
            stroke=color,
            sw=sw,
            dashed=dashed,
            roundness={'type': 2},
            stroke_style=stroke_style,
        )
        e.update(
            points=[[px - x0, py - y0] for px, py in abs_pts],
            lastCommittedPoint=None,
            startBinding=None,
            endBinding=None,
            startArrowhead=start_head,
            endArrowhead=end_head,
            elbowed=False,
        )
        for key, shape in (('startBinding', start), ('endBinding', end)):
            if shape:
                e[key] = {'elementId': shape['id'], 'focus': 0, 'gap': 4}
                self._bind(shape, 'arrow', e['id'])
        return e

    @staticmethod
    def _edge_anchor(shape, side, gap):
        x, y, w, h = shape['x'], shape['y'], shape['width'], shape['height']
        if side == 'right':
            return x + w + gap, y + h / 2
        if side == 'left':
            return x - gap, y + h / 2
        if side == 'bottom':
            return x + w / 2, y + h + gap
        if side == 'top':
            return x + w / 2, y - gap
        raise ValueError(f'未知连接边: {side!r}（仅支持 auto/top/bottom/left/right）')

    def connect(
        self,
        a,
        b,
        label=None,
        side_a='auto',
        side_b='auto',
        color=TEXT,
        dashed=False,
        sw=2,
        gap=4,
        label_fs=14,
        label_color=None,
        label_offset=(0, 0),
        start_head=None,
        end_head='arrow',
        stroke_style=None,
    ):
        """自动计算两个图形边缘锚点（留 4px 间距）、创建双向绑定箭头，并可选附带居中线上标签。"""
        acx, acy = a['x'] + a['width'] / 2, a['y'] + a['height'] / 2
        bcx, bcy = b['x'] + b['width'] / 2, b['y'] + b['height'] / 2
        dx, dy = bcx - acx, bcy - acy
        if side_a == 'auto' and side_b == 'auto':
            if abs(dx) >= abs(dy):
                side_a, side_b = ('right', 'left') if dx >= 0 else ('left', 'right')
            else:
                side_a, side_b = ('bottom', 'top') if dy >= 0 else ('top', 'bottom')
        else:
            if side_a == 'auto':
                side_a = ('right' if dx >= 0 else 'left') if abs(dx) >= abs(dy) else ('bottom' if dy >= 0 else 'top')
            if side_b == 'auto':
                side_b = ('left' if dx >= 0 else 'right') if abs(dx) >= abs(dy) else ('top' if dy >= 0 else 'bottom')

        # 计算可用间距，避免紧邻图形因 gap 导致箭头反向
        ax0, ay0 = self._edge_anchor(a, side_a, 0)
        bx0, by0 = self._edge_anchor(b, side_b, 0)
        raw_dist = math.hypot(bx0 - ax0, by0 - ay0)
        eff_gap = min(gap, raw_dist / 4) if raw_dist > 0 else 0
        x1, y1 = self._edge_anchor(a, side_a, eff_gap)
        x2, y2 = self._edge_anchor(b, side_b, eff_gap)

        arr = self.arrow(
            x1,
            y1,
            x2,
            y2,
            start=a,
            end=b,
            color=color,
            dashed=dashed,
            sw=sw,
            start_head=start_head,
            end_head=end_head,
            stroke_style=stroke_style,
        )
        if label:
            tw, th = measure(label, label_fs)
            mx = (x1 + x2) / 2 + label_offset[0]
            my = (y1 + y2) / 2 + label_offset[1]
            t = self.text(
                mx - tw / 2,
                my - th / 2,
                label,
                label_fs,
                color=label_color or color,
                container=arr['id'],
                align='center',
            )
            self._bind(arr, 'text', t['id'])
        return arr

    def line(self, points, color=PALETTE['gray'][0], dashed=True, sw=2, stroke_style=None):
        """折线（如阶段分隔线）。points 为绝对坐标列表。"""
        x0, y0 = points[0]
        xs, ys = [p[0] for p in points], [p[1] for p in points]
        e = self._base(
            'line',
            x0,
            y0,
            max(xs) - min(xs),
            max(ys) - min(ys),
            stroke=color,
            sw=sw,
            dashed=dashed,
            roundness={'type': 2},
            stroke_style=stroke_style,
        )
        e.update(
            points=[[px - x0, py - y0] for px, py in points],
            lastCommittedPoint=None,
            startBinding=None,
            endBinding=None,
            startArrowhead=None,
            endArrowhead=None,
            polygon=False,
        )
        return e

    def zone(self, x, y, w, h, title, title_fs=24, color='gray'):
        """分区：虚线圆角框 + 左上角标题。"""
        stroke = PALETTE[color][0] if isinstance(color, str) and color in PALETTE else color
        r = self.rect(x, y, w, h, stroke=stroke, dashed=True)
        self.text(x + 20, y + 16, title, title_fs)
        return r

    def card(
        self,
        x,
        y,
        w,
        h,
        color,
        title,
        desc=None,
        title_fs=20,
        desc_fs=16,
        tag=None,
        lean=None,
        dashed=False,
        auto_wrap=True,
        link=None,
    ):
        """卡片：浅底 + 彩色标题 + 灰色说明，可选右上角标签与「倾向」行；默认自动折行并整体编组。
        h 可传 None 自动按内容计算高度。
        """
        stroke, bg = PALETTE[color] if isinstance(color, str) else color
        inner_w = max(w - 32, desc_fs * 4)
        desc_text = wrap_text(desc, inner_w, desc_fs) if (desc and auto_wrap) else desc
        lean_text = wrap_text(lean, inner_w, desc_fs) if (lean and auto_wrap) else lean

        yy = y + 12 + title_fs * 1.25 + 8
        desc_h = measure(desc_text, desc_fs)[1] if desc_text else 0
        lean_h = measure(lean_text, desc_fs)[1] if lean_text else 0
        end_y = yy + (desc_h + 6 if desc_text else 0) + (lean_h if lean_text else 0)
        card_h = max(72, math.ceil(end_y - y + 14)) if h is None else h

        g = self.group()
        r = self.rect(x, y, w, card_h, stroke=stroke, bg=bg, dashed=dashed, group=g, link=link)
        self.text(x + 16, y + 12, title, title_fs, stroke, group=g)
        cur_y = yy
        if desc_text:
            self.text(x + 16, cur_y, desc_text, desc_fs, MUTED, group=g)
            cur_y += desc_h + 6
        if lean_text:
            self.text(x + 16, cur_y, lean_text, desc_fs, stroke, group=g)
        if tag:
            self.text(x + w - 16 - measure(tag, 14)[0], y + 15, tag, 14, stroke, group=g)
        return r

    def save(self, path, overwrite=False):
        if os.path.exists(path) and not overwrite:
            raise FileExistsError(f'{path} 已存在：已有画布请用 append_to() 或 patch，不要重新生成覆盖')
        dump(new_doc(self.elements), path)

    def append_to(self, path):
        """先备份，再把新元素追加到已有画布末尾（不动原有元素）。返回备份路径。"""
        bak = backup(path)
        doc = load(path)
        doc['elements'].extend(self.elements)
        dump(doc, path)
        return bak


def _live(doc):
    return [e for e in doc['elements'] if not e.get('isDeleted')]


def _element_bounds(e):
    if e['type'] in ('arrow', 'line') and e.get('points'):
        xs = [e['x'] + p[0] for p in e['points']]
        ys = [e['y'] + p[1] for p in e['points']]
        pad = max(e.get('strokeWidth', 2), 6)
        return min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad
    return e['x'], e['y'], e['x'] + e.get('width', 0), e['y'] + e.get('height', 0)


def _doc_bounds(live):
    if not live:
        return 0.0, 0.0, 800.0, 600.0
    boxes = [_element_bounds(e) for e in live]
    return (
        min(b[0] for b in boxes),
        min(b[1] for b in boxes),
        max(b[2] for b in boxes),
        max(b[3] for b in boxes),
    )


def check(doc):
    """返回问题列表：重复 id、单向绑定、悬空引用、文字超出所在框。"""
    problems, els = [], doc['elements']
    by_id = {}
    for e in els:
        if e['id'] in by_id:
            problems.append(f'重复 id {e["id"]}')
        by_id[e['id']] = e
    live = _live(doc)
    for e in live:
        for b in e.get('boundElements') or []:
            o = by_id.get(b['id'])
            if not o or o.get('isDeleted'):
                problems.append(f'{e["type"]} {e["id"]} 引用了不存在的 {b["type"]} {b["id"]}')
            elif b['type'] == 'text' and o.get('containerId') != e['id']:
                problems.append(f'文字 {o["id"]} 未回指容器 {e["id"]}')
        if e['type'] == 'text' and e.get('containerId'):
            c = by_id.get(e['containerId'])
            if not c or c.get('isDeleted') or {'type': 'text', 'id': e['id']} not in (c.get('boundElements') or []):
                problems.append(f'文字 {e["id"]}「{e["text"][:12]}」与容器单向绑定')
        if e['type'] == 'arrow':
            for k in ('startBinding', 'endBinding'):
                b = e.get(k)
                if b and (
                    b['elementId'] not in by_id
                    or by_id[b['elementId']].get('isDeleted')
                    or {'type': 'arrow', 'id': e['id']} not in (by_id[b['elementId']].get('boundElements') or [])
                ):
                    problems.append(f'箭头 {e["id"]} 的 {k} 单向绑定')
    rects = [e for e in live if e['type'] in _SHAPE_TYPES]
    for t in (e for e in live if e['type'] == 'text'):
        cid = t.get('containerId')
        if cid:
            container = by_id.get(cid)
            # 绑定在箭头/折线上的线上标签不做矩形框越界校验
            if container and container.get('type') not in _SHAPE_TYPES:
                continue
            box = container
        else:
            inside = [
                r
                for r in rects
                if r['x'] <= t['x'] + 1 <= r['x'] + r['width']
                and r['y'] <= t['y'] + 1 <= r['y'] + r['height']
            ]
            box = min(inside, key=lambda r: r['width'] * r['height']) if inside else None
        if box and (
            t['x'] + t['width'] > box['x'] + box['width'] - 2
            or t['y'] + t['height'] > box['y'] + box['height'] - 2
        ):
            problems.append(f'文字超出所在框：「{t["text"][:16]}」 at ({round(t["x"])}, {round(t["y"])})')
    return problems


def patch_texts(doc, changes):
    """changes: [{'old': 原文, 'new': 新文, 'count': 预期命中次数(默认 1)}]。全部校验通过才修改。"""
    live = [e for e in _live(doc) if e['type'] == 'text']
    plan = []
    for c in changes:
        hits = [e for e in live if e['text'] == c['old']]
        if len(hits) != c.get('count', 1):
            raise ValueError(
                f'「{c["old"][:20]}」预期 {c.get("count", 1)} 处，实际 {len(hits)} 处，未做任何修改'
            )
        plan += [(e, c['new']) for e in hits]
    by_id = {e['id']: e for e in doc['elements']}
    rng, ts = random.Random(), int(time.time() * 1000)
    for e, new in plan:
        w, h = measure(new, e['fontSize'], e.get('lineHeight', 1.25))
        e.update(
            text=new,
            originalText=new,
            width=w,
            height=h,
            version=e['version'] + 1,
            versionNonce=rng.randint(1, 2**31 - 1),
            updated=ts,
        )
        cid = e.get('containerId')
        if cid in by_id and by_id[cid].get('type') in _SHAPE_TYPES:
            c = by_id[cid]
            e['x'] = c['x'] + (c['width'] - w) / 2
            e['y'] = c['y'] + (c['height'] - h) / 2
    return len(plan)


def edits(doc, baseline=None):
    """有基线：返回 (状态, 元素) 的增改删列表；无基线：返回 version > 1 的元素。"""
    if baseline is None:
        return [('edited', e) for e in _live(doc) if e.get('version', 1) > 1]
    old = {e['id']: e for e in baseline['elements']}
    cur = {e['id']: e for e in doc['elements']}
    out = []
    for i, e in cur.items():
        if i not in old:
            out.append(('added', e))
        elif e.get('isDeleted') and not old[i].get('isDeleted'):
            out.append(('deleted', e))
        elif e.get('version') != old[i].get('version'):
            out.append(('changed', e))
    out += [('removed', e) for i, e in old.items() if i not in cur]
    return out


def _dash_attr(e):
    st = e.get('strokeStyle')
    if st == 'dashed':
        return ' stroke-dasharray="8 6"'
    if st == 'dotted':
        return ' stroke-dasharray="2 5"'
    return ''


def _arrow_head_svg(x1, y1, x2, y2, color, sw, kind='arrow'):
    if not kind:
        return ''
    ang = math.atan2(y2 - y1, x2 - x1)
    size = max(10.0, sw * 4.5)
    if kind == 'dot':
        return f'<circle cx="{x2:.2f}" cy="{y2:.2f}" r="{sw * 2:.2f}" fill="{escape(color)}"/>'
    if kind == 'bar':
        px, py = math.cos(ang + math.pi / 2) * size * 0.5, math.sin(ang + math.pi / 2) * size * 0.5
        return (
            f'<line x1="{x2 - px:.2f}" y1="{y2 - py:.2f}" x2="{x2 + px:.2f}" y2="{y2 + py:.2f}" '
            f'stroke="{escape(color)}" stroke-width="{sw}" stroke-linecap="round"/>'
        )
    spread = 0.48
    lx = x2 - size * math.cos(ang - spread)
    ly = y2 - size * math.sin(ang - spread)
    rx = x2 - size * math.cos(ang + spread)
    ry = y2 - size * math.sin(ang + spread)
    if kind == 'triangle':
        return (
            f'<polygon points="{x2:.2f},{y2:.2f} {lx:.2f},{ly:.2f} {rx:.2f},{ry:.2f}" '
            f'fill="{escape(color)}" stroke="{escape(color)}" stroke-width="{sw}" stroke-linejoin="round"/>'
        )
    return (
        f'<path d="M {lx:.2f} {ly:.2f} L {x2:.2f} {y2:.2f} L {rx:.2f} {ry:.2f}" '
        f'fill="none" stroke="{escape(color)}" stroke-width="{sw}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _render_clean_svg(doc, vx, vy, vw, vh):
    live = _live(doc)
    by_id = {e['id']: e for e in live}
    bg_color = (doc.get('appState') or {}).get('viewBackgroundColor') or '#ffffff'
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{vw:.0f}" height="{vh:.0f}" '
        f'viewBox="{vx:.1f} {vy:.1f} {vw:.1f} {vh:.1f}">',
        f'<rect x="{vx:.1f}" y="{vy:.1f}" width="{vw:.1f}" height="{vh:.1f}" fill="{escape(bg_color)}"/>',
    ]

    def wrap_link(e, body):
        href = _safe_href(e.get('link'))
        if not href:
            return body
        return f'<a href="{escape(href, quote=True)}" target="_blank" rel="noopener noreferrer">{body}</a>'

    def shape_style(e):
        fill = 'none' if e.get('backgroundColor') in (None, 'transparent') else escape(e['backgroundColor'])
        op = e.get('opacity', 100)
        op_attr = f' opacity="{op / 100:.2f}"' if op is not None and op < 100 else ''
        return (
            f'fill="{fill}" stroke="{escape(e["strokeColor"])}" '
            f'stroke-width="{e.get("strokeWidth", 2)}"{_dash_attr(e)}{op_attr}'
        )

    for e in live:
        x, y, w, h = e['x'], e['y'], e.get('width', 0), e.get('height', 0)
        if e['type'] == 'rectangle':
            rx = min(12, w / 4, h / 4) if e.get('roundness') else 0
            out.append(wrap_link(e, f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx:.1f}" {shape_style(e)}/>'))
        elif e['type'] == 'ellipse':
            out.append(
                wrap_link(
                    e,
                    f'<ellipse cx="{x + w / 2}" cy="{y + h / 2}" rx="{w / 2}" ry="{h / 2}" {shape_style(e)}/>',
                )
            )
        elif e['type'] == 'diamond':
            pts = f'{x + w / 2},{y} {x + w},{y + h / 2} {x + w / 2},{y + h} {x},{y + h / 2}'
            out.append(wrap_link(e, f'<polygon points="{pts}" {shape_style(e)}/>'))

    for e in live:
        if e['type'] in ('arrow', 'line'):
            abs_pts = [(e['x'] + px, e['y'] + py) for px, py in e.get('points') or []]
            if len(abs_pts) < 2:
                continue
            pts = ' '.join(f'{px:.2f},{py:.2f}' for px, py in abs_pts)
            sw = e.get('strokeWidth', 2)
            col = e.get('strokeColor', TEXT)
            op = e.get('opacity', 100)
            op_attr = f' opacity="{op / 100:.2f}"' if op is not None and op < 100 else ''
            part = (
                f'<polyline points="{pts}" fill="none" stroke="{escape(col)}" stroke-width="{sw}" '
                f'stroke-linecap="round" stroke-linejoin="round"{_dash_attr(e)}{op_attr}/>'
            )
            if e['type'] == 'arrow':
                if e.get('endArrowhead'):
                    part += _arrow_head_svg(
                        abs_pts[-2][0], abs_pts[-2][1], abs_pts[-1][0], abs_pts[-1][1], col, sw, e.get('endArrowhead')
                    )
                if e.get('startArrowhead'):
                    part += _arrow_head_svg(
                        abs_pts[1][0], abs_pts[1][1], abs_pts[0][0], abs_pts[0][1], col, sw, e.get('startArrowhead')
                    )
            out.append(part)

    for e in live:
        if e['type'] != 'text':
            continue
        fs, lh = e['fontSize'], e.get('lineHeight', 1.25)
        align = e.get('textAlign', 'left')
        if align == 'center':
            tx, anchor = e['x'] + e['width'] / 2, ' text-anchor="middle"'
        elif align == 'right':
            tx, anchor = e['x'] + e['width'], ' text-anchor="end"'
        else:
            tx, anchor = e['x'], ''
        # 线上标签加浅色底块，避免线条穿字
        cid = e.get('containerId')
        if cid and cid in by_id and by_id[cid]['type'] in ('arrow', 'line'):
            out.append(
                f'<rect x="{e["x"] - 4:.1f}" y="{e["y"] - 2:.1f}" '
                f'width="{e["width"] + 8:.1f}" height="{e["height"] + 4:.1f}" '
                f'rx="4" fill="{escape(bg_color)}" opacity="0.92"/>'
            )
        spans = ''.join(
            f'<tspan x="{tx:.2f}" dy="{fs * lh if i else fs * 0.92:.2f}">{escape(line) or " "}</tspan>'
            for i, line in enumerate(e['text'].split('\n'))
        )
        node = (
            f'<text y="{e["y"]:.2f}" font-family="PingFang SC, Microsoft YaHei, -apple-system, sans-serif" '
            f'font-size="{fs}" fill="{escape(e["strokeColor"])}"{anchor} xml:space="preserve">{spans}</text>'
        )
        out.append(wrap_link(e, node))

    out.append('</svg>')
    return '\n'.join(out)


def export_svg(doc, out_path, padding=40):
    """导出紧边界矢量 SVG（非正方形裁剪，适合嵌入 Markdown 或 to-html）。"""
    live = _live(doc)
    x0, y0, x1, y1 = _doc_bounds(live)
    vx, vy = x0 - padding, y0 - padding
    vw, vh = max(100.0, (x1 - x0) + padding * 2), max(100.0, (y1 - y0) + padding * 2)
    _atomic_write_text(out_path, _render_clean_svg(doc, vx, vy, vw, vh) + '\n')
    return out_path


def render_preview(doc, out_dir, name='preview', region=None, max_px=3000):
    """按正方形取景渲染 SVG，再用 macOS Quick Look 转 PNG。返回 PNG 路径；无 qlmanage 时返回 SVG 路径。
    预览用系统字体、无手绘效果，只用于核对版面。region=(x, y, size)。"""
    live = _live(doc)
    if region:
        vx, vy, size = region
    else:
        x0, y0, x1, y1 = _doc_bounds(live)
        size = max(x1 - x0, y1 - y0, 200.0) + 80  # Quick Look 会裁成正方形，取景直接用正方形
        vx, vy = x0 - 40, y0 - 40
    os.makedirs(out_dir, exist_ok=True)
    svg_path = os.path.join(out_dir, f'{name}.svg')
    _atomic_write_text(svg_path, _render_clean_svg(doc, vx, vy, size, size) + '\n')
    if not shutil.which('qlmanage'):
        return svg_path
    png = svg_path + '.png'
    if os.path.exists(png):
        os.remove(png)
    subprocess.run(
        ['qlmanage', '-t', '-s', str(int(min(size, max_px))), '-o', out_dir, svg_path],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        check=False,
    )
    return png if os.path.exists(png) else svg_path


def _infer_title(doc, out_path):
    live = _live(doc)
    texts = [e for e in live if e['type'] == 'text' and not e.get('containerId') and e.get('text', '').strip()]
    if texts:
        top_text = max(texts, key=lambda e: (e.get('fontSize', 0), -e.get('y', 0)))
        first_line = top_text['text'].strip().splitlines()[0].strip()
        if first_line:
            return first_line[:60]
    return os.path.splitext(os.path.basename(out_path))[0] or 'Excalidraw Canvas'


def _read_asset(name):
    path = os.path.join(_ASSETS_DIR, name)
    with open(path, encoding='utf-8') as f:
        return f.read()


def render_html(doc, out_path, title=None, padding=48):
    """将 .excalidraw 渲染为完全离线、零 React 的单文件交互 HTML（内置 Rough.js 手绘引擎）。"""
    page_title = title or _infer_title(doc, out_path)
    rough_js = _read_asset('rough.min.js')
    viewer_css = _read_asset('viewer.css')
    viewer_js = _read_asset('viewer.js')

    safe_json = (
        json.dumps(doc, ensure_ascii=False)
        .replace('</', '<\\/')
        .replace('\u2028', '\\u2028')
        .replace('\u2029', '\\u2029')
    )
    # 同步生成 <noscript> 静态矢量兜底图
    live = _live(doc)
    x0, y0, x1, y1 = _doc_bounds(live)
    fallback_svg = _render_clean_svg(
        doc,
        x0 - padding,
        y0 - padding,
        max(100.0, (x1 - x0) + padding * 2),
        max(100.0, (y1 - y0) + padding * 2),
    )
    filename_stem = os.path.splitext(os.path.basename(out_path))[0] or 'diagram'

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(page_title)}</title>
<style>
{viewer_css}
</style>
</head>
<body data-filename="{escape(filename_stem, quote=True)}">
  <header class="toolbar" role="toolbar" aria-label="画布工具栏">
    <div class="toolbar-left">
      <span class="doc-title" title="{escape(page_title, quote=True)}">{escape(page_title)}</span>
      <span class="meta-badge" id="meta-count"></span>
    </div>
    <div class="toolbar-center">
      <button type="button" id="btn-zoom-out" title="缩小 (-)">−</button>
      <span class="zoom-readout" id="zoom-readout">100%</span>
      <button type="button" id="btn-zoom-in" title="放大 (+)">+</button>
      <button type="button" id="btn-fit" title="适配窗口 (0)">适配</button>
      <button type="button" id="btn-actual" title="100% 原始比例 (1)">100%</button>
    </div>
    <div class="toolbar-right">
      <button type="button" id="btn-style" class="is-active" title="切换手绘 / 规整风格">手绘</button>
      <button type="button" id="btn-grid" class="is-active" title="显示或隐藏点阵网格">网格</button>
      <button type="button" id="btn-export-svg" title="导出当前渲染的 SVG 文件">导出 SVG</button>
      <button type="button" id="btn-export-json" title="下载原始 .excalidraw 源文件">下载源码</button>
    </div>
  </header>
  <main class="stage show-grid" id="stage" tabindex="0" aria-label="Excalidraw 画布视口">
    <div class="canvas-layer" id="canvas-layer">
      <svg id="scene" xmlns="http://www.w3.org/2000/svg"></svg>
    </div>
    <div class="hint-pill" id="hint-pill">滚轮缩放 · 拖拽平移 · 双击适配</div>
    <noscript>
      <div class="noscript-wrap">
        <p>浏览器已禁用 JavaScript，以下为静态矢量视图：</p>
        {fallback_svg}
      </div>
    </noscript>
  </main>
  <script id="excalidraw-data" type="application/json">{safe_json}</script>
  <script>
{rough_js}
  </script>
  <script>
{viewer_js}
  </script>
</body>
</html>
"""
    _atomic_write_text(out_path, html)
    return out_path


def _main(argv=None):
    p = argparse.ArgumentParser(description='Excalidraw 画布校验、预览、矢量导出、离线 HTML 渲染与增量修改')
    sub = p.add_subparsers(dest='cmd', required=True)

    a = sub.add_parser('preview', help='渲染正方形预览（macOS Quick Look 转 PNG）')
    a.add_argument('file')
    a.add_argument('--region', nargs=3, type=float, metavar=('X', 'Y', 'SIZE'))
    a.add_argument('--out', default=os.path.join(tempfile.gettempdir(), 'excalidraw-preview'))
    a.add_argument('--name', default='preview')

    sub.add_parser('check', help='静态检查：重复 id、双向绑定、悬空引用、文字越界').add_argument('file')

    a = sub.add_parser('export-svg', help='导出紧边界矢量 SVG（适合嵌入 Markdown / to-html）')
    a.add_argument('file')
    a.add_argument('-o', '--output', required=True, help='输出 .svg 路径')
    a.add_argument('--padding', type=float, default=40.0, help='画布外边距（px，默认 40）')

    a = sub.add_parser('render', help='渲染离线单文件交互 HTML（Rough.js 手绘，零 React）')
    a.add_argument('file')
    a.add_argument('-o', '--output', required=True, help='输出 .html 路径')
    a.add_argument('--title', help='页面标题（默认取画布最大标题文字）')
    a.add_argument('--padding', type=float, default=48.0, help='画布外边距（px，默认 48）')

    a = sub.add_parser('edits', help='列出相对基线的新增/修改/删除元素')
    a.add_argument('file')
    a.add_argument('--baseline')

    a = sub.add_parser('patch', help='按原文精确替换文字（先备份再原子写）')
    a.add_argument('file')
    a.add_argument('changes', help='JSON 文件：[{"old": "...", "new": "...", "count": 1}]')

    sub.add_parser('backup', help='备份 .excalidraw 到临时目录').add_argument('file')

    args = p.parse_args(argv)

    if args.cmd == 'preview':
        print(render_preview(load(args.file), args.out, args.name, tuple(args.region) if args.region else None))
    elif args.cmd == 'check':
        problems = check(load(args.file))
        print('\n'.join(problems) if problems else 'OK：绑定完整，未发现文字越界')
        return 1 if problems else 0
    elif args.cmd == 'export-svg':
        print(export_svg(load(args.file), args.output, padding=args.padding))
    elif args.cmd == 'render':
        print(render_html(load(args.file), args.output, title=args.title, padding=args.padding))
    elif args.cmd == 'edits':
        rows = edits(load(args.file), load(args.baseline) if args.baseline else None)
        for state, e in rows:
            snippet = (e.get('text') or '').replace('\n', '⏎')[:24]
            print(f'{state:8} {e["type"]:10} v{e.get("version", 1):<4} ({round(e["x"])}, {round(e["y"])}) {snippet}')
        print(f'共 {len(rows)} 项')
    elif args.cmd == 'patch':
        doc = load(args.file)
        with open(args.changes, encoding='utf-8') as f:
            n = patch_texts(doc, json.load(f))
        print('备份：', backup(args.file))
        dump(doc, args.file)
        print(f'已修改 {n} 处文字')
    elif args.cmd == 'backup':
        print(backup(args.file))
    return 0


if __name__ == '__main__':
    sys.exit(_main())
