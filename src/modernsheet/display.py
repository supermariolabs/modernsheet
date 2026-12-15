"""Display list: the output of the layout layer.

A DisplayList is a list of pages; each page is a list of drawing operations in PDF
coordinates (points, origin bottom-left). Backends (pdf.py, flet_view.py, svg.py)
only replay these operations, so every backend shows exactly the same layout.

Operations (tuples, first item is the kind):
    ("line",   x1, y1, x2, y2, stroke_rgb, width, cap)          cap: 0 butt, 1 round, 2 square
    ("rect",   x, y, w, h, radius, fill_rgb|None, stroke_rgb|None, width)
    ("circle", cx, cy, r, fill_rgb|None, stroke_rgb|None, width)
    ("path",   [("M",x,y) | ("L",x,y) | ("C",x1,y1,x2,y2,x,y) | ("Z",)],
               fill_rgb|None, stroke_rgb|None, width)
    ("mark",   [path segments as "path"], fill_rgb, alpha)   a see-through fill multiplied with what is under it:
                                                             a highlighter stroke over a PDF's page (SPEC §2.2d)
    ("image",  x, y, w, h, source)                         a picture filling the box, y = bottom edge; source =
                                                             (pdf path, page index): a page of a draft's PDF
    ("rtext",  cx, cy, string, font, size, fill_rgb, angle)   text centred on (cx, cy), turned `angle` degrees
                                                             counterclockwise (the draft ribbon, SPEC §2.2c)
    ("text",   x, y, string, font, size, fill_rgb, outline_width)   y = baseline;
               outline_width > 0 → also stroke the glyph outline (faux bold)
    ("link",   x0, y0, x1, y1, url)       a clickable area of the PDF (nothing is drawn; screens skip it)

`Surface` records these operations behind the small subset of the reportlab canvas API
that the layout code uses, so the layout reads like ordinary drawing code.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace


@dataclass
class DisplayList:
    page_size: tuple[float, float]
    pages: list[list[tuple]] = field(default_factory=list)
    title: str = ""
    author: str = ""
    fonts: dict[str, str] = field(default_factory=dict)       # font name → file path
    warnings: list[str] = field(default_factory=list)
    # where bars and notes landed, for the note editor's clicks and highlights (not drawn by backends):
    # (page, kind, bar, stem, x0, y0, x1, y1) with kind "bar" (stem -1), "note", "chord", "notechord" (a chord symbol over a stem of notated bars) or "lyric" (a syllable: of stem k of notated bars, of event k of a bar of chords); bar = index in
    # song.bars, stem = index of the stem (a note, notes on one stem, or a rest) or of the chord event in the bar
    hits: list[tuple] = field(default_factory=list)
    # piano voicings (SPEC §2.4c), shown by the app when the mouse is on their chord, not drawn on the page:
    # (page, x0, y0, x1, y1, ops), the chord's box and the keyboard's operations, placed over it
    voicings: list[tuple] = field(default_factory=list)
    # page index → the lowest y drawn on it before its footer (ops_bottom), for the full screen's whole page that
    # leaves out the empty space over the footer (SPEC §8.2); a page without a footer is not there
    bottoms: dict[int, float] = field(default_factory=dict)

    def on_sheet(self, k: float, sheet: tuple[float, float], across: int = 1) -> "DisplayList":
        """The same drawing with every coordinate, size and line width times k, on sheets of size `sheet` that
        hold `across` pages side by side."""
        step = sheet[0] / across
        pages: list[list[tuple]] = []
        for i, page in enumerate(self.pages):
            if i % across == 0:
                pages.append([])
            pages[-1] += [moved(o, k, i % across * step) for o in page]
        hits = [(h[0] // across, *h[1:4], h[4] * k + h[0] % across * step, h[5] * k,
                 h[6] * k + h[0] % across * step, h[7] * k) for h in self.hits]
        voicings = [(v[0] // across, v[1] * k + v[0] % across * step, v[2] * k, v[3] * k + v[0] % across * step,
                     v[4] * k, [moved(o, k, v[0] % across * step) for o in v[5]]) for v in self.voicings]
        bottoms: dict[int, float] = {}
        for i, b in self.bottoms.items():
            bottoms[i // across] = min(bottoms.get(i // across, b * k), b * k)
        return replace(self, page_size=sheet, pages=pages, hits=hits, voicings=voicings, bottoms=bottoms)

    def used_height(self, pad: float = 14.0) -> float:
        """The height of the pages down to the lowest content of any of them, footers and the empty space over them
        left out, plus `pad`; the whole page when a page has no footer to measure by."""
        H = self.page_size[1]
        if not self.pages or any(i not in self.bottoms for i in range(len(self.pages))):
            return H
        return min(H, H - min(self.bottoms.values()) + pad)


class _Path:
    def __init__(self):
        self.ops: list[tuple] = []

    def moveTo(self, x, y):
        self.ops.append(("M", x, y))

    def lineTo(self, x, y):
        self.ops.append(("L", x, y))

    def curveTo(self, x1, y1, x2, y2, x, y):
        self.ops.append(("C", x1, y1, x2, y2, x, y))

    def close(self):
        self.ops.append(("Z",))


class _TextObject:
    def __init__(self, x, y):
        self.x, self.y = x, y
        self.font, self.size = None, None
        self.mode = 0
        self.chunks: list[str] = []

    def setFont(self, name, size):
        self.font, self.size = name, size

    def setTextRenderMode(self, mode):
        self.mode = mode

    def textOut(self, s):
        self.chunks.append(s)


def ops_bottom(ops: list[tuple]) -> float | None:
    """The lowest y of a page's operations (text from its baseline, a little under it for the descenders)."""
    ys: list[float] = []
    for o in ops:
        kind = o[0]
        if kind == "line":
            ys += [o[2], o[4]]
        elif kind in ("rect", "link", "image"):
            ys.append(o[2])
        elif kind == "circle":
            ys.append(o[2] - o[3])
        elif kind in ("path", "mark"):
            ys += [g[i] for g in o[1] for i in range(2, len(g), 2)]
        elif kind == "text":
            ys.append(o[2] - 0.3 * o[5])
        elif kind == "rtext":
            ys.append(o[2] - 0.5 * o[5])
    return min(ys) if ys else None


def moved(o: tuple, k: float = 1.0, dx: float = 0.0) -> tuple:
    """An operation with every coordinate, size and line width times k, then moved right by dx."""
    def xy(v):                                   # x, y, x, y … (path segments and lines)
        return [c * k + (dx if i % 2 == 0 else 0) for i, c in enumerate(v)]
    kind = o[0]
    if kind == "line":
        return (kind, *xy(o[1:5]), o[5], o[6] * k, o[7])
    if kind == "rect":
        return (kind, *xy(o[1:3]), *(v * k for v in o[3:6]), o[6], o[7], o[8] * k)
    if kind == "circle":
        return (kind, *xy(o[1:3]), o[3] * k, o[4], o[5], o[6] * k)
    if kind == "path":
        return (kind, [(g[0], *xy(g[1:])) for g in o[1]], o[2], o[3], o[4] * k)
    if kind == "mark":
        return (kind, [(g[0], *xy(g[1:])) for g in o[1]], o[2], o[3])
    if kind == "link":
        return (kind, *xy(o[1:5]), o[5])
    if kind == "rtext":
        return (kind, *xy(o[1:3]), o[3], o[4], o[5] * k, o[6], o[7])
    if kind == "image":
        return (kind, *xy(o[1:3]), o[3] * k, o[4] * k, o[5])
    return (kind, *xy(o[1:3]), o[3], o[4], o[5] * k, o[6], o[7] * k)


class Surface:
    """Records drawing operations (reportlab-canvas-like API)."""

    def __init__(self, page_size, metrics):
        self.metrics = metrics
        self.dl = DisplayList(page_size=page_size, pages=[[]])
        self._state = dict(fill=(0, 0, 0), stroke=(0, 0, 0), width=1.0, cap=0, join=0, font=None, size=10)
        self._stack: list[dict] = []
        self.dx = 0.0                    # everything drawn goes this far right (a column of the lyrics view)

    # -- state
    def saveState(self):
        self._stack.append(dict(self._state))

    def restoreState(self):
        self._state = self._stack.pop()

    def setFillColorRGB(self, r, g, b):
        self._state["fill"] = (r, g, b)

    def setStrokeColorRGB(self, r, g, b):
        self._state["stroke"] = (r, g, b)

    def setLineWidth(self, w):
        self._state["width"] = w

    def setLineCap(self, cap):
        self._state["cap"] = cap

    def setLineJoin(self, join):
        self._state["join"] = join

    def setFont(self, name, size):
        self._state["font"], self._state["size"] = name, size

    def setTitle(self, t):
        self.dl.title = t

    def setAuthor(self, a):
        self.dl.author = a

    # -- pages
    def _add(self, op):
        self.dl.pages[-1].append(moved(op, 1.0, self.dx) if self.dx else op)

    def linkURL(self, url, rect):
        """A clickable web address over rect (x0, y0, x1, y1), as reportlab's canvas.linkURL."""
        self._add(("link", *rect, url))

    def showPage(self):
        self.dl.pages.append([])

    def save(self):
        if self.dl.pages and not self.dl.pages[-1] and len(self.dl.pages) > 1:
            self.dl.pages.pop()

    # -- shapes
    def line(self, x1, y1, x2, y2):
        s = self._state
        self._add(("line", x1, y1, x2, y2, s["stroke"], s["width"], s["cap"]))

    def rect(self, x, y, w, h, stroke=1, fill=0):
        self.roundRect(x, y, w, h, 0, stroke=stroke, fill=fill)

    def roundRect(self, x, y, w, h, radius, stroke=1, fill=0):
        s = self._state
        self._add(("rect", x, y, w, h, radius, s["fill"] if fill else None, s["stroke"] if stroke else None, s["width"]))

    def circle(self, cx, cy, r, stroke=1, fill=0):
        s = self._state
        self._add(("circle", cx, cy, r, s["fill"] if fill else None, s["stroke"] if stroke else None, s["width"]))

    def beginPath(self):
        return _Path()

    def drawPath(self, path, stroke=1, fill=0):
        s = self._state
        self._add(("path", list(path.ops), s["fill"] if fill else None, s["stroke"] if stroke else None, s["width"]))

    # -- text
    def drawString(self, x, y, text):
        s = self._state
        self._add(("text", x, y, text, s["font"], s["size"], s["fill"], 0.0))

    def drawMark(self, segs, rgb, alpha):
        """A see-through fill over what is drawn (a "mark" operation): a highlighter stroke."""
        self._add(("mark", list(segs), rgb, alpha))

    def drawPdfPage(self, x, y, w, h, path, index):
        """Page `index` of a PDF file in the box (an "image" operation; the backends draw it with pdf_pages)."""
        self._add(("image", x, y, w, h, (path, index)))

    def drawRotatedCentred(self, cx, cy, text, angle):
        """Text centred on (cx, cy), turned `angle` degrees counterclockwise (an "rtext" operation)."""
        s = self._state
        self._add(("rtext", cx, cy, text, s["font"], s["size"], s["fill"], angle))

    def drawCentredString(self, x, y, text):
        s = self._state
        self.drawString(x - self.metrics.stringWidth(text, s["font"], s["size"]) / 2, y, text)

    def drawRightString(self, x, y, text):
        s = self._state
        self.drawString(x - self.metrics.stringWidth(text, s["font"], s["size"]), y, text)

    def beginText(self, x, y):
        return _TextObject(x, y)

    def drawText(self, t: _TextObject):
        s = self._state
        outline = s["width"] if t.mode == 2 else 0.0
        self._add(("text", t.x, t.y, "".join(t.chunks), t.font, t.size, s["fill"], outline))
