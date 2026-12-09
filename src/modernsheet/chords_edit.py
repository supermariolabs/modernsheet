"""Visual editing of the chord bars of a section (SPEC §8.2e): the section at the caret read
into an editable model, changed by small operations (the app's chord editor calls them from keys and
buttons), and written back.

Only the rows of bars that were changed are rewritten; every other line of the section (comments,
directive lines, notes blocks, MusicXML references, {text} lines) stays exactly as it was, and so do
the rows nobody touched. A row is kept as a sequence of items in source order (chords with the lyrics
after them, lyrics before the first chord, inline directives), so rewriting it loses nothing: chord
tokens keep their marks and annotation (SPEC §2.4b), directives stay where they were.

A row without bar lines (implicit mode, SPEC §2.6) is shown as it is; the first change turns it into
the same bars written with bar lines (the parser's own reading of it). A row the model cannot hold
(a section directive inside it, an implicit row with directives) is shown but locked.

Standard library only, no UI. The cursor is an insertion point (bar, index) between the chords of a
bar, as in the note editor (notes_edit.py); the current chord is the one just before it.
"""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field

from .formats import CURRENT, parse as parse_any
from .formats.v1 import (DIRECTIVE_LINE_RE, TOKEN_RE, _UNESC, escape_line,
                         section_directive, split_directive)

BAR_TOKENS = ("|", "||", "|:")


def is_bar_token(tk: str) -> bool:
    return tk in BAR_TOKENS or tk.startswith(":|")


def reescape(text: str) -> str:
    """Placeholders of escaped characters (formats.v1.escape_line) back to their backslash form."""
    return "".join("\\" + _UNESC[c] if c in _UNESC else c for c in text)


# =============================================================================
# A chord token: [<<(Name):dur~,,, fermata diamond "note"]
# =============================================================================
@dataclass
class Chord:
    name: str = ""                 # as written ("Gm7", "/", "%")
    dur: str | None = None         # as written, in notes of the time signature's denominator; None = auto
    push: int = 0
    optional: bool = False
    tie: bool = False
    strokes: int = 0
    fermata: bool = False
    diamond: bool = False
    note: str = ""
    voicing: str = ""              # the piano voicing as written, "$left=3,7 $right=9,b5" (SPEC §2.4c), kept

    @classmethod
    def read(cls, raw: str) -> "Chord":
        """The inside of [ ], as the parser reads it (Parser.event), keeping the written name and duration."""
        note = ""
        m = re.search(r'"([^"]*)"?', raw)
        if m:
            note, raw = " ".join(m.group(1).split()), raw[:m.start()] + " " + raw[m.end():]
        words = raw.split()
        head = words[0] if words else ""
        marks = {w.lower() for w in words[1:] if not w.startswith("$")}
        voicing = " ".join(w for w in words[1:] if w.startswith("$"))
        push = len(head) - len(head.lstrip("<"))
        head = head.lstrip("<")
        name, colon, dur = head.partition(":")
        tail = ""

        def strip_tail(s: str) -> str:
            nonlocal tail
            while s and s[-1] in "~,":
                tail, s = s[-1] + tail, s[:-1]
            return s
        dur, name = strip_tail(dur), strip_tail(name)
        optional = False
        if name.endswith("?"):
            optional, name = True, strip_tail(name[:-1])
        if len(name) > 2 and name.startswith("(") and name.endswith(")") and name.count("(") == name.count(")"):
            optional, name = True, strip_tail(name[1:-1]).removesuffix("?")
        return cls(name, dur.strip() or None, min(push, 2), optional, "~" in tail or "tie" in marks or "~" in marks,
                   tail.count(","), "fermata" in marks, "diamond" in marks or "<>" in marks, note, voicing)

    def write(self) -> str:
        name = f"({self.name})" if self.optional else self.name
        out = "<" * self.push + name + (f":{self.dur}" if self.dur else "") + ("~" if self.tie else "") + "," * self.strokes
        out += " fermata" if self.fermata else ""
        out += " diamond" if self.diamond else ""
        if self.voicing and self.name not in ("_", "/", "%", "N.C."):     # a symbol has no voicing
            out += f" {self.voicing}"
        out += f' "{self.note}"' if self.note else ""
        return f"[{out}]"


@dataclass
class Item:
    """One thing inside a bar, in source order: a chord (with the lyrics after it), lyrics before the
    first chord, or an inline directive."""
    kind: str                      # "chord" | "text" | "dir"
    chord: Chord | None = None
    text: str = ""                 # lyrics (after the chord, or before the first chord), or the {directive}


@dataclass
class RBar:
    items: list[Item] = field(default_factory=list)
    close: str | None = "|"        # the bar line after it ("|", "||", "|:", ":|", ":| x3"); None at the end of a row

    @property
    def chords(self) -> list[Item]:
        return [it for it in self.items if it.kind == "chord"]


@dataclass
class Row:
    line: int                      # index in the section's lines
    kind: str                      # "explicit" | "implicit" | "locked"
    raw: str                       # the source line (indentation included)
    opener: str | None = None      # bar line before the first bar
    bars: list[RBar] = field(default_factory=list)
    tail: list[Item] = field(default_factory=list)    # directives after the last bar line
    dirty: bool = False
    why: str = ""                  # locked: what the model cannot keep

    @property
    def indent(self) -> str:
        return self.raw[:len(self.raw) - len(self.raw.lstrip())]

    def write(self) -> str:
        parts = [self.opener] if self.opener else []
        for b in self.bars:
            for it in b.items:
                if it.kind == "chord":
                    parts.append(it.chord.write() + reescape(it.text.strip()))
                elif it.text.strip():
                    parts.append(reescape(it.text.strip()))
            if b.close:
                parts.append(b.close)
        parts += [reescape(it.text.strip()) for it in self.tail if it.text.strip()]
        return self.indent + " ".join(parts)


def read_row(index: int, raw: str) -> Row:
    """One line of music of the section as a Row: bars split as the parser splits them (explicit_line)."""
    line = escape_line(raw.strip())
    tokens = TOKEN_RE.findall(line)
    for tk in tokens:
        if tk.startswith("{") and section_directive(split_directive(tk[1:-1])[0]):
            return Row(index, "locked", raw, why=tk)
    if not any(is_bar_token(t) for t in tokens):
        if any(t.startswith("{") for t in tokens):
            return Row(index, "locked", raw, why="{…}")
        return Row(index, "implicit", raw)
    row = Row(index, "explicit", raw)
    cur: list[Item] = []
    opened = False
    for tk in tokens:
        if is_bar_token(tk):
            # as Parser.explicit_line: a bar line closes a bar if it has content, or (after the first bar
            # line) always, except "|:" which only opens a repeat. A bar line that closes nothing is kept
            # with the bar line before it (or as the row's opener), directives read since included
            content = any(it.kind == "chord" or (it.kind == "text" and it.text.strip()) for it in cur)
            if content or (opened and tk != "|:"):
                row.bars.append(RBar(cur, tk))
            else:
                extra = " ".join([it.text.strip() for it in cur if it.text.strip()] + [tk])
                if row.bars:
                    row.bars[-1].close = f"{row.bars[-1].close} {extra}"
                else:
                    row.opener = f"{row.opener} {extra}" if row.opener else extra
            cur = []
            opened = True
        elif tk.startswith("{"):
            cur.append(Item("dir", text=tk))
        elif tk.startswith("["):
            cur.append(Item("chord", Chord.read(tk[1:-1])))
        elif cur and cur[-1].kind in ("chord", "text"):
            cur[-1].text += tk
        else:
            cur.append(Item("text", text=tk))
    if any(it.kind == "chord" or (it.kind == "text" and it.text.strip()) for it in cur):
        row.bars.append(RBar(cur, None))
    else:
        row.tail = cur
    if not row.bars:
        return Row(index, "locked", raw, why="|")
    return row


# =============================================================================
# The section around the caret
# =============================================================================
@dataclass
class Found:
    start: int                     # line index of {start_of_…}
    end: int                       # line index of {end_of_…} (inclusive)
    key: str
    num: int
    den: int
    label: str


def find_section(source: str, line: int) -> Found | None:
    """The section containing line `line` (0-based) of the source, with the key and time in force where it
    starts (the last {key} / {time} before it)."""
    lines = source.splitlines()
    key, num, den = "C", 4, 4
    start, label = None, ""
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("#"):
            continue
        m = DIRECTIVE_LINE_RE.match(s)
        name, value = split_directive(m.group(1)) if m else ("", "")
        if m and section_directive(name):
            if name.startswith("start_of_"):
                if start is not None and start <= line < i:
                    return None                 # a section not closed before the next one
                start, label = i, value or name[9:].replace("_", " ").capitalize()
                continue
            if start is not None and start <= line <= i:
                return Found(start, i, key, num, den, label)
            start = None
            continue
        if start is None:
            for k in re.findall(r"\{\s*key\s*:\s*([^}]*)\}", s):
                k = k.strip()
                if re.fullmatch(r"[A-G][#b]?m?", k):
                    key = k
            for a, b in re.findall(r"\{\s*time\s*:\s*(\d+)\s*/\s*(\d+)\s*\}", s):
                num, den = int(a), int(b)
    return None


# =============================================================================
# The model of a section
# =============================================================================
class Section:
    """The lines of one section: rows of bars (Row) and everything else (kept as text)."""

    def __init__(self, lines: list[str], key: str = "C", num: int = 4, den: int = 4, label: str = "",
                 base_dir=None, files: dict | None = None, version: int | None = None):
        self.lines = list(lines)
        # the song's format (SPEC §2.14): [/] is a slash in v2, the stop in v1, where a stop is written [N.C.]
        self.version = version or CURRENT
        self.stop = "/" if self.version < 2 else "N.C."
        self.base_dir, self.files = base_dir, files        # for the {musicxml} bars of the section           # the section's source lines, {start_of_…} and {end_of_…} included
        self.key, self.num, self.den, self.label = key, num, den, label
        self.rows: dict[int, Row] = {}
        in_notes = False
        for i, raw in enumerate(self.lines):
            s = raw.strip()
            if i == 0 or i == len(self.lines) - 1 or not s or s.startswith("#"):
                continue
            if DIRECTIVE_LINE_RE.match(s):
                name = split_directive(s[1:-1])[0]
                in_notes = name == "start_of_notes" or (in_notes and name != "end_of_notes")
                continue
            if in_notes:
                continue
            self.rows[i] = read_row(i, raw)
        self.song = None
        self.bars: list[tuple[int, int]] = []    # song.bars index → (line, bar index in the row) or (line, -1)
        self.refresh()

    # -- text and preview -------------------------------------------------------
    HEAD = 3                                    # preview lines before the section: {format}, {key} and {time}

    def text(self) -> str:
        """The section's lines, with the changed rows rewritten (an emptied row disappears)."""
        out = []
        for i, raw in enumerate(self.lines):
            row = self.rows.get(i)
            if row and row.dirty:
                if row.bars:
                    out.append(row.write())
            else:
                out.append(raw)
        return "\n".join(out) + "\n"

    def preview_source(self) -> str:
        """Key and time in force, then the section as it would be written now (rows not yet removed,
        so that line numbers stay put: an emptied row is written as an empty line)."""
        out = []
        for i, raw in enumerate(self.lines):
            row = self.rows.get(i)
            out.append((row.write() if row.bars else "") if row and row.dirty else raw)
        return self.head() + "\n".join(out) + "\n"

    def head(self) -> str:
        """The HEAD lines of a preview: the song's format, the key and time in force."""
        return f"{{format: v{self.version}}}\n{{key: {self.key}}}\n{{time: {self.num}/{self.den}}}\n"

    def refresh(self) -> None:
        """Parse the preview and map its bars to rows: song.bars[i] ↔ self.bars[i]. An explicit row whose
        bars do not match the parser's is locked (never rewritten from a wrong model)."""
        self.song = parse_any(self.preview_source(), base_dir=self.base_dir, files=self.files)
        by_line: dict[int, list[int]] = {}
        for k, b in enumerate(self.song.bars):
            by_line.setdefault(b.line - 1 - self.HEAD, []).append(k)
        self.bars = [(0, -1)] * len(self.song.bars)
        for line, ks in by_line.items():
            row = self.rows.get(line)
            for j, k in enumerate(ks):
                self.bars[k] = (line, j if row else -1)
            if row and row.kind == "explicit" and len(ks) != len(row.bars):
                row.kind, row.why = "locked", "?"

    # -- converting an implicit row ---------------------------------------------
    def explicit(self, line: int) -> Row:
        """An implicit row written with bar lines, from the parser's reading of it (durations explicit
        where the even split would not give the same)."""
        row = self.rows[line]
        if row.kind != "implicit":
            return row
        bars = [b for b in self.song.bars if b.line - 1 - self.HEAD == line]
        names = [Chord.read(t[1:-1]) for t in TOKEN_RE.findall(escape_line(row.raw.strip())) if t.startswith("[")]
        new = Row(line, "explicit", row.raw, opener="|")
        for b in bars:
            rb = RBar([], "|")
            for e in b.events:
                if e.chord is None and not rb.items and e is b.events[0] and len(b.events) == 1:
                    rb.items.append(Item("text", text=e.lyric)) if e.lyric else None
                    continue
                # a chord or a beat symbol was written: its token; a continuation the parser made up: a %
                c = copy.deepcopy(names.pop(0)) if (e.chord is not None or e.symbol) and names else Chord("%")
                c.dur = None
                rb.items.append(Item("chord", c, text=e.lyric))
            new.bars.append(rb)
            self.set_durations(rb, [e.dur for e in b.events if not (e.chord is None and len(b.events) == 1)],
                               b.beats)
        new.dirty = True
        self.rows[line] = new
        return new

    def unit(self) -> float:
        return 4 / self.den                    # quarters per written unit

    def set_durations(self, rb: RBar, quarters: list[float], beats: float) -> None:
        """Write the fewest durations that give these lengths: none if the even split gives them,
        else all but the last (which takes the rest)."""
        chords = rb.chords
        if len(chords) != len(quarters) or not chords:
            return
        if self.resolve([None] * len(chords), beats) == quarters:
            return
        for it, q in zip(chords[:-1], quarters[:-1]):
            it.chord.dur = f"{q / self.unit():g}"

    def resolve(self, durs: list[float | None], beats: float) -> list[float]:
        """Lengths in quarters as the parser gives them (Parser.resolve), for durations in quarters or None."""
        fixed = sum(d for d in durs if d is not None)
        free = [i for i, d in enumerate(durs) if d is None]
        rest = max(0.0, beats - fixed)
        out = list(durs)
        if free:
            step = 2 / self.den
            share = int(rest / len(free) / step + 1e-9) * step
            for i in free[:-1]:
                out[i] = share
            out[free[-1]] = rest - share * (len(free) - 1)
        elif out and fixed < beats:
            out[-1] += beats - fixed
        return out

    def quarters(self, c: Chord) -> float | None:
        try:
            return float(c.dur) * self.unit() if c.dur else None
        except ValueError:
            return None


def position(items: list, item) -> int:
    """Where `item` is in `items`, by identity: two equal items ([C] [C], [%] [%]) are different places
    (list.index compares by value and finds the first)."""
    return next(i for i, x in enumerate(items) if x is item)


# =============================================================================
# Editing
# =============================================================================
@dataclass
class Cursor:
    bar: int = 0                   # index in song.bars (Section.bars)
    index: int = 0                 # insertion point among the bar's chords


class Locked(Exception):
    """The bar's row cannot be changed here (its reason in args[0])."""


class Editor:
    def __init__(self, section: Section, bar: int = 0):
        self.sec = section
        self.cur = Cursor(min(bar, max(len(section.bars) - 1, 0)), 0)
        self.history: list[tuple[Section, Cursor]] = []
        self.future: list = []                  # undone changes, for redo
        self.dropped: list = []
        self.dur: str | None = None             # duration for new chords (None = auto)

    # -- helpers ----------------------------------------------------------------
    def snapshot(self) -> None:
        """Remember the state before a change (for undo); a new change drops what could be redone."""
        self.history.append((copy.deepcopy(self.sec), Cursor(self.cur.bar, self.cur.index)))
        del self.history[:-100]
        self.dropped, self.future = self.future, []

    def undo(self) -> bool:
        if not self.history:
            return False
        self.future.append((self.sec, self.cur))
        self.sec, self.cur = self.history.pop()
        return True

    def redo(self) -> bool:
        """Do again the change undone last."""
        if not self.future:
            return False
        self.history.append((self.sec, self.cur))
        self.sec, self.cur = self.future.pop()
        return True

    def rbar(self, k: int | None = None, write: bool = False) -> RBar | None:
        """The model bar of song bar k (the cursor's by default); write=True: it is about to change
        (an implicit row is converted first, a locked one raises Locked)."""
        k = self.cur.bar if k is None else k
        if not self.sec.bars:
            return None
        line, j = self.sec.bars[k]
        row = self.sec.rows.get(line)
        if row is None or j < 0:
            if write:
                raise Locked("notes")
            return None
        if row.kind == "implicit" and write:
            row = self.sec.explicit(line)
        if row.kind == "locked" or row.kind == "implicit":
            if write:
                raise Locked(row.why or row.kind)
            return None
        if write:
            row.dirty = True
        return row.bars[j] if j < len(row.bars) else None

    def chords(self, k: int | None = None) -> list[Item]:
        """The chords of song bar k as the screen shows them (the parser's events, for any row)."""
        rb = self.rbar(k)
        if rb is not None:
            return rb.chords
        return []

    def count(self, k: int | None = None) -> int:
        """How many chords the bar has (for the cursor): from the model, or the parser for other rows."""
        k = self.cur.bar if k is None else k
        rb = self.rbar(k)
        if rb is not None:
            return len(rb.chords)
        b = self.sec.song.bars[k] if k < len(self.sec.song.bars) else None
        if b is None or b.notation or (len(b.events) == 1 and b.events[0].chord is None):
            return 0
        return len(b.events)                  # as the row will be written: a carried chord is a [%]

    def current(self) -> Item | None:
        """The chord before the cursor (for a row without bar lines: as it will be once written with them)."""
        i = self.cur.index - 1
        rb = self.rbar()
        if rb is None and i >= 0 and self.sec.bars:
            line, j = self.sec.bars[self.cur.bar]
            row = self.sec.rows.get(line)
            if row is not None and row.kind == "implicit" and j >= 0:
                tmp = copy.deepcopy(self.sec)
                bars = tmp.explicit(line).bars
                rb = bars[j] if j < len(bars) else None
        return rb.chords[i] if rb is not None and 0 <= i < len(rb.chords) else None

    def current_pos(self) -> tuple[int, int] | None:
        return (self.cur.bar, self.cur.index - 1) if self.cur.index > 0 else None

    def change(self, fn) -> None:
        """Apply fn to the bar's model (made writable), with an undo step; refreshes the mapping."""
        self.snapshot()
        try:
            rb = self.rbar(write=True)
            fn(rb)
        except Locked:
            self.history.pop()
            self.future = self.dropped          # nothing changed: what could be redone still can
            raise
        self.sec.refresh()
        self.cur.bar = min(self.cur.bar, len(self.sec.bars) - 1)
        self.cur.index = max(0, min(self.cur.index, self.count()))

    def on_current(self, fn) -> None:
        i = self.cur.index - 1
        if i < 0 or i >= self.count():
            return
        self.change(lambda rb: fn(rb.chords[i]) if i < len(rb.chords) else None)

    # -- moving -----------------------------------------------------------------
    def left(self) -> None:
        if self.cur.index > 0:
            self.cur.index -= 1
        elif self.cur.bar > 0:
            self.cur.bar -= 1
            self.cur.index = self.count()

    def right(self) -> None:
        if self.cur.index < self.count():
            self.cur.index += 1
        elif self.cur.bar < len(self.sec.bars) - 1:
            self.cur.bar += 1
            self.cur.index = 0

    def select(self, bar: int, index: int) -> None:
        self.cur = Cursor(bar, min(index + 1, self.count(bar)))

    def home(self) -> None:
        self.cur.index = 0

    def end(self) -> None:
        self.cur.index = self.count()

    # -- chords -----------------------------------------------------------------
    def insert(self, name: str) -> None:
        """A new chord after the cursor (with the duration chosen for new chords). Lyrics written
        before the first chord of a bar stay before it; end marks ({fine}…) stay after the last chord."""
        at = self.cur.index

        def go(rb: RBar):
            chords = rb.chords
            item = Item("chord", Chord(name, self.dur))
            if at < len(chords):
                pos = position(rb.items, chords[at])
            elif chords:
                pos = position(rb.items, chords[-1]) + 1
            else:
                texts = [k for k, it in enumerate(rb.items) if it.kind == "text"]
                pos = texts[0] if texts else len(rb.items)
            rb.items.insert(pos, item)
        self.change(go)
        self.cur.index = at + 1

    def set_name(self, name: str) -> None:
        name = "".join(name.split()).strip("[]")
        if name:
            self.on_current(lambda it: setattr(it.chord, "name", name))

    def set_duration(self, dur: str | None) -> None:
        """Duration of the current chord in units of the time signature (None = shared evenly), and of the next ones."""
        self.dur = dur
        self.on_current(lambda it: setattr(it.chord, "dur", dur))

    def toggle(self, mark: str) -> None:
        """optional, tie, fermata, diamond: on/off; push: 0 → 1 → 2 → 0; strokes: 0 … 4 → 0."""
        def go(it: Item):
            c = it.chord
            if mark == "push":
                c.push = (c.push + 1) % 3
            elif mark == "strokes":
                c.strokes = (c.strokes + 1) % 5
            else:
                setattr(c, mark, not getattr(c, mark))
        self.on_current(go)

    def set_note(self, text: str) -> None:
        text = " ".join(text.replace('"', "").replace("]", "").split())
        self.on_current(lambda it: setattr(it.chord, "note", text))

    def set_lyric(self, text: str) -> None:
        text = text.replace("[", "(").replace("]", ")").replace("|", "/").replace("{", "(").replace("}", ")")
        self.on_current(lambda it: setattr(it, "text", (" " + text.strip()) if text.strip() else ""))

    @staticmethod
    def remove(rb: RBar, i: int) -> None:
        """Remove chord i of the bar; its lyrics stay (after the item before it, or as lyrics of their own)."""
        it = rb.chords[i]
        k = position(rb.items, it)
        rb.items.pop(k)
        if it.text.strip():
            prev = rb.items[k - 1] if k > 0 and rb.items[k - 1].kind in ("chord", "text") else None
            if prev is not None:
                prev.text = prev.text.rstrip() + " " + it.text.strip()
            else:
                rb.items.insert(k, Item("text", text=it.text.strip()))

    def backspace(self) -> None:
        """⌫: the chord before the cursor; at the start of a bar with no chords (as a new one), the bar itself,
        as in the note editor; else the cursor goes back."""
        if self.cur.index > 0:
            i = self.cur.index - 1
            self.change(lambda rb: self.remove(rb, i))
            self.cur.index = i
        elif (rb := self.rbar()) is not None and not rb.chords and len(self.sec.bars) > 1:
            self.delete_bar()
        else:
            self.left()

    def delete(self) -> None:
        if self.cur.index < self.count():
            i = self.cur.index
            self.change(lambda rb: self.remove(rb, i))

    # -- bars and bar lines -----------------------------------------------------
    def row_of(self, k: int | None = None) -> tuple[Row, int]:
        line, j = self.sec.bars[self.cur.bar if k is None else k]
        return self.sec.rows[line], j

    def add_bar(self, copy_current: bool = False) -> None:
        """A new bar after the cursor's in the same row: empty (a continuation) or a copy of its chords.
        The bar line after the cursor's bar (a repeat end, a double bar) moves after the new one."""
        def go(rb: RBar):
            row, j = self.row_of()
            new = RBar(copy.deepcopy(rb.items) if copy_current else [], rb.close)
            if copy_current:
                new.items = [it for it in new.items if it.kind != "dir"]
            rb.close = "|"
            row.bars.insert(j + 1, new)
        self.change(go)
        self.cur = Cursor(min(self.cur.bar + 1, len(self.sec.bars) - 1), 0)

    def add_bar_before(self) -> None:
        """A new empty bar before the cursor's, in the same row, with the cursor in it. The bar line before the
        cursor's bar stays before the new one: a repeat starting there starts with the new bar (an empty bar cannot
        come just before a |:, SPEC §2.6)."""
        def go(rb: RBar):
            row, j = self.row_of()
            if j == 0 and not row.opener:
                row.opener = "|"                   # an empty first bar needs its bar line, or it is not read back
            row.bars.insert(j, RBar([], "|"))
        self.change(go)
        self.cur = Cursor(self.cur.bar, 0)

    def delete_bar(self) -> None:
        """Remove the cursor's bar (its bar line goes to the bar before, if it was a special one)."""
        if len(self.sec.bars) <= 1:
            return

        def go(rb: RBar):
            row, j = self.row_of()
            gone = row.bars.pop(j)
            if j > 0 and gone.close != "|":
                row.bars[j - 1].close = gone.close
        self.change(go)
        self.cur.bar = max(0, min(self.cur.bar - (1 if self.cur.bar else 0), len(self.sec.bars) - 1))
        self.cur.index = self.count()

    def repeat_end(self) -> None:
        """Toggle the end of a repeat after the cursor's bar (| ↔ :|)."""
        def go(rb: RBar):
            c = rb.close or "|"
            m = re.match(r":\|(\s*x\d+)?", c)
            rb.close = ("|" + c[m.end():]) if m else re.sub(r"^\|\|?", ":|", c)
        self.change(go)

    def double_bar(self) -> None:
        """Toggle a double bar after the cursor's bar (| ↔ ||)."""
        def go(rb: RBar):
            c = rb.close or "|"
            rb.close = ("|" + c[2:]) if c.startswith("||") else ("||" + c[1:]) if c.startswith("|") and \
                not c.startswith("|:") else c
        self.change(go)

    def repeat_start(self) -> None:
        """Toggle the start of a repeat on the cursor's bar: the bar line before it becomes |: (or back)."""
        def flip(c: str | None) -> str:
            c = c or ""
            if c == "|:":
                return "|"
            if c.endswith(" |:"):
                return c[:-3]
            return "|:" if c in ("", "|") else c + " |:"

        def go(rb: RBar):
            row, j = self.row_of()
            if j == 0:
                row.opener = flip(row.opener)
            else:
                row.bars[j - 1].close = flip(row.bars[j - 1].close)
        self.change(go)

    # -- inspection -------------------------------------------------------------
    def fill(self, k: int | None = None) -> int:
        """1 if the written durations of the bar go past its length, 0 otherwise."""
        rb = self.rbar(k)
        b = self.sec.song.bars[self.cur.bar if k is None else k]
        if rb is None:
            return 0
        fixed = sum(q for q in (self.sec.quarters(it.chord) for it in rb.chords) if q)
        return 1 if fixed > b.beats + 1e-9 else 0
