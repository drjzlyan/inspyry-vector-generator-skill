#!/usr/bin/env python3
"""Tidy an Inspyry SVG without generating it again. Standard library only, Python 3.8+.

    python3 polish.py in.svg out.svg --title "Samurai fox" --crop
    python3 polish.py in.svg out.svg --recolour "#d6155a=#0f766e"
    python3 polish.py in.svg --list-colours

Removes tiny shapes that float apart from the artwork and adds a title for screen readers.
"""

import argparse
import re
import sys
from collections import Counter
from html import escape
from pathlib import Path

PATH = re.compile(r"<path\b[^>]*?/>")
COMMAND = re.compile(r"([A-Za-z])([^A-Za-z]*)")
NUMBER = re.compile(r"-?(?:\d+\.?\d*|\.\d+)")
VIEWBOX = re.compile(r'viewBox="([^"]+)"')
HEX = re.compile(r"#[0-9a-fA-F]{6}")

# A stray is at most this share of the canvas wide and high, and at least GAP away from anything larger.
STRAY = 0.012
GAP = 0.02
MARGIN = 0.04


def attribute(tag, name):
    found = re.search(r'\s%s="([^"]*)"' % name, tag)
    return found.group(1) if found else ""


def path_box(d):
    """Box around every point of M, L, C and Z path data, or None for anything else."""
    x = y = start_x = start_y = 0.0
    xs, ys = [], []
    for command, args in COMMAND.findall(d):
        kind = command.upper()
        if kind == "Z":
            x, y = start_x, start_y
            continue
        if kind not in "MLC":
            return None
        values = [float(n) for n in NUMBER.findall(args)]
        step = 6 if kind == "C" else 2
        for i in range(0, len(values) - step + 1, step):
            base_x, base_y = (x, y) if command.islower() else (0.0, 0.0)
            for j in range(i, i + step, 2):
                x, y = base_x + values[j], base_y + values[j + 1]
                xs.append(x)
                ys.append(y)
            if kind == "M" and i == 0:
                start_x, start_y = x, y
    return (min(xs), min(ys), max(xs), max(ys)) if xs else None


def shape_box(tag):
    box = path_box(attribute(tag, "d"))
    move = re.fullmatch(r"translate\(([^,\s)]+)[,\s]*([^)]*)\)", attribute(tag, "transform"))
    if box is None or (attribute(tag, "transform") and not move):
        return None
    dx, dy = (float(move.group(1)), float(move.group(2) or 0)) if move else (0.0, 0.0)
    half = float(attribute(tag, "stroke-width") or 0) / 2
    return (box[0] + dx - half, box[1] + dy - half, box[2] + dx + half, box[3] + dy + half)


def strays(boxes, size):
    """Indexes of tiny shapes with nothing larger near them."""
    small = [i for i, b in enumerate(boxes) if max(b[2] - b[0], b[3] - b[1]) <= size * STRAY]
    large = [b for i, b in enumerate(boxes) if i not in set(small)]
    gap = size * GAP

    def alone(b):
        return not any(
            b[0] - gap < o[2] and b[2] + gap > o[0] and b[1] - gap < o[3] and b[3] + gap > o[1] for o in large
        )

    return {i for i in small if large and alone(boxes[i])}


def polish(svg, title=None, crop=False, recolour=None):
    """Returns the tidied SVG and a list of what changed."""
    changes = []
    tags = PATH.findall(svg)
    boxes = [shape_box(tag) for tag in tags]
    view = VIEWBOX.search(svg)
    # Positions inside a transformed group are not canvas positions, so leave the shapes alone.
    known = bool(tags) and view and "<g" not in svg and all(boxes)
    if known:
        left, top, width, height = (float(n) for n in view.group(1).replace(",", " ").split())
        drop = strays(boxes, max(width, height))
        if drop:
            order = iter(range(len(tags)))
            svg = PATH.sub(lambda m: "" if next(order) in drop else m.group(0), svg)
            changes.append("stray shapes removed: %d" % len(drop))
        if crop:
            kept = [b for i, b in enumerate(boxes) if i not in drop]
            x0, y0 = max(left, min(b[0] for b in kept)), max(top, min(b[1] for b in kept))
            x1, y1 = min(left + width, max(b[2] for b in kept)), min(top + height, max(b[3] for b in kept))
            pad = max(x1 - x0, y1 - y0) * MARGIN
            x0, y0, x1, y1 = x0 - pad, y0 - pad, x1 + pad, y1 + pad
            if (x1 - x0) * (y1 - y0) < width * height * 0.98:
                w, h = round(x1 - x0), round(y1 - y0)
                head_end = svg.index(">", svg.index("<svg"))
                head, rest = svg[:head_end], svg[head_end:]
                head = VIEWBOX.sub('viewBox="%d %d %d %d"' % (round(x0), round(y0), w, h), head)
                head = re.sub(r'(\swidth=")[^"]*', r"\g<1>%d" % w, head)
                head = re.sub(r'(\sheight=")[^"]*', r"\g<1>%d" % h, head)
                svg = head + rest
                changes.append("trimmed empty space")
    for old, new in (recolour or {}).items():
        svg, count = re.subn(r'(\s(?:fill|stroke)=")%s"' % re.escape(old), r'\g<1>%s"' % new, svg, flags=re.I)
        changes.append("%s changed to %s: %d" % (old, new, count))
    if title and "<title>" not in svg:
        end = svg.index(">", svg.index("<svg"))
        svg = svg[:end] + ' role="img"><title>%s</title>' % escape(title) + svg[end + 1 :]
        changes.append("added a title")
    return svg, changes


def colour_pair(text):
    old, _, new = text.partition("=")
    if not (HEX.fullmatch(old) and HEX.fullmatch(new)):
        raise argparse.ArgumentTypeError("use #rrggbb=#rrggbb")
    return old, new


def main(argv=None):
    parser = argparse.ArgumentParser(description="Tidy an Inspyry SVG without generating it again.")
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path, nargs="?")
    parser.add_argument("--title", help="short description for screen readers")
    parser.add_argument("--crop", action="store_true", help="trim empty space around the artwork")
    parser.add_argument("--recolour", "--recolor", type=colour_pair, action="append", default=[], metavar="OLD=NEW")
    parser.add_argument("--list-colours", action="store_true", help="print the fills, most used first, and exit")
    args = parser.parse_args(argv)
    svg = args.source.read_text(encoding="utf-8")
    if args.list_colours:
        for colour, count in Counter(c.lower() for c in re.findall(r'\sfill="(#[^"]+)"', svg)).most_common():
            print(colour, count)
        return 0
    if args.target is None:
        parser.error("give an output path")
    if args.target.resolve() == args.source.resolve():
        parser.error("write to a new file, so the original is kept")
    svg, changes = polish(svg, args.title, args.crop, dict(args.recolour))
    args.target.write_text(svg, encoding="utf-8")
    print("%s: %s" % (args.target, ", ".join(changes) or "nothing to fix"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
