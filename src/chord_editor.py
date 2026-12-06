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
from modernsheet import report
from modernsheet import ui_icons as ic
from modernsheet.flet_view import page_shapes
from modernsheet.fonts import registry
from modernsheet.i18n import tr
from modernsheet.screen import screen_hits
from modernsheet.theory import note_name
from note_editor import (GLYPHS, PAGE_ROWS, SCALE, Live, Pager, editor_actions, experimental_badge, paged_layout,
                         palette_layout, show_clear, text_field, tool, tool_group)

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

    def __init__(self, page: ft.Page, section: ce.Section, opts: dict, bar: int = 0, host=None):
        self.page = page
        self.host = host                          # the visual editor of a section (visual_editor.py), or None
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
        self.status = ft.Text("", size=12, expand=True)
        self.first, self.rows, self.bar_rows = 0, 0, {}          # page shown: its first row (paged_layout)
        self.pager = Pager(self.turn)
        self.undo_btn = ic.button("undo-2", tr("ned.k_undo"), lambda e: self.do(self.ed.undo))
        self.redo_btn = ic.button("redo-2", tr("ned.k_redo"), lambda e: self.do(self.ed.redo))

        # the X of the name deletes the chord; those of annotation and lyrics clear them
        self.name = text_field(self, tr("ced.name"), 150,
                               lambda v: self.ed.set_name(v) if v.strip() else self.ed.backspace())
        self.note = text_field(self, tr("ced.note"), 150, lambda v: self.ed.set_note(v))
        self.lyric = text_field(self, tr("ced.lyric"), 220, lambda v: self.ed.set_lyric(v))
        self.dur_buttons: dict[str | None, ft.Control] = {}
        self.mark_buttons: dict[str, ft.Control] = {}

    def focus_in(self, e):
        self.typing = True

    def focus_out(self, e):
        self.typing = False

    # ---- drawing
    def draw(self):
        sec = self.ed.sec
        scale = SCALE
        lay, dl, self.first = paged_layout(sec.song, self.width, self.opts, self.first, self.ed.cur.bar)
        self.rows, self.bar_rows = lay.row_count, lay.bar_rows
        self.pager.update(self.first, self.rows)
        h = max(80.0, max(lay.used, lay.max_used) * scale)    # the same on every page: the palette never moves
        metrics = registry(self.opts.get("theme", "realbook"))
        self.sheet.shapes = page_shapes(dl, 0, metrics, scale)
        self.hits = screen_hits(dl, 0, scale)
        for c in (self.sheet, self.overlay):
            c.height = h
        self.sheet_box.height = h + 2
        self.draw_overlay()

    def draw_overlay(self):
        """Over the drawn sheet (self.hits): bars that cannot be changed or are too long, the current chord, the
        caret; then the status line and the fields."""
        sec = self.ed.sec
        shapes = []
        bars = {b: (x, y, w, hh) for kind, b, _, x, y, w, hh in self.hits if kind == "bar"}
        for b, (x, y, w, hh) in bars.items():
            line, j = sec.bars[b] if b < len(sec.bars) else (0, -1)
            row = sec.rows.get(line)
            if row is None and self.host is not None:
                continue                        # in the visual editor, bars of notes are edited as notes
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
        show_clear(self.name, self.note, self.lyric)
        for d, btn in self.dur_buttons.items():
            on = (c.dur if c else self.ed.dur) == d
            btn.bgcolor = ft.Colors.with_opacity(0.15, SELECT) if on else ft.Colors.SURFACE
        for m, btn in self.mark_buttons.items():
            v = getattr(c, m) if c else False
            btn.bgcolor = ft.Colors.with_opacity(0.15, SELECT) if v else ft.Colors.SURFACE

    def turn(self, step: int):
        """Previous / next page of the sheet: the cursor goes to the start of its first bar."""
        first = self.first + step * PAGE_ROWS
        if not 0 <= first < max(self.rows, 1):
            return
        bars = sorted(k for k, r in self.bar_rows.items() if r == first)
        if bars:
            self.ed.cur = type(self.ed.cur)(bars[0], 0)
        self.first = first
        self.refresh()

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
        except Exception as err:               # noqa: BLE001 — an editing bug: said, remembered, the dialog stays usable
            report.remember(err)
            self.message = tr("ved.action_failed", err=f"{type(err).__name__}: {err}")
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
        """A root (button or key A–G) acts on what is chosen (SPEC §8.2): a chord gets this root, keeping its quality,
        bass and duration; a symbol or a stop ([_] [/] [%] N.C.) becomes a chord on it. With nothing chosen, or in a
        format-1 song (which has no [_] to make room with), a new chord after the cursor, then the name field to
        type the rest (m7, /E…), confirmed with Enter."""
        it = self.ed.current()
        if it and it.chord.name in ("%", "_", "/", "N.C."):     # a symbol or a stop: the root takes its place
            self.do(lambda: self.ed.set_name(letter))
            return
        if it and self.ed.sec.version >= 2:                      # a chord: a new root, the rest as it was
            root, quality, bass = split_name(it.chord.name)
            self.do(lambda: self.ed.set_name(letter + quality + bass if root else letter))
            return
        self.do(lambda: self.ed.insert(letter))
        if self.ed.current() and self.host is None:     # alone: the name field (the visual editor has none)
            field = self.name

            async def focus():
                await field.focus()
                field.selection = ft.TextSelection(base_offset=len(field.value or ""),
                                                   extent_offset=len(field.value or ""))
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
        if k in (" ", "Space") and self.ed.sec.version >= 2:     # room for a new chord: a [_], chosen
            self.do(lambda: ed.insert("_"))
            return True
        acts = {"Arrow Left": ed.left, "Arrow Right": ed.right, "Home": ed.home, "End": ed.end,
                "Page Up": lambda: self.turn(-1), "Page Down": lambda: self.turn(1),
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
        """The chord palette: Edit, Chord, Quality, Duration, Marks. In the visual editor of a section it is also the
        palette of a chord over a note (SPEC §8.2): there every button acts on that chord (the host's nc_… methods),
        and those that have no sense on a note are disabled (row_only); on a symbol chosen the ones that change a
        chord's name are (name_only)."""
        ed = Live(self)
        host = self.host

        def act(chord_fn, note_fn=None):
            """A button: on a chord of a row, chord_fn (in self.do); on the chord over a note, note_fn."""
            def handler(e):
                if host is not None and host.on_note_chord():
                    if note_fn is not None:
                        host.do(note_fn)
                else:
                    self.do(chord_fn)
            return handler
        self.row_only, self.name_only = [], []

        def row(c):
            self.row_only.append(c)
            return c

        def named(c):
            self.name_only.append(c)
            return c
        wide = 48 if self.names == "italian" else 40

        def root_handler(n):
            def handler(e):
                if host is not None and host.on_note_chord():
                    host.do(lambda: host.nc_root(n))
                else:
                    self.new_chord(n)
            return handler
        roots = [tool(tr("ced.k_root", k=n), root_handler(n), text=note_name(n, self.names), width=wide, bold=True)
                 for n in "CDEFGAB"]
        quals = [named(tool(tr("ced.k_quality"), act(lambda q=q: self.with_quality(q),
                                                     (lambda q=q: host.nc_quality(q)) if host else None),
                            text=q or tr("ced.major"))) for q in QUALITIES]
        durs = []
        for d in DURATIONS:
            if d is None:
                b = tool(tr("ced.k_auto"), act(lambda: ed.set_duration(None)), icon="metronome", label=tr("ced.auto"))
            else:
                b = tool(tr("ced.k_dur", k=d), act(lambda d=d: ed.set_duration(d)), width=44,
                         text=d.replace("0.5", "½").replace(".5", "½"))
            self.dur_buttons[d] = row(b)
            durs.append(b)
        mark_look = {"optional": dict(text="( )"), "push": dict(text="‹", text_size=22), "tie": dict(text="⌒", text_size=18),
                     "strokes": dict(text=",,", bold=True), "fermata": dict(glyph=GLYPHS["fermata"]),
                     "diamond": dict(glyph="\uE0DD")}
        # the beat symbols (SPEC §2.4): [_] [/] [%] in format v2; in a v1 song [/] is the stop and only [%] is there
        v2 = self.ed.sec.version >= 2
        symbols = [tool(tr("ced.k_space"), act(lambda: ed.insert("_")), text="_", bold=True, width=40)] if v2 else []
        symbols += [tool(tr("ced.k_slash"), act(lambda: ed.insert("/")), glyph="\uE101", width=40)] if v2 else []
        symbols += [tool(tr("ced.repeat_chord"), act(lambda: ed.insert("%")), text="%", bold=True, width=40)]
        symbols += [tool(tr("ced.stop"), act(lambda: ed.insert(self.ed.sec.stop)), text="N.C.", width=52)]
        if v2:
            mark_look.pop("strokes")             # strokes are gone in v2: a [/] for each beat
        marks = []
        on_notes = {"optional", "fermata", "diamond"}     # the marks a chord over a note may have
        for m, look in mark_look.items():
            # symbol only (the name is in the tooltip): the marks and the bars share one row
            b = tool(tr(f"ced.{m}") + " · " + tr(f"ced.{m}_tip"),
                     act(lambda m=m: ed.toggle(m), (lambda m=m: host.nc_toggle(m)) if host and m in on_notes else None),
                     width=44, **look)
            self.mark_buttons[m] = b if m in on_notes else row(b)
            marks.append(b)
        note_ed = (lambda: host.notes.ed) if host else None
        groups = [
            # Edit first, as in the note palette (the same buttons in the same order, then the rows' own)
            tool_group(tr("ned.g_edit"), [
                tool(tr("ned.k_left"), act(ed.left, host.notes_left if host else None), icon="arrow-left", width=40),
                tool(tr("ned.k_right"), act(ed.right, host.notes_right if host else None), icon="arrow-right",
                     width=40),
                tool(tr("ced.k_delete"), act(ed.backspace, (lambda: host.nc_set(None)) if host else None),
                     icon="delete", width=40),
                tool(tr("ned.k_add_bar"), act(ed.add_bar, (lambda: note_ed().add_bar()) if host else None),
                     icon="plus", label=tr("ned.bar")),
                tool(tr("ned.del_bar_tip"), act(ed.delete_bar, (lambda: note_ed().delete_bar()) if host else None),
                     icon="minus", label=tr("ned.bar")),
                row(tool(tr("ced.copy_bar_tip"), act(lambda: ed.add_bar(copy_current=True)), icon="copy-plus",
                         label=tr("ced.copy_bar"))),
                row(tool(tr("ced.repeat_start"), act(ed.repeat_start), text="|:", bold=True, width=40)),
                row(tool(tr("ced.repeat_end"), act(ed.repeat_end), text=":|", bold=True, width=40)),
                row(tool(tr("ced.double_bar"), act(ed.double_bar), glyph=GLYPHS["double_bar"], width=40))]),
            tool_group(tr("ced.g_chord"), roots + [
                named(tool(tr("ced.sharp"), act(lambda: self.accidental("#"),
                                                (lambda: host.nc_accidental("#")) if host else None),
                           glyph=GLYPHS["sharp"], width=40)),
                named(tool(tr("ced.flat"), act(lambda: self.accidental("b"),
                                               (lambda: host.nc_accidental("b")) if host else None),
                           glyph=GLYPHS["flat"], width=40)),
                *[row(s) for s in symbols]]),
            tool_group(tr("ced.g_quality"), quals),
            tool_group(tr("ced.g_duration"), durs),
            tool_group(tr("ced.g_marks"), marks),
        ]
        fields = ft.Row(spacing=10, wrap=True, vertical_alignment=ft.CrossAxisAlignment.END, controls=[
            self.name, self.note, self.lyric,
            ft.Text(tr("ced.fields_help"), size=11, color=ft.Colors.BLUE_GREY_500, width=260)])
        return palette_layout(groups, fields if self.host is None else None)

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
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("list-music", 22, ft.Colors.PRIMARY), ft.Text(tr("ced.title", label=self.ed.sec.label)),
                experimental_badge(), ft.Container(expand=True), self.undo_btn, self.redo_btn]),
            content=ft.Container(width=self.width, content=ft.Column(
                tight=True, spacing=10, scroll=ft.ScrollMode.AUTO, controls=[
                    self.sheet_box,
                    ft.Row([self.status, self.pager.row], vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    palette])),
            actions_alignment=ft.MainAxisAlignment.END)
        editor_actions(dialog, self.page, done, lambda: self.ed.sec.text() != self.original)
        self.page.show_dialog(dialog)
        self.page.update()
        ok = await self.fut
        new = self.ed.sec.text()
        return new if ok and new != self.original else None
