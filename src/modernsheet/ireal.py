"""iReal Pro links (irealb:// and the older irealbook://) → Modern Sheet .chs (SPEC §9c).

An iReal Pro link holds one song or a playlist: songs separated by "===", the last part being the playlist
name. A song is a list of fields separated by "=":

    irealb://    Title=Composer==Style=Key=Transpose=1r34LbKcu7<music>=CompStyle=BPM=Repeats
    irealbook:// Title=Composer=Style=Key=n=<music>

In irealb:// links the music is scrambled: blocks of 50 characters with some positions swapped (the swap is
its own inverse), then three substitutions ("XyQ" = three spaces, "LZ" = " |", "Kcl" = "| x"). The format is
not documented by its authors; this follows what other open-source readers found out.

The music is a sequence of cells (a line of the chart has 16): a chord or a space takes one cell, so the
cells between two chords give their durations. Tokens: T44 time signature, *A rehearsal mark, | [ ] { } Z bar
lines, N1 N2 endings, S segno, Q coda, f fermata, x / r repeated bars, n no chord, p slash, <text> comments,
(Db7) alternate chord, Y l s U layout marks."""
from __future__ import annotations

import re
import urllib.parse
from dataclasses import dataclass, field
from fractions import Fraction
from pathlib import Path

from .formats import CURRENT
from .library import new_song_path, safe_filename
from .parser import parse

MUSIC_PREFIX = "1r34LbKcu7"
LINK_RE = re.compile(r"irealb(?:ook)?://[^\s\"'<>]+")

# chord qualities as iReal Pro writes them (longest match wins), and their .chs spelling
QUALITIES = ["5", "2", "add9", "+", "o", "h", "sus", "^", "-", "^7", "-7", "7", "7sus", "h7", "o7", "^9", "^13", "6",
             "69", "^7#11", "^9#11", "^7#5", "-6", "-69", "-^7", "-^9", "-9", "-11", "-7b5", "h9", "-b6", "-#5", "9",
             "7b9", "7#9", "7#11", "7b5", "7#5", "9#11", "9b5", "9#5", "7b13", "7#9#5", "7#9b5", "7#9#11", "7b9#11",
             "7b9b5", "7b9#5", "7b9#9", "7b9b13", "7alt", "13", "13#11", "13b9", "13#9", "7b9sus", "7susadd3", "9sus",
             "13sus", "7b13sus", "11", "-^", "o^7"]
_QUALITY_RE = re.compile("|".join(re.escape(q) for q in sorted(QUALITIES, key=len, reverse=True)))
_CHORD_RE = re.compile(r"([A-GW][b#]?)")
_CUSTOM_RE = re.compile(r"\*([^*|\[\]{} ]*)\*")                       # a quality typed by hand: C*-^*
_BASS_RE = re.compile(r"/([A-G][b#]?)")
SECTIONS = {"i": ("intro", "Intro"), "V": ("verse", "Verse"), "v": ("verse", "Verse")}     # other marks (A, B, C, D…): a "part" named so
TIMES = {"12": (12, 8)}                                             # T12 is 12/8; the others are N/D (T44, T68…)


def quality(q: str) -> str:
    """iReal Pro quality → .chs: ^ maj7, - m, h half-diminished, o diminished."""
    if q == "^":
        return "maj7"
    if q in ("h", "h7"):
        return "m7b5"
    if q == "h9":
        return "m9b5"
    if q in ("-^7", "-^"):
        return "m(maj7)"
    if q == "o^7":
        return "dim(maj7)"
    if q == "-^9":
        return "m(maj9)"
    q = q.replace("^", "maj")
    if q.startswith("-"):
        q = "m" + q[1:]
    if q.startswith("o"):
        q = "dim" + q[1:]
    if q.startswith("+"):
        q = "aug" + q[1:]
    return q


# ---- link → songs
def _swap50(s: str) -> str:
    c = list(s)
    for i in list(range(5)) + list(range(10, 24)):
        c[i], c[49 - i] = s[49 - i], s[i]
    return "".join(c)


def _blocks(s: str) -> str:
    out = ""
    while len(s) > 51:
        out, s = out + _swap50(s[:50]), s[50:]
    return out + s


def unscramble(s: str) -> str:
    return _blocks(s).replace("Kcl", "| x").replace("LZ", " |").replace("XyQ", "   ")


def scramble(music: str) -> str:
    """The inverse of unscramble (used by the tests and to write links)."""
    return _blocks(music.replace("   ", "XyQ").replace(" |", "LZ").replace("| x", "Kcl"))


@dataclass
class Tune:
    title: str
    composer: str = ""
    style: str = ""
    key: str = ""
    music: str = ""                 # unscrambled
    bpm: int = 0
    playlist: str = ""


def links(text: str) -> list[str]:
    """The iReal Pro links in a text (a link alone, or the HTML page iReal Pro exports)."""
    return LINK_RE.findall(text)


def parse_link(link: str) -> list[Tune]:
    old = link.startswith("irealbook://")
    data = urllib.parse.unquote(link.split("://", 1)[1])
    parts = [p for p in data.split("===") if p]
    playlist = ""
    if len(parts) > 1 and "=" not in parts[-1]:
        playlist = parts.pop()
    tunes = []
    for p in parts:
        f = p.split("=")
        if old:
            music = next((x for x in reversed(f) if any(c in x for c in "|[{")), "")
            tunes.append(Tune(f[0].strip(), _at(f, 1), _at(f, 2), _at(f, 3), music, playlist=playlist))
            continue
        at = next((i for i, x in enumerate(f) if x.startswith(MUSIC_PREFIX)), None)
        if at is None:
            continue
        bpm = _at(f, at + 2)
        tunes.append(Tune(f[0].strip(), _at(f, 1), _at(f, 3), _at(f, 4), unscramble(f[at][len(MUSIC_PREFIX):]),
                          int(bpm) if bpm.isdigit() else 0, playlist))
    return tunes


def _at(f: list[str], i: int) -> str:
    return f[i].strip() if i < len(f) else ""


# ---- music → bars
SLASH = "\x00/"                     # a p at the start of a bar: a [/] (the stop is "/", written [N.C.])


@dataclass
class Item:
    chord: str                      # .chs chord name, "%" (repeated bar) or "/" (no chord)
    cells: int = 1
    slashes: int = 0                # the p beats written after it (one at the start of a bar is an item, %)
    notes: list[str] = field(default_factory=list)   # annotations and "fermata"


@dataclass
class Bar:
    items: list[Item] = field(default_factory=list)
    open_repeat: bool = False
    close: str = "|"                # | || :| (and the final bar)
    times: int = 0                  # :| x3
    volta: int = 0
    before: list[str] = field(default_factory=list)  # directives at the start ({segno}, {coda}, {time: …})
    after: list[str] = field(default_factory=list)   # at the end ({to_coda}, {dc: …}, {ds: …}, {fine})
    section: tuple[str, str] | None = None
    lead: list[str] = field(default_factory=list)    # annotations waiting for the bar's first chord
    two: bool = False               # r: this bar and the next repeat the two bars before
    blank: int = 0                  # empty cells before the first chord (a bar of empty cells is a bar)
    beats: int = 4


@dataclass
class Conversion:
    chs: str
    notes: list[str]


class _Reader:
    def __init__(self, music: str):
        self.s, self.i = music, 0
        self.bars: list[Bar] = []
        self.bar = Bar()
        self.notes: list[str] = []
        self.time = (4, 4)
        self.first_time: tuple[int, int] | None = None
        self.last_chord = ""
        self.fresh_line = True       # after a Y spacer, a rehearsal mark or at the start: a Q here is the Coda
        self.pending_times = 0
        self.second: list[Item] | None = None   # after an r bar: the chords of the next bar, written empty

    def run(self) -> list[Bar]:
        s = self.s
        while self.i < len(s):
            c = s[self.i]
            self.i += 1
            if c == "*" and self.i < len(s):
                mark = s[self.i]
                self.i += 1
                self.bar.section = SECTIONS.get(mark, ("part", mark.upper()))
                self.fresh_line = True
            elif c == "T" and s[self.i:self.i + 2].isdigit():
                d = s[self.i:self.i + 2]
                self.i += 2
                t = TIMES.get(d, (int(d[0]), int(d[1])))
                if self.first_time is None and not self.bars:
                    self.first_time = t
                elif t != self.time:
                    self.bar.before.append(f"{{time: {t[0]}/{t[1]}}}")
                self.time = t
            elif c in "|]}Z":
                self.close_bar({"|": "|", "]": "||", "}": ":|", "Z": "||"}[c])
            elif c in "[{":
                if self.bar.items:
                    self.close_bar("|")
                if self.bars and c == "[" and self.bars[-1].close == "|":
                    self.bars[-1].close = "||"
                if c == "{":
                    self.bar.open_repeat = True
            elif c == "N" and self.i < len(s) and s[self.i].isdigit():
                self.bar.volta = int(s[self.i]) or 0
                self.i += 1
            elif c == "S":
                self.bar.before.append("{segno}")
            elif c == "Q":
                # in a bar still empty: the Coda at the start of a line or section, after a double, repeat or final
                # bar line, or once a To Coda has been seen; after a chord it is always a To Coda
                if not self.bar.items and (self.fresh_line or (self.bars and self.bars[-1].close != "|")
                                           or any("{to_coda}" in b.after for b in self.bars)):
                    self.bar.before.append("{coda}")
                else:
                    self.bar.after.append("{to_coda}")
            elif c == "f":                # on the chord that follows it, or on the one before at the end of a bar
                ahead = re.match(r"[lsUS,]*[A-GWn]", s[self.i:])
                (self.bar.lead if ahead or not self.bar.items else self.bar.items[-1].notes).append("fermata")
            elif c == "<":
                end = s.find(">", self.i)
                end = len(s) if end < 0 else end
                self.comment(s[self.i:end])
                self.i = end + 1
            elif c == "(":
                end = s.find(")", self.i)
                end = len(s) if end < 0 else end
                alt = self.chord_at(s[self.i:end])
                if alt:                   # before the first chord of the bar it waits for it
                    (self.bar.items[-1].notes if self.bar.items else self.bar.lead).append(f"({alt})")
                self.i = end + 1
            elif c == "x":
                self.add(Item("%"))
            elif c == "r":
                self.bar.two = True
            elif c == "n":
                self.add(Item("/"))
            elif c == "p":                # a slash: the chord before goes on, also from the bar before
                if self.bar.items:
                    self.bar.items[-1].cells += 1
                    self.bar.items[-1].slashes += 1
                else:
                    self.add(Item(SLASH))
            elif c == " ":
                if self.bar.items:
                    self.bar.items[-1].cells += 1
                else:
                    self.bar.blank += 1
            elif c == "Y":
                self.fresh_line = True
            elif c in "lsU,\n\r":
                pass
            elif _CHORD_RE.match(c):
                self.i -= 1
                self.chord()
            else:
                self.notes.append(f"unknown symbol {c!r} skipped")
        if self.bar.items or self.bar.before or self.bar.after:
            self.close_bar("||")
        self.jumps_to_section_end()
        if self.bar.before:
            self.notes.append(f"no bar after {' '.join(self.bar.before)}: skipped")
        return self.bars

    def jumps_to_section_end(self):
        """iReal Pro writes D.C. and D.S. where the text fits: the jump is at the next double, repeat or final bar
        line, when it comes within a row (3 bars)."""
        for i, bar in enumerate(self.bars):
            jumps = [a for a in bar.after if a.startswith(("{dc", "{ds"))]
            if not jumps or bar.close != "|":
                continue
            end = next((b for b in self.bars[i + 1:i + 4] if b.close != "|"), None)
            if end is not None:
                bar.after = [a for a in bar.after if a not in jumps]
                end.after += jumps

    def add(self, item: Item):
        item.notes[:0] = self.bar.lead
        self.bar.lead = []
        self.bar.items.append(item)
        self.fresh_line = False

    def chord_at(self, text: str) -> str:
        m = _CHORD_RE.match(text)
        if not m or m.group(1) == "W":
            return ""
        q, end = self.quality_at(text, m.end())
        b = _BASS_RE.match(text, end)
        return m.group(1) + q + (f"/{b.group(1)}" if b else "")

    @staticmethod
    def quality_at(text: str, at: int) -> tuple[str, int]:
        """The .chs quality written at `at` and where it ends."""
        if q := _CUSTOM_RE.match(text, at):
            return quality(q.group(1)), q.end()
        q = _QUALITY_RE.match(text, at)
        return (quality(q.group(0)), q.end()) if q else ("", at)

    def two_back(self, at: int) -> list[Item]:
        """The chords of bar `at` for a two-bar repeat: a repeated bar (%) stands for the one it repeats."""
        while at > 0 and [it.chord for it in self.bars[at].items] == ["%"]:
            at -= 1
        return [Item(it.chord, it.cells, it.slashes) for it in self.bars[at].items]

    def chord(self):
        s = self.s
        m = _CHORD_RE.match(s, self.i)
        root = m.group(1)
        q, j = self.quality_at(s, m.end())
        b = _BASS_RE.match(s, j)
        if b:
            j = b.end()
        self.i = j
        if root == "W":              # invisible root: the chord before with a new bass
            base = self.last_chord.split("/")[0] or "%"
            self.add(Item(base + (f"/{b.group(1)}" if b else "")))
            return
        name = root + q + (f"/{b.group(1)}" if b else "")
        self.last_chord = name
        self.add(Item(name))

    def comment(self, text: str):
        text = re.sub(r"^\*\d\d", "", text).strip()
        low = text.lower()
        if m := re.search(r"\b(\d+)\s*xs?\b", low) or re.fullmatch(r"x\s*(\d+)", low):
            n = int(m.group(1))
            if not self.bar.items and self.bars and self.bars[-1].close == ":|" and not self.bars[-1].times:
                self.bars[-1].times = n
            else:
                self.pending_times = n
            return
        for pre, d in (("d.c.", "dc"), ("d.s.", "ds")):
            if low.startswith(pre):
                rest = text[len(pre):].strip()
                self.bar.after.append(f"{{{d}: {rest}}}" if rest else f"{{{d}}}")
                return
        if low == "fine":
            self.bar.after.append("{fine}")
            return
        if text:
            (self.bar.items[-1].notes if self.bar.items else self.bar.lead).append(text)

    def close_bar(self, close: str):
        bar = self.bar
        if bar.two and not bar.items:
            if len(self.bars) >= 2:
                n = len(self.bars)
                bar.items, self.second = self.two_back(n - 2), self.two_back(n - 1)
                if bar.items == self.second:          # the same bar twice: plain repeated bars
                    bar.items, self.second = [Item("%")], [Item("%")]
            else:
                bar.items = [Item("%")]
                self.notes.append("two-bar repeat without two bars before it")
            bar.items[0].notes[:0], bar.lead = bar.lead, []
        elif self.second is not None:
            if not bar.items and bar.blank >= 2:
                bar.items = self.second
                bar.items[0].notes[:0], bar.lead = bar.lead, []
            self.second = None
        # empty cells alone make a bar only between two plain bar lines: after } ] or Z they pad the line
        # (that is how iReal Pro puts a 2nd ending or a new section at the start of the next row)
        real_blank = bar.blank >= 2 and bool(self.bars) and self.bars[-1].close == "|"
        if not bar.items and not bar.after and not bar.lead and not real_blank:
            if close != "|" and self.bars and self.bars[-1].close == "|":   # "| ]" "| }": the bar before
                self.bars[-1].close = close
                if close == ":|" and self.pending_times:
                    self.bars[-1].times, self.pending_times = self.pending_times, 0
            if bar.open_repeat or bar.volta or bar.section or bar.before:
                return                            # an opening mark or sign waiting for its bar
            self.bar = Bar()
            return
        if bar.lead:
            bar.items.append(Item("%", notes=bar.lead))
            bar.lead = []
        if not bar.items:
            bar.items.append(Item("%"))
        bar.close = close
        if close == ":|" and self.pending_times:
            bar.times, self.pending_times = self.pending_times, 0
        bar.beats = self.time[0]
        self.bars.append(bar)
        self.bar = Bar()


def _durations(bar: Bar) -> list[str]:
    """The chords of a bar with their durations, from the cells each one spans (none when they split the bar
    evenly). Cells that give no clean half-beat values are rounded to whole beats, at least one each."""
    items = bar.items
    names = []
    for it in items:
        text = {"/": "N.C.", SLASH: "/"}.get(it.chord, it.chord)     # format v2: the stop, the slash (SPEC §2.4)
        words = [n for n in it.notes if n == "fermata"]
        ann = [n for n in it.notes if n != "fermata"]
        names.append((text, words, ann))
    if len(items) > 1:
        total = sum(it.cells for it in items)
        beats = [Fraction(bar.beats * it.cells, total) for it in items]
        if len(items) + sum(it.slashes for it in items) == bar.beats:      # chords and slashes: one beat each
            beats = [Fraction(1 + it.slashes) for it in items]
        even = len(set(beats)) == 1 and (Fraction(bar.beats, len(items)) * 2).denominator == 1
        if not even and any((b * 2).denominator != 1 for b in beats) and len(items) <= bar.beats:
            whole = [max(1, int(b)) for b in beats]
            while sum(whole) != bar.beats:
                step = 1 if sum(whole) < bar.beats else -1
                at = max((i for i in range(len(whole)) if step > 0 or whole[i] > 1),
                         key=lambda i: step * (beats[i] - whole[i]))
                whole[at] += step
            even = len(set(whole)) == 1 or len({it.cells for it in items}) == 1
            beats = [Fraction(b) for b in whole]
        if not even and all((b * 2).denominator == 1 and b > 0 for b in beats):
            names = [(t + f":{_num(b)}", w, a) for (t, w, a), b in zip(names, beats)]
    out = []
    for t, w, a in names:
        note = " ".join(a).replace("\\", "\\\\").replace('"', '\\"')      # one annotation per chord in .chs
        inner = " ".join([t] + w + ([f'"{note}"'] if note else []))
        out.append(f"[{inner}]")
    return out


def _num(b: Fraction) -> str:
    return str(b.numerator) if b.denominator == 1 else str(float(b)).rstrip("0").rstrip(".")


def _escape(text: str) -> str:
    return re.sub(r"([{}|\\])", r"\\\1", text)


# ---- the song's form: repeats and references that iReal Pro charts often write out in full
@dataclass
class Section:
    kind: str
    label: str
    bars: list[Bar]
    ref: str = ""                   # "" or the options of a {ref} that replaces the section ("", " $once")


def _sections(bars: list[Bar]) -> list[Section]:
    out: list[Section] = []
    for bar in bars:
        if bar.section or not out:
            kind, label = bar.section or ("part", "A")
            out.append(Section(kind, label, []))
        out[-1].bars.append(bar)
    return out


def _key(bar: Bar) -> tuple:
    """What a bar shows, for comparing bars: chords with durations and annotations, and its meter."""
    return tuple(_durations(bar)) + (bar.beats,)


def _plain(bars: list[Bar]) -> bool:
    """Bars without repeats, endings or signs: the only ones folded into a repeat or replaced by a {ref}."""
    return all(not (b.open_repeat or b.volta or b.before or b.after or b.close == ":|") for b in bars)


def _fold(sec: Section) -> list[Bar] | None:
    """A section whose second half repeats the first: the first half with |: :|, or with 1st and 2nd endings
    when only the last one or two bars differ. The pass played once (for {ref: … $once}), or None."""
    bars, n = sec.bars, len(sec.bars)
    if n < 4 or n % 2 or not _plain(bars):
        return None
    half, keys = n // 2, [_key(b) for b in bars]
    for k in (0, 1, 2):
        if k >= half - 1:
            break
        if keys[:half - k] != keys[half:n - k]:
            continue
        if k and keys[half - k:half] == keys[n - k:]:
            continue
        last_close = bars[-1].close
        body, end1, end2 = bars[:half - k], bars[half - k:half], bars[n - k:]
        body[0].open_repeat = True
        once = [*body, *end2]
        if not k:
            body[-1].close = ":|"
            sec.bars = body
            return once
        end1[0].volta, end1[-1].close = 1, ":|"
        end2[0].volta, end2[-1].close = 2, last_close
        sec.bars = [*body, *end1, *end2]
        return once
    return None


def _once(bars: list[Bar]) -> list[Bar]:
    """The bars {ref: … $once} plays: every repeated part once, with its last ending."""
    last = max((b.volta for b in bars), default=0)
    out, ending = [], 0
    for b in bars:
        ending = b.volta or ending
        if ending in (0, last):
            out.append(b)
        if b.close == ":|":
            ending = 0
    return out


def _spanned(sections: list[Section]) -> set[int]:
    """The sections touched by a repeat that covers more than one of them (or that closes without opening in its
    own section): a repeat added inside it, or a {ref} to it, would change what is played."""
    out: set[int] = set()
    start: int | None = None            # section of the open |:
    after = 0                           # section where the last repeat closed, or the first one
    for i, sec in enumerate(sections):
        for b in sec.bars:
            if b.open_repeat:
                start = i
            if b.close == ":|":
                first = start if start is not None else after
                if first != i:
                    out.update(range(first, i + 1))
                start, after = None, i
    if start is not None and start != len(sections) - 1:
        out.update(range(start, len(sections)))
    return out


def _form(sections: list[Section]) -> None:
    """Fold repeated halves into repeats, then replace a section equal to the first one with its label (the one
    {ref} finds) by {ref: label}, or {ref: label $once} when it equals a single pass of that section's repeat."""
    spanned = _spanned(sections)
    first: dict[str, tuple[list | None, list | None]] = {}     # label → bars of {ref}, bars of {ref $once}
    for i, sec in enumerate(sections):
        name = sec.label.lower()
        if i in spanned:
            first.setdefault(name, (None, None))
            continue
        full, plain = [_key(b) for b in sec.bars], _plain(sec.bars)
        if plain and name in first:
            src_full, src_once = first[name]
            if full in (src_full, src_once):
                sec.ref = "" if full == src_full else " $once"
                sec.bars = []
                continue
        repeats = any(b.open_repeat or b.volta or b.close == ":|" for b in sec.bars)
        once = _fold(sec) or (_once(sec.bars) if repeats else None)
        if name not in first:
            first[name] = (None if repeats else full, [_key(b) for b in once] if once else None)


def to_chs(tune: Tune, literal: bool = False) -> Conversion:
    """The .chs of an iReal Pro song. `literal`: keep the chart's structure exactly as written in the link,
    without folding repeated halves into repeats or repeated sections into {ref}."""
    r = _Reader(tune.music)
    sections = _sections(r.run())
    if not literal:
        _form(sections)
    key = tune.key
    if key.endswith("-"):
        key = key[:-1] + "m"
    head = [f"# iReal Pro: {tune.title}" + (f" (playlist {tune.playlist})" if tune.playlist else ""),
            f"{{format: v{CURRENT}}}", f"{{title: {_escape(tune.title)}}}"]
    if tune.style:
        head.append(f"{{subtitle: {_escape(tune.style)}}}")
    if tune.composer:
        head.append(f"{{composer: {_escape(tune.composer)}}}")
    if re.fullmatch(r"[A-G][b#]?m?", key):
        head.append(f"{{key: {key}}}")
    t = r.first_time or (4, 4)
    head.append(f"{{time: {t[0]}/{t[1]}}}")
    if tune.bpm:
        head.append(f"{{tempo: {tune.bpm}}}")
    tags = ["ireal"] + (["import_warn"] if r.notes else [])
    head.append(f"{{tags: {', '.join(tags)}}}")
    for n in r.notes:
        head.append(f"# conversion note: {n}")
    body: list[str] = []
    for sec in sections:
        if body:
            body.append("")
        if not sec.bars:
            body.append(f"{{ref: {_escape(sec.label)}{sec.ref}}}")
            continue
        body.append(f"{{start_of_{sec.kind}: {_escape(sec.label)}}}")
        line: list[str] = []
        for i, bar in enumerate(sec.bars):
            if i and i % 4 == 0 and line:
                body.append(" ".join(line))
                line = []
            if not line:
                line.append("|:" if bar.open_repeat else "|")
            elif bar.open_repeat:
                if line[-1] == "|":
                    line[-1] = "|:"
                else:
                    line.append("|:")
            parts = list(bar.before)
            if bar.volta:
                parts.insert(0, f"{{volta: {bar.volta}}}")
            parts += _durations(bar) + bar.after
            line.append(" ".join(parts))
            line.append(bar.close + (f" x{bar.times}" if bar.close == ":|" and bar.times > 2 else ""))
        body.append(" ".join(line))
        body.append(f"{{end_of_{sec.kind}}}")
    return Conversion("\n".join(head) + "\n\n" + "\n".join(body) + "\n", r.notes)


# ---- into the library (the app's import)
@dataclass
class Imported:
    songs: list[Path]
    folder: Path | None             # the new folder of a playlist, None for one song
    to_check: int                   # songs with conversion notes or warnings (tag import_warn)


def read(text: str) -> list[Tune]:
    """The songs of every iReal Pro link in `text`."""
    return [t for link in links(text) for t in parse_link(link)]


def import_text(dest: Path, text: str, literal: bool = False) -> Imported:
    """Save the songs of the iReal Pro links in `text` (a pasted link, or the HTML page iReal Pro exports) under
    `dest`, never overwriting: one song in `dest`, several in a new folder named after the playlist."""
    tunes = read(text)
    folder = None
    if len(tunes) > 1:
        base = safe_filename(tunes[0].playlist or "iReal Pro")
        folder, n = dest / base, 2
        while folder.exists():
            folder, n = dest / f"{base} {n}", n + 1
        folder.mkdir(parents=True)
    out = Imported([], folder, 0)
    for t in tunes:
        conv = to_chs(t, literal=literal)
        chs = conv.chs
        if not conv.notes and parse(chs).warnings:
            chs = chs.replace("{tags: ireal}", "{tags: ireal, import_warn}", 1)
        out.to_check += "import_warn" in chs
        path = new_song_path(folder or dest, t.title or "iReal Pro")
        path.write_text(chs, encoding="utf-8")
        out.songs.append(path)
    return out
