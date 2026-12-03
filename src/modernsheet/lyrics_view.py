"""The lyrics view (SPEC §4.9): the song as words with the chords above them, like a classic ChordPro sheet, with no
staff and no bar grid. It draws Section.lines (what the parser keeps of every source line), so each chord stays over its
syllable; header, section boxes, themes, sizes, transposition and pages are those of the lead sheet (layout.Layout)."""
from __future__ import annotations

import re
from dataclasses import dataclass

from .display import DisplayList
from . import fonts
from .layout import Layout
from .model import Event, Section, TextLine


@dataclass
class Atom:
    """What cannot be divided: a chord (or a sign) with the word, or piece of word, under it."""
    event: Event | None = None
    sign: str = ""                  # a bar line, a repeat or a mark, written on the chords' line
    text: str = ""
    ends: bool = False              # a line may break after it


def atoms(line: TextLine) -> list[Atom]:
    """The line in atoms. Between words, plain bar lines are left out (they would break the text); repeats stay."""
    words, out = line.has_words, []
    for seg in line.segs:
        if seg.kind == "text":
            text = re.sub(r"\s+", " ", seg.text)
            if text.startswith(" ") and (not out or out[-1].text.endswith(" ")):
                text = text[1:]                  # the spaces around a bar line that is not shown
            pieces = re.findall(r"\S+\s*|\s+", text) or [""]
            for i, piece in enumerate(pieces):
                a = Atom(seg.event if i == 0 else None, text=piece, ends=piece != piece.rstrip() or not words)
                if a.event is not None or piece.strip() or (out and piece):
                    out.append(a)
        elif not words or seg.kind == "mark" or seg.text not in ("|", "||"):
            out.append(Atom(sign=seg.text, ends=True))
    return out


class LyricsLayout(Layout):
    TEXT_SCALE = 1.3                # words are what one reads here: larger than under a staff
    CHORD_SCALE = 0.74
    CHORD_INK = (0.0, 0.31, 0.66)   # chords apart from the words at a glance (a darker blue than the boxes)
    GAP = 4.5                       # at least this between two chords, or between a chord and a sign
    INDENT = 16                     # of a line that goes on

    def run(self) -> DisplayList:
        self.text_size = self.th.lyric_size * self.TEXT_SCALE
        self.chord_text = self.th.chord_size * self.CHORD_SCALE
        self.free = 4.5 * self.row_spacing                       # free space under every line
        self.STAFF_H = self.chord_text * 1.4                     # no staff: the diamond follows the chords' size
        self.header()
        boxes = None
        for sec in self.song.sections:
            lines = [ln for ln in sec.lines]
            while lines and lines[-1].kind == "blank":
                lines.pop()
            if not lines or sec.short:
                if not sec.untitled:
                    boxes = self.draw_box(sec, boxes) if len(self.header_lines(sec)[0]) == 1 else self.alone(sec)
                continue
            boxes = None
            first = self.line_height(lines[0])
            if sec.untitled and not sec.is_ref:
                self.y -= 6
                self.ensure(first)
            else:
                self.ensure(self.header_height(sec) + first)
                self.section_header(sec)
                self.y -= 2
            for ln in lines:
                self.draw_line(ln)
            self.y -= 8
        self.footer()
        self.c.save()
        dl = self.c.dl
        dl.fonts = {n: p for n, p in self.metrics.paths().items() if n in fonts.fonts_for_theme(self.theme_name)}
        dl.warnings = list(self.song.warnings)
        return dl

    def alone(self, sec: Section) -> None:
        self.ensure(self.header_height(sec))
        self.section_header(sec)

    # -- one line ----------------------------------------------------------------
    @property
    def chord_height(self) -> float:
        return self.chord_text * 1.12

    @property
    def words_height(self) -> float:
        return self.text_size * 1.2

    def line_height(self, ln: TextLine) -> float:
        if ln.kind == "blank":
            return self.text_size * 0.7
        if ln.kind == "text":
            return self.texts_height([ln.text])
        if ln.kind == "mono":
            return self.text_size * 1.1
        top = any(s.kind != "text" or s.event is not None for s in ln.segs)
        return (self.chord_height if top else 0) + (self.words_height if ln.has_words else 0) + self.free

    def draw_line(self, ln: TextLine) -> None:
        if ln.kind == "blank":
            self.y -= self.line_height(ln)
        elif ln.kind == "text":
            self.draw_texts([ln.text])
        elif ln.kind == "mono":
            self.draw_mono(ln.text)
        else:
            for k, row in enumerate(self.rows_of(atoms(ln))):
                self.draw_row_of(row, self.INDENT if k else 0)

    def draw_mono(self, text: str) -> None:
        """A row of a tablature or grid: every character in a cell of the same width (the fonts of the sheet have no
        fixed-width face), shrunk if the row is wider than the page."""
        size = self.text_size * 0.8
        cell = size * 0.62
        room = self.page_w - 2 * self.st.margin
        if cell * len(text) > room:
            size, cell = size * room / (cell * len(text)), room / len(text)
        self.ensure(self.text_size * 1.1)
        self.y -= self.text_size * 1.1
        for i, ch in enumerate(text.expandtabs(4)):
            if ch != " ":
                w = self.text_width(ch, "Sans", size)
                self.text(self.st.margin + i * cell + (cell - w) / 2, self.y + 3, ch, "Sans", size, self.th.lyric_ink)

    def event_label(self, e: Event) -> str:
        return "N.C." if e.chord == "/" else ""

    def top_width(self, a: Atom) -> float:
        """Width on the chords' line: the chord with its marks and annotation, or the sign."""
        if a.sign:
            return self.text_width(a.sign, self.th.note, self.chord_text * 0.8)
        e = a.event
        if e is None:
            return 0.0
        w = self.text_width("N.C.", self.th.chord, self.chord_text * 0.85) if e.chord == "/" else \
            self.event_width(e, self.chord_text) if e.chord else 0.0
        if e.note:
            w += (self.GAP if w else 0) + self.text_width(e.note, self.th.note, self.NOTE_SIZE) + self.NOTE_SIZE * 0.4
        return w

    def advance(self, a: Atom) -> float:
        top = self.top_width(a)
        return max(self.text_width(a.text, self.th.text, self.text_size), top + self.GAP if top else 0.0)

    def rows_of(self, items: list[Atom]) -> list[list[Atom]]:
        """The line broken at the page width, between words only."""
        room = self.page_w - 2 * self.st.margin
        groups: list[list[Atom]] = [[]]
        for a in items:
            groups[-1].append(a)
            if a.ends:
                groups.append([])
        rows, width = [[]], 0.0
        for g in (g for g in groups if g):
            w = sum(self.advance(a) for a in g)
            if rows[-1] and width + w > room - (self.INDENT if len(rows) > 1 else 0):
                rows.append([])
                width = 0.0
            rows[-1] += g
            width += w
        return [r for r in rows if r]

    def draw_row_of(self, row: list[Atom], indent: float) -> None:
        top = any(a.sign or a.event is not None for a in row)
        words = any(a.text.strip() for a in row)
        h = (self.chord_height if top else 0) + (self.words_height if words else 0)
        self.ensure(h + self.free)
        chords_y = self.y - self.chord_text * 0.86
        words_y = self.y - (self.chord_height if top else 0) - self.text_size * 0.86
        x = self.st.margin + indent
        for i, a in enumerate(row):
            self.draw_top(a, x, chords_y)
            end = x
            if a.text.strip():
                end = self.text(x, words_y, a.text.rstrip(), self.th.text, self.text_size, self.th.lyric_ink)
            step = self.advance(a)
            # a chord wider than its syllable pulls the word apart: a hyphen says that it goes on
            if a.text.strip() and not a.ends and i + 1 < len(row) and row[i + 1].text[:1].strip():
                hyphen = self.text_width("-", self.th.text, self.text_size)
                if x + step - end > hyphen + 1:
                    self.text((end + x + step - hyphen) / 2, words_y, "-", self.th.text, self.text_size, self.th.grey)
            x += step
        self.y -= h + self.free

    def draw_top(self, a: Atom, x: float, y: float) -> None:
        if a.sign:
            self.text(x, y, a.sign, self.th.note, self.chord_text * 0.8, self.th.grey)
            return
        e = a.event
        if e is None:
            return
        if e.chord == "/":
            x = self.text(x, y, "N.C.", self.th.chord, self.chord_text * 0.85, self.th.grey) + self.GAP
        elif e.chord:
            ink, self.th.ink = self.th.ink, self.CHORD_INK
            self.cur_mid = y + self.chord_text * 0.36            # the diamond, at half the height of the chord
            x = self.draw_event(x, y, e, self.chord_text) + self.GAP
            self.th.ink = ink
        if e.note:
            self.annotation(x, y, e.note, None, e)
