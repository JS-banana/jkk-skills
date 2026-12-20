#!/usr/bin/env python3
"""Inspect a short interval of a local UI recording in presentation order."""

import argparse
import math
from pathlib import Path
import shutil
import subprocess


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("clip", type=Path, help="local video")
    parser.add_argument("output", type=Path, help="new directory for PNGs and contact sheets")
    parser.add_argument("--start", type=float, required=True, help="seconds from the start of the clip")
    parser.add_argument("--duration", type=float, default=0.4, help="seconds to inspect (default 0.4)")
    parser.add_argument("--crop", metavar="W:H:X:Y", help="pixel rectangle from the top left")
    args = parser.parse_args()
    if not args.clip.is_file():
        parser.error("choose a local recording")
    if not math.isfinite(args.start) or args.start < 0:
        parser.error("--start must be finite and nonnegative")
    if not math.isfinite(args.duration) or args.duration <= 0:
        parser.error("--duration must be finite and positive")
    path = shutil.which("ffmpeg")
    if not path:
        parser.error("ffmpeg is unavailable. Step through the original recording in a video player.")

    # After the input seek, timestamps are relative to the requested start.
    filters = [f"trim=end={args.duration:.9f}", "format=rgb24"]
    if args.crop:
        values = args.crop.split(":")
        if len(values) != 4 or not all(v.isascii() and v.isdecimal() for v in values):
            parser.error("--crop needs four nonnegative integers W:H:X:Y")
        if int(values[0]) == 0 or int(values[1]) == 0:
            parser.error("crop width and height must be positive")
        filters.append("crop=" + args.crop)
    # Split before scaling so every detail frame retains its original pixels.
    graph = "[0:v:0]" + ",".join(filters) + ",split[detail][overview];" + (
        "[overview]scale=w='min(400,iw)':h=-1,tile=3x3:padding=3:color=gray[sheet]"
    )
    try:
        args.output.mkdir()
    except OSError as error:
        parser.error(f"choose a new directory under an existing parent ({error})")
    result = subprocess.run([
        path, "-nostdin", "-v", "error", "-xerror", "-n",
        "-protocol_whitelist", "file", "-ss", f"{args.start:.9f}", "-i", str(args.clip.resolve()),
        "-filter_complex", graph,
        "-map", "[detail]", "-fps_mode", "passthrough", "frame-%04d.png",
        "-map", "[sheet]", "-fps_mode", "passthrough", "sheet-%03d.png",
    ], cwd=args.output)
    if result.returncode:
        parser.exit(1, f"FFmpeg failed. Discard incomplete output in {args.output}.\n")
    frames = len(list(args.output.glob("frame-*.png")))
    sheets = len(list(args.output.glob("sheet-*.png")))
    if not frames or not sheets:
        parser.exit(1, f"No complete result in {args.output}. Check the interval and recording.\n")
    print(f"{frames} frames, {sheets} sheets in {args.output} (9 frames per sheet, left to right)")


if __name__ == "__main__":
    main()
