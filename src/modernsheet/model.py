"""Data model: Song, Section, Bar, Event."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .musicxml import Notation

# =============================================================================
# Data model
# =============================================================================


NOTATIONS = ("staff", "both", "tab")     # notated bars: staff, staff + guitar tablature, tablature only
ROW_SPACINGS = {"compact": 0.75, "normal": 1.0, "wide": 1.3, "extra": 1.6}   # space between rows


def row_spacing_factor(value) -> float | None:
    """A row spacing as a factor of the normal one: a name (compact, normal, wide, extra), a percentage
    ("120%") or a number ("1.2"), between 0.5 and 3; None if not valid."""
    if isinstance(value, (int, float)):
        f = float(value)
    else:
        v = str(value).strip().lower()
        if v in ROW_SPACINGS:
            return ROW_SPACINGS[v]
        try:
            f = float(v[:-1]) / 100 if v.endswith("%") else float(v.replace(",", "."))
        except ValueError:
            return None
    return f if 0.5 <= f <= 3 else None


@dataclass
class Event:
    chord: str | None          # None = no new chord (continuation); "/" = stop
    start: float = 0.0         # beat offset inside the bar
    dur: float | None = None   # beats; None until resolved
    lyric: str = ""
    # rhythm marks and optional chords (inside the brackets: [<(C)~,, fermata], SPEC §2.4b)
    optional: bool = False     # printed in parentheses
    push: int = 0              # anticipation: 1 = an eighth early (<C), 2 = a sixteenth (<<C)
    tie: bool = False          # tied to the next chord (C~)
    strokes: int = 0           # rhythm slashes after the chord, one per comma (C,,,)
    fermata: bool = False
    diamond: bool = False      # let ring: diamond after the chord
    note: str = ""             # annotation: [A "1°"] → small text over the chord
    symbol: str = ""           # a beat symbol in place of a chord (SPEC §2.4): "_" a beat with no chord, not printed;
                               # "/" a slash; "%" a repeat sign. "" for chords and for lyrics before the first chord
    written: float | None = None   # the duration written (:n), in quarters: a [%:1] at the end of a short bar fills
                                   # it (dur) but shows one slash
    # piano voicing (SPEC §2.4c, voicing.py): the degrees each hand plays, [C7 $left=3,7 $right=9,b5]
    left: tuple[str, ...] = ()
    right: tuple[str, ...] = ()


@dataclass
class Bar:
    num: int
    den: int
    key: str
    events: list[Event] = field(default_factory=list)
    time_change: bool = False
    key_change: bool = False
    prev_key: str | None = None
    double_after: bool = False
    break_before: bool = False
    repeat_start: bool = False
    repeat_end: int = 0        # 0 = none, else total times played
    notation: "Notation | None" = None   # notated zone imported from MusicXML
    volta: str | None = None   # ending bracket starts here, label e.g. "1." or "1., 2."
    volta_end: str | None = None   # bracket ends here: "hook" (closed) or "open"
    marks_start: list[str] = field(default_factory=list)   # "segno" / "coda": signs at the start of the bar
    marks_end: list[tuple[str, str]] = field(default_factory=list)   # ("to_coda" | "fine" | "dc" | "ds", text)
    text_before: list[str] = field(default_factory=list)   # {text: …} lines shown above this bar's row
    line: int = 0              # source line (1-based) of the row that made the bar (the chord editor maps bars to rows)

    @property
    def beats(self) -> float:
        return self.num * 4 / self.den

    @property
    def has_chord(self) -> bool:
        return any(e.chord for e in self.events)


@dataclass
class Seg:
    """A piece of a source line, for the lyrics view: a chord with the text that follows it, text alone (event None), a bar
    line or repeat sign (kind "bar") or a mark such as "D.S. al Coda" (kind "mark")."""
    kind: str = "text"                   # text | bar | mark
    event: "Event | None" = None
    text: str = ""


@dataclass
class TextLine:
    """A line of the source as words and chords (lyrics view, SPEC §4.9). kind: music (words and/or chords), text ({text}),
    mono (tablature or grid of a ChordPro song, kept as typed), blank (between two stanzas)."""
    kind: str
    segs: list[Seg] = field(default_factory=list)
    text: str = ""

    @property
    def has_words(self) -> bool:
        return any(s.kind == "text" and s.text.strip() for s in self.segs)


@dataclass
class Section:
    kind: str
    label: str
    key: str
    bars: list[Bar] = field(default_factory=list)
    bars_per_line: int | None = None
    bar_width: str | None = None       # "uniform" | "fit": {bar_width} inside the section (else the song's)
    notation: str | None = None        # "staff" | "both" | "tab": {notation} inside the section (else the song's)
    text_after: list[str] = field(default_factory=list)    # {text: …} lines after the last row
    note: str = ""
    is_ref: bool = False
    ref_label: str = ""              # a {ref}: the label of the section it repeats (it may show another one)
    ref_line: int = 0                # a {ref}: its source line (1-based); the app frames its bars in the preview
    short: bool = False              # a {ref … short}: just the box (no bars: they are printed further up)
    ref_key: str = ""                # a short {ref} in another key than the original: that key
    times: int = 1
    lines: list[TextLine] = field(default_factory=list)      # the section as written, for the lyrics view
    untitled: bool = False           # no box in the lyrics view (a verse without a name)
    break_before: bool = False       # {br} before it: a box without bars starts a new line of boxes


@dataclass
class Link:
    """{link: URL | label $pdf}: a reference for the song (a recording, a video…), SPEC §2.2."""
    url: str
    label: str = ""            # shown in place of the URL
    pdf: bool = False          # also in the PDF's header (clickable); always in the app

    @property
    def text(self) -> str:
        return self.label or self.url


@dataclass
class Song:
    meta: dict = field(default_factory=dict)
    sections: list[Section] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    format: int = 1            # .chs format the file declares ({format: vN}; 1 if missing)
    tags: list[str] = field(default_factory=list)   # {tags: a, b}: lowercase, no duplicates
    midi: list = field(default_factory=list)        # {start_of_midi} … : midi.Step list, sent when the song opens
    key_written: bool = False  # the song's key comes from a {key} before the music (meta["key"] is C otherwise)
    links: list[Link] = field(default_factory=list)   # {link: …} lines, in order
    # {ext: file.txt} (or {draft: …}, SPEC §2.2c): the external file the song is in until it is written in .chs
    draft: bool = False
    draft_file: str = ""       # as written, relative to the song's folder
    draft_text: str | None = None   # the file's text, when it could be read (.txt)
    draft_pdf: str = ""        # the file's full path, a .pdf that is there (its pages drawn by pdf_pages)
    draft_source: str | None = None  # the draft's text as written (not transposed): for importing it as a song
    draft_song: "Song | None" = None   # a .txt that is a chordsheet.com source: converted, drawn as a grid of chords
    # a Modern Sheet PDF ({ext: file.pdf} with its .chs attached, SPEC §2.2c) seen transposed: that song, transposed,
    # drawn in place of the PDF's fixed pages (None at the written key: the pages themselves)
    draft_pdf_song: "Song | None" = None
    # {highlight: …} lines (SPEC §2.2d): highlighter strokes over the external PDF's pages, marks.Mark, in order
    draft_marks: list = field(default_factory=list)
    draft_notes: list = field(default_factory=list)   # {pen: …} lines: notes written with a pen there, marks.PenNote

    @property
    def bars(self) -> list[Bar]:
        return [b for s in self.sections for b in s.bars]

