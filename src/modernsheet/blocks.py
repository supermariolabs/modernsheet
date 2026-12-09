"""Guided editor: the blocks of the .chs format, built from a few options (SPEC §8.2, *Editor guidato*).

Standard library only. Each block is described by the fields of its dialog (`Block.fields`), a
function that writes its source from the chosen values (`build`) and where it goes in the song
(`place`). The app draws the dialog from the fields, shows the source that will be written and calls
`insert`; nothing here knows about Flet.

Where blocks go:
    inline    at the caret (a chord, a navigation sign, a line break)
    line      on a line of its own at the caret (after the caret's line if it is in the middle of one)
    music     like `line`, but bars must be inside a section: outside any section the block is wrapped
              in a new verse; inside a {start_of_notes} block it goes after its end
    outside   between sections (a section, a reference): inside a section, after its end
    header    the song's header directives, updated in place (empty value = line removed)

Example content (chords, notes, lyrics) is written in the key and time signature in force at the
caret, between two comment lines that say it is to be replaced; it stays active so that the preview
shows it.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Callable

from .i18n import tr
from .syntax import SECTIONS, open_notes, open_section

# ---------------------------------------------------------------- music helpers

LETTERS = "CDEFGAB"
NATURAL = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
MAJOR_STEPS = [0, 2, 4, 5, 7, 9, 11]
MINOR_STEPS = [0, 2, 3, 5, 7, 8, 10]                # natural minor
ACCIDENTAL = {-2: "bb", -1: "b", 0: "", 1: "#", 2: "##"}
KEY_RE = re.compile(r"^([A-G])([#b]?)(m?)$")

KEYS = ["C", "G", "D", "A", "E", "B", "F#", "C#", "F", "Bb", "Eb", "Ab", "Db", "Gb",
        "Am", "Em", "Bm", "F#m", "C#m", "G#m", "D#m", "Dm", "Gm", "Cm", "Fm", "Bbm", "Ebm"]
TIMES = ["4/4", "3/4", "2/4", "2/2", "6/8", "9/8", "12/8", "5/4", "7/8"]
ROOTS = ["C", "D", "E", "F", "G", "A", "B"]
BASSES = ["C", "C#", "Db", "D", "Eb", "E", "F", "F#", "Gb", "G", "Ab", "A", "Bb", "B"]
QUALITIES = ["", "m", "7", "maj7", "m7", "m7b5", "dim", "dim7", "aug", "sus4", "sus2", "7sus4",
             "6", "m6", "9", "m9", "maj9", "add9", "7b9", "7#9", "11", "13"]
DURATIONS = ["", "0.5", "1", "1.5", "2", "3", "4", "6"]
TUNINGS = ["standard", "drop D", "double drop D", "DADGAD", "open G", "open D", "open E",
           "half step down", "bass", "bass 5", "ukulele"]


def scale(key: str) -> list[str]:
    """The seven notes of the key, spelled with consecutive letters: scale("Bb") = Bb C D Eb F G A,
    scale("F#m") = F# G# A B C# D E (natural minor)."""
    m = KEY_RE.match(key or "") or KEY_RE.match("C")
    letter, acc, minor = m.groups()
    tonic = (NATURAL[letter] + {"#": 1, "b": -1}.get(acc, 0)) % 12
    steps = MINOR_STEPS if minor else MAJOR_STEPS
    start = LETTERS.index(letter)
    out = []
    for i, step in enumerate(steps):
        name = LETTERS[(start + i) % 7]
        diff = ((tonic + step) - NATURAL[name] + 6) % 12 - 6
        out.append(name + ACCIDENTAL.get(diff, ""))
    return out


def progression(key: str, n: int) -> list[str]:
    """n example chords in the key: I vi ii7 V7 (major) or i VI iv V7 (minor), repeated."""
    notes = scale(key)
    minor = key.endswith("m")
    degrees = [(1, "m"), (6, ""), (4, "m"), (5, "7")] if minor else [(1, ""), (6, "m"), (2, "m7"), (5, "7")]
    return [notes[d - 1] + q for d, q in (degrees[i % 4] for i in range(n))]


def beats(time: str) -> tuple[int, int]:
    """(numerator, denominator) of a time signature, 4/4 if it cannot be read."""
    m = re.match(r"^\s*(\d+)\s*/\s*(\d+)\s*$", time or "")
    return (int(m.group(1)), int(m.group(2))) if m else (4, 4)


def escape(text: str) -> str:
    """Write characters with a meaning (| [ ] { } ") as text (SPEC §2.1)."""
    return re.sub(r'([|\[\]{}"\\])', r"\\\1", text.strip())


def unescape(text: str) -> str:
    """The text a value shows (backslashes of escape() removed), for the dialog."""
    return re.sub(r"\\(.)", r"\1", text)


def _header_lines(block: "Block", values: dict) -> dict[str, str]:
    """name -> value as written in the source: text fields escaped, empty = remove."""
    out = {}
    keys = block.header_keys(values) if block.header_keys else [f.key for f in block.fields]
    for f in block.fields:
        if f.key in HEADER and f.key in keys:
            value = str(values.get(f.key) or "").strip()
            out[f.key] = escape(value) if f.kind == "text" else value
    return out


# ---------------------------------------------------------------- context at the caret

@dataclass
class Context:
    key: str = "C"                  # key in force at the caret
    time: str = "4/4"               # time signature in force at the caret
    section: str | None = None      # kind of the section open at the caret
    in_notes: bool = False          # inside {start_of_notes} … {end_of_notes}
    sections: list[str] = field(default_factory=list)   # labels of the sections before the caret
    voltas: dict[str, list[str]] = field(default_factory=dict)   # label -> its volta numbers
    header: dict[str, str] = field(default_factory=dict)  # header directives (name -> value)
    bars_before: bool = False       # music in the open section before the caret
    bars_after: bool = False        # music in the open section after the caret


_DIRECTIVE_RE = re.compile(r"^\s*\{\s*([A-Za-z_]+)\s*(?::\s*(.*?))?\s*\}\s*$")
_START_RE = re.compile(r"\{\s*start_of_([A-Za-z_]+)\s*(?::\s*([^}]*))?\}", re.I)


def _lines(text: str):
    """(offset, line) of every line that is not a comment."""
    pos = 0
    for line in text.split("\n"):
        if not line.lstrip().startswith("#"):
            yield pos, line
        pos += len(line) + 1


def context(text: str, caret: int) -> Context:
    ctx = Context()
    before = text[:caret]
    for _, line in _lines(before):
        for name, value in re.findall(r"\{\s*(key|time)\s*:\s*([^}]*)\}", line, re.I):
            if name.lower() == "key" and KEY_RE.match(value.strip()):
                ctx.key = value.strip()
            elif name.lower() == "time":
                ctx.time = value.strip()
        for kind, label in _START_RE.findall(line):
            if kind.lower() != "notes":
                name = (label or "").strip() or kind.replace("_", " ").capitalize()
                if name not in ctx.sections:
                    ctx.sections.append(name)
    for m in _START_RE.finditer(before):
        kind = m.group(1)
        if kind.lower() == "notes" or text[text.rfind("\n", 0, m.start()) + 1:m.start()].lstrip().startswith("#"):
            continue
        name = (m.group(2) or "").strip() or kind.replace("_", " ").capitalize()
        close = re.compile(r"\{\s*end_of_" + re.escape(kind) + r"\s*\}", re.I).search(text, m.end())
        body = text[m.end():close.start() if close else len(text)]
        numbers = [n for _, line in _lines(body) for v in re.findall(r"\{\s*volta\s*:\s*([^}]*)\}", line, re.I)
                   for n in re.findall(r"\d+", v)]
        ctx.voltas.setdefault(name, sorted(set(numbers), key=int))
    ctx.section = open_section(text, caret)
    ctx.in_notes = open_notes(text, caret)
    if ctx.section:
        starts = [m.end() for m in re.finditer(r"\{\s*start_of_" + re.escape(ctx.section) + r"\b[^}]*\}", before, re.I)]
        start = starts[-1] if starts else 0
        close = re.compile(r"\{\s*end_of_" + re.escape(ctx.section) + r"\s*\}", re.I).search(text, caret)
        stop = close.start() if close else len(text)

        def music(part: str) -> bool:
            return any(re.search(r"[|\[]", line) for _, line in _lines(part))

        ctx.bars_before, ctx.bars_after = music(text[start:caret]), music(text[caret:stop])
    ctx.header = header_values(text)
    return ctx


# ---------------------------------------------------------------- header directives

HEADER = ["title", "subtitle", "artist", "composer", "key", "time", "tempo", "capo", "tuning", "view", "columns",
          "orientation", "page_fit", "chords", "theme", "font", "bar_width", "notation", "chord_symbols", "note_names", "label_colors",
          "row_spacing", "staff_size", "chord_size", "lyric_size", "note_size", "tags", "draft"]
_HEADER_ANCHORS = set(HEADER) | {"format", "view", "created", "modified", "bar_width", "row_spacing", "bars_per_line",
                                 "label_colors", "section_colors"}


def _header_end(text: str) -> int:
    """Offset where the header ends: the first section, music line or reference."""
    for pos, line in _lines(text):
        s = line.strip()
        if re.match(r"\{\s*(start_of_|ref\b|musicxml\b)", s, re.I) or "|" in s or ("[" in s and not s.startswith("{")):
            return pos
    return len(text)


def header_values(text: str) -> dict[str, str]:
    out: dict[str, str] = {}
    head = text[:_header_end(text)]
    for _, line in _lines(head):
        m = _DIRECTIVE_RE.match(line)
        if m and m.group(1).lower() in HEADER and m.group(1).lower() not in out:
            out[m.group(1).lower()] = (m.group(2) or "").strip()
    return out


def update_header(text: str, values: dict[str, str]) -> tuple[str, int]:
    """Set header directives: existing lines get the new value (or go away when empty), new ones go
    after the last header directive (after {format}, else at the top), in the usual order.
    Returns the new text and the offset right after the header lines written."""
    lines = text.split("\n")
    end = _header_end(text)
    n_head = text[:end].count("\n") if end < len(text) else len(lines)

    def directive(i: int) -> str | None:
        m = _DIRECTIVE_RE.match(lines[i])
        return m.group(1).lower() if m and not lines[i].lstrip().startswith("#") else None

    found: dict[str, int] = {}
    for i in range(n_head):
        if directive(i) in HEADER:
            found.setdefault(directive(i), i)
    remove: set[int] = set()
    for name, value in values.items():
        value = value.strip()
        if name in found:
            if value:
                lines[found[name]] = f"{{{name}: {value}}}"
            else:
                remove.add(found[name])
    anchor = max((i for i in range(n_head) if directive(i) in _HEADER_ANCHORS and i not in remove), default=-1)
    new = [f"{{{name}: {values[name].strip()}}}" for name in HEADER
           if name in values and values[name].strip() and name not in found]
    out: list[str] = [] if anchor >= 0 else list(new)
    stop = len(out)
    for i, line in enumerate(lines):
        if i in remove:
            continue
        out.append(line)
        if i == anchor:
            out.extend(new)
            stop = len(out)
    text = "\n".join(out)
    return text, min(sum(len(line) + 1 for line in out[:stop]), len(text))


# ---------------------------------------------------------------- blocks

@dataclass
class Field:
    key: str
    kind: str                                    # "text" | "choice" | "switch"
    default: object = ""
    options: list | Callable[[Context, dict], list] | None = None   # values or (value, label) pairs
    visible: Callable[[dict], bool] | None = None
    labelled: bool = False                       # every option label from i18n "wiz.v.<field>.<value>"
    labels: dict[str, str] = field(default_factory=dict)   # some option labels: value -> i18n key

    def choices(self, ctx: Context, values: dict | None = None) -> list[tuple[str, str]]:
        """(value, label) of a choice, labels in the current language (never translated at import);
        computed options may depend on the context and on the other values of the dialog."""
        opts = self.options(ctx, values or {}) if callable(self.options) else (self.options or [])
        out = []
        for o in opts:
            value, label = o if isinstance(o, tuple) else (o, o)
            if value in self.labels:
                label = tr(self.labels[value])
            elif self.labelled:
                label = tr(f"wiz.v.{self.key}.{value or 'none'}")
            out.append((value, label))
        return out


@dataclass
class Block:
    id: str
    icon: str                                    # Lucide icon name (ui_icons)
    fields: list[Field]
    build: Callable[[dict, Context], str]
    place: str | Callable[[dict], str]
    prefill: Callable[[Context], dict] | None = None
    ready: Callable[[Context], bool] | None = None   # False: nothing to insert (the dialog says why)
    header_keys: Callable[[dict], list[str]] | None = None   # header placement: the fields it writes

    def placement(self, values: dict) -> str:
        return self.place(values) if callable(self.place) else self.place

    def blocked(self, values: dict, ctx: Context) -> str | None:
        """Why the block cannot be written at the caret (an i18n key), or None. Blocks written at the
        caret belong to bars: inside a section (signs and line breaks not in a notes block)."""
        if self.ready and not self.ready(ctx):
            return f"wiz.{self.id}.not_ready"
        if self.placement(values) == "inline":
            if not ctx.section:
                return "wiz.need_section"
            if ctx.in_notes and self.id != "chord":
                return "wiz.not_in_notes"
            if self.id == "nav":
                if values.get("sign") in ("segno", "coda") and not ctx.bars_after:
                    return "wiz.nav.no_bar_after"
                if values.get("sign") not in ("segno", "coda") and not ctx.bars_before:
                    return "wiz.nav.no_bar_before"
        return None

    def defaults(self, ctx: Context) -> dict:
        values = {}
        for f in self.fields:
            opts = f.choices(ctx, values) if f.kind == "choice" else None
            values[f.key] = f.default if not opts or f.default in [v for v, _ in opts] else opts[0][0]
        if self.prefill:
            values.update(self.prefill(ctx))
        return self.normalize(values, ctx)

    def normalize(self, values: dict, ctx: Context) -> dict:
        """After a change: every choice holds one of its current options (e.g. the volta of a
        reference, whose options follow the chosen section)."""
        out = dict(values)
        for f in self.fields:
            if f.kind == "choice":
                opts = [v for v, _ in f.choices(ctx, out)]
                if opts and out.get(f.key) not in opts:
                    out[f.key] = f.default if f.default in opts else opts[0]
        return out


def field_label(block: Block, f: Field) -> str:
    """The label of a field in the dialog: "wiz.f.<block>.<field>" if the block has its own, else
    "wiz.f.<field>"."""
    own = f"wiz.f.{block.id}.{f.key}"
    text = tr(own)
    return text if text != own else tr(f"wiz.f.{f.key}")


def _example(lines: list[str]) -> list[str]:
    return [f"# ▼ {tr('wiz.example_start')}", *lines, f"# ▲ {tr('wiz.example_end')}"]


def _rows(cells: list[str], per_row: int = 4) -> list[list[str]]:
    return [cells[i:i + per_row] for i in range(0, len(cells), per_row)] or [[]]


def _bar_line(cells: list[str]) -> str:
    return "| " + " | ".join(cells) + " |"


def _lyrics(n: int) -> list[str]:
    words = tr("wiz.lyrics_words").split()
    return [" ".join(words[(2 * i) % len(words):(2 * i) % len(words) + 2]) for i in range(n)]


def _chord_bars(values: dict, ctx: Context, n: int) -> list[str]:
    """n bars: example chords (with lyrics) or empty bars."""
    content = values.get("content", "chords")
    if content == "empty":
        return ["" for _ in range(n)]
    chords = progression(ctx.key, n)
    if content == "lyrics":
        return [f"[{c}]{w}" for c, w in zip(chords, _lyrics(n))]
    return [f"[{c}]" for c in chords]


# -- header

def _build_header(v: dict, ctx: Context) -> str:
    return "\n".join(f"{{{k}: {v[k].strip()}}}" for k in HEADER if k in v and str(v[k]).strip())


HEADER_BLOCK = Block(
    "header", "heading",
    [Field("title", "text"), Field("subtitle", "text"), Field("artist", "text"), Field("composer", "text"),
     Field("key", "choice", "", [("", "—"), *KEYS]),
     Field("time", "choice", "", [("", "—"), *TIMES]),
     Field("tempo", "text"),
     Field("capo", "choice", "", [("", "—"), *[str(i) for i in range(1, 12)]]),
     Field("tags", "text")],
    _build_header, "header",
    prefill=lambda ctx: {k: unescape(v) for k, v in ctx.header.items() if k in
                         ("title", "subtitle", "artist", "composer", "key", "time", "tempo", "capo", "tags")})


# -- section

def _section_kind(v: dict) -> str:
    if v.get("kind") == "custom":
        return re.sub(r"[^a-z0-9_]", "", (v.get("custom") or "").strip().lower().replace(" ", "_")) or "part"
    return v.get("kind") or "verse"


def _build_section(v: dict, ctx: Context) -> str:
    kind = _section_kind(v)
    label = escape(v.get("label") or "") or (tr(f"section.{kind}") if kind in SECTIONS else
                                             (v.get("custom") or "").strip() or kind.capitalize())
    n = int(v.get("bars") or 4)
    rows = [_bar_line(r) for r in _rows(_chord_bars(v, ctx, n))]
    body = rows if v.get("content") == "empty" else _example(rows)
    return "\n".join([f"{{start_of_{kind}: {label}}}", *body, f"{{end_of_{kind}}}"])


SECTION_BLOCK = Block(
    "section", "rows-3",
    [Field("kind", "choice", "verse", [*SECTIONS, "custom"], labelled=True),
     Field("custom", "text", "", visible=lambda v: v.get("kind") == "custom"),
     Field("label", "text"),
     Field("bars", "choice", "4", [str(i) for i in (1, 2, 3, 4, 6, 8, 12, 16)]),
     Field("content", "choice", "chords", ["empty", "chords", "lyrics"], labelled=True)],
    _build_section, "outside")


# -- repeat and endings

def _build_repeat(v: dict, ctx: Context) -> str:
    n = int(v.get("bars") or 4)
    endings = int(v.get("endings") or 0)
    times = int(v.get("times") or 2)
    example = v.get("example", True)
    body = _chord_bars({"content": "chords" if example else "empty"}, ctx, n)
    rows = _rows(body)
    lines = []
    for i, row in enumerate(rows):
        start = "|: " if i == 0 else "| "
        last = i == len(rows) - 1
        end = (" :|" + (f" x{times}" if times > 2 else "")) if last and not endings else " |"
        lines.append(start + " | ".join(row) + end)
    if endings:
        m = int(v.get("ending_bars") or 1)
        for k in range(1, endings + 1):
            if example:
                chords = progression(ctx.key, 4)
                cells = [f"[{chords[(j + 2) % 4] if k < endings else chords[0]}]" for j in range(m)]
                if k < endings and m:
                    cells[-1] = f"[{chords[3]}]"
            else:
                cells = ["" for _ in range(m)]
            lines.append(f"{{volta: {k}}} " + " | ".join(cells) + (" :|" if k < endings else " ||"))
    return "\n".join(_example(lines) if example else lines)


REPEAT_BLOCK = Block(
    "repeat", "repeat",
    [Field("bars", "choice", "4", [str(i) for i in (1, 2, 3, 4, 6, 8)]),
     Field("endings", "choice", "0", ["0", "2", "3"], labelled=True),
     Field("times", "choice", "2", [str(i) for i in range(2, 9)], visible=lambda v: v.get("endings") == "0"),
     Field("ending_bars", "choice", "2", [str(i) for i in range(1, 5)], visible=lambda v: v.get("endings") != "0"),
     Field("example", "switch", True)],
    _build_repeat, "music")


# -- chord

def _build_chord(v: dict, ctx: Context) -> str:
    quality = (v.get("custom") or "").strip() if v.get("quality") == "custom" else v.get("quality") or ""
    name = v.get("root", "C") + v.get("accidental", "") + quality
    if v.get("bass"):
        name += "/" + v["bass"]
    out = v.get("anticipation", "") + (f"({name})" if v.get("optional") else name)
    if v.get("duration"):
        out += ":" + v["duration"]
    out += ("~" if v.get("tie") else "") + "," * int(v.get("slashes") or 0)
    words = [w for w, on in (("fermata", v.get("fermata")), ("diamond", v.get("diamond"))) if on]
    if (v.get("annotation") or "").strip():
        words.append('"' + v["annotation"].strip().replace("\\", "\\\\").replace('"', '\\"').replace("]", "") + '"')
    return "[" + " ".join([out, *words]) + "]"


CHORD_BLOCK = Block(
    "chord", "music-2",
    [Field("root", "choice", "C", ROOTS),
     Field("accidental", "choice", "", [("", "—"), ("#", "♯"), ("b", "♭")]),
     Field("quality", "choice", "", [*QUALITIES, "custom"],
           labels={"": "wiz.v.quality.none", "custom": "wiz.v.quality.custom"}),
     Field("custom", "text", "", visible=lambda v: v.get("quality") == "custom"),
     Field("bass", "choice", "", [("", "—"), *BASSES]),
     Field("duration", "choice", "", DURATIONS, labels={"": "wiz.v.auto"}),
     Field("optional", "switch", False),
     Field("anticipation", "choice", "", [("", "—"), ("<", "<"), ("<<", "<<")]),
     Field("tie", "switch", False),
     Field("slashes", "choice", "0", [str(i) for i in range(0, 5)]),
     Field("fermata", "switch", False),
     Field("diamond", "switch", False),
     Field("annotation", "text")],
    _build_chord, "inline",
    prefill=lambda ctx: {"root": scale(ctx.key)[0][0], "accidental": scale(ctx.key)[0][1:2]})


# -- key and time changes

def _build_change(v: dict, ctx: Context) -> str:
    what = v.get("what", "key")
    out = []
    if what in ("key", "key_time"):
        out.append(f"{{key: {v.get('key') or ctx.key}}}")
    if what in ("time", "key_time"):
        out.append(f"{{time: {v.get('time') or ctx.time}}}")
    return "\n".join(out)


CHANGE_BLOCK = Block(
    "change", "key-round",
    [Field("what", "choice", "key", ["key", "time", "key_time"], labelled=True),
     Field("key", "choice", "G", KEYS, visible=lambda v: v.get("what") != "time"),
     Field("time", "choice", "3/4", TIMES, visible=lambda v: v.get("what") != "key")],
    _build_change, "line",
    prefill=lambda ctx: {"key": ctx.key, "time": ctx.time})


# -- navigation signs

def _build_nav(v: dict, ctx: Context) -> str:
    sign = v.get("sign", "segno")
    if sign in ("dc", "ds") and v.get("target"):
        return f"{{{sign}: {v['target']}}}"
    return f"{{{sign}}}"


NAV_BLOCK = Block(
    "nav", "signpost",
    [Field("sign", "choice", "segno", ["segno", "coda", "to_coda", "fine", "dc", "ds"],
           labelled=True),
     Field("target", "choice", "", [("", "—"), ("al Fine", "al Fine"), ("al Coda", "al Coda")],
           visible=lambda v: v.get("sign") in ("dc", "ds"))],
    _build_nav, "inline")


# -- text line

TEXT_BLOCK = Block(
    "text", "type",
    [Field("text", "text")],
    lambda v, ctx: f"{{text: {escape(v.get('text') or '') or tr('wiz.text_example')}}}", "music")


# -- reference

def _build_ref(v: dict, ctx: Context) -> str:
    out = v.get("section") or ""
    if int(v.get("times") or 1) > 1:
        out += f" x{v['times']}"
    if v.get("mode") in ("once", "short"):
        out += f" ${v['mode']}"
    if v.get("volta") and v["volta"] != "0":
        out += f" $volta {v['volta']}"
    if (v.get("rename") or "").strip():
        out += " = " + escape(v["rename"])
    if (v.get("note") or "").strip():
        out += " | " + escape(v["note"])
    return f"{{ref: {out}}}"


REF_BLOCK = Block(
    "ref", "copy",
    [Field("section", "choice", "", lambda ctx, v: ctx.sections),
     Field("times", "choice", "1", [str(i) for i in range(1, 5)]),
     Field("mode", "choice", "full", ["full", "once", "short"], labelled=True),
     Field("volta", "choice", "0", lambda ctx, v: [("0", "—"), *ctx.voltas.get(v.get("section", ""), [])],
           visible=lambda v: True),
     Field("rename", "text"),
     Field("note", "text")],
    _build_ref, "outside",
    prefill=lambda ctx: {"section": ctx.sections[-1]} if ctx.sections else {},
    ready=lambda ctx: bool(ctx.sections))


# -- written notes

def _build_notes(v: dict, ctx: Context) -> str:
    n = int(v.get("bars") or 2)
    if not v.get("example", True):
        rows = _rows(["R*"] * n, 2)
        return "\n".join(["{start_of_notes}", *[_bar_line(r) for r in rows], "{end_of_notes}"])
    num, den = beats(ctx.time)
    notes = scale(ctx.key)
    minor = ctx.key.endswith("m")
    degrees = [1, 6, 4, 5] if minor else [1, 6, 2, 5]
    bars, words = [], []
    for i in range(n):
        d = degrees[i % 4] - 1
        tones = [notes[(d + s) % 7] for s in (0, 2, 4, 2)]
        cells = [tones[j % 4] for j in range(num)]
        if i == 0:
            cells[0] += str(den)
        cells[0] = f"[{progression(ctx.key, 4)[i % 4]}]{cells[0]}"
        bars.append(" ".join(cells))
        words.append(" ".join(["la"] * num))
    lines = ["{start_of_notes}"]
    for r in range(0, n, 2):
        lines.append(_bar_line(bars[r:r + 2]))
        if v.get("lyrics"):
            lines.append("w: " + " | ".join(words[r:r + 2]))
    lines.append("{end_of_notes}")
    return "\n".join(_example(lines))


NOTES_BLOCK = Block(
    "notes", "music-4",
    [Field("bars", "choice", "2", [str(i) for i in (1, 2, 3, 4, 6, 8)]),
     Field("example", "switch", True),
     Field("lyrics", "switch", False, visible=lambda v: bool(v.get("example")))],
    _build_notes, "music")


# -- layout

def _build_layout(v: dict, ctx: Context) -> str:
    what = v.get("what", "br")
    if what == "br":
        return "{br}"
    value = v.get(what) or ""
    return f"{{{what}: {value}}}" if value else f"{{{what}}}"


LAYOUT_BLOCK = Block(
    "layout", "wrap-text",
    [Field("what", "choice", "br", ["br", "bars_per_line", "bar_width", "row_spacing", "notation",
                                         "tab_position"], labelled=True),
     Field("bars_per_line", "choice", "4", [str(i) for i in range(1, 9)], visible=lambda v: v.get("what") == "bars_per_line"),
     Field("bar_width", "choice", "fit", ["uniform", "fit"], labelled=True,
           visible=lambda v: v.get("what") == "bar_width"),
     Field("row_spacing", "choice", "wide", ["compact", "normal", "wide", "extra"], labelled=True,
           visible=lambda v: v.get("what") == "row_spacing"),
     Field("notation", "choice", "both", ["staff", "both", "tab"], labelled=True,
           visible=lambda v: v.get("what") == "notation"),
     Field("tab_position", "choice", "5", ["auto", *[str(i) for i in range(1, 13)]], labels={"auto": "wiz.v.auto"},
           visible=lambda v: v.get("what") == "tab_position")],
    _build_layout, lambda v: {"br": "inline", "row_spacing": "header"}.get(v.get("what"), "line"),
    header_keys=lambda v: [v.get("what", "")])


# -- guitar (song settings, in the header)

GUITAR_BLOCK = Block(
    "guitar", "guitar",
    [Field("tuning", "choice", "", ["", *TUNINGS[1:]], labels={"": "wiz.v.tuning.none"}),
     Field("capo", "choice", "", [("", "—"), *[str(i) for i in range(1, 12)]]),
     Field("notation", "choice", "", ["", "staff", "both", "tab"], labelled=True)],
    lambda v, ctx: "\n".join(f"{{{k}: {v[k]}}}" for k in ("capo", "tuning", "notation") if v.get(k)),
    "header",
    prefill=lambda ctx: {k: ctx.header.get(k, "") for k in ("tuning", "capo", "notation")})

# bars from a MusicXML file (SPEC §9g): the app opens its import window (XmlImportDialog) instead of fields; what it
# writes is musicxml_in.insertion or musicxml_in.reference, put at the caret as the notes are
MUSICXML_BLOCK = Block("musicxml", "file-music", [], lambda v, ctx: v.get("snippet", ""), "music")

# a draft (SPEC §2.2c): the app asks for the file, copies it next to the song and writes {draft: $tmp=…} in the header
DRAFT_BLOCK = Block("draft", "square-pen", [Field("draft", "raw")], lambda v, ctx: "", "header")

BLOCKS: list[Block] = [HEADER_BLOCK, SECTION_BLOCK, CHORD_BLOCK, REPEAT_BLOCK, CHANGE_BLOCK, NAV_BLOCK,
                       TEXT_BLOCK, REF_BLOCK, NOTES_BLOCK, MUSICXML_BLOCK, LAYOUT_BLOCK, GUITAR_BLOCK, DRAFT_BLOCK]
BY_ID = {b.id: b for b in BLOCKS}

# the Insert menu: blocks grouped by what they are (i18n "wiz.group.<id>")
GROUPS: list[tuple[str, list[str]]] = [
    ("structure", ["section", "ref", "header", "draft"]),
    ("bars", ["chord", "repeat", "notes", "musicxml", "text"]),
    ("marks", ["change", "nav", "layout", "guitar"]),
]


def unavailable(block: Block, ctx: Context) -> str | None:
    """Why the block cannot be used at the caret whatever its options (an i18n key), or None: the
    Insert menu greys it out with this reason. Finer checks, which depend on the options, are in
    Block.blocked and shown in the dialog."""
    if block.ready and not block.ready(ctx):
        return f"wiz.{block.id}.not_ready"
    if block.place == "inline":
        if not ctx.section:
            return "wiz.need_section"
        if ctx.in_notes and block.id != "chord":
            return "wiz.not_in_notes"
    return None


# ---------------------------------------------------------------- insertion

def _line_bounds(text: str, caret: int) -> tuple[int, int]:
    start = text.rfind("\n", 0, caret) + 1
    end = text.find("\n", caret)
    return start, len(text) if end < 0 else end


def _put_line(text: str, at: int, snippet: str, blank: bool = False) -> tuple[str, int, int]:
    """Put `snippet` on lines of its own at offset `at` (a line start, or the end of the text);
    `blank`: with an empty line before and after (sections)."""
    before, after = text[:at], text[at:]
    lead = "" if not before or before.endswith("\n") else "\n"
    if blank and before.strip() and not (before + lead).endswith("\n\n"):
        lead += "\n"
    trail = "\n" + ("\n" if blank and after.strip() and not after.startswith("\n") else "")
    if not after:
        trail = "\n"
    new = before + lead + snippet + trail + after
    a = len(before) + len(lead)
    return new, a, a + len(snippet)


def _after_line(text: str, caret: int) -> int:
    """Line start for a line block at the caret: this line if the caret is at its start (or it is
    empty), else the next line."""
    start, end = _line_bounds(text, caret)
    if not text[start:caret].strip():
        return start
    return end + 1 if end < len(text) else len(text)


def _after_closing(text: str, caret: int, pattern: str) -> int | None:
    m = re.compile(pattern, re.I).search(text, caret)
    if not m:
        return None
    end = text.find("\n", m.end())
    return len(text) if end < 0 else end + 1


def target(text: str, caret: int) -> int:
    """Where blocks asked for at `caret` go: a caret inside the header moves to its end (the first
    section), since only header directives belong there. The dialog reads its context here too."""
    caret = max(0, min(caret, len(text)))
    end = _header_end(text)
    return end if caret < end < len(text) else caret


def insert(text: str, caret: int, block: Block, values: dict) -> tuple[str, int, int]:
    """Write `block` with `values` into `text` at the caret. Returns (new text, start, end) of what
    was written (for the header: the header lines)."""
    caret = target(text, caret)
    ctx = context(text, caret)
    snippet = block.build(values, ctx)
    where = block.placement(values)
    if where == "header":
        new, end = update_header(text, _header_lines(block, values))
        return new, end, end
    if where == "inline":
        start, end = _line_bounds(text, caret)
        if text[start:end].strip().startswith(("{", "#")) and not re.search(r"[|\[]", text[start:end]):
            # a line holding only directives or a comment: the block goes on a line of its own
            at = start if not text[start:caret].strip() else (end + 1 if end < len(text) else len(text))
            return _put_line(text, at, snippet)
        before, after = text[:caret], text[caret:]
        pad_a = "" if not before or before[-1] in " \n" else " "
        pad_b = "" if not after or after[0] in " \n" else " "
        new = before + pad_a + snippet + pad_b + after
        a = len(before) + len(pad_a)
        return new, a, a + len(snippet)
    if where == "outside":
        at = None
        if ctx.section:
            at = _after_closing(text, caret, r"\{\s*end_of_" + re.escape(ctx.section) + r"\s*\}")
        return _put_line(text, _after_line(text, caret) if at is None else at, snippet, blank=True)
    if where == "music":
        if ctx.in_notes:
            at = _after_closing(text, caret, r"\{\s*end_of_notes\s*\}")
            return _put_line(text, at if at is not None else len(text), snippet)
        if not ctx.section:
            label = tr("section.verse")
            snippet = f"{{start_of_verse: {label}}}\n{snippet}\n{{end_of_verse}}"
            return _put_line(text, _after_line(text, caret), snippet, blank=True)
    return _put_line(text, _after_line(text, caret), snippet)


def preview(block: Block, values: dict, text: str, caret: int) -> str:
    """The source the dialog shows: what will be written (for the header, all of its lines)."""
    caret = target(text, caret)
    ctx = context(text, caret)
    if block.placement(values) == "header":           # the block's own header lines, as they will be
        own = _header_lines(block, values)
        return "\n".join(f"{{{k}: {own[k]}}}" for k in HEADER if own.get(k))
    snippet = block.build(values, ctx)
    if block.placement(values) == "music" and not ctx.section and not ctx.in_notes:
        snippet = f"{{start_of_verse: {tr('section.verse')}}}\n{snippet}\n{{end_of_verse}}"
    return snippet


# ---------------------------------------------------------------- blocks from the editor's completion

MIDI_EXAMPLE = ["channel 1", "program 1"]


def completed(text: str, start: int, end: int, name: str) -> tuple[str, int, int] | None:
    """A {start_of_…} chosen in the editor's completion popup writes the same block as the Insert menu, with its
    default options (example content between the two comments) and in the same place: `text[start:end]` (the "{"
    and the name typed so far) goes away, and a line left empty with it. Returns (new text, selection start, end):
    the label of a section is selected, else the first line of the block's content; None for other directives."""
    kind = name.removeprefix("start_of_")
    if name == "start_of_notes":
        block, extra = NOTES_BLOCK, {}
    elif name.startswith("start_of_") and kind in SECTIONS:
        block, extra = SECTION_BLOCK, {"kind": kind}
    elif name == "start_of_midi":
        block, extra = None, {}
    else:
        return None
    head = text[:start].rstrip(" \t") if text[end:end + 1] in ("", "\n") else text[:start]   # no spaces left behind
    base, caret = head + text[end:], len(head)
    ls, le = _line_bounds(base, caret)
    if not base[ls:le].strip():                                  # the fragment was alone on its line
        base, caret = base[:ls] + base[le + 1:], ls
    if block is None:                                            # MIDI commands: where they are written
        lines = _example(["{start_of_midi}", *MIDI_EXAMPLE, "{end_of_midi}"])
        new, a, b = _put_line(base, _after_line(base, caret), "\n".join(lines))
    else:
        caret = target(base, caret)
        ctx = context(base, caret)
        values = block.normalize({**block.defaults(ctx), **extra}, ctx)
        new, a, b = insert(base, caret, block, values)
    pos = a
    for line in new[a:b].split("\n"):
        stripped = line.strip()
        m = re.match(r"\{\s*start_of_" + re.escape(kind) + r"\s*:\s*([^}]*?)\s*\}", stripped)
        if block is SECTION_BLOCK and m:                         # a section: its label
            at = pos + line.index(m.group(1), line.index(":"))
            return new, at, at + len(m.group(1))
        if stripped and not stripped.startswith(("#", "{")):     # else the first line of content
            at = pos + line.index(stripped)
            return new, at, at + len(stripped)
        pos += len(line) + 1
    return new, b, b
