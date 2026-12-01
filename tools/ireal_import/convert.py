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

MUSIC_PREFIX = "1r34LbKcu7"
LINK_RE = re.compile(r"irealb(?:ook)?://[^\s\"'<>]+")

# chord qualities as iReal Pro writes them (longest match wins), and their .chs spelling
QUALITIES = ["5", "2", "add9", "+", "o", "h", "sus", "^", "-", "^7", "-7", "7", "7sus", "h7", "o7", "^9", "^13", "6",
             "69", "^7#11", "^9#11", "^7#5", "-6", "-69", "-^7", "-^9", "-9", "-11", "-7b5", "h9", "-b6", "-#5", "9",
             "7b9", "7#9", "7#11", "7b5", "7#5", "9#11", "9b5", "9#5", "7b13", "7#9#5", "7#9b5", "7#9#11", "7b9#11",
             "7b9b5", "7b9#5", "7b9#9", "7b9b13", "7alt", "13", "13#11", "13b9", "13#9", "7b9sus", "7susadd3", "9sus",
             "13sus", "7b13sus", "11"]
_QUALITY_RE = re.compile("|".join(re.escape(q) for q in sorted(QUALITIES, key=len, reverse=True)))
_CHORD_RE = re.compile(r"([A-GW][b#]?)")
_BASS_RE = re.compile(r"/([A-G][b#]?)")
SECTIONS = {"i": ("intro", "Intro"), "V": ("verse", "Verse")}     # other marks (A, B, C, D…): a "part" named so
TIMES = {"12": (12, 8)}                                             # T12 is 12/8; the others are N/D (T44, T68…)


def quality(q: str) -> str:
    """iReal Pro quality → .chs: ^ maj7, - m, h half-diminished, o diminished."""
    if q == "^":
        return "maj7"
    if q in ("h", "h7"):
        return "m7b5"
    if q == "h9":
        return "m9b5"
    if q == "-^7":
        return "m(maj7)"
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
@dataclass
class Item:
    chord: str                      # .chs chord name, "%" (repeated bar) or "/" (no chord)
    cells: int = 1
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
                if not self.bar.items and self.fresh_line:
                    self.bar.before.append("{coda}")
                else:
                    self.bar.after.append("{to_coda}")
            elif c == "f":
                (self.bar.items[-1].notes if self.bar.items else self.bar.lead).append("fermata")
            elif c == "<":
                end = s.find(">", self.i)
                end = len(s) if end < 0 else end
                self.comment(s[self.i:end])
                self.i = end + 1
            elif c == "(":
                end = s.find(")", self.i)
                end = len(s) if end < 0 else end
                alt = self.chord_at(s[self.i:end])
                if alt and self.bar.items:
                    self.bar.items[-1].notes.append(f"({alt})")
                self.i = end + 1
            elif c in "xr":
                self.add(Item("%"))
            elif c == "n":
                self.add(Item("/"))
            elif c in "p ":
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
        return self.bars

    def add(self, item: Item):
        item.notes[:0] = self.bar.lead
        self.bar.lead = []
        self.bar.items.append(item)
        self.fresh_line = False

    def chord_at(self, text: str) -> str:
        m = _CHORD_RE.match(text)
        if not m or m.group(1) == "W":
            return ""
        q = _QUALITY_RE.match(text, m.end())
        end = q.end() if q else m.end()
        b = _BASS_RE.match(text, end)
        return m.group(1) + (quality(q.group(0)) if q else "") + (f"/{b.group(1)}" if b else "")

    def chord(self):
        s = self.s
        m = _CHORD_RE.match(s, self.i)
        root, j = m.group(1), m.end()
        q = _QUALITY_RE.match(s, j)
        if q:
            j = q.end()
        b = _BASS_RE.match(s, j)
        if b:
            j = b.end()
        self.i = j
        if root == "W":              # invisible root: the chord before with a new bass
            base = self.last_chord.split("/")[0] or "%"
            self.add(Item(base + (f"/{b.group(1)}" if b else "")))
            return
        name = root + (quality(q.group(0)) if q else "") + (f"/{b.group(1)}" if b else "")
        self.last_chord = name
        self.add(Item(name))

    def comment(self, text: str):
        text = re.sub(r"^\*\d+", "", text).strip()
        low = text.lower()
        if m := re.fullmatch(r"(\d+)\s*x", low) or re.search(r"\b(\d+)\s*x\b", low):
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
        # empty cells alone make a bar only between two plain bar lines: after } ] or Z they pad the line
        # (that is how iReal Pro puts a 2nd ending or a new section at the start of the next row)
        real_blank = bar.blank >= 2 and bool(self.bars) and self.bars[-1].close == "|"
        if not bar.items and not bar.before and not bar.after and not bar.lead and not real_blank:
            if close != "|" and self.bars and self.bars[-1].close == "|":   # "| ]" "| }": the bar before
                self.bars[-1].close = close
                if close == ":|" and self.pending_times:
                    self.bars[-1].times, self.pending_times = self.pending_times, 0
            if bar.open_repeat or bar.volta or bar.section:
                return                            # an opening mark waiting for its bar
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
    evenly, or when the cells give no clean half-beat values)."""
    items = bar.items
    names = []
    for it in items:
        text = it.chord
        words = [n for n in it.notes if n == "fermata"]
        ann = [n for n in it.notes if n != "fermata"]
        names.append((text, words, ann))
    if len(items) > 1:
        total = sum(it.cells for it in items)
        beats = [Fraction(bar.beats * it.cells, total) for it in items]
        even = len(set(beats)) == 1 and (Fraction(bar.beats, len(items)) * 2).denominator == 1
        if not even and all((b * 2).denominator == 1 and b > 0 for b in beats):
            names = [(t + f":{_num(b)}", w, a) for (t, w, a), b in zip(names, beats)]
    out = []
    for t, w, a in names:
        inner = " ".join([t] + w + ['"' + x.replace("\\", "\\\\").replace('"', '\\"') + '"' for x in a])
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
    if n < 4 or n % 2 or not _plain(bars[:-1]) or bars[-1].before or bars[-1].after or bars[-1].volta:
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


def _form(sections: list[Section]) -> None:
    """Fold repeated halves into repeats, then replace a section equal to the first one with its label (the one
    {ref} finds) by {ref: label}, or {ref: label $once} when it equals a single pass of that repeat."""
    first: dict[str, tuple[Section, list, list | None]] = {}
    for sec in sections:
        full = [_key(b) for b in sec.bars]
        name = sec.label.lower()
        if name in first and _plain(sec.bars[:-1]) and not (sec.bars[-1].before or sec.bars[-1].after):
            src, src_full, src_once = first[name]
            if full == src_full:
                sec.ref = ""
                sec.bars = []
                continue
            if src_once is not None and full == src_once:
                sec.ref = " $once"
                sec.bars = []
                continue
        once = _fold(sec)
        if name not in first:
            first[name] = (sec, full, [_key(b) for b in once] if once else None)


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
            "{format: v1}", f"{{title: {_escape(tune.title)}}}"]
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
