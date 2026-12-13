"""Import from Chord Sheet Maker (chordsheet.com) → .chs source.

Chord Sheet Maker keeps title, artist, key, tempo and time signature in form fields and
the music in a plain-text "Chords" field. This importer reads that text, optionally
preceded by header lines such as `Title: …`, `Artist: …`, `Key: …`, `BPM: …`, `Time: 3/4`, also as comments with
the site's property names (`# Key: E Major`, `# Time signature: 3:4`, `# Tags: …`; SPEC §9).

Supported syntax (chordsheet.com manual):
  chords separated by blanks, one bar each       A B C D
  several chords in one bar (glue)               Dm7_G7
  double bar line                                ||
  repeats                                        (A B)  (A B)x3  (A B)3x  |:A B:|
  endings                                        (A B 1. C D 2. E F)   1.-3.+5.
  simile marks                                   %  %%  %1 %2
  empty bar (chord still to decide)              *
  rests                                          r1 r2 r4
  inline time signature                          3:4
  section titles                                 : Title   = Title (also a double bar)   <= A
  text lines → {text}, comments → #               - text    ; text    # text
  page break (+ optional new section)            +   + Chorus
  navigation markers → {segno} {to_coda} {coda}  $ (or §)  o  O  fine  D.C. …  D.S. …
                       {fine} {dc: …} {ds: …}
  rhythm marks → [<C] [<<C] [C,,] [C~] [C fermata] [C diamond]
                                                 <C  <<C  C,,  C^ or a lone ^  Cfermata  Cdiamond  C<>
  optional chords → [(C)]                        C?   [G_D+7] (brackets around one or more chords)
  annotations → [A "1°"]                          A"1°"   Dm7 "a II-V-I"   (quoted text after a chord)
  beat placeholders in a split bar → [%]         *_B_*_*   (B on beat 2)
  ignored: indentation X, colour palette P0-P9    X X 2. Cm7   P1 … P0
  Nashville numbers (need a key)                 1 4 5 6m b7
"""
from __future__ import annotations

import html
import re
import urllib.error
import urllib.request
from dataclasses import dataclass, field, replace
from pathlib import Path

from . import keyfind
from .formats import CURRENT, parse, upgrade
from .i18n import tr
from .library import new_song_path
from .theory import CHORD_RE, PITCH, spelling_for

# header lines, also written as comments ("# Key: E Major"): the backup of an account keeps the song's properties so
HEADER_RE = re.compile(r"^\s*#?\s*(title|titolo|artist|artista|composer|compositore|key|tonalit[aà]|bpm|tempo|"
                       r"time signature|time|metro|capo|subtitle|annotation|small caption|tags)\s*[:=]\s*(.*?)\s*$",
                       re.I)
# other properties in the header comments ("# Progress: draft"): kept as comments of the song
META_COMMENT_RE = re.compile(r"^\s*#\s*[A-Za-z][\w .]*:\s")
KEY_NAME_RE = re.compile(r"^([A-Ga-g][b#]?)\s*(major|maj|minor|min|m)?(?:\s*\([^)]*\))?$", re.I)   # "E Minor (1 #)"
VOLTA_RE = re.compile(r"^\d+\.(?:[-+]\d+\.)*$")
TIME_RE = re.compile(r"^(\d+):(\d+)$")
GROUP_END_RE = re.compile(r"^(.*?)(\)|:\|)(?:(\d+)x|x(\d+))?$")
NASHVILLE_RE = re.compile(r"^([b#]?)([1-7])(.*)$")
SCALE = [0, 2, 4, 5, 7, 9, 11]

SECTION_KINDS = {
    "intro": "intro", "verse": "verse", "strofa": "verse", "chorus": "chorus", "ritornello": "chorus",
    "rit": "chorus", "refrain": "chorus", "bridge": "bridge", "inciso": "bridge", "ponte": "bridge", "pre-chorus": "bridge",
    "prechorus": "bridge", "solo": "solo", "assolo": "solo", "interlude": "instrumental",
    "instrumental": "instrumental", "interludio": "instrumental", "outro": "outro", "coda": "coda",
    "ending": "outro", "finale": "outro", "tag": "outro", "vamp": "bridge",
}


QUOTE_RE = re.compile("\x00(\\d+)\x00")


def chord_token(ch: str, dur: str, mk: dict) -> str:
    """[<<(Name):dur~,, fermata diamond "note"] (SPEC §2.4b)."""
    name = f"({ch})" if mk.get("optional") and ch not in ("/", "%", FREE) else ch
    words = "".join(f" {w}" for w in ("fermata", "diamond") if mk.get(w))
    if mk.get("note"):
        words += ' "' + mk["note"].replace('"', "'") + '"'
    return f"[{'<' * mk.get('push', 0)}{name}{dur}{'~' if mk.get('tie') else ''}{',' * mk.get('strokes', 0)}{words}]"


def nav_text(words: list[str]) -> str:
    """The rest of a D.C./D.S. instruction: "al coda con rep." → "al Coda con rep."."""
    return " ".join({"coda": "Coda", "fine": "Fine", "segno": "Segno"}.get(w.lower(), w) for w in words)


@dataclass
class _Bar:
    items: list = field(default_factory=list)      # (chord, fraction_of_bar | None, marks dict)
    repeat_start: bool = False
    repeat_end: int = 0
    volta: str | None = None
    volta_end: bool = False
    double_after: bool = False
    time: str | None = None
    marks: list = field(default_factory=list)      # signs at the start: "segno", "coda"
    end_marks: list = field(default_factory=list)  # at the end: ("to_coda" | "fine" | "dc" | "ds", text)


FREE = "\u2063_"         # a free beat (*) while the text is format v1: [_] once upgraded


@dataclass
class Conversion:
    chs: str
    notes: list[str]          # what could not be converted 1:1


class _Converter:
    def __init__(self, text: str, meta: dict):
        self.lines = text.replace("\r\n", "\n").split("\n")
        self.meta = {k: v for k, v in meta.items() if v}
        self.sections: list[dict] = []            # {kind, label, items: [("comment", s) | ("line", [bars])]}
        self.notes: list[str] = []
        self.dropped: dict[str, int] = {}
        self.all_bars: list[_Bar] = []
        self.pending: dict = {}
        self.group: dict | None = None            # open repeat group
        self.opt_group = False                    # inside [ … ]: optional chords
        self.last_group_end = None                # bar that closed the last repeat group (for "x4")
        self.quotes: list[str] = []               # annotations of the current line
        self.preamble: list[str] = []             # comments before the first section

    # ---- helpers
    def note(self, msg):
        if msg not in self.notes:
            self.notes.append(msg)

    def drop(self, what):
        self.dropped[what] = self.dropped.get(what, 0) + 1

    def section(self, label: str | None = None, kind: str | None = None, double_before: bool = False):
        if double_before and self.all_bars:
            self.all_bars[-1].double_after = True
        label = (label or "").strip()
        if kind is None:
            key = re.sub(r"[\s\d]+$", "", label.lower()).strip()
            kind = SECTION_KINDS.get(key, "part")
        self.sections.append({"kind": kind, "label": label, "items": []})

    def cur(self):
        if not self.sections:
            self.section("", "part")
        return self.sections[-1]

    def new_bar(self) -> _Bar:
        b = _Bar()
        if self.pending.pop("repeat_start", False):
            b.repeat_start = True
        if "volta" in self.pending:
            b.volta = self.pending.pop("volta")
        if "time" in self.pending:
            b.time = self.pending.pop("time")
        if "marks" in self.pending:
            b.marks += self.pending.pop("marks")
        self.all_bars.append(b)
        return b

    def end_mark(self, bars, name, text):
        target = bars[-1] if bars else (self.all_bars[-1] if self.all_bars else None)
        if target is None:
            self.note(f"'{name}' prima di qualsiasi battuta: ignorato.")
            return
        target.end_marks.append((name, text))

    def nashville(self, tok: str) -> str | None:
        m = NASHVILLE_RE.match(tok)
        if not m or "key" not in self.meta:
            return None
        acc, deg, rest = m.groups()
        key = self.meta["key"].strip()
        root_name = key[:-1] if key.endswith("m") and len(key) > 1 else key
        if root_name not in PITCH:
            return None
        pc = (PITCH[root_name] + SCALE[int(deg) - 1] + {"b": -1, "#": 1, "": 0}[acc]) % 12
        if "/" in rest:                               # 1/3 → C/E
            q, _, b = rest.partition("/")
            bm = NASHVILLE_RE.match(b)
            if bm and not bm.group(3):
                bpc = (PITCH[root_name] + SCALE[int(bm.group(2)) - 1] + {"b": -1, "#": 1, "": 0}[bm.group(1)]) % 12
                return spelling_for(key)[pc] + q + "/" + spelling_for(key)[bpc]
        rest = "m" + rest[1:] if rest.startswith("-") else rest
        return spelling_for(key)[pc] + rest

    def chord(self, raw: str, in_glue: bool = False):
        """One glued item → (chord, fraction, marks) or None. marks: push (1-2), optional, tie,
        strokes, fermata, diamond (SPEC §2.4b)."""
        t = raw
        marks: dict = {}
        q = QUOTE_RE.search(t)
        if q:                                           # A"1°" → annotation of A
            marks["note"] = self.quotes[int(q.group(1))]
            t = t[:q.start()] + t[q.end():]
        if t in ("*", "X") and in_glue:                 # a free beat: the chord before continues, [_] in v2
            return (FREE, None, marks)
        if t in ("N.C.", "NC", "N.C", "n.c."):
            return ("/", None, marks)
        m = re.fullmatch(r"r(1|2|4|8)", t)
        if m:
            return ("/", {"1": None, "2": 0.5, "4": 0.25, "8": 0.125}[m.group(1)], marks)
        while t.startswith("<") and not t.startswith("<>"):
            t = t[1:]
            marks["push"] = min(2, marks.get("push", 0) + 1)
        for suffix, mark in (("fermata", "fermata"), ("diamond", "diamond"), ("<>", "diamond")):
            if t.endswith(suffix) and len(t) > len(suffix):
                t = t[: -len(suffix)]
                marks[mark] = True
        while t and t[-1] in ",^?":
            c = t[-1]
            if c == ",":
                marks["strokes"] = marks.get("strokes", 0) + 1
            else:
                marks["tie" if c == "^" else "optional"] = True
            t = t[:-1]
        if self.opt_group:
            marks["optional"] = True
        if not t:
            return None
        if not CHORD_RE.match(t):
            nv = self.nashville(t)
            if nv:
                return (nv, None, marks)
            if NASHVILLE_RE.match(t):
                self.note(f"Numeri Nashville ('{t}'): indica la tonalità (Key: …) per convertirli in accordi.")
            else:
                self.note(f"Accordo non riconosciuto: '{t}' (lasciato com'è).")
        return (t, None, marks)

    def volta_label(self, tok: str) -> str:
        nums = []
        for part in tok.split("+"):
            m = re.fullmatch(r"(\d+)\.(?:-(\d+)\.)?", part)
            if m:
                a, b = int(m.group(1)), int(m.group(2) or m.group(1))
                nums += list(range(a, b + 1))
        return ", ".join(str(n) for n in nums) or "1"

    # ---- chord lines
    def chord_line(self, line: str) -> list[_Bar]:
        """One line of chords → its bars (blank-separated tokens, one bar each, `_` glues chords).

        Most of the special cases below come from the 234 real songs of the user's account, which
        use the syntax more loosely than the manual: endings glued to the chord ("1.C"), a repeat
        count after a space ("( … ) x4"), annotations glued to a simile mark, chords with their
        own parentheses ("C7(b9)" is not the end of a repeat), editor-only tokens (X, P1…)."""
        bars: list[_Bar] = []
        # quoted annotations may contain spaces: put them aside, a placeholder keeps their place
        self.quotes = []

        def keep(m):
            self.quotes.append(" ".join(m.group(1).split()).replace("]", ")"))
            return f"\x00{len(self.quotes) - 1}\x00"
        if line.count('"') % 2:                      # never closed: the annotation is one word, the chords after it stay
            at = line.rindex('"')
            word = re.match(r"\S*", line[at + 1:]).group(0)
            line = line[:at] + f'"{word}"' + line[at + 1 + len(word):]
            self.note(f"Virgolette non chiuse: annotazione \"{word}\" chiusa alla prima parola, da controllare.")
        line = re.sub(r'"([^"]*)"', keep, line)
        line = re.sub(r"\s+(\x00\d+\x00_)", r"\1", line)     # r2_* "riff"_*: one bar, the note on the part before
        toks = line.split()
        # after "1. …" a line indented with X and without a number is the next ending
        pad = next((k for k, t in enumerate(toks) if not re.fullmatch(r"X+", t)), 0)
        if pad and self.group and self.group["endings"] and not re.match(r"\d+\.", toks[pad]):
            n = int(self.group["endings"][-1].split(", ")[-1]) + 1
            toks.insert(pad, f"{n}.")
            self.note(f"Riga rientrata con X dopo una volta: letta come {n}ª volta, da controllare.")
        i = 0
        prev_tok = ""
        while i < len(toks):
            t = toks[i]
            i += 1
            # "1.C" / "2.%)": an ending glued to what follows; "%"note"": a note glued to a simile mark
            m = re.fullmatch(r"(\(?\d+\.(?:[-+]\d+\.)*)(\S+)", t)
            if m and not re.fullmatch(r"\d+", m.group(2)):
                t, toks[i:i] = m.group(1), [m.group(2)]
            q = QUOTE_RE.search(t)
            if q and re.fullmatch(r"\(?%%?\d*\)?(\d+x|x\d+)?", t[:q.start()] + t[q.end():]):
                t, toks[i:i] = t[:q.start()] + t[q.end():], [q.group(0)]
            last_tok, prev_tok = prev_tok, t
            if QUOTE_RE.fullmatch(t):                    # a lone annotation: for the chord before it
                prev = bars[-1] if bars else (self.all_bars[-1] if self.all_bars else None)
                note = self.quotes[int(t.strip("\x00"))]
                if prev is not None and prev.items:
                    ch, frac, mk = prev.items[-1]
                    prev.items[-1] = (ch, frac, {**mk, "note": f"{mk['note']} {note}".strip() if mk.get("note") else note})
                elif prev is not None:                  # a repeated bar (%): the note goes on the bar itself
                    prev.items = [("%", None, {"note": note})]
                else:
                    self.note("Annotazione senza un accordo prima: ignorata.")
                continue
            # X: spacer the site's editor uses to indent a line (e.g. to put a 2nd ending under the 1st;
            # our layout aligns endings by itself); P0-P9: colour palette switch. Neither is music.
            if re.fullmatch(r"X+|P\d", t):
                continue
            m = re.fullmatch(r"x(\d+)|(\d+)x", t)      # "( … ) x4": the count after a space
            if m and self.last_group_end is not None and GROUP_END_RE.match(last_tok or "") and \
                    last_tok.endswith((")", ":|")):
                n = int(m.group(1) or m.group(2))
                if self.last_group_end.repeat_end:
                    self.last_group_end.repeat_end = n
                continue
            if t.startswith(("D.C.", "D.S.")):           # navigation instruction, may span words
                words = [t]
                while i < len(toks) and toks[i].lower().rstrip(".") in ("al", "fine", "coda", "con", "senza", "rep", "segno"):
                    words.append(toks[i])
                    i += 1
                self.end_mark(bars, "dc" if t.startswith("D.C.") else "ds", nav_text(words[1:]))
                continue
            if t == "^":                                # a lone tie: the last chord is held over
                prev = bars[-1] if bars else (self.all_bars[-1] if self.all_bars else None)
                if prev is not None and prev.items:
                    ch, frac, mk = prev.items[-1]
                    prev.items[-1] = (ch, frac, {**mk, "tie": True})
                continue
            close_opt = False
            if t.startswith("[") and len(t) > 1:        # [G_D+7 … ]: chords in parentheses
                self.opt_group, t = True, t[1:]
            if t.endswith("]") and self.opt_group:
                close_opt, t = True, t[:-1]
            # prefixes: repeat start
            while t.startswith(("|:", "(")):
                self.pending["repeat_start"] = True
                self.group = {"has_volta": False, "endings": []}
                t = t[2:] if t.startswith("|:") else t[1:]
            # suffix: repeat end with optional count
            end_count = None
            m = GROUP_END_RE.match(t)
            if m and m.group(2) == ")" and m.group(1).count("(") >= m.group(1).count(")") + 1:
                m = None                                # ")" closes a chord's own "(", e.g. C7(b9)
            if m:
                t = m.group(1)
                end_count = int(m.group(3) or m.group(4) or 2)
            bar = None
            if t in ("", "|"):
                pass
            elif t == "||":
                if bars or self.all_bars:
                    (bars[-1] if bars else self.all_bars[-1]).double_after = True
            elif VOLTA_RE.match(t):
                prev = bars[-1] if bars else (self.all_bars[-1] if self.all_bars else None)
                if self.group and self.group["has_volta"] and prev is not None and not prev.repeat_end:
                    prev.repeat_end = 2                 # previous ending goes back to the start
                    prev.volta_end = True
                if self.group:
                    self.group["has_volta"] = True
                    self.group["endings"].append(self.volta_label(t))
                self.pending["volta"] = self.volta_label(t)
            elif TIME_RE.match(t):
                a, b = TIME_RE.match(t).groups()
                self.pending["time"] = f"{a}/{b}"
            elif t in ("$", "§", "O"):                  # segno / coda: at the start of the next bar
                self.pending.setdefault("marks", []).append("coda" if t == "O" else "segno")
            elif t in ("o", "fine", "Fine"):            # to coda / fine: at the end of the bar before
                self.end_mark(bars, "to_coda" if t == "o" else "fine", "")
            elif re.fullmatch(r"%%|%\d*", t):
                # simile marks: % repeats the previous bar, %% the previous two, %N the previous N;
                # they become real copies of those bars (the .chs has no multi-bar simile sign)
                n = 2 if t == "%%" else int(t[1:] or 1)
                prev = self.all_bars[-n:] if len(self.all_bars) >= n else []
                if not prev:
                    self.note(f"'{t}' senza battute precedenti: ignorato.")
                for src in prev:
                    bar = self.new_bar()
                    # a one-chord bar repeated → empty bar (the chord continues, rendered as %)
                    bar.items = [] if (n == 1 and len(src.items) == 1 and src.items[0][1] is None) else \
                        [(ch, frac, {k: v for k, v in mk.items() if k != "note"}) for ch, frac, mk in src.items]
                    bars.append(bar)
                bar = bars[-1] if prev else None
            elif t == "*":
                bar = self.new_bar()
                bars.append(bar)
                self.note("'*' (accordo da decidere) → battuta vuota.")
            else:
                parts = [p for p in t.split("_") if p]
                items = [x for x in (self.chord(p, len(parts) > 1) for p in parts) if x]
                if items:
                    bar = self.new_bar()
                    bar.items = items
                    bars.append(bar)
            if close_opt:
                self.opt_group = False
            if end_count is not None:
                target = bar or (bars[-1] if bars else (self.all_bars[-1] if self.all_bars else None))
                self.last_group_end = target
                if target is not None:
                    ends = self.group["endings"] if self.group else []
                    if len(ends) == 1 and ends[0].startswith("1"):
                        # "( … 1. C) D": only the ending that goes back is written, the music goes on after it
                        target.volta_end = True
                        target.repeat_end = max(end_count, int(ends[0].split(", ")[-1]) + 1)
                    elif ends:
                        target.volta_end = True          # last ending: no repeat sign
                        if len(ends) == 1:
                            self.note(f"Ritornello con la sola volta {ends[0]}: manca il punto in cui si torna "
                                      "indietro, da controllare.")
                    else:
                        target.repeat_end = end_count
                self.group = None
        return bars

    # ---- main
    def run(self) -> Conversion:
        """Header lines (Title:, Key:…), then each line by its first character: # comment, + page
        break / new section, : or = section title (= with a double bar), - or ; text, else chords."""
        lines = list(self.lines)
        # optional header lines
        captions = []                                    # small caption and annotation: the subtitle, as on the site
        while lines and (not lines[0].strip() or HEADER_RE.match(lines[0]) or META_COMMENT_RE.match(lines[0])):
            line = lines.pop(0)
            m = HEADER_RE.match(line)
            if not m:
                if line.strip():
                    self.preamble.append(line.strip()[1:].strip())
                continue
            k, v = m.group(1).lower(), m.group(2).replace("{", "(").replace("}", ")")
            if not v or v == "-":                        # an empty property of the site
                continue
            k = {"titolo": "title", "artista": "artist", "compositore": "artist", "composer": "artist",
                 "tonalità": "key", "tonalita": "key", "bpm": "tempo", "metro": "time", "time signature": "time",
                 "annotation": "caption", "small caption": "caption"}.get(k, k)
            if k == "key":                               # "E Major", "C# Minor" (the site's names) or "Em"
                km = KEY_NAME_RE.match(v)
                v = (km.group(1)[0].upper() + km.group(1)[1:] + ("m" if (km.group(2) or "").lower()
                                                                  in ("minor", "min", "m") else "")) if km else v
            if k == "tempo":
                v = (re.match(r"\d+", v) or [v])[0]
            if k == "time":
                tm = re.fullmatch(r"(\d+)\s*[/:]\s*(\d+)", v)
                if not tm:
                    continue
                v = f"{tm.group(1)}/{tm.group(2)}"
            if k == "caption":
                captions.append(v)
                continue
            self.meta.setdefault(k, v)
        if captions:
            self.meta.setdefault("subtitle", " - ".join(captions))
        for raw in lines:
            line = raw.strip()
            if not line:
                continue
            c = line[0]
            if c == "#":
                if self.sections:
                    self.cur()["items"].append(("comment", line[1:].strip()))
                else:
                    self.preamble.append(line[1:].strip())
            elif c == "+":
                if line[1:].strip():
                    self.section(line[1:].strip())
            elif line.startswith("<="):
                self.section(line[2:].strip(), double_before=False)
            elif line.startswith(("<-", ">-", ">=")):
                self.cur()["items"].append(("comment", line[2:].strip()))
            elif c in ":=":
                self.section(line[1:].strip(), double_before=(c == "="))
            elif c in "-;":                              # text lines (";" keeps spaces there: not here)
                if line[1:].strip():
                    self.cur()["items"].append(("text", " ".join(line[1:].split())))
            else:
                if re.match(r"^X+\s", line):              # indentation spacer: our 2nd endings align by themselves
                    line = re.sub(r"^X+\s*", "", line)
                bars = self.chord_line(line)
                if bars:
                    self.cur()["items"].append(("line", bars))
        for what, n in self.dropped.items():
            self.note(f"Segni ritmici non supportati, rimossi: {what} ×{n}.")
        return Conversion(self.serialize(), self.notes)

    # ---- output
    def serialize(self) -> str:
        """The .chs source: header, conversion notes as comments, then each section with one source
        line per original line. Lines after the first start with {br} so the original line breaks
        are kept; an open ending goes on over the lines (the .chs closes it at :|, {volta_end} or the
        section's end, not at a line break). Fractions of a bar from
        the original (r2, r4) become durations in notes of the denominator of the time in force."""
        m = self.meta
        num, den = (m.get("time") or "4/4").replace(":", "/").split("/")
        beats = int(num)                    # a bar in notes of the denominator, the unit of :n
        out = ["# Importato da Chord Sheet Maker (chordsheet.com)", "{format: v1}"]     # then upgraded (convert)
        for k in ("title", "subtitle", "artist", "key", "tempo", "capo"):
            if m.get(k):
                out.append(f"{{{k}: {m[k]}}}")
        out.append(f"{{time: {num}/{den}}}")
        if m.get("tags"):
            out.append(f"{{tags: {m['tags']}}}")
        # bars per line: the most common line length of the original (long lines wrap by themselves,
        # shorter ones keep their break thanks to {br})
        widths = [len(it[1]) for s in self.sections for it in s["items"] if it[0] == "line"]
        bpl = max(set(widths), key=lambda w: (widths.count(w), w == 4)) if widths else 4
        if bpl != 4:
            out.append(f"{{bars_per_line: {bpl}}}")
        out += [f"# {c}" if c else "#" for c in self.preamble]
        if self.notes:
            out.append("#")
            out.append("# Note di conversione:")
            out += [f"#  - {n}" for n in self.notes]
        cur_beats = beats
        for s in self.sections:
            if not s["items"] and not s["label"]:
                continue                        # a title without music stays: it is the song's form ("= A + Chorus")
            out.append("")
            out.append(f"{{start_of_{s['kind']}{': ' + s['label'] if s['label'] else ''}}}")
            first_line = True
            for kind, val in s["items"]:
                if kind in ("comment", "text"):
                    if kind == "text":
                        out.append("{text: " + val.replace("{", "(").replace("}", ")") + "}")
                    else:
                        out.append(f"# {val}" if val else "#")
                    continue
                parts = []
                if not first_line:
                    parts.append("{br}")
                first_line = False
                parts.append("|:" if val[0].repeat_start else "|")
                for j, b in enumerate(val):
                    if b.time:
                        parts.append(f"{{time: {b.time}}}")
                        n_, d_ = b.time.split("/")
                        cur_beats = int(n_)
                    if b.volta:
                        parts.append(f"{{volta: {b.volta}}}")
                    parts += [f"{{{mk}}}" for mk in b.marks]
                    for ch, frac, mk in b.items:
                        dur = "" if frac is None else f":{frac * cur_beats:g}"
                        parts.append(chord_token(ch, dur, mk))
                    parts += [f"{{{n}: {v}}}" if v else f"{{{n}}}" for n, v in b.end_marks]
                    if b.repeat_end:
                        parts.append(":|" + (f" x{b.repeat_end}" if b.repeat_end > 2 else ""))
                    elif b.double_after:
                        parts.append("||")
                    else:
                        parts.append("|")
                    if b.volta_end and not b.repeat_end:
                        parts.append("{volta_end}")
                    if j + 1 < len(val) and val[j + 1].repeat_start:
                        parts.append("|:")
                out.append(" ".join(parts))
            out.append(f"{{end_of_{s['kind']}}}")
        return "\n".join(out) + "\n"


def convert(text: str, *, title: str = "", artist: str = "", key: str = "", tempo: str = "", time: str = "",
            subtitle: str = "") -> Conversion:
    """chordsheet.com text → Conversion(chs, notes). Keyword arguments fill in metadata that
    chordsheet.com keeps in form fields (they win over header lines in the text)."""
    out = _Converter(text, dict(title=title, artist=artist, key=key, tempo=tempo, time=time, subtitle=subtitle)).run()
    # written in format v1 (its stop [/] and rhythm strokes match the site's), then upgraded to the current
    # format, which keeps the rhythm (formats.v2.from_v1); the free beats become [_]
    chs = upgrade(out.chs)[0].replace(FREE, "_")
    return Conversion(keyfind.add_key(chs), out.notes)          # a song without a key: the one its chords say


# ---- one public sheet, or a source text, into the library (the app's import)
PUBLIC_URL = "https://www.chordsheet.com/public/source/"
PUBLIC_RE = re.compile(r"(?:https?://)?(?:www\.)?chordsheet\.com/public/(?:source/|png/)?([A-Za-z0-9]{4,16})(?:\.pdf)?/?(?:[?#]\S*)?", re.I)
USER_AGENT = "ModernSheet/1.0 (chordsheet.com import)"


class SiteError(Exception):
    """The site could not be reached or answered something unexpected."""


def parse_source_page(page: str) -> tuple[str, str, str]:
    """(source, title, artist) from a song's "view source" page: the source is the first <pre>, title
    and artist come from the page title "Title · Artist · View Source· …"."""
    pre = re.search(r"<pre[^>]*>(.*?)</pre>", page, re.S)
    if pre is None:
        raise SiteError(tr("csm.no_source"))
    source = html.unescape(pre.group(1))
    t = re.search(r"<title>(.*?)</title>", page, re.S)
    parts = [p.strip() for p in html.unescape(t.group(1)).split("·")] if t else []
    title = parts[0] if parts else ""
    artist = parts[1] if len(parts) > 2 and parts[1] != "-" else ""
    return source.strip("\n"), title, artist


def public_code(url: str) -> str:
    """The code of a sheet its author made public (https://www.chordsheet.com/public/CODE), or ""."""
    m = PUBLIC_RE.fullmatch(url.strip())
    return m.group(1) if m else ""


def fetch_public(url: str, open_url=urllib.request.urlopen) -> tuple[str, str, str]:
    """(source, title, artist) of a public sheet, from the page the site links as SOURCE: one request, no login.
    The address is made from the code alone, so nothing else is ever opened. Key, BPM and time are not on it."""
    code = public_code(url)
    if not code:
        raise SiteError("not a public chordsheet.com link")
    req = urllib.request.Request(PUBLIC_URL + code, headers={"User-Agent": USER_AGENT})
    try:
        with open_url(req, timeout=20) as r:
            page = r.read(2_000_000).decode("utf-8", "replace")
    except urllib.error.HTTPError as err:
        raise SiteError(f"HTTP {err.code}") from err
    except (urllib.error.URLError, OSError) as err:
        raise SiteError(str(getattr(err, "reason", err))) from err
    return parse_source_page(page)                   # an unknown code answers a page without a source


def bar_count(text: str) -> int:
    """How many bars a source text gives (0: nothing to import). Words that are not chords do not count, so a text of
    another kind is not taken for a song."""
    song = parse(convert(text).chs)
    return sum(any(e.chord and CHORD_RE.match(e.chord) for e in b.events) for b in song.bars)


def is_source(text: str) -> bool:
    """Whether a text is a chordsheet.com source (the "Chords" field) rather than words with chords over them: it gives
    bars, and hardly any of its words are not chords (a draft's .txt is drawn as a chord chart then, SPEC §2.2c)."""
    good = bad = 0
    for b in parse(convert(text).chs).bars:
        for e in b.events:
            if e.chord and not e.symbol and e.chord not in ("/", "N.C."):
                if CHORD_RE.match(e.chord):
                    good += 1
                else:
                    bad += 1
    return good > 0 and bad * 10 <= good


def transpose_chs(chs: str, semis: int) -> str:
    """A converted song moved by `semis`: the chord of every [..] (its name, before a duration, a mark or an annotation)
    and every {key: …}, spelled for the new key. Comments stay. For importing a draft in the key it is shown in."""
    from .theory import transpose_chord, transpose_key
    if semis % 12 == 0:
        return chs
    m = re.search(r"^\{key: ([^}]+)\}", chs, re.M)
    key = transpose_key(m.group(1).strip(), semis) if m else "C"

    def chord(mt: re.Match) -> str:
        inner = mt.group(1)
        name = re.match(r'[^\s:"]*', inner).group()
        return "[" + (transpose_chord(name, semis, key) or name) + inner[len(name):] + "]"

    def line(ln: str) -> str:
        if ln.lstrip().startswith("#"):
            return ln
        mk = re.match(r"^\{key: ([^}]+)\}$", ln)
        if mk:
            return "{key: " + transpose_key(mk.group(1).strip(), semis) + "}"
        return re.sub(r"\[([^\]]*)\]", chord, ln)
    return "\n".join(line(ln) for ln in chs.split("\n"))


def import_text(dest: Path, text: str, title: str = "", artist: str = "", origin: str = "",
                transpose: int = 0) -> tuple[Path, list[str]]:
    """Save a source text as a new song in `dest`, never overwriting. `title` is used when the text has no Title line
    of its own; `origin` is the public link, kept as a comment; `transpose`: semitones to move it (a draft imported in
    the key it was shown in). Returns the file and what is to check in it."""
    conv = convert(text, artist=artist)
    if "\n{title: " not in conv.chs:
        conv = convert(text, title=title, artist=artist)
    if transpose % 12:
        conv = replace(conv, chs=transpose_chs(conv.chs, transpose))
    problems = list(conv.notes) + list(parse(conv.chs).warnings)
    lines = conv.chs.split("\n")
    at = next(i for i, line in enumerate(lines) if line.startswith("{time:")) + 1
    if origin:
        lines.insert(at, f"# chordsheet.com: {origin}")
    if problems:
        lines.insert(at, "{tags: import_warn}")
    m = re.search(r"^\{title: (.*)\}$", conv.chs, re.M)
    path = new_song_path(dest, (m.group(1) if m else title) or "chordsheet.com")
    path.write_text("\n".join(lines), encoding="utf-8")
    return path, problems
