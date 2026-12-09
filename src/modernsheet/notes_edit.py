"""Visual editing of a {start_of_notes} block (SPEC §2.12c): the block's text read into an editable model,
edited by small operations (the app's note editor calls them from keys and buttons), and written back.

The model keeps what the block says, not how it was typed: on writing, durations appear only where
they change, octaves are relative (with ' , or @N where needed) and chord symbols keep their exact text
(marks and annotations included). Bars stay where they are (an editor operation never moves notes to
another bar): a bar that does not fill its time signature is only reported, as the parser does.

A block the model cannot hold without losing something (comments, {time}/{key}/{tab_position} lines,
signs or other directives inside rows of notes) is refused with the reason: it stays editable as text.

Standard library only, no UI: the cursor is an insertion point (bar, index) between the events of a
bar, like a text cursor; the "current" event, which edits change, is the one just before it.
"""
from __future__ import annotations

import copy
import re
from dataclasses import dataclass, field
from fractions import Fraction

from .musicxml import STEPS, Note
from .notes import (B4, FIGURES, NoteReader, assign_lyrics, default_normal, figure_quarters, to_notes_text,
                    tokenize)
from .theory import key_signature

START, END = "{start_of_notes}", "{end_of_notes}"
NATURAL = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}   # semitones above C


def spell(num: int, sig: dict[str, int]) -> tuple[str, int, int]:
    """A MIDI note number as a written note (step, alter, octave; 60 = C4) in a key (`sig`: the key's
    alteration of every step): a note of the key if it is one (F# in G, Bb in F), else the natural (B in
    F), else a sharp, or a flat in the keys with flats."""
    pc = num % 12
    choice = next(((s, sig[s]) for s in STEPS if (NATURAL[s] + sig[s]) % 12 == pc), None) \
        or next(((s, 0) for s in STEPS if NATURAL[s] == pc), None)
    if choice is None:
        a = -1 if any(v < 0 for v in sig.values()) else 1
        choice = next((s, a) for s in STEPS if (NATURAL[s] + a) % 12 == pc)
    s, a = choice
    return s, a, (num - NATURAL[s] - a) // 12 - 1


# the piano palette (SPEC §2.12c): an octave of keys on the computer's keyboard, as music programs have it: the row
# Z X C V B N M the white keys, S D G H J above it the black ones; pitch class (0 = C) of each
PIANO_KEYS = {"Z": 0, "S": 1, "X": 2, "D": 3, "C": 4, "V": 5, "G": 6, "B": 7, "H": 8, "N": 9, "J": 10, "M": 11}


def midi_of(head: tuple[str, int, int]) -> int:
    """The MIDI number of a written note (step, alter, octave; C4 = 60)."""
    s, a, o = head
    return 12 * (o + 1) + NATURAL[s] + a


DIRECTIVE_RE = re.compile(r"^\{\s*([^:}]*?)\s*(?::\s*([^}]*?))?\s*\}$")


def fill_spaces(q: Fraction, at: Fraction = Fraction(0)) -> list[Ev]:
    """Placeholders as long as `q` quarters starting `at` quarters into the bar: each the longest figure that fits and
    starts on a multiple of itself (after an eighth on the beat: `_8 _4`, not `_4 _8`)."""
    out = []
    while q > 0:
        for fig in sorted(FIGURES):
            d = figure_quarters(fig, 0)
            if d <= q and at % d == 0 or fig == max(FIGURES):
                break
        d = min(d, q)
        out.append(Ev(fig=fig, space=True))
        q, at = q - d, at + d
    return out


def free(ev: Ev, first: Ev | None = None) -> bool:
    """A placeholder a note may take the place of: not in a group, and with no chord or syllable of its own (they
    would be lost; `first`, the one the note is written on, gives them to the note)."""
    return ev.space and not ev.tuplet and (ev is first or not (ev.chord or ev.lyric))


class Unsupported(ValueError):
    """The block holds something the visual editor would lose: edit it as text."""


@dataclass
class Ev:
    """One stem: a note, notes on one stem (`heads`, lowest first as written), or a rest (no heads)."""
    heads: list[tuple[str, int, int]] = field(default_factory=list)   # (step, alter, octave)
    fig: int = 4
    dots: int = 0
    tie: bool = False                 # tied to the next event
    chord: str | None = None          # chord symbol on this event: the text inside [ ], as written
    lyric: str = ""
    tuplet: tuple[int, int] | None = None
    group: int = 0                    # tuplet group (events of one 3( … ) share it); 0 = none
    strings: list[int | None] = field(default_factory=list)            # ~N per head
    bar_rest: bool = False            # R*: whole-bar rest
    space: bool = False               # `_`: a placeholder, a rest not printed (what a new bar is made of)

    @property
    def rest(self) -> bool:
        return not self.heads

    def quarters(self, bar_beats: Fraction) -> Fraction:
        if self.bar_rest:
            return bar_beats
        d = figure_quarters(self.fig, self.dots)
        return d * self.tuplet[1] / self.tuplet[0] if self.tuplet else d


@dataclass
class Measure:
    events: list[Ev] = field(default_factory=list)
    tail: list[str] = field(default_factory=list)   # chords after the last note (or a bar of chords only)
    repeat_start: bool = False
    repeat_end: int = 0
    double_bar: bool = False
    volta: str | None = None


@dataclass
class Block:
    measures: list[Measure]
    rows: list[int]                   # bars per row of the source (kept when writing)
    key: str = "C"
    num: int = 4
    den: int = 4
    indent: str = ""

    @property
    def bar_beats(self) -> Fraction:
        return Fraction(self.num * 4, self.den)

    # -- reading ----------------------------------------------------------------
    @classmethod
    def read(cls, text: str, key: str = "C", num: int = 4, den: int = 4) -> "Block":
        """The model of a block's text (with or without the {start_of_notes} / {end_of_notes} lines).
        Raises Unsupported for what the model cannot keep."""
        lines = text.splitlines()
        indent = ""
        body = []
        for ln in lines:
            s = ln.strip()
            if s in (START, END):
                indent = indent or ln[:len(ln) - len(ln.lstrip())]
                continue
            body.append(s)
        warnings: list[str] = []
        reader = NoteReader(key, warnings.append)
        beats = Fraction(num * 4, den)
        measures: list[Measure] = []
        rows: list[int] = []
        row_notes: list[list[Note]] = []          # per bar of the last row: the stem notes (for w:)
        row_events: list[list[Ev]] = []
        group = 0
        pending_repeat = False                  # |: waiting for the next bar (also on the next row)
        for s in body:
            if not s:
                continue
            if s.startswith("#"):
                raise Unsupported("comment")
            if s.startswith("w:"):
                if not row_notes:
                    raise Unsupported("w: line without notes")
                assign_lyrics(row_notes, s[2:], warnings.append)
                for evs, ns in zip(row_events, row_notes):
                    for ev, n in zip(evs, ns):
                        ev.lyric = n.lyric
                continue
            volta_row = bool(re.match(r"\{\s*volta\s*:[^}]*\}\s*\[?[^\s{]*", s)) and "|" in s
            if s.startswith("{") and not volta_row:    # a row may begin with its ending: {volta: 2} [C]R* | …
                m = DIRECTIVE_RE.match(s)
                raise Unsupported("{" + (m.group(1) if m else s) + "}")
            if not s.startswith(("|", ":")) and not volta_row:
                raise Unsupported(s.split()[0])
            row_start = len(measures)
            row_notes, row_events = [], []
            cur = Measure()
            cur_notes: list[Note] = []
            t = Fraction(0)
            opened = False
            pending: list[str] = []             # chords waiting for their note

            def close(force: bool) -> Measure | None:
                nonlocal cur, cur_notes, t, pending, pending_repeat
                reader.end_bar()
                if not (cur.events or pending or force):
                    return None
                cur.tail += pending
                cur.repeat_start = cur.repeat_start or pending_repeat
                pending_repeat = False
                measures.append(cur)
                row_notes.append(cur_notes)
                row_events.append(cur.events)
                done = cur
                cur, cur_notes, t, pending = Measure(), [], Fraction(0), []
                return done

            for tk in tokenize(s):
                if tk in ("|", "||", "|:") or tk.startswith(":|"):
                    done = close(force=opened and tk != "|:")
                    opened = True
                    last = done or (measures[-1] if measures else None)
                    if tk == "||" and last:
                        last.double_bar = True
                    elif tk == "|:":
                        pending_repeat = True
                    elif tk.startswith(":|") and last:
                        m = re.search(r"x(\d+)", tk)
                        last.repeat_end = int(m.group(1)) if m else 2
                elif tk.startswith("{"):
                    m = DIRECTIVE_RE.match(tk)
                    if m and m.group(1).lower() == "volta":
                        cur.volta = re.sub(r"\s+", "", m.group(2) or "")
                    else:
                        raise Unsupported(tk)
                elif tk.startswith("["):
                    pending.append(tk[1:-1].strip())
                elif tk.endswith("(") and tk[0].isdigit():
                    reader.open_tuplet(tk)
                    group += 1
                elif tk == ")":
                    reader.close_tuplet()
                else:
                    got = reader.read(tk, t, beats)
                    if not got:
                        raise Unsupported(tk)
                    notes, d = got
                    stem = notes[0]
                    ev = Ev(heads=[(n.step, n.alter, n.octave) for n in notes if n.step is not None],
                            fig=reader.fig, dots=reader.dots, tie=stem.tie_start,
                            tuplet=stem.tuplet, group=group if stem.tuplet else 0,
                            strings=[n.tab_string for n in notes if n.step is not None],
                            bar_rest=stem.measure_rest, space=stem.placeholder)
                    if pending:
                        if len(pending) > 1:            # two chords on one note: the model keeps one
                            raise Unsupported("[" + "] [".join(pending) + "]")
                        ev.chord = pending.pop()
                    cur.events.append(ev)
                    cur_notes.append(stem)
                    t += d
            if cur.events or pending:
                close(force=False)
            rows.append(len(measures) - row_start)
        reader.end_block()
        if pending_repeat:
            raise Unsupported("|:")
        return cls(measures, [r for r in rows if r], key, num, den, indent)

    # -- writing ----------------------------------------------------------------
    def notes_of(self, m: Measure) -> list[Note]:
        """The measure as `Note` objects (start, duration, ties, tuplets), as the reader makes them."""
        out: list[Note] = []
        t = Fraction(0)
        prev_tie: Ev | None = None
        for k, ev in enumerate(m.events):
            d = ev.quarters(self.bar_beats)
            typ = "whole" if ev.bar_rest else FIGURES[ev.fig]
            g_first = ev.group and (k == 0 or m.events[k - 1].group != ev.group)
            g_last = ev.group and (k == len(m.events) - 1 or m.events[k + 1].group != ev.group)
            if ev.rest:
                out.append(Note(None, start=float(t), dur=float(d), type=typ, dots=ev.dots,
                                measure_rest=ev.bar_rest, placeholder=ev.space, lyric=ev.lyric, tuplet=ev.tuplet,
                                tuplet_start=bool(g_first), tuplet_stop=bool(g_last)))
            else:
                for i, (s, a, o) in enumerate(ev.heads):
                    n = Note(s, a, o, start=float(t), dur=float(d), type=typ, dots=ev.dots, chord=i > 0,
                             tie_start=ev.tie, lyric=ev.lyric if i == 0 else "", tuplet=ev.tuplet,
                             tuplet_start=bool(g_first) and i == 0, tuplet_stop=bool(g_last) and i == 0,
                             tab_string=ev.strings[i] if i < len(ev.strings) else None)
                    n.tie_stop = bool(prev_tie and (s, a, o) in prev_tie.heads)
                    out.append(n)
            prev_tie = ev if ev.tie else None
            t += d
        return out

    def write(self) -> str:
        """The block's text, {start_of_notes} … {end_of_notes} included, with the rows of the source."""
        dicts = []
        prev_tie: Ev | None = None
        for m in self.measures:
            notes = self.notes_of(m)
            # a tie across the bar line: the first notes of this bar continue the last event of the previous one
            if prev_tie and m.events and not m.events[0].rest:
                for n in notes:
                    if n.start == 0 and (n.step, n.alter, n.octave) in prev_tie.heads:
                        n.tie_stop = True
            prev_tie = m.events[-1] if m.events and m.events[-1].tie else None
            starts, t = [], Fraction(0)
            for ev in m.events:
                starts.append(t)
                t += ev.quarters(self.bar_beats)
            harm = [(float(s), ev.chord) for s, ev in zip(starts, m.events) if ev.chord]
            harm += [(float(t) + 1, c) for c in m.tail]        # after the last note
            dicts.append(dict(notes=notes, harmonies=harm, repeat_start=m.repeat_start,
                              repeat_end=m.repeat_end, double_bar=m.double_bar, volta=m.volta))
        text = to_notes_text(dicts, self.key, rows=self.rows_for(len(dicts)))
        if self.indent:
            text = "".join(self.indent + ln if ln.strip() else ln for ln in text.splitlines(keepends=True))
        return text

    def rows_for(self, n: int) -> list[int]:
        """Bars per row for n bars: the rows of the source (kept up to date by the editor); if they do
        not add up, the last row takes the difference."""
        rows, out, left = [r for r in self.rows if r] or [4], [], n
        for r in rows:
            if left <= 0:
                break
            out.append(min(r, left))
            left -= out[-1]
        if left > 0:
            out[-1:] = [(out[-1] if out else 0) + left]
        return out

    def preview_source(self) -> str:
        """A song with just this block (its key and time), for drawing it in the note editor: its bars
        are the block's measures, in order (song.bars[i] is measures[i])."""
        return (f"{{key: {self.key}}}\n{{time: {self.num}/{self.den}}}\n{{start_of_verse: \u2063}}\n"
                f"{self.write()}{{end_of_verse}}\n")

    def spaces(self) -> list[Ev]:
        """A new bar: one placeholder per beat of the time signature (4/4 → four `_4`, 2/2 → two `_2`; a compound
        time, 6/8 9/8 12/8, → its dotted quarters), to be written over (Editor.insert)."""
        if self.den == 8 and self.num % 3 == 0 and self.num > 3:
            return [Ev(fig=4, dots=1, space=True) for _ in range(self.num // 3)]
        if self.den in FIGURES:
            return [Ev(fig=self.den, space=True) for _ in range(self.num)]
        return fill_spaces(self.bar_beats)

    # -- inspection -------------------------------------------------------------
    def beats_of(self, mi: int) -> Fraction:
        return sum((ev.quarters(self.bar_beats) for ev in self.measures[mi].events), Fraction(0))

    def fill(self, mi: int) -> int:
        """-1 the bar is short, 0 full (or empty: a continuation bar), 1 too long."""
        m = self.measures[mi]
        if not m.events:
            return 0
        b = self.beats_of(mi)
        return (b > self.bar_beats) - (b < self.bar_beats)

    def sig(self) -> dict[str, int]:
        s = key_signature(self.key)
        alt = {x: 0 for x in STEPS}
        for x in ("FCGDAEB"[:s] if s > 0 else ""):
            alt[x] = 1
        for x in ("BEADGCF"[:-s] if s < 0 else ""):
            alt[x] = -1
        return alt


# =============================================================================
# Editing: a cursor and operations
# =============================================================================
@dataclass
class Cursor:
    bar: int = 0
    index: int = 0                    # insertion point: 0 … len(events) of the bar


class Editor:
    """The operations of the note editor on a Block. Every operation returns nothing and leaves the
    cursor after what it inserted (or where it was); `undo()` goes back one operation."""

    def __init__(self, block: Block):
        self.block = block
        if not block.measures:
            block.measures.append(Measure(events=block.spaces()))
            block.rows = [1]
        first = block.measures[0].events
        # after the first bar's notes; before its placeholders if it has nothing else (a new block): written over
        self.cur = Cursor(0, 0 if first and all(e.space for e in first) else len(first))
        self.fig, self.dots = 4, 0
        self.group_on = False                   # "Group" switched on: the notes inserted make an irregular group
        self.group_evs: list[Ev] = []
        self.chord_on = False                   # "Chord" switched on: the next notes stack on one stem
        self.chord_ev: Ev | None = None         # the chord being written (a letter adds a note to it)
        self.history: list[tuple[Block, Cursor]] = []
        self.future: list = []                  # undone changes, for redo
        self.dropped: list = []

    # -- helpers ----------------------------------------------------------------
    def snapshot(self) -> None:
        """Remember the state before a change (for undo); a new change drops what could be redone."""
        self.history.append((copy.deepcopy(self.block), Cursor(self.cur.bar, self.cur.index)))
        del self.history[:-200]
        self.dropped, self.future = self.future, []

    def undo(self) -> bool:
        if not self.history:
            return False
        self.future.append((self.block, self.cur))
        self.block, self.cur = self.history.pop()
        return True

    def redo(self) -> bool:
        """Do again the change undone last."""
        if not self.future:
            return False
        self.history.append((self.block, self.cur))
        self.block, self.cur = self.future.pop()
        return True

    @property
    def measure(self) -> Measure:
        return self.block.measures[self.cur.bar]

    def current(self) -> Ev | None:
        """The event edits apply to: the one just before the cursor (none at the start of a bar)."""
        return self.measure.events[self.cur.index - 1] if self.cur.index > 0 else None

    def current_pos(self) -> tuple[int, int] | None:
        """(bar, index) of current(), for highlighting it."""
        return (self.cur.bar, self.cur.index - 1) if self.cur.index > 0 else None

    def previous_pitch(self) -> int:
        """Diatonic index of the last pitched note before the cursor (B4 if none): new notes go near it."""
        b, i = self.cur.bar, self.cur.index
        while b >= 0:
            evs = self.block.measures[b].events
            for ev in reversed(evs[:i]):
                if ev.heads:
                    s, _, o = ev.heads[0]
                    return o * 7 + STEPS.index(s)
            b -= 1
            if b >= 0:
                i = len(self.block.measures[b].events)
        return B4

    # -- moving -----------------------------------------------------------------
    def left(self) -> None:
        if self.cur.index > 0:
            self.cur.index -= 1
        elif self.cur.bar > 0:
            self.cur.bar -= 1
            self.cur.index = len(self.measure.events)

    def right(self) -> None:
        if self.cur.index < len(self.measure.events):
            self.cur.index += 1
        elif self.cur.bar < len(self.block.measures) - 1:
            self.cur.bar += 1
            self.cur.index = 0

    def select(self, bar: int, index: int) -> None:
        """Make event `index` of `bar` the current one (a click on a note)."""
        self.cur = Cursor(bar, min(index + 1, len(self.block.measures[bar].events)))

    def home(self) -> None:
        self.cur.index = 0

    def end(self) -> None:
        self.cur.index = len(self.measure.events)

    # -- inserting --------------------------------------------------------------
    def insert(self, ev: Ev) -> None:
        """Put `ev` at the cursor. Over placeholders (a new bar) it takes their place: as many as its length covers
        go, the rest of the last one stays as placeholders, and a chord or a syllable on the first one passes to it.
        With Group on too (the notes are plain until the group is made: toggle_group gives back what they save).
        Inside an irregular group, and with no placeholders after the cursor, it goes in between."""
        if self.group_on:
            self.group_evs.append(ev)
        self.snapshot()
        evs = self.measure.events
        i = self.cur.index
        if not ev.tuplet and i < len(evs) and evs[i].space and not evs[i].tuplet:
            first = evs[i]
            ev.chord = ev.chord or first.chord
            ev.lyric = ev.lyric or (first.lyric if ev.heads or ev.space else "")
            need, beats = ev.quarters(self.block.bar_beats), self.block.bar_beats
            got = Fraction(0)
            while got < need and i < len(evs) and free(evs[i], first):
                got += evs.pop(i).quarters(beats)
            at = sum((e.quarters(beats) for e in evs[:i]), Fraction(0)) + need
            evs[i:i] = fill_spaces(got - need, at) if got > need else []
        evs.insert(self.cur.index, ev)
        self.cur.index += 1

    def note(self, step: str) -> None:
        """A new note named `step` after the cursor: the pitch of the key (Bb in F), in the octave
        nearest to the previous note, with the current duration. With "Chord" on, the first note starts
        a chord and the next ones go on its stem (add_head), until "Chord" is switched off."""
        step = step.upper()
        if self.chord_on and self.chord_ev is not None and self.current() is self.chord_ev:
            self.add_head(step)
            return
        idx = STEPS.index(step)
        ref = self.previous_pitch()
        base = (ref - idx) // 7
        octave = min((base, base + 1), key=lambda o: abs(o * 7 + idx - ref))
        ev = Ev([(step, self.block.sig()[step], octave)], self.fig, self.dots, strings=[None])
        self.insert(ev)
        if self.chord_on:
            self.chord_ev = ev

    def midi_note(self, num: int) -> None:
        """A note played on a MIDI keyboard (note number, 60 = C4): written at that exact pitch, spelt in
        the key (spell), with the current duration; with "Chord" on it goes on the chord's stem."""
        head = spell(num, self.block.sig())
        if (ev := self.building()) is not None:
            if head not in ev.heads:
                self.snapshot()
                ev.heads.append(head)
                ev.strings.append(None)
            return
        ev = Ev([head], self.fig, self.dots, strings=[None])
        self.insert(ev)
        if self.chord_on:
            self.chord_ev = ev

    def previous_midi(self) -> int | None:
        """MIDI number of the last note before the cursor (its first head), None if there is none."""
        b, i = self.cur.bar, self.cur.index
        while b >= 0:
            for ev in reversed(self.block.measures[b].events[:i]):
                if ev.heads:
                    return midi_of(ev.heads[0])
            b -= 1
            if b >= 0:
                i = len(self.block.measures[b].events)
        return None

    def piano_name(self, pc: int) -> tuple[str, int]:
        """What a key of the piano palette writes in this key (step, alter): C# or Db as the key wants (spell)."""
        s, a, _ = spell(60 + pc, self.block.sig())
        return s, a

    def piano(self, pc: int, add: bool = False) -> None:
        """A key of the piano palette (pitch class, 0 = C): the note in the octave nearest to the note before (the
        middle C's octave if there is none), spelt in the key, as a MIDI keyboard's (midi_note). With `add` (⇧), or
        while a chord is built, it goes on the chosen note's stem, the nearest above its top note."""
        ev = self.current()
        if (add and ev is not None and ev.heads) or self.building() is not None:
            top = max(midi_of(h) for h in ev.heads)
            num = top + ((pc - top) % 12 or 12)
            head = spell(num, self.block.sig())
            if head not in ev.heads:
                self.snapshot()
                ev.heads.append(head)
                ev.strings.append(None)
            return
        ref = self.previous_midi()
        if ref is None:
            num = 60 + pc
        else:
            up = ref + (pc - ref) % 12
            num = up if up - ref <= ref - (up - 12) else up - 12
        self.midi_note(num)

    # -- chords (notes on one stem) ----------------------------------------------
    def toggle_chord(self) -> bool:
        """Switch "Chord" on or off (back to single notes); returns the new state. On, the notes typed next
        stack on one stem: on the chosen note, if there is one (it becomes the chord's first note),
        otherwise on the first note typed."""
        self.chord_on = not self.chord_on
        ev = self.current()
        self.chord_ev = ev if self.chord_on and ev is not None and ev.heads else None
        return self.chord_on

    def building(self) -> Ev | None:
        """The chord being written, if it is the current event (its last note is the one edits apply to)."""
        ev = self.current()
        return ev if self.chord_on and ev is not None and ev is self.chord_ev else None

    def rest(self, bar: bool = False) -> None:
        self.insert(Ev([], 1 if bar else self.fig, 0 if bar else self.dots, bar_rest=bar))

    def space(self) -> None:
        """A placeholder `_` with the current duration: time kept, nothing printed (SPEC §2.12b)."""
        self.insert(Ev([], self.fig, self.dots, space=True))

    def add_head(self, step: str) -> None:
        """Another note on the stem of the current event, the nearest above its top note."""
        ev = self.current()
        if not ev or ev.rest:
            return
        self.snapshot()
        step = step.upper()
        s, _, o = ev.heads[-1]
        top = o * 7 + STEPS.index(s)
        idx = STEPS.index(step)
        octave = (top - idx) // 7 + 1
        if octave * 7 + idx <= top:
            octave += 1
        if (step, self.block.sig()[step], octave) not in ev.heads:
            ev.heads.append((step, self.block.sig()[step], octave))
            ev.strings.append(None)

    # -- irregular groups (tuplets) ----------------------------------------------
    def group_notes(self) -> list[tuple[int, int]]:
        """(bar, index) of the notes inserted since "Group" was switched on that are still there, in the bar
        of the first one and next to each other (what switching it off will group)."""
        pos = []
        for e in self.group_evs:
            for b, m in enumerate(self.block.measures):
                for i, x in enumerate(m.events):
                    if x is e:
                        pos.append((b, i))
        if not pos:
            return []
        pos.sort()
        run = [pos[0]]
        for b, i in pos[1:]:
            if b == run[-1][0] and i == run[-1][1] + 1:
                run.append((b, i))
        return run

    def toggle_group(self) -> int:
        """Switch "Group" on (the chosen note, if there is one and it is not in a group already, and the
        next notes inserted are collected) or off: the collected notes become one irregular group, N notes in
        the time of the usual M (3 in 2, 5 in 4, 6 in 4…). Returns N (0 if nothing was grouped: fewer than
        2 notes, or the notes already in a group)."""
        if not self.group_on:
            ev = self.current()
            self.group_on = True
            self.group_evs = [ev] if ev is not None and not ev.tuplet and not ev.bar_rest else []
            return 0
        run = self.group_notes()
        self.group_on, self.group_evs = False, []
        evs = [self.block.measures[b].events[i] for b, i in run]
        if len(evs) < 2 or any(e.tuplet or e.bar_rest for e in evs):
            return 0
        self.snapshot()
        gid = 1 + max((e.group for m in self.block.measures for e in m.events), default=0)
        n, beats = len(evs), self.block.bar_beats
        old = sum((e.quarters(beats) for e in evs), Fraction(0))
        for e in evs:
            e.tuplet, e.group = (n, default_normal(n)), gid
        # what the group saves (3 eighths in the time of 2) goes back to the placeholders after it
        self.refit(run[-1][0], run[-1][1] + 1, old - sum((e.quarters(beats) for e in evs), Fraction(0)))
        return n

    def ungroup(self) -> bool:
        """Undo the irregular group of the current note: its notes go back to their plain durations."""
        ev = self.current()
        if ev is None or not ev.group:
            return False
        self.snapshot()
        gid, beats = ev.group, self.block.bar_beats
        members = [(i, e) for i, e in enumerate(self.measure.events) if e.group == gid]
        old = sum((e.quarters(beats) for _, e in members), Fraction(0))
        for _, e in members:
            e.tuplet, e.group = None, 0
        # the notes get their plain lengths back: the placeholders after them make room
        self.refit(self.cur.bar, members[-1][0] + 1, old - sum((e.quarters(beats) for _, e in members), Fraction(0)))
        return True

    # -- deleting ---------------------------------------------------------------
    def backspace(self) -> None:
        """Delete the event before the cursor; at the start of an empty bar, the bar itself. While a chord
        is being written, only its last note (the whole chord when one is left)."""
        if (ev := self.building()) is not None and len(ev.heads) > 1:
            self.snapshot()
            ev.heads.pop()
            del ev.strings[len(ev.heads):]
            return
        if self.cur.index > 0:
            self.snapshot()
            del self.measure.events[self.cur.index - 1]
            self.cur.index -= 1
        elif all(e.space for e in self.measure.events) and len(self.block.measures) > 1:
            self.delete_bar()                    # at the start of a bar with nothing written (placeholders): the bar
        else:
            self.left()

    def delete(self) -> None:
        """Delete the event after the cursor."""
        if self.cur.index < len(self.measure.events):
            self.snapshot()
            del self.measure.events[self.cur.index]

    # -- changing the current event ---------------------------------------------
    def change(self, fn) -> None:
        ev = self.current()
        if ev is None:
            return
        self.snapshot()
        fn(ev)

    def semitone(self, n: int) -> None:
        """↑ ↓ (SPEC §2.12c): move the current note n semitones, chromatically, spelt in the key as the piano keys
        are (spell: in F, B → Bb → A; in G, F → F#). Building a chord: only its last note."""
        only = len(ev.heads) - 1 if (ev := self.building()) is not None else None
        sig = self.block.sig()

        def go(ev: Ev):
            ev.heads = [h if only is not None and i != only else spell(midi_of(h) + n, sig)
                        for i, h in enumerate(ev.heads)]
        if (ev := self.current()) is not None and ev.heads:
            self.change(go)

    def step(self, n: int) -> None:
        """Move the current note n diatonic steps (with the key's accidental); 7 = an octave."""
        only = len(ev.heads) - 1 if (ev := self.building()) is not None else None   # building a chord: its last note

        def go(ev: Ev):
            sig = self.block.sig()
            out = []
            for i, (s, a, o) in enumerate(ev.heads):
                if only is not None and i != only:
                    out.append((s, a, o))
                    continue
                d = o * 7 + STEPS.index(s) + n
                ns = STEPS[d % 7]
                out.append((ns, a if n % 7 == 0 else sig[ns], d // 7))
            ev.heads = out
        if (ev := self.current()) is not None and ev.heads:
            self.change(go)

    def accidental(self, alter: int) -> None:
        """Set the alteration of the current note (♯ 1, ♭ -1, ♮ 0); the same key again goes back to the key's."""
        k = len(ev.heads) - 1 if (ev := self.building()) is not None else 0     # building a chord: its last note

        def go(ev: Ev):
            sig = self.block.sig()
            s, a, o = ev.heads[k]
            ev.heads[k] = (s, sig[s] if a == alter and alter != sig[s] else alter, o)
        if (ev := self.current()) is not None and ev.heads:
            self.change(go)

    def respace(self, old: Fraction) -> None:
        """After the current event changed length from `old`: if placeholders follow it, they take up the difference
        (more of them for a shorter note, fewer for a longer one), so that the bar keeps its length."""
        i = self.cur.index
        if i > 0:
            self.refit(self.cur.bar, i, old - self.measure.events[i - 1].quarters(self.block.bar_beats))

    def refit(self, bar: int, i: int, diff: Fraction) -> None:
        """The events before index `i` of a bar got `diff` quarters shorter (longer if negative): the placeholders
        from `i` on (the first ones after it, if notes come in between) take it up, so that the bar keeps its
        length. Nothing if no placeholder follows. The cursor, if it is after them in that bar, keeps its event."""
        evs = self.block.measures[bar].events
        i = next((j for j in range(i, len(evs)) if evs[j].space and not evs[j].tuplet), len(evs))
        if not diff or i >= len(evs):
            return
        beats, n = self.block.bar_beats, len(evs)
        at = sum((e.quarters(beats) for e in evs[:i]), Fraction(0))
        if diff > 0:
            evs[i:i] = fill_spaces(diff, at)
        else:
            got = Fraction(0)
            while got < -diff and i < len(evs) and free(evs[i]):
                got += evs.pop(i).quarters(beats)
            evs[i:i] = fill_spaces(got + diff, at) if got > -diff else []
        if self.cur.bar == bar and self.cur.index > i:
            self.cur.index = max(i, self.cur.index + len(evs) - n)

    def duration(self, fig: int) -> None:
        """Set the figure of the current event (and of the next ones inserted)."""
        self.fig, self.dots = fig, 0
        def go(ev: Ev):
            old = ev.quarters(self.block.bar_beats)
            ev.fig, ev.dots, ev.bar_rest = fig, 0, False
            self.respace(old)
        self.change(go)

    def dot(self) -> None:
        """Add a dot to the current event (up to two), or remove them."""
        def go(ev: Ev):
            old = ev.quarters(self.block.bar_beats)
            ev.dots = (ev.dots + 1) % 3 if ev.fig < 32 or ev.dots else 0
            self.fig, self.dots = ev.fig, ev.dots
            self.respace(old)
        self.change(go)

    def set_dots(self, n: int) -> None:
        """The "." and ".." buttons: one or two dots on the current event, none if it already has them (a 64th
        takes none)."""
        def go(ev: Ev):
            old = ev.quarters(self.block.bar_beats)
            ev.dots = 0 if ev.dots == n or ev.fig >= 64 else n
            self.fig, self.dots = ev.fig, ev.dots
            self.respace(old)
        self.change(go)

    def toggle_tie(self) -> None:
        if (ev := self.current()) is not None and ev.heads:
            self.change(lambda e: setattr(e, "tie", not e.tie))

    def to_rest(self) -> None:
        """Turn the current note into a rest of the same length (or a rest into a B4)."""
        def go(ev: Ev):
            if ev.heads:
                ev.heads, ev.strings, ev.tie, ev.lyric = [], [], False, ""
            else:
                ev.heads, ev.strings, ev.bar_rest, ev.space = [("B", self.block.sig()["B"], 4)], [None], False, False
        self.change(go)

    def set_chord(self, text: str | None) -> None:
        """The chord symbol over the current event (text inside the brackets; empty or None removes it)."""
        text = (text or "").strip().strip("[]").strip() or None
        self.change(lambda e: setattr(e, "chord", text))

    def set_lyric(self, text: str) -> None:
        text = "".join(text.split())
        self.change(lambda e: setattr(e, "lyric", text if e.heads or e.space else ""))

    # -- bars ---------------------------------------------------------------------
    def add_bar_before(self) -> None:
        """A new bar (of placeholders) before the cursor's bar, with the cursor at its start."""
        self.snapshot()
        b = self.cur.bar
        self.block.measures.insert(b, Measure(events=self.block.spaces()))
        self.grow_row(b, 1)
        self.cur = Cursor(b, 0)

    def add_bar(self) -> None:
        """A new bar (of placeholders) after the cursor's bar, with the cursor at its start."""
        self.snapshot()
        b = self.cur.bar
        self.block.measures.insert(b + 1, Measure(events=self.block.spaces()))
        self.grow_row(b, 1)
        self.cur = Cursor(b + 1, 0)

    def duplicate_bar(self) -> None:
        """A copy of the cursor's bar after it (its notes, chords and syllables; a group gets an id of its own), the
        cursor at its start. Its bar lines (repeats, double bar, ending) stay with the original."""
        self.snapshot()
        b = self.cur.bar
        events = copy.deepcopy(self.block.measures[b].events)
        ids = {}
        top = max((e.group for m in self.block.measures for e in m.events), default=0)
        for e in events:
            if e.group:
                e.group = ids.setdefault(e.group, top + len(ids) + 1)
        self.block.measures.insert(b + 1, Measure(events=events, tail=list(self.block.measures[b].tail)))
        self.grow_row(b, 1)
        self.cur = Cursor(b + 1, 0)

    def repeat_start(self) -> None:
        """|: on the cursor's bar, or away (SPEC §2.12c: the same bar lines as the chord rows)."""
        self.snapshot()
        self.measure.repeat_start = not self.measure.repeat_start

    def repeat_end(self) -> None:
        """:| after the cursor's bar, or away."""
        self.snapshot()
        m = self.measure
        m.repeat_end = 0 if m.repeat_end else 2
        if m.repeat_end:
            m.double_bar = False

    def double_bar(self) -> None:
        """|| after the cursor's bar, or away (in place of a :|)."""
        self.snapshot()
        m = self.measure
        m.double_bar = not m.double_bar
        if m.double_bar:
            m.repeat_end = 0

    def delete_bar(self) -> None:
        if len(self.block.measures) <= 1:
            return
        self.snapshot()
        b = self.cur.bar
        del self.block.measures[b]
        self.grow_row(b, -1)
        self.cur.bar = max(0, b - 1)
        self.cur.index = len(self.measure.events) if b > 0 else 0

    def grow_row(self, bar: int, delta: int) -> None:
        """Keep the rows of the source: the row holding `bar` gets (or loses) the bar."""
        rows = self.block.rows or [len(self.block.measures) - delta]
        acc = 0
        for r, size in enumerate(rows):
            if bar < acc + size or r == len(rows) - 1:
                rows[r] = max(0, size + delta)
                break
            acc += size
        self.block.rows = [r for r in rows if r] or [len(self.block.measures)]


# =============================================================================
# The block around a line of the source
# =============================================================================
@dataclass
class Found:
    start: int                        # line index of {start_of_notes}
    end: int                          # line index of {end_of_notes} (inclusive)
    key: str
    num: int
    den: int


def find_block(source: str, line: int) -> Found | None:
    """The {start_of_notes} block containing line `line` (0-based) of the source, with the key and time
    in force where it starts (the last {key} / {time} before it, as written: not transposed)."""
    lines = source.splitlines()
    key, num, den = "C", 4, 4
    start = None
    for i, ln in enumerate(lines):
        s = ln.strip()
        if s.startswith("#"):
            continue
        if start is None:
            for k in re.findall(r"\{\s*key\s*:\s*([^}]*)\}", s):
                k = k.strip()
                if re.fullmatch(r"[A-G][#b]?m?", k):
                    key = k
            for a, b in re.findall(r"\{\s*time\s*:\s*(\d+)\s*/\s*(\d+)\s*\}", s):
                num, den = int(a), int(b)
        if s == START:
            if i > line:
                return None
            start = i
        elif s == END and start is not None:
            if start <= line <= i:
                return Found(start, i, key, num, den)
            start = None
    return None
