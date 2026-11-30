"""The app's visual chord editor (SPEC §8.2, experimental): a dialog that draws the section at the caret in
large and edits its chord bars with the keyboard or a palette of buttons; Apply writes the changed rows
back into the song source as one undo step. The model and its operations are in
modernsheet/chords_edit.py (no UI there); this module is only the dialog.
"""
from __future__ import annotations

import asyncio
import re

import flet as ft
import flet.canvas as cv

from modernsheet import chords_edit as ce
from modernsheet import ui_icons as ic
from modernsheet.flet_view import page_shapes
from modernsheet.fonts import registry
from modernsheet.i18n import tr
from modernsheet.layout import FragmentLayout
from modernsheet.screen import screen_hits
from modernsheet.theory import note_name
from note_editor import experimental_badge

SCALE = 1.35
MIN_SCALE = 0.9
RESERVED = 450                   # px of the dialog that are not the sheet (title, palette, fields, buttons)
SELECT = "#1E6FD9"
QUALITIES = ["", "m", "7", "maj7", "m7", "m7b5", "dim", "dim7", "aug", "sus4", "6", "m6", "9", "7b9", "13"]
DURATIONS = [None, "0.5", "1", "1.5", "2", "3", "4"]
NAME_RE = re.compile(r"^([A-G][#b]?)(.*?)(/[A-G][#b]?)?$")


def split_name(name: str) -> tuple[str, str, str]:
    """root, quality, /bass of a chord name ("" parts when absent; the whole name as quality if not a chord)."""
    m = NAME_RE.match(name or "")
    return (m.group(1), m.group(2), m.group(3) or "") if m else ("", name or "", "")


class ChordDialog:
    """One editing session of a section's chords. `await run()` returns the new section text, or None."""

    def __init__(self, page: ft.Page, section: ce.Section, opts: dict, bar: int = 0):
        self.page = page
        self.ed = ce.Editor(section, bar)
        self.opts = opts
        self.names = opts.get("note_names", "letters")
        self.typing = False
        self.changed = False
        self.message = ""
        self.hits: list[tuple] = []
        self.fut: asyncio.Future | None = None
        self.width = max(320, min(1000, (page.width or 900) - 120))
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

        def field(label, width, on_submit):
            return ft.TextField(label=label, dense=True, width=width, autocorrect=False, smart_quotes_type=False,
                                smart_dashes_type=False, on_focus=self.focus_in, on_blur=self.focus_out,
                                on_submit=on_submit)
        self.name = field(tr("ced.name"), 150, lambda e: self.do(lambda: self.ed.set_name(e.control.value)))
        self.note = field(tr("ced.note"), 150, lambda e: self.do(lambda: self.ed.set_note(e.control.value)))
        self.lyric = field(tr("ced.lyric"), 220, lambda e: self.do(lambda: self.ed.set_lyric(e.control.value)))
        self.dur_buttons: dict[str | None, ft.Control] = {}
        self.mark_buttons: dict[str, ft.Control] = {}

    def focus_in(self, e):
        self.typing = True

    def focus_out(self, e):
        self.typing = False

    # ---- drawing
    def draw(self):
        sec = self.ed.sec
        avail = max(150.0, (self.page.height or 800) - RESERVED)
        scale = SCALE
        for _ in range(3):                      # smaller until the sheet fits without scrolling (not below MIN_SCALE)
            wpt = self.width / scale
            lay = FragmentLayout(sec.song, width=wpt, theme=self.opts.get("theme", "realbook"),
                                 chord_symbols=self.opts.get("chord_symbols", "text"), note_names=self.names,
                                 bars_per_line=self.opts.get("bars_per_line", 4), bar_width=self.opts.get("bar_width", "uniform"),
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
            line, j = sec.bars[b] if b < len(sec.bars) else (0, -1)
            row = sec.rows.get(line)
            locked = row is None or j < 0 or row.kind == "locked"
            if locked or self.ed.fill(b):
                shapes.append(cv.Rect(x, y - 6, w, hh + 12, border_radius=4, paint=ft.Paint(
                    color=ft.Colors.with_opacity(0.10 if locked else 0.15,
                                                 ft.Colors.BLUE_GREY if locked else ft.Colors.ORANGE),
                    style=ft.PaintingStyle.FILL)))
        if b := bars.get(self.ed.cur.bar):
            bx, by, _, bh = b
            chords = {s: (x, y, w, hh) for kind, bb, s, x, y, w, hh in self.hits
                      if kind == "chord" and bb == self.ed.cur.bar}
            cur = self.ed.current_pos()
            if cur and cur[1] in chords:
                x, y, w, hh = chords[cur[1]]
                shapes.append(cv.Rect(x, y, w, hh, border_radius=4, paint=ft.Paint(
                    color=ft.Colors.with_opacity(0.18, SELECT), style=ft.PaintingStyle.FILL)))
                cx = x + w + 1
            else:
                cx = bx + 8
            shapes.append(cv.Line(cx, by - 4, cx, by + bh + 4, paint=ft.Paint(
                color=SELECT, stroke_width=2, style=ft.PaintingStyle.STROKE)))
        self.overlay.shapes = shapes
        k = self.ed.cur.bar
        msg = tr("ced.status", bar=k + 1, bars=len(sec.bars), label=sec.label)
        if self.message:
            msg += "  ·  " + self.message
        elif k < len(sec.bars) and self.ed.fill(k):
            msg += "  ·  " + tr("ced.long")
        self.status.value = msg
        self.status.color = ft.Colors.ORANGE_900 if (self.message or self.ed.fill(k)) else ft.Colors.BLUE_GREY_700
        it = self.ed.current()
        c = it.chord if it else None
        self.name.value = c.name if c else ""
        self.note.value = c.note if c else ""
        self.lyric.value = it.text.strip() if it else ""
        for f in (self.name, self.note, self.lyric):
            f.disabled = c is None
        for d, btn in self.dur_buttons.items():
            on = (c.dur if c else self.ed.dur) == d
            btn.bgcolor = ft.Colors.with_opacity(0.15, SELECT) if on else None
        for m, btn in self.mark_buttons.items():
            v = getattr(c, m) if c else False
            btn.bgcolor = ft.Colors.with_opacity(0.15, SELECT) if v else None

    def history_buttons(self):
        """Undo / redo in the title, enabled when there is something to undo / redo."""
        ic.set_enabled(self.undo_btn, bool(self.ed.history))
        ic.set_enabled(self.redo_btn, bool(self.ed.future))

    def refresh(self):
        self.draw()
        self.history_buttons()
        self.page.update()

    def do(self, action):
        self.message = ""
        try:
            action()
        except ce.Locked as err:
            self.message = tr("ced.locked", what=str(err))
        self.refresh()

    # ---- chord names from the palette
    def with_quality(self, q: str):
        it = self.ed.current()
        if not it:
            return
        root, _, bass = split_name(it.chord.name)
        if root:
            self.ed.set_name(root + q + bass)

    def accidental(self, acc: str):
        it = self.ed.current()
        if not it:
            return
        root, q, bass = split_name(it.chord.name)
        if root:
            base = root[0]
            self.ed.set_name((base if root[1:] == acc else base + acc) + q + bass)

    def new_chord(self, letter: str):
        """A new chord on this root, then the name field to type the rest (m7, /E…), confirmed with Enter."""
        self.do(lambda: self.ed.insert(letter))
        if self.ed.current():
            async def focus():
                await self.name.focus()
                self.name.selection = ft.TextSelection(base_offset=len(self.name.value or ""),
                                                       extent_offset=len(self.name.value or ""))
                self.page.update()
            self.page.run_task(focus)

    # ---- clicks
    def tap(self, e: ft.TapEvent):
        x, y = e.local_position.x, e.local_position.y
        best = None
        for kind, b, s, hx, hy, w, h in self.hits:
            if kind == "chord" and hx - 4 <= x <= hx + w + 4 and hy - 10 <= y <= hy + h + 10:
                d = abs(x - (hx + w / 2))
                if best is None or d < best[0]:
                    best = (d, b, s)
        if best:
            self.ed.select(best[1], best[2])
        else:
            for kind, b, s, hx, hy, w, h in self.hits:
                if kind == "bar" and hx <= x <= hx + w and hy - 24 <= y <= hy + h + 24 and b < len(self.ed.sec.bars):
                    left = [ss for kk, bb, ss, hx2, *_ in self.hits if kk == "chord" and bb == b and hx2 < x]
                    self.ed.cur = ce.Cursor(b, min(max(left) + 1 if left else 0, self.ed.count(b)))
                    break
        self.message = ""
        self.refresh()

    # ---- keyboard
    def key(self, e: ft.KeyboardEvent) -> bool:
        if self.typing:
            return False
        k = e.key
        up = k.upper() if len(k) == 1 else k
        ed = self.ed
        if e.meta or e.ctrl:
            if up == "Z" or (up == "Y" and e.ctrl):
                self.do(ed.redo if e.shift or up == "Y" else ed.undo)
                return True
            return False
        if len(up) == 1 and up in "ABCDEFG" and not e.shift:
            self.new_chord(up)
            return True
        acts = {"Arrow Left": ed.left, "Arrow Right": ed.right, "Home": ed.home, "End": ed.end,
                "Backspace": ed.backspace, "Delete": ed.delete, "Enter": ed.add_bar,
                "0": lambda: ed.set_duration(None)}
        if up in "123456789" and len(up) == 1:
            self.do(lambda: ed.set_duration(up))
            return True
        if up in acts:
            self.do(acts[up])
            return True
        return False

    # ---- the dialog
    def palette(self) -> ft.Control:
        ed = self.ed

        def btn(label, tip, action, width=None, size=14, store=None, key=None):
            b = ft.Container(
                content=ft.Text(label, size=size, weight=ft.FontWeight.W_500, text_align=ft.TextAlign.CENTER),
                width=width, height=34, border_radius=6, alignment=ft.Alignment.CENTER if width else None,
                padding=ft.Padding.symmetric(horizontal=0 if width else 10, vertical=0 if width else 6),
                border=ft.Border.all(1, ft.Colors.with_opacity(0.25, ft.Colors.ON_SURFACE)),
                tooltip=tip, ink=True, on_click=lambda e: self.do(action))
            if store is not None:
                store[key] = b
            return b

        roots = [ft.Container(
            content=ft.Text(note_name(s, self.names), size=14, weight=ft.FontWeight.W_600, text_align=ft.TextAlign.CENTER),
            width=44 if self.names == "letters" else 50, height=34, border_radius=6, alignment=ft.Alignment.CENTER,
            border=ft.Border.all(1, ft.Colors.with_opacity(0.25, ft.Colors.ON_SURFACE)),
            tooltip=tr("ced.k_root", k=s), ink=True, on_click=lambda e, s=s: self.new_chord(s)) for s in "CDEFGAB"]
        quals = [btn(q or tr("ced.major"), tr("ced.k_quality"), (lambda q=q: self.with_quality(q))) for q in QUALITIES]
        durs = [btn(tr("ced.auto") if d is None else d.replace("0.5", "½").replace(".5", "½"),
                    tr("ced.k_auto") if d is None else tr("ced.k_dur", k=d),
                    (lambda d=d: ed.set_duration(d)), width=None if d is None else 46, store=self.dur_buttons, key=d)
                for d in DURATIONS]
        marks = [btn(tr(f"ced.{m}"), tr(f"ced.{m}_tip"), (lambda m=m: ed.toggle(m)), store=self.mark_buttons, key=m)
                 for m in ("optional", "push", "tie", "strokes", "fermata", "diamond")]
        return ft.Column(tight=True, spacing=8, controls=[
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=roots + [
                btn("♯", tr("ced.sharp"), lambda: self.accidental("#"), width=40, size=20),
                btn("♭", tr("ced.flat"), lambda: self.accidental("b"), width=40, size=20),
                btn("/", tr("ced.stop"), lambda: ed.insert("/"), width=40),
                btn("%", tr("ced.repeat_chord"), lambda: ed.insert("%"), width=40)]),
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=quals),
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=[
                ft.Text(tr("ced.duration"), size=12, color=ft.Colors.BLUE_GREY_600)] + durs + marks),
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=[
                btn("←", tr("ned.k_left"), ed.left, width=40),
                btn("→", tr("ned.k_right"), ed.right, width=40),
                btn("⌫", tr("ced.k_delete"), ed.backspace, width=40),
                btn(tr("ned.add_bar"), tr("ned.k_add_bar"), ed.add_bar),
                btn(tr("ced.copy_bar"), tr("ced.copy_bar_tip"), lambda: ed.add_bar(copy_current=True)),
                btn(tr("ned.del_bar"), tr("ned.del_bar_tip"), ed.delete_bar),
                btn("|:", tr("ced.repeat_start"), ed.repeat_start, width=44),
                btn(":|", tr("ced.repeat_end"), ed.repeat_end, width=44),
                btn("||", tr("ced.double_bar"), ed.double_bar, width=44),
                ]),
            ft.Row(spacing=10, wrap=True, vertical_alignment=ft.CrossAxisAlignment.END, controls=[
                self.name, self.note, self.lyric,
                ft.Text(tr("ced.fields_help"), size=11, color=ft.Colors.BLUE_GREY_500, width=260)]),
        ])

    async def run(self) -> str | None:
        self.fut = asyncio.get_running_loop().create_future()

        def done(ok: bool):
            self.page.pop_dialog()
            if not self.fut.done():
                self.fut.set_result(ok)

        palette = self.palette()
        self.original = self.ed.sec.text()
        self.draw()
        self.history_buttons()
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("list-music", 22, ft.Colors.PRIMARY), ft.Text(tr("ced.title", label=self.ed.sec.label)),
                experimental_badge(), ft.Container(expand=True), self.undo_btn, self.redo_btn]),
            content=ft.Container(width=self.width, content=ft.Column(
                tight=True, spacing=10, scroll=ft.ScrollMode.AUTO, controls=[
                    self.sheet_box, self.status, palette])),
            actions=[ft.TextButton(tr("cancel"), on_click=lambda e: done(False)),
                     ft.FilledButton(tr("ned.apply"), on_click=lambda e: done(True))]))
        self.page.update()
        ok = await self.fut
        new = self.ed.sec.text()
        return new if ok and new != self.original else None
