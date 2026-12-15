"""Highlighter strokes and pen notes over the pages of an external PDF ({highlight}, {pen}, SPEC §2.2d).

A note written with a pen is one directive too: {pen: PAGE COLOR SIZE x,y "text"}, COLOR black, blue or red, SIZE
the text's size and x,y where it starts (the middle of its first line), in thousandths of the page's width; in the text
\" is a quote and \n a new line. It is drawn in the handwritten font.


A line written by hand with a pen (a nib, a stylus or the mouse) is {ink: PAGE COLOR SIZE x,y x,y …}, as a highlighter
stroke but in a pen's ink (PEN_COLORS) and opaque: SIZE is the nib's width (INK_SIZES), the line is drawn smooth with
round ends (ink_lines).

A stroke is written in the song as one directive:

    {highlight: PAGE COLOR SIZE x,y x,y …}

PAGE is the PDF's page (1 = the first), COLOR one of COLORS (or #rrggbb), SIZE and the points in thousandths of the
PDF page's width, x from its left edge and y from its top edge: the stroke stays on the same words whatever the size
the page is drawn at. The layout turns the line of points into a band with uneven edges and slanted ends, like a
chisel-tipped highlighter's (band), filled translucent over the page ("mark" operation, display.py).
Standard library only.
"""
from __future__ import annotations

import math
import random
import re
import zlib
from dataclasses import dataclass, field

# the classic highlighter inks (name → rgb), in the order the app offers them
COLORS: dict[str, tuple[float, float, float]] = {
    "yellow": (1.0, 0.92, 0.0),
    "green": (0.42, 0.9, 0.2),
    "blue": (0.32, 0.66, 1.0),
    "cyan": (0.0, 0.88, 0.94),
    "orange": (1.0, 0.6, 0.1),
    "pink": (1.0, 0.36, 0.66),
    "purple": (0.68, 0.48, 1.0),
}
# stroke widths offered by the app, thousandths of the page's width (20 ≈ a line of 11 pt text on A4)
SIZES: dict[str, int] = {"s": 12, "m": 20, "l": 30, "xl": 45}
ALPHA = 0.42                      # the ink's opacity, multiplied with the page under it: the text stays readable
SIZE_RANGE = (2, 200)
MAX_POINTS = 400                  # a longer stroke is thinned (simplify)

# the pen's inks (name → rgb); its text's size in a {pen} line is in thousandths of the page's width (24 ≈ 14 pt on A4)
PEN_COLORS: dict[str, tuple[float, float, float]] = {
    "blue": (0.1, 0.24, 0.7),
    "black": (0.1, 0.1, 0.12),
    "red": (0.8, 0.1, 0.12),
    "grey": (0.42, 0.42, 0.45),   # like a pencil
}
PAGE_PT = 595                     # an A4 page's width in points: the app shows a pen note's size in points of it
PEN_PT = 11                       # the pen's size by default, points (18 thousandths)
PEN_PT_RANGE = (8, 30)            # the sizes the app's − + goes through


def pen_size_of(pt: int) -> int:
    """A pen size in points (on an A4 page) as thousandths of the page's width, as {pen} writes it."""
    return round(pt * 1000 / PAGE_PT)


def pen_pt(size: float) -> int:
    """A {pen} size (thousandths of the page's width) in points on an A4 page, as the app shows it."""
    return round(size * PAGE_PT / 1000)


# the nib's widths offered by the app for writing by hand ({ink}), thousandths of the page's width (3 ≈ 1.8 pt on A4)
INK_SIZES: dict[str, int] = {"s": 2, "m": 3, "l": 5}
INK_RANGE = (1, 60)
# the white marker's widths offered by the app ({whiteout}), thousandths of the page's width, by the eraser's size
WHITEOUT_SIZES: dict[str, int] = {"s": 8, "m": 16, "l": 30}
PEN_FONT = "HandScript"           # handwritten (fonts.FONT_FILES)
PEN_LINE = 1.3                    # a note's lines, apart by its size times this

_NUM = re.compile(r"-?\d+(?:\.\d+)?")


@dataclass
class Mark:
    page: int                                   # 1 = the PDF's first page
    color: str                                  # a name of COLORS or #rrggbb
    size: int                                   # thousandths of the page's width
    points: list[tuple[int, int]] = field(default_factory=list)

    @property
    def rgb(self) -> tuple[float, float, float]:
        return color_rgb(self.color) or COLORS["yellow"]


def color_rgb(color: str) -> tuple[float, float, float] | None:
    if color in COLORS:
        return COLORS[color]
    m = re.fullmatch(r"#([0-9a-fA-F]{6})", color)
    if m:
        v = m.group(1)
        return tuple(int(v[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return None


@dataclass
class Ink(Mark):
    """A line written by hand with a pen ({ink}): a pen's ink, opaque."""

    @property
    def rgb(self) -> tuple[float, float, float]:
        return PEN_COLORS.get(self.color) or color_rgb(self.color) or PEN_COLORS["blue"]


@dataclass
class Whiteout(Mark):
    """A stroke of the white marker ({whiteout}): it covers the PDF's page under it, opaque white."""

    @property
    def rgb(self) -> tuple[float, float, float]:
        return (1.0, 1.0, 1.0)


def parse_whiteout(value: str) -> Whiteout | str:
    """A {whiteout} directive's value (page size x,y x,y …) as a Whiteout, or what is wrong with it."""
    parts = value.split(None, 2)
    if len(parts) < 3:
        return "expected {whiteout: page size x,y x,y …}"
    m = parse(f"{parts[0]} #ffffff {parts[1]} {parts[2]}", ink=True)
    return m if isinstance(m, str) else Whiteout(m.page, "white", m.size, m.points)


def parse(value: str, ink: bool = False) -> Mark | str:
    """A {highlight} directive's value as a Mark ({ink}'s as an Ink if `ink`), or what is wrong with it."""
    name, inks, sizes = ("ink", PEN_COLORS, INK_RANGE) if ink else ("highlight", COLORS, SIZE_RANGE)
    parts = value.split()
    if len(parts) < 4:
        return f"expected {{{name}: page color size x,y x,y …}}"
    page, color, size, *pts = parts
    if not page.isdigit() or int(page) < 1:
        return f"page '{page}': expected 1, 2…"
    color = color.lower()
    if color not in inks and not re.fullmatch(r"#[0-9a-f]{6}", color):
        return f"color '{color}': expected {', '.join(inks)} or #rrggbb"
    if not size.isdigit() or not sizes[0] <= int(size) <= sizes[1]:
        return f"size '{size}': expected {sizes[0]}–{sizes[1]}"
    points = []
    for p in pts:
        xy = p.split(",")
        if len(xy) != 2 or not all(_NUM.fullmatch(v) for v in xy):
            return f"point '{p}': expected x,y"
        points.append((round(float(xy[0])), round(float(xy[1]))))
    return (Ink if ink else Mark)(int(page), color, int(size), points)


@dataclass
class PenNote:
    page: int                                   # 1 = the PDF's first page
    color: str                                  # a name of PEN_COLORS or #rrggbb
    size: int                                   # thousandths of the page's width
    x: int
    y: int
    text: str

    @property
    def rgb(self) -> tuple[float, float, float]:
        return PEN_COLORS.get(self.color) or color_rgb(self.color) or PEN_COLORS["blue"]


def parse_pen(value: str) -> PenNote | str:
    """A {pen} directive's value as a PenNote, or what is wrong with it."""
    m = re.fullmatch(r'\s*(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s+"((?:[^"\\]|\\.)*)"\s*', value)
    if not m:
        return 'expected {pen: page color size x,y "text"}'
    page, color, size, point, text = m.groups()
    if not page.isdigit() or int(page) < 1:
        return f"page '{page}': expected 1, 2…"
    color = color.lower()
    if color not in PEN_COLORS and not re.fullmatch(r"#[0-9a-f]{6}", color):
        return f"color '{color}': expected {', '.join(PEN_COLORS)} or #rrggbb"
    if not size.isdigit() or not SIZE_RANGE[0] <= int(size) <= SIZE_RANGE[1]:
        return f"size '{size}': expected {SIZE_RANGE[0]}–{SIZE_RANGE[1]}"
    xy = point.split(",")
    if len(xy) != 2 or not all(_NUM.fullmatch(v) for v in xy):
        return f"point '{point}': expected x,y"
    text = re.sub(r"\\(.)", lambda g: "\n" if g.group(1) == "n" else g.group(1), text)
    return PenNote(int(page), color, int(size), round(float(xy[0])), round(float(xy[1])), text)


def pen_directive(n: PenNote) -> str:
    """The line that writes the note in the song."""
    text = n.text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    return f'{{pen: {n.page} {n.color} {n.size} {n.x},{n.y} "{text}"}}'


def directive(m: Mark) -> str:
    """The line that writes the stroke in the song."""
    if isinstance(m, Whiteout):
        return f"{{whiteout: {m.page} {m.size} " + " ".join(f"{x},{y}" for x, y in m.points) + "}"
    name = "ink" if isinstance(m, Ink) else "highlight"
    return f"{{{name}: {m.page} {m.color} {m.size} " + " ".join(f"{x},{y}" for x, y in m.points) + "}"


def ink_points(points: list[tuple[float, float]]) -> list[tuple[int, int]]:
    """A line written by hand as written: whole thousandths, what the hand adds by the pixel thinned (a pen's line is
    fine: kept closer than a highlighter's)."""
    out = simplify(points, 0.6)
    pts = [(round(x), round(y)) for x, y in out]
    return [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]] or pts[:1]


def ink_lines(points: list[tuple[float, float]], width: float) -> list[tuple[float, float, float, float]]:
    """A line written by hand as short straight pieces (x1, y1, x2, y2) along a smooth curve through its points
    (Catmull–Rom): drawn with round ends they join without corners. One point is a dot."""
    if len(points) == 1:
        (x, y), = points
        return [(x, y, x, y)]
    pts = [points[0]] + list(points) + [points[-1]]
    out = []
    for p0, p1, p2, p3 in zip(pts, pts[1:], pts[2:], pts[3:]):
        n = max(1, min(12, round(math.hypot(p2[0] - p1[0], p2[1] - p1[1]) / max(width, 1e-3))))
        prev = p1
        for i in range(1, n + 1):
            t = i / n
            t2, t3 = t * t, t * t * t
            q = tuple(0.5 * (2 * p1[k] + (-p0[k] + p2[k]) * t + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                             + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3) for k in (0, 1))
            out.append((prev[0], prev[1], q[0], q[1]))
            prev = q
    return out


def simplify(points: list[tuple[float, float]], tolerance: float) -> list[tuple[float, float]]:
    """Fewer points along the same line (Ramer–Douglas–Peucker): what a hand drawing adds by the pixel goes."""
    if len(points) < 3:
        return list(points)
    keep = [False] * len(points)
    keep[0] = keep[-1] = True
    stack = [(0, len(points) - 1)]
    while stack:
        a, b = stack.pop()
        (ax, ay), (bx, by) = points[a], points[b]
        dx, dy = bx - ax, by - ay
        norm = math.hypot(dx, dy) or 1e-9
        far, at = -1.0, -1
        for i in range(a + 1, b):
            px, py = points[i]
            d = abs(dy * (px - ax) - dx * (py - ay)) / norm if (dx or dy) else math.hypot(px - ax, py - ay)
            if d > far:
                far, at = d, i
        if far > tolerance:
            keep[at] = True
            stack += [(a, at), (at, b)]
    return [p for p, k in zip(points, keep) if k]


def stroke_points(points: list[tuple[float, float]], size: int) -> list[tuple[int, int]]:
    """A stroke's points as written: thinned to what can be seen at its width, in whole thousandths."""
    out = simplify(points, max(1.0, size * 0.12))
    while len(out) > MAX_POINTS:
        out = simplify(out, max(1.0, size * 0.12) * 2)
    pts = [(round(x), round(y)) for x, y in out]
    return [p for i, p in enumerate(pts) if i == 0 or p != pts[i - 1]]


NIB_ANGLE = math.radians(18)      # the chisel tip's tilt from upright: a sideways stroke is as tall as the tip


def band(points: list[tuple[float, float]], width: float, seed: int | None = None, up: bool = True) -> list[tuple]:
    """The outline of a highlighter stroke along `points` (page coordinates, y up if `up`) as path segments
    (display.py): the chisel tip swept along the line, with slightly uneven edges and rounded corners at its ends.
    The same points give the same outline (preview, PDF, every device)."""
    if not points:
        return []
    if len(points) == 1:
        points = [points[0], (points[0][0] + width * 0.3, points[0][1])]
    rnd = random.Random(seed if seed is not None else zlib.crc32(repr(points[:6]).encode()))
    s = 1 if up else -1
    nx, ny = math.sin(NIB_ANGLE) * width / 2, s * math.cos(NIB_ANGLE) * width / 2
    wave = width * 0.07

    def jit():
        return rnd.uniform(-wave, wave)
    top = [(x + nx + jit() * 0.3, y + ny + jit()) for x, y in points]
    bottom = [(x - nx + jit() * 0.3, y - ny + jit()) for x, y in points]
    segs: list[tuple] = [("M", *bottom[0])]

    def along(pts):
        for (ax, ay), (bx, by) in zip(pts, pts[1:]):
            mx, my = (ax + bx) / 2, (ay + by) / 2
            segs.append(("C", (ax + mx) / 2, (ay + my) / 2, (mx + bx) / 2, (my + by) / 2, bx, by))

    def end(a, b, out):
        (ax, ay), (bx, by) = a, b                     # a rounded end, bulging away from the stroke
        bulge = width * rnd.uniform(0.08, 0.18)
        segs.append(("C", ax + out[0] * bulge, ay + out[1] * bulge, bx + out[0] * bulge, by + out[1] * bulge, bx, by))
    head = _direction(points, 0)
    tail = _direction(points, -1)
    end(bottom[0], top[0], (-head[0], -head[1]))
    along(top)
    end(top[-1], bottom[-1], tail)
    along(bottom[::-1])
    segs.append(("Z",))
    return segs


def resample(points: list[tuple[float, float]], step: float) -> list[tuple[float, float]]:
    """Points every `step` along the line (its corners kept): edges that wave a little, also on a straight stroke."""
    out = [points[0]]
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        n = max(1, round(math.hypot(bx - ax, by - ay) / step))
        out += [(ax + (bx - ax) * i / n, ay + (by - ay) * i / n) for i in range(1, n + 1)]
    return out


TURN = math.radians(110)          # a sharper turn starts a new pass of the stroke (passes)


def passes(points: list[tuple[float, float]]) -> list[list[tuple[float, float]]]:
    """A stroke cut where it turns back: going over the same words again is another pass, whose ink adds to the first
    (each pass is filled on its own; one outline that crossed itself would leave holes where it crossed)."""
    out, cur = [], [points[0]]
    for prev, here, nxt in zip(points, points[1:], points[2:]):
        cur.append(here)
        a = math.atan2(here[1] - prev[1], here[0] - prev[0])
        b = math.atan2(nxt[1] - here[1], nxt[0] - here[0])
        turn = abs((b - a + math.pi) % (2 * math.pi) - math.pi)
        if turn > TURN and (here[0] - prev[0] or here[1] - prev[1]) and (nxt[0] - here[0] or nxt[1] - here[1]):
            out.append(cur)
            cur = [here]
    if len(points) > 1:
        cur.append(points[-1])
    out.append(cur)
    return [p for p in out if len(p) >= 2] or [points]


def strokes(points: list[tuple[float, float]], width: float, seed: int, up: bool = True) -> list[list[tuple]]:
    """A highlighter stroke as outlines to fill: a band for each pass (passes), then a second, narrower pass along part
    of the longest where the ink came out denser (as the annotations' stroke, layout.highlighter)."""
    rnd = random.Random(seed)
    lines = [resample(p, max(width * 1.1, 1e-3)) for p in passes(points)]
    out = [band(line, width, seed + 7 * i, up) for i, line in enumerate(lines)]
    line = max(lines, key=len)
    if len(line) >= 4:
        a = rnd.randint(0, len(line) // 3)
        z = max(a + 2, len(line) - 1 - rnd.randint(0, len(line) // 3))
        shift = width * rnd.uniform(-0.2, 0.15) * (1 if up else -1)
        out.append(band([(x, y + shift) for x, y in line[a:z + 1]], width * rnd.uniform(0.3, 0.45), seed + 1, up))
    return out


def _direction(points, at: int) -> tuple[float, float]:
    """The unit direction of the stroke at its start (at = 0) or end (at = -1)."""
    a, b = (points[0], points[1]) if at == 0 else (points[-2], points[-1])
    dx, dy = b[0] - a[0], b[1] - a[1]
    n = math.hypot(dx, dy) or 1.0
    return dx / n, dy / n


def insert(text: str, line: str) -> tuple[str, int]:
    """The song's text with a {highlight}, {ink}, {whiteout} or {pen} line (or more, one per line) added after the last of them,
    else after its {ext} (or {draft}) line, else at the end; and where the new lines start."""
    lines = text.split("\n")
    last = [i for i, ln in enumerate(lines) if ln.strip().startswith(("{highlight:", "{pen:", "{ink:", "{whiteout:"))]
    ext = [i for i, ln in enumerate(lines) if re.match(r"\s*\{\s*(ext|draft)\s*:", ln)]
    if last or ext:
        at = (last or ext)[-1] + 1
    else:
        at = len(lines) - 1 if lines and lines[-1] == "" else len(lines)
    lines.insert(at, line)
    return "\n".join(lines), sum(len(x) + 1 for x in lines[:at])


def pen_lines(text: str) -> list[tuple[int, PenNote]]:
    """The song's {pen} notes that read, with the index of their line (for moving or rewriting one)."""
    out = []
    for i, ln in enumerate(text.split("\n")):
        m = re.fullmatch(r"\s*\{\s*pen\s*:(.*)\}\s*", ln)
        if m:
            n = parse_pen(m.group(1))
            if isinstance(n, PenNote):
                out.append((i, n))
    return out


def replace_line(text: str, index: int, line: str | None) -> str:
    """The song's text with line `index` replaced by `line` (taken away if None)."""
    lines = text.split("\n")
    if line is None:
        del lines[index]
    else:
        lines[index] = line
    return "\n".join(lines)


def mark_lines(text: str) -> list[tuple[int, Mark]]:
    """The song's {highlight} strokes, {ink} lines and {whiteout} strokes that read, with the index of their line (for
    the eraser)."""
    out = []
    for i, ln in enumerate(text.split("\n")):
        m = re.fullmatch(r"\s*\{\s*(highlight|ink|whiteout)\s*:(.*)\}\s*", ln)
        if m:
            mark = parse_whiteout(m.group(2)) if m.group(1) == "whiteout" else parse(m.group(2), ink=m.group(1) == "ink")
            if isinstance(mark, Mark):
                out.append((i, mark))
    return out


def remove_lines(text: str, indexes) -> str:
    """The song's text without the lines at `indexes`."""
    gone = set(indexes)
    return "\n".join(ln for i, ln in enumerate(text.split("\n")) if i not in gone)


def near_box(box: tuple[float, float, float, float], x: float, y: float, reach: float) -> bool:
    """Whether x,y is within `reach` of the rectangle (left, top, width, height): a pen note under the eraser."""
    left, top, w, h = box
    return math.hypot(max(left - x, 0.0, x - left - w), max(top - y, 0.0, y - top - h)) <= reach


def touches(points: list[tuple[float, float]], x: float, y: float, reach: float) -> bool:
    """Whether the line through `points` passes within `reach` of x,y."""
    if len(points) == 1:
        return math.hypot(points[0][0] - x, points[0][1] - y) <= reach
    for (ax, ay), (bx, by) in zip(points, points[1:]):
        dx, dy = bx - ax, by - ay
        t = 0.0 if not (dx or dy) else max(0.0, min(1.0, ((x - ax) * dx + (y - ay) * dy) / (dx * dx + dy * dy)))
        if math.hypot(ax + t * dx - x, ay + t * dy - y) <= reach:
            return True
    return False
