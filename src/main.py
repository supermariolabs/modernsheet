"""Modern Sheet — app (Flet: iPad, Android, macOS, Windows, Linux).

Three screens:
    library   a folder of .chs sources (with subfolders): browse, search, create songs
              (default: the bundled examples folder)
    editor    source editor on the left (dark, syntax highlighting, directive completion after "{"),
              live preview on the right (the editor can be hidden)
    settings  library folder, PDF folder, default display options

Uses the same engine as the command line:
    parse (.chs)  →  layout (DisplayList)  →  Flet canvas on screen  /  PDF export

Run on the desktop:   flet run            (from the project folder)
Build for devices:    flet build ipa | apk | macos | windows | linux
"""
from __future__ import annotations

import asyncio
import contextlib
import logging
import math
import os
import platform
import re
import subprocess
import time
import types
from datetime import datetime
from pathlib import Path

import flet as ft

import palette as pal
import flet.canvas as cv

from dataclasses import dataclass, field

import safety
from busy import CURRENT, Busy
from file_ops import FileOps
from look_panel import CHART_ONLY, EXT_ONLY, HAS_PDF_NOTES, LOOK_KEYS, PDF_MOVED, PDF_SONG_LOOK, LookPanel, choice as look_choice, font_options
from full_view import FullView
from marker_tool import MarkerTool
from report_dialog import ReportDialog
from setlist_view import Setlists
from midi_turn import MidiTurn
from modernsheet import musicxml_in
from modernsheet import blocks, chordpro, chords_edit, chords_over, chordsheet_com, edits, formats, gdrive, ireal, layout, library, notes_edit, parse, setlist, sync, syntax, xml_syntax
from modernsheet import __version__, fonts, keyfind, link_import, midi_out, pdf_song_look, plugins, report
from modernsheet import ui_icons as ic
from modernsheet.flet_view import FLET_FONTS, page_shapes, voicing_layer
from modernsheet.fonts import registry
from modernsheet.pdf import pdf_bytes
from modernsheet.i18n import LANGUAGES, set_language, tr, tr_count, tr_date, tr_datetime
from modernsheet.settings import EDITOR_SIZE_RANGE, SIZE_KEYS, SIZE_RANGE, Settings, env, window_box
from modernsheet.theory import pretty_chord
from note_editor import NoteDialog, GROUP_GAP, SELECT as NSELECT, TOOL_BORDER, TOOL_H, tool as ntool, tool_group
from visual_editor import VisualDialog, notes_blocks
import devlog
from import_dialog import ImportDialog, XmlImportDialog
from midi_mapping import MappingDialog

HERE = Path(__file__).resolve().parent
EXAMPLES = HERE / "examples"                 # bundled examples: shown read only next to the library
PAGE_GAP = 18
MAX_SCALE = 2.2


FULL_BAR_WIDTH = 660          # about the full screen bar's width on one line (below it, it wraps)
FULL_BAR_OPACITY = 0.40         # the full screen's buttons over the music, as the report button
SINGLE_MARGIN = 8              # free points around the page in single page full screen


SYNC_RUNNING, SYNC_DONE, SYNC_PROBLEM = pal.AMBER, pal.GREEN, pal.RED
SPIN_SECONDS = 1.0             # one turn of the sync icon while a sync is running


def sync_look(syncing: bool, report) -> tuple[str, str]:
    """(icon, colour) of the sync button: orange while running (it also turns), green when complete, red for
    conflicts, errors or an expired login, grey when the remote is out of reach or nothing was synced yet."""
    if syncing:
        return "refresh-cw", SYNC_RUNNING
    if report is None:
        return "cloud", ic.COLOR
    if report.auth_required or report.conflicts or (report.errors and not report.offline):
        return "cloud-alert", SYNC_PROBLEM
    if report.offline:
        return "cloud-off", ic.COLOR
    return "cloud-check", SYNC_DONE


def single_page_scale(page_size, width: float, height: float, insets=None) -> float:
    """Scale that shows a whole page in the window, without scrolling: `insets` are the system's safe areas."""
    if insets is not None:
        width -= (insets.left or 0) + (insets.right or 0)
        height -= (insets.top or 0) + (insets.bottom or 0)
    return max(0.2, min((width - 2 * SINGLE_MARGIN) / page_size[0], (height - 2 * SINGLE_MARGIN) / page_size[1]))


def tap_turn(y: float, height: float) -> int:
    """Single page full screen: a tap above the middle of the screen goes back one page, below it one ahead."""
    return -1 if y < height / 2 else 1


def visible_page(offset: float, viewport: float, page_height: float, count: int) -> int:
    """The page at the middle of the scrolling preview: where single page full screen starts."""
    at = (offset + viewport / 2 - 16) / (page_height + PAGE_GAP)
    return max(0, min(count - 1, int(at)))


PREVIEW_DELAY = 0.35            # seconds of typing pause before the preview is redrawn
SYNC_SHOW = 5                   # seconds between two looks at what a running sync has brought
SYNC_EVERY = 300                # seconds between automatic syncs while the app is open
PREF_SETTINGS = "modernsheet.settings"
PREF_LEGACY_SETTINGS = "chordsheet.settings"   # 0.10–0.18, when the app was called Chord Sheet
PREF_ROOT = "chordsheet.library_root"          # before 0.10: only the library folder was stored
DESKTOP = (ft.PagePlatform.MACOS, ft.PagePlatform.WINDOWS, ft.PagePlatform.LINUX)

# ---- source editor: a transparent TextField over a Text with coloured spans, same font and metrics.
# Flet's TextField cannot colour parts of its text, so the field's own text is transparent (it keeps
# caret, selection, keyboard, IME and copy/paste) and a Text with coloured spans is drawn exactly
# under it. That only works if both lay out the text identically: same bundled monospace font, a
# forced line height (strut), no extra letter spacing, the same wrapping width. The constants below
# are measured values that make the two coincide; change them together or the colours drift.
CODE_FONT = "ChsMono"                         # DejaVu Sans Mono, bundled: identical metrics everywhere
CODE_SIZE = 13                                # the editor's text by default; App.set_code_size changes code_size
code_size = CODE_SIZE
CODE_LINE = 1.4                               # line height, in font sizes
CODE_ADVANCE = 0.602                          # DejaVu Sans Mono advance width, in em
CODE_PAD = 12
CURSOR_W = 2
HIGHLIGHT_SHIFT = 4                           # the field draws its lines this much higher than a Text (measured)
EDITOR_BG = "#1E1F24"
EDITOR_FG = "#D8DEE9"
SYNTAX_COLORS = {
    "text": EDITOR_FG,
    "comment": "#7F8C98",
    "brace": "#8A93A6",
    "directive": "#C792EA",
    "section": "#5CC8FF",
    "value": "#F0A974",
    "chord": "#FFD866",
    "chord_out": "#FF6B6B",          # a chord with a note out of the key of the last {key} (keyfind.outside)
    "duration": "#A9DC76",
    "bar": "#78A6FF",
    "note": "#7FDBCA",               # notes written in the source ({start_of_notes})
    "rest": "#9AA3B5",
}
XML_COLORS = {                                # MusicXML token kind -> colour of SYNTAX_COLORS
    "text": "text", "comment": "comment", "decl": "comment", "brace": "brace",
    "tag": "section", "attr": "directive", "value": "value", "entity": "bar",
}
TAB_BG = "#16171B"
GUTTER_BG = EDITOR_BG                          # the line numbers' column: only the dimmer numbers set it apart
GUTTER_MIN = 34
NUMBER_COLOR = "#5C6370"
NUMBER_CURRENT = "#C8CDD6"
CHANGE_BG = {edits.LINE: "#262F26", edits.CHARS: "#35512F"}   # changed line / text written, until saved
POPUP_ROWS = 8
KEY_ISSUES = 2                                 # disagreements shown as chips beside the key found (then "+N")
POPUP_ROW_H = 30
POPUP_W = 330


def code_style(color: str | None = EDITOR_FG, **kw) -> ft.TextStyle:
    # letter_spacing=0: the Material theme adds 0.5 to text fields, which would break the overlay
    return ft.TextStyle(font_family=CODE_FONT, size=code_size, height=CODE_LINE, letter_spacing=0,
                        color=color, **kw)


def running_commit(project: Path = HERE.parent) -> str:
    """In development (the app run from its git repository) the commit of the code, with a "+" if src/ has changes not
    committed yet; "" in the published apps, which have no repository."""
    if not (project / ".git").exists() or not (project / "pyproject.toml").exists():
        return ""

    def git(*args: str) -> str:
        return subprocess.run(["git", "-C", str(project), *args], capture_output=True, text=True, timeout=3,
                              stdin=subprocess.DEVNULL, check=True).stdout.strip()
    try:
        return git("rev-parse", "--short", "HEAD") + ("+" if git("status", "--porcelain", "--", "src") else "")
    except (OSError, subprocess.SubprocessError):
        return ""


COMMIT = running_commit()                    # read once, at start: the code that is running, not the latest


DEFAULT_LIBRARY = "Modern Sheet"             # the library of a new installation, in the app's data folder


def home_on_this_machine(path: str | None) -> bool:
    """Whether a folder the device gave (its Documents) is on the machine running this Python: on the iPad itself
    yes; with `flet run --ios` the code runs on the computer, and the iPad's /var/mobile/… is not there."""
    return bool(path) and Path(path).is_dir()


def default_library(data: str | None = None) -> Path:
    """The library of a new installation: a "Modern Sheet" folder in the app's data (on iPad/iPhone in
    its Documents folder, `data` given by the app, so that the Files app shows it) with
    nothing in it, made on first start: the examples are not copied, the app shows its own (App.examples).
    Without a data folder: the bundled examples themselves."""
    data = data or os.environ.get("FLET_APP_STORAGE_DATA")
    if not data:
        return EXAMPLES
    root = Path(data) / DEFAULT_LIBRARY
    if not root.exists():
        try:
            root.mkdir(parents=True)
        except OSError:
            return EXAMPLES
    return root


MANY_SONGS = 60               # a longer list is filled as it is scrolled (lazy_rows)
WINDOW_SAVE_PAUSE = 0.8         # a moved or resized window is saved once it stays still this long (seconds)
FILL_PAUSE = 0.06             # between two fillings while scrolling (seconds)
ACTION_H = 44                 # height of the buttons at the bottom right, the round "report a problem" one too
LETTER_H = 42                 # A–Z header
CARD_MAX_W = 300
CARD_META_H, CARD_TAGS_H = 20, 22   # a card's lines of key/time/tempo and of tags: always there, aligned
CARD_H = 236                  # fixed card height: the grid ratio follows the actual card width (draw_library)
CARD_GAP = 10
CARD_RIGHT = 16               # free room right of the card grid: the scrollbar, the ⋮ of the last card off the edge
LIST_ROW_H = 72               # fixed height of a row of the list view (the A–Z index counts them)
FOLDER_H = 124
SAVE_COLOR = pal.GREEN               # the Save button when there is something to save
TAB_UNSAVED = "#A9DC76"                        # the same "unsaved" mark on the dark tabs
FOLDER_COLOR = pal.AMBER             # folder icons (cards and list)
CARD_TITLE_BG = pal.BLUE     # same blue as the section boxes of the sheet
EXAMPLES_COLOR = pal.VIOLET    # the "Examples" folder (read only, part of the app): purple, with its own icon
EXAMPLES_BG = pal.VIOLET_BG
CARD_LYRICS_BG = pal.GREEN    # songs of words and chords ({view: lyrics}): green, with a "Lyrics" label
DRAFT_COLOR = pal.RED       # an external file ({ext}, SPEC §2.2c): its badge, as the ribbon on the pages (Layout.DRAFT_INK)


@dataclass
class Doc:
    """A file open in the editor: the song (.chs, always the first tab) or a MusicXML it references
    (read only: shown indented, it can only be converted into notes of the song)."""
    kind: str                       # "chs" | "xml"
    name: str                       # tab label
    path: Path | None
    text: str = ""
    saved: str = ""
    missing: bool = False           # referenced but not on disk (yet)
    note: str | None = None         # why it cannot be shown (compressed, unreadable)
    scroll: float = 0.0
    base: str = ""                  # the text as opened or last saved: what differs from it is painted
    history: edits.History = field(default_factory=edits.History)   # undo / redo

    def __post_init__(self):
        self.base = self.text

    @property
    def dirty(self) -> bool:
        return self.text != self.saved


SAME_TITLE_COLOR = pal.AMBER        # the detail that tells same-title songs apart
DATE_COLOR = ft.Colors.ON_SURFACE_VARIANT           # small grey text on white: still 4.5:1 contrast
HINT_COLOR = ft.Colors.ON_SURFACE_VARIANT


def song_dates(s: library.SongFile) -> dict[str, str]:
    """{"created": "Created 20 Nov 2026", "modified": "Modified 23 Nov 2026 13:05:12"} (known parts)."""
    out = {}
    if s.created_at:
        out["created"] = tr("card.created", date=tr_date(s.created_at))
    if s.modified_at:
        out["modified"] = tr("card.modified", date=tr_datetime(s.modified_at))
    return out


def tell_apart(songs: list[library.SongFile]) -> dict[Path, str]:
    """For songs shown with the same title: the detail that distinguishes them ("modified", else
    "created", else "file"), to be shown in another colour."""
    groups: dict[str, list[library.SongFile]] = {}
    for s in songs:
        groups.setdefault(s.title.casefold(), []).append(s)
    out: dict[Path, str] = {}
    for group in groups.values():
        if len(group) < 2:
            continue
        dates = [song_dates(s) for s in group]
        field = next((f for f in ("modified", "created") if len({d.get(f) for d in dates}) == len(group)), "file")
        out.update({s.path: field for s in group})
    return out


def song_meta(s: library.SongFile) -> str:
    return " · ".join(x for x in (pretty_chord(s.key) if s.key else "", s.time,
                                  f"♩ = {s.tempo}" if s.tempo else "") if x)


def meta_item(icon: str | None, text: str | None, missing: str = "", blank: str = "–") -> ft.Control:
    """ "♫ G" on a song card: a small icon (optional) and the value; no value: `blank` dimmed, `missing` as its
    tooltip."""
    controls = [ic.icon(icon, 14, ft.Colors.ON_SURFACE_VARIANT)] if icon else []
    if text is None:
        return ft.Row(tight=True, spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER, tooltip=missing or None,
                      opacity=0.5, controls=controls + [ft.Text(blank, size=13, color=ft.Colors.ON_SURFACE_VARIANT)])
    return ft.Row(tight=True, spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                  controls=controls + [ft.Text(text, size=13)])


def link_text(link) -> str:
    """What a {link} button says: its label, else the site (youtube.com) and, if short, the rest of the address."""
    if link.label:
        return link.label[:40] + ("…" if len(link.label) > 40 else "")
    rest = re.sub(r"^https?://(www\.)?", "", link.url, flags=re.I).rstrip("/")
    return rest if len(rest) <= 28 else rest.split("/")[0]


def edit_caret(old: str, new: str) -> int:
    """Caret offset right after an edit that turned `old` into `new` (end of the changed span)."""
    p = 0
    n = min(len(old), len(new))
    while p < n and old[p] == new[p]:
        p += 1
    s = 0
    while s < n - p and old[-1 - s] == new[-1 - s]:
        s += 1
    return len(new) - s


def theme_selector(on_change) -> ft.SegmentedButton:
    return ft.SegmentedButton(
        selected=["realbook"], show_selected_icon=False,
        # the "realbook" theme is shown as "Fake Book" (a generic name): "The Real Book" is a trademark (SPEC §8.6)
        segments=[ft.Segment(value="realbook", label=ft.Text("Fake Book")),
                  ft.Segment(value="clean", label=ft.Text("Clean")),
                  ft.Segment(value="grid", label=ft.Text(tr("ed.theme.grid")), tooltip=tr("ed.theme_tip.grid"))],
        on_change=lambda e: on_change(e.control.selected[0]))


def notation_selector(on_change) -> ft.SegmentedButton:
    """Notated bars: staff, staff + guitar tablature, tablature only."""
    return ft.SegmentedButton(
        selected=["staff"], show_selected_icon=False,
        segments=[ft.Segment(value=v, label=ft.Text(tr(f"opt.notation.{v}")), tooltip=tr(f"opt.notation.{v}_tip"))
                  for v in ("staff", "both", "tab")],
        on_change=lambda e: on_change(e.control.selected[0]))


def bar_width_selector(on_change) -> ft.SegmentedButton:
    return ft.SegmentedButton(
        selected=["uniform"], show_selected_icon=False,
        segments=[ft.Segment(value="uniform", label=ft.Text(tr("opt.grid"))),
                  ft.Segment(value="fit", label=ft.Text(tr("opt.fill")))],
        on_change=lambda e: on_change(e.control.selected[0]))


class App(FileOps, FullView, LookPanel, MarkerTool, Setlists, MidiTurn):
    """The whole app: three screens (library, settings, editor with preview) on one Flet page.

    The engine does the music (parse → layout → DisplayList); this class only shows it, edits the
    source, and manages files, settings and sync. Long work (parsing and layout, PDF, sync, Drive)
    runs in threads (asyncio.to_thread) so typing never waits for it."""

    def __init__(self, page: ft.Page):
        self.page = page
        self.picker = ft.FilePicker()
        self.last_selection: ft.TextSelection | None = None
        self.tell_apart: dict[Path, str] = {}
        self.prefs = ft.SharedPreferences()
        self.launcher = ft.UrlLauncher()
        self.clipboard = ft.Clipboard()
        self.share = ft.Share()
        self.paths = ft.StoragePaths()
        self.init_setlists()
        page.services.append(self.wakelock)
        self.busy = Busy(page)                    # "one moment…" for every action, by itself
        # "Report a problem": a round button over every screen, bottom right. Published apps show it only once the
        # service is active (report.URL); in development it is always there
        self.report_on = bool(report.service_url() or COMMIT)
        # in full screen semi-transparent over the music, whole with the mouse over it (as the full screen's buttons)
        self.report_btn = self.round_report(right=20, bottom=16, visible=self.report_on, animate_opacity=150,
                                            on_hover=lambda e: self.hover_report(e.data in (True, "true")))
        page.overlay.append(self.report_btn)
        logging.getLogger().addHandler(report.ErrorLog(level=logging.ERROR))
        safety.install(page, self.error_caught)  # an error never stops the app: shown, logged, and on (safety.py)
        self.busy.waits_for_user(self.picker)
        self.busy.waits_for_user(self.share)
        page.services.extend([self.picker, self.prefs, self.launcher, self.clipboard, self.share, self.paths])
        # store mode (iPad/iPhone, Android, Mac App Store): the library lives inside the app, no folders in
        # the settings, files in and out through the system dialogs (SPEC §8.6, library.store_mode)
        self.store = library.store_mode(page.platform.value if page.platform else "")
        self.home: str | None = None              # iOS: the app's Documents folder (default_library)
        self._drive: gdrive.DriveProvider | None = None

        self.settings = Settings()

        # library
        self._examples: library.Folder | None = None     # the built-in examples, read once (see examples)
        self.root: Path | None = None
        self.tree: library.Folder | None = None
        self.cwd: Path | None = None             # folder shown in the browser
        self.query = ""
        self._syncing = False
        self._sync_again = False
        self.sync_report: sync.Report | None = None

        # open document
        self.path: Path | None = None            # None: example, import or not yet saved
        self.name = "Modern Sheet"                # file name (without extension) or import name
        self.song_title: str | None = None       # {title: …} of the last successful preview
        self.docs: list[Doc] = [Doc("chs", "", None)]    # tabs: the song, then its MusicXML files
        self.doc_index = 0
        self.base_dir: Path | None = None
        self.notes: list[str] = []               # conversion notes of an imported song
        self.opts = self.settings.layout_options()
        self.transpose = 0
        self.dl = None
        self.error: str | None = None
        self.scale = 1.0
        self.current_page = 0
        self.show_editor = False             # songs open in view mode (sheet only)
        self.fullscreen = False
        self.editor_focused = False
        self.screen = "library"
        self._typing = 0                          # debounce counter for the live preview

        # directive completion popup
        self.ac_items: list[syntax.Completion] = []
        self.ac_index = 0
        self.ac_caret = 0                         # caret offset the suggestions were computed for
        self._nav_until = 0.0                     # ignore caret moves caused by popup navigation keys
        self._accepted = None                     # last completion: (text before, caret, text after, time, selection)
        self._spinning = False                    # the sync icon is turning
        self._closing = False                     # the window is going away: no new sync
        self._running_syncer: sync.Syncer | None = None
        self._undo_key: tuple[str, float] | None = None   # ⌘Z / ⌘⇧Z just pressed: (action, when)
        self._ac_key = 0.0                         # Ctrl+Space just pressed (when): its space in the field is undone
        self._space_at: tuple[float, int] | None = None   # the last edit was one space typed: (when, where)
        self._lazy, self._unfilled = False, {}    # library rows still empty: id → what makes their content
        self._setlists_shown = None               # the setlist files when the library was last drawn
        self._drawn, self._remounted = None, True          # what the library list shows; it is new on the page
        self.lib_scroll, self._filling = 0.0, False

        self.build_library()
        self.build_editor()
        self.build_settings()
        self.build_setlist_screen()
        page.on_resize = self.on_resize
        page.on_media_change = lambda e: self.place_overlays(update=True)
        self.place_overlays()
        page.on_keyboard_event = self.on_key
        if page.platform in DESKTOP:
            page.window.prevent_close = True
            page.window.on_event = self.on_window_event
        self.show_library()

    # the song source is always the first document
    @property
    def text(self) -> str:
        return self.docs[0].text

    @text.setter
    def text(self, value: str):
        self.docs[0].text = value

    @property
    def saved_text(self) -> str:
        return self.docs[0].saved

    @saved_text.setter
    def saved_text(self, value: str):
        self.docs[0].saved = self.docs[0].base = value      # saved: the changed parts are no longer painted

    @property
    def doc(self) -> Doc:
        return self.docs[self.doc_index]

    async def start(self):
        async with self.busy.working():          # the first reading of a large library takes seconds
            await self.load()
        if self.first_run:
            self.run(self.choose_appearance())
        self.run(self.sync_now())
        self.run(self.sync_loop())

    async def load(self):
        raw = await self.prefs.get(PREF_SETTINGS) or await self.prefs.get(PREF_LEGACY_SETTINGS)
        # never started before (no settings saved yet); MODERNSHEET_FIRST_RUN=1 shows the welcome again, settings kept
        self.first_run = not raw or env("FIRST_RUN") == "1"
        self.settings = Settings.from_json(raw)
        self.restore_window()
        self.set_code_size(self.settings.editor_size, save=False)
        if not self.settings.library_root:
            self.settings.library_root = await self.prefs.get(PREF_ROOT)      # older versions
        self.opts = self.settings.layout_options()
        await self.find_home()
        self.apply_language()
        self.apply_appearance()
        self.set_root(self.library_root())
        self.open_turn_input()                   # page turns from a MIDI pedal (midi_turn.py)

    async def find_home(self):
        """iPad/iPhone: the library goes in the app's Documents folder, which the Files app shows ("On My
        iPad › Modern Sheet", Info.plist UIFileSharingEnabled); a library made by an earlier version in the
        hidden app data is moved there. Elsewhere the app data folder stays (Android shows no app folder:
        files go in and out by import, export and Google Drive)."""
        if self.page.platform != ft.PagePlatform.IOS or env("LIBRARY"):
            return
        try:
            home = await self.paths.get_application_documents_directory()
        except Exception:                         # noqa: BLE001 — without it the data folder still works
            return
        # `flet run --ios`: Python runs on the computer and the iPad only shows the app, so the path is the iPad's
        # (/var/mobile/…), which is not here: keep the data folder of this machine (home_on_this_machine)
        if not home_on_this_machine(home):
            return
        self.home = home
        data = os.environ.get("FLET_APP_STORAGE_DATA")
        if data and self.home:
            try:
                library.move_library(Path(data) / DEFAULT_LIBRARY, Path(self.home) / DEFAULT_LIBRARY)
            except OSError:
                pass

    def apply_language(self):
        """Use the language of the settings: texts are read when the screens are built, so they are
        built again (only from the library or settings screens: no document is open there)."""
        set_language(self.settings.language)
        self.page.locale_configuration = ft.LocaleConfiguration(
            supported_locales=[ft.Locale(code) for code in LANGUAGES],
            current_locale=ft.Locale(self.settings.language))
        self.report_btn.tooltip = tr("rep.title")
        self.build_library()
        self.build_editor()
        self.build_settings()
        self.build_setlist_screen()
        self.search.value = self.query
        if self.screen == "library":              # put the new controls on the page
            self.page.appbar = self.lib_appbar
            self.page.controls = [ft.SafeArea(expand=True, content=self.lib_body)]

    def apply_appearance(self):
        """Light, dark or as the device (settings.appearance, SPEC §8.2): the sheets stay on white paper."""
        self.page.theme_mode = {"light": ft.ThemeMode.LIGHT, "dark": ft.ThemeMode.DARK}.get(
            self.settings.appearance, ft.ThemeMode.SYSTEM)

    def set_appearance(self, mode: str):
        if mode == self.settings.appearance:
            return
        self.settings.appearance = mode
        self.run(self.save_settings())
        self.apply_appearance()
        self.page.update()

    @staticmethod
    def theme_sample(dark: bool) -> ft.Control:
        """A small picture of the library in a theme, drawn with controls (fixed colours: it must look the same whatever
        the theme in use): bar, search field, two song cards with their header, the main button."""
        bg, card, ink, dim = ("#1C1D20", "#26282C", "#E6E8EB", pal.LINE_SOFT_DARK) if dark else \
            ("#F1F2F4", "#FFFFFF", "#1C1D20", pal.LINE_SOFT_LIGHT)
        head = pal.BLUE_ON_DARK if dark else pal.BLUE

        def song():
            return ft.Container(width=86, height=74, bgcolor=card, border_radius=6, content=ft.Column(spacing=6, controls=[
                ft.Container(height=22, bgcolor=pal.BLUE, border_radius=ft.BorderRadius.only(top_left=6, top_right=6)),
                ft.Container(height=4, width=50, bgcolor=dim, border_radius=2, margin=ft.Margin.only(left=8)),
                ft.Container(height=4, width=36, bgcolor=dim, border_radius=2, margin=ft.Margin.only(left=8))]))
        return ft.Container(width=210, height=160, bgcolor=bg, border_radius=10, padding=10, content=ft.Column(spacing=8, controls=[
            ft.Container(height=6, width=60, bgcolor=ink, border_radius=3),
            ft.Container(height=16, border_radius=8, border=ft.Border.all(1, dim)),
            ft.Row([song(), song()], spacing=10),
            ft.Row([ft.Container(height=14, width=56, bgcolor=head, border_radius=7)], alignment=ft.MainAxisAlignment.END)]))

    async def choose_appearance(self):
        """The very first start (no settings saved yet): light or dark, each with a picture of the app (SPEC §8.2);
        "As the system" keeps the default. Later it is in Settings › General."""
        fut = asyncio.get_running_loop().create_future()
        chosen = {"mode": self.settings.appearance or "system"}
        cards: dict[str, ft.Container] = {}

        def show(mode: str):
            """Try a theme: the whole app changes at once, behind the dialog; nothing is saved until Confirm."""
            chosen["mode"] = mode
            self.page.theme_mode = {"light": ft.ThemeMode.LIGHT, "dark": ft.ThemeMode.DARK}.get(mode, ft.ThemeMode.SYSTEM)
            for m, c in cards.items():
                on = m == mode
                c.border = ft.Border.all(2.5 if on else 1, ft.Colors.PRIMARY if on else ft.Colors.OUTLINE_VARIANT)
            system_btn.content = tr("first.appearance_system") + ("  \u2713" if mode == "system" else "")
            self.page.update()

        def confirm(e):
            self.page.pop_dialog()
            if not fut.done():
                fut.set_result(chosen["mode"])

        def choice(mode: str) -> ft.Control:
            cards[mode] = ft.Container(
                on_click=lambda e: show(mode), border_radius=14, padding=10, ink=True,
                border=ft.Border.all(1, ft.Colors.OUTLINE_VARIANT), tooltip=tr(f"set.appearance.{mode}"),
                content=ft.Column(tight=True, spacing=10, horizontal_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    self.theme_sample(mode == "dark"),
                    ft.Row(tight=True, spacing=6, controls=[
                        ic.icon("sun" if mode == "light" else "moon", 18, ft.Colors.ON_SURFACE_VARIANT),
                        ft.Text(tr(f"set.appearance.{mode}"), size=15, weight=ft.FontWeight.W_600)])]))
            return cards[mode]
        system_btn = ft.TextButton(tr("first.appearance_system"), on_click=lambda e: show("system"))
        self.page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(tr("first.appearance")),
            content=ft.Column(tight=True, spacing=14, controls=[
                ft.Text(tr("first.appearance_help"), size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Row(wrap=True, spacing=16, run_spacing=16, alignment=ft.MainAxisAlignment.CENTER,
                       controls=[choice("light"), choice("dark")])]),
            actions=[system_btn, ft.FilledButton(tr("first.appearance_ok"), on_click=confirm)]))
        show(chosen["mode"])
        mode = await fut
        self.settings.appearance = ""                # so that set_appearance saves it even when it is "system"
        self.set_appearance(mode)

    def set_language(self, lang: str):
        if lang == self.settings.language:
            return
        self.settings.language = lang
        self.run(self.save_settings())
        self.apply_language()
        self.show_settings()

    def library_root(self) -> Path:
        """Library folder: MODERNSHEET_LIBRARY (development), the local copy of a synced library,
        the chosen folder, or the examples."""
        if not env("LIBRARY") and self.sync_state():
            local = self.local_copy(self.sync_state())
            local.mkdir(parents=True, exist_ok=True)
            return local
        # in store mode a folder chosen earlier is not readable after a restart: always the app's library
        for root in (env("LIBRARY"), None if self.store else self.settings.library_root):
            if root and Path(root).is_dir():
                return Path(root)
        return default_library(self.home)

    async def save_settings(self):
        await self.prefs.set(PREF_SETTINGS, self.settings.to_json())

    # ================================================================ library sync (local-first)
    def sync_state(self) -> Path | None:
        """App-data folder of the current remote (local copy, manifest, trash); None if not syncing."""
        data = os.environ.get("FLET_APP_STORAGE_DATA")
        st = self.settings
        if not data:
            return None
        if st.sync_mode == "folder" and st.sync_folder and not self.store:      # store mode: Drive only
            return sync.state_dir(Path(data), f"folder:{Path(st.sync_folder).resolve()}")
        if st.sync_mode == "gdrive" and st.sync_account:
            folder = gdrive.clean_folder_name(st.sync_drive_folder)
            # one local copy per account and Drive folder ("Chord Sheet", the default of 0.17–0.18, keeps its key)
            key = f"gdrive:{st.sync_account}" + ("" if folder == gdrive.LEGACY_ROOT_NAME else f":{folder}")
            return sync.state_dir(Path(data), key)
        return None

    def local_copy(self, state: Path) -> Path:
        """The local copy of a synced library: "library" in the remote's app-data folder (with the manifest
        and the trash), or on iPad/iPhone a folder of the app's Documents, which the Files app shows, named
        after what it is a copy of ("Modern Sheet (Google Drive · account)": one per Drive folder and
        account, as the state folders). A copy made by an earlier version in the app data is moved there."""
        st = self.settings
        if not self.home or st.sync_mode != "gdrive":
            return state / "library"
        name = library.safe_filename(f"{gdrive.clean_folder_name(st.sync_drive_folder)} (Google Drive · {st.sync_account})")
        visible = Path(self.home) / name
        try:
            library.move_library(state / "library", visible)
        except OSError:
            pass
        return visible

    # ---- Google Drive
    def google_client(self) -> gdrive.ClientConfig | None:
        """The app's OAuth client: env vars, src/google_client.json (not in git) or the app's data folder."""
        data = os.environ.get("FLET_APP_STORAGE_DATA")
        return gdrive.client_config(HERE / "google_client.json", *([Path(data) / "google_client.json"] if data else []))

    def google_auth(self) -> gdrive.GoogleAuth | None:
        data, cfg = os.environ.get("FLET_APP_STORAGE_DATA"), self.google_client()
        return gdrive.GoogleAuth(cfg, Path(data) / "google" / "token.json") if data and cfg else None

    def drive(self) -> gdrive.DriveProvider | None:
        """One provider for the session (it remembers the Drive folder ids between syncs)."""
        if self._drive is None:
            auth = self.google_auth()
            self._drive = gdrive.DriveProvider(auth, root_name=gdrive.clean_folder_name(
                self.settings.sync_drive_folder)) if auth and auth.signed_in else None
        return self._drive

    def syncer(self) -> sync.Syncer | None:
        state = self.sync_state()
        if not state or env("LIBRARY"):
            return None
        if self.settings.sync_mode == "gdrive":
            provider = self.drive()
            if provider is None:
                return None
        else:
            provider = sync.FolderProvider(Path(self.settings.sync_folder))
        return sync.Syncer(self.local_copy(state), provider, sync.Manifest(state / "manifest.json"), trash=state / "trash",
                           device=platform.node().split(".")[0] or str(self.page.platform.value))

    async def sync_now(self, e=None):
        """One sync in the background. Files open with unsaved changes wait for the next one; files
        open in the editor without changes are reloaded if a newer version arrives."""
        if self._closing:
            return
        if self._syncing or getattr(self, "_renaming", False):
            self._sync_again = True              # asked while one is running: run again right after
            return
        syncer = self.syncer()
        if not syncer:
            return
        self._syncing = True
        self._sync_again = False
        self.draw_sync_status()
        root = syncer.local
        busy = {d.path.resolve().relative_to(root.resolve()).as_posix() for d in self.docs
                if d.path and d.dirty and d.path.resolve().is_relative_to(root.resolve())}
        self._running_syncer = syncer
        try:
            done = asyncio.Event()
            showing = asyncio.ensure_future(self.show_arrivals(root, done))
            try:
                with self.busy.paused():         # it has its own icon
                    report = await asyncio.to_thread(syncer.sync, busy)
            finally:
                done.set()
            await showing                        # never two readings of the library at once
        finally:
            # cancelled (the window was closed some other way, e.g. quitting from the Dock): without this the
            # thread would go on to the last file and Python would wait for it, with no window
            syncer.stop.set()
            self._syncing = False
        if self._closing:
            return
        self.sync_report = report
        if report.changed_local:
            await self.reload_after_sync(root, report)
        if report.auth_required:
            self.toast(tr("gd.auth_required"))
        elif report.remote_reset:
            self.toast(tr("sync.remote_reset"))
        elif report.conflicts:
            self.toast(tr("sync.conflicts", n=len(report.conflicts), first=report.conflicts[0]))
        elif report.errors and not report.offline:
            self.toast(tr("sync.errors", n=len(report.errors), first=report.errors[0]))
        self.draw_sync_status()
        if self._sync_again:                     # settings or files changed during the sync
            await self.sync_now()

    async def show_arrivals(self, root: Path, done: asyncio.Event):
        """During a sync, every SYNC_SHOW seconds: the songs arrived so far appear in the library (a first sync may take
        minutes). Read off the UI thread, and drawn only if something changed, so that nothing moves under the finger."""
        while not done.is_set():
            try:
                await asyncio.wait_for(done.wait(), SYNC_SHOW)
            except asyncio.TimeoutError:
                if self.screen == "library" and self.root == root and not self._closing:
                    try:
                        await self.rescan_in_background(only_changes=True)
                    except Exception as err:      # noqa: BLE001 — the sync goes on; the next round tries again
                        report.remember(err)

    async def reload_after_sync(self, root: Path, report: sync.Report):
        if self.screen == "library":
            await self.rescan_in_background()
        elif self.screen == "setlist":
            await self.menu_closed()
            if self.screen == "setlist":
                self.reload_setlist()
        elif self.screen == "editor":
            changed = {(root / rel).resolve() for rel in report.downloaded}
            reloaded = []
            for d in self.docs:
                if d.path and not d.dirty and d.path.resolve() in changed:
                    try:
                        d.text = d.saved = d.base = d.path.read_text(encoding="utf-8")
                        d.history.clear()                 # another device's version: a fresh start
                        d.missing = False
                        reloaded.append(d)
                    except (OSError, UnicodeDecodeError):
                        continue
            if not reloaded:
                return
            if self.doc in reloaded:
                self.show_doc()
            self.update_chrome()
            await self.render()

    async def sync_loop(self):
        while True:
            await asyncio.sleep(SYNC_EVERY)
            await self.sync_now()

    def sync_status_text(self) -> str:
        songs = self._running_syncer.progress if self._running_syncer else None
        count = tr("sync.songs", done=songs[0], total=songs[1]) if songs and songs[1] else ""
        if self._syncing:
            return tr("sync.running") + (f" {count}" if count else "")
        r = self.sync_report
        if r and r.auth_required:
            return tr("gd.auth_required")
        if r and r.offline:
            return tr("sync.offline")
        state = self.sync_state()
        last = sync.Manifest(state / "manifest.json").last_sync if state else None
        text = tr("sync.last", when=time.strftime("%H:%M", time.localtime(last))) if last else tr("sync.never")
        if count:
            text += f" · {count}"
        if r and r.conflicts:
            text += " · " + tr("sync.conflicts", n=len(r.conflicts), first=r.conflicts[0])
        return text

    def draw_sync_status(self):
        on = self.syncer() is not None
        self.sync_btn.visible = self.sync_box.visible = on
        if not self._syncing:
            self.sync_count.visible = False
        if on:
            name, color = sync_look(self._syncing, self.sync_report)
            ic.set_icon(self.sync_btn, name, color=color)
            if self._syncing and not self._spinning:
                self._spinning = True
                self.run(self.spin_sync_icon(), background=True)
            self.sync_btn.tooltip = self.sync_status_text() + "\n" + tr("sync.now")
        if self.screen == "settings":
            self.draw_settings()
        else:
            self.page.update()

    def draw_sync_count(self, turns: int):
        """ "234/500" on the icon, once the sync has been running for a couple of turns: a short one shows nothing."""
        done, total = (self._running_syncer and self._running_syncer.progress) or (0, 0)
        self.sync_count.visible = turns > 2 and total > 0
        self.sync_count.content.value = f"{done}/{total}"

    async def spin_sync_icon(self):
        """Turn the sync icon while a sync is running: one animated turn at a time."""
        img = self.sync_btn.icon
        turns = 0
        try:
            img.animate_rotation = ft.Animation(int(SPIN_SECONDS * 1000), ft.AnimationCurve.LINEAR)
            while self._syncing and not self._closing:
                if self.screen == "library":
                    turns += 1
                    img.rotate = turns * 2 * math.pi
                    self.sync_btn.tooltip = self.sync_status_text() + "\n" + tr("sync.now")
                    self.draw_sync_count(turns)
                    self.page.update(img, self.sync_btn, self.sync_box)
                elif self.screen == "settings":
                    self.sync_info.value = self.sync_status_text()
                    self.page.update(self.sync_info)
                await asyncio.sleep(SPIN_SECONDS)
        finally:
            self._spinning = False
            img.animate_rotation, img.rotate = None, 0          # straight again, without turning back
            if not self._closing:
                self.page.update()

    async def pick_sync_folder(self, e=None):
        if not os.environ.get("FLET_APP_STORAGE_DATA"):
            self.toast(tr("sync.unavailable"))
            return
        path = await self.picker.get_directory_path(dialog_title=tr("sync.choose"),
                                                    initial_directory=self.settings.sync_folder)
        if not path:
            return
        await self.activate_sync("folder", folder=path)

    async def activate_sync(self, mode: str, folder: str | None = None, account: str | None = None):
        """Switch the library to the local copy of a remote; the current songs can join it."""
        old_root = self.root
        choice = None
        if old_root and any(old_root.rglob("*.chs")):
            choice = await self.ask(tr("sync.merge_title"), ft.Text(tr("sync.merge_text", name=old_root.name)),
                                    [(tr("cancel"), None), (tr("sync.merge_no"), "no"), (tr("sync.merge_yes"), "yes")])
            if choice is None:
                return
        self.settings.sync_mode, self.settings.sync_folder, self.settings.sync_account = mode, folder, account
        await self.save_settings()
        local = self.library_root()
        self.sync_report = None
        self.set_root(local)
        self.draw_settings()
        await self.sync_now()                     # first what the remote already has (e.g. its examples/)…
        if choice == "yes" and old_root and old_root.resolve() != local.resolve():
            # …then only the songs it lacks, at the same paths: no duplicates, no conflict copies
            if library.merge_into(old_root, local, sync.is_synced):
                self.rescan()
                await self.sync_now()

    async def stop_sync(self, e=None):
        """The local copy stays in the app's data (and is used again if the same folder is chosen)."""
        self.settings.sync_mode, self.settings.sync_folder, self.settings.sync_account = "none", None, None
        await self.save_settings()
        self.sync_report = None
        self.set_root(self.library_root())
        self.draw_sync_status()

    async def connect_google(self, e=None):
        """Device-flow sign-in: show the code, wait for the user to confirm it on any device."""
        if not os.environ.get("FLET_APP_STORAGE_DATA"):
            self.toast(tr("sync.unavailable"))
            return
        auth = self.google_auth()
        if auth is None:
            self.toast(tr("gd.no_client"))
            return
        try:
            dc = await asyncio.to_thread(auth.start)
        except (sync.Offline, OSError) as err:
            self.toast(tr("gd.failed", err=err))
            return
        state = {"cancelled": False}
        status = ft.Text(tr("gd.waiting"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)

        def cancel(e=None):
            state["cancelled"] = True
            self.page.pop_dialog()

        dialog = ft.AlertDialog(
            modal=True, title=ft.Text(tr("gd.code_title")),
            content=ft.Column(tight=True, spacing=12, controls=[
                ft.Text(tr("gd.code_text", url=dc.verification_url)),
                ft.Text(dc.user_code, size=32, weight=ft.FontWeight.W_700, selectable=True,
                        font_family=CODE_FONT, text_align=ft.TextAlign.CENTER),
                ft.Row(wrap=True, spacing=8, controls=[
                    ft.FilledTonalButton(tr("gd.open"), icon=ic.icon("external-link", ic.SMALL + 2, ft.Colors.ON_SECONDARY_CONTAINER),
                                         on_click=lambda e: self.run(self.launcher.launch_url(dc.verification_url))),
                    ft.OutlinedButton(tr("gd.copy"), icon=ic.icon("copy", ic.SMALL + 2, ft.Colors.PRIMARY),
                                      on_click=lambda e: self.run(self.clipboard.set(dc.user_code)))]),
                ft.Row(spacing=8, controls=[ft.ProgressRing(width=16, height=16, stroke_width=2), status])]),
            actions=[ft.TextButton(tr("cancel"), on_click=cancel)])
        self.page.show_dialog(dialog)
        interval, result = dc.interval, "pending"
        while not state["cancelled"]:
            await asyncio.sleep(interval)
            if state["cancelled"]:
                return
            try:
                result = await asyncio.to_thread(auth.poll, dc)
            except (sync.Offline, OSError):
                continue                                  # network hiccup: keep waiting
            if result == "slow_down":
                interval += 5
            elif result != "pending":
                break
        if state["cancelled"]:
            return
        if result != "ok":
            status.value = tr("gd.denied") if result == "denied" else tr("gd.expired")
            self.page.update()
            return
        self.page.pop_dialog()
        self._drive = None
        try:
            account = (await asyncio.to_thread(self.drive().account)).get("emailAddress") or "google"
        except (sync.Offline, sync.AuthRequired, OSError) as err:
            self.toast(tr("gd.failed", err=err))
            return
        await self.activate_sync("gdrive", account=account)

    async def set_drive_folder(self, e=None):
        """New name of the app's folder in Drive: while connected, the library moves to that folder
        (a different local copy); the old one stays as it is, in Drive and locally."""
        name = gdrive.clean_folder_name(self.gd_folder.value or "")
        old = gdrive.clean_folder_name(self.settings.sync_drive_folder)
        self.gd_folder.value = name
        if name == old:
            self.draw_settings()
            return
        connected = self.settings.sync_mode == "gdrive" and self.settings.sync_account
        if connected and await self.ask(tr("gd.folder_title"), ft.Text(tr("gd.folder_text", name=name, old=old)),
                                        [(tr("cancel"), None), (tr("gd.folder_ok", name=name), "ok")]) != "ok":
            self.gd_folder.value = old
            self.draw_settings()
            return
        self.settings.sync_drive_folder = name
        self._drive = None
        if connected:
            await self.activate_sync("gdrive", account=self.settings.sync_account)
        else:
            await self.save_settings()
            self.draw_settings()

    async def disconnect_google(self, e=None):
        auth = self.google_auth()
        if auth:
            auth.sign_out()
        self._drive = None
        if self.settings.sync_mode == "gdrive":
            await self.stop_sync()
        self.draw_settings()

    # ================================================================ library screen
    def build_library(self):
        """Controls of the library screen, built once: app bar (sync state, refresh, import, settings),
        search with sorting and view switch, the breadcrumbs and the body that draw_library fills."""
        self.sync_btn = ic.button("cloud-check", tr("sync.now"), self.sync_now, visible=False)
        # how far a running sync is, on the icon like a notification: on a tablet there is no tooltip to hover
        self.sync_count = ft.Container(
            ft.Text("", size=9, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE, no_wrap=True), visible=False, top=0,
            right=0, bgcolor=pal.RED, border_radius=7, padding=ft.Padding.symmetric(horizontal=4), ignore_interactions=True)
        self.sync_box = ft.Stack(height=48, clip_behavior=ft.ClipBehavior.NONE, controls=[
            ft.Container(self.sync_btn, padding=ft.Padding.symmetric(vertical=4)), self.sync_count])
        self.lib_appbar = ft.AppBar(
            title=ft.Text(tr("library"), size=18, weight=ft.FontWeight.W_600),
            actions=[
                # which version is running, at a glance
                ft.Text(tr("lib.version", v=__version__) + (f" · {COMMIT}" if COMMIT else ""), size=12, color=ft.Colors.ON_SURFACE_VARIANT, no_wrap=True),
                ft.Container(width=6),
                self.sync_box,
                ic.button("rotate-cw", tr("lib.refresh"), lambda e: self.rescan()),
                ic.button("file-input", tr("lib.import"), lambda e: self.run(self.open_import())),
                ic.button("settings", tr("settings"), self.show_settings),
                ft.Container(width=4),
            ])
        # the hint stays short (it must fit an iPad in portrait); the tooltip explains the whole syntax
        self.search = ft.TextField(
            hint_text=tr("lib.search_hint"), tooltip=tr("lib.search_help"),
            prefix_icon=ft.Container(ic.icon("search", ic.SMALL + 2), padding=ft.Padding.only(left=12, right=8)),
            dense=True, filled=True, expand=True, on_change=self.on_search,
            border=ft.OutlineInputBorder(border_radius=24))
        self.clear_btn = ic.button("x", tr("lib.clear_search"), self.clear_search, size=ic.SMALL + 2)
        # one menu for the sort field and its direction; the button shows both ("↑ Title")
        self.sort_icon = ic.icon("arrow-up-narrow-wide", ic.SMALL + 2)
        self.sort_label = ft.Text("", size=13, color=ft.Colors.ON_SURFACE_VARIANT)
        self.sort_menu = ft.PopupMenuButton(
            tooltip=tr("lib.sort"), menu_position=ft.PopupMenuPosition.UNDER,
            content=ft.Container(
                padding=ft.Padding.symmetric(horizontal=10, vertical=8), border_radius=18,
                content=ft.Row(tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                               controls=[self.sort_icon, self.sort_label])))
        self.watch_menu(self.sort_menu)
        self.view_btn = ic.button("list", tr("lib.view_list"), self.toggle_view)
        self.lib_tools = ft.Row(spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            self.search, ft.Container(width=4), self.sort_menu, self.view_btn])
        self.crumbs = ft.Row(spacing=0, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER)
        self.items = ft.ListView(expand=True, spacing=0, on_scroll=self.on_lib_scroll, scroll_interval=50, padding=ft.Padding.only(bottom=80))
        # cards: rows of fixed-size cards, with full-width A–Z headers between them (built lazily by the list)
        self.cards = ft.ListView(expand=True, spacing=CARD_GAP, on_scroll=self.on_lib_scroll, scroll_interval=50, padding=ft.Padding.only(top=4, bottom=80))
        # bottom-right actions (a page has a single floating action button): all as tall as the round one
        big = ft.ButtonStyle(padding=ft.Padding.symmetric(horizontal=20),
                             shape=ft.RoundedRectangleBorder(radius=16), elevation=3)
        self.folder_btn = ft.FilledTonalButton(
            tr("new_folder"), icon=ic.icon("folder-plus", color=ft.Colors.ON_SECONDARY_CONTAINER), style=big,
            height=ACTION_H, on_click=self.new_folder)
        self.folder_icon_btn = ft.Container(          # on narrow screens
            width=ACTION_H, height=ACTION_H, border_radius=16, ink=True, alignment=ft.Alignment.CENTER, visible=False,
            bgcolor=ft.Colors.SECONDARY_CONTAINER, tooltip=tr("new_folder"), on_click=self.new_folder,
            shadow=ft.BoxShadow(blur_radius=6, color=ft.Colors.with_opacity(0.3, ft.Colors.BLACK)),
            content=ic.icon("folder-plus", color=ft.Colors.ON_SECONDARY_CONTAINER))
        self.song_btn = ft.FilledButton(tr("new_song"), icon=ic.icon("plus", color=ft.Colors.ON_PRIMARY), style=big,
                                        height=ACTION_H, on_click=self.new_song)
        self.setlist_btn = ft.FilledButton(tr("sl.new"), icon=ic.icon("plus", color=ft.Colors.ON_PRIMARY), style=big,
                                           height=ACTION_H, on_click=self.new_setlist, visible=False)
        self.lib_actions = ft.Row(tight=True, spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            self.folder_btn, self.folder_icon_btn, self.song_btn, self.setlist_btn,
            self.round_report(visible=self.report_on)])
        self.lib_body = ft.Container(expand=True, padding=ft.Padding.symmetric(horizontal=12, vertical=8),
                                     bgcolor=ft.Colors.SURFACE)
        # built once: redrawing only swaps the results, so the search field keeps its focus while typing
        self.lib_results = ft.Container(expand=True, on_size_change=self.on_results_size, size_change_interval=100)
        self.lib_width: float | None = None      # the real width of the results (page.width is not: window frame)
        # the A–Z index in a column right of the results only (not over the tools above), centred in it
        self.lib_index = ft.Container(width=22, alignment=ft.Alignment.CENTER, visible=False)
        self.lib_main = ft.Stack(expand=True, controls=[
            ft.Column(expand=True, spacing=8, horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
                      controls=[self.lib_tools, self.crumbs, ft.Divider(height=1),
                                ft.Row(expand=True, spacing=4, vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                                       controls=[self.lib_results, self.lib_index])]),
            ft.Container(self.lib_actions, right=8, bottom=8)])
        self.card_layout: tuple[int, int] | None = None      # (columns, card width) the cards were built for

    def set_root(self, root: Path):
        self.root, self.cwd, self.query = root, root, ""
        self.search.value = ""
        self.rescan()

    def rescan(self):
        if not self.root:
            return
        self.show_tree(self.read_tree(self.root))

    @staticmethod
    def read_tree(root: Path) -> library.Folder:
        data = os.environ.get("FLET_APP_STORAGE_DATA")
        return library.scan(root, library.Index(library.index_path(Path(data), root) if data else None))

    @staticmethod
    def library_signature(tree: library.Folder):
        """What the library screen shows of the folders and songs: two equal ones would draw the same thing."""
        folders, todo = [], [tree]
        while todo:
            f = todo.pop()
            folders.append(f.path)
            todo += f.folders
        return sorted(folders), sorted((s.path, s.mtime) for s in tree.walk())

    def setlist_files(self):
        return [(p.relative_to(self.root).as_posix(), p.stat().st_mtime_ns) for p in setlist.files(self.root)] + \
            [(f, 0) for f in setlist.all_folders(self.root)]          # an empty folder made or removed elsewhere too

    async def rescan_in_background(self, only_changes: bool = False):
        """Like rescan, reading off the UI thread: after a sync there may be a thousand new files to read."""
        root, before = self.root, self.tree
        tree = await asyncio.to_thread(self.read_tree, root)
        await self.menu_closed()                           # never under an open menu: its click would be lost
        if root != self.root or self.tree is not before:   # it was read again meanwhile: that one is newer
            return
        if only_changes and self.library_signature(tree) == self.library_signature(before) and \
                self.setlist_files() == self._setlists_shown:
            return
        self.show_tree(tree)

    def show_tree(self, tree: library.Folder):
        self.tree, self._setlists_shown = tree, self.setlist_files()
        if self.cwd is None or (self.find_folder(self.cwd) is None and not self.at_setlists()):
            self.cwd = self.root
        self.draw_library()

    # ---- the examples: the app's own files, read only, always those of this version, never synced (SPEC §8.2)
    @property
    def examples(self) -> library.Folder:
        if self._examples is None:
            self._examples = library.scan(EXAMPLES)
        return self._examples

    def is_example(self, path: Path | None) -> bool:
        """A song or folder of the built-in examples. Not when they are the library itself (development)."""
        return path is not None and self.root != EXAMPLES and path.is_relative_to(EXAMPLES)

    def find_folder(self, path: Path) -> library.Folder | None:
        return self.examples.find(path) if self.is_example(path) else self.tree.find(path)

    def target_folder(self) -> Path:
        """Where a new or imported song goes: the open folder, the main one during a search or in the examples."""
        return self.root if not self.cwd or self.is_example(self.cwd) or self.at_setlists() else self.cwd

    def old_examples(self) -> bool:
        """The library has the "examples" folder that versions up to 0.63 copied into it."""
        old = self.root / "examples"
        return self.root != EXAMPLES and (old / "demo.chs").is_file() and (old / "amazing_grace.chs").is_file()     # their old names

    def examples_notice(self) -> ft.Control:
        def done(e):
            self.settings.examples_told = True
            self.run(self.save_settings())
            self.draw_library()
        return ft.Container(     # a fixed height: the A–Z index counts the rows' heights (draw_letter_index)
            bgcolor=EXAMPLES_BG, border_radius=8, padding=ft.Padding.only(left=14, right=6, top=6, bottom=6), height=56,
            content=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("book-open", 20, EXAMPLES_COLOR), ft.Text(tr("lib.examples_notice"), size=13, expand=True,
                                                                  max_lines=2, overflow=ft.TextOverflow.ELLIPSIS),
                ft.TextButton(tr("lib.examples_ok"), on_click=done)]))

    def system_insets(self) -> tuple[float, float, float, float]:
        """The room taken by the system's bars and cut-outs (left, top, right, bottom): on a phone the status bar above
        and the navigation bar below; nothing on desktop."""
        pad = getattr(getattr(self.page, "media", None), "padding", None)
        return tuple(float(getattr(pad, side, 0) or 0) for side in ("left", "top", "right", "bottom")) if pad \
            else (0.0, 0.0, 0.0, 0.0)

    def place_overlays(self, update: bool = False):
        """The controls drawn over the whole window, out of the SafeArea, kept clear of the system's bars (SPEC §8.2):
        the full screen's buttons at the top, the report button at the bottom right."""
        left, top, right, bottom = self.system_insets()
        # a narrow screen (a phone upright): the bar gets the whole width and wraps, else it would go off on the left;
        # a wide one keeps it compact at the right, so that the rest of the strip stays the music's
        width = self.page.width or getattr(self.page.window, "width", None) or 1000
        narrow = width - left - right < FULL_BAR_WIDTH
        self.exit_fullscreen_btn.left = 16 + left if narrow else None
        self.exit_fullscreen_btn.top = 12 + top
        self.exit_fullscreen_btn.right = 16 + right
        self.report_btn.right, self.report_btn.bottom = 20 + right, 16 + bottom
        if update:
            with contextlib.suppress(RuntimeError, AssertionError):     # not on the screen now
                self.report_btn.update()
                if self.fullscreen:
                    self.exit_fullscreen_btn.update()

    def on_resize(self, e=None):
        self.place_overlays(update=True)
        if self.screen == "setlist":
            self.run(self.preview_song())
        if self.screen == "editor":
            self.draw()
            if self.show_editor and self.paint_numbers():       # another width wraps the lines elsewhere
                self.gutter.update()
        elif self.screen == "library":
            self.place_actions()
            self.lib_actions.update()
            self.fill_visible()                   # a taller window shows more rows
            if self.settings.library_view != "cards":
                return
            self._resize_ticket = getattr(self, "_resize_ticket", 0) + 1
            self.run(self.relayout_cards(self._resize_ticket))

    def on_results_size(self, e):
        """The results area got its real width: rebuild the cards if their columns no longer fit it."""
        if abs((self.lib_width or 0) - e.width) < 1:
            return
        self.lib_width = e.width
        if self.screen == "library" and self.settings.library_view == "cards":
            self._resize_ticket = getattr(self, "_resize_ticket", 0) + 1
            self.run(self.relayout_cards(self._resize_ticket))

    async def relayout_cards(self, ticket: int):
        """Card rows depend on the window width: rebuild them once resizing pauses, and only if the
        columns changed (not for height changes, e.g. the on-screen keyboard)."""
        await asyncio.sleep(0.15)
        if ticket != self._resize_ticket or self.screen != "library":
            return
        n, w = self.fit_cards()
        if self.card_layout != (n, round(w)):
            self.draw_library()

    def round_report(self, **kw) -> ft.Container:
        return ft.Container(
            width=ACTION_H, height=ACTION_H, shape=ft.BoxShape.CIRCLE, ink=True, alignment=ft.Alignment.CENTER,
            bgcolor=pal.RED, tooltip=tr("rep.title"), on_click=self.open_report, content=ic.icon("bug", 22, ft.Colors.WHITE),
            shadow=ft.BoxShadow(blur_radius=6, color=ft.Colors.with_opacity(0.3, ft.Colors.BLACK)), **kw)

    def place_actions(self):
        """The library has its own round button, in one row with the other two; on a narrow screen "New folder" is
        its icon alone, so that the three fit."""
        narrow = (self.page.width or 1000) < 440
        there = self.at_setlists()               # in the "Setlist" folder one makes setlists (and folders of setlists)
        self.folder_btn.visible, self.folder_icon_btn.visible = not narrow, narrow
        self.song_btn.visible, self.setlist_btn.visible = not there, there
        self.report_btn.visible = False

    def fit_cards(self) -> tuple[int, float]:
        """Columns and card width for the current window: as many columns as fit cards at most
        CARD_MAX_W wide, sharing the width (every card is CARD_H tall)."""
        # the results' real width once known (else the window's less lib_body's padding), less room on the right:
        # the A–Z index and the scrollbar, the ⋮ of the last card off the edge
        width = (self.lib_width or (self.page.width or 1000) - 2 * 12) - CARD_RIGHT
        n = max(1, math.ceil(width / (CARD_MAX_W + CARD_GAP)))
        return n, (width - CARD_GAP * (n - 1)) / n

    def card_rows(self, cards: list[ft.Control], height: float = CARD_H) -> list[ft.Control]:
        n, w = self.fit_cards()
        return [ft.Row(spacing=CARD_GAP, controls=[ft.Container(width=w, height=height, content=c)
                                                   for c in cards[i:i + n]])
                for i in range(0, len(cards), n)]

    def letter_header(self, letter: str, going_on: bool = False) -> ft.Control:
        """ "A ─────────" between the groups of songs; going_on: the letter of a group begun in the row before,
        repeated at the start of the row in a paler colour."""
        return ft.Container(
            height=LETTER_H, padding=ft.Padding.only(left=2, right=4, top=10, bottom=2),
            content=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Text(letter, size=20, weight=ft.FontWeight.W_700,
                        color=ft.Colors.OUTLINE if going_on else ft.Colors.PRIMARY),
                ft.Container(expand=True, height=1.5, bgcolor=ft.Colors.OUTLINE_VARIANT)]))

    def draw_letter_index(self, items: list[ft.Control], starts: dict[str, int], cards: bool, descending: bool):
        """The A–Z index right of the results (cards or list, grouped by letter): every letter, pale where there is
        no group; a click scrolls to the row where that letter starts, or the next one there is (index_target).
        `starts`: group → index of its row in `items`; the offset is the sum of the rows' fixed heights before it."""
        present = [k for k in starts if k]
        if not present:
            self.lib_index.visible = False
            return
        gap, top = (CARD_GAP, 4.0) if cards else (0.0, 0.0)          # the views' spacing and top padding

        def offset(i: int) -> float:
            return top + sum((c.height or FOLDER_H) + gap for c in items[:i])
        letters = [chr(c) for c in range(ord("A"), ord("Z") + 1)]
        letters = (letters[::-1] if descending else letters) + (["#"] if "#" in present else [])
        step = max(10.0, min(18.0, ((self.page.height or 800) - 220) / len(letters)))

        def jump(letter):
            def go(e):
                k = library.index_target(present, letter, descending)
                view = self.lib_results.content
                if k is not None and view in (self.cards, self.items):
                    self.lib_scroll = offset(starts[k])
                    self.run(self.scroll_library(view, self.lib_scroll, 250))
            return go
        self.lib_index.content = ft.Column(spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                                           controls=[
            ft.Container(width=22, height=step, alignment=ft.Alignment.CENTER, on_click=jump(k),
                         content=ft.Text(k, size=min(12, step - 2), weight=ft.FontWeight.W_700,
                                         color=ft.Colors.PRIMARY if k in present else ft.Colors.OUTLINE_VARIANT))
            for k in letters])
        self.lib_index.visible = True

    def letter_grid(self, groups: list, card) -> list[ft.Control]:
        """The song cards of all the A–Z groups in one full grid: a letter starts where its first card is, also in the
        middle of a row. Over every row a strip: a letter and its line over its cards, broken where the next letter
        starts; a row always begins with a letter, in a paler colour when it goes on from the row before.
        Rows are filled lazily."""
        n, w = self.fit_cards()
        flat = [(s, letter, i == 0) for letter, group in groups for i, s in enumerate(group)]
        lettered = any(letter for letter, _ in groups)     # without A–Z groups (other orders, the examples): no strips
        rows = []
        for i in range(0, len(flat), n):
            part = flat[i:i + n]

            def build(part=part):
                cards = ft.Row(spacing=CARD_GAP, controls=[ft.Container(width=w, height=CARD_H, content=card(s))
                                                           for s, _, _ in part])
                if not lettered:
                    return cards
                runs = []                         # [letter, goes on from the row before, cards] per strip segment
                for _, letter, first in part:
                    if first or not runs:
                        runs.append([letter, not first, 0])
                    runs[-1][2] += 1
                strip = ft.Row(spacing=CARD_GAP, controls=[
                    ft.Container(width=k * w + (k - 1) * CARD_GAP, height=LETTER_H,
                                 content=self.letter_header(letter, going_on))
                    for letter, going_on, k in runs])
                return ft.Column(spacing=0, controls=[strip, cards])
            row = ft.Container(height=CARD_H + (LETTER_H if lettered else 0))
            if self._lazy:
                self._unfilled[id(row)] = build
            else:
                row.content = build()
            rows.append(row)
        return rows

    def show_library(self):
        if self.fullscreen:
            self.set_fullscreen(False, redraw=False)
        self.screen, self.sl = "library", None
        self.page.appbar = self.lib_appbar
        self.page.floating_action_button = None
        self.page.controls = [ft.SafeArea(expand=True, content=self.lib_body)]
        self.cards.controls, self.items.controls = [], []       # drawn again below: never sent twice
        self._remounted = True
        if self.root:
            self.rescan()             # titles or files may have changed meanwhile
        else:
            self.draw_library()
        self.draw_sync_status()
        self.run(self.sync_now())

    # ---- long lists: rows empty but already as tall as they will be, filled when they come near the screen
    def lazy_rows(self, songs: list, per_row: int, height: float, build) -> list[ft.Control]:
        """The rows of `songs`, `build(songs of the row)` making each one's content: now, or on arrival if the
        list is long (Flet compares a whole list at every update: 1460 cards took 1.5 s before anything moved)."""
        rows = []
        for i in range(0, len(songs), per_row):
            part = songs[i:i + per_row]
            row = ft.Container(height=height)
            if self._lazy:
                self._unfilled[id(row)] = lambda part=part: build(part)
            else:
                row.content = build(part)
            rows.append(row)
        return rows

    def fill_visible(self, update: bool = True):
        """Fill the empty rows on the screen and within a screen of it, above and below; and always those at the
        top, where a list put on the page again starts without saying so."""
        if not self._unfilled:
            return
        view = self.lib_results.content
        screen = max(self.page.height or 800, 400)
        low, high = self.lib_scroll - screen, self.lib_scroll + 2 * screen
        y, new = 0.0, []
        for row in view.controls:
            h = (row.height or 72) + (view.spacing or 0)
            if y > high:
                break
            if (y + h >= low or y < screen) and id(row) in self._unfilled:
                row.content = self._unfilled.pop(id(row))()
                new.append(row)
            y += h
        if update and new:
            self.page.update(*new)                # these rows alone

    def on_lib_scroll(self, e: ft.OnScrollEvent):
        self.lib_scroll = e.pixels
        if self._unfilled and not self._filling:
            self._filling = True
            self.run(self.fill_soon())

    async def fill_soon(self):
        """Fill where the list is, not everywhere it passed: one filling at a time, for the latest position, with room
        for clicks in between (dragging the bar through 1460 songs kept the app busy for seconds)."""
        try:
            at = None
            while self.screen == "library" and at != self.lib_scroll:
                at = self.lib_scroll
                await asyncio.sleep(FILL_PAUSE)
                if at == self.lib_scroll or abs(at - self.lib_scroll) < (self.page.height or 800):
                    self.fill_visible()           # still, or slow enough to read: not while it flies past
        finally:
            self._filling = False

    def draw_library(self):
        """Redraw the library: breadcrumbs, then folders and songs of the open folder (or the search
        results) as cards or as a list, grouped A–Z when sorted by title or artist. Long lists
        are filled as they are scrolled (lazy_rows)."""
        if self.screen != "library":
            return
        self.page.floating_action_button = None
        if not self.tree:
            self.lib_body.content = ft.Column(
                expand=True, alignment=ft.MainAxisAlignment.CENTER,
                horizontal_alignment=ft.CrossAxisAlignment.CENTER, spacing=14,
                controls=[
                    ic.icon("folder-open", ic.LARGE, ft.Colors.OUTLINE),
                    ft.Text(tr("lib.choose_title"), size=18),
                    ft.Text(tr("lib.choose_help"),
                            color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.FilledButton(tr("lib.choose_button"), icon=ic.icon("folder-open", color=ft.Colors.ON_PRIMARY),
                                    on_click=self.pick_root),
                ])
            self.page.update()
            return

        st = self.settings
        cards = st.library_view == "cards"
        ic.set_icon(self.view_btn, "list" if cards else "layout-grid")     # the view the button switches to
        self.view_btn.tooltip = tr("lib.view_list") if cards else tr("lib.view_cards")
        self.draw_sort_menu()
        if self.at_setlists():                   # the search there filters the setlists, it never lists songs
            self.search.suffix_icon = self.clear_btn if self.query else None
            self.draw_setlists(cards)
            return
        folder = self.find_folder(self.cwd) or self.tree
        in_examples = self.is_example(folder.path)
        searching = bool(self.query.strip())
        self.search.suffix_icon = self.clear_btn if self.query else None
        if searching:
            # from the open folder down, through its subfolders (SPEC §8.2): never what is above it
            songs = library.sort_songs(library.search(folder, self.query), st.sort_by, st.sort_desc)
            devlog.log("search", query=self.query, folder=str(folder.path), results=len(songs))
            where = self.place_label(EXAMPLES) if folder.path == EXAMPLES else \
                self.home_label() if folder is self.tree else folder.name
            self.crumbs.controls = [ft.Text(tr("lib.results", n=len(songs), folder=where), color=ft.Colors.ON_SURFACE_VARIANT)]
            folders = []
        else:
            songs = library.sort_songs(folder.songs, st.sort_by, st.sort_desc)
            if in_examples:                       # the examples are lessons: always in their order (001, 002…)
                songs = sorted(folder.songs, key=lambda s: s.path.name)
            self.crumbs.controls = self.breadcrumbs(folder)
            folders = [f for f in folder.folders if not self.only_setlists(f)]
        self._lazy, self._unfilled = len(songs) > MANY_SONGS, {}
        self.place_actions()                      # the width may be known only now (phones)
        self.tell_apart = tell_apart(songs)
        # the built-in examples: a folder of their own, first in the main folder
        at_home = not searching and folder is self.tree and self.root != EXAMPLES
        show_examples = at_home and st.show_examples
        # A–Z groups when sorted by title or artist (by that field's initial); folders always first
        # A–Z groups (and their index) — not for the examples outside a search: they keep their lesson order
        field = None if in_examples and not searching else library.GROUPED_SORTS.get(st.sort_by)
        groups = library.group_by_letter(songs, field, st.sort_desc) if field else [(None, songs)]
        starts: dict[str, int] = {}               # A–Z group → index of the row where it starts (draw_letter_index)
        if cards:
            first = [self.folder_card(tr("lib.examples"), self.examples.count(), EXAMPLES)] if show_examples else []
            first += [self.setlists_card()] if at_home else []
            items = self.card_rows(first + [self.folder_card(f.name, f.count(), f.path) for f in folders], FOLDER_H)
            at, n = len(items), self.fit_cards()[0]
            for letter, group in groups:
                starts[letter] = at
                at += len(group)
            starts = {k: len(items) + (i - len(items)) // n for k, i in starts.items()}
            items += self.letter_grid(groups, lambda s: self.song_card(s, show_folder=searching))
        else:
            # every row of a fixed height (the text of a tile is cut to fit): the A–Z index counts them
            fixed = lambda c: ft.Container(c, height=LIST_ROW_H)            # noqa: E731
            items = ([fixed(self.folder_tile(self.examples))] if show_examples else []) + \
                ([fixed(self.setlists_tile())] if at_home else []) + [fixed(self.folder_tile(f)) for f in folders]
            narrow = (self.page.width or 1000) < 700
            for letter, group in groups:
                if letter:
                    starts[letter] = len(items)
                    items.append(self.letter_header(letter))
                items += self.lazy_rows(group, 1, 88 if narrow else LIST_ROW_H, lambda part: self.song_tile(
                    part[0], show_folder=searching, lines=2 if narrow else 1))
        if show_examples and not st.examples_told and self.old_examples():
            items.insert(0, self.examples_notice())
            starts = {k: i + 1 for k, i in starts.items()}
        self.draw_letter_index(items, starts if field else {}, cards, st.sort_desc)
        if at_home and not folders and not songs:                  # only the app's own folders: the library itself is empty
            items.append(ft.Container(ft.Text(tr("lib.empty_folder"), color=ft.Colors.ON_SURFACE_VARIANT),
                                      padding=ft.Padding.all(16)))
        if not items:
            # a row of the list, never in its place: a list taken off the page and put back came back empty (SPEC §8.2)
            items = [ft.Container(ft.Text(tr("lib.no_songs") if searching else tr("lib.empty_folder"),
                                          color=ft.Colors.ON_SURFACE_VARIANT), padding=ft.Padding.all(16))]
        if cards:
            self.cards.controls = items
            view = self.cards
        else:
            self.items.controls = items
            view = self.items
        self.lib_results.content = view
        if self.lib_body.content is not self.lib_main:
            self.lib_body.content = self.lib_main
        n, w = self.fit_cards()
        self.card_layout = (n, round(w))
        # another folder, search or order starts from the top; the same one (back from a song, after a sync) stays
        # where it was
        key = (folder.path, self.query.strip(), st.sort_by, st.sort_desc, cards)
        moved = key != self._drawn
        if moved:
            self._drawn, self.lib_scroll = key, 0.0
        self.fill_visible(update=False)
        self.page.update()
        if (moved or self._remounted) and view in (self.cards, self.items):
            self.run(self.scroll_library(view, self.lib_scroll))
        self._remounted = False

    async def scroll_library(self, view: ft.ListView, offset: float, duration: int = 0):
        try:
            await view.scroll_to(offset=offset, duration=duration)
        except Exception:                         # noqa: BLE001 — the list left the screen meanwhile
            return

    def draw_setlists(self, cards: bool):
        """The "Setlist" folder, or one of its folders: their folders and setlists in place of songs."""
        if not (self.root / setlist.FOLDER / self.sl_folder).is_dir() and self.sl_folder:
            self.cwd = self.setlists_home                 # removed or renamed meanwhile (another device)
        self.place_actions()
        parts = [p for p in self.sl_folder.split("/") if p]
        up = self.sl_place("/".join(parts[:-1])) if parts else self.root
        self.crumbs.controls = [
            ic.button("corner-left-up", tr("lib.up"), lambda e: self.go(up)), ft.VerticalDivider(width=12),
            ft.TextButton(content=ft.Row(tight=True, spacing=6, controls=[
                ic.icon("house", ic.SMALL + 2, ft.Colors.PRIMARY), ft.Text(self.home_label())]),
                on_click=lambda e: self.go(self.root), tooltip=tr("lib.home", name=self.home_label()))]
        for i, label in enumerate([tr("sl.folder"), *parts]):
            self.crumbs.controls.append(ic.icon("chevron-right", ic.SMALL, ft.Colors.OUTLINE))
            if i == len(parts):
                self.crumbs.controls.append(ft.Text(label, weight=ft.FontWeight.W_600))
            else:
                self.crumbs.controls.append(ft.TextButton(
                    label, on_click=lambda e, p=self.sl_place("/".join(parts[:i])): self.go(p)))
        items, self._lazy, self._unfilled, self._drawn = self.setlist_items(cards), False, {}, None
        self.lib_index.visible = False
        view = self.cards if cards else self.items
        view.controls = (self.card_rows(items, FOLDER_H + 22) if cards else items) or [   # a line more: when changed
            ft.Container(ft.Text(tr("sl.none"), color=ft.Colors.ON_SURFACE_VARIANT), padding=ft.Padding.all(16))]
        self.lib_results.content = view
        self.lib_body.content = self.lib_main
        n, w = self.fit_cards()
        self.card_layout = (n, round(w))
        self.page.update()

    def home_label(self) -> str:
        """Name of the main folder as the user knows it: for a synced library its local copy (a folder
        called "library" in the app data) is shown as what it is a copy of."""
        state = self.sync_state()
        if state is not None and self.root and self.root == self.local_copy(state):
            st = self.settings
            return Path(st.sync_folder).name if st.sync_mode == "folder" else tr("gd.title")
        return self.root.name or str(self.root)

    def place_label(self, folder: Path) -> str:
        """`folder` for dialogs: "Google Drive › Jazz › Ballads" (main folder label, then the subfolders)."""
        if folder.is_relative_to(self.setlists_home):         # the "Setlist" folder and its folders
            return " › ".join([self.home_label(), tr("sl.folder"), *folder.relative_to(self.setlists_home).parts])
        if self.is_example(folder):
            return " › ".join([tr("lib.examples"), *folder.relative_to(EXAMPLES).parts])
        rel = folder.relative_to(self.root).parts if self.root and folder.is_relative_to(self.root) else None
        if rel is None:
            return str(folder)
        return " › ".join([self.home_label(), *rel])

    def breadcrumbs(self, folder: library.Folder) -> list[ft.Control]:
        """⬆ (parent folder) · 🏠 main folder › sub › sub: every part but the last opens that folder."""
        if self.is_example(folder.path):
            parts = [self.root, EXAMPLES]                       # they have no subfolders
        else:
            rel = folder.path.relative_to(self.root).parts
            parts = [self.root.joinpath(*rel[:i]) for i in range(len(rel) + 1)]
        at_root = folder.path == self.root
        out: list[ft.Control] = [
            (up := ic.button("corner-left-up", tr("lib.up"), lambda e: self.go(parts[-2]))),
            ft.VerticalDivider(width=12),
        ]
        ic.set_enabled(up, not at_root)
        for i, p in enumerate(parts):
            if i:
                out.append(ic.icon("chevron-right", ic.SMALL, ft.Colors.OUTLINE))
            label = self.home_label() if i == 0 else tr("lib.examples") if p == EXAMPLES else p.name
            current = p == folder.path
            if i == 0:
                home = ft.Row(tight=True, spacing=6, controls=[
                    ic.icon("house", ic.SMALL + 2, ft.Colors.ON_SURFACE if current else ft.Colors.PRIMARY),
                    ft.Text(label, weight=ft.FontWeight.W_600 if current else None)])
                out.append(ft.Container(home, padding=ft.Padding.symmetric(horizontal=8, vertical=6))
                           if current else ft.TextButton(content=home, on_click=lambda e: self.go(self.root),
                                                         tooltip=tr("lib.home", name=label)))
            elif current:
                out.append(ft.Text(label, weight=ft.FontWeight.W_600))
            else:
                out.append(ft.TextButton(label, on_click=lambda e, p=p: self.go(p)))
        return out

    def song_folder(self, s: library.SongFile) -> str:
        """The folder a song found by a search is in: "Jazz › Ballads" from the main folder, the main folder's own
        name for its songs (SPEC §8.2)."""
        folder = s.path.parent
        if self.root and folder != self.root and folder.is_relative_to(self.root) and not self.is_example(folder):
            return " › ".join(folder.relative_to(self.root).parts)
        return self.place_label(folder)

    def open_found_folder(self, s: library.SongFile):
        """A click on the folder of a search result: the search ends and that folder opens."""
        self.search.value = self.query = ""
        self.go(s.path.parent)

    def song_tile(self, s: library.SongFile, show_folder: bool = False, lines: int | None = None) -> ft.ListTile:
        mark = self.tell_apart.get(s.path)
        parts = [(x, None) for x in (s.artist, song_meta(s)) if x] + [(s.path.name, "file")] + \
                [(text, field) for field, text in song_dates(s).items()]
        spans: list[ft.TextSpan] = []
        if show_folder:                           # a search result: its folder first, which opens it
            spans += [ft.TextSpan(self.song_folder(s), ft.TextStyle(color=ft.Colors.PRIMARY, weight=ft.FontWeight.W_600),
                                  on_click=lambda e, s=s: self.open_found_folder(s)), ft.TextSpan(" · ")]
        for i, (text, field) in enumerate(parts):
            if i:
                spans.append(ft.TextSpan(" · "))
            spans.append(ft.TextSpan(text, ft.TextStyle(color=SAME_TITLE_COLOR, weight=ft.FontWeight.W_600)
                                     if field and field == mark else None))
        return ft.ListTile(
            leading=ic.icon("file-text", 22, CARD_LYRICS_BG, tooltip=tr("lib.lyrics_tip")) if s.view == "lyrics"
            else ic.icon("file-music", 22, ft.Colors.PRIMARY),
            title=ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=(
                [self.ext_badge(s.ext)] if s.ext else []) + [ft.Text(s.title, expand=True)]),
            subtitle=ft.Text(spans=spans, color=ft.Colors.ON_SURFACE_VARIANT, max_lines=lines,
                                                         overflow=ft.TextOverflow.ELLIPSIS if lines else None),
            trailing=ft.Row(tight=True, spacing=4, controls=[self.tag_chip(t) for t in s.tags[:4]] + (
                [] if self.is_example(s.path) else [self.song_menu(s.path, s.title)])),
            on_click=lambda e, p=s.path: self.open_song(p))

    def folder_tile(self, f: library.Folder) -> ft.ListTile:
        n = f.count()
        if self.is_example(f.path):
            return ft.ListTile(
                leading=ic.icon("book-open", 22, EXAMPLES_COLOR), title=ft.Text(tr("lib.examples")),
                subtitle=ft.Text(tr_count(n, "songs") + " · " + tr("lib.read_only")), trailing=ic.icon("chevron-right"),
                tooltip=tr("lib.examples_tip"), on_click=lambda e, p=f.path: self.go(p))
        return ft.ListTile(
            leading=ic.icon("folder", 22, FOLDER_COLOR),
            title=ft.Text(f.name), subtitle=ft.Text(tr_count(n, "songs")),
            trailing=ft.Row(tight=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                            controls=[self.folder_menu(f.path), ic.icon("chevron-right")]),
            on_click=lambda e, p=f.path: self.go(p))

    def folder_menu(self, path: Path) -> ft.Control:
        """⋮ on a folder: its actions (rename, export as .zip, delete)."""
        return self.watch_menu(ft.PopupMenuButton(
            icon=ic.icon("ellipsis-vertical"), tooltip=tr("lib.folder_actions"),
            items=[ft.PopupMenuItem(content=ft.Text(tr("lib.rename")), icon=ic.icon("pencil-line", ic.SMALL + 2),
                                    on_click=lambda e, p=path: self.run(self.rename_folder(p))),
                   ft.PopupMenuItem(content=ft.Text(tr("lib.export_folder")), icon=ic.icon("archive", ic.SMALL + 2),
                                    on_click=lambda e, p=path: self.run(self.export_folder_zip(p))),
                   ft.PopupMenuItem(),
                   ft.PopupMenuItem(content=ft.Text(tr("lib.delete_folder")), icon=ic.icon("trash-2", ic.SMALL + 2, ft.Colors.ERROR),
                                    on_click=lambda e, p=path: self.run(self.delete_folder(p)))]))

    async def rename_folder(self, path: Path):
        """Rename a folder of the library (library.rename_folder): never during a sync, and the
        references of other songs to its MusicXML files follow it."""
        name = ft.TextField(label=tr("lib.folder_name"), value=path.name, autofocus=True)
        info = [ft.Text(tr_count(sum(1 for _ in path.rglob("*.chs")), "songs"), size=12,
                        color=ft.Colors.ON_SURFACE_VARIANT)]
        refs = library.outside_refs(self.root, path)
        if refs:
            info.append(ft.Text(tr("lib.rename_refs", n=len({s for s, _ in refs})), size=12))
        if self.sync_state() is not None:
            info.append(ft.Text(tr("lib.rename_synced"), size=12, color=ft.Colors.ON_SURFACE_VARIANT))
        choice = await self.ask(tr("lib.rename_title", name=path.name),
                                ft.Column(tight=True, spacing=8, controls=[name, *info]),
                                [(tr("cancel"), None), (tr("lib.rename"), "ok")])
        if choice != "ok":
            return
        async with self.files_moving() as free:     # the sync paused, as for every operation on files
            if not free:
                self.toast(tr("lib.rename_busy"))
                return
            try:
                result = library.rename_folder(path, name.value or "", self.root)
            except ValueError:                        # blank name, or already used next to it
                self.toast(tr("lib.rename_invalid"))
                return
            except OSError as err:
                self.toast(tr("lib.rename_failed", err=err))
                return
        if self.cwd and self.cwd.is_relative_to(path):
            self.cwd = result.path / self.cwd.relative_to(path)
        self.rescan()
        self.toast(tr("lib.renamed", old=path.name, new=result.path.name) +
                   (tr("lib.renamed_refs", n=len(result.updated)) if result.updated else ""))
        self.run(self.sync_now())

    def song_card(self, s: library.SongFile, show_folder: bool = False) -> ft.Control:
        """Title in a blue band (green for words and chords), then artist, key · time · tempo, tags, file and dates, one line each;
        every card has the same height (CARD_H), the file and the dates sit at the bottom."""
        lyrics = s.view == "lyrics"
        meta = []
        if lyrics:                                # the colour alone is not enough for everybody
            meta.append(ft.Container(ft.Text(tr("lib.lyrics"), size=11, weight=ft.FontWeight.W_600, color=CARD_LYRICS_BG),
                                     bgcolor=pal.GREEN_BG, border_radius=4, tooltip=tr("lib.lyrics_tip"),
                                     padding=ft.Padding.symmetric(horizontal=6, vertical=1)))
        # key, time and tempo always there, a dimmed "–" for what the song does not say: no gaps (SPEC §8.2)
        meta.append(meta_item("music", pretty_chord(s.key) if s.key else None, tr("lib.no_key")))
        meta.append(meta_item(None, s.time or None, tr("lib.no_time"), blank="–/–"))
        meta.append(meta_item("metronome", f"{s.tempo} BPM" if s.tempo else None, tr("lib.no_tempo")))
        one_line = dict(max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
        rows: list[ft.Control] = [
            ft.Text(s.artist or tr("lib.no_artist"), size=13, italic=not s.artist,
                    color=ft.Colors.ON_SURFACE_VARIANT if s.artist else DATE_COLOR, **one_line),
            ft.Container(ft.Row(spacing=12, scroll=ft.ScrollMode.HIDDEN, controls=meta), height=CARD_META_H),
            # the tags, the kind of its external file first ({ext}, SPEC §2.2c): their line is there also without
            # them, so the lines of all the cards side by side are aligned (SPEC §8.2)
            ft.Container(ft.Row(spacing=4, scroll=ft.ScrollMode.HIDDEN, controls=(
                [self.ext_badge(s.ext, chip=True)] if s.ext else []) + [self.tag_chip(t) for t in s.tags]),
                height=CARD_TAGS_H),
        ]
        rows.append(ft.Container(expand=True))                # file and dates at the bottom
        if show_folder:                       # a search result: the folder it is in, which a click opens (SPEC §8.2)
            rows.append(ft.Container(
                ft.Row(spacing=4, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ic.icon("folder", 14, ft.Colors.PRIMARY),
                    ft.Text(self.song_folder(s), size=12, weight=ft.FontWeight.W_600, color=ft.Colors.PRIMARY,
                            max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, expand=True)]),
                tooltip=tr("lib.found_in_tip"), on_click=lambda e, s=s: self.open_found_folder(s)))
        # the file (what Save as and Delete act on; tells copies with the same title apart)
        where = s.path.name
        mark = self.tell_apart.get(s.path)
        rows.append(ft.Text(where, size=12, color=SAME_TITLE_COLOR if mark == "file" else DATE_COLOR,
                            weight=ft.FontWeight.W_600 if mark == "file" else None, **one_line))
        dates = song_dates(s)
        for field in ("created", "modified"):     # one line each, empty when unknown: the lines above stay aligned
            text, hit = dates.get(field, " "), field == mark
            rows.append(ft.Text(text, size=12, color=SAME_TITLE_COLOR if hit else DATE_COLOR,
                                weight=ft.FontWeight.W_600 if hit else None, **one_line))
        title = ft.Container(
            bgcolor=CARD_LYRICS_BG if lyrics else CARD_TITLE_BG, height=60, alignment=ft.Alignment.CENTER_LEFT,
            padding=ft.Padding.only(left=14, right=2, top=8, bottom=8),
            content=ft.Row(spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Text(s.title, size=16, weight=ft.FontWeight.W_600, color=ft.Colors.WHITE, max_lines=2,
                        overflow=ft.TextOverflow.ELLIPSIS, expand=True)] + (
                [] if self.is_example(s.path) else [self.song_menu(s.path, s.title, ft.Colors.WHITE)])))
        body = ft.Container(
            ink=True, tooltip=s.path.name, on_click=lambda e, p=s.path: self.open_song(p),
            content=ft.Column(spacing=0, controls=[
                title,
                ft.Container(expand=True, padding=ft.Padding.only(left=14, right=14, top=10, bottom=12),
                             content=ft.Column(spacing=5, controls=rows))]))
        return ft.Card(elevation=1, margin=0, clip_behavior=ft.ClipBehavior.ANTI_ALIAS, content=body)

    def ext_badge(self, kind: str, chip: bool = False) -> ft.Control:
        """The kind of a song's external file ({ext}, SPEC §2.2c): PDF, ChordPro, ChordSheet, TXT. On a card `chip`, the
        first of its tags and as big as they are; on a row a small box before the title."""
        return ft.Container(
            ft.Text(library.EXT_KINDS.get(kind, kind.upper()), size=12 if chip else 10, weight=ft.FontWeight.W_700,
                    color=ft.Colors.WHITE, no_wrap=True),
            bgcolor=DRAFT_COLOR, border_radius=10 if chip else 4, tooltip=tr("ext.badge_tip"),
            padding=ft.Padding.symmetric(horizontal=8, vertical=2) if chip else ft.Padding.symmetric(horizontal=5, vertical=1))

    def folder_card(self, name: str, count: int, path: Path) -> ft.Control:
        """A folder of the library: icon, name (up to two lines) and number of songs; the ⋮ menu sits in
        the top right corner over the content, so it does not take a row of its own (on phones the count
        ended up against the bottom edge)."""
        sub = tr_count(count, "songs")
        example = self.is_example(path)                  # purple, its own icon, no actions (read only)
        if example:
            sub += " · " + tr("lib.read_only")
        return ft.Card(
            elevation=0, margin=0, bgcolor=EXAMPLES_BG if example else pal.AMBER_BG, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            # fit EXPAND: the clickable area fills the whole card, not just its text; the ⋮ above it keeps its own clicks
            content=ft.Stack(fit=ft.StackFit.EXPAND, expand=True, controls=[
                ft.Container(
                    padding=ft.Padding.only(left=14, right=14, top=12, bottom=12), ink=True,
                    on_click=lambda e: self.go(path), expand=True, tooltip=tr("lib.examples_tip") if example else None,
                    content=ft.Column(spacing=5, controls=[
                        ic.icon("book-open", 30, EXAMPLES_COLOR) if example else ic.icon("folder", 30, FOLDER_COLOR),
                        ft.Container(ft.Text(name, size=16, weight=ft.FontWeight.W_600, max_lines=2,
                                             overflow=ft.TextOverflow.ELLIPSIS), padding=ft.Padding.only(right=24)),
                        ft.Text(sub, size=12, color=ft.Colors.ON_SURFACE_VARIANT)])),
                *([] if example else [ft.Container(self.folder_menu(path), right=0, top=0)])]))

    def tag_chip(self, tag: str) -> ft.Control:
        return ft.Container(
            ft.Text(f"#{tag}", size=12, color=ft.Colors.PRIMARY), bgcolor=pal.BLUE_BG, border_radius=10,
            padding=ft.Padding.symmetric(horizontal=8, vertical=2), tooltip=tr("lib.tag_tooltip", tag=tag),
            on_click=lambda e: self.set_query(f"#{tag}"))

    def go(self, path: Path):
        self.cwd = path
        self.draw_library()

    def on_search(self, e):
        """Filter as you type, once typing pauses briefly (the field itself is never rebuilt)."""
        self.query = e.control.value or ""
        self._search_ticket = getattr(self, "_search_ticket", 0) + 1
        self.run(self.search_after_pause(self._search_ticket))

    async def search_after_pause(self, ticket: int):
        await asyncio.sleep(0.12)
        if ticket == self._search_ticket and self.screen == "library":
            self.draw_library()

    async def clear_search(self, e=None):
        self.set_query("")
        await self.search.focus()

    def set_query(self, query: str):
        self.search.value = self.query = query
        self.draw_library()

    def draw_sort_menu(self):
        """The sort button ("↑ Title") and its menu: the fields, then the two directions, the current
        ones checked."""
        st = self.settings
        self.sort_icon.src = f"{ic.FOLDER}/{'arrow-down-wide-narrow' if st.sort_desc else 'arrow-up-narrow-wide'}.svg"
        self.sort_label.value = tr(f"sort.{st.sort_by}")
        self.sort_menu.tooltip = tr("lib.sort_tip", field=tr(f"sort.{st.sort_by}"),
                                    order=tr("lib.descending" if st.sort_desc else "lib.ascending"))
        self.sort_menu.items = [
            *[ft.PopupMenuItem(content=ft.Text(tr(f"sort.{key}")), checked=key == st.sort_by, data=key,
                               on_click=self.on_sort) for key in library.SORT_KEYS],
            ft.PopupMenuItem(),                                  # divider
            *[ft.PopupMenuItem(content=ft.Text(tr(label)), checked=desc == st.sort_desc, data=desc,
                               on_click=self.on_sort_dir)
              for desc, label in ((False, "lib.ascending"), (True, "lib.descending"))]]

    def on_sort(self, e):
        self.settings.sort_by = e.control.data
        self.run(self.save_settings())
        self.draw_library()

    def on_sort_dir(self, e):
        self.settings.sort_desc = e.control.data
        self.run(self.save_settings())
        self.draw_library()

    def toggle_view(self, e=None):
        self.settings.library_view = "list" if self.settings.library_view == "cards" else "cards"
        self.run(self.save_settings())
        self.draw_library()

    async def pick_root(self, e=None):
        path = await self.picker.get_directory_path(dialog_title=tr("set.library_folder"),
                                                    initial_directory=str(self.root) if self.root else None)
        if not path:
            return
        self.settings.library_root = path
        await self.save_settings()
        self.set_root(Path(path))
        self.draw_settings()

    async def new_folder(self, e=None):
        """Create a subfolder of the open folder (of the main folder during a search) and open it."""
        if self.at_setlists():
            await self.new_sl_folder()
            return
        name = ft.TextField(label=tr("lib.folder_name"), autofocus=True, value="")
        where = self.target_folder()
        choice = await self.ask(tr("new_folder"), ft.Column(tight=True, controls=[
            name, ft.Text(tr("lib.new_in", folder=self.place_label(where)), size=12, color=ft.Colors.ON_SURFACE_VARIANT)]),
            [(tr("cancel"), None), (tr("lib.create"), "ok")])
        if choice != "ok":
            return
        path = library.new_folder_path(where, (name.value or "").strip())
        try:
            path.mkdir()
        except OSError as err:
            self.toast(tr("lib.folder_failed", err=err))
            return
        self.set_query("")
        self.cwd = path
        self.rescan()

    async def new_song(self, e):
        title = ft.TextField(label=tr("lib.new_title"), autofocus=True, value="")
        where = self.target_folder()
        choice = await self.ask(tr("new_song"), ft.Column(tight=True, controls=[
            title, ft.Text(tr("lib.new_in", folder=self.place_label(where)),
                           size=12, color=ft.Colors.ON_SURFACE_VARIANT)]), [(tr("cancel"), None), (tr("lib.create"), "ok")])
        if choice != "ok":
            return
        name = (title.value or "").strip() or tr("new_song")
        path = library.new_song_path(where, name)
        try:
            path.write_text(library.new_song_text(name), encoding="utf-8")
        except OSError as err:
            self.toast(tr("lib.create_failed", err=err))
            return
        self.open_song(path)

    # ================================================================ settings screen
    def build_settings(self):
        """Controls of the settings screen, built once (draw_settings fills in the current values):
        folders, sync (folder or Google Drive), display defaults, language."""
        self.set_appbar = ft.AppBar(
            leading=ic.button("arrow-left", tr("library"), lambda e: self.show_library()),
            title=ft.Text(tr("settings"), size=18, weight=ft.FontWeight.W_600))

        # every row says what it is and offers, as text buttons, only the actions possible right now
        # (draw_settings shows and hides them): no pair of icons to tell apart by their tooltips
        def action(label: str, tooltip: str, on_click) -> ft.TextButton:
            return ft.TextButton(label, tooltip=tooltip, on_click=on_click)

        def tile(name: str, title: str, *actions: ft.Control) -> ft.ListTile:
            return ft.ListTile(leading=ic.icon(name, 22), title=ft.Text(title),
                               trailing=ft.Row(tight=True, spacing=0, controls=list(actions)))

        self.root_choose = action(tr("choose"), tr("set.library_folder"), self.pick_root)
        self.root_reset = action(tr("set.reset_short"), tr("set.reset_examples"), self.reset_root)
        self.root_tile = tile("library", tr("set.library_folder"), self.root_choose, self.root_reset)
        self.sync_choose = action(tr("choose"), tr("sync.choose"), self.pick_sync_folder)
        self.sync_stop = action(tr("sync.stop_short"), tr("sync.stop"), self.stop_sync)
        self.sync_tile = tile("folder-sync", tr("sync.folder"),
                              self.sync_choose, self.sync_stop)
        self.gd_connect = action(tr("gd.connect_short"), tr("gd.connect"), self.connect_google)
        self.gd_disconnect = action(tr("gd.disconnect_short"), tr("gd.disconnect"), self.disconnect_google)
        self.gd_tile = tile("cloud", tr("gd.title"), self.gd_connect, self.gd_disconnect)
        self.gd_folder = ft.TextField(label=tr("gd.folder"), helper=tr("gd.folder_help"), dense=True,
                                      value=self.settings.sync_drive_folder,
                                      prefix_icon=ft.Container(ic.icon("folder", ic.SMALL + 2),
                                                               padding=ft.Padding.only(left=12, right=8)),
                                      on_submit=self.set_drive_folder, on_blur=self.set_drive_folder)
        self.sync_folder_help = ft.Container(ft.Text(tr("sync.folder_help"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                             padding=ft.Padding.only(left=16, right=16, bottom=4))
        self.sync_info = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.sync_now_btn = ft.OutlinedButton(tr("sync.now"), icon=ic.icon("refresh-cw", ic.SMALL + 2, ft.Colors.PRIMARY),
                                              on_click=self.sync_now)
        self.pdf_choose = action(tr("choose"), tr("set.pdf_folder"), self.pick_pdf_dir)
        self.pdf_clear = action(tr("set.pdf_clear"), tr("set.no_pdf_folder"), self.reset_pdf_dir)
        self.pdf_tile = tile("file-down", tr("set.pdf_folder"), self.pdf_choose, self.pdf_clear)
        self.set_theme = theme_selector(lambda v: self.set_default("theme", v))
        self.set_font = look_choice(font_options("realbook"), lambda v: self.set_default("font", v))
        self.set_width = bar_width_selector(lambda v: self.set_default("bar_width", v))
        self.set_notation = notation_selector(lambda v: self.set_default("notation", v))
        self.set_spacing = ft.SegmentedButton(
            selected=["normal"], show_selected_icon=False,
            segments=[ft.Segment(value=v, label=ft.Text(tr(f"opt.spacing.{v}")))
                      for v in ("compact", "normal", "wide", "extra")],
            on_change=lambda e: self.set_default("row_spacing", e.control.selected[0]))
        self.set_chords = ft.SegmentedButton(
            selected=["text"], show_selected_icon=False,
            segments=[ft.Segment(value="text", label=ft.Text(tr("opt.standard"))),
                      ft.Segment(value="jazz", label=ft.Text(tr("opt.jazz")))],
            on_change=lambda e: self.set_default("chord_symbols", e.control.selected[0]))
        self.set_names = ft.SegmentedButton(
            selected=["letters"], show_selected_icon=False,
            segments=[ft.Segment(value="letters", label=ft.Text(tr("opt.letters"))),
                      ft.Segment(value="italian", label=ft.Text(tr("opt.italian")))],
            on_change=lambda e: self.set_default("note_names", e.control.selected[0]))
        self.set_lang = ft.SegmentedButton(
            selected=[self.settings.language], show_selected_icon=False,
            segments=[ft.Segment(value=code, label=ft.Text(name)) for code, name in LANGUAGES.items()],
            on_change=lambda e: self.set_language(e.control.selected[0]))
        self.set_appearance_btn = ft.SegmentedButton(
            selected=[self.settings.appearance], show_selected_icon=False,
            segments=[ft.Segment(value=m, label=ft.Text(tr(f"set.appearance.{m}"))) for m in ("system", "light", "dark")],
            on_change=lambda e: self.set_appearance(e.control.selected[0]))
        self.set_examples = ft.Switch(value=True, on_change=lambda e: self.set_default("show_examples", e.control.value))
        self.set_colors = ft.Switch(value=False, on_change=lambda e: self.set_default(
            "label_colors", "by_type" if e.control.value else "theme"))

        self.set_turn = ft.SegmentedButton(
            selected=["scroll"], show_selected_icon=False,
            segments=[ft.Segment(value=v, label=ft.Text(tr(f"opt.turn.{v}"))) for v in ("scroll", "single")],
            on_change=lambda e: self.set_default("page_turn", e.control.selected[0]))
        self.set_fit = ft.SegmentedButton(
            selected=["page"], show_selected_icon=False,
            segments=[ft.Segment(value=v, label=ft.Text(tr(f"opt.fit.{v}"))) for v in ("page", "width")],
            on_change=lambda e: self.set_default("full_fit", e.control.selected[0]))
        self.midi_dd = ft.Dropdown(width=340, dense=True, on_select=self.set_midi_port)
        self.midi_info = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.midi_names = ft.Column(spacing=8)
        self.map_rows = ft.Column(spacing=0)
        self.plugin_rows = ft.Column(spacing=0)        # the link import plugins (draw_plugins, SPEC §9h)

        def option(title: str, subtitle: str, control: ft.Control) -> ft.Control:
            return ft.ListTile(title=ft.Text(title), subtitle=ft.Text(subtitle, color=ft.Colors.ON_SURFACE_VARIANT),
                               trailing=control)

        def heading(text: str) -> ft.Control:
            return ft.Container(ft.Text(text, weight=ft.FontWeight.W_600, color=ft.Colors.PRIMARY),
                                padding=ft.Padding.only(left=16, top=16, bottom=4))

        self.set_body = ft.Container(
            expand=True, bgcolor=ft.Colors.SURFACE,
            content=ft.ListView(expand=True, padding=ft.Padding.symmetric(horizontal=8, vertical=8), controls=[
                ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[ft.Container(
                    expand=True, max_width=760,
                    content=ft.Column(spacing=0, controls=[
                    heading(tr("set.general")),
                    option(tr("set.language"), tr("set.language_help"), self.set_lang),
                    option(tr("set.appearance"), tr("set.appearance_help"), self.set_appearance_btn),
                    ft.Divider(height=24),
                    heading(tr("set.folders")),
                    self.root_tile,
                    self.pdf_tile,
                    ft.ListTile(leading=ic.icon("archive", 22), title=ft.Text(tr("set.export_library")),
                                subtitle=ft.Text(tr("set.export_library_help"), color=ft.Colors.ON_SURFACE_VARIANT),
                                trailing=action(tr("set.export_short"), tr("set.export_library"),
                                                self.export_library_zip)),
                    ft.Divider(height=24),
                    heading(tr("sync.section")),
                    self.sync_folder_help,
                    self.sync_tile,
                    ft.Container(ft.Text(tr("gd.help"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                 padding=ft.Padding.only(left=16, right=16, top=8)),
                    self.gd_tile,
                    ft.Container(self.gd_folder, padding=ft.Padding.only(left=72, right=16, bottom=8)),
                    ft.Container(ft.Row(wrap=True, spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                        controls=[self.sync_now_btn, self.sync_info]),
                                 padding=ft.Padding.only(left=16, bottom=8)),
                    option(tr("set.show_examples"), tr("set.show_examples_help"), self.set_examples),
                    ft.Divider(height=24),
                    heading(tr("plg.section")),
                    ft.Container(ft.Text(tr("plg.help"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                 padding=ft.Padding.only(left=16, right=16, bottom=4)),
                    self.plugin_rows,
                    ft.Container(ft.TextButton(tr("plg.install"), icon=ic.icon("plus", ic.SMALL + 2, ft.Colors.PRIMARY),
                                               on_click=lambda e: self.run(self.install_plugin())),
                                 padding=ft.Padding.only(left=8, bottom=8)),
                    ft.Divider(height=24),
                    heading(tr("set.display")),
                    ft.Container(ft.Text(tr("set.display_help"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                 padding=ft.Padding.only(left=16, bottom=4)),
                    option(tr("set.theme"), tr("set.theme_help"), self.set_theme),
                    option(tr("set.font"), tr("set.font_help"), self.set_font.control),
                    option(tr("set.bar_width"), tr("set.bar_width_help"),
                           self.set_width),
                    option(tr("set.row_spacing"), tr("set.row_spacing_help"), self.set_spacing),
                    *[option(tr(f"set.{k}"), tr("set.size_help"), self.pref_stepper(k)) for k in SIZE_KEYS],
                    option(tr("set.notation"), tr("set.notation_help"), self.set_notation),
                    option(tr("set.chords"), tr("set.chords_help"),
                           self.set_chords),
                    option(tr("set.note_names"), tr("set.note_names_help"), self.set_names),
                    option(tr("set.colors"), tr("set.colors_help"), self.set_colors),
                    option(tr("set.page_turn"), tr("set.page_turn_help"), self.set_turn),
                    option(tr("set.full_fit"), tr("set.full_fit_help"), self.set_fit),
                    ft.Divider(height=24),
                    heading(tr("midi.section")),
                    ft.Container(ft.Text(tr("midi.help"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                                 padding=ft.Padding.only(left=16, right=16, bottom=4)),
                    ft.ListTile(leading=ic.icon("keyboard-music", 22), title=ft.Text(tr("midi.port")),
                                subtitle=ft.Column(tight=True, spacing=2, controls=[
                                    ft.Text(tr("midi.port_help"), color=ft.Colors.ON_SURFACE_VARIANT), self.midi_info])),
                    ft.Container(ft.Row(wrap=True, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                        controls=[self.midi_dd,
                                                  ic.button("refresh-cw", tr("midi.refresh"),
                                                            lambda e: self.draw_settings())]),
                                 padding=ft.Padding.only(left=72, right=16, bottom=8)),
                    ft.ListTile(leading=ic.icon("signpost", 22), title=ft.Text(tr("midi.names")),
                                subtitle=ft.Text(tr("midi.names_help"), color=ft.Colors.ON_SURFACE_VARIANT)),
                    ft.Container(ft.Column(spacing=8, controls=[
                        self.midi_names,
                        ft.TextButton(tr("midi.add_name"), icon=ic.icon("plus", ic.SMALL + 2, ft.Colors.PRIMARY),
                                      on_click=self.add_midi_name)]),
                                 padding=ft.Padding.only(left=72, right=16, bottom=12)),
                    ft.ListTile(leading=ic.icon("book-open", 22), title=ft.Text(tr("turn.section")),
                                subtitle=ft.Column(tight=True, spacing=2, controls=[
                                    ft.Text(tr("turn.section_help"), color=ft.Colors.ON_SURFACE_VARIANT), self.turn_info])),
                    ft.Container(ft.Column(spacing=6, controls=[self.turn_dd, self.turn_rows]),
                                 padding=ft.Padding.only(left=72, right=16, bottom=12)),
                    ft.ListTile(leading=ic.icon("sliders-horizontal", 22), title=ft.Text(tr("map.section")),
                                subtitle=ft.Text(tr("map.section_help"), color=ft.Colors.ON_SURFACE_VARIANT)),
                    ft.Container(ft.Column(spacing=4, controls=[
                        self.map_rows,
                        ft.TextButton(tr("map.new"), icon=ic.icon("plus", ic.SMALL + 2, ft.Colors.PRIMARY),
                                      on_click=lambda e: self.run(self.edit_mapping(None)))]),
                                 padding=ft.Padding.only(left=72, right=16, bottom=12 + ACTION_H + 16)),
                    ]))])]))

    def show_settings(self, e=None):
        self.screen = "settings"
        self.report_btn.visible = self.report_on
        self.page.appbar = self.set_appbar
        self.page.floating_action_button = None
        self.page.controls = [ft.SafeArea(expand=True, content=self.set_body)]
        self.draw_settings()

    def draw_settings(self):
        """Fill the settings screen with the current values (folders, sync state, Drive account)."""
        if self.screen != "settings":
            return
        st = self.settings
        default = default_library(self.home)
        syncing = self.syncer() is not None
        if env("LIBRARY"):
            root = tr("set.from_env", path=self.root)
        elif syncing:
            root = tr("sync.local_copy", path=self.root)
        elif self.store:
            root = tr("set.in_app_ios", folder=self.root.name) if self.page.platform == ft.PagePlatform.IOS \
                else tr("set.in_app")
        elif self.root == default:
            root = tr("set.examples", path=default)
        else:
            root = str(self.root)
        self.root_tile.subtitle = ft.Text(root, color=ft.Colors.ON_SURFACE_VARIANT)
        # a synced library lives in its local copy: its folder is not chosen here
        self.root_choose.visible = not syncing
        self.root_reset.visible = not syncing and self.root != default and not env("LIBRARY")
        # store mode: no folders kept in the settings (the library is the app's, PDFs go through the
        # system dialog every time) and no folder sync (Google Drive only)
        self.root_tile.trailing.visible = not self.store
        self.pdf_tile.visible = self.sync_tile.visible = self.sync_folder_help.visible = not self.store
        self.sync_tile.subtitle = ft.Text(st.sync_folder if st.sync_mode == "folder" and st.sync_folder
                                          else tr("sync.folder_none"), color=ft.Colors.ON_SURFACE_VARIANT)
        self.sync_stop.visible = st.sync_mode == "folder"
        auth = self.google_auth()
        signed_in = bool(auth and auth.signed_in)
        if not self.google_client():
            gd_sub = tr("gd.no_client")
        elif st.sync_mode == "gdrive" and st.sync_account and signed_in:
            gd_sub = tr("gd.connected", account=st.sync_account)
        else:
            gd_sub = tr("gd.not_connected")
        self.gd_tile.subtitle = ft.Text(gd_sub, color=ft.Colors.ON_SURFACE_VARIANT)
        self.gd_connect.visible = bool(self.google_client()) and not signed_in
        # (gd_folder.value is not refreshed here: a background sync would overwrite what is being typed)
        self.gd_disconnect.visible = signed_in
        self.sync_now_btn.visible = self.sync_info.visible = syncing
        self.sync_now_btn.disabled = self._syncing
        self.sync_info.value = self.sync_status_text() if syncing else ""
        self.pdf_tile.subtitle = ft.Text(st.pdf_dir or tr("set.pdf_ask"),
                                         color=ft.Colors.ON_SURFACE_VARIANT)
        self.pdf_clear.visible = bool(st.pdf_dir)
        self.set_theme.selected = [st.theme]
        self.set_font.segments = look_choice(font_options(st.theme), None).segments
        self.set_font.selected = [fonts.font_choice(st.theme, st.font)]
        self.set_width.selected = [st.bar_width]
        self.set_spacing.selected = [st.row_spacing]
        for k, t in getattr(self, "pref_texts", {}).items():
            t.value = f"{getattr(st, k)}%"
        self.set_notation.selected = [st.notation]
        self.set_chords.selected = [st.chord_symbols]
        self.set_names.selected = [st.note_names]
        self.set_turn.selected = [st.page_turn]
        self.set_fit.selected = [st.full_fit]
        self.set_examples.value = st.show_examples
        self.set_colors.value = st.label_colors == "by_type"
        self.set_lang.selected = [st.language]
        self.draw_midi_ports()
        self.page.update()

    MIDI_NONE = "\u2205"                     # Dropdown keys cannot be empty

    def draw_midi_ports(self):
        """The MIDI outputs connected now, plus the chosen one if it is not (shown as such)."""
        port = self.settings.midi_port
        ports = midi_out.ports()
        options = [ft.DropdownOption(key=self.MIDI_NONE, text=tr("midi.none"))]
        options += [ft.DropdownOption(key=p, text=p) for p in ports]
        if port and port not in ports:
            options.append(ft.DropdownOption(key=port, text=tr("midi.missing", port=port)))
        self.midi_dd.options = options
        self.midi_dd.value = port or self.MIDI_NONE
        supported = midi_out.supported()
        self.midi_dd.disabled = not supported
        self.midi_info.value = (tr("midi.unsupported") if not supported
                                else "" if ports else tr("midi.no_ports"))
        self.midi_info.visible = bool(self.midi_info.value)
        self.draw_midi_names(ports, supported)
        self.draw_midi_turn()
        self.draw_plugins()
        self.map_rows.controls = [
            ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Text(name, weight=ft.FontWeight.W_500, width=180, no_wrap=True,
                        overflow=ft.TextOverflow.ELLIPSIS, tooltip=name),
                ft.Text(tr("map.count", n=len(m)), size=12, color=ft.Colors.ON_SURFACE_VARIANT, width=90),
                ft.TextButton(tr("map.edit"), tooltip=tr("map.edit_tip", name=name),
                              on_click=lambda e, n=name: self.run(self.edit_mapping(n))),
                ic.button("trash-2", tr("map.delete_tip", name=name),
                          lambda e, n=name: self.run(self.delete_mapping(n)))])
            for name, m in self.settings.midi_mappings.items()]

    # ---- link import plugins (SPEC §9h)
    def draw_plugins(self):
        """One row per installed plugin: its name, version and author, which links it takes, a switch, a remove
        button; a line when there is none."""
        found = plugins.installed(self.plugins_dir())
        rows = []
        for p in found:
            about = " · ".join(x for x in (f"v{p.version}", p.author, ", ".join(p.match)) if x)
            rows.append(ft.ListTile(
                leading=ic.icon("file-input", 22), title=ft.Text(p.name),
                subtitle=ft.Text(about, size=12, color=ft.Colors.ON_SURFACE_VARIANT, max_lines=2,
                                 overflow=ft.TextOverflow.ELLIPSIS, tooltip=p.description or None),
                trailing=ft.Row(tight=True, spacing=4, controls=[
                    ft.Switch(value=p.enabled, tooltip=tr("plg.switch_tip"),
                              on_change=lambda e, i=p.id: self.switch_plugin(i, e.control.value)),
                    ic.button("trash-2", tr("plg.remove_tip", name=p.name),
                              lambda e, q=p: self.run(self.remove_plugin(q)))])))
        if not rows:
            rows.append(ft.Container(ft.Text(tr("plg.none"), size=13, italic=True,
                                             color=ft.Colors.ON_SURFACE_VARIANT),
                                     padding=ft.Padding.only(left=16, top=4, bottom=4)))
        self.plugin_rows.controls = rows

    async def install_plugin(self):
        """A plugin chosen from the disk (.zip or plugin.json), checked and installed; one of the same id is updated."""
        folder = self.plugins_dir()
        if folder is None:
            self.toast(tr("plg.no_folder"))
            return
        files = await self.picker.pick_files(dialog_title=tr("plg.install"), with_data=True,
                                             allowed_extensions=["zip", "json"])
        if not files:
            return
        f = files[0]
        src = Path(f.path) if f.path and Path(f.path).exists() else None
        try:
            data = src.read_bytes() if src else (f.bytes or b"")
            plugin, old = plugins.install(folder, data)
        except (plugins.PluginError, OSError) as err:
            self.toast(tr("plg.install_failed", err=err))
            return
        devlog.log("plugin installed", id=plugin.id, version=plugin.version)
        self.toast(tr("plg.updated", name=plugin.name, old=old.version, new=plugin.version) if old
                   else tr("plg.installed", name=plugin.name))
        self.draw_settings()
        self.page.update()

    def switch_plugin(self, pid: str, on: bool):
        if self.plugins_dir() is not None:
            plugins.set_enabled(self.plugins_dir(), pid, on)

    async def remove_plugin(self, plugin: plugins.Plugin):
        choice = await self.ask(tr("plg.remove_title"), ft.Text(tr("plg.remove_text", name=plugin.name)),
                                [(tr("cancel"), None), (tr("plg.remove"), "remove")])
        if choice != "remove" or self.plugins_dir() is None:
            return
        try:
            plugins.remove(self.plugins_dir(), plugin.id)
        except OSError as err:
            self.toast(tr("plg.install_failed", err=err))
            return
        self.draw_settings()
        self.page.update()

    def draw_midi_names(self, ports: list[str], supported: bool):
        """One row per name given to a port: the name (renamed on Enter or leaving the field), the real port
        of this device, and a button to remove it."""
        rows = []
        for name, port in self.settings.midi_aliases.items():
            options = [ft.DropdownOption(key=self.MIDI_NONE, text=tr("midi.no_port"))]
            options += [ft.DropdownOption(key=p, text=p) for p in ports]
            if port and port not in ports:
                options.append(ft.DropdownOption(key=port, text=tr("midi.missing", port=port)))
            rows.append(ft.Row(wrap=True, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.TextField(value=name, label=tr("midi.name"), dense=True, width=180,
                             on_submit=lambda e, n=name: self.rename_midi_name(n, e.control.value),
                             on_blur=lambda e, n=name: self.rename_midi_name(n, e.control.value)),
                ft.Dropdown(label=tr("midi.real_port"), dense=True, width=300, disabled=not supported,
                            options=options, value=port or self.MIDI_NONE,
                            on_select=lambda e, n=name: self.set_midi_name_port(n, e.control.value)),
                ic.button("trash-2", tr("midi.remove_name"), lambda e, n=name: self.remove_midi_name(n))]))
        self.midi_names.controls = rows

    def store_midi_names(self, names: dict):
        self.settings.midi_aliases = names
        self.run(self.save_settings())
        self.draw_settings()

    def add_midi_name(self, e=None):
        names = dict(self.settings.midi_aliases)
        n = len(names) + 1
        while tr("midi.new_name", n=n) in names:
            n += 1
        ports = midi_out.ports()
        names[tr("midi.new_name", n=n)] = ports[0] if ports else ""
        self.store_midi_names(names)

    def rename_midi_name(self, old: str, new: str):
        new = (new or "").strip()
        names = self.settings.midi_aliases
        if not new or new == old or any(k.casefold() == new.casefold() for k in names if k != old):
            if new != old:
                self.draw_settings()          # empty or taken: back to the old name
            return
        self.store_midi_names({new if k == old else k: p for k, p in names.items()})

    def set_midi_name_port(self, name: str, port: str | None):
        names = dict(self.settings.midi_aliases)
        names[name] = "" if port in (None, self.MIDI_NONE) else port
        self.store_midi_names(names)

    def remove_midi_name(self, name: str):
        self.store_midi_names({k: p for k, p in self.settings.midi_aliases.items() if k != name})

    def set_midi_input(self, name: str | None):
        """The MIDI keyboard chosen in the note editor's window: remembered for the next time."""
        self.settings.midi_input = name
        self.run(self.save_settings())

    async def edit_mapping(self, name: str | None):
        """Make (name None) or change a MIDI mapping of the note editor in its window (midi_mapping.py)."""
        maps = self.settings.midi_mappings
        if name is None:
            n = len(maps) + 1
            while tr("map.new_name", n=n) in maps:
                n += 1
            start, mapping = tr("map.new_name", n=n), {}
        else:
            start, mapping = name, maps.get(name, {})
        self.close_turn_input()                   # the window listens to a device of its own
        try:
            result = await MappingDialog(self.page, start, mapping, list(maps), self.settings.midi_input).run()
        finally:
            self.open_turn_input()
        if result is None:
            return
        new, mapping = result
        if name is None:
            maps = {**maps, new: mapping}
        else:
            maps = {(new if k == name else k): (mapping if k == name else m) for k, m in maps.items()}
            if self.settings.midi_mapping == name:
                self.settings.midi_mapping = new
        self.settings.midi_mappings = maps
        await self.save_settings()
        self.draw_settings()

    async def delete_mapping(self, name: str):
        ok = await self.ask(tr("map.delete_ask", name=name), ft.Text(""),
                            [(tr("cancel"), None), (tr("map.delete"), "delete")], danger=True)
        if ok != "delete":
            return
        self.settings.midi_mappings = {k: m for k, m in self.settings.midi_mappings.items() if k != name}
        if self.settings.midi_mapping == name:
            self.settings.midi_mapping = None
        await self.save_settings()
        self.draw_settings()

    def set_midi_mapping(self, name: str | None):
        """The MIDI mapping chosen in the note editor's window: remembered for the next time."""
        self.settings.midi_mapping = name
        self.run(self.save_settings())

    def set_midi_port(self, e):
        v = e.control.value
        self.settings.midi_port = None if v in (None, self.MIDI_NONE) else v
        self.run(self.save_settings())
        self.draw_settings()

    def pref_stepper(self, key: str) -> ft.Control:
        """− 100 % + of a size in the preferences: for every song that does not set its own."""
        t = ft.Text(f"{getattr(self.settings, key)}%", width=46, text_align=ft.TextAlign.CENTER, weight=ft.FontWeight.W_600)
        self.pref_texts = getattr(self, "pref_texts", {})
        self.pref_texts[key] = t

        def step(d: int):
            v = max(SIZE_RANGE[0], min(SIZE_RANGE[1], getattr(self.settings, key) + d))
            t.value = f"{v}%"
            self.set_default(key, v)
        return ft.Row(spacing=0, tight=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ic.button("minus", tr("ed.size_smaller"), lambda e: step(-10), size=16), t,
            ic.button("plus", tr("ed.size_bigger"), lambda e: step(10), size=16)])

    def set_default(self, key: str, value: str):
        setattr(self.settings, key, value)
        self.run(self.save_settings())
        self.draw_settings()

    async def reset_root(self, e=None):
        self.settings.library_root = None
        await self.save_settings()
        self.set_root(self.library_root())
        self.draw_settings()

    async def pick_pdf_dir(self, e=None):
        path = await self.picker.get_directory_path(dialog_title=tr("set.pdf_folder"),
                                                    initial_directory=self.settings.pdf_dir)
        if path:
            self.settings.pdf_dir = path
            await self.save_settings()
            self.draw_settings()

    async def reset_pdf_dir(self, e=None):
        self.settings.pdf_dir = None
        await self.save_settings()
        self.draw_settings()

    # ================================================================ editor screen
    def build_editor(self):
        """Controls of the editor screen, built once: app bar, preview toolbar, the source editor
        (tabs, MusicXML bar, coloured text under a transparent field, completion popup, warnings,
        status) and the preview pages."""
        self.title = ft.Text("", size=18, weight=ft.FontWeight.W_600, no_wrap=True,
                             overflow=ft.TextOverflow.ELLIPSIS)
        # unsaved changes: a pen on a page, in the green of the Save button (there is something to save)
        self.title_mark = ic.icon("square-pen", 18, SAVE_COLOR, tooltip=tr("ed.unsaved_mark"))
        self.title_row = ft.Row(tight=True, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                controls=[self.title_mark, ft.Container(self.title, expand=True)])
        # view ⇄ edit: the pencil opens the editor, the open book goes back to the sheet alone
        self.toggle_btn = ic.button("pencil", tr("ed.show_editor"), self.toggle_editor)
        self.fullscreen_btn = ic.button("maximize", tr("ed.fullscreen"), lambda e: self.set_fullscreen(True))
        self.save_btn = ic.button("save", tr("ed.save"), self.save)
        self.undo_btn = ic.button("undo-2", tr("ed.undo"), lambda e: self.run(self.undo_redo("undo")))
        self.redo_btn = ic.button("redo-2", tr("ed.redo"), lambda e: self.run(self.undo_redo("redo")))
        mobile = self.page.platform in (ft.PagePlatform.IOS, ft.PagePlatform.ANDROID)

        def item(name: str, key: str, on_click, color: str | None = ic.COLOR) -> ft.PopupMenuItem:
            text = ft.Text(tr(key), color=color if color != ic.COLOR else None)
            return ft.PopupMenuItem(content=text, icon=ic.icon(name, ic.SMALL + 2, color), on_click=on_click)

        # rarely used and dangerous actions stay in the ⋮ menu, away from Save: Delete is last, in red
        self.delete_item = item("trash-2", "ed.delete", self.delete_song, ft.Colors.ERROR)
        self.delete_sep = ft.PopupMenuItem()
        self.file_items = [item(icon, key, lambda e, a=action: self.run(a(self.path, self.song_title or self.name)))
                           for icon, key, action in (("list-music", "sl.add_to", self.add_to_setlist),
                                                     ("pencil-line", "lib.rename", self.rename_song),
                                                     ("folder-input", "lib.move", self.move_song))]
        self.ed_appbar = ft.AppBar(
            leading=ic.button("arrow-left", tr("library"), self.back),
            title=self.title_row,
            actions=[
                self.undo_btn,
                self.redo_btn,
                self.toggle_btn,
                self.fullscreen_btn,
                self.save_btn,
                # export and share: the PDF everywhere; the share sheet (Mail, Files, AirDrop…) on iPad/iPhone and
                # Android, where files leave the app this way; the song with its MusicXML as .zip everywhere
                # (shared on mobile, saved on desktop)
                ft.PopupMenuButton(
                    icon=ic.icon("share" if self.page.platform == ft.PagePlatform.IOS else "share-2"),
                    tooltip=tr("ed.share_menu"), menu_position=ft.PopupMenuPosition.UNDER,
                    items=[item("file-down", "ed.export_pdf", self.export_pdf),
                           item("file-music", "ed.export_musicxml", self.export_musicxml),
                           item("file-text", "ed.export_chs", self.export_chs),
                           *([item("share-2", "ed.share_pdf", self.share_pdf)] if mobile else []),
                           item("archive", "ed.export_zip", self.export_song_zip)]),
                ft.PopupMenuButton(
                    icon=ic.icon("ellipsis-vertical"), tooltip=tr("ed.more"), menu_position=ft.PopupMenuPosition.UNDER,
                    items=[item("save-plus", "ed.save_as", self.save_as_clicked), *self.file_items, self.delete_sep, self.delete_item]),
                ft.Container(width=4),
            ])
        self.build_look_panel()
        self.build_marker()
        self.tr_label = ft.Text("0", width=34, text_align=ft.TextAlign.CENTER, weight=ft.FontWeight.W_600)

        # source editor: the TextField's own text is transparent, the coloured Text below shows it;
        # both grow with the text and scroll together in the outer column
        self.highlight = ft.Text(spans=[], style=code_style())
        self.editor = ft.TextField(
            multiline=True, min_lines=1, max_lines=None, text_style=code_style(ft.Colors.TRANSPARENT),
            strut_style=ft.StrutStyle(font_family=CODE_FONT, size=code_size, height=CODE_LINE,
                                      force_strut_height=True),
            border=ft.InputBorder.NONE, content_padding=ft.Padding.all(CODE_PAD), left=0, right=0, top=0,
            cursor_color="#FFCC00", cursor_width=CURSOR_W, selection_color=ft.Colors.with_opacity(0.35, "#5C8DFF"),
            autocorrect=False, enable_suggestions=False,
            # iPad/iOS keyboards would turn " into “ ” and -- into —, breaking annotations and lyrics
            smart_dashes_type=False, smart_quotes_type=False, capitalization=ft.TextCapitalization.NONE,
            keyboard_type=ft.KeyboardType.MULTILINE,
            on_change=self.on_edit, on_selection_change=self.on_caret,
            on_focus=lambda e: self.set_focus(True), on_blur=lambda e: self.set_focus(False))
        self.ac_list = ft.Column(spacing=0, tight=True, scroll=ft.ScrollMode.AUTO)
        self.ac_popup = ft.Container(
            visible=False, width=POPUP_W, left=0, top=0, bgcolor="#2B2F38", border_radius=6,
            border=ft.Border.all(1, "#454B57"), padding=ft.Padding.symmetric(vertical=4),
            shadow=ft.BoxShadow(blur_radius=12, color=ft.Colors.with_opacity(0.5, ft.Colors.BLACK)),
            content=self.ac_list)
        # the code's stack is as tall as its lines: under the last one the popup would be cut off (and not clickable),
        # so while it is open this spacer makes the stack reach its bottom
        self.ac_room = ft.Container(height=0)
        # line numbers: one per source line, on its first visual row (a long line wraps), the caret's brighter
        self.numbers = ft.Text(spans=[], style=code_style(NUMBER_COLOR), text_align=ft.TextAlign.RIGHT)
        self.gutter = ft.Container(self.numbers, width=GUTTER_MIN, bgcolor=GUTTER_BG, alignment=ft.Alignment.TOP_RIGHT,
                                   padding=ft.Padding.only(right=8, top=CODE_PAD - HIGHLIGHT_SHIFT, bottom=CODE_PAD))
        self._numbers_key = None
        code = ft.Stack(expand=True, controls=[
            # the field keeps cursor width + 1 px free at the right edge: wrap the copy at the same width
            ft.Container(self.highlight, alignment=ft.Alignment.TOP_LEFT,
                         padding=ft.Padding.only(left=CODE_PAD, top=CODE_PAD - HIGHLIGHT_SHIFT, bottom=CODE_PAD,
                                                 right=CODE_PAD + CURSOR_W + 1)),
            self.editor,
            self.ac_room,
            self.ac_popup,
        ])
        self.code_view = ft.Column(
            expand=True, spacing=0, scroll=ft.ScrollMode.AUTO, on_scroll=self.on_code_scroll,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH,
            controls=[ft.Row([self.gutter, code], spacing=0, vertical_alignment=ft.CrossAxisAlignment.START),
                      # room below the last line (and for the popup): a tap there puts the caret at the end
                      ft.Container(height=POPUP_ROWS * POPUP_ROW_H + 40, on_click=self.focus_end)])
        self.status = ft.Text("", size=12, color="#8A93A6")
        self.upgrade_btn = ft.TextButton(tr("ed.upgrade", v=formats.label(formats.CURRENT)), visible=False,
                                         icon=ic.icon("circle-arrow-up", ic.SMALL + 2, "#78A6FF"),
                                         on_click=self.upgrade_format,
                                         style=ft.ButtonStyle(color="#78A6FF"))
        self.warn_list = ft.ListView(spacing=0, height=0)
        self.tabs = ft.Row(spacing=0, scroll=ft.ScrollMode.AUTO)
        self.tab_banner = ft.Container(visible=False, bgcolor="#2A2D35",
                                       padding=ft.Padding.symmetric(horizontal=12, vertical=8))
        # MusicXML tabs are read only: a bar says so and offers the conversion into notes of the song
        self.xml_bar = ft.Container(
            visible=False, bgcolor="#262A31", padding=ft.Padding.symmetric(horizontal=12, vertical=4),
            width=float("inf"),                     # the bar spans the whole editor
            content=ft.Row(spacing=12, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Row(tight=True, spacing=6, controls=[
                    ic.icon("eye", ic.SMALL, "#8A93A6"),
                    ft.Text(tr("xml.read_only"), size=12, color="#8A93A6")]),
                ft.FilledTonalButton(tr("xml.convert"), icon=ic.icon("wand-sparkles", ic.SMALL + 2,
                                                                     ft.Colors.ON_SECONDARY_CONTAINER),
                                     tooltip=tr("xml.convert_tip"),
                                     on_click=lambda e: self.run(self.convert_xml())),
            ]))
        # guided editor: one "Insert" menu with the blocks grouped (blocks.GROUPS); each opens a dialog that
        # writes it at the caret. Blocks that cannot go where the caret is are greyed, with the reason
        self.insert_menu = ft.PopupMenuButton(
            tooltip=tr("wiz.menu_tip"), menu_position=ft.PopupMenuPosition.UNDER,
            content=ft.Container(
                padding=ft.Padding.only(left=10, right=8, top=6, bottom=6), border_radius=6, bgcolor="#2F3340",
                content=ft.Row(tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ic.icon("plus", ic.SMALL, "#D8DEE9"),
                    ft.Text(tr("wiz.menu"), size=13, color="#D8DEE9", weight=ft.FontWeight.W_500),
                    ic.icon("chevron-down", 14, "#AEB6C6")])))
        self._insert_state: tuple | None = None
        # visual note editor (note_editor.py): shown while the caret is inside a {start_of_notes} block
        self.notes_btn = ft.Container(
            visible=False, tooltip=tr("ned.button_tip"), ink=True, on_click=lambda e: self.run(self.edit_notes()),
            padding=ft.Padding.only(left=10, right=10, top=6, bottom=6), border_radius=6, bgcolor="#2F3340",
            content=ft.Row(tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("music", ic.SMALL, "#D8DEE9"),
                ft.Text(tr("ned.button"), size=13, color="#D8DEE9", weight=ft.FontWeight.W_500)]))
        self.note_dialog: NoteDialog | None = None
        # visual editor of a section (visual_editor.py: its chords and notes): shown while the caret is in a section
        self.chords_btn = ft.Container(
            visible=False, tooltip=tr("ved.button_tip"), ink=True, on_click=lambda e: self.run(self.edit_visual()),
            padding=ft.Padding.only(left=10, right=10, top=6, bottom=6), border_radius=6, bgcolor="#2F3340",
            content=ft.Row(tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("list-music", ic.SMALL, "#D8DEE9"),
                ft.Text(tr("ved.button"), size=13, color="#D8DEE9", weight=ft.FontWeight.W_500)]))
        self.chord_dialog: VisualDialog | None = None   # the visual editor of a section: chords and notes
        # the key found from the chords (keyfind.check), at the right of the bar: what was found, and where it
        # disagrees with the {key} written (a tap goes to that line). Worked out when the editor shows, and after edits
        self.key_info = ft.Row(tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER, visible=False)
        # the source's text size: − A + (kept in the settings, set_code_size)
        self.code_size_text = ft.Text(str(code_size), size=12, color="#AEB6C6", width=20, text_align=ft.TextAlign.CENTER)
        code_size_box = ft.Row(tight=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ic.button("minus", tr("ed.code_smaller"), lambda e: self.set_code_size(code_size - 1), "#AEB6C6", size=16),
            ft.Container(ic.icon("type", 16, "#AEB6C6"), tooltip=tr("ed.code_size")),
            self.code_size_text,
            ic.button("plus", tr("ed.code_bigger"), lambda e: self.set_code_size(code_size + 1), "#AEB6C6", size=16)])
        self._key_text: str | None = None
        self.wiz_bar = ft.Container(
            bgcolor="#23252C", padding=ft.Padding.symmetric(horizontal=8, vertical=5),
            border=ft.Border.only(bottom=ft.BorderSide(1, "#3A3F4B")),
            # the buttons and the key scroll on a narrow editor; the text size stays at the right end, apart
            content=ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Row(expand=True, spacing=8, scroll=ft.ScrollMode.AUTO, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                       controls=[self.insert_menu, self.chords_btn, self.notes_btn, self.key_info]),
                ft.Container(width=1, height=22, bgcolor="#3A3F4B"), code_size_box]))
        self.editor_panel = ft.Container(
            expand=1, bgcolor=EDITOR_BG,
            content=ft.Column(expand=True, spacing=0, controls=[
                ft.Container(self.tabs, bgcolor=TAB_BG), self.wiz_bar, self.tab_banner, self.xml_bar,
                self.code_view, ft.Divider(height=1, color="#3A3F4B"), self.warn_list,
                ft.Container(ft.Row([ft.Container(self.status, expand=True), self.upgrade_btn],
                                    vertical_alignment=ft.CrossAxisAlignment.CENTER),
                             padding=ft.Padding.symmetric(horizontal=12, vertical=4))]))
        self.pages = ft.ListView(expand=True, spacing=PAGE_GAP, padding=ft.Padding.all(16),
                                 on_scroll=self.on_preview_scroll)
        self.build_full_view()
        self.build_midi_turn()
        self.preview_view = (0.0, 0.0)        # visible part of the preview: scroll offset and height
        self.error_box = ft.Container(visible=False, bgcolor=pal.RED_BG,
                                      padding=ft.Padding.symmetric(horizontal=12, vertical=6))
        # always visible: transposition and the button that opens the display options (closed at first:
        # they would take two or three rows on an iPad)
        self.look_chevron = ic.icon("chevron-down", ic.SMALL, ft.Colors.PRIMARY)
        self.look_btn = ft.TextButton(
            tooltip=tr("ed.look_tip"), on_click=self.toggle_look,
            content=ft.Row(tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                           controls=[ic.icon("sliders-horizontal", ic.SMALL + 2, ft.Colors.PRIMARY),
                                     ft.Text(tr("ed.look")), self.look_chevron]))
        # the song's {start_of_midi} messages go out when it opens; this sends them again (SPEC §8.2b)
        self.midi_btn = ft.TextButton(
            tooltip=tr("midi.resend"), on_click=lambda e: self.run(self.send_midi()),
            content=ft.Row(tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                           controls=[ic.icon("keyboard-music", ic.SMALL + 2, ft.Colors.PRIMARY),
                                     ft.Text(tr("midi.section"))]))
        self.midi_btn.visible = False
        self.song_midi = []
        # {link: …}: the song's references (a recording, a video), opened in the system's browser (SPEC §2.2)
        self.links_row = ft.Row(spacing=4, tight=True, wrap=True, vertical_alignment=ft.CrossAxisAlignment.CENTER)
        self.song_links, self.draft_import = [], None
        bar = ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ft.Text(tr("ed.transpose"), color=ft.Colors.ON_SURFACE_VARIANT),
            ic.button("minus", tr("ed.semitone_down"), lambda e: self.set_transpose(-1)),
            self.tr_label,
            ic.button("plus", tr("ed.semitone_up"), lambda e: self.set_transpose(+1)),
            ft.Container(expand=True),
            self.links_row,
            self.midi_btn,
            self.mark_btn,
            self.look_btn])
        self.toolbar_box = ft.Container(ft.Column(spacing=0, controls=[bar, self.mark_box, self.look_panel]),
                                        padding=ft.Padding.only(left=12, right=12, top=4))
        # an example: read only, said where one looks, with the way to keep it
        self.example_bar = ft.Container(
            visible=False, bgcolor=EXAMPLES_BG, padding=ft.Padding.symmetric(horizontal=14, vertical=8),
            border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.with_opacity(0.35, EXAMPLES_COLOR))),
            content=ft.Row(spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("book-open", 22, EXAMPLES_COLOR),
                ft.Column(expand=True, spacing=1, controls=[
                    ft.Text(tr("ed.example_title"), size=14, weight=ft.FontWeight.W_700, color=EXAMPLES_COLOR),
                    ft.Text(tr("ed.example_text"), size=13)]),
                ft.FilledButton(tr("ed.example_save"), icon=ic.icon("save-plus", ic.SMALL + 2, ft.Colors.WHITE), on_click=self.save,
                                style=ft.ButtonStyle(bgcolor=EXAMPLES_COLOR, color=ft.Colors.WHITE))]))
        self.preview_panel = ft.Column(expand=1, spacing=6, controls=[self.example_bar, self.toolbar_box, self.error_box, self.pages])
        self.divider = ft.VerticalDivider(width=1)
        self.ed_body = ft.Row(expand=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.STRETCH,
                              controls=[self.editor_panel, self.divider, self.preview_panel])
        # full screen: only the pages, plus an always visible way out (also Esc)
        # semi-transparent over the music, as the report button; the mouse over it makes it whole
        # placed inside the system bars and cut-outs (place_overlays); on a narrow screen the bar wraps, right-aligned
        self.exit_fullscreen_btn = ft.Container(
            right=16, top=12, opacity=FULL_BAR_OPACITY, animate_opacity=150,
            on_hover=lambda e: self.hover_full_bar(e.data in (True, "true")),
            content=ft.Row(wrap=True, spacing=10, run_spacing=8, alignment=ft.MainAxisAlignment.END, controls=[self.turn_bar, self.view_bar, self.zoom_bar,
                # the way out: its icon alone, round as the zoom's pill (the tooltip names it)
                ft.Container(bgcolor=ft.Colors.with_opacity(0.85, ft.Colors.OUTLINE_VARIANT), border_radius=20, width=40,
                             height=40, alignment=ft.Alignment.CENTER, content=ic.button(
                                 "minimize", tr("ed.exit_fullscreen_tip"), lambda e: self.set_fullscreen(False), size=18))]))

    def open_song(self, path: Path, edit: bool = False, transpose: int = 0):
        """Open a song in view mode (the sheet alone, Notes and Appearance shut: every song, new ones too, SPEC §8.2);
        `edit` opens the editor too (only for scripted captures); `transpose`: from a setlist, the evening's semitones."""
        devlog.log("song", path=str(path), transpose=transpose)
        self.sl_entry = None                     # set again by the setlist's open_entry, after this
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as err:
            self.toast(tr("ed.open_failed", name=path.name, err=err))
            return
        self.run(self.open_text(text, path.stem, path.parent, path, edit=edit, transpose=transpose))

    async def open_text(self, text: str, name: str, base_dir: Path | None, path: Path | None,
                        notes: list[str] | None = None, saved: bool = True, edit: bool = False, transpose: int = 0):
        if not await self.confirm_discard():
            return
        if self.pen_edit:                                   # a note or strokes of the song open before: kept there
            await self.finish_note()
        if self.ink_pending:
            await self.commit_ink()
        self.name, self.base_dir, self.path = name, base_dir, path
        self.docs = [Doc("chs", path.name if path else name, path, text, text if saved else "")]
        self.doc_index = 0
        self.load_musicxml_docs()
        self.notes = list(notes or [])
        self.transpose, self.current_page, self.dl, self.error, self.song_title = transpose, 0, None, None, None
        self.opts = self.settings.layout_options()          # every song starts from the defaults
        self.trial, self.song_look = {}, {}                 # and without the trial of the song open before
        self._key_text, self.key_info.visible = None, False  # nor its key (worked out again for this one)
        # every song opens closed (SPEC §8.2): the sheet alone, no editor, Notes and Appearance shut; opened by hand
        self.show_editor = edit
        self.marking = self.mark_box.visible = False
        self.show_marker_chevron()
        self.look_panel.visible = False
        self.look_chevron.src = f"{ic.FOLDER}/chevron-down.svg"
        self.fullscreen = False
        self.preview_view = (0.0, self.preview_view[1])     # nor how far down that one was
        self.pages.controls, self.viewer.content = [], ft.Container()       # not the sheet of the song open before
        self.sync_option_controls()
        self.show_doc()
        self.show_editor_screen()
        self.song_midi = []
        await self.render()
        if self.song_midi and (self.settings.midi_port or self.settings.midi_aliases):
            await self.send_midi(auto=True)

    def show_editor_screen(self):
        self.screen = "editor"
        self.report_btn.visible = self.report_on
        self.page.appbar = self.ed_appbar
        self.page.floating_action_button = None
        self.page.controls = [ft.SafeArea(expand=True, content=self.ed_body)]
        self.update_chrome()
        self.page.update()

    def dirty(self) -> bool:
        return self.screen == "editor" and any(d.dirty for d in self.docs)

    # ---- tabs: the song and the MusicXML files it references
    def load_musicxml_docs(self) -> list[str]:
        """Add a tab for every MusicXML file the song references and has no tab yet (in order of
        reference); tabs of files no longer referenced go away unless they have unsaved changes.
        Returns the names of the new tabs. Needs the song's folder (base_dir). The files are read only:
        shown with one element per line (xml_syntax.format_xml), never written."""
        refs = library.musicxml_refs(self.text) if self.base_dir else []
        keep = {d.name: d for d in self.docs[1:] if d.name in refs}
        added: list[str] = []
        docs = [self.docs[0]]
        for ref in refs:
            if ref in keep:
                docs.append(keep.pop(ref))
                continue
            path = self.base_dir / ref
            d = Doc("xml", ref, path)
            if not path.is_file():
                d.missing = True
            elif path.suffix.lower() == ".mxl":
                d.note = tr("tab.compressed", name=ref)       # cannot be shown, but can be converted
            else:
                try:
                    raw = path.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError) as err:
                    d.note = tr("tab.read_failed", name=ref, err=err)
                else:
                    d.text = d.saved = d.base = raw if xml_syntax.xml_error(raw) else xml_syntax.format_xml(raw)
            docs.append(d)
            added.append(ref)
        current = self.doc
        self.docs = docs
        self.doc_index = docs.index(current) if current in docs else 0
        return added

    def draw_tabs(self):
        tabs = []
        for i, d in enumerate(self.docs):
            active = i == self.doc_index
            label = tr("tab.missing", name=d.name) if d.missing else d.name
            tabs.append(ft.Container(
                padding=ft.Padding.only(left=12, right=12, top=8, bottom=6), tooltip=str(d.path or d.name),
                bgcolor=EDITOR_BG if active else None, on_click=lambda e, i=i: self.run(self.switch_tab(i)),
                border=ft.Border.only(bottom=ft.BorderSide(2, "#FFCC00" if active else TAB_BG)),
                content=ft.Row(tight=True, spacing=6, controls=[
                    ic.icon("music" if d.kind == "chs" else "list-music", 14, EDITOR_FG if active else "#8A93A6"),
                    ft.Text(label, size=12, no_wrap=True, color=EDITOR_FG if active else "#8A93A6",
                            italic=d.missing)]
                    + ([ic.icon("square-pen", 13, TAB_UNSAVED, tooltip=tr("ed.unsaved_mark"))] if d.dirty else []))))
        self.tabs.controls = tabs
        d = self.doc
        if d.note:
            self.tab_banner.content = ft.Text(d.note, size=12, color="#F0A974")
        elif d.missing and not d.text:
            self.tab_banner.content = ft.Text(tr("tab.missing_text", name=d.name), size=12, color="#F0A974")
        self.tab_banner.visible = bool(d.note or d.missing)
        self.editor.read_only = d.kind == "xml"
        self.wiz_bar.visible = d.kind == "chs"
        if d.kind == "chs":
            self.refresh_insert_menu()
        self.xml_bar.visible = d.kind == "xml" and not d.missing and d.path is not None

    def show_doc(self):
        """Put the active document in the editor."""
        self.editor.value = self.doc.text
        self.hide_completions()
        self.paint_source()
        self.draw_tabs()

    async def switch_tab(self, index: int):
        if index == self.doc_index or index >= len(self.docs):
            return
        self.doc_index = index
        self.show_doc()
        self.update_chrome()
        self.page.update()
        await self.code_view.scroll_to(offset=self.doc.scroll, duration=0)

    def on_code_scroll(self, e):
        self.doc.scroll = e.pixels

    async def convert_xml(self):
        """Write the bars of the open MusicXML tab as notes in the song (library.convert_musicxml): its
        references become {start_of_notes} blocks, kept above them as comments; the file is not touched.
        The song is changed in the editor, to be saved (or discarded) as any other edit."""
        d = self.doc
        if d.kind != "xml" or not d.path or not self.base_dir:
            return
        # a file with several parts, referenced without part=…: which one to write as notes (SPEC §2.12)
        try:
            from modernsheet.musicxml import musicxml_parts
            parts = await asyncio.to_thread(musicxml_parts, (self.base_dir / d.name).resolve())
        except Exception:                           # noqa: BLE001  unreadable: the conversion says it below
            parts = []
        choose = (len(parts) > 1 and formats.detect(self.text).version >= 2
                  and library.refs_without_part(self.text, d.name))
        part_dd = ft.Dropdown(label=tr("xml.part"), dense=True, width=320, value="1", options=[
            ft.DropdownOption(key=str(i + 1), text=f"{i + 1}. {name}") for i, (_, name) in enumerate(parts)])
        body = ft.Column(tight=True, spacing=14, controls=[ft.Text(tr("xml.convert_text", name=d.name)),
                                                            *([ft.Text(tr("xml.parts_text", n=len(parts))), part_dd]
                                                              if choose else [])])
        if await self.ask(tr("xml.convert_title", name=d.name), body,
                          [(tr("cancel"), None), (tr("xml.convert_ok"), "ok")]) != "ok":
            return
        part = int(part_dd.value or "1") if choose else None
        try:
            result = await asyncio.to_thread(library.convert_musicxml, self.text, d.name, self.base_dir,
                                             tr("xml.converted_note"), part)
        except Exception as err:                    # noqa: BLE001  unreadable or broken file
            self.toast(tr("xml.convert_failed", name=d.name, err=err))
            return
        if not result.count:
            return
        self.docs[0].history.record(self.text, result.text, time.monotonic(), group=False)
        self.text = result.text
        self.load_musicxml_docs()                   # the file is no longer referenced: its tab goes away
        self.doc_index = 0
        self.show_doc()
        at = self.text.find(f"# {{musicxml: {d.name}")
        if at >= 0:
            self.editor.selection = ft.TextSelection(base_offset=at, extent_offset=at)
        self.update_chrome()
        self.page.update()
        self.toast(tr("xml.converted" if result.exact else "xml.converted_check", name=d.name, n=result.count))
        await self.render()

    def update_chrome(self):
        """Refresh everything around the source after a change: title with the unsaved mark, Save, Undo/Redo, the
        editor/preview visibility, tabs and the status line (file, lines, format version)."""
        dirty = self.dirty()
        self.title.value = self.song_title or self.name
        self.title_mark.visible = dirty
        # Save: disabled until something changes (song or a MusicXML tab), then enabled and green
        example = self.is_example(self.path)                    # read only: Save makes a copy in the library
        self.example_bar.visible = example and not self.fullscreen
        ic.set_enabled(self.save_btn, dirty or example)
        ic.set_icon(self.save_btn, "save-plus" if example else "save")
        self.save_btn.tooltip = tr("ed.save_copy") if example else tr("ed.save")
        self.save_btn.icon.color = SAVE_COLOR if dirty else ic.COLOR
        self.title.tooltip = str(self.path) if self.path else tr("ed.not_saved_tooltip")
        self.editor_panel.visible = self.divider.visible = self.show_editor
        # undo / redo of the song source, while it is being edited
        self.undo_btn.visible = self.redo_btn.visible = self.show_editor and not self.fullscreen
        ic.set_enabled(self.undo_btn, self.docs[0].history.can_undo)
        ic.set_enabled(self.redo_btn, self.docs[0].history.can_redo)
        self.show_marker_history(self.docs[0].history)
        ic.set_icon(self.toggle_btn, "book-open" if self.show_editor else "pencil")
        # a song never saved has no file to delete
        self.delete_item.visible = self.delete_sep.visible = self.path is not None and not example
        for x in self.file_items:                                # only for songs of the library
            x.visible = self.path is not None and self.root is not None and self.path.is_relative_to(self.root)
        self.toggle_btn.tooltip = tr("ed.hide_editor") if self.show_editor else tr("ed.show_editor")
        if self.fullscreen:
            self.editor_panel.visible = self.divider.visible = False
        where = self.path.relative_to(self.root).as_posix() if self.path and self.root and \
            self.path.is_relative_to(self.root) else \
            self.place_label(self.path) if example else (str(self.path) if self.path else tr("ed.not_saved"))
        self.draw_tabs()
        if self.doc.kind == "xml":
            lines = self.doc.text.count("\n") + 1
            self.status.value = tr("ed.status_xml", where=self.doc.name, lines=lines)
            self.upgrade_btn.visible = False
            return
        lines = self.text.count("\n") + 1
        fmt = formats.detect(self.text)
        version = formats.label(fmt.version) + ("" if fmt.declared else tr("ed.format_undeclared"))
        if fmt.version > formats.CURRENT:
            version += tr("ed.format_newer", v=formats.label(formats.CURRENT))
        self.status.value = tr("ed.status", where=where, lines=lines, version=version) + \
            (tr("ed.unsaved") if self.docs[0].dirty else "")
        self.upgrade_btn.visible = formats.needs_upgrade(self.text)

    def set_focus(self, focused: bool):
        self.editor_focused = focused
        if not focused and self.ac_popup.visible:
            self.run(self.hide_after_blur())

    async def hide_after_blur(self):
        """A tap on the popup or Tab takes the focus away before the choice arrives: wait for it."""
        await asyncio.sleep(0.4)
        if not self.editor_focused and self.ac_popup.visible:
            self.hide_completions()
            self.page.update()

    def open_live_song(self, path: Path, text: str, semis: int, opts: dict, built):
        """Make a song already laid out the one on the screen (live mode, setlist_view.py)."""
        self.name, self.base_dir, self.path = path.stem, path.parent, path
        self.docs, self.doc_index, self.notes = [Doc("chs", path.name, path, text, text)], 0, []
        self.transpose, self.opts, self.show_editor, self.error = semis, opts, False, None
        self.dl, self.song_title, _, (self.bar_lines, self.song_view, self.song_midi, links, draft) = built
        self.show_links(links, draft)

    def set_fullscreen(self, on: bool, redraw: bool = True):
        """Full screen: no app bar, toolbar, editor or status, just the pages (window full screen on
        desktop); the "Exit full screen" button stays in the corner, Esc does the same. Leaving it always
        completes: an error on the way out is remembered, and the editor comes back anyway."""
        try:
            self._set_fullscreen(on, redraw)
        except Exception as err:                    # noqa: BLE001 — never stuck in full screen
            report.remember(err)
            if on:
                raise
            self.fullscreen = False
            self.toolbar_box.visible = True
            self.report_btn.opacity = 1
            if self.page.platform in DESKTOP:
                self.page.window.full_screen = False
            self.preview_panel.controls[-1] = self.pages
            if self.screen == "editor":
                self.page.appbar = self.ed_appbar
                self.page.controls = [ft.SafeArea(expand=True, content=self.ed_body)]
            self.draw()

    def _set_fullscreen(self, on: bool, redraw: bool = True):
        if on == self.fullscreen and redraw:
            return
        if not on and self.live:
            self.run(self.end_live())             # back to the setlist, once the window is normal again
            redraw = False
        if not on and self.fullscreen and self.dl and not self.single_mode():      # the page dragged to
            self.current_page = self.page_at(self.full_y) if self.full_start is None else self.full_start
        self.fullscreen = on
        if self.live:                             # on stage nothing to press by mistake over the music
            self.report_btn.visible = False
        self.toolbar_box.visible = not on
        self.report_btn.opacity = FULL_BAR_OPACITY if on else 1          # over the music: there, but out of the way
        if self.page.platform in DESKTOP:
            self.page.window.full_screen = on
            self._window_full_at = time.monotonic()      # our own change: the window's events that follow are its echo
        if on:
            self.place_overlays()                  # the screen as it is now (a phone may have been turned)
            self.full_x, self.full_y, self.full_room = 0.0, 0.0, None
            self.full_fit = self.settings.full_fit
            self.zoom, self.zoom_custom = 1.0, False     # every time from the fit chosen (whole page or width)
            self.show_full_bar()
        if on and self.dl and not self.live:      # start from the page on screen
            self.current_page = visible_page(*self.preview_view, self.dl.page_size[1] * self.scale, len(self.dl.pages))
        self.full_start = self.current_page if on else None
        # a later page of the continuous full screen: seen only once the sheet is there, not jumping from the first
        self.viewer.opacity = 0 if on and self.current_page and not self.single_mode() else 1
        self.preview_panel.controls[-1] = self.full_view() if on else self.pages
        if self.screen == "editor" and redraw:
            self.page.appbar = None if on else self.ed_appbar
            body = ft.SafeArea(expand=True, content=self.ed_body)
            if on and self.live:
                strip = self.live_strip()
                self.strip_text.value = self.strip_label()
                self.page.controls = [ft.SafeArea(expand=True, content=ft.Column(expand=True, spacing=0, controls=[strip, self.ed_body]))]
            else:
                self.page.controls = [ft.Stack(expand=True, controls=[body, self.exit_fullscreen_btn])] if on else [body]
            self.update_chrome()
            self.draw()
            self.run(self.show_current_page())

    def page_mode(self) -> bool:
        """Full screen by page (SPEC §8.2): turned with keys, pedal and taps (upper half back, lower half on), never
        scrolled nor zoomed. Otherwise continuous: scrolled, with the zoom. Live in a setlist the same."""
        return self.fullscreen and self.settings.page_turn == "single"

    def fit_scale(self, fit: str) -> float:
        """Full screen: the scale of a page shown whole ("page") or as wide as the screen ("width")."""
        pw, ph = self.dl.page_size
        w, h = self.viewport()
        return single_page_scale((pw, ph), w, h) if fit == "page" else max(0.2, (w - 2 * SINGLE_MARGIN) / pw)

    def hover_report(self, over: bool):
        if self.fullscreen:
            self.report_btn.opacity = 1.0 if over else FULL_BAR_OPACITY
            with contextlib.suppress(RuntimeError):      # not on the screen (any more)
                self.report_btn.update()

    def hover_full_bar(self, over: bool):
        """The mouse over the full screen's buttons, or leaving them. Leaving the full screen (Esc) takes them away
        while the mouse is on them: the "left" that comes after must not touch them (it broke the way out)."""
        self.exit_fullscreen_btn.opacity = 1.0 if over and self.fullscreen else FULL_BAR_OPACITY
        if self.fullscreen:
            with contextlib.suppress(RuntimeError):
                self.exit_fullscreen_btn.update()

    def single_mode(self) -> bool:
        """By page with the whole page on the screen: one page alone at a time."""
        return self.page_mode() and self.full_fit == "page"

    async def show_current_page(self):
        """In and out of full screen one stays on the same page."""
        if not self.fullscreen:
            await asyncio.sleep(0.3)                # the list has to be on screen first
        if not self.dl or self.screen != "editor" or self.single_mode():
            return
        if self.fullscreen:
            try:
                await self.scroll_to_page(self.current_page, 1)
            finally:
                if self.viewer.opacity == 0:
                    self.viewer.opacity = 1
                    self.viewer.update()
            return
        # the list is new on the screen, at its top: going there it tells nothing, and what it told before is old
        self.preview_view = (self.current_page * (self.dl.page_size[1] * self.scale + PAGE_GAP), self.preview_view[1])
        with contextlib.suppress(Exception):
            await self.scroll_to_page(self.current_page, 1)

    async def on_single_tap(self, e: ft.TapEvent):
        at = e.global_position or e.local_position
        if at is not None and self.page_mode():          # by page: upper half back, lower half on
            await self.turn_page(tap_turn(at.y, self.page.height or 800))

    async def turn_page(self, d: int):
        """One page ahead or back (keys, pedal, taps): scrolled to, or shown alone in single page full screen."""
        if not self.dl:
            return
        self.full_start = None
        if self.live:
            await self.live_turn(d)
            return
        if self.fullscreen and self.page_mode() and not self.single_mode():     # by page, as wide as the screen
            await self.full_portion(d)
            return
        if self.fullscreen and not self.single_mode():       # continuous: a page, or a screen if enlarged
            await self.continuous_step(d)
            return
        at = max(0, min(len(self.dl.pages) - 1, self.current_page + d))
        if self.single_mode():
            if at != self.current_page:
                self.current_page = at
                self.draw_single()
                self.page.update()
                await self.full_go(None, 0)
            return
        self.current_page = at
        await self.scroll_to_page(at, 250)

    async def scroll_to_page(self, page: int, duration: int):
        """By offset, not by key: the list builds only the pages near the visible ones, so it does not know the
        key of a page further on."""
        if self.fullscreen:                                  # the page in the middle of the screen, or from its top
            gap = self.viewport()[1] - self.page_views[page].height     # if it is taller than the screen
            await self.full_go(None, self.page_corner(page)[1] - max(0.0, gap / 2))
            return
        await self.pages.scroll_to(offset=page * (self.dl.page_size[1] * self.scale + PAGE_GAP), duration=duration)

    def draw_single(self):
        """Full screen: the current page alone, as built by draw()."""
        self.draw_full(PAGE_GAP)

    def toggle_editor(self, e=None):
        self.show_editor = not self.show_editor
        self.update_chrome()
        self.draw()
        if self.show_editor:
            self.run(self.check_key())

    async def back(self, e=None):
        if not await self.confirm_discard():
            return
        self.docs, self.doc_index = [Doc("chs", "", None)], 0
        if self.sl:                              # opened from a setlist
            self.show_setlist(self.sl, self.sl_at)
        else:
            self.show_library()

    # ---- source editor: highlighting and directive completion
    def set_code_size(self, size: int, save: bool = True):
        """The source editor's text size (− A + over it): the field, its coloured copy and the line numbers together,
        kept in the settings."""
        global code_size
        code_size = max(EDITOR_SIZE_RANGE[0], min(EDITOR_SIZE_RANGE[1], size))
        self.settings.editor_size = code_size
        if save:
            self.run(self.save_settings())
        if not hasattr(self, "editor"):              # before the editor is built: its styles will read code_size
            return
        self.code_size_text.value = str(code_size)
        self.editor.text_style = code_style(ft.Colors.TRANSPARENT)
        self.editor.strut_style = ft.StrutStyle(font_family=CODE_FONT, size=code_size, height=CODE_LINE,
                                                force_strut_height=True)
        self.highlight.style = code_style()
        self.numbers.style = code_style(NUMBER_COLOR)
        self._numbers_key = None
        self.paint_source()
        self.page.update()

    def paint_source(self):
        """Coloured copy of the source under the (transparent) text field."""
        text = self.editor.value or ""
        lang, colors = (xml_syntax, XML_COLORS) if self.doc.kind == "xml" else (syntax, {})
        # what differs from the text as opened or last saved gets a green background
        pieces = edits.mark(lang.tokens(text), edits.changes(self.doc.base, text))
        self.highlight.spans = [ft.TextSpan(s, code_style(SYNTAX_COLORS[colors.get(k, k)], italic=(k == "comment"),
                                                          bgcolor=CHANGE_BG.get(level)))
                                for k, s, level in pieces]
        # a trailing newline needs a character after it, or the Text is one line shorter than the field
        if text.endswith("\n") or not text:
            self.highlight.spans.append(ft.TextSpan(" ", code_style()))
        self.paint_numbers()

    def code_columns(self) -> int:
        """Characters in a row of the source editor, as the text field wraps them."""
        width = self.editor_width() - self.gutter.width - 2 * CODE_PAD - CURSOR_W - 1
        return int(width // (code_size * CODE_ADVANCE)) - 1

    def paint_numbers(self, caret_line: int | None = None) -> bool:
        """The line numbers beside the source; True if they changed."""
        text = self.editor.value or ""
        if caret_line is None:
            caret_line = (self._numbers_key or (0, 0, 0, 0))[3]
        lines = text.count("\n") + 1
        self.gutter.width = max(GUTTER_MIN, (len(str(lines)) + 1) * code_size * CODE_ADVANCE + 10)
        columns = self.code_columns()
        key = (hash(text), columns, lines, caret_line)
        if key == self._numbers_key:
            return False
        self._numbers_key = key
        rows = syntax.rows_per_line(text, columns)
        cells = [str(n + 1) + "\n" * k for n, k in enumerate(rows)]
        before, at, after = "".join(cells[:caret_line]), cells[caret_line:caret_line + 1], "".join(cells[caret_line + 1:])
        self.numbers.spans = [ft.TextSpan(before, code_style(NUMBER_COLOR)),
                              ft.TextSpan("".join(at), code_style(NUMBER_CURRENT)),
                              ft.TextSpan(after, code_style(NUMBER_COLOR))]
        return True

    async def focus_end(self, e=None):
        n = len(self.editor.value or "")
        self.editor.selection = ft.TextSelection(base_offset=n, extent_offset=n)
        self.page.update()
        await self.editor.focus()

    async def on_edit(self, e):
        """Every change of the source text (typing, paste, the field's own undo): update the document,
        the undo history, the colours and the completion popup, then redraw the preview after a
        short pause (schedule_render), not at every keystroke."""
        if self.doc.kind != "chs":               # MusicXML tabs are read only
            return
        old, new = self.doc.text, self.editor.value or ""
        if self._ac_key and time.monotonic() - self._ac_key < 0.5 and len(new) == len(old) + 1 and \
                any(new == old[:i] + " " + old[i:] for i in range(len(old) + 1)):
            # Ctrl+Space also reached the text field, which typed the space: not a space, the completion's key
            self._ac_key = 0.0
            self.editor.value = old
            self.page.update()
            return
        if self._undo_key and time.monotonic() - self._undo_key[1] < 0.5:
            # ⌘Z / Ctrl+Z also reached the text field, which undid on its own: use the app's history instead
            action, self._undo_key = self._undo_key[0], None
            self.editor.value = old
            await self.undo_redo(action)
            return
        caret = edit_caret(old, new)
        acc = self._accepted
        if acc and time.monotonic() - acc[3] < 1.0 and acc[2] == old and new in (
                acc[0][:acc[1]] + ch + acc[0][acc[1]:] for ch in "\n\t"):
            # the key that accepted a completion, arriving late with the text from before it: keep the completion
            self._accepted = None
            self.editor.value = old
            self.editor.selection = ft.TextSelection(base_offset=acc[4], extent_offset=acc[5])
            self.page.update()
            return
        if self.ac_popup.visible and new in (old[:self.ac_caret] + ch + old[self.ac_caret:] for ch in "\n\t"):
            # Enter (or Tab) while the popup is open: accept the highlighted completion instead.
            # The key cannot be intercepted before the field handles it, so the newline (or tab) has
            # already been inserted when we hear about it: put the old text back, then complete
            self.editor.value = old
            await self.accept_completion(self.ac_index, caret=self.ac_caret)
            return
        spaced = [i for i in range(len(old) + 1) if len(new) == len(old) + 1 and new == old[:i] + " " + old[i:]]
        self._space_at = (time.monotonic(), spaced[-1]) if spaced else None    # Ctrl+Space may come right after
        self.doc.text = new
        self.doc.history.observe(old, new, time.monotonic())   # also the text field's own undo / redo
        self.refresh_insert_menu()
        self.paint_source()
        if len(new) >= len(old) and syntax.context(new, caret):
            self.show_completions(caret)
        else:
            self.hide_completions()
        self.update_chrome()
        self.page.update()
        await self.schedule_render()

    async def schedule_render(self):
        self._typing += 1
        ticket = self._typing
        await asyncio.sleep(PREVIEW_DELAY)
        if ticket == self._typing:
            await self.render()

    async def on_caret(self, e: ft.TextSelectionChangeEvent):
        """Close the popup when the caret leaves the directive name (clicks, arrows outside the popup)."""
        self.last_selection = e.selection
        caret = e.selection.extent_offset
        if self.paint_numbers((self.editor.value or "")[:caret].count("\n")):
            self.gutter.update()
        if self.doc.kind == "chs":
            self.refresh_insert_menu()
            framed = self.update_frames(redraw=False)
            if self.show_visual_editors() or framed:
                self.page.update()
        if e.cause is None:                   # set by the app (completion accepted, popup navigation)
            return
        if self.nav_moved_caret(e, caret):
            # ↑/↓ in the open list also moved the field's caret, after completion_key put it back (the key can reach
            # the app before the field moves): back again where the list writes
            self.keep_caret()
            self.page.update()
            return
        await asyncio.sleep(0.05)             # the text change of the same keystroke may come later
        if not self.ac_popup.visible or time.monotonic() < self._nav_until:
            return
        if caret == self.ac_caret or (self.editor.value or "") != self.doc.text:
            return                            # nothing moved, or a text change still to come: on_edit sees to it
        if syntax.context(self.editor.value or "", caret):
            # still in a directive's name, maybe another one (a click, ← →): the list follows the caret, so what it
            # offers and where it writes are always where the caret is
            self.show_completions(caret)
        else:
            self.hide_completions()
        self.page.update()

    def nav_moved_caret(self, e, caret: int) -> bool:
        """Whether a caret move comes from the field (not the app) while ↑/↓ choose in the open list (completion_key)."""
        return (self.ac_popup.visible and time.monotonic() < self._nav_until and caret != self.ac_caret
                and e.cause is not None and (self.editor.value or "") == self.doc.text)

    def keep_caret(self):
        """The caret back where the open list writes (ac_caret). Flet sends a property only when it differs from what it
        last sent, and the field's own moves do not change it on this side: the same place set twice in a row (↑ then
        ↓) would not reach the field, so every other key left the caret moved. `directional` flips each time (no
        visible change for a caret), so the selection always differs and is always sent."""
        self._caret_flip = not getattr(self, "_caret_flip", False)
        self.editor.selection = ft.TextSelection(base_offset=self.ac_caret, extent_offset=self.ac_caret,
                                                 directional=self._caret_flip)

    def complete_by_hand(self):
        """The completion list asked for with Ctrl+Space (also ⌘+Space, when macOS does not take it for Spotlight):
        in a directive's name, or on an empty line or after a bare name (a `{` is written first:
        syntax.manual_context); elsewhere a short note says where it works."""
        text = self.editor.value or ""
        caret = self.insert_caret()
        if self._space_at and time.monotonic() - self._space_at[0] < 0.5 and self._space_at[1] == caret - 1 \
                and text[caret - 1:caret] == " ":
            # the field typed Ctrl+Space's space before the key reached us: take it out
            text, caret, self._space_at = text[:caret - 1] + text[caret:], caret - 1, None
            self.editor.value = self.doc.text = text
            self.editor.selection = self.last_selection = ft.TextSelection(base_offset=caret, extent_offset=caret)
            self.paint_source()
        found = syntax.manual_context(text, caret)
        if found is None:
            self.toast(tr("ed.complete_where", brace="{"))
            return
        new, caret = found
        if new != text:
            old = self.doc.text
            self.editor.value = self.doc.text = new
            self.doc.history.observe(old, new, time.monotonic())
            self.editor.selection = ft.TextSelection(base_offset=caret, extent_offset=caret)
            self.last_selection = self.editor.selection
            self.paint_source()
        self.show_completions(caret)
        self.page.update()

    def show_completions(self, caret: int):
        items = syntax.suggestions(self.editor.value or "", caret)
        if not items:
            self.hide_completions()
            return
        self.ac_items, self.ac_caret = items, caret
        self.ac_index = 0
        self.ac_popup.visible = True
        self.draw_completions()
        row, col = self.caret_row_col(caret)
        line_h = code_size * CODE_LINE
        cw = code_size * CODE_ADVANCE
        self.ac_popup.top = CODE_PAD + (row + 1) * line_h + 2
        self.ac_popup.left = max(4, min(CODE_PAD + col * cw - 16, self.editor_width() - self.gutter.width - POPUP_W - 4))
        self.ac_list.height = min(len(items), POPUP_ROWS) * POPUP_ROW_H
        self.ac_room.height = self.ac_popup.top + self.ac_list.height + 8 + 12     # its padding and border, a margin

    def draw_completions(self):
        rows = []
        for i, c in enumerate(self.ac_items):
            sel = i == self.ac_index
            rows.append(ft.Container(
                height=POPUP_ROW_H, padding=ft.Padding.symmetric(horizontal=10),
                bgcolor="#3D5A99" if sel else None, on_click=lambda e, i=i: self.run(self.accept_completion(i)),
                content=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ft.Text(c.name, style=code_style(SYNTAX_COLORS[
                        "section" if c.name.startswith(("start_of_", "end_of_")) and "notes" not in c.name
                        else "directive"])),
                    ft.Text(c.hint, size=11, color="#9AA3B5", expand=True, no_wrap=True,
                            overflow=ft.TextOverflow.ELLIPSIS)])))
        self.ac_list.controls = rows

    def hide_completions(self):
        self.ac_popup.visible = False
        self.ac_room.height = 0
        self.ac_items = []

    async def accept_completion(self, index: int, caret: int | None = None):
        if not self.ac_items:
            return
        text = self.editor.value or ""
        at = self.ac_caret if caret is None else caret
        new, a, b = syntax.apply(text, at, self.ac_items[index])
        self.hide_completions()
        self.doc.history.record(self.doc.text, new, time.monotonic(), group=False)
        self.doc.text = new
        self.editor.value = new
        # the Tab (or Enter) that chose it may still reach the field after this, as a change of the text before
        self._accepted = (text, at, new, time.monotonic(), a, b)
        self.paint_source()
        self.update_chrome()
        self.page.update()
        await self.editor.focus()
        # after the focus (taking it puts the caret at the end, e.g. after a click on the popup): the placeholder
        self.editor.selection = ft.TextSelection(base_offset=a, extent_offset=b)
        self.page.update()
        await self.schedule_render()

    # ---- guided editor
    def insert_caret(self) -> int:
        """Where a block asked for now would go: the caret (or the selection's end), else the end."""
        text, sel = self.text, self.last_selection
        caret = max(sel.base_offset, sel.extent_offset) if sel else len(text)
        return min(max(caret, 0), len(text))

    def insert_choices(self) -> list[tuple[str, list[tuple[blocks.Block, str | None]]]]:
        """The Insert menu: (group, [(block, why it cannot be used at the caret or None)])."""
        text = self.text
        ctx = blocks.context(text, blocks.target(text, self.insert_caret()))
        return [(group, [(blocks.BY_ID[i], blocks.unavailable(blocks.BY_ID[i], ctx)) for i in ids])
                for group, ids in blocks.GROUPS]

    def refresh_insert_menu(self, force: bool = False):
        """Rebuild the menu items when what is available at the caret changes (caret moves, edits), so
        the menu is already right when it opens."""
        choices = self.insert_choices()
        state = tuple((b.id, why) for _, items in choices for b, why in items) + (tr("wiz.menu"),)
        if state == self._insert_state and not force:
            return
        self._insert_state = state
        out: list[ft.PopupMenuItem] = []
        for group, items in choices:
            out.append(ft.PopupMenuItem(height=30, disabled=True, content=ft.Text(
                tr(f"wiz.group.{group}"), size=11, weight=ft.FontWeight.W_700, color=ft.Colors.OUTLINE)))
            for b, why in items:
                out.append(ft.PopupMenuItem(
                    height=52, disabled=bool(why), on_click=lambda e, b=b: self.run(self.guided_block(b)),
                    content=ft.Row(spacing=12, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                        ic.icon(b.icon, 18, ft.Colors.OUTLINE if why else ft.Colors.PRIMARY),
                        ft.Column(tight=True, spacing=0, controls=[
                            ft.Text(tr(f"wiz.{b.id}"), size=14,
                                    color=ft.Colors.OUTLINE if why else ft.Colors.ON_SURFACE),
                            ft.Text(tr(why) if why else tr(f"wiz.{b.id}.short"), size=12, width=260,
                                    color=pal.AMBER if why else ft.Colors.ON_SURFACE_VARIANT)])])))
        self.insert_menu.items = out
        if self.screen == "editor":
            self.page.update()

    async def insert_palette(self):
        """⌘I / Ctrl+I: the Insert menu as a dialog (a menu cannot be opened from the keyboard)."""
        if self.doc.kind != "chs" or not self.show_editor:
            return
        fut = asyncio.get_running_loop().create_future()

        def pick(b):
            self.page.pop_dialog()
            if not fut.done():
                fut.set_result(b)

        rows: list[ft.Control] = []
        for group, items in self.insert_choices():
            rows.append(ft.Container(ft.Text(tr(f"wiz.group.{group}"), size=11, weight=ft.FontWeight.W_700,
                                             color=ft.Colors.OUTLINE), padding=ft.Padding.only(left=16, top=8)))
            for b, why in items:
                rows.append(ft.ListTile(
                    dense=True, disabled=bool(why), on_click=lambda e, b=b: pick(b),
                    leading=ic.icon(b.icon, 20, ft.Colors.OUTLINE if why else ft.Colors.PRIMARY),
                    title=ft.Text(tr(f"wiz.{b.id}")),
                    subtitle=ft.Text(tr(why) if why else tr(f"wiz.{b.id}.short"), size=12,
                                     color=pal.AMBER if why else ft.Colors.ON_SURFACE_VARIANT)))
        self.page.show_dialog(ft.AlertDialog(
            modal=False, title=ft.Text(tr("wiz.menu")), content_padding=ft.Padding.only(top=8, bottom=8),
            content=ft.Container(width=380, content=ft.Column(tight=True, spacing=0, scroll=ft.ScrollMode.AUTO,
                                                              controls=rows)),
            actions=[ft.TextButton(tr("cancel"), on_click=lambda e: pick(None))]))
        block = await fut
        if block:
            await self.guided_block(block)

    async def guided_block(self, block: blocks.Block):
        """The dialog of a block: its fields, the source it will write (updated at every change) and,
        when the caret is in the wrong place for it, why it cannot be inserted. Insert writes it at the
        caret (blocks.insert) as one undo step."""
        if self.doc_index != 0:
            await self.switch_tab(0)
        if block.id == "musicxml":                       # its own window: parts, bars, preview (SPEC §9g)
            await self.insert_musicxml()
            return
        if block.id == "draft":                          # just a file to choose (SPEC §2.2c)
            await self.insert_draft()
            return
        text = self.text
        caret = self.insert_caret()
        ctx = blocks.context(text, blocks.target(text, caret))
        values = block.defaults(ctx)
        NONE = "\u2205"                                  # Dropdown keys cannot be empty

        code = ft.Text("", style=code_style(EDITOR_FG), selectable=True)
        where = ft.Text(tr(f"wiz.where.{block.placement(values)}"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        problem = ft.Text("", size=12, color=pal.AMBER, visible=False)
        insert_btn = ft.FilledButton(tr("wiz.update" if block.placement(values) == "header" else "wiz.insert"))
        # the fields look as the visual editors' palette (SPEC §8.2): each in a titled box (tool_group), a short choice
        # as palette buttons, a long one as a menu like the chords' Quality, switches as buttons that light up
        # together in one box, text as the palette's white fields
        groups: dict[str, ft.Container] = {}             # field key → its box (hidden with the field)
        setters: dict[str, object] = {}                  # field key → refresh(choices, value) of its control
        wide = min(560, (self.page.width or 640) - 96)
        half = wide if wide < 420 else (wide - GROUP_GAP) / 2
        inner = lambda w: w - 20                         # noqa: E731 — a box's room inside its padding

        def changed(key: str, value):
            values[key] = value
            refresh()

        def as_buttons(f: blocks.Field, opts) -> bool:
            return len(opts) <= 9 and sum(len(label) for _, label in opts) <= 48

        def choice_field(f: blocks.Field) -> ft.Control:
            opts = f.choices(ctx, values)
            if as_buttons(f, opts):
                ch = look_choice([(v or NONE, label, None) for v, label in opts],
                                 lambda v, k=f.key: changed(k, "" if v == NONE else v))

                def set_choice(opts, value, ch=ch):
                    if [s.value for s in ch.segments] != [v or NONE for v, _ in opts]:
                        ch.segments = [(v or NONE, label, None) for v, label in opts]
                    ch.selected = [value or NONE]
                setters[f.key] = set_choice
                return ch.control
            label = ft.Text("", size=14, expand=True, no_wrap=True, overflow=ft.TextOverflow.ELLIPSIS,
                            color=ft.Colors.ON_SURFACE_VARIANT)
            menu = ft.PopupMenuButton(
                menu_position=ft.PopupMenuPosition.UNDER, size_constraints=ft.BoxConstraints(max_height=420),
                content=ft.Container(
                    width=inner(half), height=TOOL_H, border_radius=8, bgcolor=ft.Colors.SURFACE,
                    border=ft.Border.all(1, TOOL_BORDER), padding=ft.Padding.only(left=12, right=8),
                    content=ft.Row(spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                        label, ic.icon("chevron-down", 18, ft.Colors.ON_SURFACE_VARIANT)])))

            def set_menu(opts, value, menu=menu, label=label, key=f.key):
                menu.items = [ft.PopupMenuItem(content=ft.Text(text, size=14),
                                               on_click=lambda e, v=v: changed(key, v)) for v, text in opts]
                label.value = next((text for v, text in opts if v == (value or "")), value or "")
            setters[f.key] = set_menu
            return menu

        def text_field(f: blocks.Field, width: float) -> ft.Control:
            return ft.TextField(
                value=str(values.get(f.key) or ""), width=inner(width), dense=True, filled=True,
                fill_color=ft.Colors.SURFACE, bgcolor=ft.Colors.SURFACE, border_radius=8, border_width=1,
                border_color=TOOL_BORDER, focused_border_width=1.5, focused_border_color=ft.Colors.BLUE_400, text_size=14,
                content_padding=ft.Padding.symmetric(horizontal=12, vertical=12),      # as tall as the buttons (TOOL_H)
                hint_text=tr("wiz.f.label_hint") if f.key == "label" else None,
                autocorrect=False, smart_quotes_type=False, smart_dashes_type=False,
                on_change=lambda e, k=f.key: changed(k, e.control.value))

        switches: list[ft.Control] = []
        for f in block.fields:
            label = blocks.field_label(block, f)
            if f.kind == "switch":
                b = ntool(label, lambda e, k=f.key: changed(k, not values.get(k)), text=label)
                b = ft.Container(content=b.content, height=b.height, border_radius=b.border_radius,
                                 padding=b.padding, border=b.border, bgcolor=b.bgcolor, tooltip=label,
                                 on_click=lambda e, k=f.key: changed(k, not values.get(k)))

                def set_switch(_opts, value, b=b):
                    on = bool(value)
                    b.bgcolor = ft.Colors.with_opacity(0.15, ft.Colors.PRIMARY) if on else ft.Colors.SURFACE
                    b.border = ft.Border.all(1, ft.Colors.with_opacity(0.55, ft.Colors.PRIMARY) if on else TOOL_BORDER)
                    txt = b.content.controls[-1]
                    txt.color = ft.Colors.PRIMARY if on else ft.Colors.ON_SURFACE_VARIANT
                    txt.weight = ft.FontWeight.W_600 if on else ft.FontWeight.W_400
                setters[f.key] = set_switch
                groups[f.key] = b
                switches.append(b)
                continue
            full = f.kind == "text" and f.key in ("title", "text", "annotation", "note", "tags")
            width = wide if full else half
            if f.kind == "choice":
                control = choice_field(f)
                if as_buttons(f, f.choices(ctx, values)):
                    # as wide as its buttons, on a row of its own if they need it (a wrapping row needs a width)
                    opts = f.choices(ctx, values)
                    need = 20 + sum(22 + 8 * len(label) for _, label in opts) + 6 * (len(opts) - 1)
                    width = half if need <= half else wide
            else:
                control = text_field(f, width)
            box = tool_group(label, [control])
            box.width = width
            groups[f.key] = box
        controls = dict(groups)
        boxes = [groups[f.key] for f in block.fields if f.kind != "switch"]
        if switches:
            boxes.append(tool_group(tr("wiz.options"), switches))
            boxes[-1].width = wide

        def refresh():
            nonlocal values
            values = block.normalize(values, ctx)
            for f in block.fields:
                controls[f.key].visible = f.visible(values) if f.visible else True
                if f.key in setters:
                    setters[f.key](f.choices(ctx, values) if f.kind == "choice" else None, values.get(f.key))
            why = block.blocked(values, ctx)
            problem.value, problem.visible = (tr(why) if why else ""), bool(why)
            insert_btn.disabled = bool(why)
            code.value = blocks.preview(block, values, text, caret) if not why else ""
            code_box.visible = not why
            where.value = tr(f"wiz.where.{block.placement(values)}")
            insert_btn.content = tr("wiz.update" if block.placement(values) == "header" else "wiz.insert")
            self.page.update()

        code_box = ft.Container(
            bgcolor=EDITOR_BG, border_radius=8, padding=ft.Padding.all(12), width=wide,
            content=ft.Column(tight=True, spacing=6, controls=[
                ft.Text(tr("wiz.code"), size=11, color="#9AA3B5"), code]))
        fut = asyncio.get_running_loop().create_future()

        def done(ok: bool):
            self.page.pop_dialog()
            if not fut.done():
                fut.set_result(ok)

        insert_btn.on_click = lambda e: done(True)
        self.page.show_dialog(ft.AlertDialog(
            modal=True,
            title=ft.Row(spacing=10, controls=[ic.icon(block.icon, 22, ft.Colors.PRIMARY), ft.Text(tr(f"wiz.{block.id}"))]),
            content=ft.Container(width=wide, content=ft.Column(
                tight=True, spacing=12, scroll=ft.ScrollMode.AUTO, controls=[
                    ft.Text(tr(f"wiz.{block.id}.help"), size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Row(wrap=True, spacing=GROUP_GAP, run_spacing=GROUP_GAP, controls=boxes),
                    where, problem, code_box])),
            actions=[ft.TextButton(tr("cancel"), on_click=lambda e: done(False)), insert_btn]))
        refresh()
        if not await fut:
            return
        new, a, b = blocks.insert(self.text, caret, block, values)
        if new == self.text:
            return
        self.docs[0].history.record(self.text, new, time.monotonic(), group=False)
        self.text = new
        self.show_doc()
        self.update_chrome()
        self.page.update()
        await self.editor.focus()
        # after the focus (taking it puts the caret at the end): right after the block written
        self.editor.selection = ft.TextSelection(base_offset=b, extent_offset=b)
        self.page.update()
        self.toast(tr("wiz.inserted", block=tr(f"wiz.{block.id}")))
        await self.render()

    # ---- the key of the song, found from its chords (keyfind.py, SPEC §8.2e)
    async def check_key(self):
        """The key of the song found from its chords, beside the {key} written (SPEC §8.2e): in the editor's bar,
        with each disagreement as a chip that goes to its line. Off the UI thread; only while the editor shows."""
        text = self.docs[0].text if self.docs else ""
        if not self.show_editor or text == self._key_text:
            return
        self._key_text = text
        try:
            found = await asyncio.to_thread(keyfind.check, text)
        except Exception as err:                  # a half-written source: keep what was shown
            report.remember(err)
            return
        if text != self._key_text:
            return                                # stale: the text changed meanwhile
        self.show_key_check(found)
        self.page.update()

    def show_key_check(self, found: "keyfind.Check | None"):
        info = self.key_info
        info.visible = found is not None
        if found is None:
            info.controls = []
            return
        keys = " → ".join(k for k, _ in found.keys)
        detail = "; ".join(tr("kf.at_line", k=k, line=n) for k, n in found.keys)
        ok = found.written and not found.issues and not found.off
        info.controls = [ft.Container(
            tooltip=tr("kf.tip", detail=detail) + ("\n" + tr("kf.ok_tip") if ok else "") +
            ("\n" + tr("kf.off_tip") if found.off else ""),
            content=ft.Row(tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("key-round", ic.SMALL, "#AEB6C6"),
                ft.Text(tr("kf.summary", keys=keys), size=12, color="#AEB6C6", no_wrap=True)]
                + ([ic.icon("check", ic.SMALL, "#A9DC76")] if ok else [])))]
        if not found.written:                 # no key in the song: one tap writes the keys found
            what = [tr("kf.accept_header", k=found.keys[0][0])] + [tr("kf.accept_change", k=k, line=n)
                                                                   for k, n in found.keys[1:]]
            info.controls.append(ft.Container(
                tooltip=tr("kf.accept_tip", what=", ".join(what)), ink=True, border_radius=6, bgcolor="#2F4A33",
                padding=ft.Padding.symmetric(horizontal=8, vertical=3), on_click=lambda e: self.run(self.accept_key()),
                content=ft.Row(tight=True, spacing=5, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ic.icon("check", ic.SMALL - 2, "#A9DC76"),
                    ft.Text(tr("kf.accept"), size=12, color="#A9DC76", no_wrap=True)])))
        for line, written, key, row in found.issues[:KEY_ISSUES]:
            info.controls.append(ft.Container(
                border_radius=6, bgcolor="#4A3420", padding=ft.Padding.only(left=8, right=2, top=1, bottom=1),
                content=ft.Row(tight=True, spacing=2, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ft.Container(
                        tooltip=tr("kf.issue_tip", issue=tr("kf.issue", line=line, written=written, found=key)),
                        ink=True, border_radius=4, padding=ft.Padding.symmetric(vertical=2),
                        on_click=lambda e, n=line: self.run(self.goto_line(n)),
                        content=ft.Row(tight=True, spacing=5, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                            ic.icon("arrow-right", ic.SMALL - 2, "#F0A974"),
                            ft.Text(tr("kf.chip", line=line, written=written, found=key), size=12, color="#F0A974",
                                    no_wrap=True)])),
                    # ignore it: {key_check: off} before the row where the stretch starts (keyfind.ignore)
                    ft.Container(tooltip=tr("kf.ignore_tip", line=row), ink=True, border_radius=4,
                                 padding=ft.Padding.all(3), on_click=lambda e, r=row: self.run(self.ignore_key(r)),
                                 content=ic.icon("x", ic.SMALL - 2, "#F0A974"))])))
        if len(found.issues) > KEY_ISSUES:
            rest = found.issues[KEY_ISSUES:]
            info.controls.append(ft.Text(tr("kf.more", n=len(rest)), size=12, color="#F0A974",
                                         tooltip="\n".join(tr("kf.issue", line=n, written=w, found=k)
                                                            for n, w, k, _ in rest)))

    async def accept_key(self):
        """Write the keys found into a song that has none (keyfind.accept), undoable as any edit."""
        text = self.text
        new, written = keyfind.accept(text)
        if new == text:
            return
        self.docs[0].history.record(text, new, time.monotonic(), group=False)
        self.text = new
        self.show_doc()
        self.update_chrome()
        self.page.update()
        self.toast(tr("kf.accepted", keys=" → ".join(k for k, _ in written)))
        await self.render()

    async def ignore_key(self, row: int):
        """Ignore a key disagreement: {key_check: off} before the row it starts at, undoable as any edit."""
        text = self.text
        new = keyfind.ignore(text, row)
        self.docs[0].history.record(text, new, time.monotonic(), group=False)
        self.text = new
        self.show_doc()
        self.update_chrome()
        self.page.update()
        self.toast(tr("kf.ignored", line=row))
        await self.render()

    # ---- visual note and chord editors (never in the lyrics view)
    def notes_block(self) -> notes_edit.Found | None:
        """The {start_of_notes} block around the caret of the song source, if any."""
        if self.doc_index != 0 or self.doc.kind != "chs":
            return None
        caret = self.insert_caret()
        return notes_edit.find_block(self.text, self.text.count("\n", 0, caret))

    def lyrics_view(self) -> bool:
        """The song shown as words with chords or as a grid of chords ({view: lyrics}, {view: chords}, or tried in
        Appearance): the sheet does not show the bars as written, so there is nothing to edit on it."""
        return str(self.look_value("view")) in ("lyrics", "chords")

    def show_visual_editors(self) -> bool:
        """The Visual edit button in a section (its chords and notes), the Notes one at a notes block outside any
        section; never in the lyrics view (SPEC §8.2). True if they changed."""
        lyrics = self.lyrics_view()
        in_section = not lyrics and self.chord_section() is not None
        in_block = not lyrics and not in_section and self.notes_block() is not None
        if in_block == self.notes_btn.visible and in_section == self.chords_btn.visible:
            return False
        self.notes_btn.visible, self.chords_btn.visible = in_block, in_section
        return True

    async def edit_notes(self):
        """The notes block at the caret: in a section, the visual editor of the section on that block; outside any
        section, the note editor of the block alone. Apply rewrites it (one undo step)."""
        if not self.show_editor or self.note_dialog or self.chord_dialog:
            return
        if self.lyrics_view():
            self.toast(tr("ed.visual_not_lyrics"))
            return
        if self.chord_section() is not None:
            await self.edit_visual()
            return
        found = self.notes_block()
        if not found:
            self.toast(tr("ned.no_block"))
            return
        lines = self.text.splitlines(keepends=True)
        try:
            block = notes_edit.Block.read("".join(lines[found.start:found.end + 1]), found.key, found.num, found.den)
        except notes_edit.Unsupported as err:
            self.toast(tr("ned.unsupported", what=str(err)))
            return
        self.note_dialog = NoteDialog(self.page, block, dict(self.opts), midi_input=self.settings.midi_input,
                                      on_midi_input=self.set_midi_input, mappings=self.settings.midi_mappings,
                                      mapping=self.settings.midi_mapping, on_mapping=self.set_midi_mapping)
        self.close_turn_input()                   # the window listens to its MIDI keyboard
        try:
            new_block = await self.note_dialog.run()
        finally:
            self.note_dialog = None
            self.open_turn_input()
        if new_block is None:
            return
        text = self.text                     # the source may have changed behind the dialog: find the block again
        lines = text.splitlines(keepends=True)
        if found.end >= len(lines) or lines[found.start].strip() != notes_edit.START \
                or lines[found.end].strip() != notes_edit.END:
            return
        tail = "" if lines[found.end].endswith("\n") else None
        if tail is None:
            new_block = new_block.rstrip("\n")
        new = "".join(lines[:found.start]) + new_block + "".join(lines[found.end + 1:])
        if new == text:
            return
        self.docs[0].history.record(text, new, time.monotonic(), group=False)
        self.text = new
        self.show_doc()
        self.update_chrome()
        self.page.update()
        await self.editor.focus()
        at = len("".join(lines[:found.start]))
        self.editor.selection = ft.TextSelection(base_offset=at, extent_offset=at)
        self.page.update()
        self.toast(tr("ned.applied"))
        await self.render()

    def chord_section(self) -> chords_edit.Found | None:
        """The section around the caret of the song source, if any."""
        if self.doc_index != 0 or self.doc.kind != "chs":
            return None
        caret = self.insert_caret()
        return chords_edit.find_section(self.text, self.text.count("\n", 0, caret))

    async def edit_chords(self):
        """⌘⇧A: the visual editor of the section at the caret (its chords, or its notes if the caret is in them)."""
        await self.edit_visual()

    async def edit_visual(self):
        """The visual editor of the section at the caret (visual_editor.py): a tap on a chord edits chords, on a note
        the notes; it opens on the notes block at the caret, if there is one. Apply rewrites the section (one undo
        step)."""
        if not self.show_editor or self.chord_dialog or self.note_dialog:
            return
        if self.lyrics_view():
            self.toast(tr("ed.visual_not_lyrics"))
            return
        found = self.chord_section()
        if not found:
            if self.notes_block():
                await self.edit_notes()
            else:
                self.toast(tr("ced.no_section"))
            return
        lines = self.text.splitlines()
        sec_lines = lines[found.start:found.end + 1]
        caret_line = self.text.count("\n", 0, self.insert_caret()) - found.start
        block = next((k for k, (a, b) in enumerate(notes_blocks(sec_lines)) if a <= caret_line <= b), None)
        self.chord_dialog = VisualDialog(self.page, lines[:found.start], found, sec_lines, dict(self.opts),
                                         base_dir=self.base_dir, caret_line=caret_line, block=block,
                                         version=formats.detect(self.text).version,
                                         midi_input=self.settings.midi_input, on_midi_input=self.set_midi_input,
                                         mappings=self.settings.midi_mappings, mapping=self.settings.midi_mapping,
                                         on_mapping=self.set_midi_mapping)
        if not self.chord_dialog.chords.ed.sec.bars:
            self.chord_dialog = None
            self.toast(tr("ced.no_section"))
            return
        dialog = self.chord_dialog
        self.close_turn_input()                   # the window listens to its MIDI keyboard
        try:
            new_sec = await dialog.run()
        finally:
            self.chord_dialog = None
            self.open_turn_input()
        if new_sec is None:
            if dialog.failed:
                self.toast(tr("ved.apply_failed"))
            return
        text = self.text
        lines = text.splitlines(keepends=True)
        if found.end >= len(lines) or lines[found.start].rstrip("\n") != sec_lines[0] \
                or lines[found.end].rstrip("\n") != sec_lines[-1]:
            return                             # the source changed behind the dialog
        if not lines[found.end].endswith("\n"):
            new_sec = new_sec.rstrip("\n")
        new = "".join(lines[:found.start]) + new_sec + "".join(lines[found.end + 1:])
        if new == text:
            return
        self.docs[0].history.record(text, new, time.monotonic(), group=False)
        self.text = new
        self.show_doc()
        self.update_chrome()
        self.page.update()
        await self.editor.focus()
        at = len("".join(lines[:found.start]))
        self.editor.selection = ft.TextSelection(base_offset=at, extent_offset=at)
        self.page.update()
        self.toast(tr("ved.applied"))
        await self.render()

    # ---- undo / redo of the song source
    async def undo_redo(self, action: str):
        """Undo ("undo") or redo ("redo") one step of the song source (edits.History), on its tab."""
        d = self.docs[0]
        step = d.history.undo() if action == "undo" else d.history.redo()
        if step is None:
            return
        text, caret = step
        d.text = text
        self.doc_index = 0
        self.show_doc()
        caret = min(caret, len(text))
        self.editor.selection = ft.TextSelection(base_offset=caret, extent_offset=caret)
        self.update_chrome()
        self.page.update()
        await self.schedule_render()

    def caret_row_col(self, caret: int) -> tuple[int, int]:
        """Visual row and column of the caret (lines wrap between words at the editor width)."""
        columns = self.code_columns() + 1
        # one column less: if anything, wrap too early, so the popup never covers the caret's line
        return syntax.caret_row_col(self.editor.value or "", caret, columns - 1)

    def editor_width(self) -> float:
        return ((self.page.width or 1000) - 1) / 2

    async def completion_key(self, key: str) -> bool:
        """Keys for the open popup: ↑/↓ choose, Tab accepts (Enter is handled in on_edit), Esc closes."""
        if not self.ac_popup.visible:
            return False
        if key == "Tab":
            await self.accept_completion(self.ac_index)
            return True
        if key in ("Arrow Down", "Arrow Up"):
            n = len(self.ac_items)
            self.ac_index = (self.ac_index + (1 if key == "Arrow Down" else -1)) % n
            self._nav_until = time.monotonic() + 0.4
            self.draw_completions()
            self.keep_caret()                         # the field moved the caret as well: put it back
            self.page.update()
            await self.ac_list.scroll_to(offset=max(0, (self.ac_index - POPUP_ROWS + 1) * POPUP_ROW_H),
                                         duration=0)
            return True
        if key == "Escape":
            self.hide_completions()
            self.page.update()
            return True
        return False

    # ---- live preview
    async def render(self):
        """Parse and lay out the current text (off the UI thread) and redraw the preview.
        On an engine error the last good preview stays and the error is shown above it."""
        text, semis, opts, base, trial = self.text, self.transpose, dict(self.opts), self.base_dir, self.trial_meta()
        try:
            dl, title, song_notation, bar_lines = await asyncio.to_thread(self.build, text, semis, opts, base, trial)
        except Exception as err:          # keep typing even if the engine chokes on a half-written line
            self.error = f"{type(err).__name__}: {err}"
            report.remember(err)
        else:
            if text != self.text or semis != self.transpose or opts != self.opts or trial != self.trial_meta():
                return                    # stale: a newer render is on its way
            self.dl, self.error, self.song_title = dl, None, title
            self.bar_lines, self.song_view, self.song_midi, links, draft = bar_lines
            self.midi_btn.visible = bool(self.song_midi)
            self.show_links(links, draft)
            self.song_look = self.song_view
            self.show_look()
            if self.doc.kind == "chs":
                self.show_visual_editors()          # the view may have changed ({view}, or tried in Appearance)
        self.draw()
        await self.check_key()

    @staticmethod
    def build(text, transpose, opts, base_dir, trial=None):
        """Parse and lay out; `trial`, the Appearance panel's changes, goes over the song's own directives."""
        song = parse(text, transpose=transpose, base_dir=base_dir)
        song_look = {k: song.meta[k] for k in LOOK_KEYS if k in song.meta}     # the song's own, before the trial
        if song.draft_song is not None and not song.sections:   # only a chordsheet.com chart: always the grid style
            song_look[CHART_ONLY] = True
        elif not song.sections and (song.draft_pdf or song.draft_text is not None):   # only an external file ({ext})
            # a Modern Sheet PDF seen transposed is drawn from its .chs: the options of a drawn song then act on it
            song_look[EXT_ONLY] = ("pdf_song" if song.draft_pdf_song is not None else "pdf") if song.draft_pdf else "text"
            if song.draft_pdf_song is not None:      # Appearance shows the style it is redrawn in
                song_look[PDF_SONG_LOOK] = pdf_song_look(song.draft_pdf_song)
        if song.draft_pdf and (song.draft_marks or song.draft_notes):    # Appearance › Page offers to hide them
            song_look[HAS_PDF_NOTES] = True
            if song.draft_pdf_song is not None:      # transposed, redrawn: hidden unless shown (SPEC §2.2c)
                song_look[PDF_MOVED] = True
        if trial:
            song.meta.update(trial)
            if "notation" in trial:                  # over the sections' own {notation} too
                opts = {**opts, "notation": trial["notation"], "notation_force": True}
        # the source line of every bar (None for the copies made by {ref}): the preview frames the block
        # at the caret with them (block_frames)
        # a bar repeated by {ref} counts as a bar of the {ref} line (third value True), not of its original
        ref = {id(b): sec.ref_line for sec in song.sections if sec.is_ref for b in sec.bars}
        bar_lines = [(ref[id(b)], b.notation is not None, True) if id(b) in ref else (b.line, b.notation is not None, False)
                     for b in song.bars]
        draft = (library.draft_import_kind(song.draft_source), song.draft_source, song.meta.get("title", ""),
                 song.meta.get("artist") or song.meta.get("composer") or "")
        return layout(song, **opts), song.meta.get("title"), song.meta.get("notation"), \
            (bar_lines, song_look, song.midi, song.links, draft)

    def show_links(self, links, draft=None):
        """The song's {link} lines as buttons over the sheet: the label, or the site's name; the address in the
        tooltip; a tap opens it in the system's browser. Before them, for a draft whose text can be a song (a
        chordsheet.com source, chords over the words: library.draft_import_kind), "Import as a song"."""
        kind = draft[0] if draft else None
        key = ([(lk.url, lk.label) for lk in links], kind and draft)
        if key == getattr(self, "_links_key", None):
            return
        self._links_key = key
        self.song_links = list(links)
        self.draft_import = draft if kind else None
        self.links_row.controls = ([ft.TextButton(
            tooltip=tr("draft.import_tip"), on_click=lambda e: self.run(self.import_this_draft()),
            content=ft.Row(tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("file-input", ic.SMALL + 2, ft.Colors.PRIMARY), ft.Text(tr("draft.import"))]))] if kind else []) + [ft.TextButton(
            tooltip=tr("ed.link_tip", url=lk.url), on_click=lambda e, u=lk.url: self.run(self.launcher.launch_url(u)),
            content=ft.Row(tight=True, spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("external-link", ic.SMALL + 2, ft.Colors.PRIMARY),
                ft.Text(link_text(lk), max_lines=1, overflow=ft.TextOverflow.ELLIPSIS, width=None)]))
            for lk in links]

    def draw(self):
        """Redraw the preview from the last DisplayList: one canvas per page, scaled to the panel
        width (up to MAX_SCALE), with the engine error and the warnings around it."""
        if self.screen != "editor":
            return
        self.tr_label.value = f"{self.transpose:+d}" if self.transpose else "0"
        self.error_box.visible = bool(self.error)
        if self.error:
            self.error_box.content = ft.Text(tr("ed.engine_error", err=self.error),
                                             size=12, color=pal.RED)
        self.draw_warnings()
        self.update_chrome()
        if self.dl:
            pw, ph = self.dl.page_size
            width = self.page.width or 1000
            if self.show_editor and not self.fullscreen:
                width = (width - 1) / 2
            self.scale = max(0.3, min(MAX_SCALE, (width - 2 * 16 - 8) / pw))
            # full screen, whole page (SPEC §8.2): the pages down to their lowest content, the empty space over the
            # footer (and the footer) left out, so that a short song is shown bigger
            shown_h = self.dl.used_height() if self.single_mode() else ph
            if self.fullscreen:                  # SPEC §8.2: whole page or screen width; continuous: times the zoom
                self.scale = single_page_scale((pw, ph), *self.viewport())
                if self.single_mode():
                    self.scale = single_page_scale((pw, shown_h), *self.viewport())
                elif self.page_mode():
                    self.scale = self.fit_scale(self.full_fit)
                else:
                    self.follow_fit()
                    self.show_zoom()
                    self.scale *= self.zoom
            # the same metrics the layout measured with: page_shapes positions text by them
            metrics = registry(self.opts["theme"])
            # hidden notes ({pdf_notes: hide}) are not written on either: the button comes back when they are shown
            self.show_marker_button(any(o[0] == "image" for p in self.dl.pages for o in p)
                                    and self.look_value("pdf_notes") != "hide")
            self.page_views = [
                ft.Container(
                    width=pw * self.scale, height=shown_h * self.scale, bgcolor=ft.Colors.WHITE,
                    clip_behavior=ft.ClipBehavior.HARD_EDGE,
                    shadow=ft.BoxShadow(blur_radius=8, color=ft.Colors.with_opacity(0.25, ft.Colors.BLACK)),
                    content=ft.Stack([
                        cv.Canvas(shapes=page_shapes(self.dl, i, metrics, self.scale),
                                  width=pw * self.scale, height=ph * self.scale),
                        self.frame_canvas(i, pw * self.scale, ph * self.scale),
                        # chords with a piano voicing: the keyboard while the mouse is on them (SPEC §2.4c)
                        *voicing_layer(self.dl, i, metrics, self.scale,
                                       tap=not (self.fullscreen and self.page_mode())),
                        # the highlighter, while it is on: a drag on the PDF's page draws (SPEC §2.2d)
                        *self.marker_layer(self.dl, i, self.scale)]))
                for i in range(len(self.dl.pages))]
            if self.fullscreen:
                self.pages.controls = []
                self.draw_full(PAGE_GAP)
            else:
                self.viewer.content = ft.Container()
                self.pages.controls = [ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[v])
                                       for v in self.page_views]
            self._frame_key = None
            self.update_frames(redraw=False, scroll=False)
        self.page.update()

    def on_preview_scroll(self, e: ft.OnScrollEvent):
        self.preview_view = (e.pixels, e.viewport_dimension)

    # ---- the block at the caret, framed in the preview
    FRAME_COLORS = {"chords": pal.BLUE, "notes": pal.VIOLET, "xml": pal.TEAL, "ref": pal.AMBER}

    def frame_canvas(self, page: int, w: float, h: float) -> cv.Canvas:
        if page == 0:
            self.frame_canvases = []
        c = cv.Canvas(width=w, height=h)
        self.frame_canvases.append(c)
        return c

    def caret_block(self) -> tuple[str, set[int]] | None:
        """The block the caret is in, as (kind, source lines 1-based): a notes block, a {musicxml} line, or
        the rows of chords of a section."""
        if not self.show_editor or self.doc_index != 0 or self.doc.kind != "chs" or self.last_selection is None:
            return None
        text = self.text
        line = text.count("\n", 0, self.insert_caret())
        nb = notes_edit.find_block(text, line)
        if nb:
            return "notes", set(range(nb.start + 1, nb.end + 2))
        lines = text.splitlines()
        if line < len(lines) and re.match(r"\s*\{\s*musicxml\s*:", lines[line]):
            return "xml", {line + 1}
        if line < len(lines) and re.match(r"\s*\{\s*ref\s*:", lines[line]):
            return "ref", {line + 1}
        sec = chords_edit.find_section(text, line)
        if sec:
            return "chords", set(range(sec.start + 1, sec.end + 2))
        return None

    def update_frames(self, redraw: bool = True, scroll: bool = True):
        """Frame the bars of the block at the caret in the preview: a rounded, see-through box in the colour
        of the kind of block (one per row of bars), so it is clear where the editing happens."""
        if not self.dl or not getattr(self, "frame_canvases", None):
            return False
        block = self.caret_block()
        key = (block[0], min(block[1]), max(block[1])) if block else None
        if key == self._frame_key:
            return False
        self._frame_key = key
        info = getattr(self, "bar_lines", [])
        bars = set()
        if block:
            kind, lines = block
            for k, it in enumerate(info):
                if it and it[0] in lines and it[2] == (kind == "ref") and (kind != "chords" or not it[1]):
                    bars.add(k)
        rows: dict[tuple[int, float], list[float]] = {}
        for page, kind, b, _, x0, y0, x1, y1 in self.dl.hits:
            if kind == "bar" and b in bars:
                # a row with notes has its chord symbols higher up (over the notes) and more room under it
                up, down = (32, 14) if info[b][1] else (22, 16)
                r = rows.setdefault((page, round(y1, 1)), [x0, x1, y0 - down, y1 + up])
                r[0], r[1] = min(r[0], x0), max(r[1], x1)
                r[2], r[3] = min(r[2], y0 - down), max(r[3], y1 + up)
        color = self.FRAME_COLORS.get(block[0], pal.BLUE) if block else None
        H, k = self.dl.page_size[1], self.scale
        for i, c in enumerate(self.frame_canvases):
            c.shapes = [cv.Rect((x0 - 4) * k, (H - y1) * k, (x1 - x0 + 8) * k, (y1 - y0) * k,
                                border_radius=8 * k, paint=ft.Paint(color=ft.Colors.with_opacity(0.08, color),
                                                                     style=ft.PaintingStyle.FILL))
                        for (page, _), (x0, x1, y0, y1) in rows.items() if page == i] + \
                       [cv.Rect((x0 - 4) * k, (H - y1) * k, (x1 - x0 + 8) * k, (y1 - y0) * k,
                                border_radius=8 * k, paint=ft.Paint(color=ft.Colors.with_opacity(0.55, color),
                                                                     stroke_width=1.5, style=ft.PaintingStyle.STROKE))
                        for (page, _), (x0, x1, y0, y1) in rows.items() if page == i]
        if scroll and rows:
            self.reveal_frames(rows)
        if redraw:
            self.page.update()
        return True

    def reveal_frames(self, rows: dict):
        """Scroll the preview to the framed block if it is out of sight (a section further down the song)."""
        H, k = self.dl.page_size[1], self.scale
        ph = H * k + PAGE_GAP
        tops = [16 + page * ph + (H - r[3]) * k for (page, _), r in rows.items()]
        bottoms = [16 + page * ph + (H - r[2]) * k for (page, _), r in rows.items()]
        top, bottom = min(tops), max(bottoms)
        at, height = self.preview_view
        if not height:
            height = (self.page.height or 800) - 120
        if top >= at and bottom <= at + height:
            return
        target = max(0.0, top - 40)
        self.run(self.pages.scroll_to(offset=target, duration=250))

    def draw_warnings(self):
        items = [ft.Text(f"ℹ {n}", size=12, color=ft.Colors.ON_SURFACE_VARIANT) for n in self.notes]
        for w in (self.dl.warnings if self.dl else []):
            line = library.warning_line(w)
            items.append(ft.Container(
                ft.Text(f"⚠ {w}", size=12, color=pal.AMBER),
                tooltip=tr("ed.goto_line") if line else None,
                on_click=(lambda e, n=line: self.run(self.goto_line(n))) if line else None))
        self.warn_list.controls = [ft.Container(c, padding=ft.Padding.symmetric(horizontal=12, vertical=2))
                                   for c in items]
        self.warn_list.height = min(len(items), 5) * 20 + (8 if items else 0)

    async def goto_line(self, line: int):
        if self.fullscreen:
            self.set_fullscreen(False)
        if not self.show_editor:
            self.toggle_editor()
        await self.switch_tab(0)                # warnings refer to the song source
        start = library.line_offset(self.text, line)
        end = self.text.find("\n", start)
        self.editor.selection = ft.TextSelection(base_offset=start, extent_offset=len(self.text) if end < 0 else end)
        self.paint_numbers(max(0, line - 1))
        self.page.update()
        await self.editor.focus()
        await self.reveal_line(start)

    async def reveal_line(self, offset: int):
        """Scroll the source so that the row of `offset` is in view, a third of the way down."""
        row = self.caret_row_col(offset)[0]
        y = CODE_PAD + row * code_size * CODE_LINE
        await asyncio.sleep(0.05)                    # after the field's own reaction to the focus
        await self.code_view.scroll_to(offset=max(0.0, y - (self.page.height or 800) / 3), duration=250)

    # ---- options (the Appearance panel: look_panel.py)
    def sync_option_controls(self):
        self.show_look()

    def set_transpose(self, d: int):
        self.transpose += d
        self.entry_transposed(self.transpose)               # opened from a setlist: it keeps the key (SPEC §8.2d)
        self.run(self.render())

    # ---- saving
    async def upgrade_format(self, e=None):
        """Rewrite the source in the current format (the user then saves as usual)."""
        new, old, to = formats.upgrade(self.text)
        if new == self.text:
            return
        self.docs[0].history.record(self.text, new, time.monotonic(), group=False)
        self.text = new
        await self.switch_tab(0)
        self.show_doc()
        self.toast(tr("ed.upgraded", old=formats.label(old), new=formats.label(to)))
        await self.render()

    async def confirm_newer_format(self) -> bool:
        """A file in a newer format was read only in part: saving it from here may lose information."""
        fmt = formats.detect(self.text)
        if fmt.version <= formats.CURRENT:
            return True
        return await self.ask(
            tr("ed.newer_title"),
            ft.Text(tr("ed.newer_text", v=formats.label(fmt.version), current=formats.label(formats.CURRENT))),
            [(tr("cancel"), None), (tr("ed.save_anyway"), "ok")]) == "ok"

    async def save(self, e=None):
        """Save every open file with changes: the song and its MusicXML tabs (nothing if none changed)."""
        if self.screen != "editor":
            return
        if self.is_example(self.path):
            if await self.save_copy():
                await self.refresh_tabs([self.path.name])
            return
        if self.path and not self.dirty():
            return
        if not self.path:
            if await self.save_as():
                await self.refresh_tabs([self.path.name if self.path else self.name])
            return
        if not await self.confirm_newer_format():
            return
        if self.docs[0].dirty:
            self.stamp(created=library.file_created(self.path))
        try:
            self.path.write_text(self.text, encoding="utf-8")
        except OSError as err:
            self.toast(tr("ed.save_failed", err=err))
            return
        self.saved_text = self.text
        await self.refresh_tabs([self.path.name])

    async def refresh_tabs(self, saved: list[str]):
        """After saving the song: look for the MusicXML files it references now (the tabs are read
        only, there is nothing of theirs to write); each new reference gets its tab (opened right away
        if it is the first one). The song's changes are no longer painted: it is the saved text now."""
        if self.doc_index == 0:
            self.paint_source()
        had_xml = len(self.docs) > 1
        added = self.load_musicxml_docs()
        msg = tr("ed.saved", name=", ".join(saved))
        if added:
            msg += " · " + tr("tab.new_tabs", names=", ".join(added))
            if not had_xml and self.doc_index == 0:
                await self.switch_tab(1)              # the first MusicXML of the song: show it
        self.draw()
        self.toast(msg)
        self.run(self.sync_now())

    async def save_copy(self) -> bool:
        """An example is never written: its text, as edited, becomes a song of the library, with the MusicXML files
        it cites (library.import_song, never overwriting), and that copy is the open song from then on."""
        name = ft.TextField(label=tr("ed.file_name"), autofocus=True, suffix=ft.Text(library.EXT), value=self.path.stem)
        choice = await self.ask(tr("ed.save_copy_title"), ft.Column(tight=True, spacing=8, controls=[
            ft.Text(tr("ed.save_copy_text")), name,
            ft.Text(tr("lib.new_in", folder=self.place_label(self.root)), size=12, color=ft.Colors.ON_SURFACE_VARIANT)]),
            [(tr("cancel"), None), (tr("save"), "ok")])
        if choice != "ok":
            return False
        old = self.text
        self.stamp(new_file=True)
        try:
            result = library.import_song(self.root, (name.value or "").strip() or self.path.stem, self.text, self.base_dir)
            text = result.path.read_text(encoding="utf-8")
        except OSError as err:
            self.text = old
            self.show_doc()
            self.toast(tr("ed.save_failed", err=err))
            return False
        self.path, self.base_dir, self.name = result.path, result.path.parent, result.path.stem
        self.docs[0].name, self.docs[0].path = result.path.name, result.path
        self.text = self.saved_text = text                  # references to renamed MusicXML files
        self.docs = self.docs[:1]                            # their tabs: those of the copies
        self.doc_index = 0
        self.load_musicxml_docs()
        self.show_doc()
        self.cwd = self.root
        self.draw()
        return True

    async def save_as_clicked(self, e=None):
        if await self.save_as():
            await self.refresh_tabs([self.path.name if self.path else self.name])

    def stamp(self, created: datetime | None = None, new_file: bool = False):
        """Write {created}/{modified} into the song source (library.stamp), keeping the caret where it was."""
        old = self.text
        new = library.stamp(old, datetime.now(), created, new_file)
        if new == old:
            return
        self.text = new
        if self.doc_index == 0:
            sel = self.last_selection
            p = next((i for i, (a, b) in enumerate(zip(old, new)) if a != b), min(len(old), len(new)))
            shift = len(new) - len(old)

            def moved(x: int) -> int:
                return x + shift if x > p else x
            self.show_doc()
            if sel is not None:
                self.editor.selection = ft.TextSelection(base_offset=moved(sel.base_offset),
                                                         extent_offset=moved(sel.extent_offset))

    async def save_as(self, e=None) -> bool:
        """Save under a new name. Inside the library: a name dialog, saved next to the song (or in the open
        folder), so the new file is in the library and keeps the song's relative MusicXML references; the
        system dialog is a button away (*Other location…*), and the only way for files outside the library."""
        if not await self.confirm_newer_format():
            return False
        if self.is_example(self.path):
            return await self.save_copy()
        folder = self.path.parent if self.path else self.target_folder()
        if self.root and folder and folder.is_relative_to(self.root):
            name = ft.TextField(label=tr("ed.file_name"), autofocus=True, suffix=ft.Text(library.EXT),
                                value=self.path.stem if self.path else (self.song_title or self.name))
            choice = await self.ask(tr("ed.save_as"), ft.Column(tight=True, controls=[
                name, ft.Text(tr("lib.new_in", folder=self.place_label(folder)), size=12,
                              color=ft.Colors.ON_SURFACE_VARIANT)]),
                [(tr("cancel"), None), (tr("ed.other_place"), "other"), (tr("save"), "ok")])
            if choice is None:
                return False
            if choice == "ok":
                stem = (name.value or "").strip()
                if stem.lower().endswith(library.EXT):
                    stem = stem[:-len(library.EXT)]
                path = library.new_song_path(folder, stem or self.song_title or self.name)   # never overwrites
                self.stamp(new_file=True)                 # a new file: created now
                try:
                    path.write_text(self.text, encoding="utf-8")
                except OSError as err:
                    self.toast(tr("ed.save_failed", err=err))
                    return False
                self.path, self.base_dir, self.name = path, path.parent, path.stem
                self.docs[0].name, self.docs[0].path = path.name, path
                self.saved_text = self.text
                self.draw()
                self.toast(tr("ed.saved", name=path.name))
                return True
        return await self.save_as_elsewhere()

    async def save_as_elsewhere(self) -> bool:
        """Save under a new name with the system dialog (anywhere)."""
        old = self.text
        self.stamp(new_file=True)
        data = self.text.encode("utf-8")
        start = self.path.parent if self.path else self.target_folder()
        path = await self.picker.save_file(dialog_title=tr("ed.save_source"),
                                           file_name=f"{library.safe_filename(self.song_title or self.name)}.chs",
                                           initial_directory=str(start) if start else None,
                                           allowed_extensions=["chs"], src_bytes=data)
        if not path:
            self.text = old                       # cancelled: no stamp
            if self.doc_index == 0:
                self.show_doc()
            return False
        path = Path(path)
        if self.page.platform in DESKTOP:
            if path.suffix.lower() != library.EXT:
                path = path.with_suffix(library.EXT)
            try:
                path.write_bytes(data)          # desktop: the dialog only returns the path
            except OSError as err:
                self.toast(tr("ed.save_failed", err=err))
                return False
            self.path, self.base_dir = path, path.parent
        self.name = path.stem
        self.docs[0].name = path.name
        self.saved_text = self.text
        self.draw()
        self.toast(tr("ed.saved", name=path.name))
        return True

    async def delete_song(self, e=None):
        """Delete the open song after confirmation, then go back to the library."""
        if self.screen == "editor" and self.path and not self.is_example(self.path):
            await self.delete_file(self.path, self.song_title or self.name)

    async def delete_file(self, path: Path, title: str = ""):
        """Delete a song, open or not, after saying what goes with it and which setlists use it."""
        open_here = self.screen == "editor" and self.path == path
        synced = self.sync_state() is not None and self.root is not None and path.is_relative_to(self.root)
        try:
            plan = library.delete_plan(path, self.root)
        except ValueError as err:
            self.toast(tr("ed.delete_failed", err=err))
            return
        here = path.parent

        def shown(p: Path) -> str:
            return p.relative_to(here).as_posix() if p.is_relative_to(here) else str(p)

        def bullet(text: str, **kw) -> ft.Control:
            return ft.Text(f"•  {text}", **kw)

        lines: list[ft.Control] = [ft.Text(tr("ed.delete_text", title=title))]
        lines += [bullet(shown(f), weight=ft.FontWeight.W_600) for f in plan.files]
        if plan.kept:
            lines.append(ft.Text(tr("ed.delete_kept")))
            for f, why in plan.kept.items():
                if isinstance(why, list):
                    text = tr("ed.kept_shared", file=shown(f), songs=", ".join(shown(s) for s in why))
                else:
                    text = tr(f"ed.kept_{why}", file=shown(f))
                lines.append(bullet(text, color=ft.Colors.ON_SURFACE_VARIANT))
        if self.root and path.is_relative_to(self.root):
            lines += self.setlist_warning([self.rel(path)], "ed.delete_in_setlists")
        lines.append(ft.Text(tr("ed.delete_synced") if synced else tr("ed.delete_final")))
        if open_here and self.dirty():
            lines.append(ft.Text(tr("ed.delete_unsaved")))
        choice = await self.ask(tr("ed.delete_title"), ft.Column(lines, tight=True, spacing=6, scroll=ft.ScrollMode.AUTO),
                                [(tr("cancel"), None), (tr("ed.delete_confirm"), "delete")], danger=True)
        if choice != "delete":
            return
        try:
            library.delete_song(path, self.root, self.sync_state() / "trash" if synced else None)
        except (OSError, ValueError) as err:
            self.toast(tr("ed.delete_failed", err=err))
            return
        if open_here:
            self.docs, self.doc_index = [Doc("chs", "", None)], 0
            self.path = None
        self.show_library()                   # rescans and syncs: the deletion reaches the remote
        self.toast(tr("ed.deleted", name=path.name))

    async def confirm_discard(self) -> bool:
        """True if the open document can be closed: no changes, or the user saved or discarded them."""
        if not self.dirty():
            return True
        choice = await self.ask(tr("ed.unsaved_title"),
                                ft.Text(tr("ed.unsaved_text", name=self.song_title or self.name)),
                                [(tr("cancel"), None), (tr("ed.dont_save"), "discard"), (tr("save"), "save")])
        if choice == "discard":
            return True
        if choice == "save":
            await self.save()
            return not self.dirty()
        return False

    WINDOW_ECHO = 1.5                       # seconds: the window's full-screen events after we changed it ourselves

    def restore_window(self):
        """Desktop: the window opens with the size and place it had last time, maximized if it was (SPEC §8.2)."""
        box = self.settings.window
        if self.page.platform not in DESKTOP or not box:
            return
        w = self.page.window
        if "width" in box:
            w.width, w.height = box["width"], box["height"]
        if "left" in box:
            w.left, w.top = box["left"], box["top"]
        if box.get("maximized"):
            w.maximized = True
        devlog.log("window_restored", **box)
        self.page.update()

    def remember_window(self):
        """Desktop: a resized, moved, maximized or restored window is remembered, saved once it stays still a moment
        (never the full screen or a minimized window; maximized keeps the size it had before)."""
        w = self.page.window
        if self.fullscreen or w.full_screen or w.minimized:
            return
        box = dict(self.settings.window)
        if w.maximized:
            box["maximized"] = True
        else:
            box = window_box({"width": w.width, "height": w.height, "left": w.left, "top": w.top}) or box
            box.pop("maximized", None)
        if box != self.settings.window:
            self.settings.window = box
            self._window_ticket = getattr(self, "_window_ticket", 0) + 1
            self.run(self.save_window(self._window_ticket))

    async def save_window(self, ticket: int):
        await asyncio.sleep(WINDOW_SAVE_PAUSE)
        if ticket == self._window_ticket:
            devlog.log("window_saved", **self.settings.window)
            await self.save_settings()

    async def on_window_event(self, e):
        """Desktop: the window's close button is intercepted (prevent_close) to ask about unsaved
        changes first; the window is destroyed only once that is settled. The window's full screen and the app's
        follow each other (SPEC §8.2): the system may leave it on its own (Esc on macOS, the green button, ⌃⌘F),
        and then the app leaves its full screen too; if the system goes into full screen again right after the app
        left it (Esc handled twice, by the system and by the app), the window is put back."""
        if e.type in (ft.WindowEventType.LEAVE_FULL_SCREEN, ft.WindowEventType.ENTER_FULL_SCREEN):
            entered = e.type == ft.WindowEventType.ENTER_FULL_SCREEN
            ours = time.monotonic() - getattr(self, "_window_full_at", -99) < self.WINDOW_ECHO
            if not entered and self.fullscreen:
                self.set_fullscreen(False)                 # the system left it: the app follows, editor and bars back
            elif entered and not self.fullscreen and ours:
                self.page.window.full_screen = False       # a toggle that came after ours: undone
                self.page.update()
            return
        if e.type in (ft.WindowEventType.RESIZED, ft.WindowEventType.MOVED, ft.WindowEventType.MAXIMIZE,
                      ft.WindowEventType.UNMAXIMIZE):
            self.remember_window()
            return
        if e.type == ft.WindowEventType.CLOSE:
            if await self.confirm_discard():
                self._closing = True
                if self._running_syncer:
                    self._running_syncer.stop.set()      # the next start goes on from there
                await self.page.window.destroy()

    # ---- opening and importing single files
    async def open_import(self):
        """Import (SPEC §9): one window for a file or a link (ImportDialog), then the import its kind takes, into the
        open folder (the main one during a search); with External file the file copied as it is, cited by {ext}."""
        if not self.root:
            return
        picked = await ImportDialog(self.page, self.picker,
                                    link_import.link_importers(plugins.installed(self.plugins_dir()))).run()
        if not picked:
            return
        devlog.log("import", what=picked.kind, name=picked.name, external=picked.external)
        f = types.SimpleNamespace(name=picked.name, bytes=picked.data, path=str(picked.src) if picked.src else None)
        dest = self.target_folder()
        if picked.external:
            await self.import_external(picked.name, picked.data, picked.src)
        elif picked.kind == "musicxml":
            await self.import_musicxml(f, picked.src)
        elif picked.kind == "zip":
            await self.import_zip_file(f, picked.src)
        elif picked.kind == "ireal":
            await self.import_ireal(picked.text)
        elif picked.kind == "link":                    # a pasted link: its importer reads it (SPEC §9h)
            await self.import_link(picked.importer, picked.text)
        elif picked.kind == "chordsheet":
            await self.import_chordsheet(picked.text, Path(picked.name).stem)
        elif picked.kind == "chordpro":
            await self.import_chordpro(dest, picked.text, Path(picked.name).stem)
        elif picked.kind == "chords":                  # chords written over the words (SPEC §9e)
            text, stem = picked.text, Path(picked.name).stem
            await self.import_chordpro(dest, chords_over.to_chordpro(
                text, title=chords_over.heading_title(text) or stem[:1].upper() + stem[1:]), stem)
        elif picked.kind == "chs":
            await self.import_chs_file(picked.name, picked.data, picked.src)

    async def import_chs_file(self, name: str, data: bytes, src: Path | None):
        """A .chs file into the library (the open folder; the main one during a search), with the MusicXML files it
        cites, never overwriting (library.import_song); then open the copy."""
        try:
            text = data.decode("utf-8")
        except UnicodeDecodeError as err:
            self.toast(tr("ed.open_failed", name=name, err=err))
            return
        dest = self.target_folder()
        try:
            # on a phone or the web the file comes without its folder: its MusicXML cannot be copied
            result = library.import_song(dest, name, text, src.parent if src else None)
        except OSError as err:
            self.toast(tr("lib.import_chs_failed", err=err))
            return
        msg = tr("lib.imported_chs", name=result.path.name, folder=self.place_label(dest))
        if result.copied:
            msg += tr("lib.imported_xml", n=len(result.copied))
        if result.missing:
            msg += tr("lib.imported_missing", names=", ".join(result.missing))
        self.rescan()
        self.open_song(result.path)
        self.toast(msg)
        self.run(self.sync_now())

    async def import_chordpro(self, dest: Path, text: str, name: str):
        """A ChordPro file: each of its songs becomes a .chs that opens in the lyrics view (chordpro.import_text)."""
        try:
            songs, to_check = await asyncio.to_thread(chordpro.import_text, dest, text, name)
        except (OSError, ValueError) as err:
            self.toast(tr("lib.import_chs_failed", err=err))
            return
        if not songs:
            self.toast(tr("lib.import_chs_failed", err=tr("csm.none")))
            return
        self.rescan()
        if len(songs) == 1:
            self.open_song(songs[0])
        self.toast((tr("lib.imported_chs", name=songs[0].name, folder=self.place_label(dest)) if len(songs) == 1
                    else tr("lib.zip_imported", n=len(songs), folder=self.place_label(dest))) +
                   (tr("ireal.to_check", n=to_check) if to_check else ""))
        self.run(self.sync_now())

    async def import_musicxml(self, f, src: Path | None):
        """The parts of the file in a window (PartsDialog): the chords from the part that has them, the notes from the
        part chosen, or none; then the new song is written into the open folder and opened."""
        try:
            data = src.read_bytes() if src else (f.bytes or b"")
            root = await asyncio.to_thread(musicxml_in.read_root, data, f.name)
        except Exception as err:                   # noqa: BLE001  not a MusicXML file, or damaged
            self.toast(tr("mxl.bad", name=f.name, err=err))
            return
        infos = musicxml_in.parts(root)
        chords = musicxml_in.chord_part(infos)
        if chords is None and not any(p.melody for p in infos):
            self.toast(tr("mxl.nothing"))
            return
        choice = await XmlImportDialog(self.page, f.name, root, infos, chords,
                                       musicxml_in.default_notes(infos, chords)).run()
        if not choice:
            return
        dest = self.target_folder()
        try:
            path, warnings = await asyncio.to_thread(musicxml_in.import_file, dest, data, f.name, choice["notes"],
                                                     choice["bars"])
        except (OSError, ValueError) as err:
            self.toast(tr("lib.import_chs_failed", err=err))
            return
        self.rescan()
        self.open_song(path)
        self.toast(tr("lib.imported_chs", name=path.name, folder=self.place_label(dest)) +
                   (tr("ireal.to_check", n=1) if warnings else ""))
        self.run(self.sync_now())

    async def insert_musicxml(self):
        """Insert › From MusicXML (SPEC §9g): a file, then the import window (parts, bars, preview); the bars go to the
        caret as notes of the song, or as a {musicxml} line citing the file, copied next to the song if it is not
        there yet. One undo step."""
        files = await self.picker.pick_files(dialog_title=tr("mxl.choose"), with_data=True,
                                             allowed_extensions=list(musicxml_in.EXTENSIONS))
        if not files:
            return
        f = files[0]
        src = Path(f.path) if f.path and Path(f.path).exists() else None
        try:
            data = src.read_bytes() if src else (f.bytes or b"")
            root = await asyncio.to_thread(musicxml_in.read_root, data, f.name)
        except Exception as err:                   # noqa: BLE001  not a MusicXML file, or damaged
            self.toast(tr("mxl.bad", name=f.name, err=err))
            return
        infos = musicxml_in.parts(root)
        chords = musicxml_in.chord_part(infos)
        if chords is None and not any(p.melody for p in infos):
            self.toast(tr("mxl.nothing"))
            return
        choice = await XmlImportDialog(self.page, f.name, root, infos, chords, musicxml_in.default_notes(infos, chords),
                                       insert=True, keep_file=bool(self.base_dir)).run()
        if not choice:
            return
        text, caret = self.text, self.insert_caret()
        ctx = blocks.context(text, blocks.target(text, caret))
        if choice["mode"] == "file" and self.base_dir:
            try:
                name = await asyncio.to_thread(library.place_file, self.base_dir, f.name, data, src)
            except OSError as err:
                self.toast(tr("lib.import_chs_failed", err=err))
                return
            snippet = musicxml_in.reference(name, choice["bars"], musicxml_in.measure_count(root), choice["notes"],
                                            len(infos))
            block = blocks.MUSICXML_BLOCK
        else:
            notes = next((p for p in infos if p.index == choice["notes"]), None) if choice["notes"] else None
            chs = musicxml_in.to_chs(root, chords, notes, Path(f.name).stem, choice["bars"]).chs
            snippet = musicxml_in.insertion(chs, ctx.key, ctx.time, bool(ctx.section), bool(ctx.bars_after))
            # outside a section the file's own sections go in as they are
            block = blocks.MUSICXML_BLOCK if ctx.section else blocks.Block("musicxml", "file-music", [],
                                                                            lambda v, c: v["snippet"], "line")
        new, start, end = blocks.insert(text, caret, block, {"snippet": snippet})
        self.docs[0].history.record(self.text, new, time.monotonic(), group=False)
        self.text = new
        self.load_musicxml_docs()
        self.show_doc()
        self.editor.selection = ft.TextSelection(base_offset=start, extent_offset=end)
        self.update_chrome()
        self.page.update()
        await self.render()

    async def pick_draft(self):
        """The draft's file, chosen: (file, its bytes, its path if it has one), or None."""
        files = await self.picker.pick_files(dialog_title=tr("draft.choose"), with_data=True,
                                             allowed_extensions=[x.lstrip(".") for x in library.DRAFT_TYPES])
        if not files:
            return None
        f = files[0]
        src = Path(f.path) if f.path and Path(f.path).exists() else None
        try:
            return f, (src.read_bytes() if src else (f.bytes or b"")), src
        except OSError as err:
            self.toast(tr("ed.open_failed", name=f.name, err=err))
            return None

    async def import_external(self, name: str, data: bytes, src: Path | None):
        """Import with External file (SPEC §2.2c): a new song that is only the file, copied as it is next to it and
        cited by {ext}; opened in the editor, to write its header and then the song."""
        dest = self.target_folder()
        try:
            path = await asyncio.to_thread(library.new_draft, dest, name, data, src)
        except OSError as err:
            self.toast(tr("lib.import_chs_failed", err=err))
            return
        self.rescan()
        self.open_song(path)
        self.toast(tr("lib.imported_chs", name=path.name, folder=self.place_label(dest)))
        self.run(self.sync_now())

    async def insert_draft(self):
        """Insert › Draft (SPEC §2.2c): a text file, copied next to the song, cited by {ext: …} in the header
        (replacing the one there). One undo step."""
        if not self.base_dir:
            self.toast(tr("draft.save_first"))
            return
        picked = await self.pick_draft()
        if not picked:
            return
        f, data, src = picked
        try:
            name = await asyncio.to_thread(library.place_file, self.base_dir, library.draft_name(f.name), data,
                                     src if library.draft_suffix(f.name) else None)
        except OSError as err:
            self.toast(tr("lib.import_chs_failed", err=err))
            return
        text = self.text
        new, start, end = blocks.insert(text, self.insert_caret(), blocks.DRAFT_BLOCK,
                                        {"ext": name, "draft": ""})
        self.docs[0].history.record(text, new, time.monotonic(), group=False)
        self.text = new
        self.show_doc()
        self.editor.selection = ft.TextSelection(base_offset=start, extent_offset=end)
        self.update_chrome()
        self.page.update()
        await self.render()

    async def import_this_draft(self):
        """The open draft's text as a new song (SPEC §2.2c), next to the draft (in the open folder for an example):
        a chordsheet.com source as Import › From chordsheet.com, chords over the words as a .txt file; then opened.
        In the key it is shown in: the transposition of the preview goes into the new song."""
        if not self.draft_import:
            return
        kind, text, title, artist = self.draft_import
        dest = self.path.parent if self.path and self.root and not self.is_example(self.path.parent) \
            and self.path.parent.is_relative_to(self.root) else self.target_folder()
        if kind == "chordsheet":
            try:
                path, problems = await asyncio.to_thread(chordsheet_com.import_text, dest, text, title, artist, "",
                                                         self.transpose)
            except (OSError, ValueError) as err:
                self.toast(tr("lib.import_chs_failed", err=err))
                return
            self.rescan()
            self.open_song(path)
            self.toast(tr("lib.imported_chs", name=path.name, folder=self.place_label(dest)) +
                       (tr("ireal.to_check", n=1) if problems else ""))
            self.run(self.sync_now())
            return
        if kind == "chordpro":                           # ChordPro already: its chords inside the words, not moved
            pro = text
        else:
            text = chords_over.transpose_text(text, self.transpose)
            pro = chords_over.to_chordpro(text, title=title or chords_over.heading_title(text), artist=artist)
        await self.import_chordpro(dest, pro, title or "Song")

    def plugins_dir(self) -> Path | None:
        """Where the link import plugins are installed (SPEC §9h): the app's data, outside the library (not synced)."""
        data = os.environ.get("FLET_APP_STORAGE_DATA")
        return Path(data) / "plugins" if data else None

    async def import_link(self, importer: link_import.LinkImporter, link: str):
        """A pasted link (SPEC §9h): its importer reads it now (the network, once), then the import of the kind it
        gives (the same as a file of that kind); a plugin's song in the lyrics view, as a text with chords over it."""
        try:
            got = await asyncio.to_thread(importer.fetch, link)
        except (chordsheet_com.SiteError, plugins.PluginError, OSError, ValueError) as err:
            self.toast(tr("lib.import_chs_failed", err=err))
            return
        devlog.log("import link", importer=importer.id, what=got.kind, title=got.title)
        dest = self.target_folder()
        if got.kind == "ireal":
            await self.import_ireal(got.text)
        elif got.kind == "chordsheet":
            await self.import_chordsheet(got.text, got.title, got.artist, got.origin)
        elif got.kind == "chordpro":
            await self.import_chordpro(dest, got.text, got.title or "ChordPro")
        elif got.kind == "chords":
            title = got.title or chords_over.heading_title(got.text) or "Song"
            await self.import_chordpro(dest, chords_over.to_chordpro(got.text, title=title, artist=got.artist), title)
        elif got.kind == "chs":
            await self.import_chs_file(library.safe_filename(got.title or "Song") + ".chs", got.text.encode(), None)

    async def import_chordsheet(self, text: str, title: str, artist: str = "", origin: str = ""):
        """A chordsheet.com source (from a file, or read from a public link by its importer); then opened."""
        dest = self.target_folder()
        try:
            path, problems = await asyncio.to_thread(chordsheet_com.import_text, dest, text, title, artist, origin)
        except (chordsheet_com.SiteError, OSError, ValueError) as err:
            self.toast(tr("lib.import_chs_failed", err=err))
            return
        self.rescan()
        self.open_song(path)
        self.toast(tr("lib.imported_chs", name=path.name, folder=self.place_label(dest)) +
                   (tr("ireal.to_check", n=1) if problems else ""))
        self.run(self.sync_now())

    async def import_ireal(self, text: str):
        """The songs of the iReal Pro links in `text` into the open folder (ireal.import_text): one song is then
        opened, a playlist goes into a new folder."""
        dest = self.target_folder()
        try:
            result = await asyncio.to_thread(ireal.import_text, dest, text)
        except (OSError, ValueError, IndexError) as err:
            self.toast(tr("lib.import_chs_failed", err=err))
            return
        if not result.songs:
            self.toast(tr("ireal.none"))
            return
        self.rescan()
        if result.folder is None:
            self.open_song(result.songs[0])
            msg = tr("lib.imported_chs", name=result.songs[0].name, folder=self.place_label(dest))
        else:
            msg = tr("lib.zip_imported", n=len(result.songs), folder=self.place_label(result.folder))
        if result.to_check:
            msg += tr("ireal.to_check", n=result.to_check)
        self.toast(msg)
        self.run(self.sync_now())

    async def import_zip_file(self, f, src: Path | None):
        """A .zip into the open folder (library.import_zip): one song with its MusicXML (then opened), or
        several songs, e.g. an exported library, in a new folder named after the archive."""
        dest = self.target_folder()
        try:
            data = src.read_bytes() if src else (f.bytes or b"")
            result = await asyncio.to_thread(library.import_zip, dest, data, f.name, self.root)
        except library.BadZip as err:
            self.toast(tr("lib.zip_bad", name=f.name, err=err))
            return
        except OSError as err:
            self.toast(tr("lib.import_chs_failed", err=err))
            return
        self.rescan()
        if result.folder is None:
            msg = tr("lib.imported_chs", name=result.songs[0].name, folder=self.place_label(dest))
            if result.copied:
                msg += tr("lib.imported_xml", n=len(result.copied))
            if result.missing:
                msg += tr("lib.imported_missing", names=", ".join(result.missing))
            self.open_song(result.songs[0])
        else:
            msg = tr("lib.zip_imported", n=len(result.songs), folder=self.place_label(result.folder))
        self.toast(msg)
        self.run(self.sync_now())

    async def export_musicxml(self, e=None):
        """The song as MusicXML (musicxml_out.py, SPEC §9f), as shown (transposed): to open it in a notation program.
        Shared on iPad/iPhone and Android, saved elsewhere."""
        from modernsheet.musicxml_out import to_musicxml

        def make():
            song = parse(self.text, transpose=self.transpose, base_dir=self.base_dir)
            return to_musicxml(song, f"Modern Sheet {__version__}").encode("utf-8") if song.bars else None
        data = await asyncio.to_thread(make)
        if data is None:
            self.toast(tr("ed.musicxml_empty"))
            return
        name = self.export_name(".musicxml")
        if self.page.platform in (ft.PagePlatform.IOS, ft.PagePlatform.ANDROID):
            await self.share_file(ft.ShareFile.from_bytes(data, mime_type="application/vnd.recordare.musicxml+xml",
                                                          name=name))
            return
        await self.save_bytes(data, name, "musicxml", tr("ed.export_musicxml"))

    async def export_song_zip(self, e=None):
        """The song with its MusicXML files as a .zip: shared on iPad/iPhone and Android, saved elsewhere."""
        data = await asyncio.to_thread(library.song_zip, self.text, self.song_title or self.name, self.base_dir)
        name = self.export_name(".zip")
        if self.page.platform in (ft.PagePlatform.IOS, ft.PagePlatform.ANDROID):
            await self.share_file(ft.ShareFile.from_bytes(data, mime_type="application/zip", name=name))
            return
        await self.save_bytes(data, name, "zip", tr("ed.export_zip"))

    async def export_library_zip(self, e=None):
        """The whole library as a .zip (backup, or moving it to another device), through the save dialog."""
        if not self.root:
            return
        data = await asyncio.to_thread(library.library_zip, self.root)
        name = f"Modern Sheet {datetime.now():%Y-%m-%d}.zip"
        await self.save_bytes(data, name, "zip", tr("set.export_library"))

    async def export_folder_zip(self, path: Path):
        """The songs of a library folder as a .zip (library.folder_zip), through the save dialog."""
        data = await asyncio.to_thread(library.folder_zip, path)
        if data is None:
            self.toast(tr("lib.export_folder_empty"))
            return
        await self.save_bytes(data, f"{path.name}.zip", "zip", tr("lib.export_folder_title", name=path.name))

    async def save_bytes(self, data: bytes, name: str, ext: str, title: str):
        """Save a file through the system dialog (on desktop it only returns the path: we write it)."""
        path = await self.picker.save_file(dialog_title=title, file_name=name, allowed_extensions=[ext],
                                           src_bytes=data)
        if not path:
            return
        if self.page.platform in DESKTOP:
            try:
                Path(path).write_bytes(data)
            except OSError as err:
                self.toast(tr("ed.save_failed", err=err))
                return
        self.toast(tr("ed.file_saved", name=Path(path).name))

    # ---- keyboard: ⌘S / Ctrl+S, page turning (keyboard and Bluetooth pedals send arrow / page keys)
    async def on_key(self, e: ft.KeyboardEvent):
        dialog = self.note_dialog or self.chord_dialog
        if dialog:
            dialog.key(e)
            return                         # a visual editor is open: nothing reaches the song behind it
        if self.screen != "editor":
            return
        if await self.completion_key(e.key):
            return
        if e.key in (" ", "Space") and (e.ctrl or e.meta) and not e.alt and self.show_editor \
                and self.doc.kind == "chs" and self.editor_focused:
            self._ac_key = time.monotonic()       # Ctrl+Space (⌘+Space where the system leaves it): the completion
            self.complete_by_hand()
            return
        if e.key == "Escape" and self.fullscreen:
            self.set_fullscreen(False)
            return
        if e.key.upper() == "I" and (e.meta or e.ctrl) and self.screen == "editor":
            await self.insert_palette()
            return
        if e.key.upper() == "N" and (e.meta or e.ctrl) and e.shift and self.screen == "editor":
            await self.edit_notes()
            return
        if e.key.upper() == "A" and (e.meta or e.ctrl) and e.shift and self.screen == "editor":
            await self.edit_chords()
            return
        if e.key.upper() == "S" and (e.meta or e.ctrl):
            await self.save()
            return
        if self.pen_edit:
            return                         # a note being written on the PDF (SPEC §2.2d): its keys are its own
        if (e.meta or e.ctrl) and (e.key.upper() == "Z" or (e.key.upper() == "Y" and e.ctrl)):
            if self.show_editor and self.doc.kind == "chs":
                action = "redo" if e.shift or e.key.upper() == "Y" else "undo"
                # the text field may undo by itself as well (on_edit then takes over): wait for it
                self._undo_key = (action, time.monotonic())
                await asyncio.sleep(0.15)
                if self._undo_key and self._undo_key[0] == action:
                    self._undo_key = None
                    await self.undo_redo(action)
            return
        if self.editor_focused or not self.dl:
            return                         # arrows and space belong to the editor while typing
        if e.key in ("Page Down", "Arrow Right", "Arrow Down", " "):
            await self.turn_page(1)
        elif e.key in ("Page Up", "Arrow Left", "Arrow Up"):
            await self.turn_page(-1)

    # ---- PDF export (same DisplayList as on screen)
    async def export_pdf(self, e):
        if not self.dl:
            return
        data = await asyncio.to_thread(pdf_bytes, self.dl, self.pdf_source())
        name = self.export_name(".pdf")
        folder = self.settings.pdf_dir if not self.store and self.settings.pdf_dir and Path(self.settings.pdf_dir).is_dir() \
            else None
        path = await self.picker.save_file(dialog_title=tr("ed.export_pdf"), file_name=name, initial_directory=folder,
                                           allowed_extensions=["pdf"], src_bytes=data)
        if path and self.page.platform in DESKTOP:
            Path(path).write_bytes(data)          # desktop: the dialog only returns the path
        if path:
            self.toast(tr("ed.pdf_saved", name=Path(path).name))

    def pdf_source(self) -> tuple[str, str] | None:
        """The song's .chs (as in the editor) and its name, attached to its PDF if it stands by itself (SPEC §7)."""
        doc = self.docs[0] if self.docs else None
        return (doc.text, self.export_name(".chs")) if doc is not None and doc.kind == "chs" else None

    def export_name(self, ext: str) -> str:
        """File name for an exported song: the title (transposition added for a PDF)."""
        tr_part = f"_{self.transpose:+d}" if self.transpose and ext in (".pdf", ".musicxml") else ""
        return f"{library.safe_filename(self.song_title or self.name)}{tr_part}{ext}"

    async def share_pdf(self, e=None):
        """The sheet as PDF through the system share sheet (as shown: transposition and options included)."""
        if not self.dl:
            return
        data = await asyncio.to_thread(pdf_bytes, self.dl, self.pdf_source())
        await self.share_file(ft.ShareFile.from_bytes(data, mime_type="application/pdf", name=self.export_name(".pdf")))

    async def export_chs(self, e=None):
        """The .chs source (as in the editor, saved or not, as written: not transposed): shared on iPad/iPhone and
        Android, saved elsewhere, like the MusicXML."""
        if self.page.platform in (ft.PagePlatform.IOS, ft.PagePlatform.ANDROID):
            await self.share_chs()
            return
        await self.save_bytes(self.text.encode("utf-8"), self.export_name(".chs"), "chs", tr("ed.export_chs"))

    async def share_chs(self, e=None):
        """The .chs source (as in the editor, saved or not) through the system share sheet."""
        await self.share_file(ft.ShareFile.from_bytes(self.text.encode("utf-8"), mime_type="text/plain",
                                                      name=self.export_name(".chs")))

    async def share_file(self, f: ft.ShareFile):
        # on iPad the share sheet is a popover and needs a point to come from (else it fails): the share
        # button, top right
        origin = ft.Offset((self.page.width or 800) - 120, 56)
        try:
            await self.share.share_files([f], share_position_origin=origin)
        except Exception as err:                  # noqa: BLE001 — report, never crash the editor
            self.toast(tr("ed.share_failed", err=err))

    # ---- error reports
    def open_report(self, e=None):
        """The window to report a problem (report_dialog.py), with the technical data of now; the open song only if
        the user adds it."""
        p, editing = self.page, self.screen == "editor"
        screen = self.screen + (" (full screen)" if self.fullscreen else "")
        if editing:
            screen += f", view {self.view_seg.selected[0]}, editor {'open' if self.show_editor else 'closed'}"
        info = report.details(
            commit=COMMIT, platform=getattr(p.platform, "value", p.platform), system=f"{platform.system()} {platform.release()}",
            language=self.settings.language, window=f"{round(p.width or 0)} x {round(p.height or 0)}", screen=screen,
            format=formats.label(formats.detect(self.text).version) if editing else None, sync=self.settings.sync_mode)
        ReportDialog(p, self.clipboard, info, self.text if editing else None).open()

    # ---- helpers
    def run(self, coro, background: bool = False):
        """Start a coroutine. Started by an action of the user it is part of it for the veil (busy.py), unless
        `background`."""
        part = CURRENT.get() is not None and not background

        async def task():
            if part:
                async with self.busy.working():
                    await coro
            else:
                CURRENT.set(None)
                await coro
        self.page.run_task(task)

    def notice(self, msg: str, action: str | None = None, on_action=None, seconds: int = 6, error: bool = False):
        """A message at the bottom that goes by itself after `seconds` (Flutter keeps one with an action for ever
        unless told: persist=False), with **Ok** to close it at once and an optional action (Annulla, Segnala)."""
        color = ft.Colors.WHITE if error else None
        bar = ft.SnackBar(ft.Text(msg, color=color), bgcolor=pal.RED if error else None, persist=False,
                          duration=ft.Duration(seconds=seconds))

        def close(e=None):
            bar.open = False
            with contextlib.suppress(Exception):
                bar.update()

        def act(e=None):
            close()
            on_action(e)
        ok = ft.SnackBarAction(tr("ok"), on_click=close, text_color=color)
        bar.action = ok if action is None else ft.SnackBarAction(action, on_click=act, text_color=color)
        if action is not None:                       # two buttons: Ok in the message, the action as the snack bar's own
            bar.content = ft.Row(spacing=4, controls=[ft.Text(msg, color=color, expand=True),
                                                      ft.TextButton(tr("ok"), on_click=close,
                                                                    style=ft.ButtonStyle(color=color) if error else None)])
        self.page.show_dialog(bar)

        async def expire():                          # Flutter's own timer does not always run (seen in a test
            await asyncio.sleep(seconds + 0.5)       # window and live): the message goes in any case
            if bar.open:
                close()
        with contextlib.suppress(Exception):
            self.page.run_task(expire)
        return bar

    def error_caught(self, err: BaseException):
        """An error the app went on after (safety.py): a short message in red at the bottom, with Report."""
        text = str(err).strip().splitlines()[0][:120] if str(err).strip() else type(err).__name__
        self.notice(tr("err.caught", err=text), tr("rep.title") if self.report_on else None, self.open_report,
                    seconds=8, error=True)
        with contextlib.suppress(Exception):
            self.page.update()

    def toast(self, msg: str):
        self.page.show_dialog(ft.SnackBar(ft.Text(msg)))

    async def send_midi(self, auto: bool = False):
        """Send the open song's MIDI messages to the device chosen in the settings (in a thread: a
        `wait` pauses), with a short message about how it went. `auto`: on opening the song."""
        st = self.settings
        if not st.midi_port and not st.midi_aliases:
            if not auto:
                self.toast(tr("midi.choose_port"))
            return
        try:
            n, used, missing = await asyncio.to_thread(midi_out.send_song, list(self.song_midi),
                                                       st.midi_port, dict(st.midi_aliases))
        except midi_out.MidiError as err:
            self.toast(tr("midi.failed", err=err))
            return
        names = ", ".join(tr("midi.default_port") if m is None else m for m in missing)
        if missing:
            self.toast(tr("midi.partial", n=n, missing=names) if n else tr("midi.not_connected", missing=names))
        else:
            self.toast(tr("midi.sent", n=n, port=", ".join(used)))

    async def ask(self, title: str, content: ft.Control, buttons: list[tuple[str, str | None]],
                  danger: bool = False):
        """Modal dialog; returns the value of the pressed button (None for cancel).
        The last button is the main one, red if `danger`."""
        fut = asyncio.get_running_loop().create_future()

        def done(value):
            self.page.pop_dialog()
            if not fut.done():
                fut.set_result(value)

        actions = [(ft.FilledButton if i == len(buttons) - 1 else ft.TextButton)(label, on_click=lambda e, v=v: done(v))
                   for i, (label, v) in enumerate(buttons)]
        if danger:
            actions[-1].style = ft.ButtonStyle(bgcolor=ft.Colors.ERROR, color=ft.Colors.ON_ERROR)
        if not danger and buttons:                       # Enter in a text field confirms, as the main button would
            submit_on_enter(content, lambda e: done(buttons[-1][1]))
        self.page.show_dialog(ft.AlertDialog(modal=True, title=ft.Text(title), content=content, actions=actions))
        return await fut


def submit_on_enter(control, submit) -> None:
    """Every one-line text field inside `control` without its own Enter action gets `submit` (SPEC §8.2)."""
    if isinstance(control, ft.TextField):
        if not control.multiline and control.on_submit is None:
            control.on_submit = submit
        return
    for name in ("content", "controls"):
        inner = getattr(control, name, None)
        for c in inner if isinstance(inner, list) else [inner] if isinstance(inner, ft.Control) else []:
            submit_on_enter(c, submit)


async def main(page: ft.Page):
    devlog.start()                       # development only (flet run, the debugger): out/devlog/, SPEC §8.2f
    page.title = "Modern Sheet"
    if page.platform == ft.PagePlatform.WINDOWS:          # window icon while developing (flet run)
        page.window.icon = str(HERE / "assets" / "icon.ico")
    page.theme_mode = ft.ThemeMode.SYSTEM               # until the settings are read (App.apply_appearance)
    # one palette for the whole app (palette.py): Material's own colours (primary, errors…) from the same blue and red,
    # light and dark; the backgrounds are the theme's, so they follow it
    page.theme = ft.Theme(color_scheme_seed=pal.BLUE, color_scheme=ft.ColorScheme(primary=pal.BLUE, error=pal.RED,
                                                                               secondary=pal.VIOLET, tertiary=pal.TEAL,
                                                                               secondary_container=pal.GREY_LIGHT,
                                                                               outline=pal.LINE_LIGHT, outline_variant=pal.LINE_SOFT_LIGHT))
    page.dark_theme = ft.Theme(color_scheme_seed=pal.BLUE, color_scheme=ft.ColorScheme(
        primary=pal.BLUE_ON_DARK, error=pal.RED_ON_DARK, tertiary=pal.TEAL,
        secondary_container=pal.GREY_DARK, outline=pal.LINE_DARK, outline_variant=pal.LINE_SOFT_DARK))
    page.bgcolor = ft.Colors.SURFACE_CONTAINER
    page.fonts = dict(FLET_FONTS)        # same font files the engine measures with
    page.fonts[CODE_FONT] = "fonts/DejaVuSansMono.ttf"
    app = App(page)
    await app.start()


if __name__ == "__main__":
    if not os.environ.get("FLET_APP_STORAGE_DATA") and (HERE.parent / "pyproject.toml").exists():
        # started with `python src/main.py` (e.g. the VS Code debugger): use the data folder of `flet run`,
        # so settings, index and the synced library are the same and sync is not silently off
        os.environ["FLET_APP_STORAGE_DATA"] = str(HERE.parent / ".flet" / "storage" / "data")
    ft.run(main)
