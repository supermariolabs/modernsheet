"""The visual editor of a section (SPEC §8.2): one dialog for its chords and its written notes.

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

import palette as pal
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
from chord_editor import (SELECT, ChordDialog, bass_accidental, enharmonic, piano_root, split_name, transpose_name,
                          with_bass)
import note_editor as ne_grid
from note_editor import (GLYPHS, PAGE_ROWS, SCALE, NoteDialog, Pager, editor_actions, field_group,
                         paged_layout, palette_layout, show_clear, text_field, tool, tool_group)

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


DIALOG_INSET = 16                # the dialog's margin from the window's edges (Flutter's default is 40 × 24)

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
        # the field being typed in (live): its letters on one place are one undo step (record)
        self.live_spot, self.merge_undo, self.in_live, self.live_open = None, False, False, False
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
        self.lyric_frame: tuple | None = None            # where the empty syllable of the chosen note (or chord) is
        self.dd_shown: dict[int, bool] = {}              # the MIDI menus the notes panel shows (fill_midi)
        self.fut: asyncio.Future | None = None
        self.first, self.rows, self.bar_rows = 0, 0, {}
        self.all_hits: list[tuple] = []
        self.drawn_bar_lines: list[int] = []             # section line of each drawn bar
        self.drawn_blocks: list[tuple[int, int]] = []
        # as wide as the window allows (less the dialog's margins): on a desktop or a tablet held sideways the palette's
        # groups then sit side by side, in fewer rows, and the window needs no scrolling
        self.width = max(320, (page.width or 900) - 2 * DIALOG_INSET - 2 * 24 - 16)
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
        # the palettes' groups and the fields flow in one row that wraps (bottom): on a wide window the fields sit
        # beside the buttons instead of in a row of their own. chord_palette / note_palette say which palette is
        # shown (their groups follow them, show_palettes)
        self.chord_groups = self.chords.palette().controls[0].controls
        self.note_groups = self.notes.palette().controls[0].controls
        self.chord_palette = ft.Container(visible=True)
        self.note_palette = ft.Container(visible=False)
        # the fields, common to the three palettes: the chosen chord (or note) — its chord, syllable, annotation
        self.f_lyric = text_field(self, None, 160, self.apply_lyric)
        self.f_note = text_field(self, None, 150, self.apply_note)
        self.field_groups = [field_group(tr("ved.f_lyric"), self.f_lyric), field_group(tr("ved.f_note"), self.f_note),
                             # the fields' help: an icon with it as tooltip (a paragraph took a row of its own)
                             ft.Container(ic.icon("circle-help", 18, ft.Colors.OUTLINE,
                                                  tooltip=tr("ved.fields_help")),
                                          padding=ft.Padding.only(top=8))]
        # centred under the sheet, every row of it (SPEC §8.2)
        self.bottom = ft.Row(wrap=True, spacing=10, run_spacing=10, vertical_alignment=ft.CrossAxisAlignment.START,
                             alignment=ft.MainAxisAlignment.CENTER,
                             controls=[*self.chord_groups, *self.note_groups, *self.field_groups])
        self.show_palettes()
        self.typing = False
        # syllable mode (SPEC §8.2): a syllable tapped on the sheet, or the Syllable field clicked, puts the typing in
        # the field; Space and → go to the next syllable, ← to the one before, Esc back to the sheet
        self.lyric_mode = False
        self.f_lyric.on_focus = self.lyric_focus
        self.f_lyric.on_change = self.lyric_change
        if block is not None and not self.to_notes(block, measure):
            self.chords.message = self.notes_problem

    # ---- the chord over a note (notated bars): its own palette, acting on the note's chord
    def focus_in(self, e):
        self.typing = True

    def focus_out(self, e):
        self.typing = False
        if self.lyric_mode:                     # out of the Syllable field: its place on the sheet is no longer lit
            self.lyric_mode = False
            self.draw()
            self.page.update()

    # ---- syllables, one after the other, as chords are (SPEC §8.2)
    def lyric_focus(self, e):
        """The Syllable field got the focus: syllable mode, and its place lit on the sheet (a tap on a syllable gives
        the focus back to the sheet first, which turns the mode off: without this redraw the first tap showed no
        frame)."""
        self.focus_in(e)
        self.lyric_mode = True
        self.draw()
        self.page.update()

    def lyric_spot(self) -> tuple:
        """Where the choice is: (mode, block, bar, index)."""
        cur = self.panel.ed.cur
        return self.mode, self.block_k if self.mode == "notes" else -1, cur.bar, cur.index

    def syllable_here(self) -> bool:
        """The choice can have a syllable: a chord of a row, or a note or a placeholder (not a rest)."""
        if self.mode == "chords":
            it = self.chords.ed.current()
            return bool(it and it.chord)
        ev = self.notes.ed.current()
        return bool(ev and (ev.heads or ev.space))

    def level(self) -> str:
        """What of the chosen place the keys act on: "lyric" (its syllable), "chord" (the chord over a note) or
        "item" (the note, or the chord of a row)."""
        return "lyric" if self.lyric_mode else "chord" if self.on_note_chord() else "item"

    def go_vertical(self, up: bool) -> None:
        """↑ ↓: the element above or below at the same place (SPEC §8.2). On notes, from the bottom: syllable, note,
        chord over it; on a row of chords: the chord, its syllable above. A syllable being typed is written first;
        at the top or the bottom nothing changes."""
        order = ("lyric", "item", "chord") if self.mode == "notes" else ("item", "lyric")
        at = order.index(self.level())
        to = at + (1 if up else -1)
        if not 0 <= to < len(order) or self.panel.ed.current() is None:
            return
        if order[to] == "lyric" and not self.syllable_here():
            return
        if self.lyric_mode:                         # leaving the syllable: what was typed is kept
            text = (self.f_lyric.value or "").strip()
            cur = self.chords.ed.current().text.strip() if self.mode == "chords" else \
                (self.notes.ed.current().lyric or "")
            if self.syllable_here() and text != cur:
                self.apply_lyric(text)
            self.lyric_mode = False
            self.hold_keys()
        self.on_chord = order[to] == "chord"
        self.refresh()
        if order[to] == "lyric":
            self.type_syllable()

    def next_syllable(self, step: int, value: str | None = None) -> None:
        """Write the field's syllable (or `value`) on the choice, then choose the next (step 1) or previous (-1) chord
        or note, across bars, blocks and pages; the field shows its syllable, ready to be typed over."""
        text = (self.f_lyric.value if value is None else value).strip()
        # a Space alone over the chosen syllable (all of it selected) skips it, leaving it as it is
        if self.syllable_here() and not (value is not None and not text):
            current = self.chords.ed.current().text.strip() if self.mode == "chords" else \
                (self.notes.ed.current().lyric or "")
            if text != current:
                self.apply_lyric(text)
        self.on_chord = False
        for _ in range(400):
            at = self.lyric_spot()
            (self.go_right if step > 0 else self.go_left)()
            if self.lyric_spot() == at or self.syllable_here():
                break
        self.refresh()
        self.type_syllable()

    def type_syllable(self) -> None:
        """The typing in the Syllable field, all its text chosen (a new syllable replaces it)."""
        self.lyric_mode = True
        self.draw()                             # its place on the sheet, lit
        self.page.update()
        f = self.f_lyric

        async def focus():
            await asyncio.sleep(0.15)       # after the focus a tap gives back to the sheet (hold_keys): this one wins
            await f.focus()
            f.selection = ft.TextSelection(base_offset=0, extent_offset=len(f.value or ""))
            self.typing, self.lyric_mode = True, True
            self.page.update()
        self.page.run_task(focus)

    def lyric_change(self, e):
        """What is typed is the syllable at once; a space after it goes on to the next note (or chord)."""
        value = e.control.value or ""
        show_clear(self.f_lyric)
        if self.lyric_mode and value.endswith(" "):
            self.next_syllable(1, value)
        elif self.syllable_here():
            self.live(id(self.f_lyric), lambda: self.apply_lyric(value))

    def live(self, key, action):
        """A field typed in (text_field): the change at once, without taking the keys from the field; the letters
        typed in one field on one place are one step of undo."""
        spot = (key, self.lyric_spot(), self.on_chord)
        self.merge_undo, self.in_live = spot == self.live_spot, True
        if not self.merge_undo:
            self.live_open = False
        self.live_spot = spot
        try:
            self.panel.do(action)
        finally:
            self.merge_undo = self.in_live = False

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
        if e.key in self.NAV_KEYS and not self.lyric_mode:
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
        """A new root, keeping the quality and the bass (or a chord on that root, if the note has none); with the
        Bass switch on, the chord's bass."""
        if self.chords.bass:
            if split_name(self.nc_name())[0]:
                self.nc_set_name(with_bass(self.nc_name(), letter))
            return
        root, q, bass = split_name(self.nc_name())
        self.nc_set_name(letter + q + bass if root else letter)

    def nc_piano(self, pc: int):
        """A piano key on the chord over the note: its root (bass with Bass on), spelt in the key."""
        self.nc_root(piano_root(pc, self.notes.ed.block.key))

    def nc_transpose(self, n: int):
        name = self.nc_name()
        if split_name(name)[0]:
            self.nc_set_name(transpose_name(name, n, self.notes.ed.block.key))

    def nc_enharmonic(self):
        name = self.nc_name()
        if split_name(name)[0]:
            self.nc_set_name(enharmonic(name, self.chords.bass))

    def nc_quality(self, q: str):
        root, _, bass = split_name(self.nc_name())
        if root:
            self.nc_set_name(root + q + bass)

    def nc_accidental(self, acc: str):
        if self.chords.bass:
            self.nc_set_name(bass_accidental(self.nc_name(), acc))
            return
        root, q, bass = split_name(self.nc_name())
        if root:
            self.nc_set_name((root[0] if root[1:] == acc else root[0] + acc) + q + bass)

    def nc_erase(self):
        """⌫ on the chord over the note: its bass with the Bass switch on, else the whole chord."""
        if not self.chords.bass:
            self.nc_set(None)
        elif split_name(self.nc_name())[2]:
            self.nc_set_name(with_bass(self.nc_name(), None))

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

    # ---- ← → walk the section's bars in order (SPEC §8.2): through chords and notes, across pages
    def block_bars(self) -> tuple[int, int]:
        """The section bars of the notes block being edited: (first, count)."""
        a, b = self.drawn_blocks[self.block_k]
        first = next((i for i, ln in enumerate(self.drawn_bar_lines) if a < ln < b), 0)
        return first, len(self.notes.ed.block.measures)

    def enter_bar(self, bar: int, at_end: bool) -> None:
        """Move the choice to section bar `bar`, at its start or its end, with its palette (chords or notes)."""
        kind, a, m = self.region(bar)
        if kind == "notes" and (self.mode == "notes" and a == self.block_k or self.to_notes(a, m)):
            ed = self.notes.ed
            ed.cur = ne.Cursor(m, len(ed.block.measures[m].events) if at_end else 0)
            return
        self.on_chord = False
        if self.mode != "chords":
            self.to_chords(bar)
        ed = self.chords.ed
        ed.cur = ce.Cursor(bar, ed.count(bar) if at_end else 0)

    def go_left(self) -> None:
        """← : the previous chord or note; from the start of a bar to the end of the one before, also when it is
        of the other kind (chords ↔ notes) or on the page before."""
        if self.mode == "notes":
            ed = self.notes.ed
            if ed.cur.bar == 0 and ed.cur.index == 0:
                first, _ = self.block_bars()
                if first > 0:
                    self.enter_bar(first - 1, at_end=True)
                return
            ed.left()
            return
        ed = self.chords.ed
        before = ed.cur.bar
        ed.left()
        if ed.cur.bar != before and self.region(ed.cur.bar)[0] == "notes":
            self.enter_bar(ed.cur.bar, at_end=True)

    def go_right(self) -> None:
        """→ : the next chord or note; from the end of a bar to the start of the next one, also when it is of the
        other kind (chords ↔ notes) or on the next page."""
        if self.mode == "notes":
            ed = self.notes.ed
            last = len(ed.block.measures) - 1
            if ed.cur.bar == last and ed.cur.index >= len(ed.block.measures[last].events):
                first, count = self.block_bars()
                if first + count < len(self.drawn_bar_lines):
                    self.enter_bar(first + count, at_end=False)
                return
            ed.right()
            return
        ed = self.chords.ed
        before = ed.cur.bar
        ed.right()
        if ed.cur.bar != before and self.region(ed.cur.bar)[0] == "notes":
            self.enter_bar(ed.cur.bar, at_end=False)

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
            # letters typed in one field on one place (live): one step, the first letter's
            if not (self.merge_undo and self.live_open):
                self.undos.append((self.snap, self.mode))
                del self.undos[:-200]
                self.redos.clear()
                self.live_open = self.in_live
            self.snap = now
        if not self.in_live:
            self.live_spot, self.live_open = None, False   # another action: the next letters are a new step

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
                    color=SELECT if on_chord else ft.Colors.OUTLINE, stroke_width=1.5,
                    style=ft.PaintingStyle.STROKE)))
        self.draw_lyric_frame(panel, on_chord)
        if not self.status.value:               # nothing to say: how the window works
            self.status.value, self.status.color = tr("ved.hint"), ft.Colors.ON_SURFACE_VARIANT
        if on_chord:                            # the status line
            chord = self.nc_chord()
            self.status.value = tr("ved.notechord_status", chord=chord) if chord else tr("ved.notechord_none")
            self.status.color = ft.Colors.ON_SURFACE_VARIANT
        self.show_fields()
        # one chord palette: on a chord of a row, or on the chord over a note (what has no sense there is off)
        self.chord_palette.visible = self.mode == "chords" or on_chord
        self.note_palette.visible = self.mode == "notes" and not on_chord
        self.show_palettes()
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
                btn.bgcolor = ft.Colors.with_opacity(0.15, ft.Colors.PRIMARY) if state.get(m) else ft.Colors.SURFACE
            for btn in self.chords.dur_buttons.values():
                btn.bgcolor = ft.Colors.SURFACE
            self.chords.show_quality(self.nc_name())
        self.chords.show_bass()
        self.notes.legend.visible = self.notes.legend.visible and self.mode == "notes"
        # the MIDI keyboard and its mapping stay where they are on the chords too (nothing in the title moves), only off
        for dd in (self.notes.midi_dd, self.notes.map_dd):
            dd.visible = self.dd_shown.get(id(dd), False)
            dd.disabled = self.mode != "notes"
        ic.set_enabled(self.undo_btn, bool(self.undos))
        ic.set_enabled(self.redo_btn, bool(self.redos))

    def show_palettes(self) -> None:
        """The groups of the palette shown (chord_palette or note_palette visible), the others hidden. With the
        palette shown laid out as a grid (its fields_slot), the fields go in it, widened to fill its place; otherwise
        they follow the groups."""
        for g in self.chord_groups:
            g.visible = self.chord_palette.visible
        for g in self.note_groups:
            g.visible = self.note_palette.visible
        slot = self.notes.fields_slot if self.note_palette.visible else self.chords.fields_slot
        for s in (self.notes.fields_slot, self.chords.fields_slot):
            if s is not None and s is not slot:
                s.controls = []
        in_grid = slot is not None
        # the two fields share what the help icon and the gaps leave of the slot
        each = (slot.width - 18 - 2 * 10) / 2 - 20 if in_grid else None
        self.f_lyric.width = each or 160 + ne_grid.FIELD_EXTRA
        self.f_note.width = each or 150 + ne_grid.FIELD_EXTRA
        if in_grid:
            slot.controls = list(self.field_groups)
        self.bottom.controls = [*self.chord_groups, *self.note_groups, *([] if in_grid else self.field_groups)]

    def draw_lyric_frame(self, panel, on_chord: bool) -> None:
        """The syllable of the chosen note (or chord of a row), as the chord over a note: while it is being typed
        (syllable mode) its place is filled; without a syllable an empty frame shows where it goes (grey, blue in
        syllable mode), and a tap on it starts typing it."""
        self.lyric_frame = None
        pos = panel.ed.current_pos()
        if on_chord or pos is None or not self.syllable_here():
            return
        lyric = next((h for h in panel.hits if h[0] == "lyric" and (h[1], h[2]) == pos), None)
        if lyric is not None:
            if self.lyric_mode:
                _, _, _, x, y, w, hh = lyric
                self.overlay.shapes.append(cv.Rect(x - 2, y - 2, w + 4, hh + 4, border_radius=4, paint=ft.Paint(
                    color=ft.Colors.with_opacity(0.18, SELECT), style=ft.PaintingStyle.FILL)))
            return
        item = next((h for h in panel.hits if h[0] in ("note", "chord") and (h[1], h[2]) == pos), None)
        staff = next((h for h in panel.hits if h[0] == "bar" and h[1] == pos[0]), None)
        if item is None or staff is None:
            return
        top, bottom = staff[4], staff[4] + staff[6]
        # on the line of the row's other syllables, if any: under the staff for notes, over it for chords
        notes = self.mode == "notes"
        row = [h for h in self.all_hits if h[0] == "lyric" and (top < h[4] < bottom + 90 if notes else
                                                                    top - 40 < h[4] < top)]
        if row:
            y = min(h[4] for h in row) - 2
        elif notes:
            y = max(bottom + 4, item[4] + item[6] + 2)
        else:
            y = top - 18 * SCALE
        self.lyric_frame = (item[3] - 2, y, 30, 12 * SCALE + 2)
        self.overlay.shapes.append(cv.Rect(*self.lyric_frame, border_radius=4, paint=ft.Paint(
            color=SELECT if self.lyric_mode else ft.Colors.OUTLINE, stroke_width=1.5,
            style=ft.PaintingStyle.STROKE)))

    def refresh(self):
        try:
            self.record()
            self.draw()
        except Exception as err:               # noqa: BLE001 — never a dialog that no longer answers: say it
            report.remember(err)
            self.status.value = tr("ved.action_failed", err=f"{type(err).__name__}: {err}")
            self.status.color = pal.RED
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
        self.lyric_mode = False
        x, y = e.local_position.x, e.local_position.y
        if self.lyric_frame:                    # the empty syllable of the chosen note: type it
            fx, fy, fw, fh = self.lyric_frame
            if fx - 4 <= x <= fx + fw + 4 and fy - 4 <= y <= fy + fh + 4:
                self.type_syllable()
                return
        if self.empty_frame:                    # the empty chord over the chosen note: its chord palette
            fx, fy, fw, fh = self.empty_frame
            if fx - 4 <= x <= fx + fw + 4 and fy - 4 <= y <= fy + fh + 4:
                self.on_chord = True
                self.refresh()
                return
        bar, best, what, stem = None, None, None, -1
        for kind, b, s, hx, hy, w, h in self.all_hits:
            if kind in ("note", "chord", "notechord", "lyric") and hx - 4 <= x <= hx + w + 4 and hy - 10 <= y <= hy + h + 10:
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
        if what == "lyric" and stem >= 0:       # a syllable: its note (or chord), and the typing in its field
            if kind == "notes":
                self.notes.ed.select(m, stem)
            else:
                self.chords.ed.select(bar, stem)
            self.refresh()
            self.type_syllable()
            return
        self.panel.tap(e)

    # ---- keyboard
    def key(self, e: ft.KeyboardEvent) -> bool:
        if e.key in ("Arrow Up", "Arrow Down") and not (e.meta or e.ctrl or e.alt or e.shift) and \
                (self.lyric_mode or not (self.panel.typing or self.typing)):
            self.go_vertical(e.key == "Arrow Up")       # the element above or below; ⇧↑ ⇧↓ move a note (NoteDialog.key)
            return True
        if self.lyric_mode and e.key in ("Arrow Left", "Arrow Right", "Escape") and not (e.meta or e.ctrl or e.shift):
            if e.key == "Escape":
                self.lyric_mode = False
                self.hold_keys()
            else:
                self.next_syllable(1 if e.key == "Arrow Right" else -1)
            return True
        if self.panel.typing or self.typing:
            return False
        up = e.key.upper() if len(e.key) == 1 else e.key
        if (e.meta or e.ctrl) and (up == "Z" or (up == "Y" and e.ctrl)):
            self.step(self.redo if e.shift or up == "Y" else self.undo)
            return True
        if self.mode == "notes" and up in (" ", "Space") and not (e.meta or e.ctrl):
            self.do(self.next_note_chord)               # as Space makes room for a chord among chords
            return True
        if up in ("Arrow Left", "Arrow Right") and not (e.meta or e.ctrl or e.alt or e.shift):
            self.do(self.go_left if up == "Arrow Left" else self.go_right)
            return True
        if self.mode == "notes" and self.on_chord and not (e.meta or e.ctrl):
            acts = {"Backspace": self.nc_erase, "Delete": lambda: self.nc_set(None)}
            if len(up) == 1 and up in ne.PIANO_KEYS:
                self.do(lambda: self.nc_piano(ne.PIANO_KEYS[up]))
                return True
            if up in ("Arrow Up", "Arrow Down") and e.shift:
                self.do(lambda: self.nc_transpose(1 if up == "Arrow Up" else -1))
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
                    # status, the hint (on the same line: one row less to scroll), pages
                    # the status line: the hint, or what there is to say (a bar not full, the chord of a note…)
                    ft.Row([self.status, self.notes.legend, self.pager.row],
                           vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    # a wrapping row is only as wide as its buttons: centred by its box, as wide as the dialog
                    ft.Container(self.bottom, alignment=ft.Alignment.TOP_CENTER)])))
        dialog = ft.AlertDialog(
            modal=True, inset_padding=ft.Padding.all(DIALOG_INSET),
            title=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("music", 22, ft.Colors.PRIMARY),
                ft.Text(tr("ved.title", label=self.found.label)), ft.Container(expand=True),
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
