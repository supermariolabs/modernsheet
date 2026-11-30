"""The app's visual note editor (SPEC §2.12c): a dialog that draws one {start_of_notes} block in large
and edits it with the keyboard (as in notation software) or with a palette of buttons; Apply writes the
block back into the song source as one undo step. The model and its operations are in
modernsheet/notes_edit.py (no UI there); this module is only the dialog.
"""
from __future__ import annotations

import asyncio

import flet as ft
import flet.canvas as cv

from modernsheet import notes_edit as ne
from modernsheet import parse
from modernsheet import ui_icons as ic
from modernsheet.flet_view import page_shapes
from modernsheet.fonts import registry
from modernsheet.i18n import tr
from modernsheet.layout import FragmentLayout
from modernsheet.screen import screen_hits
from modernsheet.theory import note_name

SCALE = 1.45                     # pixels per point: the notes drawn larger than in the preview
MIN_SCALE = 0.9
RESERVED = 400                   # px of the dialog that are not the sheet (title, palette, fields, buttons)
SELECT = "#1E6FD9"
FIGS = [(1, "1"), (2, "2"), (4, "4"), (8, "8"), (16, "6"), (32, "3")]   # figure, key
DIGIT_FIG = {k: f for f, k in FIGS}


def experimental_badge(size: int = 11) -> ft.Control:
    """The "experimental" label of the note editor (its button and its dialog)."""
    return ft.Container(
        bgcolor=ft.Colors.AMBER_700, border_radius=4, padding=ft.Padding.symmetric(horizontal=6, vertical=1),
        content=ft.Text(tr("ned.experimental"), size=size, color=ft.Colors.WHITE, weight=ft.FontWeight.W_600))


class NoteDialog:
    """One editing session of a notes block. `await run()` returns the new block text, or None."""

    def __init__(self, page: ft.Page, block: ne.Block, opts: dict):
        self.page = page
        self.ed = ne.Editor(block)
        self.opts = opts
        self.names = opts.get("note_names", "letters")
        self.typing = False                       # a text field of the dialog has the focus
        self.changed = False
        self.fut: asyncio.Future | None = None
        self.hits: list[tuple] = []
        self.width = max(320, min(980, (page.width or 900) - 120))
        self.sheet = cv.Canvas(width=self.width, height=120)
        self.overlay = cv.Canvas(width=self.width, height=120)
        self.sheet_box = ft.Container(
            bgcolor=ft.Colors.WHITE, border_radius=6, width=self.width,
            border=ft.Border.all(1, ft.Colors.with_opacity(0.15, ft.Colors.BLACK)),
            content=ft.Column(scroll=ft.ScrollMode.AUTO, spacing=0, controls=[
                ft.GestureDetector(on_tap_down=self.tap, mouse_cursor=ft.MouseCursor.CLICK,
                                   content=ft.Stack([self.sheet, self.overlay]))]))
        self.status = ft.Text("", size=12)
        self.undo_btn = ic.button("undo-2", tr("ned.k_undo"), lambda e: self.do(self.ed.undo))
        self.redo_btn = ic.button("redo-2", tr("ned.k_redo"), lambda e: self.do(self.ed.redo))
        self.chord = ft.TextField(label=tr("ned.chord"), dense=True, width=150, autocorrect=False,
                                  smart_quotes_type=False, smart_dashes_type=False,
                                  on_focus=self.focus_in, on_blur=self.focus_out,
                                  on_submit=lambda e: self.do(lambda: self.ed.set_chord(e.control.value)))
        self.lyric = ft.TextField(label=tr("ned.lyric"), dense=True, width=150, autocorrect=False,
                                  smart_quotes_type=False, smart_dashes_type=False,
                                  on_focus=self.focus_in, on_blur=self.focus_out,
                                  on_submit=lambda e: self.do(lambda: self.ed.set_lyric(e.control.value)))
        self.fig_buttons: dict[int, ft.Control] = {}

    # ---- text fields take the keys while they have the focus
    def focus_in(self, e):
        self.typing = True

    def focus_out(self, e):
        self.typing = False

    # ---- drawing
    def draw(self):
        """Lay out the block alone, draw it, then the overlay: current note, caret, bars that do not
        fill their time signature."""
        block = self.ed.block
        song = parse(block.preview_source())
        wpt = self.width / SCALE
        bpl = max(1, min(4, int(wpt // 150)))
        avail = max(150.0, (self.page.height or 800) - RESERVED)
        scale = SCALE
        for _ in range(3):                      # smaller until the sheet fits without scrolling (not below MIN_SCALE)
            wpt = self.width / scale
            lay = FragmentLayout(song, width=wpt, bars_per_line=bpl, theme=self.opts.get("theme", "realbook"),
                                 chord_symbols=self.opts.get("chord_symbols", "text"), note_names=self.names,
                                 notation="staff", notation_force=True)
            dl = lay.run()
            if lay.used * scale <= avail or scale <= MIN_SCALE:
                break
            scale = max(MIN_SCALE, scale * avail / (lay.used * scale) * 0.98)
        h = max(80.0, lay.used * scale)
        metrics = registry(self.opts.get("theme", "realbook"))
        self.sheet.shapes = page_shapes(dl, 0, metrics, scale)
        self.hits = screen_hits(dl, 0, scale)
        for c in (self.sheet, self.overlay):
            c.height = h
        self.sheet_box.height = min(h + 2, avail)        # scrolls only if even MIN_SCALE does not fit
        shapes = []
        bars = {b: (x, y, w, hh) for kind, b, _, x, y, w, hh in self.hits if kind == "bar"}
        for b, (x, y, w, hh) in bars.items():
            if b < len(block.measures) and block.fill(b):
                shapes.append(cv.Rect(x, y - 6, w, hh + 12, border_radius=4, paint=ft.Paint(
                    color=ft.Colors.with_opacity(0.13, ft.Colors.ORANGE), style=ft.PaintingStyle.FILL)))
        cur = self.ed.current_pos()
        if b := bars.get(self.ed.cur.bar):
            bx, by, _, bh = b
            notes = {s: (x, y, w, hh) for kind, bb, s, x, y, w, hh in self.hits
                     if kind == "note" and bb == self.ed.cur.bar}
            if cur and cur[1] in notes:
                x, y, w, hh = notes[cur[1]]
                shapes.append(cv.Rect(x, y, w, hh, border_radius=4, paint=ft.Paint(
                    color=ft.Colors.with_opacity(0.18, SELECT), style=ft.PaintingStyle.FILL)))
                cx = x + w + 2
            else:
                cx = bx + 9
            shapes.append(cv.Line(cx, by - 4, cx, by + bh + 4, paint=ft.Paint(
                color=SELECT, stroke_width=2, style=ft.PaintingStyle.STROKE)))
        self.overlay.shapes = shapes
        # the status line: where the cursor is, how full its bar is
        m = self.ed.cur.bar
        beats, need = block.beats_of(m), block.bar_beats
        q = lambda x: f"{float(x) * block.den / 4:g}"            # in the unit of the time signature
        fill = block.fill(m)
        self.status.value = tr("ned.status", bar=m + 1, bars=len(block.measures), beats=q(beats), need=q(need),
                               den=block.den) + ("" if not fill else "  ·  " + tr("ned.short" if fill < 0 else "ned.long"))
        self.status.color = ft.Colors.ORANGE_900 if fill else ft.Colors.BLUE_GREY_700
        ev = self.ed.current()
        self.chord.value = (ev.chord or "") if ev else ""
        self.lyric.value = (ev.lyric or "") if ev else ""
        self.chord.disabled = self.lyric.disabled = ev is None
        for f, btn in self.fig_buttons.items():
            on = (ev.fig if ev and not ev.bar_rest else self.ed.fig) == f
            btn.bgcolor = ft.Colors.with_opacity(0.15, SELECT) if on else None

    def history_buttons(self):
        """Undo / redo in the title, enabled when there is something to undo / redo."""
        ic.set_enabled(self.undo_btn, bool(self.ed.history))
        ic.set_enabled(self.redo_btn, bool(self.ed.future))

    def refresh(self):
        self.draw()
        self.history_buttons()
        self.page.update()

    def do(self, action):
        action()
        self.refresh()

    # ---- clicks on the sheet
    def tap(self, e: ft.TapEvent):
        x, y = e.local_position.x, e.local_position.y
        best = None
        for kind, b, s, hx, hy, w, h in self.hits:
            if kind == "note" and hx - 4 <= x <= hx + w + 4 and hy - 8 <= y <= hy + h + 8:
                d = abs(x - (hx + w / 2))
                if best is None or d < best[0]:
                    best = (d, b, s)
        if best:
            self.ed.select(best[1], best[2])
        else:
            for kind, b, s, hx, hy, w, h in self.hits:
                if kind == "bar" and hx <= x <= hx + w and hy - 20 <= y <= hy + h + 20 \
                        and b < len(self.ed.block.measures):
                    # a click in a bar but not on a note: the cursor goes before the first note to its right
                    evs = [(ss, hx2) for kk, bb, ss, hx2, *_ in self.hits if kk == "note" and bb == b]
                    after = [ss for ss, hx2 in evs if hx2 > x]
                    self.ed.cur = ne.Cursor(b, min(after) if after else len(self.ed.block.measures[b].events))
                    break
        self.refresh()

    # ---- keyboard (called by the app's on_key while the dialog is open)
    def key(self, e: ft.KeyboardEvent) -> bool:
        if self.typing:
            return False
        k = e.key
        up = k.upper() if len(k) == 1 else k
        ed = self.ed
        if (e.meta or e.ctrl):
            if up == "Z" or (up == "Y" and e.ctrl):
                self.do(ed.redo if e.shift or up == "Y" else ed.undo)
                return True
            return False
        acts = {
            "Arrow Left": ed.left, "Arrow Right": ed.right, "Home": ed.home, "End": ed.end,
            "Backspace": ed.backspace, "Delete": ed.delete, "Enter": ed.add_bar,
            "Arrow Up": lambda: ed.step(7 if e.shift else 1), "Arrow Down": lambda: ed.step(-7 if e.shift else -1),
            ".": ed.dot, "Period": ed.dot, "L": ed.toggle_tie,
            "+": lambda: ed.accidental(1), "=": lambda: ed.accidental(1), "#": lambda: ed.accidental(1),
            "-": lambda: ed.accidental(-1), "Minus": lambda: ed.accidental(-1),
            "0": lambda: ed.accidental(0), "N": lambda: ed.accidental(0),
            "R": lambda: ed.rest(bar=e.shift),
        }
        if up in "ABCDEFG" and len(up) == 1:
            self.do(lambda: ed.add_head(up) if e.shift else ed.note(up))
            return True
        if up == "3" and e.shift:                 # # on many keyboards
            self.do(lambda: ed.accidental(1))
            return True
        if up in DIGIT_FIG:
            self.do(lambda: ed.duration(DIGIT_FIG[up]))
            return True
        if up in acts:
            self.do(acts[up])
            return True
        return False

    # ---- the dialog
    def palette(self) -> ft.Control:
        ed = self.ed

        def btn(label, tip, action, width=None, size=14):
            return ft.Container(
                content=ft.Text(label, size=size, weight=ft.FontWeight.W_500, text_align=ft.TextAlign.CENTER),
                width=width, height=34, border_radius=6, alignment=ft.Alignment.CENTER if width else None,
                padding=ft.Padding.symmetric(horizontal=0 if width else 12, vertical=0 if width else 6),
                border=ft.Border.all(1, ft.Colors.with_opacity(0.25, ft.Colors.ON_SURFACE)),
                tooltip=tip, ink=True, on_click=lambda e: self.do(action))

        notes = [btn(note_name(s, self.names), tr("ned.k_note", k=s), (lambda s=s: ed.note(s)), width=44 if
                     self.names == "letters" else 50) for s in "CDEFGAB"]
        figs = []
        for f, k in FIGS:
            b = btn(f"1/{f}" if f > 1 else "1", tr("ned.k_fig", k=k), (lambda f=f: ed.duration(f)), width=54)
            self.fig_buttons[f] = b
            figs.append(b)
        rows = [
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=notes + [
                btn(tr("ned.rest"), tr("ned.k_rest"), lambda: ed.rest()),
                btn(tr("ned.bar_rest"), tr("ned.k_bar_rest"), lambda: ed.rest(bar=True))]),
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=figs + [
                btn("·", tr("ned.k_dot"), ed.dot, width=40),
                btn(tr("ned.tie"), tr("ned.k_tie"), ed.toggle_tie)]),
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=[
                btn("♯", tr("ned.k_sharp"), lambda: ed.accidental(1), width=40, size=20),
                btn("♭", tr("ned.k_flat"), lambda: ed.accidental(-1), width=40, size=20),
                btn("♮", tr("ned.k_natural"), lambda: ed.accidental(0), width=40, size=20),
                btn("↑", tr("ned.k_up"), lambda: ed.step(1), width=40),
                btn("↓", tr("ned.k_down"), lambda: ed.step(-1), width=40),
                btn("8va ↑", tr("ned.k_oct_up"), lambda: ed.step(7)),
                btn("8va ↓", tr("ned.k_oct_down"), lambda: ed.step(-7)),
                btn("←", tr("ned.k_left"), ed.left, width=40),
                btn("→", tr("ned.k_right"), ed.right, width=40),
                btn("⌫", tr("ned.k_delete"), ed.backspace, width=40),
                btn(tr("ned.add_bar"), tr("ned.k_add_bar"), ed.add_bar),
                btn(tr("ned.del_bar"), tr("ned.del_bar_tip"), ed.delete_bar),
                ]),
            ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.END, controls=[
                self.chord, self.lyric,
                ft.Text(tr("ned.fields_help"), size=11, color=ft.Colors.BLUE_GREY_500, expand=True)]),
        ]
        return ft.Column(tight=True, spacing=8, controls=rows)

    async def run(self) -> str | None:
        self.fut = asyncio.get_running_loop().create_future()

        def done(ok: bool):
            self.page.pop_dialog()
            if not self.fut.done():
                self.fut.set_result(ok)

        palette = self.palette()
        self.original = self.ed.block.write()
        self.draw()
        self.history_buttons()
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("music", 22, ft.Colors.PRIMARY), ft.Text(tr("ned.title")), experimental_badge(), ft.Container(expand=True), self.undo_btn, self.redo_btn]),
            content=ft.Container(width=self.width, content=ft.Column(
                tight=True, spacing=10, scroll=ft.ScrollMode.AUTO, controls=[
                    self.sheet_box, self.status, palette])),
            actions=[ft.TextButton(tr("cancel"), on_click=lambda e: done(False)),
                     ft.FilledButton(tr("ned.apply"), on_click=lambda e: done(True))]))
        self.page.update()
        ok = await self.fut
        new = self.ed.block.write()
        return new if ok and new != self.original else None
