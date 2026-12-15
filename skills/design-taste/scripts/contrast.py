#!/usr/bin/env python3
"""WCAG 2.x contrast ratio for color pairs.

Usage:
  contrast.py [--ui] [--base COLOR] FG BG [FG BG ...]
  contrast.py --selftest

Threshold: text 4.5:1 by default (SC 1.4.3); --ui uses 3:1 (large text,
SC 1.4.11 component boundaries and state indicators).
Colors: #rgb, #rgba, #rrggbb, #rrggbbaa, rgb(...) or rgba(...), comma or
space syntax, alpha as 0-1 or a percentage. A translucent FG is composited
over BG. A translucent BG (a hover or selection fill) needs --base, the
opaque color it sits on. Ratios are truncated, never rounded up.
Exit status: 0 all pass, 1 any pair below threshold, 2 usage error.
"""

import contextlib
import io
import math
import re
import sys


def parse(value):
    text = value.strip().lower()
    match = re.fullmatch(r"rgba?\((.*)\)", text)
    if match:
        parts = [p for p in re.split(r"[\s,/]+", match.group(1).strip()) if p]
        if len(parts) not in (3, 4):
            raise ValueError(f"not a color: {value}")

        def number(p, scale):
            return float(p[:-1]) / 100 if p.endswith("%") else float(p) / scale

        try:
            rgb = [number(p, 255) for p in parts[:3]]
            alpha = number(parts[3], 1) if len(parts) == 4 else 1.0
        except ValueError:
            raise ValueError(f"not a color: {value}") from None
    else:
        h = text.lstrip("#")
        if len(h) in (3, 4):
            h = "".join(c * 2 for c in h)
        if len(h) not in (6, 8) or any(c not in "0123456789abcdef" for c in h):
            raise ValueError(f"not a color: {value}")
        rgb = [int(h[i : i + 2], 16) / 255 for i in (0, 2, 4)]
        alpha = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
    if not all(0 <= c <= 1 for c in rgb + [alpha]):
        raise ValueError(f"channel out of range: {value}")
    return rgb, alpha


def over(top, bottom_rgb):
    rgb, alpha = top
    return [alpha * t + (1 - alpha) * b for t, b in zip(rgb, bottom_rgb)]


def luminance(rgb):
    def channel(c):
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (channel(c) for c in rgb)
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def ratio(fg, bg, base=None):
    bg_rgb, bg_alpha = parse(bg)
    if bg_alpha < 1:
        if base is None:
            raise ValueError(f"background {bg} is translucent; pass --base")
        base_rgb, base_alpha = parse(base)
        if base_alpha < 1:
            raise ValueError(f"--base {base} must be opaque")
        bg_rgb = over((bg_rgb, bg_alpha), base_rgb)
    fg_rgb = over(parse(fg), bg_rgb)
    a, b = sorted((luminance(fg_rgb), luminance(bg_rgb)), reverse=True)
    return (a + 0.05) / (b + 0.05)


def verdict(r):
    if r >= 7:
        return "AAA text"
    if r >= 4.5:
        return "AA text"
    if r >= 3:
        return "large text / UI only"
    return "fails all"


def selftest():
    assert abs(ratio("#000", "#fff") - 21) < 1e-9
    assert abs(ratio("#fff", "#fff") - 1) < 1e-9
    assert abs(ratio("#777", "#fff") - 4.478) < 0.01
    assert abs(ratio("#ffffff80", "#000") - ratio("#808080", "#000")) < 0.02
    assert ratio("rgba(255, 255, 255, .5)", "#000") == ratio("rgb(50% 50% 50%)", "#000")
    assert ratio("rgb(0 0 0 / 50%)", "#fff") == ratio("rgba(0,0,0,.5)", "#fff")
    assert ratio("#6e6e73", "#2357d91f", base="#fff") < ratio("#6e6e73", "#fff")
    for bad in (("#000", "#fff8"), ("#000", "#fff8", "#0008"), ("nope", "#fff")):
        try:
            ratio(*bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted {bad}")
    with contextlib.redirect_stdout(io.StringIO()):
        assert main(["#777", "#fff"]) == 1 and main(["--ui", "#777", "#fff"]) == 0
    print("selftest ok")
    return 0


def main(args):
    if args == ["--selftest"]:
        return selftest()
    threshold, base, pairs = 4.5, None, []
    rest = list(args)
    while rest:
        arg = rest.pop(0)
        if arg == "--ui":
            threshold = 3.0
        elif arg == "--base" and rest:
            base = rest.pop(0)
        else:
            pairs.append(arg)
    if not pairs or len(pairs) % 2:
        print(__doc__.strip(), file=sys.stderr)
        return 2
    failed = False
    for fg, bg in zip(pairs[::2], pairs[1::2]):
        r = ratio(fg, bg, base)
        ok = r >= threshold
        failed |= not ok
        shown = math.floor(r * 100) / 100
        mark = "pass" if ok else f"FAIL < {threshold:g}"
        print(f"{fg} on {bg}: {shown:.2f}:1  {verdict(r)}  [{mark}]")
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main(sys.argv[1:]))
    except ValueError as error:
        print(error, file=sys.stderr)
        sys.exit(2)
