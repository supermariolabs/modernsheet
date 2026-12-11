"""The app's visual chord editor (SPEC §8.2): a dialog that draws the section at the caret in
large and edits its chord bars with the keyboard or a palette of buttons; Apply writes the changed rows
back into the song source as one undo step. The model and its operations are in
modernsheet/chords_edit.py (no UI there); this module is only the dialog.
"""
from __future__ import annotations

import asyncio
import re

import flet as ft

import palette as pal
import flet.canvas as cv

from modernsheet import chords_edit as ce
from modernsheet import notes_edit as ne
from modernsheet import report
from modernsheet import ui_icons as ic
from modernsheet.flet_view import page_shapes
from modernsheet.fonts import registry
from modernsheet.i18n import tr
from modernsheet.screen import screen_hits
from modernsheet.theory import note_name
from note_editor import (EDIT_W, GLYPHS, GROUP_GAP, OCT_W, PAGE_ROWS, PIANO_W, RIGHT_W, SCALE, Live, Pager,
                         MAPPED, edit_tools, editor_actions, event_text, music_glyph, fields_slot, paged_layout, palette_grid, piano_column, piano_stack,
                         TOOL_BORDER, TOOL_H, palette_layout, show_clear, text_field, tool, tool_group)

QUAL_W = 170                     # the Quality group (its menu, 150)
CHORD_DUR_W = RIGHT_W - GROUP_GAP - QUAL_W    # Duration beside it, under Edit
AUTO_W = 58                      # its Auto button

SELECT = pal.BLUE
# the quality menu of the chord palette: (what is written in the .chs, what the menu shows; None → a translated word)
QUALITIES = [("", None), ("m", None), ("dim", None), ("aug", None), ("7", "7"), ("m7", "m7"), ("maj7", "maj7"),
             ("dim7", "dim7"), ("m7b5", "m7(♭5)"), ("sus4", "sus4"), ("sus2", "sus2"), ("7sus4", "7sus4"),
             ("6", "6"), ("m6", "m6"), ("9", "9"), ("m9", "m9"), ("maj9", "maj9"), ("11", "11"), ("m11", "m11"),
             ("maj11", "maj11"), ("13", "13"), ("m13", "m13"), ("maj13", "maj13"), ("add9", "add9"),
             ("6/9", "6/9"), ("5", "5"), ("7b5", "7(♭5)"), ("7b9", "7(♭9)"), ("7#9", "7(♯9)")]
QUALITY_WORDS = {"": "ced.major", "m": "ced.minor", "dim": "ced.diminished", "aug": "ced.augmented"}


def quality_text(q: str) -> str:
    """How the quality menu names a quality: a word for major, minor, diminished, augmented, else its symbol."""
    return tr(QUALITY_WORDS[q]) if q in QUALITY_WORDS else dict(QUALITIES).get(q) or q
DURATIONS = [None, "0.5", "1", "1.5", "2", "3", "4"]
NAME_RE = re.compile(r"^([A-G][#b]?)(.*?)(/[A-G][#b]?)?$")


def split_name(name: str) -> tuple[str, str, str]:
    """root, quality, /bass of a chord name ("" parts when absent; the whole name as quality if not a chord)."""
    m = NAME_RE.match(name or "")
    return (m.group(1), m.group(2), m.group(3) or "") if m else ("", name or "", "")


def with_bass(name: str, letter: str | None) -> str:
    """The chord with this bass (C + E → C/E), or without one (None); a name that is not a chord stays as it is."""
    root, quality, _ = split_name(name)
    return root + quality + ("/" + letter if letter else "") if root else name


def sharp_flat(b: ft.Container) -> ft.Container:
    """The ♯/♭ button: the music font's sharp and flat with a slash between them."""
    b.content.controls = [music_glyph(GLYPHS["sharp"], 22, TOOL_H - 2, 14),
                          ft.Text("/", size=16, color=ft.Colors.ON_SURFACE_VARIANT),
                          music_glyph(GLYPHS["flat"], 22, TOOL_H - 2, 14)]
    b.content.spacing = 2
    return b


def pretty_root(root: str, names: str = "letters") -> str:
    """A root for the eye: Db → D♭ (Re♭ with the Italian names)."""
    return note_name(root[0], names) + {"#": "♯", "b": "♭"}.get(root[1:], "")


def key_sig(key: str) -> dict[str, int]:
    """The alteration of every step in a key (as a block of notes has it)."""
    return ne.Block(measures=[], rows=[], key=key or "C").sig()


def piano_root(pc: int, key: str) -> str:
    """The name a piano key (pitch class, 0 = C) gives a chord's root or bass in a key (SPEC §8.2): as the notes'
    piano keys spell it (C# or Db as the key wants)."""
    s, a, _ = ne.spell(60 + pc, key_sig(key))
    return s + {1: "#", -1: "b"}.get(a, "")


def root_pc(root: str) -> int:
    return (ne.NATURAL[root[0]] + {"#": 1, "b": -1}.get(root[1:], 0)) % 12


def transpose_name(name: str, n: int, key: str) -> str:
    """The chord n semitones up (down if negative): its root and bass, spelt in the key (C7 + 1 → Db7 in F); a name
    that is not a chord stays as it is."""
    root, quality, bass = split_name(name)
    if not root:
        return name
    new = piano_root(root_pc(root) + n, key) + quality
    return new + ("/" + piano_root(root_pc(bass[1:]) + n, key) if bass else "")


ENHARMONIC = {"C#": "Db", "D#": "Eb", "F#": "Gb", "G#": "Ab", "A#": "Bb"}
ENHARMONIC.update({v: k for k, v in ENHARMONIC.items()})


def enharmonic(name: str, bass: bool = False) -> str:
    """♯ ↔ ♭ on the chord's root (on its bass with `bass`): C#m7 ↔ Dbm7; a natural root, or a name that is not a
    chord, stays as it is."""
    root, quality, b = split_name(name)
    if not root:
        return name
    if bass:
        return root + quality + ("/" + ENHARMONIC.get(b[1:], b[1:]) if b else "")
    return ENHARMONIC.get(root, root) + quality + b


def bass_accidental(name: str, acc: str) -> str:
    """♯ or ♭ on the bass (again to remove it): C/E + b → C/Eb; a chord without a bass stays as it is."""
    root, quality, bass = split_name(name)
    if not root or not bass:
        return name
    b = bass[1:]
    return root + quality + "/" + (b[0] if b[1:] == acc else b[0] + acc)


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
        self.width = max(320, min(1100, (page.width or 900) - 120))     # 1100: the palette's grid (GRID_W)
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
        self.piano_buttons: dict[int, ft.Control] = {}      # the Keyboard's keys, by pitch class
        # the palette's buttons a MIDI mapping can press (midi_map.ACTIONS: the mapping is the note editor's, one for
        # both palettes), and their tooltips without the mapped event
        self.action_buttons: dict[str, ft.Control] = {}
        self.base_tips: dict[str, str] = {}
        self.bass = False                         # the Bass switch: roots, ♯ ♭ and ⌫ act on the chord's bass
        self.bass_button: ft.Control | None = None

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
                                                 ft.Colors.BLUE_GREY if locked else pal.AMBER),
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
        # alone: where the cursor is, then what is wrong; in the visual editor only what is wrong (its status line
        # shows the hint otherwise)
        parts = [] if self.host is not None else [tr("ced.status", bar=k + 1, bars=len(sec.bars), label=sec.label)]
        if self.message:
            parts.append(self.message)
        elif k < len(sec.bars) and self.ed.fill(k):
            parts.append(tr("ced.long"))
        msg = "  ·  ".join(parts)
        self.status.value = msg
        self.status.color = pal.AMBER if (self.message or self.ed.fill(k)) else ft.Colors.ON_SURFACE_VARIANT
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
            btn.bgcolor = ft.Colors.with_opacity(0.15, ft.Colors.PRIMARY) if on else ft.Colors.SURFACE
        for m, btn in self.mark_buttons.items():
            v = getattr(c, m) if c else False
            btn.bgcolor = ft.Colors.with_opacity(0.15, ft.Colors.PRIMARY) if v else ft.Colors.SURFACE
        self.show_bass()
        self.show_quality(c.name if c else "")
        self.mark_mapped()

    def midi_action(self, action: str) -> bool:
        """A mapped MIDI event (SPEC §2.12c) on the chords: it presses the palette's button of that action, which acts
        on the chosen chord of a row or on the chord over a note as a tap would. False if there is no such button, or
        it is off there."""
        b = self.action_buttons.get(action)
        if b is None or b.disabled or b.on_click is None:
            return False
        b.on_click(None)
        return True

    def mark_mapped(self):
        """The buttons the visual editor's chosen MIDI mapping presses: an orange border and the event in the tooltip,
        as in the note palette."""
        notes = getattr(self.host, "notes", None)
        mapping = (notes.mappings.get(notes.mapping) or {}) if notes is not None else {}
        for action, c in self.action_buttons.items():
            key = mapping.get(action)
            what = " · ".join(x for x in event_text(key) if x) if key else ""
            c.tooltip = self.base_tips[action] + (f"\nMIDI: {what}" if key else "")
            c.border = ft.Border.all(2, MAPPED) if key else ft.Border.all(1, TOOL_BORDER)

    def show_quality(self, name: str):
        """The quality button shows the chosen chord's quality: its menu name, or as written (grey) when it is not in
        the menu; nothing without a chord."""
        if getattr(self, "quality_label", None) is None:
            return
        root, quality, _ = split_name(name)
        known = root and quality in {q for q, _ in QUALITIES}
        self.quality_label.value = quality_text(quality) if known else (quality if root else "")
        self.quality_label.color = ft.Colors.ON_SURFACE_VARIANT if known else ft.Colors.OUTLINE

    def show_bass(self):
        """The Bass switch lit while on."""
        if self.bass_button is not None:
            self.bass_button.bgcolor = ft.Colors.with_opacity(0.15, ft.Colors.PRIMARY) if self.bass else ft.Colors.SURFACE

    def toggle_bass(self):
        self.bass = not self.bass

    def erase(self):
        """⌫: with Bass on, the chosen chord loses its bass; else the chord (or what is before the cursor) goes."""
        it = self.ed.current()
        if self.bass and it and split_name(it.chord.name)[2]:
            self.ed.set_name(with_bass(it.chord.name, None))
        elif not self.bass:
            self.ed.backspace()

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
        if self.bass:
            self.ed.set_name(bass_accidental(it.chord.name, acc))
            return
        root, q, bass = split_name(it.chord.name)
        if root:
            base = root[0]
            self.ed.set_name((base if root[1:] == acc else base + acc) + q + bass)

    def piano(self, pc: int):
        """A piano key (SPEC §8.2): the root (or, with Bass on, the bass) it gives in the section's key, as new_chord."""
        self.new_chord(piano_root(pc, self.ed.sec.key))

    def transpose(self, n: int):
        """↑ ↓ (⇧↑ ⇧↓): the chosen chord n semitones up or down, root and bass, spelt in the key."""
        it = self.ed.current()
        if it and split_name(it.chord.name)[0]:
            self.ed.set_name(transpose_name(it.chord.name, n, self.ed.sec.key))

    def switch_enharmonic(self):
        """♯/♭: the chosen chord's root (its bass with Bass on) as the other name of the same key: C# ↔ Db."""
        it = self.ed.current()
        if it and split_name(it.chord.name)[0]:
            new = enharmonic(it.chord.name, self.bass)
            if new != it.chord.name:
                self.ed.set_name(new)

    def new_chord(self, letter: str):
        """A root (button or key A–G) acts on what is chosen (SPEC §8.2): a chord gets this root, keeping its quality,
        bass and duration; a symbol or a stop ([_] [/] [%] N.C.) becomes a chord on it. With nothing chosen, or in a
        format-1 song (which has no [_] to make room with), a new chord after the cursor, then the name field to
        type the rest (m7, /E…), confirmed with Enter."""
        it = self.ed.current()
        if self.bass:                                            # Bass on: the letter is the chosen chord's bass
            if it and split_name(it.chord.name)[0]:
                self.do(lambda: self.ed.set_name(with_bass(it.chord.name, letter)))
            return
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
        # the Keyboard's keys (ne.PIANO_KEYS: Z X C V B N M, S D G H J) give the root, or the bass with Bass on
        if len(up) == 1 and up in ne.PIANO_KEYS and not e.shift:
            self.piano(ne.PIANO_KEYS[up])
            return True
        if up in ("Arrow Up", "Arrow Down") and e.shift:      # a semitone (plain ↑ ↓: VisualDialog.key)
            self.do(lambda: self.transpose(1 if up == "Arrow Up" else -1))
            return True
        if k in (" ", "Space") and self.ed.sec.version >= 2:     # room for a new chord: a [_], chosen
            self.do(lambda: ed.insert("_"))
            return True
        acts = {"Arrow Left": ed.left, "Arrow Right": ed.right, "Home": ed.home, "End": ed.end,
                "Page Up": lambda: self.turn(-1), "Page Down": lambda: self.turn(1),
            "Backspace": self.erase, "Delete": ed.delete, "Enter": ed.add_bar_before if e.shift else ed.add_bar,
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
        def root_handler(pc):
            """A piano key: the chosen chord's root (or bass, with Bass on), spelt in the key; on a chord over a note,
            that chord's."""
            def handler(e):
                if host is not None and host.on_note_chord():
                    host.do(lambda: host.nc_piano(pc))
                else:
                    self.piano(pc)
            return handler
        keys = piano_stack(root_handler, self.piano_buttons)
        for pc, k in ((pc, k) for k, pc in ne.PIANO_KEYS.items()):     # the tooltips: the root each key gives
            self.piano_buttons[pc].tooltip = tr("ced.k_piano", n=pretty_root(piano_root(pc, self.ed.sec.key), self.names),
                                                k=k)
        def pick_quality(q: str):
            act(lambda: self.with_quality(q), (lambda: host.nc_quality(q)) if host else None)(None)
            if host is not None:
                host.hold_keys()                   # the arrows move on the sheet again, not in the menu
        self.pick_quality = pick_quality
        # a palette button (tool()'s look: as tall, same border, corners, background and bold text) opening the menu
        self.quality_label = ft.Text("", size=14, expand=True, no_wrap=True)
        self.quality_menu = ft.PopupMenuButton(
            tooltip=tr("ced.k_quality"), menu_position=ft.PopupMenuPosition.UNDER,
            size_constraints=ft.BoxConstraints(max_height=420),
            content=ft.Container(
                width=150, height=TOOL_H, border_radius=8, bgcolor=ft.Colors.SURFACE, border=ft.Border.all(1, TOOL_BORDER),
                padding=ft.Padding.only(left=12, right=8),
                content=ft.Row(spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    self.quality_label, ic.icon("chevron-down", 18, ft.Colors.ON_SURFACE_VARIANT)])),
            items=[ft.PopupMenuItem(content=ft.Text(quality_text(q), size=14),
                                    on_click=lambda e, q=q: pick_quality(q)) for q, _ in QUALITIES])
        quals = [named(self.quality_menu)]
        durs = []
        n_durs = len([d for d in DURATIONS if d is not None])
        dur_w = (CHORD_DUR_W - 20 - AUTO_W - 6 * n_durs) / n_durs
        for d in DURATIONS:
            if d is None:
                b = tool(tr("ced.k_auto"), act(lambda: ed.set_duration(None)), text=tr("ced.auto"), width=AUTO_W)
            else:
                b = tool(tr("ced.k_dur", k=d), act(lambda d=d: ed.set_duration(d)), width=dur_w,
                         text=d.replace("0.5", "½").replace(".5", "½"))
            self.dur_buttons[d] = row(b)
            durs.append(b)
        mark_look = {"optional": dict(text="( )"), "push": dict(text="‹", text_size=22), "tie": dict(text="⌒", text_size=18),
                     "strokes": dict(text=",,", bold=True), "fermata": dict(glyph=GLYPHS["fermata"]),
                     "diamond": dict(glyph="\uE0DD")}
        # the beat symbols (SPEC §2.4): [_] [/] [%] in format v2; in a v1 song [/] is the stop and only [%] is there
        v2 = self.ed.sec.version >= 2
        symbols = [tool(tr("ced.k_space"), act(lambda: ed.insert("_")), text="_", bold=True, width=38)] if v2 else []
        symbols += [tool(tr("ced.k_slash"), act(lambda: ed.insert("/")), glyph="\uE101", width=38)] if v2 else []
        symbols += [tool(tr("ced.repeat_chord"), act(lambda: ed.insert("%")), text="%", bold=True, width=38)]
        symbols += [tool(tr("ced.stop"), act(lambda: ed.insert(self.ed.sec.stop)), text="N.C.", width=44, bold=True)]
        if v2:
            mark_look.pop("strokes")             # strokes are gone in v2: a [/] for each beat
        marks = []
        on_notes = {"optional", "fermata", "diamond"}     # the marks a chord over a note may have
        # Symbols and Marks share the bottom row under the Keyboard (palette_grid): Marks takes what Symbols leaves
        sym_w = 20 + sum(s.width for s in symbols) + 6 * (len(symbols) - 1)
        marks_w = PIANO_W - GROUP_GAP - sym_w
        mark_w = (marks_w - 20 - 6 * (len(mark_look) - 1)) / len(mark_look)
        for m, look in mark_look.items():
            # symbol only (the name is in the tooltip)
            b = tool(tr(f"ced.{m}") + " · " + tr(f"ced.{m}_tip"),
                     act(lambda m=m: ed.toggle(m), (lambda m=m: host.nc_toggle(m)) if host and m in on_notes else None),
                     width=mark_w, **look)
            self.mark_buttons[m] = b if m in on_notes else row(b)
            marks.append(b)
        note_ed = (lambda: host.notes.ed) if host else None
        # the Bass switch (on/off): while on, a piano key is the chosen chord's bass (C → C/E), ♯/♭ and ↑ ↓ act on the
        # bass, ⌫ removes it; on a chord over a note as well
        bass = named(tool(tr("ced.bass_tip"), lambda e: (self.toggle_bass(), host.refresh() if host else self.refresh()),
                          text=tr("ced.bass_short"), bold=True))
        self.bass_button = bass
        steps = [named(tool(tr("ced.k_up"), act(lambda: self.transpose(1), (lambda: host.nc_transpose(1)) if host else None),
                            icon="arrow-up", width=40)),
                 named(tool(tr("ced.k_down"), act(lambda: self.transpose(-1),
                                                  (lambda: host.nc_transpose(-1)) if host else None),
                            icon="arrow-down", width=40))]
        enh = named(sharp_flat(tool(tr("ced.k_enharmonic"), act(self.switch_enharmonic,
                                                                host.nc_enharmonic if host else None),
                                    glyph=GLYPHS["sharp"], width=OCT_W)))
        piano = tool_group(tr("ned.g_piano"), [keys, piano_column(*steps), piano_column(enh, bass, width=OCT_W)])
        # Edit: the same buttons as the note palette's (edit_tools); on a chord over a note they act on the notes
        nact = (lambda name: (lambda: getattr(note_ed(), name)())) if host else (lambda name: None)
        edit_buttons = edit_tools({
            "bar_before": act(ed.add_bar_before, nact("add_bar_before")),
            "left": (lambda e: host.do(host.go_left)) if host else act(ed.left),
            "right": (lambda e: host.do(host.go_right)) if host else act(ed.right),
            "delete": act(self.erase, host.nc_erase if host else None),
            "add_bar": act(ed.add_bar, nact("add_bar")),
            "dup_bar": act(lambda: ed.add_bar(copy_current=True), nact("duplicate_bar")),
            "repeat_start": act(ed.repeat_start, nact("repeat_start")),
            "repeat_end": act(ed.repeat_end, nact("repeat_end")),
            "double_bar": act(ed.double_bar, nact("double_bar"))})
        edit_buttons["delete"].tooltip = tr("ced.k_delete")
        # what a MIDI mapping can press here (the actions' names as in the note palette where they are the same)
        mapped = {**edit_buttons, "up": steps[0], "down": steps[1], "enharmonic": enh, "bass": bass,
                  **{"beats_auto" if d is None else f"beats_{d}": b for d, b in self.dur_buttons.items()},
                  **dict(zip(["space", "slash", "repeat_chord", "stop"][-len(symbols):], symbols)),
                  **{"tie_mark" if m == "tie" else m: b for m, b in self.mark_buttons.items() if m != "strokes"}}
        self.action_buttons = mapped
        self.base_tips = {a: b.tooltip for a, b in mapped.items()}
        edit = tool_group(tr("ned.g_edit"), list(edit_buttons.values()))
        duration = tool_group(tr("ced.g_duration"), durs)
        quality = tool_group(tr("ced.g_quality"), quals)
        sym = tool_group(tr("ced.g_symbols"), [row(s) for s in symbols])
        marks_g = tool_group(tr("ced.g_marks"), marks)
        self.fields_slot = None
        own = [self.name, self.note, self.lyric]
        if self.width < RIGHT_W:               # very narrow: the groups flow and wrap
            fields = ft.Row(spacing=10, wrap=True, vertical_alignment=ft.CrossAxisAlignment.END, controls=[
                *own, ic.icon("circle-help", 18, ft.Colors.OUTLINE, tooltip=tr("ced.fields_help"))])
            return palette_layout([piano, edit, quality, duration, sym, marks_g], fields if host is None else None)
        for g, w in ((piano, PIANO_W), (edit, EDIT_W), (duration, CHORD_DUR_W), (quality, QUAL_W), (sym, sym_w),
                     (marks_g, marks_w)):
            g.width = w
        self.fields_slot = fields_slot(RIGHT_W, None if host else own, tr("ced.fields_help"))
        return palette_layout([palette_grid(self.width, piano, [edit, ft.Row(spacing=GROUP_GAP, controls=[
            quality, duration])], ft.Row(spacing=GROUP_GAP, controls=[sym, marks_g]), self.fields_slot)], None)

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
                ft.Container(expand=True), self.undo_btn, self.redo_btn]),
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
