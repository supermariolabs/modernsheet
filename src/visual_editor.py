"""The visual editor of a section (SPEC §8.2, experimental): one dialog for its chords and its written notes.

The section at the caret is drawn in large; a tap on a note (a bar of a {start_of_notes} block) shows the note
palette under the sheet and edits that block, a tap on a chord or on a bar of chords shows the chord palette. The two
palettes are the panels of note_editor.NoteDialog and chord_editor.ChordDialog, hosted here: this dialog owns the
sheet, the status line, the page buttons, undo / redo and Apply, and keeps the section's text.

The text of the section is the state: `self.lines` (the section's lines, {start_of_…} and {end_of_…} included) as of
the last time the selection moved between chords and notes, and the active panel's model on top of it (the chords'
ce.Section, or one notes block's ne.Block). Every change is snapshotted as the section's text, so undo and redo go
back across chords and notes alike; after an undo the active model is read again from the text.
"""
from __future__ import annotations

import asyncio
import re

import flet as ft
import flet.canvas as cv

from modernsheet import chords_edit as ce
from modernsheet import notes_edit as ne
from modernsheet import parse, report
from modernsheet import ui_icons as ic
from modernsheet.flet_view import page_shapes
from modernsheet.fonts import registry
from modernsheet.i18n import tr
from modernsheet.screen import screen_hits
from modernsheet.theory import note_name
from chord_editor import QUALITIES, SELECT, ChordDialog, split_name
from note_editor import (GLYPHS, PAGE_ROWS, SCALE, NoteDialog, Pager, editor_actions, experimental_badge, paged_layout,
                         palette_layout, show_clear, text_field, tool, tool_group)

HEAD = ce.Section.HEAD                 # lines before the section in a preview: {format}, {key} and {time}
# what is inside the brackets of a chord on a note: anticipations and "(" before the name, then the name, then
# ")" "?" "~" "," and a duration, then words (fermata, diamond…) and an annotation in quotes (SPEC §2.4b)
CHORD_PARTS = re.compile(r'^\s*(?P<pre>[<(]*)(?P<name>[^\s"()~,?:<]*)(?P<post>[)~,?]*(?::\S*)?)(?P<rest>.*)$')


def chord_parts(text: str) -> tuple[str, str, str, list[str], str]:
    """(before the name, name, after the name, words, annotation) of a chord's text: '<(C7)~ fermata "1°"' →
    ('<(', 'C7', ')~', ['fermata'], '1°')."""
    m = CHORD_PARTS.match(text or "")
    rest = m.group("rest")
    note = re.search(r'"([^"]*)"?', rest)
    words = re.sub(r'"[^"]*"?', " ", rest).split()
    return m.group("pre"), m.group("name"), m.group("post"), words, (note.group(1).strip() if note else "")


def chord_text(pre: str, name: str, post: str, words: list[str], note: str) -> str:
    """The inverse of chord_parts; without a name, the annotation alone (["---"]) or nothing."""
    if not name:
        return f'"{note}"' if note else ""
    return " ".join([pre + name + post, *words] + ([f'"{note}"'] if note else []))


def off(control: ft.Control, disabled: bool) -> None:
    """A palette button switched off (faded) or on: a button that has no sense on what is chosen."""
    control.disabled = disabled
    control.opacity = 0.35 if disabled else 1.0


def notes_blocks(lines: list[str]) -> list[tuple[int, int]]:
    """(first, last) line of every {start_of_notes} … {end_of_notes} block of the section's lines, in order."""
    out, start = [], None
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s == ne.START:
            start = i
        elif s == ne.END and start is not None:
            out.append((start, i))
            start = None
    return out


class VisualDialog:
    """One editing session of a section. `await run()` returns the section's new text, or None."""

    def __init__(self, page: ft.Page, prefix: list[str], found: ce.Found, lines: list[str], opts: dict,
                 base_dir=None, caret_line: int = 0, block: int | None = None, measure: int = 0,
                 version: int | None = None, **midi):
        self.page, self.prefix, self.found, self.opts, self.base_dir = page, prefix, found, opts, base_dir
        self.version = version                     # the song's format: what [/] means (SPEC §2.14)
        self.lines = list(lines)
        self.snap = "\n".join(self.lines)                # the section's text after the last change
        self.original = self.snap
        self.undos: list[tuple[str, str]] = []           # (text, mode) before each change
        self.redos: list[tuple[str, str]] = []
        self.mode = "chords"
        self.on_chord = False                            # notes mode, on the chord over the current note
        self.block_k = 0                                 # the notes block being edited (its order in the section)
        self.block_range = (0, 0)
        self.block_entry = ""                            # the block as written when it was entered
        self.notes_problem = ""
        self.keys: ft.KeyboardListener | None = None    # the dialog's keyboard focus (hold_keys), made by run()
        self.failed = False                              # Apply could not write the section (a bug): said by the app
        self.empty_frame: tuple | None = None            # where the empty chord of the chosen note is drawn
        self.dd_shown: dict[int, bool] = {}              # the MIDI menus the notes panel shows (fill_midi)
        self.fut: asyncio.Future | None = None
        self.first, self.rows, self.bar_rows = 0, 0, {}
        self.all_hits: list[tuple] = []
        self.drawn_bar_lines: list[int] = []             # section line of each drawn bar
        self.drawn_blocks: list[tuple[int, int]] = []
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
        self.pager = Pager(self.turn)
        self.undo_btn = ic.button("undo-2", tr("ned.k_undo"), lambda e: self.step(self.undo))
        self.redo_btn = ic.button("redo-2", tr("ned.k_redo"), lambda e: self.step(self.redo))
        self.hint = ft.Text(tr("ved.hint"), size=11, color=ft.Colors.BLUE_GREY_500)

        # the two panels, sharing this dialog's sheet, status and undo
        sec = self.section(self.lines)
        bar = next((k for k, (ln, _) in enumerate(sec.bars) if ln >= caret_line), 0)
        self.chords = ChordDialog(page, sec, opts, bar, host=self)
        empty = ne.Block.read(f"{ne.START}\n{ne.END}\n")
        self.notes = NoteDialog(page, empty, opts, host=self, **midi)
        for panel in (self.chords, self.notes):
            panel.sheet, panel.overlay, panel.sheet_box, panel.status = self.sheet, self.overlay, self.sheet_box, self.status
            panel.pager, panel.width = self.pager, self.width
            panel.refresh, panel.turn = self.refresh, self.turn
            panel.undo_action, panel.redo_action = self.undo, self.redo
        self.notes.action_buttons.update(undo=self.undo_btn, redo=self.redo_btn)
        self.notes.undo_btn, self.notes.redo_btn = self.undo_btn, self.redo_btn
        self.chord_palette = ft.Container(self.chords.palette())
        self.note_palette = ft.Container(self.notes.palette(), visible=False)
        # the fields, common to the three palettes: the chosen chord (or note) — its chord, syllable, annotation
        self.f_lyric = text_field(self, tr("ved.f_lyric"), 160, self.apply_lyric)
        self.f_note = text_field(self, tr("ved.f_note"), 150, self.apply_note)
        self.fields = ft.Row(spacing=10, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            self.f_lyric, self.f_note,
            ft.Text(tr("ved.fields_help"), size=11, color=ft.Colors.BLUE_GREY_500, width=260)])
        self.typing = False
        if block is not None and not self.to_notes(block, measure):
            self.chords.message = self.notes_problem

    # ---- the chord over a note (notated bars): its own palette, acting on the note's chord
    def focus_in(self, e):
        self.typing = True

    def focus_out(self, e):
        self.typing = False

    def do(self, action):
        """A field's ✓ or Enter (and the chord-on-note palette): then the keys are the sheet's again."""
        self.panel.do(action)
        self.hold_keys()

    # ---- the arrow keys belong to the sheet (SPEC §8.2): this dialog's keyboard listener has the focus
    NAV_KEYS = ("Arrow Left", "Arrow Right", "Arrow Up", "Arrow Down", "Page Up", "Page Down", "Home", "End")

    def hold_keys(self):
        """Give the keyboard focus to the dialog (out of a field): the app's key handler moves the cursor."""
        self.typing = False
        if self.keys is not None:              # (once the dialog is open)
            self.page.run_task(self.keys.focus)

    def key_down(self, e):
        """An arrow reached the dialog: Flutter may move the focus to a field or a button with it (directional
        focus); take it back, so that the next arrow too moves the cursor on the sheet (the app's on_key does)."""
        if e.key in self.NAV_KEYS:
            self.hold_keys()

    # ---- the common fields: what they change depends on what is chosen
    def apply_lyric(self, value: str):
        (self.chords if self.mode == "chords" else self.notes).ed.set_lyric(value)

    def apply_note(self, value: str):
        if self.mode == "chords":
            self.chords.ed.set_note(value)
        else:
            self.nc_set_note(value)

    def show_fields(self):
        """The common fields with the values of the chord, or note, chosen."""
        if self.mode == "chords":
            it = self.chords.ed.current()
            c = it.chord if it else None
            values = (it.text.strip(), c.note) if c else ("", "")
            off = c is None
        else:
            ev = self.notes.ed.current()
            note = chord_parts((ev.chord or "") if ev else "")[4]
            values = ((ev.lyric or "") if ev else "", note)
            off = ev is None
        for f, v in zip((self.f_lyric, self.f_note), values):
            f.value, f.disabled = v, off
        show_clear(self.f_lyric, self.f_note)

    def nc_chord(self) -> str:
        """The text of the chord over the current note (what is inside its brackets)."""
        ev = self.notes.ed.current()
        return (ev.chord or "") if ev else ""

    def nc_set(self, text: str | None):
        """The whole chord over the note (None or "": no chord)."""
        self.notes.ed.set_chord(text)

    def nc_name(self) -> str:
        return chord_parts(self.nc_chord())[1]

    def nc_set_name(self, name: str):
        """The chord's name, keeping its marks and annotation; an empty name leaves the annotation alone (or
        nothing)."""
        pre, _, post, words, note = chord_parts(self.nc_chord())
        self.nc_set(chord_text(pre, name.strip(), post, words, note) or None)

    def nc_set_note(self, note: str):
        """The annotation of the chord ("" removes it), as [C "1°"]."""
        pre, name, post, words, _ = chord_parts(self.nc_chord())
        self.nc_set(chord_text(pre, name, post, words, note.replace('"', "").strip()) or None)

    def nc_root(self, letter: str):
        """A new root, keeping the quality and the bass (or a chord on that root, if the note has none)."""
        root, q, bass = split_name(self.nc_name())
        self.nc_set_name(letter + q + bass if root else letter)

    def nc_quality(self, q: str):
        root, _, bass = split_name(self.nc_name())
        if root:
            self.nc_set_name(root + q + bass)

    def nc_accidental(self, acc: str):
        root, q, bass = split_name(self.nc_name())
        if root:
            self.nc_set_name((root[0] if root[1:] == acc else root[0] + acc) + q + bass)

    def on_note_chord(self) -> bool:
        """The chord palette is on the chord over a note (not on a chord of a row)."""
        return self.mode == "notes" and self.on_chord

    def nc_toggle(self, mark: str):
        """A mark of the chord over the note: optional (in parentheses), fermata, diamond."""
        pre, name, post, words, note = chord_parts(self.nc_chord())
        if not name:
            return
        if mark == "optional":
            on = "(" in pre
            pre = pre.replace("(", "") if on else pre + "("
            post = post.replace(")", "") if on else ")" + post
        else:
            words = [w for w in words if w != mark] if mark in words else words + [mark]
        self.nc_set(chord_text(pre, name, post, words, note))

    def next_note_chord(self):
        """Space on the notes: the next note, with its chord to fill (an empty one if it has none: a frame over
        the note, nothing written until a root is chosen), as Space makes room for a chord among chords."""
        if self.notes.ed.current() is not None:
            self.notes.ed.right()
        elif self.notes.ed.block.measures[self.notes.ed.cur.bar].events:
            self.notes.ed.right()                       # the cursor before the first note: that note
        self.on_chord = True

    def notes_left(self):
        self.notes.ed.left()

    def notes_right(self):
        self.notes.ed.right()

    # ---- the models, read from the section's text
    def section(self, lines: list[str]) -> ce.Section:
        f = self.found
        return ce.Section(lines, f.key, f.num, f.den, f.label, base_dir=self.base_dir, version=self.version)

    def current_lines(self) -> list[str]:
        """The section's lines now: the chords' section written, or the lines with the notes block written."""
        if self.mode == "chords":
            return self.chords.ed.sec.text().rstrip("\n").split("\n")
        a, b = self.block_range
        written = self.notes.ed.block.write()
        if written == self.block_entry:                 # not changed: as it was written (write() may tidy it)
            return list(self.lines)
        return self.lines[:a] + written.rstrip("\n").split("\n") + self.lines[b + 1:]

    def to_chords(self, bar: int | None = None) -> None:
        """The chord palette, on the section as it is now (a notes block being edited is written first)."""
        self.lines = self.current_lines()
        old = self.chords.ed.cur.bar
        self.chords.ed = ce.Editor(self.section(self.lines), old if bar is None else bar)
        self.mode = "chords"

    def to_notes(self, k: int, measure: int = 0, lines: list[str] | None = None) -> bool:
        """The note palette, on the k-th notes block of the section (as it is now, or in `lines`); False (and why
        in notes_problem) if it cannot be edited visually."""
        lines = self.current_lines() if lines is None else lines
        blocks = notes_blocks(lines)
        if not 0 <= k < len(blocks):
            return False
        a, b = blocks[k]
        where = ne.find_block("\n".join(self.prefix + lines), len(self.prefix) + a)
        key, num, den = (where.key, where.num, where.den) if where else (self.found.key, self.found.num, self.found.den)
        try:
            block = ne.Block.read("".join(ln + "\n" for ln in lines[a:b + 1]), key, num, den)
        except ne.Unsupported as err:
            self.notes_problem = tr("ned.unsupported", what=str(err))
            return False
        self.lines, self.block_k, self.block_range, self.mode = lines, k, (a, b), "notes"
        self.block_entry = block.write()
        self.notes.ed = ne.Editor(block)
        self.notes.ed.cur = ne.Cursor(min(measure, len(block.measures) - 1), 0)
        return True

    def notes_active(self) -> bool:
        return self.mode == "notes"

    @property
    def panel(self):
        return self.notes if self.mode == "notes" else self.chords

    # ---- undo / redo: the section's text, across chords and notes
    def record(self) -> None:
        """After an action of a panel: a change of the text is one step of undo."""
        now = "\n".join(self.current_lines())
        if now != self.snap:
            self.undos.append((self.snap, self.mode))
            del self.undos[:-200]
            self.redos.clear()
            self.snap = now

    def restore(self, text: str, mode: str) -> None:
        self.lines = text.split("\n")
        if mode == "notes" and self.to_notes(self.block_k, self.notes.ed.cur.bar, self.lines):
            return
        self.mode = "chords"
        self.chords.ed = ce.Editor(self.section(self.lines), self.chords.ed.cur.bar)

    def undo(self) -> None:
        if self.undos:
            self.redos.append((self.snap, self.mode))
            self.snap, mode = self.undos.pop()
            self.restore(self.snap, mode)

    def redo(self) -> None:
        if self.redos:
            self.undos.append((self.snap, self.mode))
            self.snap, mode = self.redos.pop()
            self.restore(self.snap, mode)

    def step(self, action) -> None:
        action()
        self.refresh()

    # ---- drawing
    def drawn_song(self):
        """The section as it is now, with {key} and {time} before it: (song, its lines)."""
        if self.mode == "chords":
            sec = self.chords.ed.sec
            return sec.song, sec.preview_source().split("\n")[HEAD:]
        lines = self.current_lines()
        text = self.chords.ed.sec.head() + "\n".join(lines) + "\n"
        return parse(text, base_dir=self.base_dir), lines

    def region(self, bar: int) -> tuple[str, int, int]:
        """("notes", block, measure) for a drawn bar of a notes block, else ("chords", bar, 0)."""
        line = self.drawn_bar_lines[bar] if bar < len(self.drawn_bar_lines) else -1
        for k, (a, b) in enumerate(self.drawn_blocks):
            if a < line < b:
                first = next(i for i, ln in enumerate(self.drawn_bar_lines) if a < ln < b)
                return "notes", k, bar - first
        return "chords", bar, 0

    def draw(self):
        song, lines = self.drawn_song()
        self.drawn_bar_lines = [b.line - 1 - HEAD for b in song.bars]
        self.drawn_blocks = notes_blocks(lines)
        panel = self.panel
        if self.mode == "notes":
            a, b = self.drawn_blocks[self.block_k]
            offset = next((i for i, ln in enumerate(self.drawn_bar_lines) if a < ln < b), 0)
            count = len(self.notes.ed.block.measures)
        else:
            offset, count = 0, len(song.bars)
        lay, dl, self.first = paged_layout(song, self.width, self.opts, self.first, panel.ed.cur.bar + offset)
        self.rows, self.bar_rows = lay.row_count, lay.bar_rows
        self.pager.update(self.first, self.rows)
        h = max(80.0, max(lay.used, lay.max_used) * SCALE)
        self.sheet.shapes = page_shapes(dl, 0, registry(self.opts.get("theme", "realbook")), SCALE)
        self.all_hits = screen_hits(dl, 0, SCALE)
        for c in (self.sheet, self.overlay):
            c.height = h
        self.sheet_box.height = h + 2
        panel.hits = [(k, b - offset, *rest) for k, b, *rest in self.all_hits if offset <= b < offset + count]
        panel.draw_overlay()
        on_chord = self.mode == "notes" and self.on_chord
        self.empty_frame = None
        if self.mode == "notes":
            pos = self.notes.ed.current_pos()
            note = next((h for h in panel.hits if h[0] == "note" and pos and (h[1], h[2]) == pos), None)
            if on_chord:                        # the chord over the current note: framed
                for kind, b, s, x, y, w, hh in panel.hits:
                    if kind == "notechord" and pos and (b, s) == pos:
                        self.overlay.shapes.append(cv.Rect(x - 2, y - 2, w + 4, hh + 4, border_radius=4,
                                                           paint=ft.Paint(color=ft.Colors.with_opacity(0.18, SELECT),
                                                                          style=ft.PaintingStyle.FILL)))
            if note and not chord_parts(self.nc_chord())[1]:
                # no chord over the chosen note: an empty frame where it goes, as a chord's place (a tap there
                # chooses it: the chord palette, as a tap on a chord); on the chords' line, by the bottom of their
                # places (the top may hold the annotations' lane too)
                line = [h for h in panel.hits if h[0] == "notechord" and abs(h[4] - note[4]) < 80]
                y = (max(h[4] + h[6] for h in line) - 26) if line else note[4] - 38
                self.empty_frame = (note[3] - 2, y - 2, 26, 22)
                self.overlay.shapes.append(cv.Rect(*self.empty_frame, border_radius=4, paint=ft.Paint(
                    color=SELECT if on_chord else ft.Colors.BLUE_GREY_300, stroke_width=1.5,
                    style=ft.PaintingStyle.STROKE)))
        if on_chord:                            # the status line
            chord = self.nc_chord()
            self.status.value = tr("ved.notechord_status", chord=chord) if chord else tr("ved.notechord_none")
            self.status.color = ft.Colors.BLUE_GREY_700
        self.show_fields()
        # one chord palette: on a chord of a row, or on the chord over a note (what has no sense there is off)
        self.chord_palette.visible = self.mode == "chords" or on_chord
        self.note_palette.visible = self.mode == "notes" and not on_chord
        it = self.chords.ed.current() if self.mode == "chords" else None
        symbol = bool(it) and it.chord.name in ("_", "/", "%", "N.C.")
        for c in self.chords.row_only:
            off(c, on_chord)
        for c in self.chords.name_only:
            off(c, symbol or (on_chord and not chord_parts(self.nc_chord())[1]))
        if on_chord:                            # the marks of the chord over the note, and no duration chosen
            pre, _, _, words, _ = chord_parts(self.nc_chord())
            state = {"optional": "(" in pre, "fermata": "fermata" in words, "diamond": "diamond" in words}
            for m, btn in self.chords.mark_buttons.items():
                btn.bgcolor = ft.Colors.with_opacity(0.15, SELECT) if state.get(m) else ft.Colors.SURFACE
            for btn in self.chords.dur_buttons.values():
                btn.bgcolor = ft.Colors.SURFACE
        self.notes.legend.visible = self.notes.legend.visible and self.mode == "notes"
        for dd in (self.notes.midi_dd, self.notes.map_dd):
            dd.visible = self.dd_shown.get(id(dd), False) and self.mode == "notes"
        ic.set_enabled(self.undo_btn, bool(self.undos))
        ic.set_enabled(self.redo_btn, bool(self.redos))

    def refresh(self):
        try:
            self.record()
            self.draw()
        except Exception as err:               # noqa: BLE001 — never a dialog that no longer answers: say it
            report.remember(err)
            self.status.value = tr("ved.action_failed", err=f"{type(err).__name__}: {err}")
            self.status.color = ft.Colors.RED_700
        self.page.update()

    def turn(self, step: int):
        """Previous / next page: the choice goes to the first bar of the new page, with its palette (chords or
        notes), so the sheet, which follows the cursor, stays there."""
        first = self.first + step * PAGE_ROWS
        if not 0 <= first < max(self.rows, 1):
            return
        bars = sorted(k for k, r in self.bar_rows.items() if r == first)
        self.first = first
        if bars:
            kind, a, m = self.region(bars[0])
            self.on_chord = False
            if kind == "chords":
                if self.mode != "chords":
                    self.to_chords(a)
                self.chords.ed.cur = ce.Cursor(a, 0)
            elif self.mode == "notes" and a == self.block_k:
                self.notes.ed.cur = ne.Cursor(m, 0)
            elif not self.to_notes(a, m):           # a block that cannot be edited visually: the chords, on it
                self.to_chords(bars[0] if self.mode == "chords" else None)
        self.draw()
        self.page.update()

    # ---- clicks: the bar tapped says which palette
    def tap(self, e: ft.TapEvent):
        self.hold_keys()                        # out of a field: the keys move the cursor again
        x, y = e.local_position.x, e.local_position.y
        if self.empty_frame:                    # the empty chord over the chosen note: its chord palette
            fx, fy, fw, fh = self.empty_frame
            if fx - 4 <= x <= fx + fw + 4 and fy - 4 <= y <= fy + fh + 4:
                self.on_chord = True
                self.refresh()
                return
        bar, best, what, stem = None, None, None, -1
        for kind, b, s, hx, hy, w, h in self.all_hits:
            if kind in ("note", "chord", "notechord") and hx - 4 <= x <= hx + w + 4 and hy - 10 <= y <= hy + h + 10:
                d = abs(x - (hx + w / 2)) + abs(y - (hy + h / 2)) * 0.5
                if best is None or d < best:
                    best, bar, what, stem = d, b, kind, s
        if bar is None:
            bar = next((b for kind, b, s, hx, hy, w, h in self.all_hits
                        if kind == "bar" and hx <= x <= hx + w and hy - 24 <= y <= hy + h + 24), None)
        if bar is None:
            return
        kind, a, m = self.region(bar)
        if kind == "notes" and (self.mode != "notes" or a != self.block_k):
            if not self.to_notes(a, m):
                self.chords.message = self.notes_problem
                self.refresh()
                return
            self.draw()                         # the same drawing: the panel gets its hits for the tap below
        elif kind == "chords" and self.mode != "chords":
            self.to_chords(a)
            self.draw()
        self.on_chord = what == "notechord"
        if self.on_chord and kind == "notes" and stem >= 0:
            self.notes.ed.select(m, stem)       # the chord's note: its chord is what the palette changes
            self.refresh()
            return
        self.panel.tap(e)

    # ---- keyboard
    def key(self, e: ft.KeyboardEvent) -> bool:
        if self.panel.typing or self.typing:
            return False
        up = e.key.upper() if len(e.key) == 1 else e.key
        if (e.meta or e.ctrl) and (up == "Z" or (up == "Y" and e.ctrl)):
            self.step(self.redo if e.shift or up == "Y" else self.undo)
            return True
        if self.mode == "notes" and up in (" ", "Space") and not (e.meta or e.ctrl):
            self.do(self.next_note_chord)               # as Space makes room for a chord among chords
            return True
        if self.mode == "notes" and self.on_chord and not (e.meta or e.ctrl):
            acts = {"Backspace": lambda: self.nc_set(None), "Delete": lambda: self.nc_set(None),
                    "Arrow Left": self.notes_left, "Arrow Right": self.notes_right}
            if len(up) == 1 and up in "ABCDEFG":
                self.do(lambda: self.nc_root(up))
                return True
            if up in acts:
                self.do(acts[up])
                return True
            if up == "Escape":
                self.on_chord = False
                self.refresh()
                return True
        return self.panel.key(e)

    # ---- the dialog
    async def run(self) -> str | None:
        loop = asyncio.get_running_loop()
        self.fut = loop.create_future()
        self.notes.loop, self.notes.fut = loop, self.fut
        self.notes.fill_midi()
        for dd in (self.notes.midi_dd, self.notes.map_dd):
            self.dd_shown[id(dd)] = bool(dd.visible)
        self.notes.open_midi()

        def done(ok: bool):
            self.page.pop_dialog()
            if not self.fut.done():
                self.fut.set_result(ok)

        self.draw()
        self.keys = ft.KeyboardListener(
            autofocus=True, on_key_down=self.key_down, on_key_repeat=self.key_down,
            content=ft.Container(width=self.width, content=ft.Column(
                tight=True, spacing=10, scroll=ft.ScrollMode.AUTO, controls=[
                    self.sheet_box,
                    ft.Row([self.status, self.notes.legend, self.pager.row],
                           vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    self.hint, self.chord_palette, self.note_palette, self.fields])))
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("music", 22, ft.Colors.PRIMARY),
                ft.Text(tr("ved.title", label=self.found.label)), experimental_badge(), ft.Container(expand=True),
                self.notes.midi_dd, self.notes.map_dd, self.undo_btn, self.redo_btn]),
            content=self.keys,
            actions_alignment=ft.MainAxisAlignment.END)
        editor_actions(dialog, self.page, done, lambda: "\n".join(self.current_lines()) != self.original)
        self.page.show_dialog(dialog)
        self.page.update()
        try:
            ok = await self.fut
        finally:
            if self.notes.listener:
                self.notes.listener.close()
                self.notes.listener = None
        try:
            new = "\n".join(self.current_lines())
        except Exception as err:               # noqa: BLE001 — Apply from a broken state: the song is left as it was
            report.remember(err)
            self.failed = True
            return None
        return new + "\n" if ok and new != self.original else None
