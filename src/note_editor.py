"""The app's visual note editor (SPEC §2.12c): a dialog that draws one {start_of_notes} block in large
and edits it with the keyboard (as in notation software) or with a palette of buttons; Apply writes the
block back into the song source as one undo step. The model and its operations are in
modernsheet/notes_edit.py (no UI there); this module is only the dialog.
"""
from __future__ import annotations

import asyncio
import functools

import flet as ft
import flet.canvas as cv

from modernsheet import notes_edit as ne
from modernsheet import parse
from modernsheet import midi_in, midi_map, midi_out, report
from modernsheet import ui_icons as ic
from modernsheet.flet_view import page_shapes
from modernsheet.fonts import registry
from modernsheet.i18n import tr
from modernsheet.layout import FragmentLayout
from modernsheet.screen import screen_hits
from modernsheet.theory import note_name

SCALE = 1.45                     # pixels per point: the notes drawn larger than in the preview
SELECT = "#1E6FD9"
GROUP = "#8E44AD"                # the notes of an irregular group being written
CHORD = "#00897B"                # the chord being written (notes on one stem)
MAPPED = "#F39C12"               # border of the buttons the chosen MIDI mapping presses
FIGS = [(1, "1"), (2, "2"), (4, "4"), (8, "8"), (16, "6"), (32, "3"), (64, "5")]   # figure, key
DIGIT_FIG = {k: f for f, k in FIGS}


PAGE_ROWS = 2                  # rows of bars on one page of the editors (2 rows of 4 bars: 8 bars)


class Live:
    """The model of an editor panel as the palette's buttons see it: `live.left` calls the `left` of the panel's
    model at the moment of the click (in the visual editor of a section the model is rebuilt on undo and when the
    selection moves between chords and notes, so a method captured once would act on an old one)."""

    def __init__(self, owner):
        self._owner = owner

    def __getattr__(self, name):
        return lambda *a, **k: getattr(self._owner.ed, name)(*a, **k)


def paged_layout(song, width: float, opts: dict, first: int, cur_bar: int):
    """The editors' sheet: rows of 4 bars (2 on a narrow window), PAGE_ROWS of them from row `first`, moved
    to the page holding bar `cur_bar` if that is elsewhere. Returns (layout, display list, first row)."""
    wpt = width / SCALE
    bpl = 4 if wpt >= 420 else 2

    def make(start):
        lay = FragmentLayout(song, width=wpt, bars_per_line=bpl, rows=(start, PAGE_ROWS),
                             theme=opts.get("theme", "realbook"), chord_symbols=opts.get("chord_symbols", "text"),
                             note_names=opts.get("note_names", "letters"), notation="staff", notation_force=True)
        return lay, lay.run()
    lay, dl = make(first)
    row = lay.bar_rows.get(cur_bar)
    if row is not None and not first <= row < first + PAGE_ROWS:
        first = row - row % PAGE_ROWS
        lay, dl = make(first)
    elif first >= lay.row_count > 0:
        first = (lay.row_count - 1) - (lay.row_count - 1) % PAGE_ROWS
        lay, dl = make(first)
    return lay, dl, first


FIELD_EXTRA = 44                 # room in a field for its ✓ and X, beside the text
FIELD_ICON = 22                  # the ✓ and the X: small, so the field keeps its dense height and its text centred


def field_action(icon: str, tip: str, color, on_click) -> ft.Control:
    """A small round button inside a field (as tall as its text: a 40 px IconButton made the field taller and
    pushed the text off the line of the buttons)."""
    return ft.Container(content=ic.icon(icon, 15, color), width=FIELD_ICON, height=FIELD_ICON, border_radius=FIELD_ICON / 2,
                        alignment=ft.Alignment.CENTER, tooltip=tip, on_click=on_click)     # no ink: no focus


def text_field(owner, label: str | None, width: float, apply) -> ft.TextField:
    """A field of the editors (chord, syllable, annotation): the green ✓ at its right applies what is written,
    as Enter does; the X, shown while it has text, clears it (as the library's search). `owner`: the dialog (do,
    focus_in/out). Without a label it looks like the palette's buttons (white, their border, corners and height),
    for a field_group, whose title names it."""
    plain = dict(height=TOOL_H, filled=True, fill_color=ft.Colors.SURFACE, bgcolor=ft.Colors.SURFACE, border_radius=8,
                 border_width=1, border_color=TOOL_BORDER, focused_border_width=1.5, focused_border_color=SELECT_RING,
                 text_size=14, color=ft.Colors.ON_SURFACE_VARIANT,
                 content_padding=ft.Padding.only(left=12, right=4, top=0, bottom=0)) if label is None else {}
    f = ft.TextField(label=label, dense=True, width=width + FIELD_EXTRA, autocorrect=False, smart_quotes_type=False,
                     smart_dashes_type=False, on_focus=owner.focus_in, on_blur=owner.focus_out, **plain,
                     on_change=lambda e: None,          # the text typed reaches f.value, for the ✓
                     on_submit=lambda e: owner.do(lambda: apply(e.control.value)))
    clear = field_action("x", tr("ed.clear_field"), ft.Colors.BLUE_GREY_500, lambda e: owner.do(lambda: apply("")))
    # suffix_icon, not suffix: Material centres it in the field (a suffix sits on the top of the text line)
    f.suffix_icon = ft.Row(tight=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
        field_action("check", tr("ed.confirm_field"), ft.Colors.GREEN_600,
                     lambda e: owner.do(lambda: apply(f.value or ""))), clear, ft.Container(width=6)])
    f.suffix_icon_size_constraints = ft.BoxConstraints(min_width=0, min_height=0)
    f.data = clear
    return f


def field_group(title: str, field: ft.Control) -> ft.Container:
    """A field in a titled box, like a group of the palette (tool_group)."""
    return tool_group(title, [field])


def show_clear(*fields: ft.TextField):
    for f in fields:
        f.data.visible = bool(f.value) and not f.disabled


# SMuFL glyphs of the music font (MS Hand, the app's own): the palettes show real music symbols
GLYPHS = {1: "\uE1D2", 2: "\uE1D3", 4: "\uE1D5", 8: "\uE1D7", 16: "\uE1D9", 32: "\uE1DB", 64: "\uE1DD",
          "rest": "\uE4E5", "bar_rest": "\uE4E3", "sharp": "\uE262", "flat": "\uE260", "natural": "\uE261",
          "dot": "\uE1E7", "fermata": "\uE4C0", "repeat_start": "\uE040", "repeat_end": "\uE041",
          "double_bar": "\uE031", "tuplet": "\uE883"}
TOOL_H = 38
SELECT_RING = ft.Colors.BLUE_400      # the border of a field being typed in


@functools.cache
def glyph_extent(ch: str) -> tuple[float, float]:
    """Bottom and top of a glyph of the music font, in em from the baseline (from its outline)."""
    from fontTools.ttLib import TTFont
    face = registry("realbook").faces["Hand"]
    f = TTFont(str(face.path), lazy=True)
    g = f["glyf"][f.getBestCmap()[ord(ch)]]
    upm = f["head"].unitsPerEm
    lo, hi = (g.yMin / upm, g.yMax / upm) if hasattr(g, "yMin") else (0.0, 1.0)
    f.close()
    return lo, hi


def music_glyph(ch: str, size: float, height: float, width: float) -> ft.Control:
    """A music glyph centred in a height × width box: placed from its own outline (SMuFL glyphs sit on the
    staff's baseline, far from the middle of a text line)."""
    lo, hi = glyph_extent(ch)
    size = min(size, (height - 8) / max(hi - lo, 0.05))
    ratio = registry("realbook").faces["Hand"].baseline_ratio
    top = (height - (hi - lo) * size) / 2 - ratio * size + hi * size
    return ft.Stack(width=width, height=height, controls=[
        ft.Text(ch, font_family="Hand", size=size, color=ft.Colors.ON_SURFACE, top=top, left=0, right=0,
                text_align=ft.TextAlign.CENTER, style=ft.TextStyle(height=1.0))])
TOOL_BORDER = ft.Colors.with_opacity(0.18, ft.Colors.ON_SURFACE)


def tool(tip: str, on_click, *, text: str | None = None, icon: str | None = None, glyph: str | None = None,
         label: str | None = None, width: float | None = None, glyph_size: float = 26, glyph_dy: float = 0,
         bold: bool = False, text_size: float = 14) -> ft.Container:
    """A palette button: a Lucide icon, a music glyph or a short text, with an optional label after it."""
    parts: list[ft.Control] = []
    if icon:
        parts.append(ic.icon(icon, 18, ft.Colors.ON_SURFACE_VARIANT))
    if glyph:
        parts.append(music_glyph(glyph, glyph_size, TOOL_H - 2, (width or 30) - 2))
    if text:
        # one weight for every palette button (`bold` is kept for the callers, it no longer changes the look)
        parts.append(ft.Text(text, size=text_size, color=ft.Colors.ON_SURFACE_VARIANT))     # as the labels
    if label:
        parts.append(ft.Text(label, size=13, color=ft.Colors.ON_SURFACE_VARIANT))
    return ft.Container(
        content=ft.Row(parts, spacing=6, tight=True, alignment=ft.MainAxisAlignment.CENTER,
                       vertical_alignment=ft.CrossAxisAlignment.CENTER),
        width=width, height=TOOL_H, border_radius=8, bgcolor=ft.Colors.SURFACE,
        alignment=ft.Alignment.CENTER if width else None, clip_behavior=ft.ClipBehavior.HARD_EDGE,
        padding=ft.Padding.symmetric(horizontal=0 if width else 10, vertical=0 if width or glyph else 8),
        # no ink: a container with ink can take the keyboard focus, and the arrow keys would then walk the palette
        # (Flutter's directional focus) besides moving the cursor on the sheet
        border=ft.Border.all(1, TOOL_BORDER), tooltip=tip, on_click=on_click)


def tool_group(title: str, controls: list[ft.Control]) -> ft.Container:
    """A titled box of related buttons in a palette."""
    return ft.Container(
        bgcolor=ft.Colors.with_opacity(0.045, ft.Colors.ON_SURFACE), border_radius=12,
        padding=ft.Padding.only(left=10, right=10, top=6, bottom=10),
        content=ft.Column(tight=True, spacing=6, controls=[
            ft.Text(title.upper(), size=10, weight=ft.FontWeight.W_700, color=ft.Colors.BLUE_GREY_500),
            ft.Row(wrap=True, spacing=6, run_spacing=6, controls=controls)]))


def action_look(action: str) -> tuple[str, dict]:
    """Tooltip and tool() look of a palette action (midi_map.ACTIONS): the mapping window shows the same
    buttons as the palette."""
    if action.startswith("fig"):
        f = int(action[3:])
        return tr("ned.k_fig", k=dict(FIGS)[f]), dict(glyph=GLYPHS[f], width=40, glyph_dy=-12)
    return {
        "rest": (tr("ned.k_rest"), dict(glyph=GLYPHS["rest"], width=40, glyph_dy=-6)),
        "bar_rest": (tr("ned.k_bar_rest"), dict(glyph=GLYPHS["bar_rest"], width=40, glyph_dy=-4)),
        "chord": (tr("ned.k_chord"), dict(icon="rows-3", label=tr("ned.chord_mode"))),
        "sharp": (tr("ned.k_sharp"), dict(glyph=GLYPHS["sharp"], width=40, glyph_dy=-6)),
        "flat": (tr("ned.k_flat"), dict(glyph=GLYPHS["flat"], width=40, glyph_dy=-6)),
        "natural": (tr("ned.k_natural"), dict(glyph=GLYPHS["natural"], width=40, glyph_dy=-6)),
        "up": (tr("ned.k_up"), dict(icon="arrow-up", width=40)),
        "down": (tr("ned.k_down"), dict(icon="arrow-down", width=40)),
        "oct_up": (tr("ned.k_oct_up"), dict(icon="chevrons-up", label="8va")),
        "oct_down": (tr("ned.k_oct_down"), dict(icon="chevrons-down", label="8va")),
        "left": (tr("ned.k_left"), dict(icon="arrow-left", width=40)),
        "right": (tr("ned.k_right"), dict(icon="arrow-right", width=40)),
        "delete": (tr("ned.k_delete"), dict(icon="delete", width=40)),
        "add_bar": (tr("ned.k_add_bar"), dict(icon="plus", label=tr("ned.bar"))),
        "del_bar": (tr("ned.del_bar_tip"), dict(icon="minus", label=tr("ned.bar"))),
        "undo": (tr("ned.k_undo"), dict(icon="undo-2", width=40)),
        "redo": (tr("ned.k_redo"), dict(icon="redo-2", width=40)),
        "dot": (tr("ned.k_dot"), dict(glyph=GLYPHS["dot"], width=40, glyph_dy=-10)),
        "tie": (tr("ned.k_tie"), dict(text="⌒", text_size=18, label=tr("ned.tie"))),
        "group": (tr("ned.k_group"), dict(text="⌈3⌉", bold=True, label=tr("ned.group"))),
        "ungroup": (tr("ned.k_ungroup"), dict(icon="x", width=40)),
    }[action]


def event_text(key: str | None) -> tuple[str, str]:
    """How an event key reads, on two lines: ("Nota C2", "can. 10"), ("CC 20 = 127", "can. 1")…; ("—", "") for none."""
    if not key:
        return "—", ""
    kind, num, ch, value = midi_map.describe(key)
    what = tr("midi.ev_note", n=midi_map.note_name(num)) if kind == "note" else \
        f"CC {num} = {value}" if kind == "cc" else f"{kind.upper()} {num}"
    return what, tr("midi.ev_channel", c=ch)


def palette_layout(groups: list[ft.Control], fields: ft.Control | None) -> ft.Control:
    """The palette's groups of buttons, then (on their own; in the visual editor of a section they are common
    to its palettes and live there) the fields."""
    return ft.Column(tight=True, spacing=10, controls=[
        ft.Row(wrap=True, spacing=10, run_spacing=10, vertical_alignment=ft.CrossAxisAlignment.START, controls=groups),
        *([fields] if fields is not None else [])])


def tuplet_name(n: int) -> str:
    """terzina, quintina, sestina… (gruppo di N beyond the named ones)."""
    return tr(f"ned.tuplet.{n}") if 2 <= n <= 7 else tr("ned.tuplet.n", n=n)


def editor_actions(dialog: ft.AlertDialog, page: ft.Page, done, changed):
    """Cancel / Apply at the bottom of an editor. Cancel with changes asks first, in place of the buttons:
    the changes would be lost (Keep editing / Discard changes)."""
    def normal(e=None):
        dialog.actions = [ft.TextButton(tr("cancel"), on_click=ask),
                          ft.FilledButton(tr("ned.apply"), on_click=lambda e: done(True))]
        if e is not None:
            page.update()

    def ask(e):
        try:
            unchanged = not changed()
        except Exception as err:               # noqa: BLE001 — a broken state must never lock the dialog in
            report.remember(err)
            unchanged = False                   # ask, and Discard closes it
        if unchanged:
            done(False)
            return
        dialog.actions = [
            ft.Text(tr("ed.discard_ask"), size=13, color=ft.Colors.ORANGE_900),
            ft.TextButton(tr("ed.keep_editing"), on_click=normal),
            ft.FilledButton(tr("ed.discard"), bgcolor=ft.Colors.RED_700, color=ft.Colors.WHITE,
                            on_click=lambda e: done(False))]
        page.update()
    normal()


class Pager:
    """◀ page n of m ▶ under the editors' sheet (shown only when there is more than one page)."""

    def __init__(self, on_page):
        self.on_page = on_page
        self.text = ft.Text("", size=12, color=ft.Colors.BLUE_GREY_700)
        self.prev = ic.button("chevron-left", tr("ed.page_prev"), lambda e: self.on_page(-1), size=18)
        self.next = ic.button("chevron-right", tr("ed.page_next"), lambda e: self.on_page(1), size=18)
        self.row = ft.Row(spacing=0, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                          controls=[self.prev, self.text, self.next])

    def update(self, first: int, rows: int):
        pages = max(1, -(-rows // PAGE_ROWS))
        page = first // PAGE_ROWS + 1
        self.row.visible = pages > 1
        self.text.value = tr("ed.page_of", page=page, pages=pages)
        ic.set_enabled(self.prev, page > 1)
        ic.set_enabled(self.next, page < pages)


class NoteDialog:
    """One editing session of a notes block. `await run()` returns the new block text, or None."""

    def __init__(self, page: ft.Page, block: ne.Block, opts: dict, midi_input: str | None = None,
                 on_midi_input=None, mappings: dict | None = None, mapping: str | None = None, on_mapping=None,
                 host=None):
        self.page = page
        self.host = host                          # the visual editor of a section (visual_editor.py), or None
        self.midi_input = midi_input              # MIDI keyboard chosen in this window (remembered by the app)
        self.on_midi_input = on_midi_input        # called with the new choice, to remember it
        self.listener = None
        self.mappings = mappings or {}            # name → {action: event key} (Settings.midi_mappings)
        self.mapping = mapping if mapping in self.mappings else None
        self.on_mapping = on_mapping
        self.loop: asyncio.AbstractEventLoop | None = None
        self.ed = ne.Editor(block)
        self.opts = opts
        self.names = opts.get("note_names", "letters")
        self.typing = False                       # a text field of the dialog has the focus
        self.message = ""                         # shown once on the status line (e.g. "Triplet created")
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
        self.status = ft.Text("", size=12, expand=True)
        self.first, self.rows, self.bar_rows = 0, 0, {}          # page shown: its first row (paged_layout)
        self.pager = Pager(self.turn)
        self.undo_btn = ic.button("undo-2", tr("ned.k_undo"), lambda e: self.do(self.ed.undo))
        self.redo_btn = ic.button("redo-2", tr("ned.k_redo"), lambda e: self.do(self.ed.redo))
        self.chord = text_field(self, tr("ned.chord"), 150, lambda v: self.ed.set_chord(v))
        self.lyric = text_field(self, tr("ned.lyric"), 150, lambda v: self.ed.set_lyric(v))
        self.fig_buttons: dict[int, ft.Control] = {}
        self.action_buttons: dict[str, ft.Control] = {"undo": self.undo_btn, "redo": self.redo_btn}
        self.base_tips: dict[str, str] = {"undo": tr("ned.k_undo"), "redo": tr("ned.k_redo")}
        self.legend = ft.Row(tight=True, spacing=6, visible=False, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                             controls=[ft.Container(width=18, height=14, border_radius=4, border=ft.Border.all(2, MAPPED)),
                                       ft.Text("", size=11, color=ft.Colors.BLUE_GREY_700)])
        self.midi_dd = ft.Dropdown(dense=True, width=240, text_size=13, tooltip=tr("ned.midi_tip"),
                                   leading_icon=ft.Container(ic.icon("keyboard-music", 18, ft.Colors.PRIMARY),
                                                             padding=ft.Padding.only(left=12, right=8)),
                                   on_select=lambda e: self.choose_midi(e.control.value))
        self.map_dd = ft.Dropdown(dense=True, width=200, text_size=13, tooltip=tr("ned.mapping_tip"),
                                  leading_icon=ft.Container(ic.icon("sliders-horizontal", 18, ft.Colors.PRIMARY),
                                                            padding=ft.Padding.only(left=12, right=8)),
                                  on_select=lambda e: self.choose_mapping(e.control.value))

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
        scale = SCALE
        lay, dl, self.first = paged_layout(song, self.width, self.opts, self.first, self.ed.cur.bar)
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
        """Over the drawn sheet (self.hits, bars numbered as the block's measures): the current note, the caret,
        bars that do not fill their time signature; then the status line and the fields."""
        block = self.ed.block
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
        if (ch := self.ed.building()) is not None:   # the chord being written: a teal frame around its stem
            pos = self.ed.current_pos()
            for kind, b, i, x, y, w, hh in self.hits:
                if kind == "note" and (b, i) == pos:
                    shapes.append(cv.Rect(x - 3, y - 6, w + 6, hh + 12, border_radius=5, paint=ft.Paint(
                        color=CHORD, stroke_width=1.5, style=ft.PaintingStyle.STROKE)))
        if self.ed.group_on:                    # the notes going into the group: tinted, with their count above
            boxes = [(x, y, w, hh) for kind, b, i, x, y, w, hh in self.hits
                     if kind == "note" and (b, i) in set(self.ed.group_notes())]
            if boxes:
                x0 = min(x for x, *_ in boxes) - 2
                x1 = max(x + w for x, _, w, _ in boxes) + 2
                top = min(y for _, y, *_ in boxes) - 6
                bottom = max(y + hh for _, y, _, hh in boxes) + 4
                shapes.append(cv.Rect(x0, top, x1 - x0, bottom - top, border_radius=5, paint=ft.Paint(
                    color=ft.Colors.with_opacity(0.14, GROUP), style=ft.PaintingStyle.FILL)))
                pen = ft.Paint(color=GROUP, stroke_width=1.5, style=ft.PaintingStyle.STROKE)
                shapes += [cv.Line(x0, top + 5, x0, top, paint=pen), cv.Line(x0, top, x1, top, paint=pen),
                           cv.Line(x1, top, x1, top + 5, paint=pen),
                           cv.Text((x0 + x1) / 2 - 4, top - 16, str(len(boxes)),
                                   style=ft.TextStyle(size=12, weight=ft.FontWeight.W_700, color=GROUP))]
        self.overlay.shapes = shapes
        # the status line: where the cursor is, how full its bar is
        m = self.ed.cur.bar
        beats, need = block.beats_of(m), block.bar_beats
        q = lambda x: f"{float(x) * block.den / 4:.2f}".rstrip("0").rstrip(".")   # in units of the time signature
        fill = block.fill(m)
        # in the visual editor only a bar that does not fill its time is said (its status line shows the hint otherwise)
        beats_text = tr("ned.beats", beats=q(beats), need=q(need), den=block.den)
        where = tr("ned.status", bar=m + 1, bars=len(block.measures), beats=q(beats), need=q(need), den=block.den)
        self.status.value = ("" if not fill else beats_text) if self.host is not None else where
        if fill:
            self.status.value += "  ·  " + tr("ned.short" if fill < 0 else "ned.long")
        self.status.color = ft.Colors.ORANGE_900 if fill else ft.Colors.BLUE_GREY_700
        if self.ed.chord_on:
            ch = self.ed.building()
            self.status.value = tr("ned.chord_status", n=len(ch.heads)) if ch else tr("ned.chord_ready")
            self.status.color = CHORD
        elif self.ed.group_on:
            n = len(self.ed.group_notes())
            self.status.value = tr("ned.group_status", n=n) + (f" ({tuplet_name(n)})" if n >= 2 else "")
            self.status.color = GROUP
        elif self.message:
            self.status.value = "  ·  ".join(p for p in (self.status.value, self.message) if p)
        self.message = ""
        self.mark_mapped()                      # before Chord / Group: their "on" border wins
        self.chord_btn.bgcolor = ft.Colors.with_opacity(0.18, CHORD) if self.ed.chord_on else ft.Colors.SURFACE
        if self.ed.chord_on:
            self.chord_btn.border = ft.Border.all(1.5, CHORD)
        self.group_btn.bgcolor = ft.Colors.with_opacity(0.18, GROUP) if self.ed.group_on else ft.Colors.SURFACE
        if self.ed.group_on:
            self.group_btn.border = ft.Border.all(1.5, GROUP)
        ev = self.ed.current()
        can = bool(ev and ev.group and not self.ed.group_on)
        self.ungroup_btn.disabled = not can
        self.ungroup_btn.content.controls[0] = ic.icon("x", 18, ft.Colors.RED_600 if can else ft.Colors.GREY_400)
        self.chord.value = (ev.chord or "") if ev else ""
        self.lyric.value = (ev.lyric or "") if ev else ""
        self.chord.disabled = self.lyric.disabled = ev is None
        show_clear(self.chord, self.lyric)
        for f, btn in self.fig_buttons.items():
            on = (ev.fig if ev and not ev.bar_rest else self.ed.fig) == f
            btn.bgcolor = ft.Colors.with_opacity(0.15, SELECT) if on else ft.Colors.SURFACE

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

    def toggle_group(self):
        """The Group switch: on collects the notes inserted next, off makes them an irregular group."""
        was = self.ed.group_on
        n = self.ed.toggle_group()
        if was:
            self.message = tr("ned.group_made", name=tuplet_name(n)) if n else tr("ned.group_none")

    # ---- MIDI keyboard: notes played go in like typed ones (midi_in, in another thread → the app's loop)
    MIDI_NONE = "\u2205"

    def fill_midi(self):
        names = midi_in.inputs()
        opts = [ft.DropdownOption(key=self.MIDI_NONE, text=tr("ned.midi_none"))]
        opts += [ft.DropdownOption(key=n, text=n) for n in names]
        if self.midi_input and self.midi_input not in names:
            opts.append(ft.DropdownOption(key=self.midi_input, text=tr("midi.missing", port=self.midi_input)))
        self.midi_dd.options = opts
        self.midi_dd.value = self.midi_input or self.MIDI_NONE
        self.midi_dd.visible = midi_out.supported()
        self.map_dd.options = [ft.DropdownOption(key=self.MIDI_NONE, text=tr("ned.mapping_none"))] + \
            [ft.DropdownOption(key=n, text=n) for n in self.mappings]
        self.map_dd.value = self.mapping or self.MIDI_NONE
        self.map_dd.visible = self.midi_dd.visible and bool(self.mappings)

    def choose_mapping(self, value):
        self.mapping = None if value in (None, self.MIDI_NONE) else value
        if self.on_mapping:
            self.on_mapping(self.mapping)
        self.refresh()

    def open_midi(self):
        if self.listener:
            self.listener.close()
            self.listener = None
        if not self.midi_input or not midi_out.supported():
            return
        try:
            self.listener = midi_in.listen(self.midi_input, self.midi_from_thread)
        except midi_out.MidiError as err:
            self.message = tr("ned.midi_failed", err=err)

    def choose_midi(self, value):
        self.midi_input = None if value in (None, self.MIDI_NONE) else value
        if self.on_midi_input:
            self.on_midi_input(self.midi_input)
        self.open_midi()
        self.refresh()

    def midi_from_thread(self, ev):
        if self.loop is not None:
            self.loop.call_soon_threadsafe(self.midi_event, ev)

    def midi_event(self, ev):
        """A MIDI event from the keyboard: the action it is mapped to, otherwise (a note-on) a note."""
        if self.fut is None or self.fut.done() or self.typing:
            return
        action = midi_map.action_for(self.mappings.get(self.mapping) or {}, ev.key)
        if self.host is not None and not self.host.notes_active():
            # the visual editor is on the chords: no notes written there, but the mapped arrows and undo still work,
            # so that a pad that went on into a row of chords can come back
            if action in midi_map.ON_CHORDS:
                self.host.do(self.actions()[action])
            return
        if action:
            self.do(self.actions()[action])
        elif ev.kind == "note":
            self.do(lambda: self.ed.midi_note(ev.number))

    def register(self, action: str, control: ft.Control) -> ft.Control:
        """A palette button of a mappable action (midi_map.ACTIONS): mark_mapped() can mark it."""
        self.action_buttons[action] = control
        self.base_tips[action] = control.tooltip
        return control

    def mark_mapped(self):
        """The buttons the chosen MIDI mapping presses get an orange border, and their event in the tooltip;
        the legend next to the status line says so."""
        mapping = self.mappings.get(self.mapping) or {}
        for action, c in self.action_buttons.items():
            key = mapping.get(action)
            what = " · ".join(x for x in event_text(key) if x) if key else ""
            c.tooltip = self.base_tips[action] + (f"\nMIDI: {what}" if key else "")
            if isinstance(c, ft.IconButton):
                c.style = ft.ButtonStyle(side=ft.BorderSide(2, MAPPED)) if key else None
            else:
                c.border = ft.Border.all(2, MAPPED) if key else ft.Border.all(1, TOOL_BORDER)
        self.legend.visible = bool(mapping)
        self.legend.controls[1].value = tr("ned.mapped_legend", name=self.mapping or "")

    def undo_action(self):
        self.ed.undo()

    def redo_action(self):
        self.ed.redo()

    def actions(self) -> dict:
        """What every palette action does (midi_map.ACTIONS), for the MIDI mappings."""
        ed = Live(self)
        acts = {f"fig{f}": (lambda f=f: ed.duration(f)) for f, _ in FIGS}
        acts.update({
            "rest": ed.rest, "bar_rest": lambda: ed.rest(bar=True), "chord": ed.toggle_chord,
            "sharp": lambda: ed.accidental(1), "flat": lambda: ed.accidental(-1), "natural": lambda: ed.accidental(0),
            "up": lambda: ed.step(1), "down": lambda: ed.step(-1), "oct_up": lambda: ed.step(7),
            "oct_down": lambda: ed.step(-7), "left": self.host.go_left if self.host else ed.left,
            "right": self.host.go_right if self.host else ed.right, "delete": ed.backspace,
            "add_bar": ed.add_bar, "del_bar": ed.delete_bar, "undo": self.undo_action, "redo": self.redo_action,
            "dot": ed.dot, "tie": ed.toggle_tie, "group": self.toggle_group, "ungroup": ed.ungroup})
        return acts

    def do(self, action):
        try:
            action()
        except Exception as err:               # noqa: BLE001 — an editing bug: said, remembered, the dialog stays usable
            report.remember(err)
            self.message = tr("ved.action_failed", err=f"{type(err).__name__}: {err}")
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
            "Page Up": lambda: self.turn(-1), "Page Down": lambda: self.turn(1),
            "Backspace": ed.backspace, "Delete": ed.delete, "Enter": ed.add_bar,
            "Arrow Up": lambda: ed.step(7 if e.shift else 1), "Arrow Down": lambda: ed.step(-7 if e.shift else -1),
            ".": ed.dot, "Period": ed.dot, "L": ed.toggle_tie,
            "+": lambda: ed.accidental(1), "=": lambda: ed.accidental(1), "#": lambda: ed.accidental(1),
            "-": lambda: ed.accidental(-1), "Minus": lambda: ed.accidental(-1),
            "0": lambda: ed.accidental(0), "N": lambda: ed.accidental(0),
            "R": lambda: ed.rest(bar=e.shift), "T": self.toggle_group,
            "K": ed.toggle_chord,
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
        ed = Live(self)
        do = lambda action: (lambda e: self.do(action))           # noqa: E731
        wide = 48 if self.names == "italian" else 40
        notes = [tool(tr("ned.k_note", k=n), do(lambda n=n: ed.note(n)), text=note_name(n, self.names), width=wide,
                      bold=True) for n in "CDEFGAB"]
        reg = self.register
        rests = [reg("rest", tool(tr("ned.k_rest"), do(lambda: ed.rest()), glyph=GLYPHS["rest"], width=40, glyph_dy=-6)),
                 reg("bar_rest", tool(tr("ned.k_bar_rest"), do(lambda: ed.rest(bar=True)), glyph=GLYPHS["bar_rest"],
                                      width=40, glyph_dy=-4))]
        figs = []
        for f, k in FIGS:
            b = tool(tr("ned.k_fig", k=k), do(lambda f=f: ed.duration(f)), glyph=GLYPHS[f], width=40, glyph_dy=-12)
            self.fig_buttons[f] = reg(f"fig{f}", b)
            figs.append(b)
        self.group_btn = reg("group", tool(tr("ned.k_group"), lambda e: self.do(self.toggle_group), text="⌈3⌉", bold=True,
                              label=tr("ned.group")))
        # always there (the palette never moves): a red X on a note of a group, grey and disabled elsewhere
        self.ungroup_btn = reg("ungroup", tool(tr("ned.k_ungroup"), do(ed.ungroup), icon="x", width=40))
        self.chord_btn = reg("chord", tool(tr("ned.k_chord"), do(ed.toggle_chord), icon="rows-3", label=tr("ned.chord_mode")))
        # Duration last: "Ungroup" appears and disappears there, so nothing after it moves
        groups = [
            # Edit first, where the chord-on-note palette of the visual editor has it too
            tool_group(tr("ned.g_edit"), [
                # hosted: ← → walk all the section's bars, chords and notes (VisualDialog.go_left / go_right)
                reg("left", tool(tr("ned.k_left"), (lambda e: self.host.do(self.host.go_left)) if self.host
                                 else do(ed.left), icon="arrow-left", width=40)),
                reg("right", tool(tr("ned.k_right"), (lambda e: self.host.do(self.host.go_right)) if self.host
                                  else do(ed.right), icon="arrow-right", width=40)),
                reg("delete", tool(tr("ned.k_delete"), do(ed.backspace), icon="delete", width=40)),
                reg("add_bar", tool(tr("ned.k_add_bar"), do(ed.add_bar), icon="plus", label=tr("ned.bar"))),
                reg("del_bar", tool(tr("ned.del_bar_tip"), do(ed.delete_bar), icon="minus", label=tr("ned.bar")))]),
            tool_group(tr("ned.g_insert"), notes + rests + [self.chord_btn]),
            tool_group(tr("ned.g_pitch"), [
                reg("sharp", tool(tr("ned.k_sharp"), do(lambda: ed.accidental(1)), glyph=GLYPHS["sharp"], width=40, glyph_dy=-6)),
                reg("flat", tool(tr("ned.k_flat"), do(lambda: ed.accidental(-1)), glyph=GLYPHS["flat"], width=40, glyph_dy=-6)),
                reg("natural", tool(tr("ned.k_natural"), do(lambda: ed.accidental(0)), glyph=GLYPHS["natural"], width=40, glyph_dy=-6)),
                reg("up", tool(tr("ned.k_up"), do(lambda: ed.step(1)), icon="arrow-up", width=40)),
                reg("down", tool(tr("ned.k_down"), do(lambda: ed.step(-1)), icon="arrow-down", width=40)),
                reg("oct_up", tool(tr("ned.k_oct_up"), do(lambda: ed.step(7)), icon="chevrons-up", label="8va")),
                reg("oct_down", tool(tr("ned.k_oct_down"), do(lambda: ed.step(-7)), icon="chevrons-down", label="8va"))]),
            tool_group(tr("ned.g_duration"), figs + [
                reg("dot", tool(tr("ned.k_dot"), do(ed.dot), glyph=GLYPHS["dot"], width=40, glyph_dy=-10)),
                reg("tie", tool(tr("ned.k_tie"), do(ed.toggle_tie), text="⌒", text_size=18, label=tr("ned.tie"))),
                self.group_btn, self.ungroup_btn]),
        ]
        fields = ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.END, controls=[
            self.chord, self.lyric,
            ft.Text(tr("ned.fields_help"), size=11, color=ft.Colors.BLUE_GREY_500, expand=True)])
        return palette_layout(groups, fields if self.host is None else None)

    async def run(self) -> str | None:
        self.loop = asyncio.get_running_loop()
        self.fut = self.loop.create_future()
        self.fill_midi()
        self.open_midi()

        def done(ok: bool):
            self.page.pop_dialog()
            if not self.fut.done():
                self.fut.set_result(ok)

        palette = self.palette()
        self.original = self.ed.block.write()
        self.draw()
        self.history_buttons()
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("music", 22, ft.Colors.PRIMARY), ft.Text(tr("ned.title")), ft.Container(expand=True), self.midi_dd, self.map_dd, self.undo_btn, self.redo_btn]),
            content=ft.Container(width=self.width, content=ft.Column(
                tight=True, spacing=10, scroll=ft.ScrollMode.AUTO, controls=[
                    self.sheet_box,
                    ft.Row([self.status, self.legend, self.pager.row], vertical_alignment=ft.CrossAxisAlignment.CENTER),
                    palette])),
            actions_alignment=ft.MainAxisAlignment.END)
        editor_actions(dialog, self.page, done, lambda: self.ed.block.write() != self.original)
        self.page.show_dialog(dialog)
        self.page.update()
        try:
            ok = await self.fut
        finally:
            if self.listener:
                self.listener.close()
                self.listener = None
        new = self.ed.block.write()
        return new if ok and new != self.original else None
