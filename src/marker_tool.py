"""The highlighter over the pages of an external PDF (SPEC §2.2d), a part of main.App.

A button over the sheet (only when the song shows an external PDF's pages) turns the highlighter on: its tools (the
inks, the tips, undo, done) open under the bar, and a drag on a PDF page, with the mouse, a finger or a pen, draws
a stroke. While it is drawn it shows as a plain see-through line; when it ends it becomes a {highlight} line of the
song (marks.directive, one undo step) and the sheet is drawn again with it, in the hand-made style of the layout."""
from __future__ import annotations

import asyncio
import time

import flet as ft
import flet.canvas as cv

from modernsheet import marks, ui_icons as ic
from modernsheet.i18n import tr

SWATCH = 20                   # an ink's round button
LIVE_ALPHA = 0.45             # the stroke being drawn


class MarkerTool:
    def build_marker(self):
        self.marking = False
        self.mark_drag: dict | None = None           # the stroke being drawn: page, its PDF box, points, canvas
        # "Notes", opened and closed as Appearance beside it (its chevron says which)
        self.mark_chevron = ic.icon("chevron-down", ic.SMALL, ft.Colors.PRIMARY)
        self.mark_btn = ft.TextButton(
            tooltip=tr("mk.tip"), on_click=lambda e: self.toggle_marker(), visible=False,
            content=ft.Row(tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                           controls=[ic.icon("highlighter", ic.SMALL + 2, ft.Colors.PRIMARY), ft.Text(tr("mk.tool")),
                                     self.mark_chevron]))
        self.mark_mode = "scroll"                    # what a touch on the page does: "scroll" (nothing: the page
        # scrolls, the hand chosen when Notes opens), "highlight", "text", "move", "ink" or "erase"
        self.mark_layers: dict[int, ft.Stack] = {}    # page → the layer over it (where a note is written)
        self.pen_edit: dict | None = None             # the note being written on the page (edit_note)
        # the highlighter's sub-palette: its inks and tips
        # the hand: no tool, the page scrolls again
        self.hand_btn = choice_box(tr("mk.hand_tip"), lambda e: self.pick_hand(),
                                   ic.icon("hand", ic.SMALL + 4, ft.Colors.PRIMARY))
        self.hand_group = mark_group(tr("mk.scroll"), [self.hand_btn])
        # each tool's ink: a drop-down showing the one in use (color_menu)
        self.color_menus = {
            "marker": color_menu(marks.COLORS, "mk.color", lambda n: self.pick_marker(color=n)),
            "pen": color_menu(marks.PEN_COLORS, "mk.pen", lambda n: self.pick_pen(color=n)),
            "ink": color_menu(marks.PEN_COLORS, "mk.pen", lambda n: self.pick_ink(color=n))}
        # each tool's size: a number moved only with − and + (step_size)
        self.size_steps = {kind: stepper(kind, lambda e, k=kind: self.step_size(k, -1),
                                         lambda e, k=kind: self.step_size(k, 1))
                           for kind in ("marker", "pen", "ink", "eraser")}
        self.highlight_group = mark_group(tr("mk.highlighter"), [
            self.color_menus["marker"], self.size_steps["marker"]])
        # the text's sub-palette: the pen (a tap on the page writes there), its inks and sizes
        self.pen_btn = choice_box(tr("mk.pen_tip"), lambda e: self.pick_pen(), ic.icon("type", ic.SMALL + 4, ft.Colors.PRIMARY))
        self.move_btn = choice_box(tr("mk.move_tip"), lambda e: self.pick_move(), ic.icon("move", ic.SMALL + 4, ft.Colors.PRIMARY))
        self.text_group = mark_group(tr("mk.text"), [
            self.pen_btn, self.move_btn, self.color_menus["pen"],
            self.size_steps["pen"]])
        # writing by hand's sub-palette: the pen (a drag on the page writes), its inks and nibs
        self.ink_btn = choice_box(tr("mk.ink_tip"), lambda e: self.pick_ink(), ic.icon("pen-line", ic.SMALL + 4, ft.Colors.PRIMARY))
        self.ink_group = mark_group(tr("mk.hand"), [
            self.ink_btn, self.color_menus["ink"],
            self.size_steps["ink"]])
        self.ink_pending: list = []                  # lines written by hand not yet in the song (commit_ink)
        self.ink_gen = 0
        # the eraser's sub-palette: the eraser or the whiteout (a drop-down showing the one in use), its size
        self.eraser_kind = kind_menu(lambda k: self.pick_eraser(kind=k))
        self.eraser_group = mark_group(tr("mk.eraser"), [self.eraser_kind, self.size_steps["eraser"]])
        self.mark_undo = ic.button("undo-2", tr("mk.undo"), lambda e: self.run(self.mark_history("undo")),
                                   width=UNDO_SIZE, height=UNDO_SIZE, padding=0)
        self.mark_redo = ic.button("redo-2", tr("mk.redo"), lambda e: self.run(self.mark_history("redo")),
                                   width=UNDO_SIZE, height=UNDO_SIZE, padding=0)
        # compact, to stay on one row on an iPad (about 740 points wide, SPEC §2.2d)
        self.mark_box = ft.Container(
            visible=False, padding=ft.Padding.only(top=4, bottom=6),
            content=ft.Row(wrap=True, spacing=6, run_spacing=6, vertical_alignment=ft.CrossAxisAlignment.END,
                           controls=[self.hand_group, self.highlight_group, self.text_group, self.ink_group, self.eraser_group,
                                     ft.Container(
                               # lined up with the groups' buttons (32 high, 8 above the groups' bottom edge)
                               padding=ft.Padding.only(bottom=UNDO_LIFT), content=ft.Row(
                                   tight=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                   controls=[self.mark_undo, self.mark_redo]))]))
        self.show_marker_choice()

    # ---- the tools
    def toggle_marker(self, on: bool | None = None):
        if self.pen_edit:                              # a note being written is kept
            self.run(self.finish_note())
        if self.ink_pending:
            self.run(self.commit_ink())
        self.marking = (not self.marking) if on is None else on
        self.mark_box.visible = self.marking
        if self.marking:                               # opened with the hand: the page scrolls until a tool is chosen
            self.mark_mode = "scroll"
            self.show_marker_choice()
        self.show_marker_chevron()
        self.draw()

    def show_marker_chevron(self):
        self.mark_chevron.src = f"{ic.FOLDER}/{'chevron-up' if self.marking else 'chevron-down'}.svg"

    def pick_marker(self, color: str | None = None, size: str | None = None):
        """An ink or a tip of the highlighter: it is the tool again."""
        st = self.settings
        st.marker_color = color or st.marker_color
        st.marker_size = size or st.marker_size
        self.mark_mode = "highlight"
        self.marker_changed()

    def pick_pen(self, color: str | None = None, size: int | None = None):
        """The pen, or an ink or a size of it (points): the pen is the tool, a tap on the page writes there."""
        st = self.settings
        st.pen_color = color or st.pen_color
        st.pen_pt = size or st.pen_pt
        d = self.pen_edit
        if d and (color or size):                    # the note being written takes the ink or size, and goes on
            n = d["note"]
            d["note"] = marks.PenNote(n.page, color or n.color, marks.pen_size_of(size) if size else n.size, n.x, n.y,
                                      n.text)
            self.style_note_field(d)
            self.show_marker_choice()
            self.mark_box.update()
            self.run(self.save_settings())
            self.run(d["field"].focus())
            return
        self.mark_mode = "text"
        self.marker_changed()

    def pick_ink(self, color: str | None = None, size: str | None = None):
        """Writing by hand, or an ink or a nib of it: a drag on the page writes."""
        st = self.settings
        st.ink_color = color or st.ink_color
        st.ink_size = size or st.ink_size
        self.mark_mode = "ink"
        self.marker_changed()

    def pick_eraser(self, size: str | None = None, kind: str | None = None):
        """The eraser, or a size or kind of it: the notes it goes over are taken away; the whiteout also covers the page
        with white where it goes ({whiteout})."""
        self.settings.eraser_size = size or self.settings.eraser_size
        self.settings.eraser_kind = kind or self.settings.eraser_kind
        self.mark_mode = "erase"
        self.marker_changed()

    def step_size(self, kind: str, step: int):
        """A tool's size one step smaller or larger (its − and +), the tool chosen with it: the highlighter 1–4, the
        pen's writing in points, writing by hand and the eraser 1–3."""
        st = self.settings
        if kind == "pen":
            lo, hi = marks.PEN_PT_RANGE
            self.pick_pen(size=max(lo, min(hi, st.pen_pt + step)))
            return
        names = list(SIZE_LEVELS[kind])
        now = getattr(st, SIZE_SETTING[kind])
        i = max(0, min(len(names) - 1, (names.index(now) if now in names else 0) + step))
        {"marker": lambda n: self.pick_marker(size=n), "ink": lambda n: self.pick_ink(size=n),
         "eraser": self.pick_eraser}[kind](names[i])

    async def mark_history(self, action: str):
        """Undo or redo, the lines just written by hand in the song first."""
        await self.commit_ink()
        await self.undo_redo(action)

    def pick_hand(self):
        """The hand: no tool, a touch or a drag on the page scrolls it."""
        self.mark_mode = "scroll"
        self.marker_changed()

    def pick_move(self):
        """Move: a note taken with the mouse or a finger goes where it is dropped."""
        self.mark_mode = "move"
        self.marker_changed()

    def marker_changed(self):
        if self.pen_edit:                              # a note being written is kept
            self.run(self.finish_note())
        if self.ink_pending:                           # and what was written by hand
            self.run(self.commit_ink())
        self.show_marker_choice()
        self.draw()                                # the page's layer follows the tool (drag or tap)
        self.run(self.save_settings())

    def show_marker_choice(self):
        st = getattr(self, "settings", None)
        show_color(self.color_menus["marker"], marks.COLORS, st.marker_color if st else "yellow")
        show_color(self.color_menus["pen"], marks.PEN_COLORS, st.pen_color if st else "blue")
        show_color(self.color_menus["ink"], marks.PEN_COLORS, st.ink_color if st else "blue")
        mark_choice(self.ink_btn, self.mark_mode == "ink")
        kind = st.eraser_kind if st else "eraser"
        face = self.eraser_kind.content
        mark_choice(face, self.mark_mode == "erase")
        face.content.controls[0].src = f"{ic.FOLDER}/{KIND_ICONS.get(kind, 'eraser')}.svg"
        lo, hi = marks.PEN_PT_RANGE
        pt = st.pen_pt if st else marks.PEN_PT
        show_step(self.size_steps["pen"], str(pt), pt > lo, pt < hi)
        for kind, levels in SIZE_LEVELS.items():
            names = list(levels)
            now = getattr(st, SIZE_SETTING[kind]) if st else names[0]
            i = names.index(now) if now in names else 0
            show_step(self.size_steps[kind], str(i + 1), i > 0, i < len(names) - 1)
        mark_choice(self.pen_btn, self.mark_mode == "text")
        mark_choice(self.move_btn, self.mark_mode == "move")
        for group, on in ((self.hand_group, self.mark_mode == "scroll"),
                          (self.highlight_group, self.mark_mode == "highlight"), (self.ink_group, self.mark_mode == "ink"),
                          (self.eraser_group, self.mark_mode == "erase"),
                          (self.text_group, self.mark_mode in ("text", "move"))):
            group.border = ft.Border.all(2, ft.Colors.PRIMARY if on else ft.Colors.TRANSPARENT)

    def show_marker_history(self, history):
        """Undo and redo of the tools, on as the song's own (they undo and redo its last changes, strokes included)."""
        ic.set_enabled(self.mark_undo, history.can_undo)
        ic.set_enabled(self.mark_redo, history.can_redo)

    def show_marker_button(self, pdf_pages: bool):
        """The highlighter's button only where there are PDF pages to mark (and not in full screen)."""
        self.mark_btn.visible = pdf_pages and not self.fullscreen
        if not self.mark_btn.visible and self.marking:
            self.marking = self.mark_box.visible = False
            self.show_marker_chevron()

    # ---- drawing on a page
    def marker_layer(self, dl, index: int, scale: float) -> list[ft.Control]:
        """Over page `index` of the preview while the tools are open, on the page's PDF pages only: with the highlighter
        a drag draws a stroke, with the pen a tap asks for a note to write there."""
        if not self.marking:
            return []
        H = dl.page_size[1]
        boxes = [(o[1] * scale, (H - o[2] - o[4]) * scale, o[3] * scale, o[4] * scale, o[5][1])
                 for o in dl.pages[index] if o[0] == "image"]
        if not boxes:
            return []
        live = cv.Canvas(width=dl.page_size[0] * scale, height=H * scale)
        layer = ft.Stack(width=dl.page_size[0] * scale, height=H * scale)
        if self.pen_edit and self.pen_edit["layer"] is self.mark_layers.get(index):
            self.run(self.finish_note())             # the page drawn again: the note being written is kept
        if self.ink_pending and self.mark_drag is None:
            self.run(self.commit_ink())              # and what was written by hand
        self.mark_layers[index] = layer
        if self.mark_mode == "scroll":               # the hand: nothing over the page, it scrolls
            return []

        def box_at(x, y):
            return next((b for b in boxes if b[0] <= x <= b[0] + b[2] and b[1] <= y <= b[1] + b[3]), None)
        notes = self.note_boxes(boxes) if self.mark_mode in ("text", "move") else []
        framed = {"r": None}                         # the note framed under the pointer (its rectangle)

        def hover(e):                                # a frame round the note under the pointer: what a click takes
            if self.mark_drag is not None:
                return
            x, y = e.local_position.x, e.local_position.y
            hit = next((r for *_, r in reversed(notes) if r[0] - 6 <= x <= r[0] + r[2] + 6 and r[1] - 4 <= y <= r[1] + r[3] + 4),
                       None)
            if hit != framed["r"]:
                framed["r"] = hit
                live.shapes = [] if hit is None else [cv.Rect(
                    hit[0] - 6, hit[1] - 4, hit[2] + 12, hit[3] + 8, border_radius=6,
                    paint=ft.Paint(color=ft.Colors.with_opacity(0.8, ft.Colors.PRIMARY), style=ft.PaintingStyle.STROKE,
                                   stroke_width=1.5))]
                live.update()

        def leave(e):
            if framed["r"] is not None and self.mark_drag is None:
                framed["r"], live.shapes = None, []
                live.update()
        if self.mark_mode == "text":                 # the pen: a tap writes there, or on a note rewrites it
            def tap(e):
                x, y = e.local_position.x, e.local_position.y
                if self.pen_edit:                    # a tap beside the note being written: it is done, Sposta next
                    self.run(self.note_done())
                    return
                hit = self.note_at(boxes, x, y, notes)
                if hit:
                    self.edit_note(layer, index, hit[0], hit[1], hit[2])
                elif box_at(x, y):
                    self.edit_note(layer, index, box_at(x, y), None, None, x, y)
            def hold(e):                             # a drag on the page with the pen: taken, the page does not scroll
                pass
            layer.controls = [ft.GestureDetector(content=live, on_tap_down=tap, on_hover=hover, on_exit=leave,
                                                 on_vertical_drag_start=hold, on_horizontal_drag_start=hold,
                                                 mouse_cursor=ft.MouseCursor.TEXT)]
            return [layer]
        if self.mark_mode == "move":                 # a note taken and put somewhere else
            def grab(e):
                x, y = e.local_position.x, e.local_position.y
                hit = self.note_at(boxes, x, y, notes)
                self.mark_drag = {"note": hit, "from": (x, y), "canvas": live} if hit else None

            def drag(e):
                d = self.mark_drag
                if d is not None and d["canvas"] is live:
                    self.draw_moved_note(d, e.local_position.x, e.local_position.y)

            def drop(e):
                d, self.mark_drag = self.mark_drag, None
                if d is not None and d["canvas"] is live and "to" in d:
                    self.run(self.move_note(d))

            def double(e):                           # a double click on a note: the pen, writing in it
                hit = self.note_at(boxes, e.local_position.x, e.local_position.y, notes)
                if hit:
                    self.pick_pen()                  # the page's layer drawn again, for the pen
                    self.edit_note(self.mark_layers[index], index, *hit)
            def let_go(e):                           # a tap, not a drag: the note taken is let go
                if self.mark_drag is not None and self.mark_drag.get("canvas") is live and "to" not in self.mark_drag:
                    self.mark_drag = None
            # drags, not a pan, as the tools that draw (drawing): the note moves and the page does not scroll
            layer.controls = [ft.GestureDetector(content=live, on_vertical_drag_down=grab,
                                                 on_vertical_drag_update=drag, on_vertical_drag_end=drop,
                                                 on_horizontal_drag_update=drag, on_horizontal_drag_end=drop,
                                                 on_tap_up=let_go, on_double_tap_down=double, on_hover=hover,
                                                 on_exit=leave, drag_interval=8, mouse_cursor=ft.MouseCursor.MOVE)]
            return [layer]

        if self.mark_mode == "erase":                # the eraser: what it goes over, taken away when it is lifted
            def rub(e, first=False):
                x, y = e.local_position.x, e.local_position.y
                if first:
                    box = box_at(x, y)
                    white = self.settings.eraser_kind == "whiteout"
                    if white and box is None:        # the white marker only on a PDF page
                        self.mark_drag = None
                        return
                    size = marks.WHITEOUT_SIZES.get(self.settings.eraser_size, 16)
                    self.mark_drag = {"canvas": live, "gone": set(), "trail": [], "box": box,
                                      "white": size if white else 0,
                                      "reach": size * box[2] / 2000 if white
                                      else ERASER_SIZES.get(self.settings.eraser_size, 9),
                                      "marks": self.erasable(boxes, keep_white=white),
                                      "notes": [(line, r) for _, line, _, r in self.note_boxes(boxes)]}
                d = self.mark_drag
                if d is None or d["canvas"] is not live:
                    return
                d["trail"].append((x, y))
                for line, pts, half in d["marks"]:
                    if line not in d["gone"] and marks.touches(pts, x, y, d["reach"] + half):
                        d["gone"].add(line)
                for line, r in d["notes"]:
                    if line not in d["gone"] and marks.near_box(r, x, y, d["reach"]):
                        d["gone"].add(line)
                self.draw_eraser(d)

            def lift(e):
                d, self.mark_drag = self.mark_drag, None
                if d is not None and d["canvas"] is live:
                    new = marks.remove_lines(self.docs[0].text, d["gone"]) if d["gone"] else None
                    if d["white"]:                   # the white marker's stroke into the song too, one undo step
                        x0, y0, w, _, pdf_index = d["box"]
                        pts = marks.ink_points([((x - x0) * 1000 / w, (y - y0) * 1000 / w) for x, y in d["trail"]])
                        stroke = marks.Whiteout(pdf_index + 1, "white", d["white"], pts)
                        new = marks.insert(new if new is not None else self.docs[0].text, marks.directive(stroke))[0]
                    else:
                        live.shapes = []
                        live.update()
                    if new is not None:
                        self.run(self.change_source(new))
            layer.controls = [self.drawing(live, lambda e: rub(e, True), rub, lift)]
            return [layer]
        if self.mark_mode == "ink":                  # writing by hand: a line from where the pen touches
            def down(e):
                x, y = e.local_position.x, e.local_position.y
                box = box_at(x, y)
                self.ink_gen += 1                    # writing again: what was written waits for it
                self.mark_drag = {"box": box, "points": [(x, y)], "canvas": live, "drawn": 0.0} if box else None

            def go(e):
                d = self.mark_drag
                if d is None or d["canvas"] is not live:
                    return
                d["points"].append((e.local_position.x, e.local_position.y))
                now = time.monotonic()
                if now - d["drawn"] > 0.025:
                    d["drawn"] = now
                    self.draw_live_ink(live, d)

            def lift(e):
                d, self.mark_drag = self.mark_drag, None
                if d is not None and d["canvas"] is live:
                    self.ink_written(live, d)

            layer.controls = [self.drawing(live, down, go, lift)]
            return [layer]

        def start(e):
            x, y = e.local_position.x, e.local_position.y
            box = next((b for b in boxes if b[0] <= x <= b[0] + b[2] and b[1] <= y <= b[1] + b[3]), None)
            self.mark_drag = {"box": box, "points": [(x, y)], "canvas": live, "drawn": 0.0} if box else None

        def move(e):
            d = self.mark_drag
            if d is None or d["canvas"] is not live:
                return
            d["points"].append((e.local_position.x, e.local_position.y))
            now = time.monotonic()
            if now - d["drawn"] > 0.03:                  # the live line at most ~30 times a second
                d["drawn"] = now
                self.draw_live_stroke(d)

        def end(e):
            d, self.mark_drag = self.mark_drag, None
            if d is not None and d["canvas"] is live:
                self.run(self.add_stroke(d))
        layer.controls = [self.drawing(live, start, move, end)]
        return [layer]

    def drawing(self, live: cv.Canvas, down, go, lift) -> ft.GestureDetector:
        """The layer over a page for the tools that draw (highlighter, by hand, eraser): the touch is theirs, the page
        does not scroll (SPEC §2.2d). A vertical and a horizontal drag, not a pan: they claim the touch as soon as the
        preview's own scrolling would (a pan needs twice the distance); a stroke too short to be a drag (a dot, a bit
        of a letter) is the tap's, with its moves. One of the two drags loses to the other: what started is dropped
        only if nothing takes it up at once (a tap's up ends it first)."""
        def moved(e):
            if self.mark_drag is not None:
                self.mark_drag["moved"] = True
            go(e)

        def lost(e):
            d = self.mark_drag
            if d is not None and not d.get("moved"):
                self.run(drop_unstarted(d))

        async def drop_unstarted(d):
            await asyncio.sleep(0.15)
            if self.mark_drag is d and not d.get("moved"):
                self.mark_drag = None
                live.shapes = []
                live.update()
        return ft.GestureDetector(
            content=live, on_vertical_drag_down=down, on_tap_move=moved, on_tap_up=lift,
            on_vertical_drag_start=moved, on_vertical_drag_update=moved, on_vertical_drag_end=lift,
            on_vertical_drag_cancel=lost,
            on_horizontal_drag_start=moved, on_horizontal_drag_update=moved, on_horizontal_drag_end=lift,
            on_horizontal_drag_cancel=lost, drag_interval=8, mouse_cursor=ft.MouseCursor.PRECISE)

    # ---- the eraser
    def erasable(self, boxes, keep_white: bool = False) -> list[tuple[int, list, float]]:
        """The highlighter strokes, lines written by hand and white marker's strokes on these PDF pages (not the
        latter if `keep_white`: the whiteout leaves them): source line, points on the screen, half their width."""
        out = []
        for line, m in marks.mark_lines(self.docs[0].text):
            if keep_white and isinstance(m, marks.Whiteout):
                continue
            box = next((b for b in boxes if b[4] == m.page - 1), None)
            if box and m.points:
                x0, y0, w, _, _ = box
                out.append((line, [(x0 + x * w / 1000, y0 + y * w / 1000) for x, y in m.points], m.size * w / 2000))
        return out

    def draw_eraser(self, d: dict):
        """Where the eraser went (a grey trail; the whiteout's white) and the strokes and pen notes it takes away
        (covered, as they go)."""
        grey = ft.Colors.with_opacity(0.55, ft.Colors.GREY_600)
        shapes = []
        for line, pts, half in d["marks"]:
            if line in d["gone"]:
                p = pts if len(pts) > 1 else pts * 2
                shapes.append(cv.Path(elements=[cv.Path.MoveTo(*p[0])] + [cv.Path.LineTo(*q) for q in p[1:]],
                                      paint=ft.Paint(color=ft.Colors.with_opacity(0.85, ft.Colors.WHITE),
                                                     style=ft.PaintingStyle.STROKE, stroke_width=max(half * 2, 3) + 2,
                                                     stroke_cap=ft.StrokeCap.ROUND, stroke_join=ft.StrokeJoin.ROUND)))
        for line, (l, t, w, h) in d.get("notes", []):
            if line in d["gone"]:                    # a pen note: covered whole
                shapes.append(cv.Rect(l - 3, t - 2, w + 6, h + 4, border_radius=4,
                                      paint=ft.Paint(color=ft.Colors.with_opacity(0.85, ft.Colors.WHITE))))
        t = d["trail"] if len(d["trail"]) > 1 else d["trail"] * 2
        shapes.append(cv.Path(elements=[cv.Path.MoveTo(*t[0])] + [cv.Path.LineTo(*q) for q in t[1:]],
                              paint=ft.Paint(color=ft.Colors.WHITE if d.get("white") else grey,
                                             style=ft.PaintingStyle.STROKE, stroke_width=d["reach"] * 2,
                                             stroke_cap=ft.StrokeCap.ROUND, stroke_join=ft.StrokeJoin.ROUND)))
        d["canvas"].shapes = shapes
        d["canvas"].update()

    # ---- writing by hand ({ink}): lines gathered while the hand writes, then into the song together
    def ink_paint(self, box) -> ft.Paint:
        st = self.settings
        return ft.Paint(color=hex_rgb(marks.PEN_COLORS.get(st.ink_color, marks.PEN_COLORS["blue"])),
                        style=ft.PaintingStyle.STROKE, stroke_width=marks.INK_SIZES.get(st.ink_size, 3) * box[2] / 1000,
                        stroke_cap=ft.StrokeCap.ROUND, stroke_join=ft.StrokeJoin.ROUND, anti_alias=True)

    def draw_live_ink(self, live: cv.Canvas, d: dict | None):
        """The lines written and not yet in the song, and the one being written, as they are drawn."""
        shapes = [s for _, s in self.ink_pending if s is not None]
        if d is not None:
            pts = d["points"] if len(d["points"]) > 1 else d["points"] * 2
            shapes.append(cv.Path(elements=[cv.Path.MoveTo(*pts[0])] + [cv.Path.LineTo(*p) for p in pts[1:]],
                                  paint=self.ink_paint(d["box"])))
        live.shapes = shapes
        live.update()

    def ink_written(self, live: cv.Canvas, d: dict):
        """A line written (the pen lifted): kept on the page, into the song when the hand stops (INK_PAUSE)."""
        st = self.settings
        x0, y0, w, h, pdf_index = d["box"]
        k = 1000 / w
        pts = [(min(max(x - x0, 0), w) * k, min(max(y - y0, 0), h) * k) for x, y in d["points"]]
        ink = marks.Ink(pdf_index + 1, st.ink_color, marks.INK_SIZES.get(st.ink_size, 3), marks.ink_points(pts))
        pts = d["points"] if len(d["points"]) > 1 else d["points"] * 2
        self.ink_pending.append((ink, cv.Path(elements=[cv.Path.MoveTo(*pts[0])] + [cv.Path.LineTo(*p) for p in pts[1:]],
                                              paint=self.ink_paint(d["box"]))))
        self.draw_live_ink(live, None)
        self.ink_gen += 1
        self.run(self.commit_ink_later(self.ink_gen))

    async def commit_ink_later(self, gen: int):
        import asyncio
        await asyncio.sleep(INK_PAUSE)
        if gen == self.ink_gen and self.mark_drag is None:
            await self.commit_ink()

    async def commit_ink(self):
        """The lines written by hand into the song, an {ink} line each (one undo step for them all)."""
        pending, self.ink_pending = self.ink_pending, []
        if not pending:
            return
        text = self.docs[0].text
        for ink, _ in pending:
            text = marks.insert(text, marks.directive(ink))[0]
        await self.change_source(text)

    def draw_live_stroke(self, d: dict):
        st = self.settings
        x0, y0, w, h, _ = d["box"]
        width = marks.SIZES.get(st.marker_size, 20) * w / 1000
        color = hex_rgb(marks.COLORS.get(st.marker_color, marks.COLORS["yellow"]))
        # a pass at a time (marks.passes): where the stroke goes back over itself the ink adds up, as it will be drawn
        d["canvas"].shapes = [cv.Path(
            elements=[cv.Path.MoveTo(*part[0])] + [cv.Path.LineTo(*p) for p in part[1:]], paint=ft.Paint(
                color=ft.Colors.with_opacity(LIVE_ALPHA, color), style=ft.PaintingStyle.STROKE, stroke_width=width,
                stroke_cap=ft.StrokeCap.SQUARE, stroke_join=ft.StrokeJoin.ROUND, blend_mode=ft.BlendMode.MULTIPLY,
                anti_alias=True))
            for part in marks.passes(d["points"])]
        d["canvas"].update()

    # ---- the pen's notes: written on the page, rewritten, moved
    def note_boxes(self, boxes) -> list[tuple]:
        """The song's pen notes on the preview's PDF pages: (box of their PDF page, source line, note, its rectangle
        on the screen x, y, w, h)."""
        from modernsheet.fonts import registry
        metrics = registry().load({marks.PEN_FONT})
        out = []
        for line, n in marks.pen_lines(self.docs[0].text):
            box = next((b for b in boxes if b[4] == n.page - 1), None)
            if box is None:
                continue
            x0, y0, w, _, _ = box
            size = n.size * w / 1000
            rows = n.text.split("\n")
            width = max(metrics.stringWidth(r, marks.PEN_FONT, size) for r in rows)
            left, mid = x0 + n.x * w / 1000, y0 + n.y * w / 1000
            out.append((box, line, n, (left, mid - size * 0.65, width, size * (0.3 + marks.PEN_LINE * len(rows)))))
        return out

    def note_at(self, boxes, x: float, y: float, notes: list | None = None):
        """The note under the point (box of its PDF page, source line, note), the last written first."""
        for box, line, n, (l, t, w, h) in reversed(notes if notes is not None else self.note_boxes(boxes)):
            if l - 6 <= x <= l + w + 6 and t - 4 <= y <= t + h + 4:
                return box, line, n
        return None

    def edit_note(self, layer: ft.Stack, index: int, box, line: int | None, note, x: float = 0, y: float = 0):
        """Write on the page: a field where the note goes, in its ink and handwriting, over the note it rewrites (a
        new one where the page was tapped). It is done (finish_note) when the page is tapped beside it or it loses
        the focus; emptied, the note goes."""
        st = self.settings
        x0, y0, w, h, pdf_index = box
        if note is None:
            note = marks.PenNote(pdf_index + 1, st.pen_color, marks.pen_size_of(st.pen_pt),
                                 round((x - x0) * 1000 / w), round((y - y0) * 1000 / w), "")
        left = x0 + note.x * w / 1000
        # no ending when it loses the focus: a click on the pen's inks and sizes changes the note, and goes on
        field = ft.TextField(
            value=note.text, multiline=True, min_lines=1, autofocus=True, left=left - 4,
            width=max(160.0, min(w - (left - x0) + 8, 420.0)), border=ft.InputBorder.NONE, dense=True,
            content_padding=ft.Padding.all(4), bgcolor=ft.Colors.WHITE,       # the note under it hidden
            hint_text=tr("mk.note_hint"))
        self.pen_edit = {"field": field, "layer": layer, "line": line, "note": note, "box": box, "text": note.text,
                         "was": (note.color, note.size)}
        self.style_note_field(self.pen_edit, update=False)
        if line is not None:                         # its ink and size are the pen's while it is rewritten (then back)
            self.pen_edit["pen"] = (st.pen_color, st.pen_pt)
            st.pen_color = note.color if note.color in marks.PEN_COLORS else st.pen_color
            st.pen_pt = max(marks.PEN_PT_RANGE[0], min(marks.PEN_PT_RANGE[1], marks.pen_pt(note.size)))
            self.show_marker_choice()
            self.mark_box.update()
        layer.controls.append(field)
        layer.update()

    def style_note_field(self, d: dict, update: bool = True):
        """The field of the note being written in the note's ink and size, its first line where the note's is."""
        n, field = d["note"], d["field"]
        x0, y0, w, _, _ = d["box"]
        size = n.size * w / 1000
        color = hex_rgb(n.rgb)
        field.top = y0 + n.y * w / 1000 - size * 0.85
        field.cursor_color = color
        field.text_style = ft.TextStyle(font_family=marks.PEN_FONT, size=size, color=color, height=marks.PEN_LINE)
        field.hint_style = ft.TextStyle(font_family=marks.PEN_FONT, size=size, color=ft.Colors.with_opacity(0.4, color))
        if update:
            field.update()

    async def finish_note(self):
        """The note written on the page into the song: a new {pen} line, its line rewritten, or taken away if emptied
        (one undo step)."""
        d, self.pen_edit = self.pen_edit, None
        if d is None:
            return
        if "pen" in d:                               # a note corrected: the pen goes back to its own ink and size
            self.settings.pen_color, self.settings.pen_pt = d["pen"]
            self.show_marker_choice()
            self.mark_box.update()
        text = (d["field"].value or "").strip("\n").rstrip()
        if d["field"] in d["layer"].controls:
            d["layer"].controls.remove(d["field"])
            d["layer"].update()
        n = d["note"]
        if d["line"] is None:
            if text.strip():
                await self.write_mark(marks.pen_directive(marks.PenNote(n.page, n.color, n.size, n.x, n.y, text)))
        elif text != d.get("text", n.text) or (n.color, n.size) != d.get("was", (n.color, n.size)):
            line = marks.pen_directive(marks.PenNote(n.page, n.color, n.size, n.x, n.y, text)) if text.strip() else None
            await self.change_source(marks.replace_line(self.docs[0].text, d["line"], line))

    async def note_done(self):
        """The note written ended by a tap beside it: kept, and Sposta chosen, to put it where it goes."""
        await self.finish_note()
        self.pick_move()
        self.mark_box.update()

    def draw_moved_note(self, d: dict, x: float, y: float):
        """The note being moved, where it would go: its text in its ink and a frame round it."""
        box, line, n = d["note"]
        dx, dy = x - d["from"][0], y - d["from"][1]
        d["to"] = (dx, dy)
        x0, y0, w, _, _ = box
        size = n.size * w / 1000
        left, mid = x0 + n.x * w / 1000 + dx, y0 + n.y * w / 1000 + dy
        color = hex_rgb(n.rgb)
        style = ft.TextStyle(font_family=marks.PEN_FONT, size=size, color=color, height=1.0)
        shapes = [cv.Text(left, mid - size * 0.5 + i * size * marks.PEN_LINE, row, style=style,
                          alignment=ft.Alignment.TOP_LEFT) for i, row in enumerate(n.text.split("\n"))]
        shapes.append(cv.Rect(left - 4, mid - size * 0.65, size * 0.6 * max(len(r) for r in n.text.split("\n")) + 8,
                              size * (0.3 + marks.PEN_LINE * len(n.text.split("\n"))), border_radius=4,
                              paint=ft.Paint(color=color, style=ft.PaintingStyle.STROKE, stroke_width=1)))
        d["canvas"].shapes = shapes
        d["canvas"].update()

    async def move_note(self, d: dict):
        """A note dropped: its line rewritten with the new place (one undo step)."""
        box, line, n = d["note"]
        x0, y0, w, h, _ = box
        k = 1000 / w
        dx, dy = d["to"]
        x = round(min(max(n.x + dx * k, 0), 1000))
        y = round(min(max(n.y + dy * k, 0), h * k))
        if (x, y) != (n.x, n.y):
            moved = marks.PenNote(n.page, n.color, n.size, x, y, n.text)
            await self.change_source(marks.replace_line(self.docs[0].text, line, marks.pen_directive(moved)))

    async def change_source(self, new: str):
        """The song's text changed by the tools: one undo step, the sheet drawn again."""
        text = self.docs[0].text
        if new == text:
            return
        self.docs[0].history.record(text, new, time.monotonic(), group=False)
        self.docs[0].text = new
        self.show_doc()
        self.update_chrome()
        await self.render()

    async def write_mark(self, line: str):
        """A {highlight} or {pen} line into the song, after the others (one undo step); the sheet drawn again."""
        await self.change_source(marks.insert(self.docs[0].text, line)[0])

    async def add_stroke(self, d: dict):
        """A finished drag: the stroke as a {highlight} line of the song (one undo step), the sheet drawn again."""
        st = self.settings
        x0, y0, w, h, pdf_index = d["box"]
        size = marks.SIZES.get(st.marker_size, 20)
        k = 1000 / w
        pts = [(min(max(x - x0, 0), w) * k, min(max(y - y0, 0), h) * k) for x, y in d["points"]]
        if len(pts) < 2:
            return
        mark = marks.Mark(pdf_index + 1, st.marker_color, size, marks.stroke_points(pts, size))
        await self.write_mark(marks.directive(mark))


ERASER_SIZES = {"s": 4, "m": 9, "l": 18}       # px round the eraser's point that it takes, by size
KIND_ICONS = {"eraser": "eraser", "whiteout": "paintbrush"}
SIZE_LEVELS = {"marker": marks.SIZES, "ink": marks.INK_SIZES, "eraser": ERASER_SIZES}   # shown 1, 2, … by − +
SIZE_SETTING = {"marker": "marker_size", "ink": "ink_size", "eraser": "eraser_size"}
INK_PAUSE = 1.2                               # s without writing: what was written by hand goes into the song
UNDO_SIZE = 34                                # undo and redo, a little larger than the groups' buttons (32)
UNDO_LIFT = 7                                 # raised to the middle of the groups' buttons


def dot(rgb) -> ft.Container:
    """An ink's round sample."""
    return ft.Container(width=SWATCH, height=SWATCH, border_radius=SWATCH / 2, bgcolor=hex_rgb(rgb),
                        border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT))


def color_menu(colors: dict, key: str, pick) -> ft.PopupMenuButton:
    """A tool's inks as a drop-down: the one in use with a chevron, the menu listing them with their names
    (show_color)."""
    return ft.PopupMenuButton(
        tooltip=tr("mk.color_tip"), menu_position=ft.PopupMenuPosition.UNDER,
        content=ft.Container(height=32, border_radius=6, padding=ft.Padding.only(left=4, right=2),
                             content=ft.Row(tight=True, spacing=2, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                            controls=[dot((1, 1, 1)),
                                                      ic.icon("chevron-down", 16, ft.Colors.ON_SURFACE_VARIANT)])),
        items=[ft.PopupMenuItem(content=ft.Row(spacing=10, controls=[dot(rgb), ft.Text(tr(f"{key}.{name}"), size=14)]),
                                on_click=lambda e, n=name: pick(n)) for name, rgb in colors.items()])


def kind_menu(pick) -> ft.PopupMenuButton:
    """The eraser's kinds as a drop-down, its tool button: the icon of the one in use with a chevron, the menu with
    their icons and names (picking one is picking the eraser)."""
    return ft.PopupMenuButton(
        tooltip=tr("mk.kind_tip"), menu_position=ft.PopupMenuPosition.UNDER,
        content=ft.Container(height=32, border_radius=6, padding=ft.Padding.only(left=4, right=2),
                             content=ft.Row(tight=True, spacing=2, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                            controls=[ic.icon("eraser", ic.SMALL + 4, ft.Colors.PRIMARY),
                                                      ic.icon("chevron-down", 16, ft.Colors.ON_SURFACE_VARIANT)])),
        items=[ft.PopupMenuItem(content=ft.Row(spacing=10, controls=[ic.icon(icon, ic.SMALL + 2, ft.Colors.PRIMARY),
                                                                    ft.Text(tr(f"mk.kind.{kind}"), size=14)]),
                                on_click=lambda e, k=kind: pick(k)) for kind, icon in KIND_ICONS.items()])


def show_color(menu: ft.PopupMenuButton, colors: dict, name: str):
    """The drop-down shows the ink in use."""
    menu.content.content.controls[0].bgcolor = hex_rgb(colors.get(name, next(iter(colors.values()))))


def mark_group(title: str, controls: list[ft.Control]) -> ft.Container:
    """A titled box of a tool's buttons, as the visual editors' (note_editor.tool_group) but tighter."""
    return ft.Container(
        bgcolor=ft.Colors.with_opacity(0.045, ft.Colors.ON_SURFACE), border_radius=10,
        padding=ft.Padding.only(left=6, right=6, top=5, bottom=8),
        content=ft.Column(tight=True, spacing=4, controls=[
            ft.Container(height=12, padding=ft.Padding.only(left=2), content=ft.Text(
                title.upper(), size=10, weight=ft.FontWeight.W_700, color=ft.Colors.ON_SURFACE_VARIANT)),
            ft.Row(tight=True, spacing=2, controls=controls)]))


def choice_box(tip: str, on_click, content: ft.Control, width: float | None = 32) -> ft.Container:
    """A button of the tools that is chosen or not (mark_choice)."""
    # without a width: as wide as its content (an alignment would stretch it to the row)
    return ft.Container(width=width, height=32, border_radius=6, tooltip=tip, on_click=on_click, content=content,
                        alignment=ft.Alignment.CENTER if width else None,
                        padding=ft.Padding.symmetric(horizontal=0 if width else 8, vertical=0 if width else 6))


def stepper(kind: str, less, more) -> ft.Row:
    """A size shown as a number, moved only with − and + beside it (show_step)."""
    def end(name, tip, on_click):
        return choice_box(tr(tip), on_click, ic.icon(name, ic.SMALL, ft.Colors.PRIMARY), width=22)
    return ft.Row(tight=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
        end("minus", f"mk.less.{kind}", less),
        ft.Text("", size=14, width=20, text_align=ft.TextAlign.CENTER, weight=ft.FontWeight.W_600,
                color=ft.Colors.PRIMARY),
        end("plus", f"mk.more.{kind}", more)])


def show_step(row: ft.Row, value: str, less: bool, more: bool):
    """The stepper's number, and − or + dimmed where the size can go no further."""
    minus, text, plus = row.controls
    text.value = value
    minus.opacity, plus.opacity = (1.0 if less else 0.35), (1.0 if more else 0.35)


def mark_choice(box: ft.Container, on: bool):
    box.bgcolor = ft.Colors.with_opacity(0.15, ft.Colors.PRIMARY) if on else None


def hex_rgb(rgb) -> str:
    return "#%02x%02x%02x" % tuple(round(v * 255) for v in rgb)
