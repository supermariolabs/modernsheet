"""App settings: library folder, PDF folder and the default display options of the editor.

Standard library only, no Flet: the app stores `Settings.to_json()` in its shared preferences.
"""
from __future__ import annotations

import json
import os
import re
from dataclasses import asdict, dataclass, field, fields

from .marks import COLORS, INK_SIZES, PEN_COLORS, PEN_PT, PEN_PT_RANGE, SIZES
from .setlist import PRINT_DEFAULT, PRINT_FIELDS


def env(name: str) -> str | None:
    """Environment variable MODERNSHEET_<name>, or the pre-0.19 name CHORDSHEET_<name>."""
    return os.environ.get(f"MODERNSHEET_{name}") or os.environ.get(f"CHORDSHEET_{name}")


LAYOUT_KEYS = ("theme", "font", "bar_width", "row_spacing", "notation", "chord_symbols", "note_names", "label_colors",
               "staff_size", "chord_size", "lyric_size", "note_size")
SIZE_KEYS = ("staff_size", "chord_size", "lyric_size", "note_size")   # percentages of the theme's sizes
SIZE_RANGE = (60, 180)
EDITOR_SIZE_RANGE = (10, 24)               # the source editor's text, in points (13 by default)
CHOICES = {
    "theme": ("realbook", "clean", "grid"),
    "font": ("", "hand", "brush", "sans", "engraved", "legible"),    # "": the theme's own (fonts.THEME_FONTS)
    "bar_width": ("uniform", "fit"),
    "row_spacing": ("compact", "normal", "wide", "extra"),
    "notation": ("staff", "both", "tab"),
    "chord_symbols": ("text", "jazz"),
    "note_names": ("letters", "italian"),
    "label_colors": ("theme", "by_type"),
    "page_turn": ("scroll", "single"),
    "full_fit": ("page", "width"),
    "library_view": ("cards", "list"),
    "sort_by": ("title", "artist", "key", "tempo", "modified"),
    "language": ("it", "en"),
    "appearance": ("system", "light", "dark"),
    "sync_mode": ("none", "folder", "gdrive"),
    "marker_color": tuple(COLORS),
    "marker_size": tuple(SIZES),
    "pen_color": tuple(PEN_COLORS),
    "ink_color": tuple(PEN_COLORS),
    "ink_size": tuple(INK_SIZES),
    "eraser_size": ("s", "m", "l"),
    "eraser_kind": ("eraser", "whiteout"),
}


WINDOW_MIN = (480, 360)             # a remembered window smaller than this is not restored (width, height)


def window_box(v) -> dict:
    """The remembered window (SPEC §8.2): width and height (at least WINDOW_MIN), left and top, maximized; what is
    missing or wrong left out, so the system's own place and size stay."""
    if not isinstance(v, dict):
        return {}
    num = lambda x: isinstance(x, (int, float)) and not isinstance(x, bool) and abs(x) < 100000      # noqa: E731
    out = {}
    if num(v.get("width")) and num(v.get("height")) and v["width"] >= WINDOW_MIN[0] and v["height"] >= WINDOW_MIN[1]:
        out.update(width=round(v["width"]), height=round(v["height"]))
    if num(v.get("left")) and num(v.get("top")):
        out.update(left=round(v["left"]), top=round(v["top"]))
    if v.get("maximized") is True:
        out["maximized"] = True
    return out


@dataclass
class Settings:
    library_root: str | None = None     # None: the bundled examples folder
    pdf_dir: str | None = None          # None: the file dialog decides
    theme: str = "realbook"
    font: str = ""                      # one of the theme's fonts; "" or one of the other theme: the theme's own
    bar_width: str = "uniform"
    row_spacing: str = "normal"         # space between rows (a song's {row_spacing} wins)
    notation: str = "staff"             # notated bars: staff, staff + guitar tablature, tablature
    chord_symbols: str = "text"
    note_names: str = "letters"         # chord names on the sheet: letters (C D E) or italian (Do Re Mi)
    label_colors: str = "theme"
    staff_size: int = 100               # staff and notes, % (the Aspect panel's sizes, SPEC §4.2)
    chord_size: int = 100               # chord symbols, %
    lyric_size: int = 100               # lyrics, %
    note_size: int = 100                # annotations and {text} lines, %
    page_turn: str = "scroll"           # full screen: "scroll" continuous (scrolled, zoom), "single" by page (turned)
    full_fit: str = "page"              # full screen: the whole page on the screen, or as wide as the screen
    library_view: str = "cards"         # library screen: cards or list
    editor_size: int = 13               # the source editor's text, points (EDITOR_SIZE_RANGE): − A + over the editor
    sort_by: str = "title"
    sort_desc: bool = False
    show_examples: bool = True          # the built-in "Examples" folder in the library
    examples_told: bool = False         # the notice about the old copied "examples" folder was read
    language: str = "it"                # user interface language (see i18n.LANGUAGES)
    appearance: str = "system"          # light or dark app: system (as the device), light, dark (SPEC §8.2)
    sync_mode: str = "none"             # none | folder | gdrive: see sync.py, gdrive.py
    sync_folder: str | None = None      # folder mode: the remote folder (e.g. inside iCloud Drive)
    sync_account: str | None = None     # gdrive mode: the Google account (e-mail) the library belongs to
    sync_drive_folder: str = "Modern Sheet"   # gdrive mode: name of the app's folder in the Drive root
    midi_port: str | None = None        # default MIDI output of the songs' {start_of_midi} messages (None: none)
    # names given to MIDI outputs on this device ({"Expander": "USB MIDI Interface Port 2"}): a song's
    # `port Expander` goes to the real port this device maps the name to (SPEC §8.2b)
    midi_aliases: dict = field(default_factory=dict)
    midi_input: str | None = None       # MIDI keyboard of the visual note editor (chosen in its window)
    midi_mappings: dict = field(default_factory=dict)   # name → {action: MIDI event} (midi_map.py)
    midi_mapping: str | None = None     # the mapping in use in the note editor (chosen in its window)
    turn_input: str | None = None       # MIDI device whose pedal / pads turn the pages (Settings › MIDI, midi_turn.py)
    turn_events: dict = field(default_factory=dict)     # "back" / "on" → MIDI event (midi_in.Event.key)
    window: dict = field(default_factory=dict)          # desktop: the window's last width, height, left, top, maximized
    marker_color: str = "yellow"        # the highlighter over an external PDF (SPEC §2.2d): its ink, marks.COLORS
    marker_size: str = "m"              # and its tip, marks.SIZES
    pen_color: str = "blue"             # the pen's notes over an external PDF: its ink, marks.PEN_COLORS
    ink_color: str = "blue"             # writing by hand over an external PDF ({ink}): the pen's ink, marks.PEN_COLORS
    eraser_size: str = "m"              # the eraser's size over an external PDF (marker_tool.ERASER_SIZES)
    eraser_kind: str = "eraser"         # the eraser takes the notes away; "whiteout" covers the page too ({whiteout})
    ink_size: str = "s"                 # and its nib's width, marks.INK_SIZES
    pen_pt: int = PEN_PT                # and the size of its text, points on an A4 page (marks.PEN_PT_RANGE)
    # what a setlist's running order prints besides number and title (setlist.PRINT_FIELDS), as chosen the last time
    setlist_print: list = field(default_factory=lambda: list(PRINT_DEFAULT))

    def layout_options(self) -> dict:
        """Keyword arguments for `layout()`."""
        return {k: getattr(self, k) for k in LAYOUT_KEYS}

    def to_json(self) -> str:
        return json.dumps(asdict(self))

    @classmethod
    def from_json(cls, raw: str | None) -> "Settings":
        """Settings from stored JSON; unknown keys, wrong types and invalid choices fall back to defaults."""
        s = cls()
        try:
            data = json.loads(raw) if raw else {}
        except ValueError:
            data = {}
        if not isinstance(data, dict):
            return s
        for f in fields(cls):
            v = data.get(f.name)
            if f.name in CHOICES:
                # row spacing: one of the names, or a percentage set with the Aspect panel ("120%")
                if v in CHOICES[f.name] or (f.name == "row_spacing" and isinstance(v, str)
                                            and re.fullmatch(r"\d{2,3}%", v)):
                    setattr(s, f.name, v)
            elif f.name == "midi_mappings":
                if isinstance(v, dict):
                    from .midi_map import clean
                    s.midi_mappings = {k.strip(): clean(m) for k, m in v.items() if isinstance(k, str) and k.strip()}
            elif f.name == "turn_events":
                if isinstance(v, dict):
                    from .midi_map import valid_key
                    seen: set[str] = set()
                    for action in ("back", "on"):
                        key = v.get(action)
                        if isinstance(key, str) and valid_key(key) and key not in seen:
                            s.turn_events[action] = key
                            seen.add(key)
            elif f.name == "window":
                s.window = window_box(v)
            elif f.name == "setlist_print":
                if isinstance(v, list):
                    s.setlist_print = [x for x in PRINT_FIELDS if x in v]
            elif f.name == "midi_aliases":
                if isinstance(v, dict):
                    s.midi_aliases = {k.strip(): p for k, p in v.items()
                                      if isinstance(k, str) and k.strip() and isinstance(p, str)}
            elif f.name in SIZE_KEYS or f.name in ("editor_size", "pen_pt"):
                lo, hi = {"editor_size": EDITOR_SIZE_RANGE, "pen_pt": PEN_PT_RANGE}.get(f.name, SIZE_RANGE)
                if isinstance(v, int) and not isinstance(v, bool):
                    setattr(s, f.name, max(lo, min(hi, v)))
            elif f.type in (bool, "bool"):
                if isinstance(v, bool):
                    setattr(s, f.name, v)
            elif isinstance(v, str) and v.strip():
                setattr(s, f.name, v)
        return s
