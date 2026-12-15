"""Flet backend: turns a DisplayList page into flet.canvas shapes.

Fonts must be registered in the Flet app under the same names used by the engine
(see FLET_FONTS and the app's page.fonts), so each text run uses exactly the font the
layout measured.
"""
from __future__ import annotations

from .display import DisplayList
from .fonts import FONT_FILES
from .screen import screen_ops

FLET_FONTS = {name: f"fonts/{file}" for name, file in FONT_FILES.items()}   # relative to the app's assets dir


def path_elements(segs) -> list:
    """Screen path segments (screen_ops) as Flet canvas path elements."""
    import flet.canvas as cv
    els = []
    for s in segs:
        if s[0] == "M":
            els.append(cv.Path.MoveTo(s[1], s[2]))
        elif s[0] == "L":
            els.append(cv.Path.LineTo(s[1], s[2]))
        elif s[0] == "C":
            els.append(cv.Path.CubicTo(*s[1:]))
        else:
            els.append(cv.Path.Close())
    return els


def page_shapes(dl: DisplayList, page_index: int, metrics, scale: float = 1.0) -> list:
    """Canvas shapes for one page at `scale` pixels per point (screen_ops does the conversion).
    Filled and stroked shapes are two shapes, as Flet paints have one style each; flet is imported
    here so the engine stays importable without it (CLI, tests)."""
    import flet as ft
    import flet.canvas as cv

    caps = {0: ft.StrokeCap.BUTT, 1: ft.StrokeCap.ROUND, 2: ft.StrokeCap.SQUARE}

    def fill_paint(color):
        return ft.Paint(color=color, style=ft.PaintingStyle.FILL, anti_alias=True)

    def stroke_paint(color, width, cap=0):
        return ft.Paint(color=color, style=ft.PaintingStyle.STROKE, stroke_width=max(width, 0.01),
                        stroke_cap=caps.get(cap, ft.StrokeCap.BUTT), anti_alias=True)

    shapes = []
    for op in screen_ops(dl, page_index, scale, metrics):
        k = op[0]
        if k == "line":
            _, x1, y1, x2, y2, c, w, cap = op
            shapes.append(cv.Line(x1, y1, x2, y2, paint=stroke_paint(c, w, cap)))
        elif k == "rect":
            _, x, y, w, h, r, fill, stroke, lw = op
            if fill:
                shapes.append(cv.Rect(x, y, w, h, border_radius=r, paint=fill_paint(fill)))
            if stroke:
                shapes.append(cv.Rect(x, y, w, h, border_radius=r, paint=stroke_paint(stroke, lw)))
        elif k == "circle":
            _, cx, cy, r, fill, stroke, lw = op
            if fill:
                shapes.append(cv.Circle(cx, cy, r, paint=fill_paint(fill)))
            if stroke:
                shapes.append(cv.Circle(cx, cy, r, paint=stroke_paint(stroke, lw)))
        elif k == "path":
            _, segs, fill, stroke, lw = op
            els = []
            for s in segs:
                if s[0] == "M":
                    els.append(cv.Path.MoveTo(s[1], s[2]))
                elif s[0] == "L":
                    els.append(cv.Path.LineTo(s[1], s[2]))
                elif s[0] == "C":
                    els.append(cv.Path.CubicTo(*s[1:]))
                else:
                    els.append(cv.Path.Close())
            if fill:
                shapes.append(cv.Path(elements=els, paint=fill_paint(fill)))
            if stroke:
                shapes.append(cv.Path(elements=list(els), paint=stroke_paint(stroke, lw)))
        elif k == "mark":                         # a highlighter stroke: see-through, multiplied with the page
            shapes.append(cv.Path(elements=path_elements(op[1]), paint=ft.Paint(
                color=ft.Colors.with_opacity(op[3], op[2]), style=ft.PaintingStyle.FILL, anti_alias=True,
                blend_mode=ft.BlendMode.MULTIPLY)))
        elif k == "image":                        # a draft's PDF page, as a picture (pdf_pages, SPEC §2.2c)
            from . import pdf_pages
            _, x, y, w, h, (path, index) = op
            sizes = pdf_pages.sizes(path) or [(w, h)]
            picture = pdf_pages.render(path, index, 2 * w / sizes[min(index, len(sizes) - 1)][0])
            if picture:
                shapes.append(cv.Image(picture, x, y, w, h))
        elif k == "rtext":
            import math
            _, cx, cy, s, font, size, c, angle = op
            shapes.append(cv.Text(cx, cy, s, style=ft.TextStyle(font_family=font, size=size, height=1.0, color=c),
                                  alignment=ft.Alignment.CENTER, rotate=math.radians(angle)))
        elif k == "text":
            _, x, top, s, font, size, c, outline, _base = op
            style = ft.TextStyle(font_family=font, size=size, height=1.0, color=c)
            shapes.append(cv.Text(x, top, s, style=style, alignment=ft.Alignment.TOP_LEFT))
            if outline:                               # faux bold: stroke the outline on top
                ostyle = ft.TextStyle(font_family=font, size=size, height=1.0,
                                      foreground=ft.Paint(color=c, style=ft.PaintingStyle.STROKE,
                                                          stroke_width=outline, stroke_join=ft.StrokeJoin.ROUND))
                shapes.append(cv.Text(x, top, s, style=ostyle, alignment=ft.Alignment.TOP_LEFT))
    return shapes


def voicing_layer(dl: DisplayList, page_index: int, metrics, scale: float = 1.0, tap: bool = True) -> list:
    """The page's piano voicings (DisplayList.voicings, SPEC §2.4c) for the app's preview: a canvas, empty, and over
    each chord a transparent box; with the mouse on the box the canvas draws that chord's keyboard, and a tap on it
    (tablets: no mouse) shows it until the chord is tapped again or another one is. tap=False where a tap does
    something else (turning the page in full screen). To put on top of the page's canvas, in its Stack."""
    import flet as ft
    import flet.canvas as cv

    pw, ph = dl.page_size
    layer = cv.Canvas(width=pw * scale, height=ph * scale)
    out: list = [layer]
    tapped: list = [None]                      # the keyboard shown by a tap
    for page, x0, y0, x1, y1, ops in dl.voicings:
        if page != page_index:
            continue
        shapes = page_shapes(DisplayList(page_size=dl.page_size, pages=[ops]), 0, metrics, scale)

        def hover(e, shapes=shapes):
            tapped[0] = None
            layer.shapes = shapes if e.data in (True, "true") else []
            layer.update()

        def click(e, shapes=shapes):
            tapped[0] = None if tapped[0] is shapes else shapes
            layer.shapes = tapped[0] or []
            layer.update()
        out.append(ft.Container(left=x0 * scale, top=(ph - y1) * scale, width=(x1 - x0) * scale,
                                height=(y1 - y0) * scale, on_hover=hover, on_click=click if tap else None))
    return out
