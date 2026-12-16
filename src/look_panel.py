"""The Appearance panel over the sheet (SPEC §8.2), a part of main.App: how the open song is shown.

Three tabs (page, chords and notes, sizes). Every option is a box of the visual editor's palette, its name above and its
buttons (the palette's) under it, as wide as they are: the boxes go side by side as the room allows (a phone, a tablet,
the editor open beside). Every option works the same way (SPEC §8.2): the sheet shows the app's preferences, over them the song's own directives
({theme}, {view}, {chord_size} …), and over those what is changed here, which is a **trial** for this view only. One
"Save in the song" writes all the changes into the song's header (one undo step); "Drop trial" goes back to the song."""
from __future__ import annotations

import time
from dataclasses import dataclass

import flet as ft

import palette as pal
from note_editor import SELECT, TOOL_BORDER, tool, tool_group

from modernsheet import blocks, fonts, lyrics_look, ui_icons as ic
from modernsheet.i18n import tr, tr_count
from modernsheet.model import row_spacing_factor
from modernsheet.settings import SIZE_KEYS, SIZE_RANGE

TABS = ("page", "chords", "sizes")
# the options of each tab; each one is a directive of the song's header with the same name
TAB_KEYS = {"page": ("view", "theme", "font", "bar_width", "columns", "orientation", "pdf_notes"),
            "chords": ("chords", "chord_symbols", "note_names", "label_colors", "notation", "voicings"),
            "sizes": (*SIZE_KEYS, "row_spacing")}
LOOK_KEYS = tuple(k for keys in TAB_KEYS.values() for k in keys)
DEFAULTS = {"view": "lead", "columns": "1", "orientation": "portrait", "chords": "show", "voicings": "hide",
            "pdf_notes": "show"}     # not preferences: what a song is without them
ROW_NAMES = {"compact": 75, "normal": 100, "wide": 130, "extra": 160}
CHART_ONLY = "_chart_only"      # in song_look: the song is only a chordsheet.com draft, drawn in the grid style
HAS_PDF_NOTES = "_pdf_notes"    # in song_look: the song has notes over its external PDF's pages ({highlight}, {pen}…)
PDF_MOVED = "_pdf_moved"        # in song_look: its Modern Sheet PDF is seen transposed, redrawn: its notes hidden by default
PDF_SONG_LOOK = "_pdf_song_look"    # in song_look: the look the redrawn attached song brings (modernsheet.pdf_song_look)
EXT_ONLY = "_ext_only"          # in song_look: the song is only an external text ("text") or PDF ("pdf"; "pdf_song": a
#                                 Modern Sheet PDF seen transposed, drawn from its .chs), {ext}
# what still acts on a song that is only an external file (SPEC §2.2c): a text's header is in the style and font
# chosen, on the page chosen; a PDF's pages only take the page's orientation
EXT_KEYS = {"text": ("theme", "font", "orientation"), "pdf": ("orientation", "pdf_notes"),
            "pdf_song": ("theme", "font", "orientation", "pdf_notes", "chord_symbols", "note_names", "label_colors",
                         "chord_size", "note_size")}       # a Modern Sheet PDF seen transposed: drawn from its .chs (SPEC §2.2c)
OFF_OPACITY = 0.38              # an option that does nothing on the sheet shown: there, but greyed and not active
SIZE_STEP = 10
EDGE_COLOR = ft.Colors.OUTLINE_VARIANT
BTN_H = 34                                           # the buttons, a little lower than the visual editor's palette


@dataclass
class Segment:
    value: str
    text: str
    tooltip: str | None = None


class Choice:
    """One of a few values, drawn as the visual editor's palette buttons (note_editor.tool): the one in use lit up as
    a palette's chosen duration. `selected` and `segments` as a SegmentedButton's, which it replaced."""

    def __init__(self, options: list[tuple[str, str, str | None]], on_change):
        self.on_change = on_change
        self.control = ft.Row(spacing=6, wrap=True, run_spacing=6)
        self._selected: list[str] = []
        self.segments = [Segment(*o) for o in options]

    @property
    def segments(self) -> list[Segment]:
        return self._segments

    @segments.setter
    def segments(self, segments: list[Segment]):
        self._segments = list(segments)
        self.buttons = {}
        for s in self._segments:
            b = tool(s.tooltip or s.text, lambda e, v=s.value: self.pick(v), text=s.text, text_size=13)
            # lower than the palette's: no vertical padding, the label centred in the height (with it, it sat low)
            b.height, b.padding = BTN_H, ft.Padding.symmetric(horizontal=10)
            b.content.height = BTN_H - 2                     # inside the border: its row centres the label
            self.buttons[s.value] = b
        self.control.controls = list(self.buttons.values())
        self.selected = self._selected or [self._segments[0].value]

    @property
    def selected(self) -> list[str]:
        return self._selected

    @selected.setter
    def selected(self, values: list[str]):
        self._selected = list(values)
        for v, b in self.buttons.items():
            on = v in self._selected
            b.bgcolor = ft.Colors.with_opacity(0.15, ft.Colors.PRIMARY) if on else ft.Colors.SURFACE
            b.border = ft.Border.all(1, ft.Colors.with_opacity(0.55, ft.Colors.PRIMARY) if on else TOOL_BORDER)
            label = b.content.controls[-1]
            label.color = ft.Colors.PRIMARY if on else ft.Colors.ON_SURFACE_VARIANT
            label.weight = ft.FontWeight.W_600 if on else ft.FontWeight.W_400

    def pick(self, value: str):
        if self.on_change and [value] != self._selected:
            self.on_change(value)


def choice(options: list[tuple[str, str, str | None]], on_change) -> Choice:
    return Choice(options, on_change)


def font_options(theme: str) -> list[tuple[str, str, str]]:
    """The choices of a style's fonts, for a `choice`."""
    return [(f, tr(f"ed.font.{f}"), tr(f"ed.font_tip.{f}")) for f in fonts.THEME_FONTS[theme]]


def option(name: str, control) -> ft.Container:
    """An option as a box of the visual editor's palette (note_editor.tool_group): its name above, its buttons under
    it; as wide as they are, so that several go side by side."""
    return tool_group(name, [control.control if isinstance(control, Choice) else control])


class LookPanel:
    def build_look_panel(self):
        self.trial: dict = {}                       # what is changed here: key → value, until saved or dropped
        self.song_look: dict = {}                   # the song's own directives, from the last layout

        def opt(key):
            return lambda v: self.set_look(key, v)

        # page. Lead sheet or words and chords: the song says how it opens ({view}), this is for the open song only
        self.view_seg = choice([(v, tr(f"ed.view.{v}"), tr(f"ed.view_tip.{v}")) for v in ("lead", "chords", "lyrics")], opt("view"))
        # the "realbook" theme is shown as "Fake Book" (a generic name): "The Real Book" is a trademark (SPEC §8.6)
        self.theme_seg = choice([("realbook", "Fake Book", None), ("clean", "Clean", None),
                                 ("grid", tr("ed.theme.grid"), tr("ed.theme_tip.grid"))], opt("theme"))
        self.width_seg = choice([("uniform", tr("opt.grid"), None), ("fit", tr("opt.fill"), None)], opt("bar_width"))
        # the fonts of the style shown: the segments change with it
        self.font_seg = choice(font_options("realbook"), opt("font"))
        # the page, in both views (SPEC §4.2): one or two columns ({columns}), the sheet upright or sideways ({orientation})
        self.columns_seg = choice([("1", tr("ed.columns.1"), None), ("2", tr("ed.columns.2"), tr("ed.columns_tip"))],
                                  opt("columns"))
        self.orient_seg = choice([(v, tr(f"ed.orientation.{v}"), None) for v in ("portrait", "landscape")],
                                 opt("orientation"))
        # the notes over an external PDF's pages (SPEC §2.2d), only for a song that has some ({pdf_notes})
        self.pdf_notes_seg = choice([("show", tr("ed.pdf_notes.show"), None),
                                     ("hide", tr("ed.pdf_notes.hide"), tr("ed.pdf_notes_tip"))], opt("pdf_notes"))
        self.width_row = option(tr("ed.look.bars"), self.width_seg)
        self.view_row, self.theme_row = option(tr("ed.look.view"), self.view_seg), option(tr("ed.look.style"), self.theme_seg)
        self.look_rows: dict[str, ft.Container] = {     # every option's row, by its key: greyed where it does nothing
            "view": self.view_row, "theme": self.theme_row, "font": option(tr("ed.look.font"), self.font_seg),
            "bar_width": self.width_row, "columns": option(tr("ed.look.columns"), self.columns_seg),
            "orientation": option(tr("ed.look.orientation"), self.orient_seg),
            "pdf_notes": option(tr("ed.look.pdf_notes"), self.pdf_notes_seg)}
        page = [self.look_rows[k] for k in TAB_KEYS["page"]]

        # chords and notes
        self.notation_seg = choice([(v, tr(f"opt.notation.{v}"), tr(f"opt.notation.{v}_tip")) for v in ("staff", "both", "tab")],
                                   opt("notation"))
        self.jazz_seg = choice([("text", tr("opt.standard"), None), ("jazz", tr("opt.jazz"), None)], opt("chord_symbols"))
        self.names_seg = choice([("letters", tr("opt.letters"), None), ("italian", tr("opt.italian"), None)], opt("note_names"))
        self.colors_seg = choice([("theme", tr("ed.colors.theme"), tr("ed.colors_tip.theme")),
                                  ("by_type", tr("ed.colors.by_type"), tr("ed.colors_tip.by_type"))], opt("label_colors"))
        self.notation_row = option(tr("ed.look.notation"), self.notation_seg)
        self.colors_row = option(tr("ed.look.sections"), self.colors_seg)
        # the words alone, for singers: the lyrics view only
        self.hide_seg = choice([("show", tr("ed.chords.show"), None), ("hide", tr("ed.chords.hide"), tr("ed.chords_tip"))],
                               opt("chords"))
        self.hide_row = option(tr("ed.look.chords"), self.hide_seg)
        # piano voicings on the sheet (SPEC §2.4c): none, the written ones, every chord the first time
        self.voicings_seg = choice([(v, tr(f"ed.voicings.{v}"), tr(f"ed.voicings_tip.{v}")) for v in ("hide", "show", "all")],
                                   opt("voicings"))
        self.look_rows.update({"chords": self.hide_row, "chord_symbols": option(tr("ed.look.symbols"), self.jazz_seg),
                               "note_names": option(tr("ed.look.names"), self.names_seg), "label_colors": self.colors_row,
                               "notation": self.notation_row, "voicings": option(tr("ed.look.voicings"), self.voicings_seg)})
        chords = [self.look_rows[k] for k in TAB_KEYS["chords"]]

        # sizes (− 100 % +): a trial on this view, over the song's own sizes and the preferences; "Save in the song"
        # writes them into its header
        self.size_texts: dict[str, ft.Text] = {}

        def stepper(key: str, name: str) -> ft.Container:
            t = self.size_texts[key] = ft.Text("100%", width=52, text_align=ft.TextAlign.CENTER, size=13,
                                               weight=ft.FontWeight.W_600)
            minus = tool(tr("ed.size_smaller"), lambda e: self.step_look(key, -SIZE_STEP), icon="minus", width=40)
            plus = tool(tr("ed.size_bigger"), lambda e: self.step_look(key, SIZE_STEP), icon="plus", width=40)
            minus.height = plus.height = BTN_H
            return option(tr(name), ft.Row([minus, t, plus], spacing=4, tight=True,
                                           vertical_alignment=ft.CrossAxisAlignment.CENTER))
        self.staff_stepper = stepper("staff_size", "ed.size_staff")
        self.lyric_stepper = stepper("lyric_size", "ed.size_lyrics")
        self.look_rows.update({"staff_size": self.staff_stepper, "chord_size": stepper("chord_size", "ed.size_chords"),
                               "lyric_size": self.lyric_stepper, "note_size": stepper("note_size", "ed.size_notes"),
                               "row_spacing": stepper("row_spacing", "ed.size_rows")})
        sizes = [self.look_rows[k] for k in TAB_KEYS["sizes"]]
        def rows(controls):
            return ft.Row(wrap=True, spacing=10, run_spacing=10, vertical_alignment=ft.CrossAxisAlignment.START,
                          controls=controls)
        self.look_pages = dict(zip(TABS, (rows(page), rows(chords), rows(sizes))))
        # one way to keep the changes of every tab, and one to drop them; it says how many there are
        self.look_save = ft.FilledTonalButton(tr("ed.size_save"), tooltip=tr("ed.size_save_tip"), disabled=True,
                                              icon=ic.icon("save", ic.SMALL, ft.Colors.ON_SECONDARY_CONTAINER),
                                              on_click=lambda e: self.run(self.save_look()))
        self.look_drop = ft.TextButton(tr("ed.size_reset"), visible=False, tooltip=tr("ed.size_reset_tip"),
                                       on_click=lambda e: self.drop_look())
        self.look_note = ft.Text(tr("ed.look_same"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        footer = ft.Container(
            ft.Row(wrap=True, spacing=8, run_spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                   controls=[self.look_save, self.look_drop, self.look_note]),
            padding=ft.Padding.only(left=12, right=12, top=6, bottom=8), width=float("inf"),
            border=ft.Border.only(top=ft.BorderSide(1, EDGE_COLOR)))
        self.look_tabs = {name: ft.Container(
            ft.Text(tr(f"ed.look_tab.{name}"), size=13), padding=ft.Padding.symmetric(horizontal=12, vertical=10), ink=True,
            on_click=lambda e, n=name: self.show_look_tab(n)) for name in TABS}
        self.look_panel = ft.Container(
            visible=False, margin=ft.Margin.only(top=4, bottom=4), border_radius=10, border=ft.Border.all(1, EDGE_COLOR),
            content=ft.Column(tight=True, spacing=0, controls=[
                ft.Container(ft.Row(list(self.look_tabs.values()), spacing=0), padding=ft.Padding.only(left=0),
                             border=ft.Border.only(bottom=ft.BorderSide(1, EDGE_COLOR))),
                ft.Container(ft.Column(tight=True, controls=list(self.look_pages.values())),
                             padding=ft.Padding.symmetric(horizontal=12, vertical=10)),
                footer]))
        self.show_look_tab(TABS[0], update=False)

    def show_look_tab(self, name: str, update: bool = True):
        for n in TABS:
            on = n == name
            self.look_pages[n].visible = on
            tab = self.look_tabs[n]
            tab.border = ft.Border.only(bottom=ft.BorderSide(2, ft.Colors.PRIMARY if on else ft.Colors.TRANSPARENT))
            tab.content.color = ft.Colors.PRIMARY if on else ft.Colors.ON_SURFACE_VARIANT
            tab.content.weight = ft.FontWeight.W_600 if on else ft.FontWeight.W_500
            tab.content.value = tr(f"ed.look_tab.{n}") + (" •" if any(k in self.trial for k in TAB_KEYS[n]) else "")
        if update:
            self.look_panel.update()

    def look_for_view(self, view: str):
        """No staff and no bar grid in the lyrics view: the options that only act on them go away; hiding the chords
        is only there (columns and orientation are in all views); the chords view has no notes, so no notation.
        On a grid of chords (the grid style, or a song that is only a chordsheet.com draft, always in that style) the
        options that change nothing there stay, greyed and not active: staff, lyrics, notation; and
        for such a draft also view and style. A song that is only an external text or PDF ({ext}, no sections): every
        option but those in EXT_KEYS greyed."""
        self.width_row.visible = self.staff_stepper.visible = view != "lyrics"
        self.notation_row.visible = view == "lead"
        self.hide_row.visible = view == "lyrics"
        self.look_rows["pdf_notes"].visible = bool(self.song_look.get(HAS_PDF_NOTES))
        chart = bool(self.song_look.get(CHART_ONLY))
        grid = chart or (self.look_value("theme") == "grid" and view != "lyrics")
        for row, on in ((self.view_row, not chart), (self.theme_row, not chart), (self.colors_row, True),
                        (self.notation_row, not grid), (self.staff_stepper, not grid), (self.lyric_stepper, not grid)):
            row.disabled = not on
            row.opacity = 1 if on else OFF_OPACITY
        ext = self.song_look.get(EXT_ONLY)
        if ext:                                      # only an external file: what does nothing on it, greyed too
            for key, row in self.look_rows.items():
                on = key in EXT_KEYS[ext]
                row.disabled = not on
                row.opacity = 1 if on else OFF_OPACITY

    def look_theme(self) -> str:
        """The style the sheet is drawn in: a song that is only a chordsheet.com draft is always the grid."""
        return "grid" if self.song_look.get(CHART_ONLY) else str(self.look_value("theme"))

    def toggle_look(self, e=None):
        """Show or hide the display options under the transposition (kept while the app is open)."""
        self.look_panel.visible = not self.look_panel.visible
        self.look_chevron.src = f"{ic.FOLDER}/{'chevron-up' if self.look_panel.visible else 'chevron-down'}.svg"
        self.page.update()

    # ---- the trial: preferences < song < panel
    def baseline(self, key: str):
        """What the sheet shows for an option without the trial: the song's directive, else the preference."""
        v = self.song_look.get(key)
        if v is None and key == "pdf_notes" and self.song_look.get(PDF_MOVED):
            v = "hide"                               # transposed, redrawn: the notes off unless shown (SPEC §2.2c)
        if v is None and key in self.song_look.get(PDF_SONG_LOOK, {}):
            v = self.song_look[PDF_SONG_LOOK][key]   # a Modern Sheet PDF redrawn transposed: its song's look (§2.2c)
            if key == "font" and "theme" in self.trial:
                v = None                             # another style tried: that style's font
        elif v is None and key in ("theme", "font") and self.look_value("view") == "lyrics":
            # the lyrics view's own style for what the song does not say (modernsheet.lyrics_look, SPEC §4.9)
            v = lyrics_look({**self.song_look, **{k: self.trial[k] for k in ("theme",) if k in self.trial}}).get(key)
        if key == "font":                            # the song's, the preference, or the style's own
            theme = self.look_theme()
            own = fonts.THEME_FONTS[theme]
            return v if v in own else self.opts.get("font") if self.opts.get("font") in own else own[0]
        if v is None:
            v = DEFAULTS[key] if key in DEFAULTS else self.opts.get(key)
        if key in SIZE_KEYS:
            return int(v or 100)
        if key == "row_spacing":
            return ROW_NAMES.get(v) or round((row_spacing_factor(v) or 1.0) * 100)
        return str(v)

    def look_value(self, key: str):
        return self.trial.get(key, self.baseline(key))

    def set_look(self, key: str, value):
        """A change in the panel: a trial, or none if it is what the song already shows."""
        if value == self.baseline(key):
            self.trial.pop(key, None)
        else:
            self.trial[key] = value
        if key == "theme" and self.trial.get("font") not in (None, *fonts.THEME_FONTS[str(self.look_value("theme"))]):
            self.trial.pop("font")                   # a font of the other style
        self.show_look()
        self.run(self.render())

    def step_look(self, key: str, d: int):
        lo, hi = (50, 200) if key == "row_spacing" else SIZE_RANGE
        self.set_look(key, max(lo, min(hi, self.look_value(key) + d)))

    def drop_look(self):
        self.trial = {}
        self.show_look()
        self.run(self.render())

    def trial_meta(self) -> dict:
        """The trial as the song's directives would say it (what the layout reads)."""
        return {k: (f"{v}%" if k == "row_spacing" else v) for k, v in self.trial.items()}

    def header_values(self) -> dict[str, str]:
        """The trial as header directives; a default value takes the directive away."""
        names = {v: n for n, v in ROW_NAMES.items()}
        out = {}
        for k, v in self.trial.items():
            if k in SIZE_KEYS:
                out[k] = "" if v == 100 else f"{v}%"
            elif k == "row_spacing":
                out[k] = "" if v == 100 else names.get(v, f"{v}%")
            elif k == "font":                        # the font the sheet has without a directive: no directive
                theme = self.look_theme()
                lyrics = self.look_value("view") == "lyrics" and lyrics_look({"theme": theme}).get("font")
                out[k] = "" if v == (lyrics or fonts.THEME_FONTS[theme][0]) else v
            elif k == "pdf_notes" and self.song_look.get(PDF_MOVED):
                out[k] = str(v)                      # transposed the notes are hidden without it: Show is written
            else:
                out[k] = "" if DEFAULTS.get(k) == v else str(v)
        return out

    async def save_look(self):
        """Write every change of the panel into the song's header, as one undo step: the song then opens like this
        everywhere."""
        if not self.trial:
            return
        if self.doc_index != 0 or self.doc.kind != "chs":
            await self.switch_tab(0)
        new, _ = blocks.update_header(self.text, self.header_values())
        self.trial = {}
        if new != self.text:
            self.docs[0].history.record(self.text, new, time.monotonic(), group=False)
            self.text = new
            self.show_doc()
            self.update_chrome()
            self.toast(tr("ed.size_saved"))
        self.show_look()
        await self.render()

    def show_look(self):
        """Every control as the sheet is shown, the tabs and the footer as the trial is."""
        segs = {"view": self.view_seg, "theme": self.theme_seg, "bar_width": self.width_seg, "columns": self.columns_seg,
                "orientation": self.orient_seg, "pdf_notes": self.pdf_notes_seg, "chord_symbols": self.jazz_seg, "note_names": self.names_seg,
                "label_colors": self.colors_seg, "notation": self.notation_seg, "chords": self.hide_seg,
                "voicings": self.voicings_seg}
        theme = self.look_theme()
        if [s.value for s in self.font_seg.segments] != list(fonts.THEME_FONTS[theme]):
            self.font_seg.segments = choice(font_options(theme), None).segments
        segs["font"] = self.font_seg
        for k, seg in segs.items():
            seg.selected = [str(self.look_value(k))]
        if self.song_look.get(CHART_ONLY):           # how such a draft is drawn, whatever the song says
            self.theme_seg.selected, self.view_seg.selected = ["grid"], ["chords"]
        for k, t in self.size_texts.items():
            t.value = f"{self.look_value(k)}%"
            t.color = ft.Colors.PRIMARY if k in self.trial else None
        self.look_for_view(str(self.look_value("view")))
        n = len(self.trial)
        self.look_save.disabled = not n
        # with changes to keep: red, light on it, so that it is not missed (SPEC §8.2); otherwise as before, greyed
        self.look_save.style = ft.ButtonStyle(bgcolor=pal.RED, color=ft.Colors.WHITE) if n else None
        self.look_save.icon = ic.icon("save", ic.SMALL, ft.Colors.WHITE if n else ft.Colors.ON_SECONDARY_CONTAINER)
        self.look_drop.visible = bool(n)
        self.look_note.value = tr_count(n, "ed.look_changes") if n else tr("ed.look_same")
        self.look_note.color = pal.AMBER if n else ft.Colors.ON_SURFACE_VARIANT
        current = next((t for t in TABS if self.look_pages[t].visible), TABS[0])
        self.show_look_tab(current, update=False)
