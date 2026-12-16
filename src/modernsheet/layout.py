"""Layout layer: themes, chord typography, rows and bars, notation → DisplayList."""
from __future__ import annotations

import math
import random
import re
import zlib
from dataclasses import dataclass, replace

from .voicing import PAD, WHITE_H, default_pitches as default_voicing, keyboard_ops, pitches as voicing_pitches, \
    size as voicing_size

PACK_GAP = 10          # room after each chord pulled off its beat (on their beats they keep 7)
PACK_SAVING = 0.75     # a bar's chords leave their beats only if side by side they need at most this part of the room
VOICING_MODES = ("hide", "show", "all")         # {voicings}: piano keyboards on the sheet (SPEC §2.4c)
from . import fonts
from . import tab as tab_mod
from .display import DisplayList, Surface, ops_bottom
from .model import *  # noqa: F401,F403
from .musicxml import NOTE_TYPES, STEPS, Note  # noqa: F401
from .parser import HALF
from .theory import *  # noqa: F401,F403

# SMuFL code points (the music font of the theme, MS Hand by default)
SMUFL = {
    "clef": "\uE050", "sharp": "\uE262", "flat": "\uE260", "natural": "\uE261",
    "percent": "\uE500", "quarter": "\uECA5",
    "maj": "\uE873", "dim": "\uE870", "halfdim": "\uE871",
    "segno": "\uE047", "coda": "\uE048",
    "fermata": "\uE4C0", "slash": "\uE101", "diamond": "\uE0D8",
}
# characters some text fonts lack: routed to the music font
SYMBOL_SUBS = {"♩": SMUFL["quarter"], "Δ": SMUFL["maj"], "°": SMUFL["dim"],
               "♯": SMUFL["sharp"], "♭": SMUFL["flat"], "♮": SMUFL["natural"]}


SYMBOL_SCALE = {"Δ": 1.0, "°": 0.8}


LINK_INK = (0.0, 0.36, 0.75)           # a reference link in the header: a quiet blue


def outlined_text_color(color: tuple) -> tuple:
    """The label in an outlined box (grid): in the box's colour, darkened where it is light (orange, light green) so
    that it reads on white."""
    return color if label_text_color(color) == (1, 1, 1) else tuple(v * 0.55 for v in color)


def label_text_color(bg: tuple) -> tuple:
    """White on dark boxes; near-black on light ones (e.g. orange, light green), whichever reads better."""
    def lum(c):
        c = [v / 12.92 if v <= 0.03928 else ((v + 0.055) / 1.055) ** 2.4 for v in c]
        return 0.2126 * c[0] + 0.7152 * c[1] + 0.0722 * c[2]
    L = lum(bg)
    white = 1.05 / (L + 0.05)
    dark = (L + 0.05) / (lum((0.1, 0.1, 0.12)) + 0.05)
    return (1, 1, 1) if white >= 3.0 or white >= dark else (0.1, 0.1, 0.12)


def hex_rgb(h: str) -> tuple:
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


DEFAULT_LABEL_COLOR = hex_rgb("#0066CC")   # section boxes, unless configured otherwise
EVENING_INK = DEFAULT_LABEL_COLOR          # the setlist's note over the title of a song (SPEC §8.2d)

# Section-label colours when label_colors = "by_type" (all keep white text >= 4.5:1 contrast)
SECTION_PALETTE = {
    # the hues of the app's palette (src/palette.py), light enough to stand out, dark enough for white text (>= 3.5:1)
    "verse": "#3B7DD8",        # blue
    "chorus": "#C8463F",       # red
    "bridge": "#23887C",       # teal
    "instrumental": "#B8741A", # amber (also solo, interlude)
    "frame": "#6B7385",        # slate (intro, outro, coda, ending)
}
SECTION_KIND_GROUP = {
    "verse": "verse", "strofa": "verse",
    "chorus": "chorus", "ritornello": "chorus", "refrain": "chorus",
    "bridge": "bridge", "inciso": "bridge", "prechorus": "bridge", "pre_chorus": "bridge",
    "instrumental": "instrumental", "solo": "instrumental", "assolo": "instrumental",
    "interlude": "instrumental", "interludio": "instrumental",
    "intro": "frame", "outro": "frame", "coda": "frame", "ending": "frame", "finale": "frame",
}


@dataclass
class Theme:
    name: str
    text: str            # lyrics, header, footer
    title: str
    chord: str
    label: str
    note: str            # italic-ish notes
    music: str           # font for clef / accidentals / time signatures
    smufl: bool          # music font uses SMuFL code points
    smufl_font: str = "Hand"    # staff glyphs, signs and notes (SMuFL), in every theme
    time_digits: float = 0.52   # time signature digits, × staff height: MS Hand's are twice the SMuFL size
    symbol_scale: float = 1.0   # SMuFL symbols in text (♩ of the tempo, Δ …), × SYMBOL_SCALE (tuned on MS Hand)
    ink: tuple = (0.06, 0.06, 0.06)
    staff_lines: tuple = (0.72, 0.72, 0.72)
    staff_ink: tuple = (0.55, 0.55, 0.55)
    lyric_ink: tuple = (0.2, 0.2, 0.2)
    grey: tuple = (0.45, 0.45, 0.45)
    accent: tuple = (0.33, 0.29, 0.72)
    boxed_labels: bool = True       # section label in a filled rounded box, white text
    bold_chords: bool = False       # embolden chord symbols by stroking the outline
    bold_stroke: float = 0.045      # outline width as a fraction of the font size
    superscript: bool = False       # chord extensions raised and smaller
    centered_title: bool = False
    title_size: float = 20
    chord_size: float = 13.5
    chord_fit_size: float = 11      # below this a crowded bar takes more grid slots
    chord_min_size: float = 9
    lyric_size: float = 8.6
    label_size: float = 10.5
    staff_line_width: float = 0.6
    barline_width: float = 0.9
    staff: bool = True              # False (grid): no staff, clef, key or time signature: bars are cells of chords
    outlined_labels: bool = False   # section label in a box drawn with a line, text in ink (grid)
    upper_title: bool = False       # the title in capitals (grid)
    label_gap_cut: float = 0        # less room between a section's label and its first row, when that row has
                                    # nothing above its chords (annotations, endings, signs): grid
    compact_header: bool = False    # the header closer to the top, its details on one line "Key - 4/4 - ♩ = 96" (grid)
    chord_scale: float = 1.0        # the style's own sizes at 100 %: chords (and their room) × this, row spacing ×
    row_scale: float = 1.0          # row_scale (grid: what was 150 % and 80 % before 0.90, SPEC §4)


def theme_with_font(theme: str, font: str = "") -> "Theme":
    """A theme with one of its fonts (fonts.THEME_FONTS): the faces of the theme replaced by those of the font."""
    return replace(THEMES[theme], **fonts.FACES.get((theme, fonts.font_choice(theme, font)), {}))


THEMES = {
    "clean": Theme("clean", text="Sans", title="SansB", chord="SansB", label="SansB", note="SansI",
                   music="Sym", smufl=False, accent=DEFAULT_LABEL_COLOR),
    "realbook": Theme("realbook", text="HandScript", title="HandScript", chord="HandScript", label="HandScript",
                      note="HandScript", music="Hand", smufl=True,
                      staff_lines=(0.62, 0.62, 0.62), staff_ink=(0.42, 0.42, 0.42), accent=DEFAULT_LABEL_COLOR,
                      boxed_labels=True, bold_chords=True, superscript=True, centered_title=False, title_size=26,
                      chord_size=17, chord_fit_size=13, chord_min_size=11, lyric_size=9.5, label_size=13,
                      staff_line_width=0.75, barline_width=1.2),
    # a grid of chords in rows of cells, without staff (SPEC §4, "Griglia"): the layout of a chord chart such as
    # chordsheet.com's, with fonts of our own; always the chords view (Layout.__init__)
    "grid": Theme("grid", text="Sans", title="BrushText", chord="BrushText", label="Sans", note="Sans",
                  music="Hand", smufl=True, staff=False, boxed_labels=False, outlined_labels=True, upper_title=True, compact_header=True, label_gap_cut=10,
                  ink=(0.05, 0.05, 0.05), staff_ink=(0.12, 0.12, 0.12), accent=DEFAULT_LABEL_COLOR,
                  superscript=True, centered_title=True, title_size=21, chord_size=19, chord_fit_size=14,
                  chord_min_size=11, lyric_size=9.5, label_size=11, barline_width=1.0, chord_scale=1.5, row_scale=0.8),
}

# Jazz chord-symbol spelling (option --chord-symbols jazz)
# (applied to the standard spelling: theory.normalize_quality runs first)
JAZZ_SUBS = [(r"^maj", "Δ"), (r"^m7b5", "ø7"), (r"^dim", "°"), (r"^aug", "+"), (r"^m(?!aj)", "-")]


@dataclass
class Style:
    margin: float = 42
    staff_space: float = 5.6
    row_height: float = 62
    section_height: float = 26


def natural_count(sig: int, prev: int | None) -> int:
    """How many naturals cancel the previous key signature at a key change: all of the old signs
    when the new key is C or changes between sharps and flats, else only those the new key drops
    (from 3 flats to 1 flat: 2 naturals)."""
    if not prev:
        return 0
    if sig == 0 or (prev > 0) != (sig > 0):
        return abs(prev)
    return max(0, abs(prev) - abs(sig))


PAGE_SIZES = {"a4": (595.2755905511812, 841.8897637795277), "letter": (612.0, 792.0)}


class Layout:
    """Layout layer: places everything on pages and records it as a DisplayList.
    It draws on a recording Surface, so it needs no rendering library."""

    def __init__(self, song: Song, *, bars_per_line: int = 4, bar_width: str = "uniform", row_spacing="normal",
                 notation: str = "staff", notation_force: bool = False,
                 paper: str = "A4", theme: str = "realbook", chord_symbols: str = "text",
                 note_names: str = "letters", label_colors: str = "theme", style: Style | None = None,
                 staff_size: float = 100, chord_size: float = 100, lyric_size: float = 100,
                 note_size: float = 100, view_force: bool = False, page: tuple[float, float] | None = None,
                 columns: int | str = "auto", chords: str = "auto", font: str = "", voicings: str = "auto",
                 evening_note: str = ""):
        self.font = fonts.font_choice(theme, font)        # one of the theme's fonts (SPEC §4)
        self.evening_note = evening_note                   # the setlist's note for this song (SPEC §8.2d): over the title
        self.font_asked = font                             # as asked: a draft's chart picks it among its own
        self.metrics = fonts.registry(theme, self.font)
        self.theme_name = theme
        self.columns_option = columns            # the lyrics view only (SPEC §4.9): auto, the song's {columns}
        self.chords_option = chords              # the lyrics view only: show, or hide them (for singers)
        self.song = song
        # piano voicings on the sheet (SPEC §2.4c): hide, show (the written ones), all (each chord the first time);
        # the option (CLI) over the song's {voicings}, hidden by default
        self.voicings_mode = voicings if voicings in VOICING_MODES else song.meta.get("voicings", "hide")
        self.printed = self.plan_voicings()
        self.voicing_base: float | None = None     # in a row being drawn: the bottom of its keyboards' lane
        self.voicing_next = 0.0                    # and where the next keyboard may start
        # sizes as percentages of the theme's (the app's Aspect panel, SPEC §4.2): staff and notes, chord
        # symbols, lyrics, annotations and {text} lines; each kept between 50 % and 200 %
        # a song's own {staff_size} … win over the options (the app's preferences), unless view_force: the
        # reader's choice in the Aspect panel, which wins over everything (as notation_force does)
        given = {"staff": staff_size, "chord": chord_size, "lyric": lyric_size, "note": note_size}
        k = {n: max(0.5, min(2.0, float(v if view_force else song.meta.get(f"{n}_size", v)) / 100))
             for n, v in given.items()}
        self.size_factors = k                              # the sizes in force, for a draft's chart
        base, th = style or Style(), theme_with_font(theme, self.font)
        if not th.staff and type(self) is Layout:        # a style without staff is always the grid of chords
            song = chord_grid(song)
            self.song = song
        kc = k["chord"] * th.chord_scale                   # the style's own chord size at 100 % (grid)
        self.th = replace(th, chord_size=th.chord_size * kc, chord_fit_size=th.chord_fit_size * kc,
                          chord_min_size=th.chord_min_size * kc, lyric_size=th.lyric_size * k["lyric"])
        # rows grow (or shrink) with what they hold, so bigger chords and lyrics never touch the next row
        self.st = replace(base, staff_space=base.staff_space * k["staff"],
                          row_height=base.row_height + 4 * base.staff_space * (k["staff"] - 1)
                          + th.chord_size * (kc - 1) + 1.3 * th.lyric_size * (k["lyric"] - 1)
                          - (0 if th.staff else 10))          # grid: rows of cells, closer than staves
        # the guitar tablature follows the staff: its line spacing (and with it the fret numbers and the rhythm
        # under them) and its gap from the staff
        self.TAB_SP = Layout.TAB_SP * k["staff"]
        self.TAB_GAP = Layout.TAB_GAP * k["staff"]
        self.NOTE_SIZE = Layout.NOTE_SIZE * k["note"]
        self.TEXT_SIZE = Layout.TEXT_SIZE * k["note"]
        self.TEXT_LEAD = Layout.TEXT_LEAD * k["note"]
        self.chord_symbols = chord_symbols
        self.note_names = note_names              # letters (C D E) | italian (Do Re Mi): display only
        self.label_colors = song.meta.get("label_colors", label_colors)   # theme | by_type | #RRGGBB
        self.bpl_default = bars_per_line
        self.bar_width = song.meta.get("bar_width", bar_width)
        if self.bar_width not in ("uniform", "fit"):
            song.warnings.append(f"bar_width '{self.bar_width}' unknown, using 'uniform'")
            self.bar_width = "uniform"
        self.song_bar_width = self.bar_width      # sections may override it ({bar_width} inside a section)
        # space between rows: the song's {row_spacing}, else the option; scales the free space under each staff
        self.row_spacing_asked = row_spacing_factor(row_spacing if view_force else song.meta.get("row_spacing", row_spacing)) or \
            row_spacing_factor(row_spacing) or 1.0
        self.row_spacing = self.row_spacing_asked * th.row_scale     # the style's own spacing at 100 % (grid)
        # notated bars: staff, staff + guitar tablature, or tablature only (song's {notation}, else the option)
        # notation_force: the viewer's own choice (the app's switch over the sheet) beats song and sections
        self.notation_force = notation_force
        self.song_notation = notation if notation_force else song.meta.get("notation", notation)
        if self.song_notation not in NOTATIONS:
            song.warnings.append(f"notation '{self.song_notation}' unknown, using 'staff'")
            self.song_notation = "staff"
        self.notation_mode = self.song_notation
        self.tuning = tab_mod.parse_tuning(song.meta.get("tuning", "standard")) or tab_mod.STANDARD
        self.tab_n = len(self.tuning)
        self.TAB_H = (self.tab_n - 1) * self.TAB_SP        # as many lines as strings
        if any(self.section_notation(s) != "staff" for s in song.sections):
            self.assign_tab()
        # page: a page of another size, larger than the paper, which the layouts of layout_fitted then shrink to it
        self.page_w, self.page_h = page or PAGE_SIZES.get(paper.lower(), PAGE_SIZES["a4"])
        self.c = Surface((self.page_w, self.page_h), self.metrics)
        self.bar_index = {id(b): i for i, b in enumerate(song.bars)}
        self.c.setTitle(song.meta.get("title", "Chord sheet"))
        self.c.setAuthor(song.meta.get("artist", ""))
        self.page = 1
        self.y = self.page_h - self.st.margin
        self.SP = self.st.staff_space
        self.STAFF_H = 4 * self.SP
        self._cmaps = {}
        self.pending_ties = {}
        self.volta_carry = None
        self.tie_carry = False             # a [C~] tie continues on the next row
        self.cur_mid = 0.0
        self.cur_row_lyrics = False
        self.cur_row = []
        self.row_events = []

    # -- text with per-character font fallback ----------------------------------
    def mf(self, glyphs: str) -> str:
        """The music font for these SMuFL glyphs: the theme's, or MS Hand when it lacks one (MuseJazz has no Δ)."""
        font = self.th.smufl_font
        return font if all(self.covers(font, ch) for ch in glyphs) else "Hand"

    def covers(self, font, ch):
        if font not in self._cmaps:
            self._cmaps[font] = set(self.metrics.getFont(font).face.charToGlyph)
        return ord(ch) in self._cmaps[font]

    def runs(self, text, font):
        """Split text into (string, font, scale) runs the fonts can actually draw."""
        out = []
        for ch in text:
            if self.covers(font, ch):
                f, s, g = font, 1.0, ch
            elif self.th.smufl and ch in SYMBOL_SUBS:
                f, g = self.mf(SYMBOL_SUBS[ch]), SYMBOL_SUBS[ch]
                s = SYMBOL_SCALE.get(ch, 1.6) * (self.th.symbol_scale if f == self.th.smufl_font else 1.0)
            elif ch in "♭♯♮♩":
                f, s, g = "Sym", 1.15, ch
            else:
                f, s, g = "Sans", 0.9, ch
            if out and out[-1][1] == f and out[-1][2] == s:
                out[-1][0] += g
            else:
                out.append([g, f, s])
        return out

    MARK = "=="                     # ==words== in lyrics and {text} lines: highlighted (SPEC §2.4d); never printed

    def text_width(self, text, font, size):
        text = text.replace(self.MARK, "")
        return sum(self.metrics.stringWidth(g, f, size * s) for g, f, s in self.runs(text, font))

    hl_open = False                 # inside ==…== : a highlight started in an earlier syllable of the row or line
    _marks = False                  # set by words(): only lyrics and {text} lines read the marks

    def words(self, x, y, text, font, size, color=None):
        """Lyrics and {text} lines: text() with the ==highlight== marks read (chords and the rest never are)."""
        self._marks = True
        try:
            return self.text(x, y, text, font, size, color)
        finally:
            self._marks = False

    def text(self, x, y, text, font, size, color=None, bold=False):
        """Draw text with font fallback. bold=True strokes the outline (fill+stroke render
        mode) to embolden fonts that have no bold weight, such as MS Hand Script.
        ==…== marks highlighted words (SPEC §2.4d): the marks are not drawn, the words get the annotations' highlighter
        stroke; a mark left open goes on in the next text drawn (the next syllables), until the row resets hl_open."""
        if not self._marks:
            return self._text(x, y, text, font, size, color, bold)
        if self.MARK in text:
            parts = text.split(self.MARK)
            for i, part in enumerate(parts):
                if i:
                    self.hl_open = not self.hl_open
                if not part:
                    continue
                if self.hl_open and part.strip():
                    lead = self.text_width(part[:len(part) - len(part.lstrip())], font, size)
                    w = self.text_width(part.strip(), font, size)
                    seed = zlib.crc32(f"{part}|{x:.0f}|{y:.0f}".encode())
                    self.highlighter(x + lead - size * 0.22, x + lead + w + size * 0.12, y - size * 0.24, y + size * 0.8,
                                     random.Random(seed))
                x = self._text(x, y, part, font, size, color, bold)
            return x
        if self.hl_open and text.strip():                # a syllable inside an open highlight
            seed = zlib.crc32(f"{text}|{x:.0f}|{y:.0f}".encode())
            lead = self.text_width(text[:len(text) - len(text.lstrip())], font, size)
            self.highlighter(x + lead - size * 0.22, x + lead + self.text_width(text.strip(), font, size) + size * 0.12,
                             y - size * 0.24, y + size * 0.8, random.Random(seed))
        return self._text(x, y, text, font, size, color, bold)

    def _text(self, x, y, text, font, size, color=None, bold=False):
        color = color or self.th.ink
        c = self.c
        c.saveState()
        c.setFillColorRGB(*color)
        c.setStrokeColorRGB(*color)
        c.setLineJoin(1)
        for g, f, s in self.runs(text, font):
            t = c.beginText(x, y)
            t.setFont(f, size * s)
            if bold:
                c.setLineWidth(size * s * self.th.bold_stroke)
                t.setTextRenderMode(2)
            t.textOut(g)
            c.drawText(t)
            x += self.metrics.stringWidth(g, f, size * s)
        c.restoreState()
        return x

    def fit(self, text, font, size, room):
        if self.text_width(text, font, size) <= room:
            return text
        while text and self.text_width(text.rstrip() + "…", font, size) > room:
            text = text[:-1]
        return text.rstrip() + "…"

    # -- chord symbols -------------------------------------------------------------
    def chord_runs(self, chord):
        """(text, scale, rise) runs: root full size, extensions raised and smaller (realbook)."""
        if chord == "/":                     # a stop: no chord (a "/" on the staff is a beat slash, [%])
            return [("N.C.", 0.8, 0.0)]
        m = CHORD_RE.match(chord)
        if not m:
            return [(pretty_chord(chord), 1.0, 0.0)]
        root, quality, bass = m.groups()
        quality = normalize_quality(quality)        # equivalent spellings shown one way (Maj7 = maj7, - = m…)
        if self.chord_symbols == "jazz":
            for pat, rep in JAZZ_SUBS:
                new = re.sub(pat, rep, quality)
                if new != quality:
                    quality = new
                    break
        sup = self.th.superscript
        acc = lambda a: a.replace("b", "♭").replace("#", "♯")
        runs = [(note_name(root[0], self.note_names), 1.0, 0.0)]
        if len(root) > 1:
            runs.append((acc(root[1]), 0.72 if sup else 1.0, 0.3 if sup else 0.0))
        if quality:
            q = re.sub(r"b(?=\d)", "♭", quality).replace("#", "♯")
            if sup and q.startswith("-"):
                runs.append(("-", 1.0, 0.0))
                q = q[1:]
            elif sup and re.match(r"m(?!a)", q):     # minor 'm' stays on the line, extensions go up
                runs.append(("m", 0.8, 0.0))
                q = q[1:]
            if q:
                runs.append((q, 0.62 if sup else 1.0, 0.36 if sup else 0.0))
        if bass:
            runs.append(("/" + note_name(bass[0], self.note_names), 0.85 if sup else 1.0, 0.0))
            if len(bass) > 1:
                runs.append((acc(bass[1]), 0.62 if sup else 1.0, 0.25 if sup else 0.0))
        return runs

    def key_text(self, key: str) -> str:
        """A key as printed: "Key E♭", "Key Gm", or with Italian names "Key Mi♭", "Key Solm"."""
        m = KEY_RE.match(key or "")
        if not m:
            return pretty_chord(f"Key {key}")
        root, minor = m.groups()
        acc = root[1:].replace("b", "♭").replace("#", "♯")
        return f"Key {note_name(root[0], self.note_names)}{acc}{minor}"

    def chord_width(self, chord, size):
        return sum(self.text_width(t, self.th.chord, size * sc) for t, sc, _ in self.chord_runs(chord))

    def draw_chord(self, x, y, chord, size):
        for t, sc, rise in self.chord_runs(chord):
            x = self.text(x, y + rise * size, t, self.th.chord, size * sc, bold=self.th.bold_chords)
        return x

    # -- chord marks: optional (C), push <C, diamond --------------------------------
    PUSH_SCALE = 0.62
    DIAMOND_SCALE = 1.45

    def push_text(self, e) -> str:
        return "<" * e.push

    def event_width(self, e, size) -> float:
        """Width of a chord with its marks: push before it, parentheses around, diamond after."""
        w = self.chord_width(e.chord, size)
        if e.push:
            w += self.text_width(self.push_text(e), self.th.chord, size * self.PUSH_SCALE) + 1.5
        if e.optional:
            w += self.text_width("()", self.th.chord, size)
        if e.diamond:
            w += self.metrics.stringWidth(SMUFL["diamond"], self.mf(SMUFL["diamond"]), self.STAFF_H * self.DIAMOND_SCALE) + 3
        return w

    PRINT_K = 0.62                  # a keyboard on the sheet, against the one the app shows over a chord

    def plan_voicings(self) -> dict[int, tuple]:
        """The chords whose keyboard goes on the sheet (id of the event → the hands' notes), in the song's order:
        "show" the written voicings, "all" every chord too, but only the first time that chord with that voicing
        comes (a C7 once, a C7 with its own $left/$right once more)."""
        if self.voicings_mode not in ("show", "all"):
            return {}
        out, seen = {}, set()
        for b in self.song.bars:
            for e in b.events:
                if not e.chord or e.symbol:
                    continue
                written = bool(e.left or e.right)
                if self.voicings_mode == "show" and not written:
                    continue
                hands = voicing_pitches(e.chord, list(e.left), list(e.right)) if written else default_voicing(e.chord)
                if not hands:
                    continue
                key = (e.chord, tuple(hands[0]), tuple(hands[1]))
                if self.voicings_mode == "all" and key in seen:
                    continue
                seen.add(key)
                out[id(e)] = hands
        return out

    def voicing_room(self, row) -> float:
        """The lane on top of a row for the keyboards printed over its chords (none without them)."""
        if not any(id(e) in self.printed for b in row for e in b.events):
            return 0.0
        return (WHITE_H + 2 * PAD) * self.PRINT_K + 4

    def voicing(self, e, name, x0, y0, x1, y1):
        """A chord's piano voicing (SPEC §2.4c), the written one or the chord's notes: the keyboard over the chord's box, inside the page (under the chord
        when there is no room above), kept in DisplayList.voicings for the app; nothing drawn on the page."""
        left, right = getattr(e, "left", ()), getattr(e, "right", ())
        # without $left/$right: the chord's notes from the root up, right hand only (0.78)
        hands = voicing_pitches(name, list(left), list(right)) if (left or right) else default_voicing(name)
        if not hands:
            return
        w, h = voicing_size(*hands)
        dx = self.c.dx
        kx = min(max(2.0, (x0 + x1) / 2 + dx - w / 2), self.page_w + dx - w - 2)
        ky = y1 + 2 if y1 + 2 + h <= self.page_h - 2 else y0 - 2 - h
        self.c.dl.voicings.append((len(self.c.dl.pages) - 1, x0 + dx, y0, x1 + dx, y1,
                                   keyboard_ops(*hands, kx, ky)))
        printed = self.printed.get(id(e))
        if printed and self.voicing_base is not None:
            # on the sheet: in the row's top lane, from the chord on, never over the keyboard before it
            pw_, _ = voicing_size(*printed, self.PRINT_K)
            px = min(max(x0, self.voicing_next), self.page_w - self.st.margin - pw_)
            for o in keyboard_ops(*printed, px, self.voicing_base, self.PRINT_K):
                self.c._add(o)
            self.voicing_next = px + pw_ + 3

    def draw_event(self, x, y, e, size) -> float:
        """Draw the chord and its marks from x (baseline y); returns the right edge."""
        x_start = x
        x = self._draw_event(x, y, e, size)
        if e.chord and not e.symbol:
            self.voicing(e, e.chord, x_start, y - size * 0.3, x, y + size * 0.9)
        return x

    def _draw_event(self, x, y, e, size) -> float:
        th = self.th
        if e.push:
            x = self.text(x, y + size * 0.3, self.push_text(e), th.chord, size * self.PUSH_SCALE,
                          bold=th.bold_chords) + 1.5
        if e.optional:
            x = self.text(x, y, "(", th.chord, size, bold=th.bold_chords)
        x = self.draw_chord(x, y, e.chord, size)
        if e.optional:
            x = self.text(x, y, ")", th.chord, size, bold=th.bold_chords)
        if e.diamond:
            x += 3
            self.c.setFillColorRGB(*th.ink)
            size_d = self.STAFF_H * self.DIAMOND_SCALE
            self.c.setFont(self.mf(SMUFL["diamond"]), size_d)
            g = SMUFL["diamond"]
            self.c.drawString(x, self.cur_mid - 0.1 * size_d, g)
            x += self.metrics.stringWidth(g, self.mf(g), size_d)
        return x

    # -- page furniture ----------------------------------------------------------
    def header(self):
        """Song header: drawn on the first page only; later pages carry just score and footer."""
        m, th, L, R = self.song.meta, self.th, self.st.margin, self.page_w - self.st.margin
        title = m.get("title", "Untitled")
        if th.upper_title:
            title = title.upper()
        title_base = self.y - th.title_size * 0.85 + (12 if th.compact_header else 0)   # grid: less room on top
        if self.evening_note:                    # the setlist's note for the evening, over the title, as an annotation
            size = self.EVENING_SIZE
            base = title_base + th.title_size * 0.95 + 4
            text = self.fit(self.evening_note, th.note, size, R - L)
            x = (self.page_w - self.text_width(text, th.note, size)) / 2 if th.centered_title else L
            self.highlighter(x - size * 0.28, x + self.text_width(text, th.note, size) + size * 0.3,
                             base - size * 0.24, base + size * 0.8, random.Random(zlib.crc32(text.encode())))
            self.text(x, base, text, th.note, size, EVENING_INK)
        if th.centered_title:
            w = self.text_width(title, th.title, th.title_size)
            self.text((self.page_w - w) / 2, title_base, title, th.title, th.title_size)
            sub_base = title_base - (17 if th.compact_header else 20)
            info_base = sub_base
        else:
            self.text(L, title_base, title, th.title, th.title_size, bold=th.bold_chords)
            sub_base = title_base - 16
            info_base = title_base
        sub = " - ".join(v for v in (m.get("subtitle"), m.get("artist") or m.get("composer")) if v)
        self.text(L, sub_base, sub, th.text, 9.5, th.grey)
        # {link: … $pdf}: under the subtitle (in its place if there is none), one per line, clickable (SPEC §2.2)
        y = sub_base + (12 if not sub else 0)
        for link in (lk for lk in self.song.links if lk.pdf):
            y -= 12
            text = "\u2197 " + self.fit(link.text, th.text, 8.5, (R - L) * 0.6)
            end = self.text(L, y, text, th.text, 8.5, LINK_INK)
            self.c.linkURL(link.url, (L, y - 2.5, end, y + 8))
            sub_base = min(sub_base, y)
        sep = "   " if th.smufl else "   ·   "
        second = [m["time"]] + ([f"♩ = {m['tempo']}"] if m.get("tempo") else [])
        if m.get("capo"):
            second.append(f"Capo {m['capo']}")
        # the key only if it is written: without a {key} the engine reads in C, which the song never said (SPEC §4.1)
        lines = ([self.key_text(m['key'])] if self.song.key_written else []) + [sep.join(second)]
        if th.compact_header:                     # grid: one line, "Key C - 4/4 - ♩ = 96 - Capo 2"
            lines = [" - ".join(lines[:-1] + second)]
        for i, ln in enumerate(lines):
            self.text(R - self.text_width(ln, th.text, 10), info_base - i * 14, ln, th.text, 10, th.grey)
        line_y = min(sub_base, info_base - 14 * (len(lines) - 1)) - (7 if th.compact_header else 10)
        if not th.compact_header:
            line_y = min(line_y, info_base - 24)
        self.c.setStrokeColorRGB(0.8, 0.8, 0.8)
        self.c.setLineWidth(0.6)
        self.c.line(L, line_y, R, line_y)
        self.y = line_y - (10 if th.compact_header else 14)

    # -- an external file (SPEC §2.2c): the text or pages of the file the song is in, before the .chs being written ----
    DRAFT_SIZE = 10.5                   # the draft's text, at most: smaller (down to DRAFT_MIN) so its lines fit
    DRAFT_MIN = 7.0
    DRAFT_INK = (0.957, 0.357, 0.412)   # the ribbon: the app's red (#F45B69, src/palette.py), as its report button

    native_from = 0                     # the first page of sections written after an external file: these have the ribbon

    def start(self):
        """The header; then, for an external text file ({ext: file.txt}), its text on pages of its own, and the
        song's sections from the page after the last of them, each page of these with the "draft" ribbon (the .chs
        being written, from 0.107; the file's pages have none). A PDF file ({ext: file.pdf}) instead: its
        pages, each filling one of ours, without the header."""
        if self.song.draft_pdf_song is not None:      # a Modern Sheet PDF seen transposed: its song, not its pages
            self.draft_song_pages()
            return
        if self.song.draft_pdf:
            self.draft_pdf_pages()
            return
        if self.song.draft_song is not None:
            self.draft_grid_pages()
            return
        self.header()
        text = self.song.draft_text
        if text is None:
            return
        lines = text.expandtabs(8).replace("\r\n", "\n").replace("\r", "\n").rstrip("\n").split("\n")
        L, R = self.st.margin, self.page_w - self.st.margin
        per_char = self.text_width("M", "Mono", 1000) / 1000           # monospaced: one width for every character
        longest = max((len(ln.rstrip()) for ln in lines), default=0)
        size = max(self.DRAFT_MIN, min(self.DRAFT_SIZE, (R - L) / max(longest * per_char, 1)))
        fits = max(int((R - L) / (per_char * size)), 1)
        lead = size * 1.3
        for ln in lines:
            ln = ln.rstrip()
            parts = [ln[i:i + fits] for i in range(0, len(ln), fits)] or [""]   # a longer line goes on below
            for part in parts:
                if self.y - lead < self.st.margin:
                    self.footer()
                    self.c.showPage()
                    self.page += 1
                    self.y = self.page_h - self.st.margin
                self.y -= lead
                if part:
                    self.text(L, self.y + lead * 0.25, part, "Mono", size, self.th.ink)
        self.go_native()

    def go_native(self):
        """After an external file's pages: the sections, if any, from the next page, with the ribbon."""
        if self.song.sections:
            self.footer()
            self.bare = False
            self.c.showPage()
            self.page += 1
            self.y = self.page_h - self.st.margin
            self.native_from = self.page

    bare = False                        # drawing a draft's PDF pages: no footer

    def draft_pdf_pages(self):
        """The pages of an external PDF (pdf_pages), each scaled to fit one of ours, on top; where PDFs
        cannot be drawn (or this one cannot be read), a page with the header saying so. Then the sections, from the
        page after."""
        from . import pdf_pages
        from .i18n import tr
        path = self.song.draft_pdf
        try:
            sizes = pdf_pages.sizes(path)
            problem = "" if sizes else tr("draft.pdf_unsupported")
        except OSError:
            sizes, problem = None, tr("draft.pdf_unreadable")
        W, H = self.page_w, self.page_h
        if problem:
            self.header()
            self.c.setFillColorRGB(*self.th.grey)
            self.c.setFont(self.th.text, 12)
            self.c.drawCentredString(W / 2, (self.y + self.st.margin) / 2, problem)
            sizes = [None]
        self.bare = not problem
        for i, size in enumerate(sizes):
            if size is not None:
                if i:
                    self.footer()
                    self.c.showPage()
                    self.page += 1
                k = min(W / size[0], H / size[1])
                w, h = size[0] * k, size[1] * k
                self.c.drawPdfPage((W - w) / 2, H - h, w, h, path, i)
                self.draft_marks_on((W - w) / 2, H, w, i)
        self.y = self.st.margin                             # the page is full
        self.go_native()

    def draft_marks_on(self, left, top, width, index):
        """The white marker's strokes, the highlighter strokes, the lines written by hand and the pen's notes of the PDF's page `index` (SPEC §2.2d) over it: their points
        are thousandths of the page's width from its top left corner."""
        from . import marks
        if self.song.meta.get("pdf_notes") == "hide":     # {pdf_notes: hide}: the pages as they are (SPEC §2.2d)
            return
        u = width / 1000
        self.c.setLineCap(1)
        for m in self.song.draft_marks:                  # the white marker: over the page, under everything written
            if m.page == index + 1 and m.points and isinstance(m, marks.Whiteout):
                self.c.setStrokeColorRGB(1, 1, 1)
                self.c.setLineWidth(m.size * u)
                for x1, y1, x2, y2 in marks.ink_lines([(left + x * u, top - y * u) for x, y in m.points], m.size * u):
                    self.c.line(x1, y1, x2, y2)
        self.c.setLineCap(0)
        for m in self.song.draft_marks:
            if m.page == index + 1 and m.points and not isinstance(m, (marks.Ink, marks.Whiteout)):
                pts = [(left + x * u, top - y * u) for x, y in m.points]
                for segs in marks.strokes(pts, m.size * u, zlib.crc32(marks.directive(m).encode())):
                    self.c.drawMark(segs, m.rgb, marks.ALPHA)
        for m in self.song.draft_marks:                  # written by hand: over the highlighter's ink
            if m.page == index + 1 and m.points and isinstance(m, marks.Ink):
                width = m.size * u
                self.c.setStrokeColorRGB(*m.rgb)
                self.c.setLineWidth(width)
                self.c.setLineCap(1)
                for x1, y1, x2, y2 in marks.ink_lines([(left + x * u, top - y * u) for x, y in m.points], width):
                    self.c.line(x1, y1, x2, y2)
                self.c.setLineCap(0)
        for n in self.song.draft_notes:                  # the pen's notes, over the ink, in the handwritten font
            if n.page == index + 1:
                size = n.size * u
                base = top - n.y * u - 0.35 * size      # the point is the middle of the first line
                for i, line in enumerate(n.text.split("\n")):
                    if line:
                        self._text(left + n.x * u, base - i * size * marks.PEN_LINE, line, marks.PEN_FONT, size, n.rgb, False)

    draft_fonts: dict = {}              # the faces a draft's chart draws with (draft_grid_pages)

    def draft_song_pages(self):
        """A Modern Sheet PDF seen transposed (SPEC §2.2c): the song attached to it (Song.draft_pdf_song, already
        transposed), laid out as itself (its view, style and font, the lyrics view's own style, as `layout` does) with
        the sizes and symbols in force, in place of the PDF's fixed pages, which cannot move. Its notes belong to those
        pages: hidden by default, drawn where they were only when asked ({pdf_notes: show}, Appearance). Then the
        sections, from the page after."""
        from . import pdf_song_look
        sub = self.song.draft_pdf_song
        k = self.size_factors
        opts = dict(theme=self.theme_name, font=self.font_asked, chord_symbols=self.chord_symbols,
                    note_names=self.note_names, label_colors=self.label_colors, chord_size=k["chord"] * 100,
                    note_size=k["note"] * 100)
        # its own look, under what the song with the PDF says (its directives, the Appearance trial)
        opts.update({k: v for k, v in pdf_song_look(sub).items() if k not in self.song.meta})
        if "theme" in self.song.meta and "font" not in self.song.meta and opts["font"] not in fonts.THEME_FONTS.get(
                opts["theme"], (opts["font"],)):
            opts["font"] = ""                            # a font of the other style: that style's own
        done = layout_class(sub, "auto")(sub, page=(self.page_w, self.page_h), **opts).run()
        self.draft_fonts = done.fonts
        self.bare = True                                 # its pages have their footer already
        for i, ops in enumerate(done.pages):
            if i:
                self.footer()
                self.c.showPage()
                self.page += 1
            self.c.dl.pages[-1].extend(ops)
            if self.song.meta.get("pdf_notes") == "show":    # asked for: where they were on the PDF's page
                self.draft_marks_on(0, self.page_h, self.page_w, i)
        self.y = self.st.margin                          # the page is full
        self.go_native()
    bar_options = True                  # bar widths apply here (not in the lyrics view, which hides them)

    def draft_grid_pages(self):
        """An external file that is a chordsheet.com source: its chart in the grid style (a chord chart like the site's),
        each page with the chart's own header and footer; then the sections, from the page after."""
        # the options in force for the song that make sense on a chord chart (the app's Appearance panel greys the
        # others): sizes of chords and annotations, row spacing, bar widths, symbols and names, voicings, the font
        k = self.size_factors
        if "section_colors" in self.song.meta:          # the song's own colours, by section name or type
            self.song.draft_song.meta.setdefault("section_colors", self.song.meta["section_colors"])
        sub = Layout(self.song.draft_song, theme="grid", page=(self.page_w, self.page_h), view_force=True,
                     chord_symbols=self.chord_symbols, note_names=self.note_names, label_colors=self.label_colors,
                     bar_width=self.song_bar_width if self.bar_options else "uniform",
                     bars_per_line=self.bpl_default, row_spacing=self.row_spacing_asked, chord_size=k["chord"] * 100,
                     note_size=k["note"] * 100, voicings=self.voicings_mode, font=self.font_asked).run()
        self.draft_fonts = sub.fonts
        self.song.warnings.extend(f"draft: {w}" for w in sub.warnings if w not in self.song.warnings)
        self.bare = True                                 # the chart's pages have their footer already
        for i, ops in enumerate(sub.pages):
            if i:
                self.footer()
                self.c.showPage()
                self.page += 1
            self.c.dl.pages[-1].extend(ops)
        self.y = self.st.margin                          # the page is full
        self.go_native()

    def ribbon(self):
        """The "draft" ribbon across the page's top right corner: the .chs written after an external file."""
        from .i18n import tr
        W, H = self.page_w, self.page_h
        a, b = 84.0, 54.0                                # where the band meets the edges, from the corner
        self.c.setFillColorRGB(*self.DRAFT_INK)
        p = self.c.beginPath()
        p.moveTo(W - a, H)
        p.lineTo(W - b, H)
        p.lineTo(W, H - b)
        p.lineTo(W, H - a)
        p.close()
        self.c.drawPath(p, stroke=0, fill=1)
        self.c.setFillColorRGB(1, 1, 1)
        self.c.setFont("SansB", 10)
        m = (a + b) / 4
        self.c.drawRotatedCentred(W - m, H - m, tr("draft.ribbon").upper(), -45)

    def footer(self):
        bottom = ops_bottom(self.c.dl.pages[-1])       # what the page holds, before the footer (DisplayList.bottoms)
        if bottom is not None:
            self.c.dl.bottoms[len(self.c.dl.pages) - 1] = bottom
        if self.native_from and self.page >= self.native_from:
            self.ribbon()                              # the .chs being written after an external file
        if self.bare:                                  # a page of an external PDF: its own, nothing over it
            return
        txt = f"{self.song.meta.get('title', '')} - p. {self.page}"
        self.text((self.page_w - self.text_width(txt, self.th.text, 8.5)) / 2, self.st.margin - 20,
                  txt, self.th.text, 8.5, self.th.grey)

    going_on: Section | None = None          # the section being drawn, once its box is out: a break repeats it

    def ensure(self, h):
        if self.y - h < self.st.margin:
            self.footer()
            self.c.showPage()
            self.page += 1
            self.y = self.page_h - self.st.margin
            self.carry_on()

    def carry_on(self):
        """A section split by a page break: its box again on top of the new part, "← Name" (SPEC §4.6)."""
        sec, self.going_on = self.going_on, None
        if sec is not None:
            self.section_header(sec, cont=True)
            self.going_on = sec

    # -- staff primitives --------------------------------------------------------
    def staff_lines(self, x0, x1, top):
        if not self.th.staff:
            return
        self.c.setStrokeColorRGB(*self.th.staff_lines)
        self.c.setLineWidth(self.th.staff_line_width)
        for i in range(5):
            self.c.line(x0, top - i * self.SP, x1, top - i * self.SP)

    def step_y(self, top, step):
        return top - self.STAFF_H + step * self.SP / 2

    def music_glyph(self, x, y, name):
        """Draw a SMuFL glyph (realbook) at staff size; returns its advance."""
        g = SMUFL[name]
        self.c.setFillColorRGB(*self.th.staff_ink)
        self.c.setFont(self.mf(g), self.STAFF_H)
        self.c.drawString(x, y, g)
        return self.metrics.stringWidth(g, self.mf(g), self.STAFF_H)

    def clef(self, x, top):
        if not self.th.staff:
            return 0
        if self.th.smufl:
            self.music_glyph(x + 1, top - 3 * self.SP, "clef")
            return 24
        self.c.setFillColorRGB(*self.th.staff_ink)
        self.c.setFont("Sym", 34)
        self.c.drawString(x, top - self.STAFF_H - 6.5, "𝄞")
        return 22

    ACC_W = 6.4

    def accidental(self, x, y, glyph):
        if self.th.smufl:
            self.music_glyph(x, y, {"♯": "sharp", "♭": "flat", "♮": "natural"}[glyph])
            return
        self.c.setFillColorRGB(*self.th.staff_ink)
        self.c.setFont("Sym", 15)
        self.c.drawString(x, y + {"♯": -4.6, "♮": -4.6, "♭": -2.4}[glyph], glyph)

    def key_signature_width(self, sig, prev=None):
        if not self.th.staff:
            return 0
        n = natural_count(sig, prev)
        return n * self.ACC_W + (3 if n else 0) + abs(sig) * self.ACC_W + (4 if sig or n else 0)

    def draw_key_signature(self, x, top, sig, prev=None):
        if not self.th.staff:
            return 0
        w = 0
        n = natural_count(sig, prev)
        if n:
            steps = SHARP_STEPS if prev > 0 else FLAT_STEPS
            keep = abs(prev) - n
            for s in steps[keep:abs(prev)]:
                self.accidental(x + w, self.step_y(top, s), "♮")
                w += self.ACC_W
            w += 3
        steps = SHARP_STEPS if sig > 0 else FLAT_STEPS
        for s in steps[:abs(sig)]:
            self.accidental(x + w, self.step_y(top, s), "♯" if sig > 0 else "♭")
            w += self.ACC_W
        return w + (4 if sig or n else 0)

    def time_signature(self, x, top, num, den):
        if self.th.smufl and self.th.staff:
            for val, y in ((num, top - self.SP), (den, top - 3 * self.SP)):
                g = "".join(chr(0xE080 + int(d)) for d in str(val))
                fs = self.STAFF_H * self.th.time_digits      # each digit in half the staff
                w = self.metrics.stringWidth(g, self.mf(g), fs)
                self.c.setFillColorRGB(*self.th.staff_ink)
                self.c.setFont(self.mf(g), fs)
                self.c.drawString(x + 6 - w / 2, y, g)
            return 15
        self.c.setFillColorRGB(*self.th.staff_ink)
        self.c.setFont("SansB", 12.5)
        self.c.drawCentredString(x + 6, top - self.SP * 2 + 1.4, str(num))
        self.c.drawCentredString(x + 6, top - self.SP * 4 + 1.4, str(den))
        return 15

    def barline(self, x, top, kind):
        c, bot = self.c, top - self.STAFF_H
        c.setStrokeColorRGB(*self.th.staff_ink)
        lw = self.th.barline_width
        c.setLineWidth(lw)
        if kind == "single":
            c.line(x, top, x, bot)
        elif kind == "double":
            c.line(x - 2.8, top, x - 2.8, bot)
            c.line(x, top, x, bot)
        elif kind == "final":
            c.line(x - 5, top, x - 5, bot)
            c.setLineWidth(3.2)
            c.line(x - 1.6, top, x - 1.6, bot)

    def repeat_sign(self, x, top, side):
        c = self.c
        c.setStrokeColorRGB(*self.th.ink)
        c.setFillColorRGB(*self.th.ink)
        sgn = 1 if side == "start" else -1
        c.setLineWidth(3.2)
        c.line(x + sgn * 1.6, top, x + sgn * 1.6, top - self.STAFF_H)
        c.setLineWidth(self.th.barline_width)
        c.line(x + sgn * 5.2, top, x + sgn * 5.2, top - self.STAFF_H)
        for yy in (top - 1.5 * self.SP, top - 2.5 * self.SP):
            c.circle(x + sgn * 9.2, yy, 1.6, stroke=0, fill=1)

    def percent(self, cx, mid):
        if self.th.smufl:
            g = SMUFL["percent"]
            w = self.metrics.stringWidth(g, self.mf(g), self.STAFF_H)
            self.knockout(cx - w / 2 - 2, mid - 9, w + 4, 18)
            self.c.setFillColorRGB(*self.th.ink)
            self.c.setFont(self.mf(g), self.STAFF_H)
            self.c.drawString(cx - w / 2, mid, g)
            return
        self.knockout(cx - 9, mid - 8, 18, 16)
        self.c.setFillColorRGB(*self.th.ink)
        self.c.setFont("SansB", 16)
        self.c.drawCentredString(cx, mid - 5.8, "%")

    KEY_LABEL_SIZE = 9

    def key_label(self, x, top, row, key):
        """At a key change: the new key spelled out under the staff ("Key E♭"), below the key signature
        (under the lyrics of notated bars, if any)."""
        below = self.notation_room(row)[1]
        y = top - self.STAFF_H - 10 - below
        self.text(x, y, self.key_text(key), self.th.note, self.KEY_LABEL_SIZE, self.th.grey)

    def slash(self, x, mid):
        g = SMUFL["slash"]
        w = self.metrics.stringWidth(g, self.mf(g), self.STAFF_H)
        self.knockout(x - 1, mid - self.SP, w + 2, 2 * self.SP)
        self.c.setFillColorRGB(*self.th.ink)
        self.c.setFont(self.mf(g), self.STAFF_H)
        self.c.drawString(x, mid, g)

    def mark_glyph(self, x, y, name, center=False):
        g = SMUFL[name]
        w = self.metrics.stringWidth(g, self.mf(g), self.STAFF_H)
        self.c.setFillColorRGB(*self.th.ink)
        self.c.setFont(self.mf(g), self.STAFF_H)
        self.c.drawString(x - w / 2 if center else x, y, g)

    def draw_ties(self, row_start, row_end):
        """Ties between consecutive chords of the row (the arc goes over the chord symbols); a tie to a
        chord on the next row runs to the end of this one and starts again at the next row's start."""
        evs = self.row_events
        if self.tie_carry and evs:
            self.tie_arc(min(row_start, evs[0][1] - 18), evs[0][1] - 2, evs[0][3], False)
        self.tie_carry = False
        for i, (e, xl, xr, y) in enumerate(evs):
            if not e.tie:
                continue
            if i + 1 < len(evs):
                self.tie_arc(xr + 1, evs[i + 1][1] - 2, y, False)
            else:
                self.tie_arc(xr + 1, row_end, y, False)
                self.tie_carry = True

    def knockout(self, x, y, w, h):
        self.c.setFillColorRGB(1, 1, 1)
        self.c.rect(x, y, w, h, stroke=0, fill=1)

    # -- notated zones (MusicXML) ---------------------------------------------------
    NOTE_GLYPHS = {"whole": "", "half": ""}
    REST_GLYPHS = {"whole": "", "half": "", "quarter": "", "eighth": "",
                   "16th": "", "32nd": "", "64th": ""}
    FLAGS = {("eighth", "up"): "", ("eighth", "down"): "",
             ("16th", "up"): "", ("16th", "down"): "",
             ("32nd", "up"): "", ("32nd", "down"): "",
             ("64th", "up"): "", ("64th", "down"): ""}
    LEVELS = {"eighth": 1, "16th": 2, "32nd": 3, "64th": 4}     # flags, or beams, of a short note
    SHOW_PLACEHOLDERS = False   # `_` notes: nothing on the sheet; the note editors (FragmentLayout) show a grey mark
    NOTATION_ABOVE = 26     # extra room above the staff in rows with notation (chord symbols)
    NOTATION_BELOW = 22     # extra room below the staff (lyrics, low notes)
    TAB_SP = 6.0            # guitar tablature: space between its six lines
    TAB_H = 5 * TAB_SP
    TAB_GAP = 10            # "both": between the staff (or its lyrics) and the tablature
    RHYTHM_ROOM = 20        # "tab": stems and beams under the tablature
    TAB_NUM = 7.6           # fret numbers

    def row_has_notation(self, row) -> bool:
        return any(b.notation for b in row)

    def notation_room(self, row) -> tuple[float, float]:
        """Extra space (above, below) a row needs for notated bars: chord symbols and high notes
        above; lyrics and low notes below. Rows without notation need none."""
        nbars = [b for b in row if b.notation]
        if not nbars:
            return 0.0, 0.0
        notes = [n for b in nbars for n in b.notation.notes if n.step]
        if self.notation_mode == "tab":              # six lines in place of the staff, the rhythm under them
            above = self.NOTATION_ABOVE if any(e.chord for b in nbars for e in b.events) else 8
            below = (self.TAB_H - self.STAFF_H) + self.RHYTHM_ROOM + (9 if any(n.tuplet for n in notes) else 0)
            return above, below + (self.NOTATION_BELOW if any(n.lyric for n in notes) else 0)
        high = max([n.diatonic - 30 for n in notes] + [0])
        low = min([n.diatonic - 30 for n in notes] + [8])
        above = (self.NOTATION_ABOVE if any(e.chord for b in nbars for e in b.events) else 8)
        if any(e.note for b in nbars for e in b.events):  # annotations of the chords on notes: a lane over them
            above += self.NOTE_SIZE + 4
        above += max(0, high - 7) * self.SP / 2          # notes/stems over the staff push chords up
        if any(n.tuplet for n in notes):
            above += 1.2 * self.SP
        below = self.NOTATION_BELOW if any(n.lyric for n in notes) else 0
        below += max(0, 1 - low) * self.SP / 2
        if self.notation_mode == "both":             # the tablature under the staff (and the lyrics)
            below += self.TAB_GAP + self.TAB_H + 4
        return above, below

    VOLTA_ROOM = 15
    MARK_ROOM = 21          # lane above the endings for segno / coda signs and D.S., To Coda, Fine
    MARK_ROOM_LOW = 4       # rows without lyrics: the signs sit just above the staff, where lyrics would go
    TEXT_SIZE = 10.5        # {text: …} lines
    TEXT_LEAD = 14

    def row_has_volta(self, row) -> bool:
        return self.volta_carry is not None or any(b.volta for b in row)

    def row_has_marks(self, row) -> bool:
        return any(b.marks_start or b.marks_end for b in row)

    NOTE_SIZE = 8.5         # chord annotations [A "1°"]
    NOTE_INK = (0.25, 0.25, 0.3)
    NOTE_ROOM = 10          # their own lane, above the lyrics, in rows that have both

    def row_has_lyrics(self, row) -> bool:
        return any(e.lyric for b in row for e in b.events)

    def row_has_notes(self, row) -> bool:
        return any(e.note for b in row for e in b.events)

    def note_room(self, row) -> float:
        return self.NOTE_ROOM if self.row_has_notes(row) and self.row_has_lyrics(row) else 0.0

    CHORD_TOP = 0.5         # how far a chord symbol (superscripts too) reaches above the staff's middle, × its size

    def annotation_base(self, top: float, size: float) -> float:
        """Where an annotation over a chord of `size` sits (its baseline): in its lane over the staff, or higher if
        the chord reaches up to it (large chords, SPEC §4.2 sizes), so the highlighter never covers the chord."""
        lane = top + (17 if self.cur_row_lyrics else 6)
        chord_top = top - 2 * self.SP + size * self.CHORD_TOP
        return max(lane, chord_top + 0.24 * self.NOTE_SIZE + 3.5)

    def annotation_room(self, row) -> float:
        """The extra room over a row whose annotations go up over large chords (annotation_base)."""
        if not self.row_has_notes(row):
            return 0.0
        lane = 17 if self.row_has_lyrics(row) else 6
        return max(0.0, -2 * self.SP + self.th.chord_size * self.CHORD_TOP + 0.24 * self.NOTE_SIZE + 3.5 - lane)

    def marks_low(self, row) -> bool:
        """Signs right above the staff: only when nothing else uses that space (no lyrics, annotations,
        endings or notated bars in the row)."""
        return not (self.row_has_lyrics(row) or self.row_has_notes(row) or self.row_has_volta(row)
                    or self.row_has_notation(row))

    def mark_room(self, row) -> float:
        if not self.row_has_marks(row):
            return 0.0
        return self.MARK_ROOM_LOW if self.marks_low(row) else self.MARK_ROOM

    def row_height(self, row) -> float:
        above, below = self.notation_room(row)
        gap = self.st.row_height - 20 - self.STAFF_H          # the free space under a plain row's staff
        return (self.st.row_height + gap * (self.row_spacing - 1) + above + below
                + (self.VOLTA_ROOM if self.row_has_volta(row) else 0) + self.mark_room(row) + self.note_room(row)
                + self.voicing_room(row) + self.annotation_room(row))

    # -- annotations, as if a yellow highlighter had gone over them
    EVENING_SIZE = 12                        # the setlist's note over the title
    HIGHLIGHT = (1.0, 0.945, 0.42)           # the stroke (opaque: it lies under the text, over nothing else)
    HIGHLIGHT_DENSE = (1.0, 0.895, 0.26)     # where the tip went over twice and the ink is thicker

    def annotation(self, x, y, text, bar, event):
        """An annotation over the staff: the highlighter stroke, then its text."""
        if not text:
            return
        size = self.NOTE_SIZE
        # the same stroke every time the same note is drawn (preview, PDF, every device), another for the next one
        seed = zlib.crc32(f"{text}|{self.bar_index.get(id(bar), 0)}|{event.start:g}".encode())
        self.highlighter(x - size * 0.28, x + self.text_width(text, self.th.note, size) + size * 0.3,
                         y - size * 0.24, y + size * 0.8, random.Random(seed))
        self.text(x, y, text, self.th.note, size, self.NOTE_INK)

    def highlighter(self, x0, x1, y0, y1, rnd):
        """A hand-made highlighter stroke over the box: wavy edges, slanted ends like a chisel tip's, a slight tilt, and a
        second pass that leaves a denser streak along part of it."""
        h, c = y1 - y0, self.c

        def band(xa, xb, ya, yb, wave, color):
            n = max(2, round((xb - xa) / (h * 1.6)))           # a bend every now and then, not a saw
            tilt = rnd.uniform(-0.05, 0.05) * h
            slant = h * rnd.uniform(0.12, 0.26)

            def edge(y, shift):
                return [(xa + shift + (xb - xa) * i / n, y + tilt * (2 * i / n - 1) + rnd.uniform(-wave, wave) * h)
                        for i in range(n + 1)]
            top, bottom = edge(yb, slant), edge(ya, 0)
            p = c.beginPath()
            p.moveTo(*bottom[0])

            def along(pts):
                for (ax, ay), (bx, by) in zip(pts, pts[1:]):
                    mx = (ax + bx) / 2
                    p.curveTo(mx, ay, mx, by, bx, by)
            bulge = h * rnd.uniform(0.04, 0.14)
            (lx, ly), (tx, ty) = bottom[0], top[0]
            p.curveTo(lx - bulge, ly + (ty - ly) * 0.35, tx - bulge, ly + (ty - ly) * 0.75, tx, ty)
            along(top)
            (tx, ty), (rx, ry) = top[-1], bottom[-1]
            p.curveTo(tx + bulge, ty + (ry - ty) * 0.35, rx + bulge, ty + (ry - ty) * 0.75, rx, ry)
            along(bottom[::-1])
            p.close()
            c.setFillColorRGB(*color)
            c.drawPath(p, stroke=0, fill=1)
        band(x0, x1, y0, y1, 0.07, self.HIGHLIGHT)
        w = x1 - x0
        a = x0 + w * rnd.uniform(0.0, 0.25)                    # the second pass starts and ends where it happens
        z = x1 - w * rnd.uniform(0.0, 0.3)
        low = y0 + h * rnd.uniform(0.04, 0.2)
        band(a, z, low, low + h * rnd.uniform(0.28, 0.42), 0.05, self.HIGHLIGHT_DENSE)

    # -- navigation marks and free text -------------------------------------------
    END_MARK_TEXT = {"to_coda": "To Coda", "fine": "Fine", "dc": "D.C.", "ds": "D.S."}

    def end_mark_text(self, name: str, value: str) -> str:
        if name in ("dc", "ds"):
            return f"{self.END_MARK_TEXT[name]} {value}".strip()
        return value or self.END_MARK_TEXT[name]

    def sign(self, x, y, name, size) -> float:
        """Segno / coda sign (SMuFL, the theme's music font) in ink; returns its width."""
        g = SMUFL[name]
        self.c.setFillColorRGB(*self.th.ink)
        self.c.setFont(self.mf(g), size)
        self.c.drawString(x, y, g)
        return self.metrics.stringWidth(g, self.mf(g), size)

    def draw_marks(self, row, spans, base):
        """Signs at the start of a bar (segno, coda) and instructions at its end (To Coda ⊕, Fine,
        D.S. al Coda…), on one baseline above the endings."""
        size, font = 12.5, self.th.label
        sign_size = self.STAFF_H * 0.85
        for b, (x0, x1) in zip(row, spans):
            x = x0 + 4 + (8 if b.repeat_start else 0)
            for name in b.marks_start:
                x += self.sign(x, base - 1, name, sign_size) + 4
            if b.marks_end:
                parts = [self.end_mark_text(n, v) for n, v in b.marks_end]
                text = "   ".join(parts)
                coda = any(n == "to_coda" for n, _ in b.marks_end)
                gw = self.metrics.stringWidth(SMUFL["coda"], self.mf(SMUFL["coda"]), sign_size) + 3 if coda else 0
                right = x1 - 3
                if b.repeat_end > 2:                       # keep clear of the "x3" over the repeat sign
                    right -= self.text_width(f"x{b.repeat_end}", self.th.chord, 13) + 6
                tw = self.text_width(text, font, size)
                self.text(right - gw - tw, base, text, font, size, self.th.ink, bold=self.th.bold_chords)
                if coda:
                    self.sign(right - gw + 3, base - 1, "coda", sign_size)

    def wrap(self, text, font, size, width) -> list[str]:
        lines, cur = [], ""
        for word in text.split():
            trial = f"{cur} {word}".strip()
            if cur and self.text_width(trial, font, size) > width:
                lines.append(cur)
                cur = word
            else:
                cur = trial
        return lines + ([cur] if cur else [])

    def text_lines(self, texts) -> list[str]:
        width = self.page_w - 2 * self.st.margin
        return [ln for t in texts for ln in self.wrap(t, self.th.note, self.TEXT_SIZE, width)]

    def texts_height(self, texts) -> float:
        n = len(self.text_lines(texts))
        return n * self.TEXT_LEAD + 6 if n else 0

    def draw_texts(self, texts):
        """{text: …} lines between rows: full width, wrapped, in the theme's note font."""
        self.hl_open = False
        for ln in self.text_lines(texts):
            self.ensure(self.TEXT_LEAD + 6)
            self.words(self.st.margin, self.y - self.TEXT_LEAD + 3, ln, self.th.note, self.TEXT_SIZE, self.th.lyric_ink)
            self.y -= self.TEXT_LEAD
        if texts:
            self.y -= 6
        self.hl_open = False

    def draw_voltas(self, row, xs, line_y):
        """Ending brackets: horizontal line with the number; closed ends hook down. A bracket that
        runs past the end of a line continues on the next one."""
        c = self.c
        c.setStrokeColorRGB(*self.th.ink)
        c.setLineWidth(0.9)
        hook = 11
        open_span = None
        if self.volta_carry is not None:
            open_span = [xs[0][0] + 2, None, False]
            self.volta_carry = None
        for b, (x0, x1) in zip(row, xs):
            if b.volta:
                open_span = [x0 + 3, b.volta, True]
            if open_span and b.volta_end:
                xa, label, start_hook = open_span
                xb = x1 - 4
                c.line(xa, line_y, xb, line_y)
                if start_hook:
                    c.line(xa, line_y, xa, line_y - hook)
                if b.volta_end == "hook":
                    c.line(xb, line_y, xb, line_y - hook)
                if label:
                    self.text(xa + 3, line_y - 10, label, self.th.text, 10, bold=True)
                open_span = None
        if open_span:                                     # continues on the next line
            xa, label, start_hook = open_span
            xb = xs[-1][1] - 2
            c.line(xa, line_y, xb, line_y)
            if start_hook:
                c.line(xa, line_y, xa, line_y - hook)
            if label:
                self.text(xa + 3, line_y - 10, label, self.th.text, 10, bold=True)
            self.volta_carry = True

    def note_accidentals(self, notes: list[Note], key: str) -> dict:
        """Accidentals to draw in one bar: {id(note): "sharp" | "flat" | "natural"}.

        The notes carry their real pitch (alter), not what is printed: what to print is decided here,
        as an engraver would. A note needs a sign only when its alteration differs from what is "in
        force" for that step and octave: the key signature, or an earlier accidental of the same bar
        (it lasts until the barline). A tied continuation never repeats the sign, but it does set the
        state, so a later note of the same pitch in the bar needs no sign either. This is why
        writing `Bb` in F prints nothing and `B` (or `Bn`) prints a natural (SPEC §2.12b)."""
        sig = key_signature(key)
        default = {s: 0 for s in STEPS}
        for s in ("FCGDAEB"[:sig] if sig > 0 else ""):
            default[s] = 1
        for s in ("BEADGCF"[:-sig] if sig < 0 else ""):
            default[s] = -1
        state, out = {}, {}
        for n in notes:
            if n.step is None:
                continue
            expected = state.get((n.step, n.octave), default[n.step])
            if n.tie_stop:
                state[(n.step, n.octave)] = n.alter
            elif n.alter != expected:
                out[id(n)] = {-1: "flat", 0: "natural", 1: "sharp", -2: "flat", 2: "sharp"}[n.alter]
                state[(n.step, n.octave)] = n.alter
        return out

    def notation_need(self, b: Bar) -> float:
        """Smallest readable width of a notated bar: room per onset (more with an accidental or a dot)
        or the width of its chord symbols, whichever is larger. The grid uses it to give a crowded
        bar two or more slots instead of squeezing it (bar_need / slots)."""
        notes = b.notation.notes
        acc = self.note_accidentals(notes, b.key)
        need = 10.0
        for t in sorted({n.start for n in notes if not n.chord}):
            at = [n for n in notes if n.start == t]
            need += 15 + (9 if any(id(n) in acc for n in at) else 0) + (5 if any(n.dots for n in at) else 0)
        chords = sum(self.chord_width(e.chord, self.th.chord_fit_size) + 8 for e in b.events if e.chord)
        return max(need, chords)

    def nglyph(self, x, y, g, color=None):
        self.c.setFillColorRGB(*(color or self.th.ink))
        self.c.setFont(self.mf(g), self.STAFF_H)
        self.c.drawString(x, y, g)
        return self.metrics.stringWidth(g, self.mf(g), self.STAFF_H)

    def tie_arc(self, x1, x2, y, below):
        c, sp = self.c, self.SP
        sgn = -1 if below else 1
        y0 = y + sgn * 0.75 * sp
        h = sgn * min(1.1 * sp, 0.15 * (x2 - x1) + 0.4 * sp)
        p = c.beginPath()
        p.moveTo(x1, y0)
        p.curveTo(x1 + (x2 - x1) * 0.25, y0 + h, x2 - (x2 - x1) * 0.25, y0 + h, x2, y0)
        p.curveTo(x2 - (x2 - x1) * 0.25, y0 + h * 0.72, x1 + (x2 - x1) * 0.25, y0 + h * 0.72, x1, y0)
        p.close()
        c.setFillColorRGB(*self.th.ink)
        c.setStrokeColorRGB(*self.th.ink)
        c.setLineWidth(0.3)
        c.drawPath(p, stroke=1, fill=1)

    def flush_ties(self, x_end):
        """Close the ties still open at the end of a row with an arc to the row's end: a tie that
        crosses a line break is drawn as two halves, like in printed music (the continuation on the
        next row gets its own short arc, see draw_notation)."""
        for (x1, y, below) in self.pending_ties.values():
            self.tie_arc(x1, x_end, y, below)
        self.pending_ties = {}

    def draw_notation(self, b: Bar, ax, right, top):
        """Draw the notes of a notated bar (MusicXML or {start_of_notes}) between x = ax and x = right
        on the staff whose top line is at `top`.

        Steps: horizontal spacing (one column per onset), stems grouped with their stacked notes,
        beam groups, stem directions and lengths, then either the staff drawing (heads, ledger
        lines, accidentals, dots, ties, stems, flags, beams, tuplets) or, in "tab" mode, the
        tablature with the rhythm under it. Chord symbols and lyrics are not drawn here: they are
        collected for draw_row, which puts all those of a row on one line (SPEC §4.8). The row's
        vertical extent (row_hi / row_lo) is updated so that row keeps clear of the notes.
        `hw` below is the width of a (black) notehead glyph: stems, dots and ledger lines hang on it."""
        c, sp, th = self.c, self.SP, self.th
        notes = b.notation.notes
        bottom = top - self.STAFF_H
        ypos = lambda n: bottom + (n.diatonic - 30) * sp / 2          # 30 = E4, bottom line
        hw = self.metrics.stringWidth("", self.mf(""), self.STAFF_H)
        acc = self.note_accidentals(notes, b.key)

        # ---- horizontal spacing: one column per onset (notes and chord symbols)
        # Engraving rule: space grows with duration, but much less than proportionally (a half note
        # does not take twice a quarter's room), hence duration ** 0.6 plus a fixed part so even
        # sixteenths stay readable; an accidental or a dot asks for a little more. Chord symbols
        # that fall between notes get a column too, so they are never placed over the wrong note.
        times = sorted({n.start for n in notes if not n.chord} | {e.start for e in b.events if e.chord})
        if not times:
            return
        weights = []
        for i, t in enumerate(times):
            d = (times[i + 1] if i + 1 < len(times) else b.beats) - t
            at = [n for n in notes if n.start == t]
            w = 0.55 + max(d, 0.25) ** 0.6
            w += 0.45 if any(id(n) in acc for n in at) else 0
            w += 0.25 if any(n.dots for n in at) else 0
            weights.append(w)
        usable = right - ax - hw - 4
        xs, acc_w = {}, 0.0
        for t, w in zip(times, weights):
            xs[t] = ax + 2 + usable * acc_w / sum(weights)
            acc_w += w
        # an accidental on the first note would touch the barline (or the key signature): move the
        # notes right by up to 5 pt, fading to nothing at the end of the bar so its total width holds
        first_acc = any(id(n) in acc for n in notes if n.start == times[0])
        if first_acc:
            for t in xs:
                xs[t] += 5 * (1 - (xs[t] - ax) / max(right - ax, 1))

        # ---- group notes into stems (head + stacked chord notes)
        stems = []
        for n in notes:
            if n.chord and stems:
                stems[-1]["heads"].append(n)
            else:
                stems.append({"n": n, "heads": [n]})

        # beam groups: the beams written in the notes (MusicXML <beam>, or notes.beam_bar for notes
        # written in the .chs); a MusicXML file without any falls back to one group per beat.
        # Quarter notes and longer, and rests, always break a group; a "group" of one is a flag.
        has_beams = any(s["n"].beams for s in stems)
        groups, cur = [], []
        for s in stems:
            n = s["n"]
            if n.step is None or NOTE_TYPES.get(n.type, 1) >= 1:
                if cur:
                    groups.append(cur)
                cur = []
                continue
            if has_beams:
                st = n.beams.get(1)
                if st == "begin":
                    cur = [s]
                elif st in ("continue", "end") and cur:
                    cur.append(s)
                    if st == "end":
                        groups.append(cur)
                        cur = []
            else:
                if cur and int(cur[-1]["n"].start) != int(n.start):
                    groups.append(cur)
                    cur = []
                cur.append(s)
        if cur:
            groups.append(cur)
        groups = [g for g in groups if len(g) > 1]
        in_group = {id(s): g for g in groups for s in g}

        # stem direction and natural tips. Positions count staff steps from the bottom line (E4 = 0);
        # 4 is the middle line: notes below it get the stem up, as in any engraving manual. A beamed
        # group takes one direction for all its notes (the average), or the beam would zigzag.
        for s in stems:
            n = s["n"]
            s["x"] = xs[n.start]
            if n.step is None:
                continue
            ys = [ypos(h) for h in s["heads"]]
            s["ys"] = ys
            avg = sum(h.diatonic - 30 for h in s["heads"]) / len(s["heads"])
            s["up"] = avg < 4
        for g in groups:
            up = sum(sum(h.diatonic - 30 for h in s["heads"]) / len(s["heads"]) for s in g) / len(g) < 4
            for s in g:
                s["up"] = up
        for s in stems:
            if s["n"].step is None or s["n"].type == "whole":
                continue
            up = s["up"]
            # stem on the right edge of the head going up, on the left going down; the 0.45 pt keeps
            # it inside the glyph's outline. Length: 3.5 spaces from the farthest head (the standard)
            s["stem_x"] = s["x"] + (hw - 0.45 if up else 0.45)
            s["base_y"] = (min(s["ys"]) if up else max(s["ys"]))
            far = max(s["ys"]) if up else min(s["ys"])
            # longer for the 3rd and 4th flag (32nd, 64th): the flags must not reach the head
            extra = 0.75 * sp * max(0, self.LEVELS.get(s["n"].type, 0) - 2)
            s["tip"] = far + ((3.5 * sp + extra) if up else -(3.5 * sp + extra))

        # beams: straight line between end tips, slope limited, every stem >= 2.75 spaces.
        # The slope follows the first and last note but is capped (0.12): steep beams read badly.
        # A capped or straight beam may then pass too close to (or through) an inner head, so the
        # whole beam is shifted away from the heads until every stem is at least 2.75 spaces long.
        for g in groups:
            up = g[0]["up"]
            x0, x1 = g[0]["stem_x"], g[-1]["stem_x"]
            y0, y1 = g[0]["tip"], g[-1]["tip"]
            slope = 0.0 if x1 == x0 else max(-0.12, min(0.12, (y1 - y0) / (x1 - x0)))
            line = lambda x, y0=y0, x0=x0, slope=slope: y0 + slope * (x - x0)
            shift = 0.0
            # room for every beam of the group: 2.75 spaces up to two beams, 0.75 more for each one after
            room = 2.75 * sp + 0.75 * sp * max(0, max(self.LEVELS.get(s["n"].type, 0) for s in g) - 2)
            for s in g:
                far = max(s["ys"]) if up else min(s["ys"])
                need = far + (room if up else -room)
                y = line(s["stem_x"]) + shift
                if up and y < need:
                    shift += need - y
                if not up and y > need:
                    shift -= y - need
            for s in g:
                s["tip"] = line(s["stem_x"]) + shift
            g_info = (up, line, shift)
            for s in g:
                s["beam"] = g_info

        ink = th.ink
        hi, lo = top, bottom
        if self.notation_mode == "tab":              # fret numbers on six lines, the rhythm under them
            lo = self.draw_tab(stems, groups, hw, top, rhythm=True, ax=ax, right=right)
        else:
            if self.notation_mode == "both":         # the tablature goes under the row (draw_row)
                self.row_tabs.append((stems, groups, hw))
            # ---- draw: ledger lines, heads, accidentals, dots
            c.setStrokeColorRGB(*th.staff_ink)
            c.setLineWidth(th.staff_line_width + 0.2)
            for k, s in enumerate(stems):
                n, x = s["n"], s["x"]
                if n.step is None:
                    full = n.measure_rest or (n.type == "whole" and len(stems) == 1)
                    rx = (ax + right) / 2 - 5 if full else x
                    self.hit("note", b, k, rx - 2, bottom, rx + hw + 2, top)
                else:
                    ys = s["ys"]
                    self.hit("note", b, k, x - 2, min(min(ys) - sp, bottom), x + hw + 2, max(max(ys) + sp, top))
                if n.placeholder:                       # `_`: nothing printed; a grey mark in the editors
                    if self.SHOW_PLACEHOLDERS:
                        c.setFillColorRGB(0.72, 0.75, 0.80)
                        c.roundRect(x - 0.5, bottom + 1.5 * sp, hw + 1, sp, 0.3 * sp, stroke=0, fill=1)
                    continue
                if n.step is None:
                    # a whole-bar rest is centred in the bar (in any time signature, as printed music
                    # does), hanging from the 4th line; other rests sit in their column
                    if n.measure_rest or (n.type == "whole" and len(stems) == 1):
                        gx = (ax + right) / 2 - 5
                        self.nglyph(gx, top - sp, self.REST_GLYPHS["whole"])
                    else:
                        self.nglyph(x, top - 2 * sp, self.REST_GLYPHS.get(n.type, self.REST_GLYPHS["quarter"]))
                        if n.dots:
                            c.setFillColorRGB(*ink)
                            c.circle(x + hw + 0.5 * sp, top - 1.5 * sp, 0.22 * sp, stroke=0, fill=1)
                    continue
                for h in s["heads"]:
                    pos = h.diatonic - 30
                    y = ypos(h)
                    for p in (range(-2, pos - 1, -2) if pos <= -2 else range(10, pos + 1, 2) if pos >= 10 else []):
                        ly = bottom + p * sp / 2
                        c.setStrokeColorRGB(*th.staff_ink)
                        c.line(x - 0.45 * sp, ly, x + hw + 0.45 * sp, ly)
                    self.nglyph(x, y, self.NOTE_GLYPHS.get(h.type, ""))
                    if id(h) in acc:
                        g = SMUFL[acc[id(h)]]
                        aw = self.metrics.stringWidth(g, self.mf(g), self.STAFF_H)
                        self.nglyph(x - aw - 0.25 * sp, y, g)
                    for k in range(h.dots):
                        dy = sp / 2 if pos % 2 == 0 else 0      # a head on a line: its dot goes up into the space
                        c.setFillColorRGB(*ink)
                        c.circle(x + hw + (0.55 + 0.5 * k) * sp, y + dy, 0.22 * sp, stroke=0, fill=1)
                    hi, lo = max(hi, y + sp), min(lo, y - sp)
                    # ties: the start is remembered by pitch (pending_ties) because the end is often in
                    # the next bar, drawn by another call; it is closed here at the continuation. A
                    # continuation without a start is the second half of a tie broken by a line
                    # change (the first half was closed by flush_ties): a short arc from the left.
                    key_ = h.midi
                    if h.tie_stop:
                        if key_ in self.pending_ties:
                            x1, ty, below = self.pending_ties.pop(key_)
                            self.tie_arc(x1, x - 1, ty, below)
                        else:
                            self.tie_arc(x - 14, x - 1, y, s.get("up", True))
                    if h.tie_start:
                        self.pending_ties[key_] = (x + hw + 1, y, s.get("up", True))

                # stems and flags
                if "tip" in s:
                    c.setStrokeColorRGB(*ink)
                    c.setLineWidth(0.85)
                    c.line(s["stem_x"], s["base_y"], s["stem_x"], s["tip"])
                    hi, lo = max(hi, s["tip"]), min(lo, s["tip"])
                    if "beam" not in s and n.type in self.LEVELS:
                        up = s["up"]
                        self.nglyph(s["stem_x"] - (0.4 if up else 0.45), s["tip"], self.FLAGS[(n.type, "up" if up else "down")])

            # beams: the primary for the group, then one more level for each shorter figure (16th, 32nd, 64th)
            thick = 0.5 * sp
            for g in groups:
                up, line, shift = g[0]["beam"]
                sgn = -1 if up else 1                         # beam thickness grows towards the heads

                def beam(xa, xb, level):
                    off = sgn * level * 0.75 * sp
                    ya, yb = line(xa) + shift + off, line(xb) + shift + off
                    p = c.beginPath()
                    p.moveTo(xa, ya)
                    p.lineTo(xb, yb)
                    p.lineTo(xb, yb + sgn * thick)
                    p.lineTo(xa, ya + sgn * thick)
                    p.close()
                    c.setFillColorRGB(*ink)
                    c.drawPath(p, stroke=0, fill=1)

                beam(g[0]["stem_x"] - 0.4, g[-1]["stem_x"] + 0.4, 0)
                # beam k (2nd for 16ths, 3rd for 32nds, 4th for 64ths): joined between neighbours that
                # both have it; a lone one gets a short stub (a "broken beam") pointing to its partner
                deep = lambda s: self.LEVELS.get(s["n"].type, 0)        # noqa: E731
                for level in range(1, max(deep(s) for s in g)):
                    for i, s in enumerate(g):
                        if deep(s) <= level:
                            continue
                        nxt = g[i + 1] if i + 1 < len(g) else None
                        prv = g[i - 1] if i > 0 else None
                        if nxt and deep(nxt) > level:
                            beam(s["stem_x"] - 0.4, nxt["stem_x"] + 0.4, level)
                        elif not (prv and deep(prv) > level):
                            stub = 1.1 * sp
                            if nxt:
                                beam(s["stem_x"], s["stem_x"] + stub, level)
                            else:
                                beam(s["stem_x"] - stub, s["stem_x"], level)

            # ---- tuplets: SMuFL digit over the beam, or a bracket when not all beamed together
            # A group runs from a tuplet start to its stop. Many MusicXML exports mark only the time
            # modification on each note, without <tuplet> start/stop: then a group closes once its
            # notes fill the "normal" span (3 eighths of a triplet = the time of 2 eighths).
            tgroups, curt = [], []
            for s in stems:
                n = s["n"]
                if not n.tuplet:
                    if curt:
                        tgroups.append(curt)
                    curt = []
                    continue
                if n.tuplet_start and curt:
                    tgroups.append(curt)
                    curt = []
                curt.append(s)
                span = sum(x["n"].dur for x in curt)
                normal_span = NOTE_TYPES.get(curt[0]["n"].type, 1) * n.tuplet[1] * (1.5 if curt[0]["n"].dots else 1)
                if n.tuplet_stop or (not any(x["n"].tuplet_start for x in curt) and span >= normal_span - 1e-6):
                    tgroups.append(curt)
                    curt = []
            if curt:
                tgroups.append(curt)
            for tg in tgroups:
                actual = tg[0]["n"].tuplet[0]
                pitched = [x for x in tg if "ys" in x]
                ups = [x["up"] for x in pitched if "up" in x]
                above = (sum(ups) >= len(ups) / 2) if ups else True
                x0 = tg[0]["x"]
                x1 = tg[-1]["x"] + hw
                cx = (x0 + x1) / 2
                beamed = all("beam" in x for x in tg) and len({id(x["beam"]) for x in tg}) == 1
                ext = []
                for x in tg:
                    ext += x.get("ys", [top - 2 * sp]) + ([x["tip"]] if "tip" in x else [])
                if above:
                    y = max(ext + [top]) + 0.9 * sp
                else:
                    y = min(ext + [bottom]) - 0.9 * sp - 0.9 * sp
                digit = "".join(chr(0xE880 + int(d)) for d in str(actual))
                dw = self.metrics.stringWidth(digit, self.mf(digit), self.STAFF_H * 0.75)
                c.setFillColorRGB(*ink)
                c.setFont(self.mf(digit), self.STAFF_H * 0.75)
                c.drawString(cx - dw / 2, y + (0 if above else 0.2 * sp), digit)
                if not beamed:                                   # bracket with a gap for the number
                    c.setStrokeColorRGB(*ink)
                    c.setLineWidth(0.7)
                    yb = y + 0.45 * sp
                    hook = -0.6 * sp if above else 0.6 * sp
                    c.line(x0, yb + hook, x0, yb)
                    c.line(x0, yb, cx - dw / 2 - 2, yb)
                    c.line(cx + dw / 2 + 2, yb, x1, yb)
                    c.line(x1, yb, x1, yb + hook)
                if above:
                    hi = max(hi, y + 1.2 * sp)
                else:
                    lo = min(lo, y - 0.3 * sp)

        # ---- chord symbols above, lyrics below
        # One size for all the chord symbols of the bar: the largest at which each fits before the
        # next one, never under chord_min_size (a bar whose chords still do not fit got more slots
        # from the grid). Mixed sizes in one bar looked like a mistake.
        chords = [e for e in b.events if e.chord]
        size = th.chord_size
        for i, e in enumerate(chords):
            nx = xs[chords[i + 1].start] if i + 1 < len(chords) else right + 2
            limit = nx - xs[e.start] - 7
            w = self.event_width(e, th.chord_size)
            if w > limit:
                size = min(size, th.chord_size * limit / w)
        size = max(th.chord_min_size, size)
        # chord symbols and lyrics are drawn once per row (draw_row), all on the same line:
        # above the highest note of the whole row, below its lowest one
        for e in [e for e in b.events if e.chord or e.note]:
            # the stem the chord stands over (DisplayList.hits "notechord": the visual editor edits it there);
            # an annotation alone (["rit."]) has no chord, only its text
            k = next((i for i, s in enumerate(stems) if abs(s["n"].start - e.start) < 1e-6), -1)
            self.row_chords.append((xs[e.start] - 1, e.chord, size, b, k, e))
        for k, s in enumerate(stems):
            n = s["n"]
            if n.lyric:
                w = self.text_width(n.lyric, th.text, th.lyric_size)
                self.row_lyrics.append((s["x"] + hw / 2 - w / 2, n.lyric, b, k, w))
        self.row_hi = max(self.row_hi, hi)
        self.row_lo = min(self.row_lo, lo)

    # -- guitar tablature --------------------------------------------------------
    def tab_lines(self, x0, x1, top):
        self.c.setStrokeColorRGB(*self.th.staff_lines)
        self.c.setLineWidth(self.th.staff_line_width)
        for i in range(self.tab_n):
            self.c.line(x0, top - i * self.TAB_SP, x1, top - i * self.TAB_SP)

    def tab_clef(self, x, top) -> float:
        """T A B written down the left of the tablature, or the names of the open strings on their lines
        for any tuning but the standard one; returns the width (as the treble clef's)."""
        if self.tuning != tab_mod.STANDARD:
            names = tab_mod.string_names(self.tuning)
            size = self.TAB_SP * 1.1
            for i, name in enumerate(reversed(names)):            # highest string on top
                w = self.text_width(name, self.th.label, size)
                self.knockout(x + 9 - w / 2 - 1, top - i * self.TAB_SP - size * 0.42, w + 2, size * 0.84)
                self.text(x + 9 - w / 2, top - i * self.TAB_SP - size * 0.34, name, self.th.label, size,
                          self.th.staff_ink, bold=True)
            return 24 if self.th.smufl else 22
        size = self.TAB_SP * 1.45
        for k, ch in enumerate("TAB"):
            w = self.text_width(ch, self.th.label, size)
            self.text(x + 8 - w / 2, top - self.TAB_H / 2 - size * 0.36 + (1 - k) * 1.62 * self.TAB_SP, ch,
                      self.th.label, size,
                      self.th.staff_ink, bold=True)
        return 24 if self.th.smufl else 22

    def tab_barline(self, x, top, bottom):
        self.c.setStrokeColorRGB(*self.th.staff_ink)
        self.c.setLineWidth(self.th.barline_width)
        self.c.line(x, top, x, bottom)

    def draw_tab(self, stems, groups, hw, tab_top, rhythm, ax=None, right=None) -> float:
        """Fret numbers of a notated bar on six lines from `tab_top` (1st string on top), aligned with
        the note columns; with `rhythm`, stems, beams, flags, dots, rests and tuplet numbers under the
        lines. Returns the lowest y used."""
        c, th, sp = self.c, self.th, self.TAB_SP
        bottom = tab_top - self.TAB_H
        low = bottom
        size = self.TAB_NUM
        y_end = bottom - 3 - 12                       # where the stems end (and the beams sit)
        for s in stems:
            n = s["n"]
            cx = s["x"] + hw / 2
            if n.step is None:
                if rhythm and not n.placeholder:
                    if n.measure_rest and ax is not None:
                        self.nglyph((ax + right) / 2 - 5, tab_top - 2 * sp, self.REST_GLYPHS["whole"])
                    else:
                        self.nglyph(cx - hw / 2, tab_top - 2.5 * sp,
                                    self.REST_GLYPHS.get(n.type, self.REST_GLYPHS["quarter"]))
                continue
            for h in s["heads"]:
                if h.fret is None:
                    continue
                y = tab_top - (self.tab_n - 1 - h.string) * sp
                label = f"({h.fret})" if h.tie_stop else str(h.fret)    # tied: not played again
                # the number sits on its line on a small white patch that interrupts the line
                w = self.text_width(label, th.text, size)
                self.knockout(cx - w / 2 - 1, y - size * 0.4, w + 2, size * 0.8)
                self.text(cx - w / 2, y - size * 0.34, label, th.text, size, th.ink)
            # "tab" mode: the rhythm under the lines, as in printed guitar books: a short stem for
            # half notes, a longer one for quarters and shorter values, nothing for whole notes
            if rhythm and n.type != "whole":
                length = 8 if n.type == "half" else 12
                c.setStrokeColorRGB(*th.ink)
                c.setLineWidth(0.85)
                c.line(cx, bottom - 3, cx, bottom - 3 - length)
                s["tab_x"] = cx
                if n.dots:
                    c.setFillColorRGB(*th.ink)
                    for k in range(n.dots):
                        c.circle(cx + 2.6 + 2.2 * k, bottom - 3 - length + 1.6, 0.85, stroke=0, fill=1)
                if "beam" not in s and n.type in self.LEVELS:
                    levels = self.LEVELS[n.type]
                    for k in range(levels):
                        yy = bottom - 3 - length + 2.6 * k
                        c.line(cx, yy, cx + 4, yy + 3.5)
                low = min(low, bottom - 3 - length)
        if not rhythm:
            return low
        for g in groups:                              # flat beams at the end of the stems
            xs = [s["x"] + hw / 2 for s in g]
            c.setFillColorRGB(*th.ink)
            c.rect(xs[0] - 0.4, y_end, xs[-1] - xs[0] + 0.8, 1.9, stroke=0, fill=1)
            deep = lambda s: self.LEVELS.get(s["n"].type, 0)            # noqa: E731
            for level in range(1, max(deep(s) for s in g)):            # one more beam per shorter figure
                for i, s in enumerate(g):
                    if deep(s) <= level:
                        continue
                    nxt = g[i + 1] if i + 1 < len(g) else None
                    prv = g[i - 1] if i > 0 else None
                    if nxt and deep(nxt) > level:
                        c.rect(xs[i] - 0.4, y_end + 3 * level, xs[i + 1] - xs[i] + 0.8, 1.9, stroke=0, fill=1)
                    elif not (prv and deep(prv) > level):
                        stub = 4.5
                        x0 = xs[i] if nxt else xs[i] - stub
                        c.rect(x0, y_end + 3 * level, stub, 1.9, stroke=0, fill=1)
            low = min(low, y_end)
        run: list = []                               # tuplet numbers under the rhythm
        for s in stems + [None]:
            n = s["n"] if s else None
            if n is not None and n.tuplet and not (n.tuplet_start and run):
                run.append(s)
                if not n.tuplet_stop:
                    continue
            if run:
                x0, x1 = run[0]["x"] + hw / 2, run[-1]["x"] + hw / 2
                label = str(run[0]["n"].tuplet[0])
                w = self.text_width(label, th.text, 7.5)
                self.text((x0 + x1) / 2 - w / 2, low - 8, label, th.text, 7.5, th.ink)
                low = min(low, low - 9)
                run = [s] if (n is not None and n.tuplet and n.tuplet_start and not n.tuplet_stop) else []
        return low

    def row_lines(self, left, x, widths, row, top):
        """The staff of a row; with tablature only, six lines under the notated bars instead."""
        if self.notation_mode != "tab" or not any(b.notation for b in row):
            self.staff_lines(left, x + sum(widths), top)
            return
        spans = [(left, x, row[0].notation is not None)]
        bx = x
        for b, w in zip(row, widths):
            spans.append((bx, bx + w, b.notation is not None))
            bx += w
        for x0, x1, tabbed in spans:
            if x1 > x0:
                (self.tab_lines if tabbed else self.staff_lines)(x0, x1, top)

    def draw_row_tab(self, row, spans, left, tab_top):
        """"both": the six lines under the notated bars of the row, with their bar lines and numbers."""
        bottom = tab_top - self.TAB_H
        for i, (b, (x0, x1)) in enumerate(zip(row, spans)):
            if not b.notation:
                continue
            start = left if i == 0 else x0
            self.tab_lines(start, x1, tab_top)
            if i == 0:
                self.tab_clef(left, tab_top)
            elif not row[i - 1].notation:
                self.tab_barline(x0, tab_top, bottom)
            self.tab_barline(x1, tab_top, bottom)
        for stems, groups, hw in self.row_tabs:
            self.draw_tab(stems, groups, hw, tab_top, rhythm=False)

    # -- layout --------------------------------------------------------------
    def prefix_width(self, row, first_row):
        """Room at the start of a row before its first bar: clef, key signature (with the naturals of
        a key change) and, on the first row or at a time change, the time signature."""
        b0 = row[0]
        if not self.th.staff:                # grid: only a time change at the start of a row (the header has the time)
            return 19 if b0.time_change and not first_row else 0
        prev = key_signature(b0.prev_key) if b0.key_change else None
        w = (24 if self.th.smufl else 22) + 2 + self.key_signature_width(key_signature(b0.key), prev) + 2
        if first_row or b0.time_change:
            w += 19
        return w

    def bar_extra(self, b: Bar, first_in_row: bool) -> float:
        """Room a bar needs besides its content: padding, a repeat sign, and a key or time change in
        the middle of a row (at the start of a row they are part of prefix_width instead)."""
        extra = 7 + (8 if b.repeat_start else 0)
        if not first_in_row and b.key_change:
            extra += self.key_signature_width(key_signature(b.key), key_signature(b.prev_key))
        if not first_in_row and b.time_change:
            extra += 17
        return extra

    def bar_need(self, b: Bar, first_in_row: bool = False) -> float:
        """Width needed so every chord fits at chord_fit_size without overlapping.

        Chords take room in proportion to their duration (a chord on beat 3 starts half way), so the
        need is the widest chord per beat times the beats: a long name on a short beat dictates the
        width of the whole bar. Short durations count as at least half a beat."""
        if b.notation:
            return self.bar_extra(b, first_in_row) + (12 if b.repeat_end else 3) + self.notation_need(b)
        need = self.proportional_need(b)
        if self.packs(b, need):              # side by side, pulled off their beats only as far as needed (pack_chords)
            need = self.packed_need(b)
        return self.bar_extra(b, first_in_row) + (12 if b.repeat_end else 3) + need

    def proportional_need(self, b: Bar) -> float:
        """Room the chords of a bar need on their beats at chord_fit_size: the widest chord per beat times the beats."""
        chords = [e for e in b.events if e.chord]
        cell = 0.0
        for j, e in enumerate(chords):
            end = chords[j + 1].start if j + 1 < len(chords) else b.beats
            w = self.event_width(e, self.th.chord_fit_size) + 8
            cell = max(cell, w / max(end - e.start, HALF))
        return cell * b.beats

    def packed_need(self, b: Bar) -> float:
        """Room the chords of a bar need side by side at chord_fit_size (pack_chords)."""
        return sum(self.event_width(e, self.th.chord_fit_size) + PACK_GAP + 1 for e in b.events if e.chord)

    def packs(self, b: Bar, need: float) -> bool:
        """Whether a bar's chords leave their beats to fit (SPEC §4.2): it is packable and side by side they need much less
        room than on their beats (`need`), as a long chord before a short one ([F#m7] [_] [_] [G#m7]). Chords evenly spread
        (one per beat) gain nothing: they keep their beats and, if they must, a second slot."""
        return self.packable(b) and self.packed_need(b) <= PACK_SAVING * need

    @staticmethod
    def packable(b: Bar) -> bool:
        """A bar whose chords may leave their beats to fit (SPEC §4.2, "Accordi vicini"): nothing else is drawn in it on a
        beat (only [_] between them: no beat symbols, rhythm slashes or words under them) and it has two chords or more."""
        return (not b.notation and sum(1 for e in b.events if e.chord) > 1
                and all((e.chord and not e.strokes) or e.symbol == "_" for e in b.events)
                and not any(e.lyric for e in b.events))

    def pack_chords(self, chords: list, ax: float, right: float, cell: float) -> tuple[float, dict]:
        """Chords that do not fit on their beats at chord_fit_size: one size for all, the largest at which they fit side by
        side, and each chord's x: on its beat if there is room, else pulled left just enough (never before the one before
        it). Returns (size, {id(event): x})."""
        th, gap = self.th, PACK_GAP
        avail = right + 2 - ax
        widths = [self.event_width(e, th.chord_size) for e in chords]
        size = th.chord_size * min(1.0, (avail - gap * len(chords)) / max(sum(widths), 1e-6))
        size = max(th.chord_min_size, size)
        ws = [self.event_width(e, size) + gap for e in chords]
        xs = [ax + e.start * cell for e in chords]
        limit = right + 2
        for j in range(len(chords) - 1, -1, -1):          # from the right: each one ends before the next
            xs[j] = min(xs[j], limit - ws[j])
            limit = xs[j]
        low = ax
        for j in range(len(chords)):                       # from the left: none before the start or on the one before
            xs[j] = max(xs[j], low)
            low = xs[j] + ws[j]
        return size, {id(e): x for e, x in zip(chords, xs)}

    def slots(self, b: Bar, capacity: int) -> int:
        """Uniform mode: a crowded bar spans 2 (or more) standard bar widths,
        so the column grid is preserved and chords never shrink below fit size."""
        if self.bar_width != "uniform":
            return 1
        return max(1, min(capacity, math.ceil(self.bar_need(b) / self.uniform_bw - 1e-6)))

    def build_rows(self, sec: Section):
        """Split a section's bars into rows. Returns (rows, bars per line).

        uniform: each bar costs its slots and a row holds `bpl` slots. fit: each bar costs what it
        really needs and a row holds the page width; it also closes at `bpl` bars. A row that closes
        only because the next bar does not fit is remembered in full_rows: it is then stretched to
        the margin (bar_widths), while a row ended by {br}, a section end or a later ending keeps
        its natural widths. A 2nd (3rd…) ending always starts a line of its own, right-aligned under
        the 1st (right_rows), and nothing else joins it (SPEC §2.7)."""
        bpl = self.section_bpl(sec)
        rows, row, used = [], [], 0.0
        fit_avail = self.page_w - 2 * self.st.margin - 60
        late_volta, break_next = False, False
        for b in sec.bars:
            if self.bar_width == "uniform":
                cost, cap = self.slots(b, bpl), bpl
            else:   # fit: wrap only when what the bars really need would not fit (bar_widths shares the rest)
                cost = self.bar_need(b, not row)
                cap = fit_avail
            full = len(row) >= bpl if self.bar_width == "fit" else False
            # a 2nd (3rd…) ending starts its own line, right-aligned under the 1st ending
            starts_late = bool(b.volta) and not b.volta.startswith("1.")
            if row and (b.break_before or full or used + cost > cap + 1e-6 or starts_late or break_next):
                if self.bar_width == "fit" and not (b.break_before or starts_late or break_next):
                    self.full_rows.add(id(row[0]))   # closed for lack of room: it spans the whole width
                    if not full:
                        self.cramped = True          # before its bars per line: fit_cap asks for fewer
                rows.append(row)
                row, used = [], 0.0
            break_next = False
            if starts_late:
                late_volta = True
                self.right_rows.add(id(b))           # keyed by the row's first bar
            row.append(b)
            used += cost
            if late_volta and b.volta_end:
                late_volta, break_next = False, True  # nothing else shares the right-aligned line
        if row:
            rows.append(row)
        return rows, bpl

    def section_bpl(self, sec: Section) -> int:
        """Bars per line of a section: its own, the song's or the option, but no more than fit the page (bars_cap)."""
        asked = sec.bars_per_line or self.bpl_default
        if self.section_mode(sec) == "fit":
            return min(asked, self.fit_caps.get(id(sec), asked))
        return min(asked, self.bpl_caps.get("uniform", asked))

    def fit_cap(self, sec: Section) -> int:
        """Fit mode: the most bars per line, up to the asked number, with which no row of the section has to close
        early for lack of room (so that every row has the same number of bars); at least 4."""
        asked = sec.bars_per_line or self.bpl_default
        mode, self.bar_width = self.bar_width, "fit"
        k = asked
        while k > 4:
            self.fit_caps[id(sec)] = k
            self.cramped = False
            self.build_rows(sec)
            if not self.cramped:
                break
            k -= 1
        self.fit_caps[id(sec)] = k
        self.full_rows, self.bar_width = set(), mode
        return k

    def bars_cap(self, sections: list[Section], room: float) -> int:
        """Uniform mode: how many bars fit a row of `room` points so that every bar that fits a row of 4 still fits one
        place (SPEC §2.10): asking for more would make most bars take two places, and the rows uneven. Bars crowded
        even 4 to a row are left out (they span more places anyway). At least 4."""
        needs = [self.bar_need(b) for s in sections for b in s.bars]
        normal = [n for n in needs if n <= room / 4 + 1e-6]
        return max(4, int(room // max(normal))) if normal else 4

    def section_notation(self, sec: Section) -> str:
        """staff / both / tab for a section: the viewer's forced choice, else the section's own
        {notation}, else the song's (or the app option)."""
        if self.notation_force:
            return self.song_notation
        return sec.notation if sec.notation in NOTATIONS else self.song_notation

    def assign_tab(self):
        """String and fret for the notes of every run of consecutive notated bars (tab.py).

        The fingering is chosen per run, not per bar: hand position carries over from bar to bar, so
        a riff is played in one place instead of jumping each barline. A bar of chords only breaks
        the run (the hand is free again). Warnings are added once, even if a run repeats them."""
        capo = int(self.song.meta.get("capo", "0")) if str(self.song.meta.get("capo", "0")).strip().isdigit() else 0
        seen = set(self.song.warnings)
        for sec in self.song.sections:
            run: list = []
            for b in sec.bars + [None]:
                if b is not None and b.notation:
                    run.append(b.notation.notes)
                    continue
                if run:
                    for w in tab_mod.assign(run, capo, self.tuning):
                        if w not in seen:
                            seen.add(w)
                            self.song.warnings.append(w)
                run = []

    def section_mode(self, sec: Section) -> str:
        """Bar width of a section: its own {bar_width}, else the song's (header or app option)."""
        return sec.bar_width if sec.bar_width in ("uniform", "fit") else self.song_bar_width

    def plan(self):
        """Rows of every section, before drawing anything.

        All uniform sections share one grid, so their bars line up down the page: the bar width is
        (page width − widest row prefix) / most bars per line. The widest prefix depends on the rows
        (a key change at the start of a row widens it) and the rows depend on the bar width, so the
        two are computed again until the prefix no longer changes (in practice 1–2 rounds)."""
        self.right_rows = set()
        self.full_rows: set[int] = set()        # fit rows that wrapped because the next bar did not fit
        # the grid (uniform bar width, aligned columns) is shared by all the uniform sections
        uniform = [s for s in self.song.sections if self.section_mode(s) == "uniform"]
        asked = max([s.bars_per_line or self.bpl_default for s in uniform] or [4])
        self.max_prefix = self.prefix_width([Bar(4, 4, self.song.meta["key"])], True)
        # more bars per line than fit the page: fewer, the same in every row (bars_cap, fit_cap)
        self.bpl_caps: dict[str, int] = {}
        self.fit_caps: dict[int, int] = {}
        for sec in self.song.sections:
            if self.section_mode(sec) == "fit" and (sec.bars_per_line or self.bpl_default) > 4:
                self.fit_cap(sec)
        for _ in range(3):                      # prefix width and row breaks depend on each other
            room = self.page_w - 2 * self.st.margin - self.max_prefix
            self.bpl_caps["uniform"] = self.bars_cap(uniform, room)
            self.max_bars = min(asked, self.bpl_caps["uniform"])
            self.uniform_bw = room / self.max_bars
            self.layout = []
            self.full_rows = set()
            for sec in self.song.sections:
                self.bar_width = self.section_mode(sec)
                rows, bpl = self.build_rows(sec)
                self.layout.append((sec, rows, bpl))
            self.bar_width = self.song_bar_width
            flat = [(r, i == 0 and j == 0) for i, (sec, rows, _) in enumerate(self.layout) for j, r in enumerate(rows)
                    if self.section_mode(sec) == "uniform"]
            new_prefix = max(self.prefix_width(r, f) for r, f in flat) if flat else 60
            if abs(new_prefix - self.max_prefix) < 0.5:
                break
            self.max_prefix = new_prefix
        for sec in self.song.sections:          # said once per number asked, in the song's warnings
            n, cap = sec.bars_per_line or self.bpl_default, self.section_bpl(sec)
            note = f"{n} bars per line do not fit the page: {cap} per line"
            if cap < n and note not in self.song.warnings:
                self.song.warnings.append(note)

    def bar_widths(self, row, bpl, x):
        """Widths of the bars of a row starting at x. uniform: slots × grid width. fit: proportional
        to the beats (a 2/4 bar half as wide as a 4/4 one), never below a bar's need; a full row (bpl
        bars, or closed for lack of room) is stretched to the right margin by share(), a short last
        row keeps its natural widths instead of being spread out."""
        avail = self.page_w - self.st.margin - x
        if self.bar_width == "uniform":
            widths = [self.uniform_bw * self.slots(b, bpl) for b in row]
        else:
            base = avail / bpl
            ref = row[0].beats
            needs = [self.bar_need(b, i == 0) for i, b in enumerate(row)]
            prefs = [base * b.beats / ref + (self.bar_extra(b, i == 0) - 7) for i, b in enumerate(row)]
            widths = [max(p, n) for p, n in zip(prefs, needs)]
            if len(row) == bpl or id(row[0]) in self.full_rows or sum(widths) > avail:
                widths = self.share(prefs, needs, avail)
        return widths

    @staticmethod
    def share(prefs: list[float], needs: list[float], avail: float) -> list[float]:
        """Widths summing to `avail`, proportional to `prefs` but never below `needs`: bars that need
        more keep their need, the others share what is left. If even the needs do not fit, scale them."""
        if sum(needs) >= avail:
            k = avail / sum(needs)
            return [n * k for n in needs]
        fixed: set[int] = set()
        while True:
            left = avail - sum(needs[i] for i in fixed)
            free = [i for i in range(len(prefs)) if i not in fixed]
            total = sum(prefs[i] for i in free)
            widths = [needs[i] if i in fixed else prefs[i] * left / total for i in range(len(prefs))]
            short = [i for i in free if widths[i] < needs[i] - 1e-9]
            if not short:
                return widths
            fixed.update(short)

    # -- drawing -------------------------------------------------------------
    def run(self) -> DisplayList:
        """Lay out the whole song: plan the rows, then draw header (and a draft's text), sections and rows page by
        page."""
        self.plan()
        self.start()
        first_row = True
        last_bar = self.song.bars[-1] if self.song.bars else None
        boxes = None                         # the line of boxes being filled: (its top, next x, a short {ref} in it)
        for sec, rows, bpl in self.layout:
            self.bar_width = self.section_mode(sec)
            self.notation_mode = self.section_notation(sec)
            if not rows and not sec.text_after and len(self.header_lines(sec)[0]) == 1:
                boxes = self.draw_box(sec, boxes)
                continue
            boxes = None
            first_h = (self.texts_height(rows[0][0].text_before) + self.row_height(rows[0])) if rows else \
                self.texts_height(sec.text_after)     # a section without bars, or a short {ref}: its box only
            self.ensure(self.header_height(sec) + first_h)
            self.section_header(sec)
            self.y += self.label_gap(rows[0] if rows else None)
            self.going_on = sec
            for row in rows:
                h = self.row_height(row)
                if row[0].text_before:
                    self.ensure(self.texts_height(row[0].text_before) + h)   # the note stays with its row
                    self.draw_texts(row[0].text_before)
                self.ensure(h)
                self.draw_row(row, bpl, first_row, row[-1] is last_bar)
                first_row = False
                self.y -= h
            self.draw_texts(sec.text_after)
            self.going_on = None
            if sec.short:                    # a short {ref} is just its box: keep it apart from the next one
                self.y -= 8
        self.footer()
        self.c.save()
        dl = self.c.dl
        dl.fonts = self.used_fonts()
        dl.warnings = list(self.song.warnings)
        return dl

    def used_fonts(self) -> dict:
        """The faces the pages draw with, by name → file (for the PDF)."""
        names = fonts.fonts_for_theme(self.theme_name, self.font) | ({"Mono"} if self.song.draft_text is not None else set()) \
            | ({"HandScript"} if self.song.draft_notes else set())
        return {**self.draft_fonts, **{n: p for n, p in self.metrics.paths().items() if n in names}}

    def custom_section_colors(self) -> dict:
        """{section_colors: intro=#3366ff, verse=#33cc66, chorus=#ff9900, Bridge=#ff33cc}
        Keys match a section label, its type, or its group (verse, chorus, bridge, instrumental, frame)."""
        if not hasattr(self, "_custom_colors"):
            self._custom_colors = {}
            for part in re.split(r"[,;]", self.song.meta.get("section_colors", "")):
                k, _, v = part.partition("=")
                if k.strip() and re.fullmatch(r"#?[0-9a-fA-F]{6}", v.strip()):
                    self._custom_colors[k.strip().lower()] = hex_rgb(v.strip())
        return self._custom_colors

    def label_color(self, sec: Section) -> tuple:
        custom = self.custom_section_colors()
        if custom:
            # label, then (for a renamed {ref}) the label of the section it repeats, kind, group
            for key in (sec.label.lower(), sec.ref_label.lower(), sec.kind, SECTION_KIND_GROUP.get(sec.kind, "frame")):
                if key in custom:
                    return custom[key]
        if self.label_colors == "by_type":
            return hex_rgb(SECTION_PALETTE[SECTION_KIND_GROUP.get(sec.kind, "frame")])
        if self.label_colors.startswith("#"):
            return hex_rgb(self.label_colors)
        return self.th.accent

    def header_lines(self, sec: Section, cont: bool = False) -> tuple[list[str], str, bool]:
        """(lines of the label, note beside it, note on a line of its own). A label wider than the page
        goes on over more lines of the same box; a note that does not fit beside it goes below. `cont`: the
        label of a section that goes on from the page before, "← Name" ("<-" if the font has no arrow), no note."""
        th = self.th
        if cont:
            arrow = "←" if self.covers(th.label, "←") else "<-"
            label = f"{arrow} {sec.label}"
            room = self.page_w - 2 * self.st.margin - (14 if th.boxed_labels else 0)
            return (self.wrap(label, th.label, th.label_size, room) or [label]), "", False
        label = ("[R] " if sec.is_ref else "") + sec.label + (f"  x{sec.times}" if sec.times > 1 else "")
        pad = 14 if th.boxed_labels else 0
        room = self.page_w - 2 * self.st.margin - pad
        lines = [label]
        if self.text_width(label, th.label, th.label_size) > room:
            lines = self.wrap(label, th.label, th.label_size, room) or [label]
        key = self.key_text(sec.ref_key) if sec.ref_key else ""   # a short {ref}: its key, no bar shows it
        note = " - ".join(p for p in (key, sec.note) if p)
        below = bool(note) and len(lines) > 1
        return lines, note, below

    BOX_GAP = 10                             # between two boxes on the same line

    def header_width(self, sec: Section) -> float:
        """Width of a one-line header: the box and the note beside it."""
        lines, note, _ = self.header_lines(sec)
        pad = 14 if self.th.boxed_labels else 12 if self.th.outlined_labels else 0     # the box's sides (section_header)
        w = self.text_width(lines[0], self.th.label, self.th.label_size) + pad
        return w + (8 + self.text_width(note, self.th.note, 9.5) if note else 0)

    def draw_box(self, sec: Section, line):
        """A section without bars or text (a title alone, a short {ref}): beside the previous box if there is room and
        no {br} before it, to save space; else on a new line. Returns the line of boxes it is on."""
        w, L = self.header_width(sec), self.st.margin
        if line is None or sec.break_before or line[1] + w > self.page_w - L:
            self.ensure(self.header_height(sec))
            line = (self.y, L, False)
        top, x, short = line
        self.y = top
        self.section_header(sec, x)
        short = short or sec.short
        if short:                            # a short {ref} is just its box: keep it apart from what follows
            self.y -= 8
        return top, x + w + self.BOX_GAP, short

    def label_gap(self, row) -> float:
        """How much closer a section's first row goes to its label (Theme.label_gap_cut): only when the row has
        nothing over its chords that needs the room (annotations, endings, signs, a {text} line before it)."""
        if not self.th.label_gap_cut or not row or row[0].text_before:
            return 0.0
        if self.row_has_notes(row) or self.row_has_volta(row) or self.row_has_marks(row) or self.voicing_room(row):
            return 0.0
        return self.th.label_gap_cut

    def header_height(self, sec: Section, cont: bool = False) -> float:
        lines, _, below = self.header_lines(sec, cont)
        return self.st.section_height + (len(lines) - 1) * (self.th.label_size + 3) + (13 if below else 0)

    def section_header(self, sec: Section, x: float | None = None, cont: bool = False):
        th, L = self.th, self.st.margin if x is None else x
        lines, note, below = self.header_lines(sec, cont)
        step = th.label_size + 3
        lw = max(self.text_width(ln, th.label, th.label_size) for ln in lines)
        base = self.y - 17
        last = base - (len(lines) - 1) * step
        if th.boxed_labels:
            pad_x, h = 7, th.label_size + 8
            self.c.setFillColorRGB(*self.label_color(sec))
            self.c.roundRect(L, last - 5, lw + 2 * pad_x, h + base - last, 4, stroke=0, fill=1)
            for i, ln in enumerate(lines):
                self.text(L + pad_x, base - i * step, ln, th.label, th.label_size,
                          label_text_color(self.label_color(sec)), bold=True)
            lw += 2 * pad_x
        elif th.outlined_labels:            # grid: a box drawn with a line in the section's colour, lightly tinted
            pad_x, h = 6, th.label_size + 8
            color = self.label_color(sec)
            self.c.setStrokeColorRGB(*color)
            self.c.setFillColorRGB(*(1 - 0.12 * (1 - v) for v in color))
            self.c.setLineWidth(1.1)
            self.c.roundRect(L, last - 5, lw + 2 * pad_x, h + base - last, 2, stroke=1, fill=1)
            ink = outlined_text_color(color)
            for i, ln in enumerate(lines):
                self.text(L + pad_x, base - i * step, ln, th.label, th.label_size, ink)
            lw += 2 * pad_x
        else:
            for i, ln in enumerate(lines):
                self.text(L, base - i * step, ln, th.label, th.label_size, self.label_color(sec), bold=True)
        if note:
            self.text(L if below else L + lw + 8, last - 16 if below else base, note, th.note, 9.5, th.grey)
        self.y -= self.header_height(sec, cont)

    def draw_row(self, row, bpl, first_row, is_last_row):
        """Draw one row: the row start (clef, key, time; or TAB; or nothing for a later ending),
        the staff (or tablature lines), each bar, barlines and repeats, then what is shared by the
        whole row: ties across the line end, chord symbols and lyrics of notated bars on a single
        line, the "both" tablature underneath, endings and navigation marks above.

        The vertical room above the staff (`top`) is reserved first from what the row contains
        (notes above the staff, endings, marks), so nothing overlaps the row above."""
        has_volta = self.row_has_volta(row)
        mark_room = self.mark_room(row)
        row_top = self.y
        v_room = self.voicing_room(row)
        top = (self.y - 20 - self.notation_room(row)[0] - (self.VOLTA_ROOM if has_volta else 0) - mark_room
               - self.note_room(row) - v_room - self.annotation_room(row))
        # the keyboards printed over the row's chords (SPEC §2.4c): a lane at its top
        self.voicing_base = row_top - v_room + 2 if v_room else None
        self.voicing_next = 0.0
        self.cur_row_lyrics = self.row_has_lyrics(row)
        self.cur_row = row
        L = self.st.margin
        b0 = row[0]
        prev = key_signature(b0.prev_key) if b0.key_change else None
        natural_prefix = self.prefix_width(row, first_row)
        x = L + (self.max_prefix if self.bar_width == "uniform" else natural_prefix)
        widths = self.bar_widths(row, bpl, x)
        staff_end = x + sum(widths)
        if any(b.volta and b.volta.startswith("1.") for b in row):
            self.volta1_end = staff_end                # where the 1st ending's line ends
        left = L
        if id(b0) in self.right_rows:
            # 2nd ending: right-aligned under the 1st, drawn as bare bars (no clef/key);
            # the space on the left stays blank. It aligns with where the 1st ending's row really
            # ended (volta1_end), not with the margin: in fit mode that row may be shorter.
            full_end = (x + self.uniform_bw * bpl) if self.bar_width == "uniform" else self.page_w - self.st.margin
            if getattr(self, "volta1_end", None):
                full_end = self.volta1_end
            full_end = min(full_end, self.page_w - self.st.margin)
            x += max(0.0, full_end - staff_end)
            staff_end = x + sum(widths)                # a later ending longer than the 1st runs past it
            left = x                                   # just the bars: no clef, no key signature
            self.row_lines(left, x, widths, row, top)
            if not b0.repeat_start:
                self.barline(left, top, "single")
        elif self.notation_mode == "tab" and b0.notation:    # tablature: TAB instead of clef and key
            cx = left + self.tab_clef(left, top)
            cx += 6
            if first_row or b0.time_change:                  # centred on the six lines
                self.time_signature(cx, top - (self.TAB_H - self.STAFF_H) / 2, b0.num, b0.den)
            self.row_lines(left, x, widths, row, top)
        else:
            cx = left + self.clef(left, top)
            if b0.key_change:
                self.key_label(cx + 2, top, row, b0.key)
            cx += self.draw_key_signature(cx + 2, top, key_signature(b0.key), prev) + (4 if self.th.staff else 0)
            if (first_row and self.th.staff) or b0.time_change:
                self.time_signature(cx, top, b0.num, b0.den)
            self.row_lines(left, x, widths, row, top)
            if not self.th.staff and not b0.repeat_start:     # grid: each row is closed on the left too
                self.barline(x, top, "single")
        bx1 = x
        spans = []
        self.row_chords, self.row_lyrics, self.row_events = [], [], []
        self.hl_open = False                         # a ==highlight== never runs on into the next row
        self.row_tabs = []
        self.row_hi, self.row_lo = top, top - self.STAFF_H
        for i, b in enumerate(row):
            bx0, bx1 = bx1, bx1 + widths[i]
            spans.append((bx0, bx1))
            self.draw_bar(b, bx0, bx1, top, i == 0)
            if b.repeat_end:
                self.repeat_sign(bx1, top, "end")
                if b.repeat_end > 2:
                    txt = f"x{b.repeat_end}"
                    self.text(bx1 - 2 - self.text_width(txt, self.th.chord, 13), top + 18, txt, self.th.chord, 13,
                              bold=True)
            else:
                last = is_last_row and i == len(row) - 1
                self.barline(bx1, top, "final" if last else "double" if b.double_after else "single")
            if self.notation_mode == "tab" and (b.notation or (i + 1 < len(row) and row[i + 1].notation)):
                self.tab_barline(bx1 - (1.6 if b.repeat_end else 0), top - self.STAFF_H, top - self.TAB_H)
        self.flush_ties(bx1 - 2)          # a tie that crosses the end of the line
        self.draw_ties(x - 8, bx1 - 4)    # ties between chord symbols ([C~]); a carried one starts by the key
        # notated bars: one baseline for every chord symbol of the row, above its highest note, and one
        # for the lyrics, below its lowest note. Placing them per bar made a wavy line that was hard to
        # read (SPEC §4.8, "una sola linea per riga")
        if self.row_chords:
            chord_y = max(top + 10, self.row_hi + 5)
            annotated = any(e.note for *_, e in self.row_chords)
            for cx, chord, size, b, k, e in self.row_chords:
                end = self.draw_chord(cx, chord_y, chord, size) if chord else cx + size
                if e.note:                     # the annotation over its chord, highlighted (SPEC §2.4b)
                    self.annotation(cx + 1, chord_y + size * 0.95 + 2, e.note, b, e)
                self.hit("notechord", b, k, cx - 2, chord_y - size * 0.3, end + 2,
                         chord_y + size * 0.9 + (self.NOTE_SIZE + 4 if annotated else 0))
                if chord:
                    self.voicing(e, chord, cx, chord_y - size * 0.3, end, chord_y + size * 0.9)
        lyric_y = min(top - self.STAFF_H - 14, self.row_lo - 11)
        if self.row_lyrics:
            for lx, lyr, b, k, w in self.row_lyrics:
                self.words(lx, lyric_y, lyr, self.th.text, self.th.lyric_size, self.th.lyric_ink)
                # the syllable of stem k (DisplayList.hits "lyric": the visual editor edits it there)
                self.hit("lyric", b, k, lx - 2, lyric_y - 3, lx + w + 2, lyric_y + self.th.lyric_size + 1)
        if self.row_tabs:                  # "both": the tablature under the staff and its lyrics
            tab_top = (lyric_y - self.TAB_GAP) if self.row_lyrics else (self.row_lo - self.TAB_GAP)
            self.draw_row_tab(row, spans, left, tab_top)
        if has_volta:
            self.draw_voltas(row, spans, row_top - 4 - mark_room)
        if mark_room:
            self.draw_marks(row, spans, top + 8 if self.marks_low(row) else row_top - mark_room + 5)

    def hit(self, kind, b: Bar, stem, x0, y0, x1, y1):
        """Remember where a bar or a note was drawn (DisplayList.hits), for the app's note editor."""
        if id(b) in self.bar_index:
            dx = self.c.dx
            self.c.dl.hits.append((len(self.c.dl.pages) - 1, kind, self.bar_index[id(b)], stem, x0 + dx, y0, x1 + dx, y1))

    def draw_bar(self, b: Bar, bx0, bx1, top, first_in_row):
        """Draw one bar between bx0 and bx1: repeat start, a key or time change inside the row, then
        either its notes (draw_notation) or its chord symbols placed by beat, with rhythm slashes,
        annotations, fermatas and lyrics; a bar without chords is a continuation and shows %."""
        th = self.th
        ax = bx0 + 7
        if b.repeat_start:
            self.repeat_sign(bx0, top, "start")
            ax += 8
        if not first_in_row and b.key_change:
            self.key_label(ax, top, self.cur_row, b.key)
            ax += self.draw_key_signature(ax, top, key_signature(b.key), key_signature(b.prev_key))
        if not first_in_row and b.time_change:
            ax += self.time_signature(ax - 2, top, b.num, b.den) + 2
        right = bx1 - (12 if b.repeat_end else 3)
        self.hit("bar", b, -1, bx0, top - self.STAFF_H, bx1, top)
        if b.notation:
            self.draw_notation(b, ax, right, top)
            return
        cell = (right - ax) / b.beats
        mid = top - 2 * self.SP
        self.cur_mid = mid
        chords = [e for e in b.events if e.chord]

        alone = len(b.events) == 1 and b.events[0].chord is None     # a bar without chords: nothing to pick
        if alone and b.events[0].symbol in ("", "%"):     # the bar repeats (an empty bar, or a [%] filling it): %
            self.percent((ax + right) / 2, mid)

        # one chord size for the whole bar: the largest at which every chord fits
        size = th.chord_size
        for e in chords:
            nxt = [o for o in chords if o.start > e.start]
            limit = (ax + nxt[0].start * cell if nxt else right + 2) - (ax + e.start * cell) - 7
            w = self.event_width(e, th.chord_size)
            if w > limit:
                size = min(size, th.chord_size * limit / w)
        packed = {}
        if size < th.chord_size and self.packs(b, self.proportional_need(b)):   # smaller on their beats: side by side
            p_size, p_at = self.pack_chords(chords, ax, right, cell)
            if p_size > size:
                size, packed = p_size, p_at
        size = max(th.chord_min_size, size)

        def at(o) -> float:
            return packed.get(id(o), ax + o.start * cell)

        for k, e in enumerate(b.events):
            ex = at(e) - 1
            if not alone:
                # a symbol's place to pick spans the beats it was written for (a [_:1] the last-event rule
                # stretches to the end of a short bar is still one beat)
                beats = e.written or e.dur or 4 / b.den
                hw = self.event_width(e, size) if e.chord else (beats * cell - 4 if e.symbol else 12)
                self.hit("chord", b, k, ex - 2, mid - size * 0.6, ex + hw + 2, mid + size * 0.6)
            if e.chord:
                w = self.event_width(e, size)
                # chords sit on the middle of the staff (Fake Book style): a white patch hides the
                # staff lines under the symbol so it stays readable
                self.knockout(ex - 1.5, mid - size * 0.5, w + 3, size * 1.05)
                xr = self.draw_event(ex, mid - size * 0.34, e, size)
                self.row_events.append((e, ex, xr, mid + size * 0.55))
                if e.strokes:                            # rhythm slashes on the following beats
                    step = (e.dur or b.beats) / (e.strokes + 1)
                    for j in range(1, e.strokes + 1):     # (not k: the event's index, for its hits)
                        self.slash(ax + (e.start + j * step) * cell, mid)
                above = self.annotation_base(top, size)        # annotation: over the lyrics, if any, and the chord
                if e.note:
                    nxt = [o for o in chords if o.start > e.start and o.note]
                    room = (at(nxt[0]) - 4 if nxt else bx1 - 2) - ex
                    self.annotation(ex, above, self.fit(e.note, th.note, self.NOTE_SIZE, max(room, 12)), b, e)
                if e.fermata:                            # over the annotation, if any; over a large chord too
                    y = above - 2 + (11 * self.NOTE_SIZE / Layout.NOTE_SIZE if e.note else 0)
                    self.mark_glyph(ex + w / 2, max(y, top - 2 * self.SP + size * self.CHORD_TOP + 4), "fermata", center=True)
            else:
                if not alone and e.symbol == "/":       # the beat symbols, where they start, as a chord (SPEC §2.4)
                    self.slash(ex + 1, mid)
                elif not alone and e.symbol == "%":
                    self.knockout(ex - 1.5, mid - size * 0.5, self.text_width("%", th.chord, size) + 3, size * 1.05)
                    self.text(ex, mid - size * 0.34, "%", th.chord, size, bold=th.bold_chords)
                if e.note:                               # [% "note"]: a note on a repeated bar
                    self.annotation(ex + 2, top + (17 if self.cur_row_lyrics else 6),
                                    self.fit(e.note, th.note, self.NOTE_SIZE, bx1 - ex - 6), b, e)
            if e.lyric:
                nxt = [o for o in b.events if o.start > e.start and (o.lyric or o.chord)]
                room = (ax + nxt[0].start * cell - 1 if nxt else bx1) - ex - 4
                shown = self.fit(e.lyric, th.text, th.lyric_size, room)
                self.words(ex, top + 6, shown, th.text, th.lyric_size, th.lyric_ink)
                if not alone:                            # the words of event k ("lyric" hit, as above)
                    w = self.text_width(shown, th.text, th.lyric_size)
                    self.hit("lyric", b, k, ex - 2, top + 3, ex + w + 2, top + 7 + th.lyric_size)



class FragmentLayout(Layout):
    """A piece of a song on its own (the app's note and chord editors): no page header or footer, no section
    box, a page `width` points wide and tall enough for everything to stay on one page.
    `rows=(first, count)`: draw only those rows (the editors' pages); the others are drawn on a scratch
    surface, so ties, endings and carried chords stay right, and take no room. After run(): `row_count`
    (rows of the whole piece) and `bar_rows` (index in song.bars → row)."""

    SHOW_PLACEHOLDERS = True

    def __init__(self, song: Song, width: float = 560, rows: tuple[int, int] | None = None, **opts):
        opts.setdefault("style", Style(margin=14))
        super().__init__(song, **opts)
        self.page_w, self.page_h = width, 4000
        self.c = Surface((self.page_w, self.page_h), self.metrics)
        self.y = self.page_h - 6
        self.window = rows
        self.row_count = 0
        self.bar_rows: dict[int, int] = {}
        self.row_heights: list[float] = []   # every row's height (with its {text} lines), shown or not

    def header(self):
        pass

    def footer(self):
        pass

    def section_header(self, sec: Section, x: float | None = None, cont: bool = False):
        pass

    def run(self) -> DisplayList:
        self.plan()
        first_row = True
        last_bar = self.song.bars[-1] if self.song.bars else None
        real, scratch = self.c, Surface((self.page_w, self.page_h), self.metrics)
        k = 0
        for sec, rows, bpl in self.layout:
            self.bar_width = self.section_mode(sec)
            self.notation_mode = self.section_notation(sec)
            for row in rows:
                for b in row:
                    if id(b) in self.bar_index:
                        self.bar_rows[self.bar_index[id(b)]] = k
                shown = self.window is None or self.window[0] <= k < self.window[0] + self.window[1]
                self.c = real if shown else scratch
                h = self.row_height(row)
                self.row_heights.append(h + (self.texts_height(row[0].text_before) if row[0].text_before else 0))
                if row[0].text_before and shown:
                    self.draw_texts(row[0].text_before)
                y = self.y
                self.draw_row(row, bpl, first_row, row[-1] is last_bar)
                first_row = False
                self.y = y - h if shown else y
                k += 1
            self.c = real
            if self.window is None:
                self.draw_texts(sec.text_after)
        self.c = real
        self.row_count = k
        self.c.save()
        self.used = self.page_h - self.y + 8          # height actually drawn, in points
        n = self.window[1] if self.window else max(self.row_count, 1)
        # the tallest page of `n` rows: the editors keep the sheet this tall, so it does not jump between pages
        self.max_used = 14 + max((sum(self.row_heights[i:i + n]) for i in range(0, max(self.row_count, 1), n)),
                                 default=0)
        dl = self.c.dl
        dl.warnings = list(self.song.warnings)
        return dl


PAGE_FITS = ("none", "one", "two")
FIT_MIN = 0.25                       # smallest scale of a song fitted on one page


def layout_class(song: Song, view: str = "auto"):
    """The layout of a view: "lead" the lead sheet, "lyrics" words and chords, "chords" the grid of chords, "auto" the
    one the song asks for ({view: lyrics}, {view: chords}), the lead sheet if none."""
    chosen = song.meta.get("view", "lead") if view == "auto" else view
    if chosen == "lyrics":
        from .lyrics_view import LyricsLayout
        return LyricsLayout
    return ChordsLayout if chosen == "chords" else Layout


def chord_grid(song: Song) -> Song:
    """The song as a grid of chords (SPEC §4.9b): a copy where the notated bars are bars of chords (their chord symbols;
    a bar of notes without any goes on with the chord before) and no bar has words; annotations, signs and the form
    stay."""
    import copy
    from dataclasses import replace
    grid = copy.copy(song)                              # meta and warnings shared with the song
    grid.sections = []
    for sec in song.sections:
        s = copy.copy(sec)
        s.bars = []
        for bar in sec.bars:
            b = copy.copy(bar)
            b.notation = None
            b.events = [replace(e, lyric="") for e in bar.events] or [Event(None, 0.0, bar.beats)]
            s.bars.append(b)
        grid.sections.append(s)
    return grid


class ChordsLayout(Layout):
    """The chords view: the lead sheet of the song's chord grid (chord_grid), without notes and words."""

    def __init__(self, song: Song, **opts):
        super().__init__(chord_grid(song), **opts)


def layout_sheets(song: Song, columns: str = "1", orientation: str = "portrait", **opts) -> DisplayList:
    """The Page choices of the view (SPEC §4.2): one or two columns, the sheet upright or sideways. The lyrics view
    has real columns (the words run from one into the other) on a sheet turned as asked; the lead sheet's two columns
    are two of its pages side by side on the sheet (in landscape two whole pages of the paper, as the old
    page_fit "two"; upright two narrow ones), each shrunk by about 1/√2."""
    w, h = PAGE_SIZES.get(str(opts.get("paper", "A4")).lower(), PAGE_SIZES["a4"])
    sheet = (h, w) if orientation == "landscape" else (w, h)
    kind = layout_class(song, opts.pop("view", "auto"))
    if kind is not Layout:                            # the lyrics view: its own columns, on the sheet as turned
        return kind(song, page=sheet, columns=columns, **opts).run()
    if str(columns) != "2":
        return kind(song, page=sheet, **opts).run()
    # sideways: each half of the sheet is a whole page of the paper, shrunk to fit it (A4: by 1/√2); upright: by
    # 1/√2 as well, laid out narrower (√2 × half the sheet) and taller
    k = h / 2 / w if orientation == "landscape" else 2 ** -0.5
    return kind(song, page=(sheet[0] / 2 / k, sheet[1] / k), **opts).run().on_sheet(k, sheet, 2)


def layout_fitted(song: Song, fit: str, **opts) -> DisplayList:
    """The "Pages" choices of the view (SPEC §4.2): "one" the whole song on a single page, "two" landscape sheets
    with two pages side by side."""
    return layout_two_up(song, **opts) if fit == "two" else layout_one_page(song, **opts)


def layout_two_up(song: Song, **opts) -> DisplayList:
    """Landscape sheets with two pages side by side, as many as the song needs (4 pages: 2 sheets). Each page is laid
    out as wide as a normal one and shrunk to half a sheet; nothing is shrunk further to make the song fit."""
    w, h = PAGE_SIZES.get(str(opts.get("paper", "A4")).lower(), PAGE_SIZES["a4"])
    k = h / 2 / w
    return layout_class(song, opts.pop("view", "auto"))(song, page=(w, w / k), **opts).run().on_sheet(k, (h, w), 2)


def layout_one_page(song: Song, **opts) -> DisplayList:
    """The whole song on one page: everything is shrunk by the same factor, the largest that fits, never enlarged.
    A song that does not fit even at FIT_MIN keeps its normal pages, with a warning."""
    w, h = PAGE_SIZES.get(str(opts.get("paper", "A4")).lower(), PAGE_SIZES["a4"])
    warnings = list(song.warnings)
    kind = layout_class(song, opts.pop("view", "auto"))

    def at(k: float) -> DisplayList:
        song.warnings[:] = warnings                  # every attempt would add the same ones again
        return kind(song, page=(w / k, h / k), **opts).run()
    full = at(1.0)
    if len(full.pages) == 1:
        return full
    lo, hi = FIT_MIN, 1.0
    best = at(lo)
    if len(best.pages) > 1:
        full = at(1.0)
        msg = "page fit: the song is too long for one page"
        song.warnings.append(msg)
        full.warnings.append(msg)
        return full
    while hi - lo > 0.01:
        mid = (lo + hi) / 2
        dl = at(mid)
        if len(dl.pages) == 1:
            lo, best = mid, dl
        else:
            hi = mid
    return best.on_sheet(lo, (w, h))
