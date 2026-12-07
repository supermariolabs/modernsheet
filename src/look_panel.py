"""The Appearance panel over the sheet (SPEC §8.2), a part of main.App: how the open song is shown.

Three tabs (page, chords and notes, sizes). Every option is a row of the same width, its name on the left and its
control filling the rest, so the edges line up; the rows follow one another in one or two columns, as many as the room
allows (a phone, a tablet, the editor open beside). Every option works the same way (SPEC §8.2): the sheet shows the app's preferences, over them the song's own directives
({theme}, {view}, {chord_size} …), and over those what is changed here, which is a **trial** for this view only. One
"Save in the song" writes all the changes into the song's header (one undo step); "Drop trial" goes back to the song."""
from __future__ import annotations

import time

import flet as ft

from modernsheet import blocks, fonts, ui_icons as ic
from modernsheet.i18n import tr, tr_count
from modernsheet.model import row_spacing_factor
from modernsheet.settings import SIZE_KEYS, SIZE_RANGE

ROW_W = 500                                          # an option; narrower if the panel is (Flutter's Wrap limits it)
ROW_H = 40
NAME_W = 88
TABS = ("page", "chords", "sizes")
# the options of each tab; each one is a directive of the song's header with the same name
TAB_KEYS = {"page": ("view", "theme", "font", "bar_width", "columns", "orientation"),
            "chords": ("chords", "chord_symbols", "note_names", "label_colors", "notation"),
            "sizes": (*SIZE_KEYS, "row_spacing")}
LOOK_KEYS = tuple(k for keys in TAB_KEYS.values() for k in keys)
DEFAULTS = {"view": "lead", "columns": "1", "orientation": "portrait", "chords": "show"}     # not preferences: what a song is without them
ROW_NAMES = {"compact": 75, "normal": 100, "wide": 130, "extra": 160}
SIZE_STEP = 10
EDGE_COLOR = ft.Colors.OUTLINE_VARIANT


def choice(options: list[tuple[str, str, str | None]], on_change) -> ft.SegmentedButton:
    """One of a few values, (value, text, tooltip): segments of equal width, tight enough for three on a phone."""
    return ft.SegmentedButton(
        selected=[options[0][0]], show_selected_icon=False,
        segments=[ft.Segment(value=v, label=ft.Text(text, size=12, no_wrap=True), tooltip=tip) for v, text, tip in options],
        style=ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=2), visual_density=ft.VisualDensity.COMPACT,
                             side=ft.BorderSide(1, EDGE_COLOR), shape=ft.RoundedRectangleBorder(radius=8)),
        on_change=lambda e: on_change(e.control.selected[0]) if on_change else None)


def font_options(theme: str) -> list[tuple[str, str, str]]:
    """The choices of a style's fonts, for a `choice`."""
    return [(f, tr(f"ed.font.{f}"), tr(f"ed.font_tip.{f}")) for f in fonts.THEME_FONTS[theme]]


def option(name: str, control: ft.Control) -> ft.Container:
    return ft.Container(width=ROW_W, height=ROW_H, content=ft.Row(
        spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Text(name, width=NAME_W, size=13, color=ft.Colors.ON_SURFACE_VARIANT), ft.Container(control, expand=True)]))


class LookPanel:
    def build_look_panel(self):
        self.trial: dict = {}                       # what is changed here: key → value, until saved or dropped
        self.song_look: dict = {}                   # the song's own directives, from the last layout

        def opt(key):
            return lambda v: self.set_look(key, v)

        # page. Lead sheet or words and chords: the song says how it opens ({view}), this is for the open song only
        self.view_seg = choice([(v, tr(f"ed.view.{v}"), tr(f"ed.view_tip.{v}")) for v in ("lead", "chords", "lyrics")], opt("view"))
        # the "realbook" theme is shown as "Fake Book" (a generic name): "The Real Book" is a trademark (SPEC §8.6)
        self.theme_seg = choice([("realbook", "Fake Book", None), ("clean", "Clean", None)], opt("theme"))
        self.width_seg = choice([("uniform", tr("opt.grid"), None), ("fit", tr("opt.fill"), None)], opt("bar_width"))
        # the fonts of the style shown: the segments change with it
        self.font_seg = choice(font_options("realbook"), opt("font"))
        # the page, in both views (SPEC §4.2): one or two columns ({columns}), the sheet upright or sideways ({orientation})
        self.columns_seg = choice([("1", tr("ed.columns.1"), None), ("2", tr("ed.columns.2"), tr("ed.columns_tip"))],
                                  opt("columns"))
        self.orient_seg = choice([(v, tr(f"ed.orientation.{v}"), None) for v in ("portrait", "landscape")],
                                 opt("orientation"))
        self.width_row = option(tr("ed.look.bars"), self.width_seg)
        page = [option(tr("ed.look.view"), self.view_seg), option(tr("ed.look.style"), self.theme_seg),
                option(tr("ed.look.font"), self.font_seg), self.width_row, option(tr("ed.look.columns"), self.columns_seg),
                option(tr("ed.look.orientation"), self.orient_seg)]

        # chords and notes
        self.notation_seg = choice([(v, tr(f"opt.notation.{v}"), tr(f"opt.notation.{v}_tip")) for v in ("staff", "both", "tab")],
                                   opt("notation"))
        self.jazz_seg = choice([("text", tr("opt.standard"), None), ("jazz", tr("opt.jazz"), None)], opt("chord_symbols"))
        self.names_seg = choice([("letters", tr("opt.letters"), None), ("italian", tr("opt.italian"), None)], opt("note_names"))
        self.colors_seg = choice([("theme", tr("ed.colors.theme"), tr("ed.colors_tip.theme")),
                                  ("by_type", tr("ed.colors.by_type"), tr("ed.colors_tip.by_type"))], opt("label_colors"))
        self.notation_row = option(tr("ed.look.notation"), self.notation_seg)
        # the words alone, for singers: the lyrics view only
        self.hide_seg = choice([("show", tr("ed.chords.show"), None), ("hide", tr("ed.chords.hide"), tr("ed.chords_tip"))],
                               opt("chords"))
        self.hide_row = option(tr("ed.look.chords"), self.hide_seg)
        chords = [self.hide_row, option(tr("ed.look.symbols"), self.jazz_seg), option(tr("ed.look.names"), self.names_seg),
                  option(tr("ed.look.sections"), self.colors_seg), self.notation_row]

        # sizes (− 100 % +): a trial on this view, over the song's own sizes and the preferences; "Save in the song"
        # writes them into its header
        self.size_texts: dict[str, ft.Text] = {}

        def stepper(key: str, name: str) -> ft.Container:
            t = self.size_texts[key] = ft.Text("100%", expand=True, text_align=ft.TextAlign.CENTER, size=13,
                                               weight=ft.FontWeight.W_600)
            return option(tr(name), ft.Container(
                height=32, border=ft.Border.all(1, EDGE_COLOR), border_radius=8, content=ft.Row(
                    spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                        ic.button("minus", tr("ed.size_smaller"), lambda e: self.step_look(key, -SIZE_STEP), size=16,
                                  padding=0, width=48, height=32),
                        t,
                        ic.button("plus", tr("ed.size_bigger"), lambda e: self.step_look(key, SIZE_STEP), size=16,
                                  padding=0, width=48, height=32)])))
        self.staff_stepper = stepper("staff_size", "ed.size_staff")
        sizes = [self.staff_stepper, stepper("chord_size", "ed.size_chords"), stepper("lyric_size", "ed.size_lyrics"),
                 stepper("note_size", "ed.size_notes"), stepper("row_spacing", "ed.size_rows")]
        def rows(controls):
            return ft.Row(wrap=True, spacing=32, run_spacing=2, controls=controls)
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
                             padding=ft.Padding.symmetric(horizontal=12, vertical=8)),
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
        is only there (columns and orientation are in all views); the chords view has no notes, so no notation."""
        self.width_row.visible = self.staff_stepper.visible = view != "lyrics"
        self.notation_row.visible = view == "lead"
        self.hide_row.visible = view == "lyrics"

    def toggle_look(self, e=None):
        """Show or hide the display options under the transposition (kept while the app is open)."""
        self.look_panel.visible = not self.look_panel.visible
        self.look_chevron.src = f"{ic.FOLDER}/{'chevron-up' if self.look_panel.visible else 'chevron-down'}.svg"
        self.page.update()

    # ---- the trial: preferences < song < panel
    def baseline(self, key: str):
        """What the sheet shows for an option without the trial: the song's directive, else the preference."""
        v = self.song_look.get(key)
        if key == "font":                            # the song's, the preference, or the style's own
            theme = str(self.look_value("theme"))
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
            elif k == "font":
                out[k] = "" if v == fonts.THEME_FONTS[str(self.look_value("theme"))][0] else v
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
                "orientation": self.orient_seg, "chord_symbols": self.jazz_seg, "note_names": self.names_seg,
                "label_colors": self.colors_seg, "notation": self.notation_seg, "chords": self.hide_seg}
        theme = str(self.look_value("theme"))
        if [s.value for s in self.font_seg.segments] != list(fonts.THEME_FONTS[theme]):
            self.font_seg.segments = choice(font_options(theme), None).segments
        segs["font"] = self.font_seg
        for k, seg in segs.items():
            seg.selected = [str(self.look_value(k))]
        for k, t in self.size_texts.items():
            t.value = f"{self.look_value(k)}%"
            t.color = ft.Colors.PRIMARY if k in self.trial else None
        self.look_for_view(str(self.look_value("view")))
        n = len(self.trial)
        self.look_save.disabled = not n
        self.look_drop.visible = bool(n)
        self.look_note.value = tr_count(n, "ed.look_changes") if n else tr("ed.look_same")
        self.look_note.color = ft.Colors.ORANGE_800 if n else ft.Colors.ON_SURFACE_VARIANT
        current = next((t for t in TABS if self.look_pages[t].visible), TABS[0])
        self.show_look_tab(current, update=False)
