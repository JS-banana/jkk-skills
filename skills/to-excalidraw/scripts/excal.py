#!/usr/bin/env python3
"""Excalidraw 画布：代码生成、流式布局、增量编辑、静态校验、SVG 导出与离线 HTML 渲染（仅 Python 标准库）。

作为库（生成脚本里 sys.path 加入本目录后导入）:
    from excal import (
        Canvas, PALETTE, SOFT_BG, TEXT, MUTED, DARK,
        measure, wrap_text, load, dump, new_doc, backup,
        check, check_report, patch_texts, edits,
        render_preview, export_svg, render_html,
    )

作为命令行:
    python3 -B excal.py check FILE                                      # 绑定、越界、重叠与穿越校验
    python3 -B excal.py preview FILE [--region X Y SIZE] [--out DIR]    # 预览截图（优先无头 Chrome 截真实 HTML）
    python3 -B excal.py export-svg FILE -o OUT.svg [--padding 40]       # 导出紧边界消毒矢量 SVG
    python3 -B excal.py render FILE -o OUT.html [--title "..."]         # 渲染离线单文件交互 HTML（Rough.js，零 React）
    python3 -B excal.py edits FILE [--baseline OLD_FILE]                # 对比上次交付快照或指定基线的增改删
    python3 -B excal.py patch FILE CHANGES.json                         # 按原文精确替换文字（先备份再原子写）
    python3 -B excal.py backup FILE                                     # 备份到临时目录
"""
import argparse
import base64
import glob
import hashlib
import json
import math
import os
import random
import re
import shutil
import subprocess
import sys
import tempfile
import time
import unicodedata
from contextlib import contextmanager
from html import escape
from urllib.parse import urlparse

PALETTE = {  # (描边, 强调浅底)
    'blue': ('#1971c2', '#e7f5ff'),
    'green': ('#2f9e44', '#ebfbee'),
    'orange': ('#e8590c', '#fff4e6'),
    'violet': ('#6741d9', '#f3f0ff'),
    'red': ('#e03131', '#fff5f5'),
    'gray': ('#868e96', '#f8f9fa'),
}
SOFT_BG = {  # 外层大容器用的极浅底色（承托白底子卡，不抢主体视觉焦点）
    'blue': '#f6faff',
    'green': '#f6fcf7',
    'orange': '#fffaf2',
    'violet': '#faf8ff',
    'red': '#fff8f8',
    'gray': '#f8f9fa',
}
TEXT, MUTED, DARK = '#1e1e1e', '#495057', '#343a40'
_SHAPE_TYPES = ('rectangle', 'ellipse', 'diamond')
_SUPPORTED_TYPES = ('rectangle', 'ellipse', 'diamond', 'line', 'arrow', 'text', 'image', 'frame')
_SAFE_LINK_SCHEMES = ('', 'http', 'https', 'mailto')
_NO_LINE_START = set('。，、；：！？）】》」』”’.,;:!?)]}%')
_HEX_COLOR_RE = re.compile(r'^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{4}|[0-9a-fA-F]{6}|[0-9a-fA-F]{8})$')
_RGB_COLOR_RE = re.compile(
    r'^rgba?\(\s*\d{1,3}\s*,\s*\d{1,3}\s*,\s*\d{1,3}(?:\s*,\s*(?:0|1|0?\.\d+))?\s*\)$'
)
_NAMED_COLOR_RE = re.compile(r'^[a-zA-Z]{3,20}$')
_SAFE_IMAGE_DATA_RE = re.compile(
    r'^data:image/(?:png|jpeg|jpg|webp|gif|svg\+xml);base64,[A-Za-z0-9+/=\s]+$'
)

_SKILL_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_ASSETS_DIR = os.path.join(_SKILL_DIR, 'assets')


def _safe_num(val, default=0.0):
    try:
        num = float(val)
        return num if math.isfinite(num) else float(default)
    except (TypeError, ValueError):
        return float(default)


def _safe_color(val, default=TEXT):
    if not isinstance(val, str):
        return default
    s = val.strip()
    if s in ('transparent', 'none'):
        return s
    if _HEX_COLOR_RE.match(s) or _RGB_COLOR_RE.match(s) or _NAMED_COLOR_RE.match(s):
        return s
    return default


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


def _safe_image_data_url(url):
    if not isinstance(url, str):
        return None
    s = url.strip()
    return s if _SAFE_IMAGE_DATA_RE.match(s) else None


def char_w(c, fs):
    """估算单个字符宽度（对齐 learn-project 的 east_asian_width）：宽字符/歧义符号按 1.0，空格 0.35，其余 0.6。"""
    if c == ' ':
        return fs * 0.35
    if c == '\t':
        return fs * 1.4
    eaw = unicodedata.east_asian_width(c)
    if eaw in ('W', 'F', 'A') or ord(c) > 0x2E80:
        return fs
    return fs * 0.6


def measure(s, fs, line_height=1.25):
    """估算多行文字宽高。"""
    lines = str(s).split('\n')
    width = max((sum(char_w(c, fs) for c in line) for line in lines), default=0.0)
    return width, len(lines) * fs * line_height


def _is_ascii_word_char(ch):
    return ord(ch) <= 0x007F and not ch.isspace() and ch not in _NO_LINE_START


def _wrap_paragraph(para, max_width, fs):
    if not para or max_width <= 0:
        return [para]
    if sum(char_w(c, fs) for c in para) <= max_width:
        return [para]

    # 保留首行缩进（代码段、树状列表不丢缩进）
    leading_len = len(para) - len(para.lstrip(' \t'))
    indent = para[:leading_len]
    indent_w = sum(char_w(c, fs) for c in indent)
    if indent_w >= max_width * 0.7:
        indent = ''
        indent_w = 0.0
    body = para[leading_len:] if indent else para

    lines = []
    cur = indent
    cur_w = indent_w
    i = 0
    n = len(body)

    while i < n:
        ch = body[i]
        # 完整 ASCII 词尽量不从中间截断
        if _is_ascii_word_char(ch):
            j = i
            while j < n and _is_ascii_word_char(body[j]):
                j += 1
            token = body[i:j]
            tok_w = sum(char_w(c, fs) for c in token)
            if cur and cur_w + tok_w <= max_width:
                cur += token
                cur_w += tok_w
            elif (not cur or cur == indent) and cur_w + tok_w <= max_width:
                cur += token
                cur_w += tok_w
            elif tok_w <= max_width:
                lines.append(cur.rstrip())
                cur = token
                cur_w = tok_w
            else:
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
            if not cur or cur == indent:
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
            # 避头标点：标点尽量留在行尾或连带前一个字符一起下移
            if ch in _NO_LINE_START and len(cur) > 1:
                if cur_w + cw <= max_width + fs * 0.45:
                    cur += ch
                    lines.append(cur.rstrip())
                    cur = ''
                    cur_w = 0.0
                    i += 1
                    continue
                prev = cur[-1]
                lines.append(cur[:-1].rstrip())
                cur = prev + ch
                cur_w = char_w(prev, fs) + cw
                i += 1
                continue
            lines.append(cur.rstrip())
            cur = ch
            cur_w = cw
        else:
            cur += ch
            cur_w += cw
        i += 1

    if cur or not lines:
        lines.append(cur.rstrip() if cur.strip() else cur)
    return lines


def wrap_text(text, max_width, fs):
    """按估算宽度自动换行，保留显式换行符、空行与首行缩进，并做基础避头标点。"""
    if not text or max_width <= 0:
        return text
    out = []
    for para in str(text).split('\n'):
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


def _file_sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(65536), b''):
            h.update(chunk)
    return h.hexdigest()


def _cache_root():
    env_dir = os.environ.get('EXCAL_CACHE_DIR')
    if env_dir:
        return env_dir
    return os.path.join(os.path.expanduser('~'), '.cache', 'excalidraw')


def _snapshot_path(path, snap_dir=None):
    snap_dir = snap_dir or os.path.join(_cache_root(), 'snapshots')
    key = hashlib.sha256(os.path.realpath(path).encode('utf-8')).hexdigest()[:16]
    return os.path.join(snap_dir, f'{key}.json')


def save_snapshot(path, doc=None, snap_dir=None):
    """写入文件后记录已交付快照，供 edits 与覆盖保护使用。"""
    if doc is None:
        doc = load(path)
    payload = {
        'path': os.path.realpath(path),
        'sha256': _file_sha256(path),
        'saved_at': int(time.time() * 1000),
        'doc': doc,
    }
    sp = _snapshot_path(path, snap_dir=snap_dir)
    _atomic_write_text(sp, json.dumps(payload, ensure_ascii=False) + '\n')
    return sp


def load_snapshot(path, snap_dir=None):
    sp = _snapshot_path(path, snap_dir=snap_dir)
    if not os.path.exists(sp):
        return None
    try:
        with open(sp, encoding='utf-8') as f:
            return json.load(f)
    except (OSError, json.JSONDecodeError):
        return None


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def dump(doc, path, record_snapshot=False):
    _atomic_write_text(path, json.dumps(doc, ensure_ascii=False, indent=2) + '\n')
    if record_snapshot:
        save_snapshot(path, doc)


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
    dest_dir = dest_dir or os.path.join(_cache_root(), 'backups')
    os.makedirs(dest_dir, exist_ok=True)
    stem = os.path.splitext(os.path.basename(path))[0]
    stamp = f'{time.strftime("%Y%m%d-%H%M%S")}-{time.time_ns() % 1_000_000:06d}'
    dest = os.path.join(dest_dir, f'{stem}-{stamp}.excalidraw')
    shutil.copy2(path, dest)
    return dest


def _remap_colliding_ids(new_elements, existing_ids, rng):
    """重写与已有画布冲突的元素 ID 与 groupIds，并同步更新本批元素内的所有内部引用。"""
    id_map = {}
    group_map = {}
    used = set(existing_ids)

    def gen_id():
        while True:
            cand = ''.join(
                rng.choice('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')
                for _ in range(20)
            )
            if cand not in used:
                used.add(cand)
                return cand

    for e in new_elements:
        eid = e['id']
        if eid in used:
            id_map[eid] = gen_id()
        else:
            used.add(eid)

    for e in new_elements:
        for gid in e.get('groupIds') or []:
            if gid in existing_ids and gid not in group_map:
                group_map[gid] = gen_id()

    if not id_map and not group_map:
        return

    for e in new_elements:
        if e['id'] in id_map:
            e['id'] = id_map[e['id']]
        if e.get('containerId') in id_map:
            e['containerId'] = id_map[e['containerId']]
        if e.get('boundElements'):
            for b in e['boundElements']:
                if b.get('id') in id_map:
                    b['id'] = id_map[b['id']]
        for bk in ('startBinding', 'endBinding'):
            b = e.get(bk)
            if b and b.get('elementId') in id_map:
                b['elementId'] = id_map[b['elementId']]
        if e.get('groupIds'):
            e['groupIds'] = [group_map.get(g, id_map.get(g, g)) for g in e['groupIds']]


class _StackLayout:
    """纵向流式容器：自动累加 y，消除手算卡片/节点纵坐标。"""

    def __init__(self, canvas, x, y, w, gap=16):
        self.cv = canvas
        self.x = x
        self.y = y
        self.w = w
        self.gap = gap
        self.cursor_y = y
        self.items = []

    def card(self, color, title, desc=None, h=None, **kwargs):
        el = self.cv.card(self.x, self.cursor_y, self.w, h, color, title, desc=desc, **kwargs)
        self.cursor_y = el['y'] + el['height'] + self.gap
        self.items.append(el)
        return el

    def rect(self, h, **kwargs):
        el = self.cv.rect(self.x, self.cursor_y, self.w, h, **kwargs)
        self.cursor_y = el['y'] + el['height'] + self.gap
        self.items.append(el)
        return el

    def text(self, s, fs=16, **kwargs):
        el = self.cv.text(self.x, self.cursor_y, s, fs=fs, **kwargs)
        self.cursor_y = el['y'] + el['height'] + self.gap
        self.items.append(el)
        return el

    def spacer(self, px):
        self.cursor_y += px

    @property
    def bottom(self):
        return self.cursor_y - self.gap if self.items else self.y

    @property
    def height(self):
        return max(0.0, self.bottom - self.y)


class _RowLayout:
    """横向等宽流式容器：自动分配每列 x 与宽度。"""

    def __init__(self, canvas, x, y, total_w, cols, gap=24):
        self.cv = canvas
        self.x = x
        self.y = y
        self.total_w = total_w
        self.cols = max(1, int(cols))
        self.gap = gap
        self.col_w = (total_w - (self.cols - 1) * gap) / self.cols
        self.index = 0
        self.items = []

    def slot(self, span=1):
        sx = self.x + self.index * (self.col_w + self.gap)
        sw = self.col_w * span + self.gap * (span - 1)
        self.index += span
        return sx, self.y, sw

    def card(self, color, title, desc=None, h=None, span=1, **kwargs):
        sx, sy, sw = self.slot(span=span)
        el = self.cv.card(sx, sy, sw, h, color, title, desc=desc, **kwargs)
        self.items.append(el)
        return el

    def rect(self, h, label=None, label_fs=16, label_color=TEXT, span=1, **kwargs):
        sx, sy, sw = self.slot(span=span)
        el = self.cv.rect(sx, sy, sw, h, **kwargs)
        if label is not None:
            self.cv.label(el, label, fs=label_fs, color=label_color)
        self.items.append(el)
        return el

    def ellipse(self, h, label=None, label_fs=16, label_color=TEXT, span=1, **kwargs):
        sx, sy, sw = self.slot(span=span)
        el = self.cv.ellipse(sx, sy, sw, h, **kwargs)
        if label is not None:
            self.cv.label(el, label, fs=label_fs, color=label_color)
        self.items.append(el)
        return el

    def diamond(self, h, label=None, label_fs=16, label_color=TEXT, span=1, **kwargs):
        sx, sy, sw = self.slot(span=span)
        el = self.cv.diamond(sx, sy, sw, h, **kwargs)
        if label is not None:
            self.cv.label(el, label, fs=label_fs, color=label_color)
        self.items.append(el)
        return el

    @property
    def bottom(self):
        return max((e['y'] + e['height'] for e in self.items), default=self.y)

    @property
    def height(self):
        return max(0.0, self.bottom - self.y)


class _GridLayout:
    """多行多列网格布局：自动折行并按每行最高元素推进 y。"""

    def __init__(self, canvas, x, y, total_w, cols, gap_x=20, gap_y=16):
        self.cv = canvas
        self.x = x
        self.y = y
        self.total_w = total_w
        self.cols = max(1, int(cols))
        self.gap_x = gap_x
        self.gap_y = gap_y
        self.col_w = (total_w - (self.cols - 1) * gap_x) / self.cols
        self._col = 0
        self._row_y = y
        self._row_max_h = 0.0
        self.items = []

    def _next_pos(self):
        if self._col >= self.cols:
            self._col = 0
            self._row_y += self._row_max_h + self.gap_y
            self._row_max_h = 0.0
        sx = self.x + self._col * (self.col_w + self.gap_x)
        sy = self._row_y
        self._col += 1
        return sx, sy, self.col_w

    def card(self, color, title, desc=None, h=None, **kwargs):
        sx, sy, sw = self._next_pos()
        el = self.cv.card(sx, sy, sw, h, color, title, desc=desc, **kwargs)
        self._row_max_h = max(self._row_max_h, el['height'])
        self.items.append(el)
        return el

    def rect(self, h, label=None, label_fs=16, label_color=TEXT, **kwargs):
        sx, sy, sw = self._next_pos()
        el = self.cv.rect(sx, sy, sw, h, **kwargs)
        if label is not None:
            self.cv.label(el, label, fs=label_fs, color=label_color)
        self._row_max_h = max(self._row_max_h, el['height'])
        self.items.append(el)
        return el

    @property
    def bottom(self):
        return max((e['y'] + e['height'] for e in self.items), default=self.y)

    @property
    def height(self):
        return max(0.0, self.bottom - self.y)


class _ZoneBox:
    """自动包住子元素的分区上下文，离开 with 块时回写高度。"""

    def __init__(self, frame, title_el, inner_x, inner_y, inner_w, pad):
        self.frame = frame
        self.title = title_el
        self.x = inner_x
        self.y = inner_y
        self.w = inner_w
        self.pad = pad

    @property
    def bottom(self):
        return self.frame['y'] + self.frame['height']


class Canvas:
    """收集新元素或增量编辑已有画布。

    - 新建画布：cv = Canvas() ... cv.save(path)
    - 增量编辑已有画布：cv = Canvas.open(path) ... cv.commit()
    """

    def __init__(self, seed=None, font=5, roughness=1):
        self.rng = random.Random(seed)
        self.font = font
        self.roughness = roughness
        self.ts = int(time.time() * 1000)
        self.elements = []
        self._used_ids = set()
        self._source_path = None
        self._source_doc = None
        self._source_sha256 = None
        self._existing_by_id = {}
        self._dirty_existing_ids = set()
        self._port_records = {}  # (shape_id, side) -> list of (arrow, role)
        self._arrow_meta = {}  # arrow_id -> dict(a, b, side_a, side_b, label_el, label_offset, route, gap, curved, elbow_shift)

    @classmethod
    def open(cls, path, seed=None, font=None, roughness=None):
        """打开已有画布做增量编辑：继承原画布主风格，占用全部已有 ID 与 groupId，commit() 原子保存。"""
        doc = load(path)
        live = _live(doc)
        if font is None:
            fonts = [e.get('fontFamily') for e in live if e.get('type') == 'text' and e.get('fontFamily') is not None]
            font = max(set(fonts), key=fonts.count) if fonts else 5
        if roughness is None:
            roughs = [e.get('roughness') for e in live if e.get('type') in _SHAPE_TYPES and e.get('roughness') is not None]
            roughness = max(set(roughs), key=roughs.count) if roughs else 1
        cv = cls(seed=seed, font=font, roughness=roughness)
        cv._source_path = path
        cv._source_doc = doc
        cv._source_sha256 = _file_sha256(path)
        for e in doc.get('elements', []):
            eid = e.get('id')
            if eid:
                cv._used_ids.add(eid)
                cv._existing_by_id[eid] = e
            for gid in e.get('groupIds') or []:
                cv._used_ids.add(gid)
        # 登记已有箭头占用的连接边，避免增量连线与旧箭头起点完全重合
        for e in live:
            if e.get('type') != 'arrow' or not e.get('points'):
                continue
            pts = e['points']
            for bk, role, pt in (('startBinding', 'start', pts[0]), ('endBinding', 'end', pts[-1])):
                b = e.get(bk)
                if not b or b.get('elementId') not in cv._existing_by_id:
                    continue
                shp = cv._existing_by_id[b['elementId']]
                if shp.get('type') not in _SHAPE_TYPES:
                    continue
                ax, ay = _safe_num(e['x']) + _safe_num(pt[0]), _safe_num(e['y']) + _safe_num(pt[1])
                side = cls._infer_side(shp, ax, ay)
                cv._port_records.setdefault((shp['id'], side), []).append((e, role))
        return cv

    @staticmethod
    def _infer_side(shape, px, py):
        x, y, w, h = _safe_num(shape['x']), _safe_num(shape['y']), _safe_num(shape['width']), _safe_num(shape['height'])
        dists = {
            'left': abs(px - x),
            'right': abs(px - (x + w)),
            'top': abs(py - y),
            'bottom': abs(py - (y + h)),
        }
        return min(dists, key=dists.get)

    @property
    def existing(self):
        """已有画布中未删除的元素列表（仅 Canvas.open 后非空）。"""
        if not self._source_doc:
            return []
        return [e for e in self._source_doc.get('elements', []) if not e.get('isDeleted')]

    def _all_live(self):
        return list(self.existing) + [e for e in self.elements if not e.get('isDeleted')]

    def resolve_shape(self, el):
        """若传入的是文字元素，自动解析为其所属图形（containerId 容器或同组包含它的最小图形）。"""
        if not el or el.get('type') != 'text':
            return el
        pool = self._all_live()
        by_id = {e['id']: e for e in pool if 'id' in e}
        cid = el.get('containerId')
        if cid and cid in by_id and by_id[cid].get('type') in _SHAPE_TYPES:
            return by_id[cid]
        t_groups = set(el.get('groupIds') or [])
        if t_groups:
            same_group = [
                r
                for r in pool
                if r.get('type') in _SHAPE_TYPES
                and (t_groups & set(r.get('groupIds') or []))
                and r['x'] <= el['x'] + 1 <= r['x'] + r['width']
                and r['y'] <= el['y'] + 1 <= r['y'] + r['height']
            ]
            if same_group:
                return min(same_group, key=lambda r: r['width'] * r['height'])
        return el

    def find(self, text=None, id=None, type=None):
        """在已有元素（及当前新建元素）中查找目标元素；传 id 返回单个元素或 None，其余返回列表。"""
        pool = self._all_live()
        if id is not None:
            for e in pool:
                if e.get('id') == id:
                    return e
            return None
        matches = []
        for e in pool:
            if type is not None and e.get('type') != type:
                continue
            if text is not None:
                raw = e.get('originalText') or e.get('text') or ''
                if text not in raw:
                    continue
            matches.append(e)
        return matches

    def find_node(self, text):
        """按文字查找对应可连接图形（自动把 label 或 card 标题文字解析为外层图形并去重）。"""
        seen = set()
        nodes = []
        for t in self.find(text=text, type='text'):
            shp = self.resolve_shape(t)
            if shp and shp.get('id') not in seen:
                seen.add(shp['id'])
                nodes.append(shp)
        return nodes

    def _id(self):
        while True:
            cand = ''.join(
                self.rng.choice('abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789')
                for _ in range(20)
            )
            if cand not in self._used_ids:
                self._used_ids.add(cand)
                return cand

    def group(self):
        """返回一个新的 groupIds 列表，传给多个元素即可整体拖动。"""
        return [self._id()]

    def _touch_existing(self, shape):
        eid = shape.get('id')
        if eid in self._existing_by_id:
            self._dirty_existing_ids.add(eid)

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
        roughness=None,
        opacity=100,
        link=None,
    ):
        style = stroke_style if stroke_style is not None else ('dashed' if dashed else 'solid')
        eff_roughness = self.roughness if roughness is None else roughness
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
            roughness=eff_roughness,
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

    def _bind(self, shape, kind, eid):
        existing = list(shape.get('boundElements') or [])
        entry = {'type': kind, 'id': eid}
        if entry not in existing:
            existing.append(entry)
        shape['boundElements'] = existing
        self._touch_existing(shape)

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
        roughness=None,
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
        roughness=None,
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
        roughness=None,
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
        curved=False,
    ):
        """直线或折线箭头；传 start/end 元素则双向绑定。多点折线默认锐角（roundness=None），curved=True 时画平滑曲线。"""
        abs_pts = list(points) if points else [(x1, y1), (x2, y2)]
        x0, y0 = abs_pts[0]
        xs = [p[0] for p in abs_pts]
        ys = [p[1] for p in abs_pts]
        use_roundness = {'type': 2} if (curved or len(abs_pts) == 2) else None
        e = self._base(
            'arrow',
            x0,
            y0,
            max(xs) - min(xs),
            max(ys) - min(ys),
            stroke=color,
            sw=sw,
            dashed=dashed,
            roundness=use_roundness,
            stroke_style=stroke_style,
            roughness=1,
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
    def _edge_anchor(shape, side, gap, frac=0.5):
        x, y, w, h = shape['x'], shape['y'], shape['width'], shape['height']
        f = max(0.15, min(0.85, float(frac)))
        if side == 'right':
            return x + w + gap, y + h * f
        if side == 'left':
            return x - gap, y + h * f
        if side == 'bottom':
            return x + w * f, y + h + gap
        if side == 'top':
            return x + w * f, y - gap
        raise ValueError(f'未知连接边: {side!r}（仅支持 auto/top/bottom/left/right）')

    @staticmethod
    def _route_points(x1, y1, x2, y2, side_a, side_b, route, elbow_shift=0.0):
        if route == 'straight':
            return [(x1, y1), (x2, y2)]
        horiz_a = side_a in ('left', 'right')
        horiz_b = side_b in ('left', 'right')
        if route == 'auto' and (abs(x1 - x2) < 12 or abs(y1 - y2) < 12) and horiz_a == horiz_b:
            return [(x1, y1), (x2, y2)]
        if horiz_a and horiz_b:
            if abs(y1 - y2) < 2:
                return [(x1, y1), (x2, y2)]
            max_shift = max(0.0, abs(x2 - x1) / 2 - 16.0)
            clamped = max(-max_shift, min(max_shift, elbow_shift))
            mx = (x1 + x2) / 2 + clamped
            return [(x1, y1), (mx, y1), (mx, y2), (x2, y2)]
        if (not horiz_a) and (not horiz_b):
            if abs(x1 - x2) < 2:
                return [(x1, y1), (x2, y2)]
            max_shift = max(0.0, abs(y2 - y1) / 2 - 16.0)
            clamped = max(-max_shift, min(max_shift, elbow_shift))
            my = (y1 + y2) / 2 + clamped
            return [(x1, y1), (x1, my), (x2, my), (x2, y2)]
        if horiz_a and not horiz_b:
            return [(x1, y1), (x2, y1), (x2, y2)]
        return [(x1, y1), (x1, y2), (x2, y2)]

    @staticmethod
    def _polyline_label_center(abs_pts):
        best_len = -1.0
        best_mid = ((abs_pts[0][0] + abs_pts[-1][0]) / 2, (abs_pts[0][1] + abs_pts[-1][1]) / 2)
        for p1, p2 in zip(abs_pts, abs_pts[1:]):
            seg_len = math.hypot(p2[0] - p1[0], p2[1] - p1[1])
            if seg_len > best_len:
                best_len = seg_len
                best_mid = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
        return best_mid

    def _update_arrow_geometry(self, arr):
        meta = self._arrow_meta.get(arr['id'])
        if not meta:
            return
        a, b = meta['a'], meta['b']
        side_a, side_b = meta['side_a'], meta['side_b']
        fa, fb = meta['frac_a'], meta['frac_b']
        gap = meta['gap']
        ax0, ay0 = self._edge_anchor(a, side_a, 0, fa)
        bx0, by0 = self._edge_anchor(b, side_b, 0, fb)
        raw_dist = math.hypot(bx0 - ax0, by0 - ay0)
        eff_gap = min(gap, raw_dist / 4) if raw_dist > 0 else 0
        x1, y1 = self._edge_anchor(a, side_a, eff_gap, fa)
        x2, y2 = self._edge_anchor(b, side_b, eff_gap, fb)
        abs_pts = self._route_points(x1, y1, x2, y2, side_a, side_b, meta['route'], meta.get('elbow_shift', 0.0))
        x0, y0 = abs_pts[0]
        xs = [p[0] for p in abs_pts]
        ys = [p[1] for p in abs_pts]
        arr['x'] = x0
        arr['y'] = y0
        arr['width'] = max(xs) - min(xs)
        arr['height'] = max(ys) - min(ys)
        arr['points'] = [[px - x0, py - y0] for px, py in abs_pts]
        arr['roundness'] = {'type': 2} if (meta['curved'] or len(abs_pts) == 2) else None
        lbl = meta.get('label_el')
        if lbl:
            mx, my = self._polyline_label_center(abs_pts)
            ox, oy = meta['label_offset']
            lbl['x'] = mx - lbl['width'] / 2 + ox
            lbl['y'] = my - lbl['height'] / 2 + oy

    def _redistribute_ports(self, shape_id, side):
        recs = self._port_records.get((shape_id, side), [])
        n = len(recs)
        if n <= 1:
            return
        horiz_edge = side in ('top', 'bottom')

        def sort_key(item):
            arr, role = item
            meta = self._arrow_meta.get(arr['id'])
            if meta:
                other = meta['b'] if role == 'start' else meta['a']
                return (other['x'] + other['width'] / 2) if horiz_edge else (other['y'] + other['height'] / 2)
            # 已有旧箭头按其端口在边上的实际坐标参与排序
            pts = arr.get('points') or [[0, 0]]
            pt = pts[0] if role == 'start' else pts[-1]
            return (_safe_num(arr['x']) + _safe_num(pt[0])) if horiz_edge else (_safe_num(arr['y']) + _safe_num(pt[1]))

        ordered = sorted(recs, key=sort_key)
        self._port_records[(shape_id, side)] = ordered
        for idx, (arr, role) in enumerate(ordered):
            meta = self._arrow_meta.get(arr['id'])
            if not meta:
                continue  # 不挪动已有画布中的旧箭头，但为新箭头留出位置
            frac = (idx + 1) / (n + 1)
            if role == 'start':
                meta['frac_a'] = frac
                meta['elbow_shift'] = (idx - (n - 1) / 2) * 14.0
            else:
                meta['frac_b'] = frac
            self._update_arrow_geometry(arr)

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
        route='auto',
        curved=False,
    ):
        """自动计算边缘锚点、按对端几何位置排序错开端口、按需正交折弯，并建立双向绑定。
        若传入的是容器/卡片内的文字元素，自动解析为其所属图形。
        """
        a = self.resolve_shape(a)
        b = self.resolve_shape(b)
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

        ax0, ay0 = self._edge_anchor(a, side_a, 0, 0.5)
        bx0, by0 = self._edge_anchor(b, side_b, 0, 0.5)
        raw_dist = math.hypot(bx0 - ax0, by0 - ay0)
        eff_gap = min(gap, raw_dist / 4) if raw_dist > 0 else 0
        x1, y1 = self._edge_anchor(a, side_a, eff_gap, 0.5)
        x2, y2 = self._edge_anchor(b, side_b, eff_gap, 0.5)
        abs_pts = self._route_points(x1, y1, x2, y2, side_a, side_b, route)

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
            points=abs_pts,
            curved=curved,
        )
        lbl_el = None
        if label:
            tw, th = measure(label, label_fs)
            mx, my = self._polyline_label_center(abs_pts)
            lbl_el = self.text(
                mx - tw / 2 + label_offset[0],
                my - th / 2 + label_offset[1],
                label,
                label_fs,
                color=label_color or color,
                container=arr['id'],
                align='center',
            )
            self._bind(arr, 'text', lbl_el['id'])

        self._arrow_meta[arr['id']] = {
            'a': a,
            'b': b,
            'side_a': side_a,
            'side_b': side_b,
            'frac_a': 0.5,
            'frac_b': 0.5,
            'gap': gap,
            'route': route,
            'curved': curved,
            'label_el': lbl_el,
            'label_offset': label_offset,
        }
        self._port_records.setdefault((a['id'], side_a), []).append((arr, 'start'))
        self._port_records.setdefault((b['id'], side_b), []).append((arr, 'end'))
        self._redistribute_ports(a['id'], side_a)
        self._redistribute_ports(b['id'], side_b)
        return arr

    def line(self, points, color=PALETTE['gray'][0], dashed=True, sw=2, stroke_style=None, curved=False, polygon=False):
        """折线（如阶段分隔线）。多点默认锐角折线（roundness=None），curved=True 时画平滑曲线。"""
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
            roundness={'type': 2} if curved else None,
            stroke_style=stroke_style,
        )
        e.update(
            points=[[px - x0, py - y0] for px, py in points],
            lastCommittedPoint=None,
            startBinding=None,
            endBinding=None,
            startArrowhead=None,
            endArrowhead=None,
            polygon=polygon,
        )
        return e

    def zone(self, x, y, w, h, title, title_fs=22, color='gray', sw=1.5, bg='transparent'):
        """分区：浅灰细虚线圆角框 + 左上角标题（框与标题同组，可配 SOFT_BG 极浅底）。"""
        stroke = PALETTE[color][0] if isinstance(color, str) and color in PALETTE else color
        g = self.group()
        r = self.rect(x, y, w, h, stroke=stroke, bg=bg, dashed=True, sw=sw, group=g)
        self.text(x + 20, y + 16, title, title_fs, group=g)
        return r

    @contextmanager
    def zone_wrap(self, x, y, w, title, pad=20, header_h=54, title_fs=22, color='gray', min_h=120, sw=1.5, bg='transparent'):
        """自动包住子元素的分区上下文：with 块结束后按子元素底边自动回写分区高度。"""
        stroke = PALETTE[color][0] if isinstance(color, str) and color in PALETTE else color
        g = self.group()
        r = self.rect(x, y, w, min_h, stroke=stroke, bg=bg, dashed=True, sw=sw, group=g)
        t = self.text(x + pad, y + 16, title, title_fs, group=g)
        start_idx = len(self.elements)
        box = _ZoneBox(r, t, x + pad, y + header_h, w - pad * 2, pad)
        yield box
        children = self.elements[start_idx:]
        if children:
            max_bottom = max(_element_bounds(e)[3] for e in children)
            r['height'] = max(min_h, math.ceil(max_bottom - y + pad))

    def stack(self, x, y, w, gap=16):
        """创建纵向流式容器。"""
        return _StackLayout(self, x, y, w, gap=gap)

    def row(self, x, y, total_w, cols, gap=24):
        """创建横向等宽流式容器。"""
        return _RowLayout(self, x, y, total_w, cols, gap=gap)

    def grid(self, x, y, total_w, cols, gap_x=20, gap_y=16):
        """创建多行多列网格容器。"""
        return _GridLayout(self, x, y, total_w, cols, gap_x=gap_x, gap_y=gap_y)

    def card(
        self,
        x,
        y,
        w,
        h,
        color,
        title,
        desc=None,
        title_fs=19,
        desc_fs=15,
        tag=None,
        lean=None,
        dashed=False,
        auto_wrap=True,
        link=None,
        surface='tint',
        highlight=None,
        highlight_color='orange',
        sw=None,
    ):
        """三档视觉层级卡片（默认自动折行并整体编组；h=None 自动算高）：
        - surface='tint'（默认）：浅彩底 + 2px 语义手绘框 + 彩标题 + 深黑正文，适合透明/白底分区内的独立卡片（要点卡、决策卡、图例呼应）
        - surface='clean'：纯白底 + 2px 语义手绘框 + 彩标题 + 深黑正文，适合放在浅彩/浅灰大容器（SOFT_BG）内形成「浅底托白卡」明暗反差
        - surface='muted'：极浅色底（SOFT_BG[color]）+ 1.5px 细框，用于次要补充信息
        - highlight：底部强调句（全图克制用于 1–3 处真正红线/关键边界，避免每张卡混入杂色）
        """
        stroke, tint_bg = PALETTE[color] if isinstance(color, str) else color
        if surface == 'tint':
            bg = tint_bg
            body_color = TEXT
            border_w = 2.0 if sw is None else sw
        elif surface == 'clean':
            bg = '#ffffff'
            body_color = TEXT
            border_w = 2.0 if sw is None else sw
        elif surface == 'muted':
            bg = SOFT_BG.get(color, '#f8f9fa') if isinstance(color, str) else '#f8f9fa'
            body_color = MUTED
            border_w = 1.5 if sw is None else sw
        else:
            raise ValueError(f'未知 surface: {surface!r}（仅支持 tint / clean / muted）')

        pad_x, pad_y = 18, 14
        inner_w = max(w - pad_x * 2, desc_fs * 4)
        desc_text = wrap_text(desc, inner_w, desc_fs) if (desc and auto_wrap) else desc
        lean_text = wrap_text(lean, inner_w, desc_fs) if (lean and auto_wrap) else lean
        hi_text = wrap_text(highlight, inner_w, desc_fs) if (highlight and auto_wrap) else highlight

        yy = y + pad_y + title_fs * 1.25 + 8
        desc_h = measure(desc_text, desc_fs)[1] if desc_text else 0
        lean_h = measure(lean_text, desc_fs)[1] if lean_text else 0
        hi_h = measure(hi_text, desc_fs)[1] if hi_text else 0
        blocks = [bh for bh in (desc_h, lean_h, hi_h) if bh > 0]
        content_h = sum(blocks) + max(0, len(blocks) - 1) * 6
        card_h = max(76, math.ceil((yy + content_h) - y + 16)) if h is None else h

        g = self.group()
        r = self.rect(x, y, w, card_h, stroke=stroke, bg=bg, dashed=dashed, sw=border_w, group=g, link=link)
        self.text(x + pad_x, y + pad_y, title, title_fs, stroke, group=g, link=link)
        cur_y = yy
        if desc_text:
            self.text(x + pad_x, cur_y, desc_text, desc_fs, body_color, group=g)
            cur_y += desc_h + 6
        if lean_text:
            self.text(x + pad_x, cur_y, lean_text, desc_fs, stroke, group=g)
            cur_y += lean_h + 6
        if hi_text:
            hi_col = PALETTE[highlight_color][0] if highlight_color in PALETTE else highlight_color
            self.text(x + pad_x, cur_y, hi_text, desc_fs, hi_col, group=g)
        if tag:
            self.text(x + w - pad_x - measure(tag, 13)[0], y + pad_y + 3, tag, 13, stroke, group=g)
        return r

    def save(self, path, overwrite=False):
        """保存新画布并记录交付快照。若目标已存在且自上次交付后未被用户改过，先备份再允许重跑覆盖。"""
        if self._source_doc is not None:
            raise RuntimeError('当前画布由 Canvas.open() 打开，请调用 commit() 提交增量改动，禁止用 save() 覆盖旧画布')
        if os.path.exists(path):
            if not overwrite:
                snap = load_snapshot(path)
                if not snap or snap.get('sha256') != _file_sha256(path):
                    raise FileExistsError(
                        f'{path} 已存在且与上次交付快照不同（或无快照）：已有画布请用 Canvas.open() / patch，不要覆盖用户改动'
                    )
            backup(path)
        doc = new_doc(self.elements)
        dump(doc, path, record_snapshot=True)
        return path

    def commit(self):
        """提交 Canvas.open(path) 的增量改动：先校验磁盘文件未被中途修改，再备份、原子写盘并更新交付快照。"""
        if not self._source_path or self._source_doc is None:
            raise RuntimeError('commit() 仅用于 Canvas.open(path) 打开的画布；新画布请使用 save(path)')
        if self._source_sha256 and os.path.exists(self._source_path):
            if _file_sha256(self._source_path) != self._source_sha256:
                raise RuntimeError(
                    f'{self._source_path} 在 Canvas.open() 后已被外部修改，已中止 commit；请重新 open() 合并改动'
                )
        bak = backup(self._source_path)
        ts = int(time.time() * 1000)
        for eid in self._dirty_existing_ids:
            e = self._existing_by_id[eid]
            e['version'] = e.get('version', 1) + 1
            e['versionNonce'] = self.rng.randint(1, 2**31 - 1)
            e['updated'] = ts
        self._source_doc['elements'].extend(self.elements)
        dump(self._source_doc, self._source_path, record_snapshot=True)
        self._source_sha256 = _file_sha256(self._source_path)
        self.elements = []
        self._dirty_existing_ids.clear()
        return bak

    def append_to(self, path):
        """兼容入口：先备份，自动解决元素 ID 与 groupIds 冲突并补齐跨新旧元素绑定，原子追加并更新快照。"""
        bak = backup(path)
        doc = load(path)
        existing_by_id = {e['id']: e for e in doc.get('elements', []) if 'id' in e}
        existing_all_ids = set(existing_by_id.keys())
        for e in doc.get('elements', []):
            for gid in e.get('groupIds') or []:
                existing_all_ids.add(gid)
        _remap_colliding_ids(self.elements, existing_all_ids, self.rng)

        # 若新箭头通过 startBinding/endBinding 指向了已有元素，同步把反向绑定写回已有元素
        ts = int(time.time() * 1000)
        for e in self.elements:
            if e.get('type') == 'arrow':
                for bk in ('startBinding', 'endBinding'):
                    b = e.get(bk)
                    if b and b.get('elementId') in existing_by_id:
                        target = existing_by_id[b['elementId']]
                        be = list(target.get('boundElements') or [])
                        entry = {'type': 'arrow', 'id': e['id']}
                        if entry not in be:
                            be.append(entry)
                            target['boundElements'] = be
                            target['version'] = target.get('version', 1) + 1
                            target['versionNonce'] = self.rng.randint(1, 2**31 - 1)
                            target['updated'] = ts

        doc['elements'].extend(self.elements)
        dump(doc, path, record_snapshot=True)
        return bak


def _live(doc):
    return [e for e in doc.get('elements', []) if not e.get('isDeleted')]


def unsupported_elements(doc):
    """统计画布中渲染器暂不支持完整还原的元素类型及数量。"""
    counts = {}
    for e in _live(doc):
        t = e.get('type') or 'unknown'
        if t not in _SUPPORTED_TYPES:
            counts[t] = counts.get(t, 0) + 1
    return counts


def _element_bounds(e):
    if e['type'] in ('arrow', 'line') and e.get('points'):
        xs = [_safe_num(e.get('x')) + _safe_num(p[0]) for p in e['points']]
        ys = [_safe_num(e.get('y')) + _safe_num(p[1]) for p in e['points']]
        pad = max(_safe_num(e.get('strokeWidth'), 2), 6.0)
        x0, y0, x1, y1 = min(xs) - pad, min(ys) - pad, max(xs) + pad, max(ys) + pad
    else:
        x0 = _safe_num(e.get('x'))
        y0 = _safe_num(e.get('y'))
        x1 = x0 + _safe_num(e.get('width'))
        y1 = y0 + _safe_num(e.get('height'))
    ang = _safe_num(e.get('angle'), 0.0)
    if abs(ang) > 1e-4:
        cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
        ca, sa = math.cos(ang), math.sin(ang)
        corners = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
        rxs = [cx + (px - cx) * ca - (py - cy) * sa for px, py in corners]
        rys = [cy + (px - cx) * sa + (py - cy) * ca for px, py in corners]
        return min(rxs), min(rys), max(rxs), max(rys)
    return x0, y0, x1, y1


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


def _boxes_overlap(a, b, margin=0.0):
    return not (
        a[2] <= b[0] + margin
        or b[2] <= a[0] + margin
        or a[3] <= b[1] + margin
        or b[3] <= a[1] + margin
    )


def _box_contains(outer, inner, tol=2.0):
    return (
        outer[0] - tol <= inner[0]
        and outer[1] - tol <= inner[1]
        and outer[2] + tol >= inner[2]
        and outer[3] + tol >= inner[3]
    )


def _seg_intersects_rect(p1, p2, rect, shrink=3.0):
    """Liang-Barsky 线段-矩形相交检测（用于发现连线穿过无关节点）。"""
    rx0, ry0, rx1, ry1 = rect[0] + shrink, rect[1] + shrink, rect[2] - shrink, rect[3] - shrink
    if rx0 >= rx1 or ry0 >= ry1:
        return False
    x1, y1 = p1
    x2, y2 = p2
    dx, dy = x2 - x1, y2 - y1
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, x1 - rx0), (dx, rx1 - x1), (-dy, y1 - ry0), (dy, ry1 - y1)):
        if abs(p) < 1e-9:
            if q < 0:
                return False
        else:
            r = q / p
            if p < 0:
                if r > t1:
                    return False
                if r > t0:
                    t0 = r
            else:
                if r < t0:
                    return False
                if r < t1:
                    t1 = r
    return t0 < t1


def check_report(doc):
    """返回 {'errors': [...], 'warnings': [...]}。
    errors：重复 id、双向绑定、悬空引用、文字越界（含菱形/椭圆内接框）、文字间重叠、同级形状部分重叠；
    warnings：连线穿过无关节点、存在渲染器不支持的元素类型。
    """
    errors, warnings = [], []
    els = doc.get('elements', [])
    by_id = {}
    for e in els:
        if e['id'] in by_id:
            errors.append(f'重复 id {e["id"]}')
        by_id[e['id']] = e

    live = _live(doc)
    for e in live:
        for b in e.get('boundElements') or []:
            o = by_id.get(b['id'])
            if not o or o.get('isDeleted'):
                errors.append(f'{e["type"]} {e["id"]} 引用了不存在的 {b["type"]} {b["id"]}')
            elif b['type'] == 'text' and o.get('containerId') != e['id']:
                errors.append(f'文字 {o["id"]} 未回指容器 {e["id"]}')
            elif b['type'] == 'arrow':
                sb = (o.get('startBinding') or {}).get('elementId')
                eb = (o.get('endBinding') or {}).get('elementId')
                if sb != e['id'] and eb != e['id']:
                    errors.append(f'形状 {e["id"]} 声明绑定箭头 {o["id"]}，但箭头未回指该形状')
        if e['type'] == 'text' and e.get('containerId'):
            c = by_id.get(e['containerId'])
            if not c or c.get('isDeleted') or {'type': 'text', 'id': e['id']} not in (c.get('boundElements') or []):
                errors.append(f'文字 {e["id"]}「{e["text"][:12]}」与容器单向绑定')
        if e['type'] == 'arrow':
            for k in ('startBinding', 'endBinding'):
                b = e.get(k)
                if not b:
                    continue
                target = by_id.get(b['elementId'])
                if (
                    not target
                    or target.get('isDeleted')
                    or {'type': 'arrow', 'id': e['id']} not in (target.get('boundElements') or [])
                ):
                    errors.append(f'箭头 {e["id"]} 的 {k} 单向绑定')
                elif target.get('type') == 'text' and target.get('containerId'):
                    errors.append(f'箭头 {e["id"]} 的 {k} 错误绑定到了容器内文字 {target["id"]}，应绑定到所属图形')

    shapes = [e for e in live if e['type'] in _SHAPE_TYPES]
    texts = [e for e in live if e['type'] == 'text']

    # 1. 文字越界校验（菱形/椭圆按可用内接框，同组卡片文字归属优先匹配同组形状）
    for t in texts:
        cid = t.get('containerId')
        if cid:
            container = by_id.get(cid)
            if container and container.get('type') not in _SHAPE_TYPES:
                continue
            box = container
        else:
            t_groups = set(t.get('groupIds') or [])
            same_group = [
                r
                for r in shapes
                if t_groups
                and (t_groups & set(r.get('groupIds') or []))
                and r['x'] <= t['x'] + 1 <= r['x'] + r['width']
                and r['y'] <= t['y'] + 1 <= r['y'] + r['height']
            ]
            if same_group:
                box = min(same_group, key=lambda r: r['width'] * r['height'])
            else:
                inside = [
                    r
                    for r in shapes
                    if r['x'] <= t['x'] + 1 <= r['x'] + r['width']
                    and r['y'] <= t['y'] + 1 <= r['y'] + r['height']
                ]
                box = min(inside, key=lambda r: r['width'] * r['height']) if inside else None

        if not box:
            continue
        btype = box['type']
        if btype == 'diamond':
            max_w = max(24.0, box['width'] * 0.55)
            max_h = max(24.0, box['height'] * 0.55)
            if t['width'] > max_w or t['height'] > max_h:
                errors.append(
                    f'菱形内文字超出可用区：「{t["text"][:16]}」宽 {round(t["width"])}px > {round(max_w)}px'
                )
        elif btype == 'ellipse':
            max_w = max(24.0, box['width'] / math.sqrt(2) - 8)
            max_h = max(24.0, box['height'] / math.sqrt(2) - 8)
            if t['width'] > max_w or t['height'] > max_h:
                errors.append(
                    f'椭圆内文字超出可用区：「{t["text"][:16]}」宽 {round(t["width"])}px > {round(max_w)}px'
                )
        else:
            if (
                t['x'] + t['width'] > box['x'] + box['width'] - 2
                or t['y'] + t['height'] > box['y'] + box['height'] - 2
            ):
                errors.append(f'文字超出所在框：「{t["text"][:16]}」 at ({round(t["x"])}, {round(t["y"])})')

    # 2. 文字之间重叠检测（能抓到 card 标题撞右上角 tag 等排版冲突）
    t_boxes = [(t, _element_bounds(t)) for t in texts]
    for i in range(len(t_boxes)):
        ti, bi = t_boxes[i]
        for j in range(i + 1, len(t_boxes)):
            tj, bj = t_boxes[j]
            if _boxes_overlap(bi, bj, margin=1.0):
                errors.append(
                    f'文字重叠：「{ti["text"][:12]}」({round(bi[0])},{round(bi[1])}) 与 '
                    f'「{tj["text"][:12]}」({round(bj[0])},{round(bj[1])})'
                )

    # 3. 形状部分重叠检测（告警级：允许容器嵌套与刻意压角徽标，--strict 时拦截）
    s_boxes = [(s, _element_bounds(s)) for s in shapes]
    for i in range(len(s_boxes)):
        si, bi = s_boxes[i]
        for j in range(i + 1, len(s_boxes)):
            sj, bj = s_boxes[j]
            if _boxes_overlap(bi, bj, margin=2.0) and not _box_contains(bi, bj) and not _box_contains(bj, bi):
                warnings.append(
                    f'形状部分重叠：{si["type"]} {si["id"][:8]}({round(bi[0])},{round(bi[1])}) 与 '
                    f'{sj["type"]} {sj["id"][:8]}({round(bj[0])},{round(bj[1])})'
                )

    # 4. 线上标签压住端点节点检测（告警级）
    for t, tb in t_boxes:
        cid = t.get('containerId')
        if not cid or cid not in by_id or by_id[cid].get('type') != 'arrow':
            continue
        arr = by_id[cid]
        for bk in ('startBinding', 'endBinding'):
            end_id = (arr.get(bk) or {}).get('elementId')
            if end_id and end_id in by_id and by_id[end_id].get('type') in _SHAPE_TYPES:
                sb = _element_bounds(by_id[end_id])
                if _boxes_overlap(tb, sb, margin=1.0):
                    warnings.append(f'线上标签「{t["text"][:12]}」压住端点形状 {end_id[:8]}（节点间隙偏窄）')

    # 4. 箭头穿越无关节点检测（告警级，给出明确 id）
    for e in live:
        if e['type'] != 'arrow' or not e.get('points') or len(e['points']) < 2:
            continue
        abs_pts = [(_safe_num(e['x']) + _safe_num(p[0]), _safe_num(e['y']) + _safe_num(p[1])) for p in e['points']]
        end_ids = {
            (e.get('startBinding') or {}).get('elementId'),
            (e.get('endBinding') or {}).get('elementId'),
        }
        p_start, p_end = abs_pts[0], abs_pts[-1]
        for s, sb in s_boxes:
            if s['id'] in end_ids:
                continue
            # 跳过包住起点或终点的外层容器（如 zone / core）
            start_in = sb[0] - 4 <= p_start[0] <= sb[2] + 4 and sb[1] - 4 <= p_start[1] <= sb[3] + 4
            end_in = sb[0] - 4 <= p_end[0] <= sb[2] + 4 and sb[1] - 4 <= p_end[1] <= sb[3] + 4
            if start_in or end_in:
                continue
            if any(_seg_intersects_rect(u, v, sb) for u, v in zip(abs_pts, abs_pts[1:])):
                warnings.append(f'箭头 {e["id"][:8]} 穿过无关形状 {s["type"]} {s["id"][:8]}')

    # 5. 不支持元素告警
    unsup = unsupported_elements(doc)
    if unsup:
        detail = ', '.join(f'{k}×{v}' for k, v in sorted(unsup.items()))
        warnings.append(f'包含渲染器暂不支持完整还原的元素：{detail}（HTML/SVG 将显示占位框）')

    return {'errors': errors, 'warnings': warnings}


def check(doc):
    """兼容旧接口：返回错误列表（重复 id、双向绑定、悬空引用、文字越界与重叠、形状部分重叠）。"""
    return check_report(doc)['errors']


def patch_texts(doc, changes):
    """changes: [{'old': 原文, 'new': 新文, 'count': 预期命中次数(默认 1)}]。全部校验通过才修改。
    同时兼容 Excalidraw 软换行后的 originalText，并自动重新居中容器与线上标签。
    """
    live = [e for e in _live(doc) if e['type'] == 'text']
    plan = []
    for c in changes:
        target = c['old']
        hits = [e for e in live if e.get('originalText', e.get('text')) == target or e.get('text') == target]
        if len(hits) != c.get('count', 1):
            raise ValueError(
                f'「{target[:20]}」预期 {c.get("count", 1)} 处，实际 {len(hits)} 处，未做任何修改'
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
            version=e.get('version', 1) + 1,
            versionNonce=rng.randint(1, 2**31 - 1),
            updated=ts,
        )
        cid = e.get('containerId')
        if cid in by_id:
            c = by_id[cid]
            if c.get('type') in _SHAPE_TYPES:
                e['x'] = c['x'] + (c['width'] - w) / 2
                e['y'] = c['y'] + (c['height'] - h) / 2
            elif c.get('type') in ('arrow', 'line') and c.get('points'):
                abs_pts = [(_safe_num(c['x']) + _safe_num(p[0]), _safe_num(c['y']) + _safe_num(p[1])) for p in c['points']]
                mx, my = Canvas._polyline_label_center(abs_pts)
                e['x'] = mx - w / 2
                e['y'] = my - h / 2
    return len(plan)


def edits(doc, baseline=None, path=None):
    """有基线（或该路径有已交付快照）：返回 (状态, 元素) 的增改删列表；否则回退返回 version > 1 的元素。"""
    if baseline is None and path is not None:
        snap = load_snapshot(path)
        if snap and isinstance(snap.get('doc'), dict):
            baseline = snap['doc']
    if baseline is None:
        return [('edited', e) for e in _live(doc) if e.get('version', 1) > 1]
    old = {e['id']: e for e in baseline.get('elements', [])}
    cur = {e['id']: e for e in doc.get('elements', [])}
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
    col = escape(_safe_color(color, TEXT))
    if kind in ('dot', 'circle', 'circle_outline'):
        fill = 'none' if kind == 'circle_outline' else col
        return f'<circle cx="{x2:.2f}" cy="{y2:.2f}" r="{sw * 2.2:.2f}" fill="{fill}" stroke="{col}" stroke-width="{sw:.2f}"/>'
    if kind == 'bar':
        px, py = math.cos(ang + math.pi / 2) * size * 0.5, math.sin(ang + math.pi / 2) * size * 0.5
        return (
            f'<line x1="{x2 - px:.2f}" y1="{y2 - py:.2f}" x2="{x2 + px:.2f}" y2="{y2 + py:.2f}" '
            f'stroke="{col}" stroke-width="{sw:.2f}" stroke-linecap="round"/>'
        )
    if kind in ('diamond', 'diamond_outline'):
        fill = 'none' if kind == 'diamond_outline' else col
        d = size * 0.75
        bx, by = x2 - d * 2 * math.cos(ang), y2 - d * 2 * math.sin(ang)
        mx, my = (x2 + bx) / 2, (y2 + by) / 2
        px, py = math.cos(ang + math.pi / 2) * d * 0.65, math.sin(ang + math.pi / 2) * d * 0.65
        pts = f'{x2:.2f},{y2:.2f} {mx + px:.2f},{my + py:.2f} {bx:.2f},{by:.2f} {mx - px:.2f},{my - py:.2f}'
        return f'<polygon points="{pts}" fill="{fill}" stroke="{col}" stroke-width="{sw:.2f}" stroke-linejoin="round"/>'
    spread = 0.48
    lx = x2 - size * math.cos(ang - spread)
    ly = y2 - size * math.sin(ang - spread)
    rx = x2 - size * math.cos(ang + spread)
    ry = y2 - size * math.sin(ang + spread)
    if kind in ('triangle', 'triangle_outline'):
        fill = 'none' if kind == 'triangle_outline' else col
        return (
            f'<polygon points="{x2:.2f},{y2:.2f} {lx:.2f},{ly:.2f} {rx:.2f},{ry:.2f}" '
            f'fill="{fill}" stroke="{col}" stroke-width="{sw:.2f}" stroke-linejoin="round"/>'
        )
    return (
        f'<path d="M {lx:.2f} {ly:.2f} L {x2:.2f} {y2:.2f} L {rx:.2f} {ry:.2f}" '
        f'fill="none" stroke="{col}" stroke-width="{sw:.2f}" stroke-linecap="round" stroke-linejoin="round"/>'
    )


def _svg_font_family(font_id, has_embedded_fonts=False):
    if font_id in (3, 8):
        return 'ui-monospace, SFMono-Regular, Menlo, Consolas, monospace'
    if font_id in (2, 6, 9, 10):
        return 'PingFang SC, Microsoft YaHei, -apple-system, sans-serif'
    if has_embedded_fonts:
        return 'Excalifont, Xiaolai, Xiaolai SC, PingFang SC, Microsoft YaHei, sans-serif'
    return 'PingFang SC, Microsoft YaHei, -apple-system, sans-serif'


def _svg_wrap_transform(e, body):
    ang = _safe_num(e.get('angle'), 0.0)
    if abs(ang) <= 1e-4:
        return body
    x0, y0, x1, y1 = _element_bounds({**e, 'angle': 0})
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    deg = math.degrees(ang)
    return f'<g transform="rotate({deg:.2f} {cx:.2f} {cy:.2f})">{body}</g>'


def _render_clean_svg(doc, vx, vy, vw, vh, font_css=''):
    """消毒的静态矢量 SVG 渲染器（用于 export-svg 与 <noscript> 兜底；遵循数组 z-order）。"""
    live = _live(doc)
    by_id = {e['id']: e for e in live if 'id' in e}
    files = doc.get('files') or {}
    bg_color = _safe_color((doc.get('appState') or {}).get('viewBackgroundColor'), '#ffffff')
    vx, vy, vw, vh = _safe_num(vx), _safe_num(vy), _safe_num(vw, 100.0), _safe_num(vh, 100.0)
    has_embedded = bool(font_css)

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{vw:.0f}" height="{vh:.0f}" '
        f'viewBox="{vx:.1f} {vy:.1f} {vw:.1f} {vh:.1f}">',
    ]
    if font_css:
        out.append(f'<defs><style>{font_css}</style></defs>')
    out.append(f'<rect x="{vx:.1f}" y="{vy:.1f}" width="{vw:.1f}" height="{vh:.1f}" fill="{escape(bg_color)}"/>')

    def wrap_link(e, body):
        href = _safe_href(e.get('link'))
        if not href:
            return body
        return f'<a href="{escape(href, quote=True)}" target="_blank" rel="noopener noreferrer">{body}</a>'

    def shape_style(e):
        raw_bg = e.get('backgroundColor')
        fill = 'none' if raw_bg in (None, 'transparent', 'none') else escape(_safe_color(raw_bg, 'none'))
        stroke = escape(_safe_color(e.get('strokeColor'), TEXT))
        sw = _safe_num(e.get('strokeWidth'), 2.0)
        op = _safe_num(e.get('opacity'), 100.0)
        op_attr = f' opacity="{max(0.0, min(1.0, op / 100.0)):.2f}"' if op < 100.0 else ''
        return f'fill="{fill}" stroke="{stroke}" stroke-width="{sw:.2f}"{_dash_attr(e)}{op_attr}'

    def render_text_el(e):
        fs = _safe_num(e.get('fontSize'), 16.0)
        lh = _safe_num(e.get('lineHeight'), 1.25)
        x, y = _safe_num(e.get('x')), _safe_num(e.get('y'))
        w, h = _safe_num(e.get('width')), _safe_num(e.get('height'))
        col = escape(_safe_color(e.get('strokeColor'), TEXT))
        align = e.get('textAlign', 'left')
        if align == 'center':
            tx, anchor = x + w / 2, ' text-anchor="middle"'
        elif align == 'right':
            tx, anchor = x + w, ' text-anchor="end"'
        else:
            tx, anchor = x, ''
        parts = []
        cid = e.get('containerId')
        if cid and cid in by_id and by_id[cid].get('type') in ('arrow', 'line'):
            parts.append(
                f'<rect x="{x - 5:.1f}" y="{y - 2:.1f}" width="{w + 10:.1f}" height="{h + 4:.1f}" '
                f'rx="4" fill="{escape(bg_color)}" opacity="0.94"/>'
            )
        spans = ''.join(
            f'<tspan x="{tx:.2f}" dy="{fs * lh if i else fs * 0.92:.2f}">{escape(line) or " "}</tspan>'
            for i, line in enumerate(str(e.get('text', '')).split('\n'))
        )
        parts.append(
            f'<text y="{y:.2f}" font-family="{_svg_font_family(e.get("fontFamily"), has_embedded)}" '
            f'font-size="{fs:.2f}" fill="{col}" style="white-space:pre"{anchor} xml:space="preserve">{spans}</text>'
        )
        return wrap_link(e, _svg_wrap_transform(e, ''.join(parts)))

    # 找出绑定在线条上的文字，随对应线条紧后绘制
    edge_labels = {}
    deferred_ids = set()
    for e in live:
        if e.get('type') == 'text' and e.get('containerId') in by_id:
            if by_id[e['containerId']].get('type') in ('arrow', 'line'):
                edge_labels.setdefault(e['containerId'], []).append(e)
                deferred_ids.add(e['id'])

    for e in live:
        eid = e.get('id')
        if eid in deferred_ids:
            continue
        etype = e.get('type')
        x, y = _safe_num(e.get('x')), _safe_num(e.get('y'))
        w, h = _safe_num(e.get('width')), _safe_num(e.get('height'))

        if etype == 'rectangle':
            rx = min(min(w, h) * 0.25, 32.0) if e.get('roundness') else 0.0
            node = f'<rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx:.1f}" {shape_style(e)}/>'
            out.append(wrap_link(e, _svg_wrap_transform(e, node)))
        elif etype == 'ellipse':
            node = f'<ellipse cx="{x + w / 2:.2f}" cy="{y + h / 2:.2f}" rx="{w / 2:.2f}" ry="{h / 2:.2f}" {shape_style(e)}/>'
            out.append(wrap_link(e, _svg_wrap_transform(e, node)))
        elif etype == 'diamond':
            pts = f'{x + w / 2:.2f},{y:.2f} {x + w:.2f},{y + h / 2:.2f} {x + w / 2:.2f},{y + h:.2f} {x:.2f},{y + h / 2:.2f}'
            out.append(wrap_link(e, _svg_wrap_transform(e, f'<polygon points="{pts}" {shape_style(e)}/>')))
        elif etype in ('arrow', 'line'):
            abs_pts = [(x + _safe_num(px), y + _safe_num(py)) for px, py in e.get('points') or []]
            if len(abs_pts) < 2:
                continue
            pts = ' '.join(f'{px:.2f},{py:.2f}' for px, py in abs_pts)
            sw = _safe_num(e.get('strokeWidth'), 2.0)
            col = _safe_color(e.get('strokeColor'), TEXT)
            op = _safe_num(e.get('opacity'), 100.0)
            op_attr = f' opacity="{max(0.0, min(1.0, op / 100.0)):.2f}"' if op < 100.0 else ''
            closed = etype == 'line' and (e.get('polygon') or abs_pts[0] == abs_pts[-1])
            raw_bg = e.get('backgroundColor')
            fill = escape(_safe_color(raw_bg, 'none')) if (closed and raw_bg not in (None, 'transparent', 'none')) else 'none'
            part = (
                f'<polyline points="{pts}" fill="{fill}" stroke="{escape(col)}" stroke-width="{sw:.2f}" '
                f'stroke-linecap="round" stroke-linejoin="round"{_dash_attr(e)}{op_attr}/>'
            )
            if etype == 'arrow':
                if e.get('endArrowhead'):
                    part += _arrow_head_svg(
                        abs_pts[-2][0], abs_pts[-2][1], abs_pts[-1][0], abs_pts[-1][1], col, sw, e.get('endArrowhead')
                    )
                if e.get('startArrowhead'):
                    part += _arrow_head_svg(
                        abs_pts[1][0], abs_pts[1][1], abs_pts[0][0], abs_pts[0][1], col, sw, e.get('startArrowhead')
                    )
            out.append(_svg_wrap_transform(e, part))
            for lbl in edge_labels.get(eid, []):
                out.append(render_text_el(lbl))
        elif etype == 'text':
            out.append(render_text_el(e))
        elif etype == 'image':
            fobj = files.get(e.get('fileId') or '') or {}
            data_url = _safe_image_data_url(fobj.get('dataURL'))
            if data_url:
                node = f'<image x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" href="{escape(data_url, quote=True)}" preserveAspectRatio="xMidYMid meet"/>'
                out.append(wrap_link(e, _svg_wrap_transform(e, node)))
            else:
                out.append(
                    f'<g><rect x="{x:.2f}" y="{y:.2f}" width="{max(w, 60):.2f}" height="{max(h, 32):.2f}" '
                    f'rx="6" fill="#f8f9fa" stroke="#868e96" stroke-dasharray="6 4"/>'
                    f'<text x="{x + max(w, 60) / 2:.2f}" y="{y + max(h, 32) / 2 + 5:.2f}" font-size="13" '
                    f'fill="#868e96" text-anchor="middle">[image 缺失]</text></g>'
                )
        elif etype == 'frame':
            fname = escape(str(e.get('name') or 'Frame'))
            out.append(
                f'<g><rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="8" '
                f'fill="none" stroke="#adb5bd" stroke-width="1.5" stroke-dasharray="6 4"/>'
                f'<text x="{x + 6:.2f}" y="{y - 6:.2f}" font-size="13" fill="#868e96" '
                f'font-family="{_svg_font_family(2)}">{fname}</text></g>'
            )
        else:
            pw, ph = max(w, 96.0), max(h, 36.0)
            out.append(
                f'<g><rect x="{x:.2f}" y="{y:.2f}" width="{pw:.2f}" height="{ph:.2f}" '
                f'rx="6" fill="none" stroke="#e8590c" stroke-width="1.5" stroke-dasharray="6 4"/>'
                f'<rect x="{x + 4:.2f}" y="{y + 4:.2f}" width="{min(pw - 8, 136):.2f}" height="20" '
                f'rx="4" fill="#fff4e6" opacity="0.92"/>'
                f'<text x="{x + 10:.2f}" y="{y + 18:.2f}" font-size="12" '
                f'fill="#c2410c">[暂不支持: {escape(str(etype))}]</text></g>'
            )

    out.append('</svg>')
    return '\n'.join(out)


def export_svg(doc, out_path, padding=40, embed_fonts='none'):
    """导出紧边界消毒矢量 SVG（默认规整无字体，可传 embed_fonts='auto' 内联手写字体）。"""
    live = _live(doc)
    x0, y0, x1, y1 = _doc_bounds(live)
    pad = _safe_num(padding, 40.0)
    vx, vy = x0 - pad, y0 - pad
    vw, vh = max(100.0, (x1 - x0) + pad * 2), max(100.0, (y1 - y0) + pad * 2)
    font_css, _ = _build_embedded_font_css(doc, embed_fonts=embed_fonts)
    _atomic_write_text(out_path, _render_clean_svg(doc, vx, vy, vw, vh, font_css=font_css) + '\n')
    return out_path


def find_chrome():
    """查找本机可用的 Chrome / Chromium 二进制（用于无头截图预览与浏览器自测）。"""
    env_bin = os.environ.get('CHROME_BIN')
    if env_bin and os.path.isfile(env_bin) and os.access(env_bin, os.X_OK):
        return env_bin
    candidates = [
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '/Applications/Chromium.app/Contents/MacOS/Chromium',
        '/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge',
    ]
    for path in candidates:
        if os.path.isfile(path) and os.access(path, os.X_OK):
            return path
    for name in ('google-chrome', 'chromium', 'chromium-browser', 'chrome'):
        found = shutil.which(name)
        if found:
            return found
    return None


def _preview_via_chrome(doc, out_dir, name, max_px=3000, padding=40):
    chrome = find_chrome()
    if not chrome:
        return None
    live = _live(doc)
    x0, y0, x1, y1 = _doc_bounds(live)
    vw = max(120, int(math.ceil((x1 - x0) + padding * 2)))
    vh = max(120, int(math.ceil((y1 - y0) + padding * 2)))
    scale = min(1.0, max_px / max(vw, vh))
    # 适配 Chrome 158 新版 headless 窗口最小宽 500 与窗口外框约 87px 高度差，且 preview_mode 固定左上角 0,0 对齐防裁切
    target_w = max(120, int(math.ceil(vw * scale)))
    target_h = max(120, int(math.ceil(vh * scale)))
    win_w = max(500, target_w)
    win_h = target_h + 120

    os.makedirs(out_dir, exist_ok=True)
    html_path = os.path.join(out_dir, f'.{name}-preview.html')
    png_path = os.path.join(out_dir, f'{name}.png')
    render_html(doc, html_path, title=name, padding=padding, preview_mode=True, preview_scale=scale)
    cmd = [
        chrome,
        '--headless=new',
        '--disable-gpu',
        '--hide-scrollbars',
        '--virtual-time-budget=2000',
        f'--window-size={win_w},{win_h}',
        f'--screenshot={png_path}',
    ]
    if hasattr(os, 'geteuid') and os.geteuid() == 0:
        cmd.append('--no-sandbox')
    cmd.append(f'file://{os.path.abspath(html_path)}')
    try:
        res = subprocess.run(
            cmd,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=25,
            check=False,
        )
        if res.returncode == 0 and os.path.exists(png_path) and os.path.getsize(png_path) > 0:
            return png_path
    except (OSError, subprocess.TimeoutExpired):
        return None
    finally:
        if os.path.exists(html_path):
            os.remove(html_path)
    return None


def render_preview(doc, out_dir, name='preview', region=None, max_px=3000, engine='auto'):
    """渲染预览 PNG。默认优先用无头 Chrome 直接截取真实 Rough.js HTML（与最终交付一致）；
    指定 region 或无 Chrome 时自动回退到 macOS Quick Look / 静态 SVG。
    """
    if region is None and engine in ('auto', 'chrome'):
        chrome_png = _preview_via_chrome(doc, out_dir, name=name, max_px=max_px)
        if chrome_png:
            return chrome_png

    live = _live(doc)
    if region:
        vx, vy, size = region
    else:
        x0, y0, x1, y1 = _doc_bounds(live)
        size = max(x1 - x0, y1 - y0, 200.0) + 80
        vx, vy = x0 - 40, y0 - 40
    os.makedirs(out_dir, exist_ok=True)
    svg_path = os.path.join(out_dir, f'{name}.svg')
    _atomic_write_text(svg_path, _render_clean_svg(doc, vx, vy, size, size) + '\n')
    if engine == 'svg' or not shutil.which('qlmanage'):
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
        top_text = max(texts, key=lambda e: (_safe_num(e.get('fontSize')), -_safe_num(e.get('y'))))
        first_line = top_text['text'].strip().splitlines()[0].strip()
        if first_line:
            return first_line[:60]
    return os.path.splitext(os.path.basename(out_path))[0] or 'Excalidraw Canvas'


def _read_asset(name):
    path = os.path.join(_ASSETS_DIR, name)
    with open(path, encoding='utf-8') as f:
        return f.read()


def _read_asset_bytes(name):
    path = os.path.join(_ASSETS_DIR, name)
    with open(path, 'rb') as f:
        return f.read()


def find_pyftsubset():
    """查找本机 pyftsubset（用于按画布字符动态子集化中文字体）。"""
    found = shutil.which('pyftsubset')
    if found:
        return found
    local_bin = os.path.expanduser('~/.local/bin/pyftsubset')
    if os.path.isfile(local_bin) and os.access(local_bin, os.X_OK):
        return local_bin
    return None


def find_cjk_font():
    """查找本机小赖字体（Xiaolai）或开源中文手写字体（支持 EXCAL_CJK_FONT 覆盖，优先 Regular 字重）。"""
    env_font = os.environ.get('EXCAL_CJK_FONT')
    if env_font and os.path.isfile(env_font):
        return env_font
    search_patterns = [
        '~/Library/Fonts/Xiaolai*Regular*.ttf',
        '~/Library/Fonts/Xiaolai*.ttf',
        '~/Library/Fonts/Xiaolai*.otf',
        '/Library/Fonts/Xiaolai*Regular*.ttf',
        '/Library/Fonts/Xiaolai*.ttf',
        '/Library/Fonts/Xiaolai*.otf',
        '~/.local/share/fonts/**/Xiaolai*Regular*.ttf',
        '~/.local/share/fonts/**/Xiaolai*.ttf',
        '~/Library/Fonts/LXGWWenKai*Regular*.ttf',
        '/Library/Fonts/LXGWWenKai*Regular*.ttf',
        '~/Library/Fonts/LXGWWenKai*.ttf',
        '/Library/Fonts/LXGWWenKai*.ttf',
    ]
    for pat in search_patterns:
        matches = sorted(glob.glob(os.path.expanduser(pat), recursive=True))
        if matches:
            return matches[0]
    return None


def _collect_non_ascii_chars(doc):
    chars = set()
    for e in _live(doc):
        if e.get('type') == 'text':
            for ch in str(e.get('text') or ''):
                if ord(ch) > 0x7F:
                    chars.add(ch)
        elif e.get('type') == 'frame' and e.get('name'):
            for ch in str(e['name']):
                if ord(ch) > 0x7F:
                    chars.add(ch)
    return ''.join(sorted(chars))


def _subset_cjk_woff2(font_path, chars):
    """用 pyftsubset 只把当前画布用到的非 ASCII 字符裁成轻量 .woff2 字节流；失败时安全返回 None。"""
    pyftsubset = find_pyftsubset()
    if not pyftsubset or not font_path or not chars:
        return None
    try:
        with tempfile.TemporaryDirectory(prefix='excal-font-') as td:
            txt_path = os.path.join(td, 'chars.txt')
            out_path = os.path.join(td, 'subset.woff2')
            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(' ' + chars)
            res = subprocess.run(
                [
                    pyftsubset,
                    font_path,
                    f'--text-file={txt_path}',
                    '--flavor=woff2',
                    f'--output-file={out_path}',
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                timeout=20,
                check=False,
            )
            if res.returncode == 0 and os.path.isfile(out_path) and os.path.getsize(out_path) > 0:
                with open(out_path, 'rb') as f:
                    return f.read()
    except (OSError, subprocess.TimeoutExpired):
        return None
    return None


def _build_embedded_font_css(doc, embed_fonts='auto'):
    """返回 (css_str, status_msg)。
    - Excalifont（24 KB，SIL OFL-1.1，仓库内置）负责拉丁字母、数字与常用标点；
    - Xiaolai（按当前画布字符动态子集化，约 200 B/字）负责中文手写字形；
    auto 模式下缺少工具或子集化失败时平滑降级并给出清晰状态说明。
    """
    if embed_fonts == 'none':
        return '', 'disabled'
    rules = ['/* Embedded fonts: Excalifont (SIL OFL 1.1) & optional Xiaolai subset (SIL OFL 1.1) */']
    parts = []
    excali_path = os.path.join(_ASSETS_DIR, 'Excalifont-Regular.woff2')
    if os.path.isfile(excali_path):
        raw_ex = _read_asset_bytes('Excalifont-Regular.woff2')
        b64 = base64.b64encode(raw_ex).decode('ascii')
        rules.append(
            "@font-face{font-family:'Excalifont';font-style:normal;font-weight:400;font-display:block;"
            f"src:url(data:font/woff2;base64,{b64}) format('woff2');}}"
        )
        parts.append(f'Excalifont({len(raw_ex) // 1024}KB)')

    cjk_chars = _collect_non_ascii_chars(doc)
    if cjk_chars:
        cjk_font = find_cjk_font()
        subset_bytes = _subset_cjk_woff2(cjk_font, cjk_chars) if cjk_font else None
        if subset_bytes:
            cjk_b64 = base64.b64encode(subset_bytes).decode('ascii')
            rules.append(
                "@font-face{font-family:'Xiaolai';font-style:normal;font-weight:400;font-display:block;"
                f"src:url(data:font/woff2;base64,{cjk_b64}) format('woff2');}}"
            )
            parts.append(f'Xiaolai({len(cjk_chars)}字,{len(subset_bytes) // 1024}KB)')
        elif embed_fonts == 'always':
            raise RuntimeError(
                'embed_fonts=always 需要本机安装小赖字体（brew install --cask font-xiaolai）与 '
                'pyftsubset（uv tool install "fonttools[woff]"）'
            )
        else:
            reason = '未检测到小赖字体' if not cjk_font else 'pyftsubset 不可用或子集化失败'
            parts.append(f'中文未内联({reason}，将回退系统手写体)')
    return '\n'.join(rules), ' + '.join(parts) if parts else 'none'


def render_html(doc, out_path, title=None, padding=48, preview_mode=False, embed_fonts='auto', preview_scale=1.0, font_report=None):
    """将 .excalidraw 渲染为完全离线、零 React 的单文件交互 HTML（内置 Rough.js 手绘引擎与手写字体）。"""
    page_title = title or _infer_title(doc, out_path)
    pad = _safe_num(padding, 48.0)
    pscale = max(0.1, min(2.0, _safe_num(preview_scale, 1.0)))
    rough_js = _read_asset('rough.min.js')
    viewer_css = _read_asset('viewer.css')
    viewer_js = _read_asset('viewer.js')
    font_css, font_status = _build_embedded_font_css(doc, embed_fonts=embed_fonts)
    if isinstance(font_report, dict):
        font_report['status'] = font_status
    font_style_tag = f'\n<style id="embedded-fonts">\n{font_css}\n</style>' if font_css else ''

    # 全量转义 <、>、& 与 Unicode 行分隔符，彻底杜绝 <!-- + <script 双重转义截断
    safe_json = (
        json.dumps(doc, ensure_ascii=False)
        .replace('&', '\\u0026')
        .replace('<', '\\u003c')
        .replace('>', '\\u003e')
        .replace('\u2028', '\\u2028')
        .replace('\u2029', '\\u2029')
    )
    live = _live(doc)
    x0, y0, x1, y1 = _doc_bounds(live)
    fallback_svg = _render_clean_svg(
        doc,
        x0 - pad,
        y0 - pad,
        max(100.0, (x1 - x0) + pad * 2),
        max(100.0, (y1 - y0) + pad * 2),
    )
    filename_stem = os.path.splitext(os.path.basename(out_path))[0] or 'diagram'
    body_cls = ' class="is-preview"' if preview_mode else ''

    html = f"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(page_title)}</title>{font_style_tag}
<style>
{viewer_css}
</style>
</head>
<body{body_cls} data-filename="{escape(filename_stem, quote=True)}" data-padding="{pad:.0f}" data-preview-scale="{pscale:.4f}">
  <header class="toolbar" role="toolbar" aria-label="画布工具栏">
    <div class="toolbar-left">
      <span class="doc-title" title="{escape(page_title, quote=True)}">{escape(page_title)}</span>
      <span class="meta-badge" id="meta-count"></span>
      <span class="warn-badge" id="meta-warn" hidden></span>
    </div>
    <div class="toolbar-center">
      <button type="button" id="btn-zoom-out" title="缩小 (-)">−</button>
      <span class="zoom-readout" id="zoom-readout">100%</span>
      <button type="button" id="btn-zoom-in" title="放大 (+)">+</button>
      <button type="button" id="btn-fit" title="适配窗口 (0)">适配</button>
      <button type="button" id="btn-actual" title="100% 原始比例 (1)">100%</button>
    </div>
    <div class="toolbar-right">
      <button type="button" id="btn-style" class="is-active" title="切换风格：原样 / 草图手绘 / 规整矢量">原样</button>
      <button type="button" id="btn-grid" class="is-active" title="显示或隐藏点阵网格">网格</button>
      <button type="button" id="btn-export-svg" title="导出当前渲染的 SVG 文件">导出 SVG</button>
      <button type="button" id="btn-export-json" title="下载原始 .excalidraw 源文件">下载源码</button>
    </div>
  </header>
  <main class="stage show-grid" id="stage" tabindex="0" aria-label="Excalidraw 画布视口">
    <div class="canvas-layer" id="canvas-layer">
      <svg id="scene" xmlns="http://www.w3.org/2000/svg"></svg>
    </div>
    <div class="hint-pill" id="hint-pill">滚轮/拖拽平移 · 捏合/⌘滚轮缩放 · 双击适配</div>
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


def _emit_unsupported_warning(doc):
    unsup = unsupported_elements(doc)
    if unsup:
        detail = ', '.join(f'{k}×{v}' for k, v in sorted(unsup.items()))
        print(f'WARN: 包含暂不支持完整还原的元素类型（{detail}），已以占位框替代', file=sys.stderr)


def _main(argv=None):
    p = argparse.ArgumentParser(description='Excalidraw 画布校验、预览、矢量导出、离线 HTML 渲染与增量修改')
    sub = p.add_subparsers(dest='cmd', required=True)

    a = sub.add_parser('preview', help='渲染预览 PNG（优先无头 Chrome 截真实 HTML，回退 Quick Look / SVG）')
    a.add_argument('file')
    a.add_argument('--region', nargs=3, type=float, metavar=('X', 'Y', 'SIZE'))
    a.add_argument('--out', default=os.path.join(tempfile.gettempdir(), 'excalidraw-preview'))
    a.add_argument('--name', default='preview')
    a.add_argument('--engine', choices=('auto', 'chrome', 'qlmanage', 'svg'), default='auto')

    a = sub.add_parser('check', help='静态检查：绑定、越界、重叠、穿越与不支持元素')
    a.add_argument('file')
    a.add_argument('--strict', action='store_true', help='将告警（连线穿越、不支持元素）也视为失败')

    a = sub.add_parser('export-svg', help='导出紧边界消毒矢量 SVG（适合嵌入 Markdown / to-html）')
    a.add_argument('file')
    a.add_argument('-o', '--output', required=True, help='输出 .svg 路径')
    a.add_argument('--padding', type=float, default=40.0, help='画布外边距（px，默认 40）')
    a.add_argument(
        '--embed-fonts',
        choices=('none', 'auto', 'always'),
        default='none',
        help='SVG 字体策略：none（默认轻量系统字体）、auto、always',
    )

    a = sub.add_parser('render', help='渲染离线单文件交互 HTML（Rough.js 手绘，零 React）')
    a.add_argument('file')
    a.add_argument('-o', '--output', required=True, help='输出 .html 路径')
    a.add_argument('--title', help='页面标题（默认取画布最大标题文字）')
    a.add_argument('--padding', type=float, default=48.0, help='画布外边距（px，默认 48）')
    a.add_argument(
        '--embed-fonts',
        choices=('auto', 'always', 'none'),
        default='auto',
        help='内联手写字体策略：auto（默认：内联 Excalifont，有 pyftsubset+小赖字体时按图子集化内联）、always、none',
    )

    a = sub.add_parser('edits', help='列出相对上次交付快照（或指定基线）的新增/修改/删除元素')
    a.add_argument('file')
    a.add_argument('--baseline')

    a = sub.add_parser('patch', help='按原文精确替换文字（先备份再原子写并刷新交付快照）')
    a.add_argument('file')
    a.add_argument('changes', help='JSON 文件：[{"old": "...", "new": "...", "count": 1}]')

    sub.add_parser('backup', help='备份 .excalidraw 到临时目录').add_argument('file')

    args = p.parse_args(argv)

    if args.cmd == 'preview':
        doc = load(args.file)
        _emit_unsupported_warning(doc)
        out = render_preview(
            doc,
            args.out,
            args.name,
            tuple(args.region) if args.region else None,
            engine=args.engine,
        )
        used_engine = 'chrome' if out.endswith('.png') and not out.endswith('.svg.png') else ('qlmanage' if out.endswith('.svg.png') else 'svg')
        print(f'preview: engine={used_engine}', file=sys.stderr)
        print(out)
    elif args.cmd == 'check':
        rep = check_report(load(args.file))
        for msg in rep['errors']:
            print(f'ERROR: {msg}')
        for msg in rep['warnings']:
            print(f'WARN:  {msg}')
        if not rep['errors'] and not rep['warnings']:
            print('OK：绑定完整，未发现文字越界、重叠或穿越')
        if rep['errors'] or (args.strict and rep['warnings']):
            return 1
        return 0
    elif args.cmd == 'export-svg':
        doc = load(args.file)
        _emit_unsupported_warning(doc)
        print(export_svg(doc, args.output, padding=args.padding, embed_fonts=args.embed_fonts))
    elif args.cmd == 'render':
        doc = load(args.file)
        _emit_unsupported_warning(doc)
        frep = {}
        out = render_html(
            doc, args.output, title=args.title, padding=args.padding, embed_fonts=args.embed_fonts, font_report=frep
        )
        print(f'fonts: {frep.get("status", "unknown")}', file=sys.stderr)
        print(out)
    elif args.cmd == 'edits':
        doc = load(args.file)
        if args.baseline:
            base_doc = load(args.baseline)
            print(f'基线：指定文件 {args.baseline}')
        else:
            snap = load_snapshot(args.file)
            if snap and isinstance(snap.get('doc'), dict):
                base_doc = snap['doc']
                print('基线：上次交付快照')
            else:
                base_doc = None
                print('基线：无交付快照，回退 version > 1（用户在 Excalidraw 重新保存后会批量抬高版本，仅供参考）')
        rows = edits(doc, base_doc)
        for state, e in rows:
            snippet = (e.get('text') or '').replace('\n', '⏎')[:24]
            print(f'{state:8} {e["type"]:10} v{e.get("version", 1):<4} ({round(e["x"])}, {round(e["y"])}) {snippet}')
        print(f'共 {len(rows)} 项')
    elif args.cmd == 'patch':
        doc = load(args.file)
        with open(args.changes, encoding='utf-8') as f:
            n = patch_texts(doc, json.load(f))
        print('备份：', backup(args.file))
        dump(doc, args.file, record_snapshot=True)
        print(f'已修改 {n} 处文字')
    elif args.cmd == 'backup':
        print(backup(args.file))
    return 0


if __name__ == '__main__':
    sys.exit(_main())
