"""Deterministic SVG overview; coordinates arrange authored facts, never infer edges."""
import html
import math
import re
import unicodedata

from study_text import plain_text


# Node box and grid pitch. The pitch leaves room for real edge labels between
# nodes; three columns plus label margins stay inside the reading column.
W, H, DX, DY = 224, 90, 350, 174
# The diagram is never scaled below its designed size. Node titles render at
# 16px and edge labels at 12px, so any shrink would push the labels under the
# 12px legibility floor; a diagram wider than its reading column scrolls
# instead. Keep in step with the width rule in ``assets/architecture.css``:
# the reading column is 1060px and the board's two 1px borders leave 1058px of
# content box, so a diagram wider than that scrolls at a desktop reading width.
COMFORTABLE_WIDTH = 1058
# Three columns of W-wide nodes at DX pitch fit the reading column; a fourth
# would not. Grouped layouts wrap into a new band past this many columns.
MAX_GROUP_COLUMNS = 3

_WORD_TOKEN = re.compile(r"\s+|[A-Za-z0-9]+|[/_.-]|.")


def _char_cols(char):
    return 2 if unicodedata.east_asian_width(char) in "WF" else 1


def _text_cols(text):
    return sum(_char_cols(c) for c in text)


def wrapped(text, limit):
    """Wrap text within ``limit`` half-width columns, preferring spaces and
    ``/._-`` boundaries so Latin identifiers are not split mid-word."""
    lines, line, width = [], "", 0
    for token in _WORD_TOKEN.findall(text):
        t_width = _text_cols(token)
        if token.isspace():
            if not line:
                continue
            if width + t_width > limit:
                lines.append(line.rstrip())
                line, width = "", 0
            else:
                line += token
                width += t_width
            continue
        if width + t_width <= limit:
            line += token
            width += t_width
            continue
        # Token overflows current line: break cleanly before it if it fits on a fresh line.
        if line and t_width <= limit:
            lines.append(line.rstrip())
            line, width = token, t_width
            continue
        # Single token wider than ``limit``: fall back to character wrapping.
        for char in token:
            size = _char_cols(char)
            if width + size > limit and line:
                lines.append(line.rstrip())
                line, width = "", 0
            line += char
            width += size
    if line.rstrip():
        lines.append(line.rstrip())
    return lines


def layout_columns(count):
    """Balance an ungrouped flow across at most three columns."""
    if count <= 3:
        return count
    return min(3, math.ceil(math.sqrt(count)))


def placements(overview):
    """Return the authored or default ``[column, row]`` for every node."""
    nodes = overview["nodes"]
    groups = overview.get("groups", [])
    group_index = {group["id"]: i for i, group in enumerate(groups)}
    positions = {}
    if groups:
        counts = {}
        for node in nodes:
            group = node.get("group", "")
            counts[group] = counts.get(group, 0) + 1
        order = [group["id"] for group in groups]
        order += [group for group in counts if group not in group_index]
        bands = [order[i:i + MAX_GROUP_COLUMNS] for i in range(0, len(order), MAX_GROUP_COLUMNS)]
        band_top, top = {}, 0
        for index, band in enumerate(bands):
            band_top[index] = top
            top += max((counts.get(group, 0) for group in band), default=0) + 1
        row_in_group = {}
        for node in nodes:
            group = node.get("group", "")
            col = order.index(group) % MAX_GROUP_COLUMNS
            row = band_top[order.index(group) // MAX_GROUP_COLUMNS] + row_in_group.get(group, 0)
            row_in_group[group] = row_in_group.get(group, 0) + 1
            positions[node["id"]] = node.get("position", [col, row])
        return positions
    columns = layout_columns(len(nodes))
    for index, node in enumerate(nodes):
        positions[node["id"]] = node.get("position", [index % columns, index // columns])
    return positions


def estimated_width(overview):
    """Width of the diagram at its own scale, for layout advisories."""
    nodes = overview.get("nodes", [])
    if not nodes:
        return 0
    positions = placements(overview)
    return max(48 + col * DX for col, row in positions.values()) + W + 48


def _text_width(text, font_size):
    # Conservative advance including Latin wide glyphs, CJK and fallback fonts.
    cols = _text_cols(text)
    return cols * font_size * 0.56


def _boxes_overlap(a, b, pad=2):
    return not (a[2] + pad <= b[0] or b[2] + pad <= a[0] or a[3] + pad <= b[1] or b[3] + pad <= a[1])


def _label_box(lx, ly, anchor, label_width, line_count):
    left = lx - (label_width / 2 if anchor == "middle" else 0) - 4
    top = ly - 15
    height = max(1, line_count) * 17 + 4
    return (left, top, left + label_width + 8, top + height)


def _compute_layout(overview, terms=None):
    """Compute edge geometry, avoided label placements, and remaining overlaps."""
    terms = terms or {}
    nodes = overview["nodes"]
    positions = placements(overview)
    w, h, dx, dy = W, H, DX, DY
    xy = {key: (48 + col * dx, 78 + row * dy) for key, (col, row) in positions.items()}
    node_boxes = [(x, y, x + w, y + h) for x, y in xy.values()]

    edge_pairs = {(edge["from"], edge["to"]) for edge in overview["edges"]}
    placed_labels = []
    edge_layouts = []
    residual_overlaps = 0

    for i, edge in enumerate(overview["edges"]):
        src, dst = edge["from"], edge["to"]
        ax, ay = xy[src]
        bx, by = xy[dst]
        bidirectional = src != dst and (dst, src) in edge_pairs
        dir_sign = 1 if src < dst else -1

        if ax == bx and ay != by:
            down = by > ay
            x_shift = (8 * dir_sign) if bidirectional else 0
            sx, sy = ax + w / 2 + x_shift, ay + (h if down else 0)
            tx, ty = bx + w / 2 + x_shift, by + (0 if down else h)
            if abs(by - ay) > dy:
                channel = ax + w + 30 + (12 if bidirectional and dir_sign > 0 else 0)
                path = f'M {ax+w} {ay+h/2} H {channel} V {by+h/2} H {bx+w}'
                lx, ly = channel + 10, min(ay, by) + h + 26 + (16 * dir_sign if bidirectional else 0)
                extra_box = (channel + 10, min(ay, by), channel + 10, max(ay, by) + h)
            else:
                path = f'M {sx} {sy} L {tx} {ty}'
                lx, ly = sx + 12, (sy + ty) / 2 + (14 * dir_sign if bidirectional else 0)
                extra_box = None
            anchor = "start"
        elif ax != bx:
            right = bx > ax
            y_shift = (8 * dir_sign) if bidirectional else 0
            sx, sy = ax + (w if right else 0), ay + h / 2 + y_shift
            tx, ty = bx + (0 if right else w), by + h / 2 + y_shift
            middle = (sx + tx) / 2 + (14 * dir_sign if bidirectional else 0)
            path = f'M {sx} {sy} H {middle} V {ty} H {tx}'
            lx = middle
            ly = (sy + ty) / 2 - 12 + (16 * dir_sign if bidirectional else 0)
            anchor = "middle"
            extra_box = None
        else:
            sx, sy = ax + w, ay + h / 3
            path = f'M {sx} {sy} h 28 v 38 h -28'
            lx, ly, anchor = sx + 30, sy + 10, "start"
            extra_box = (sx, sy, sx + 38, sy + 48)

        words = wrapped(plain_text(edge.get("diagram_label", edge["label"]), terms), 18)
        label_width = max((_text_width(word, 12) for word in words), default=0)

        # Avoid overlaps with previously placed edge labels and node boxes.
        candidates = [(0, 0)]
        for step in (22, 42, 62, 84, 108, 132):
            candidates.append((0, step))
            candidates.append((0, -step))
        for dx_off in (36, -36, 72, -72):
            candidates.append((dx_off, 0))
            candidates.append((dx_off, 24))
            candidates.append((dx_off, -24))

        best_pos = (lx, ly)
        best_box = _label_box(lx, ly, anchor, label_width, len(words))
        best_score = None
        for ox, oy in candidates:
            cx, cy = lx + ox, ly + oy
            box = _label_box(cx, cy, anchor, label_width, len(words))
            label_hits = sum(1 for prev in placed_labels if _boxes_overlap(box, prev))
            node_hits = sum(1 for nbox in node_boxes if _boxes_overlap(box, nbox))
            score = (label_hits * 10 + node_hits * 3, abs(oy) + abs(ox))
            if best_score is None or score < best_score:
                best_score = score
                best_pos = (cx, cy)
                best_box = box
            if label_hits == 0 and node_hits == 0:
                break

        if any(_boxes_overlap(best_box, prev) for prev in placed_labels):
            residual_overlaps += 1
        placed_labels.append(best_box)
        edge_layouts.append(dict(
            index=i, edge=edge, path=path, lx=best_pos[0], ly=best_pos[1],
            anchor=anchor, words=words, label_width=label_width, extra_box=extra_box,
        ))

    return xy, edge_layouts, residual_overlaps


def layout_advisories(overview, terms=None):
    """Return ``(estimated_width, residual_label_overlaps)`` for ``--check``."""
    nodes = overview.get("nodes", [])
    if not nodes:
        return 0, 0
    _, _, overlaps = _compute_layout(overview, terms)
    return estimated_width(overview), overlaps


def render_architecture(overview, zh, terms=None):
    terms = terms or {}
    e = lambda value: html.escape(str(value), quote=True)
    nodes = overview["nodes"]
    if not nodes:
        return ""
    groups = overview.get("groups", [])
    w, h = W, H
    xy, edge_layouts, _ = _compute_layout(overview, terms)
    width = max(x for x, y in xy.values()) + w + 48
    height = max(y for x, y in xy.values()) + h + 48
    bounds = [(0, 0, width, height)]

    def include(x, y, box_width=0, box_height=0):
        bounds.append((x, y, x + box_width, y + box_height))

    parts = [f'<svg class="architecture" viewBox="0 0 {width} {height}" style="--diagram-width:{width}px" xmlns="http://www.w3.org/2000/svg" aria-labelledby="architecture-title architecture-desc">',
             f'<title id="architecture-title">{("系统全景与流向" if zh else "System architecture and flow")}</title>',
             f'<desc id="architecture-desc">{("箭头表示标注的协作关系；完整关系和证据也可在下方文字列表阅读。" if zh else "Arrows show authored relationships, also available in the text list below.")}</desc>',
             '<defs><marker id="architecture-arrow" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M 0 0 L 10 5 L 0 10 z" fill="context-stroke"/></marker></defs>']
    for group in groups:
        members = [xy[n["id"]] for n in nodes if n.get("group") == group["id"]]
        if not members:
            continue
        left, top = min(p[0] for p in members) - 20, min(p[1] for p in members) - 46
        right, bottom = max(p[0] for p in members) + w + 20, max(p[1] for p in members) + h + 20
        include(left + 16, top + 9, len(group["title"]) * 13 * 1.05, 22)
        parts.append(f'<g class="architecture-boundary"><title>{e(group["title"] + ": " + plain_text(group.get("summary", ""), terms))}</title><rect x="{left}" y="{top}" width="{right-left}" height="{bottom-top}" rx="14"/><text x="{left+16}" y="{top+25}">{e(group["title"])}</text></g>')
    labels = []
    for item in edge_layouts:
        i = item["index"]
        edge = item["edge"]
        path = item["path"]
        lx, ly = item["lx"], item["ly"]
        anchor = item["anchor"]
        words = item["words"]
        if item["extra_box"] is not None:
            eb = item["extra_box"]
            include(eb[0], eb[1], eb[2] - eb[0], eb[3] - eb[1])
        role = edge.get("role", "primary")
        attrs = f'data-edge-index="{i}" data-edge-from="{e(edge["from"])}" data-edge-to="{e(edge["to"])}"'
        parts.append(f'<a class="architecture-edge {role}" {attrs} href="#relationship/{i}" aria-label="{e(plain_text(edge["label"], terms))}"><path class="edge-hit" d="{path}"/><path class="edge-stroke" d="{path}" marker-end="url(#architecture-arrow)"/></a>')
        conservative_w = max((len(word) * 12 * 1.05 for word in words), default=0)
        include(lx - (conservative_w / 2 if anchor == "middle" else 0) - 6, ly - 17, conservative_w + 12, max(1, len(words)) * 17 + 6)
        include(lx - 28, ly - 36, 28, 28)
        text = "".join(f'<tspan x="{lx}" dy="{0 if j == 0 else 17}">{e(line)}</tspan>' for j, line in enumerate(words))
        labels.append(f'<a class="architecture-edge-label {role}" {attrs} href="#relationship/{i}"><text x="{lx}" y="{ly}" text-anchor="{anchor}">{text}</text><g class="path-order" transform="translate({lx-14},{ly-22})"><circle r="11"/><text text-anchor="middle" dy="4"></text></g></a>')
    parts.extend(labels)
    for node in nodes:
        x, y = xy[node["id"]]
        title = wrapped(node["title"], 26)
        caption = wrapped(node["caption"] if "caption" in node else plain_text(node["summary"], terms), 28)
        title_text = "".join(f'<tspan x="{x+16}" dy="{0 if i == 0 else 20}">{e(line)}</tspan>' for i, line in enumerate(title[:2]))
        caption_y = y + (68 if len(title) > 1 else 53)
        caption_text = "".join(f'<tspan x="{x+16}" dy="{0 if i == 0 else 17}">{e(line + ("…" if i == 1 and len(caption)>2 else ""))}</tspan>' for i, line in enumerate(caption[:2]))
        parts.append(f'<a class="map-node" data-node="{e(node["id"])}" href="#node/{e(node["id"])}" aria-label="{e(node["title"])}"><title>{e(node["title"] + ": " + plain_text(node["summary"], terms))}</title><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/><text class="architecture-node-title" x="{x+16}" y="{y+27}">{title_text}</text><text class="architecture-node-caption" x="{x+16}" y="{caption_y}">{caption_text}</text></a>')
    left = math.floor(min(box[0] for box in bounds) - 12)
    top = math.floor(min(box[1] for box in bounds) - 12)
    right = math.ceil(max(box[2] for box in bounds) + 12)
    bottom = math.ceil(max(box[3] for box in bounds) + 12)
    parts[0] = (f'<svg class="architecture" viewBox="{left} {top} {right-left} {bottom-top}" '
                f'style="--diagram-width:{right-left}px" xmlns="http://www.w3.org/2000/svg" '
                'aria-labelledby="architecture-title architecture-desc">')
    parts.append('</svg>')
    return "".join(parts)
