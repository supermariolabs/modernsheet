"""Standard ChordPro → .chs (SPEC §9d). ChordPro has no bars: it says on which syllable a chord falls and nothing about
how long it lasts, so a converted song is marked {view: lyrics} and opens in the lyrics view. Words and chords stay as they
are written; the directives are spelled out ({soc} → {start_of_chorus}), {chorus} becomes {ref: …}, tablatures and grids are
kept as typed. What has no equivalent becomes a comment, with a note when something of the song is lost."""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import keyfind
from .formats import CURRENT, parse
from .library import new_song_path

EXTENSIONS = ("cho", "crd", "chopro", "chordpro", "pro")
SHORT = {"t": "title", "st": "subtitle", "su": "subtitle", "c": "comment", "ci": "comment_italic", "cb": "comment_box",
         "soc": "start_of_chorus", "eoc": "end_of_chorus", "sov": "start_of_verse", "eov": "end_of_verse",
         "sob": "start_of_bridge", "eob": "end_of_bridge", "sot": "start_of_tab", "eot": "end_of_tab",
         "sog": "start_of_grid", "eog": "end_of_grid", "ns": "new_song", "np": "new_page", "npp": "new_physical_page",
         "colb": "column_break", "col": "columns", "g": "grid", "ng": "no_grid"}
KEEP = ("title", "subtitle", "artist", "composer", "key", "time", "tempo", "capo", "columns")
PRINTED = ("comment", "comment_italic", "comment_box", "highlight")
# about the look of the page, or about the song but not shown by us: a comment in the file, nothing lost in the sheet
QUIET = re.compile(r"(new_page|new_physical_page|column_break|grid|no_grid|titles|pagetype|diagrams|transpose|"
                   r"(text|chord|tab|chorus|footer|grid|label|title|toc)(font|size|colou?r)|"
                   r"lyricist|copyright|album|year|duration|sorttitle|arranger|ccli|x_.*)$")
DELEGATED = ("abc", "ly", "svg", "musicxml", "textblock", "strum")         # blocks for other programs
CHORD = re.compile(r"[A-G][#b♯♭]?(?:maj|min|dim|aug|sus|add|alt|omit|no|mi|ma|M|m|\d|#|b|♯|♭|\+|-|°|o|ø|h|Δ|\^|\(|\)|,)*"
                   r"(?:/[A-G][#b♯♭]?)?$")
NO_CHORD = re.compile(r"n\.?\s*c\.?$", re.I)


@dataclass
class Conversion:
    chs: str
    notes: list[str]
    title: str = ""


@dataclass
class _Song:
    meta: dict[str, str] = field(default_factory=dict)
    body: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    labels: set[str] = field(default_factory=set)
    chorus: str = ""                    # label of the last chorus, for {chorus}
    key_seen: bool = False

    def note(self, text: str) -> None:
        if text not in self.notes:
            self.notes.append(text)


def decode(data: bytes) -> str:
    """The text of a ChordPro file: UTF-8, or the Windows encoding many old ones have."""
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError:
        return data.decode("cp1252", "replace")


def directive(line: str) -> tuple[str, str] | None:
    """(name spelled out, value) of a line that is a directive: {name}, {name: value} or {name value}."""
    m = re.fullmatch(r"\{\s*([A-Za-z_]+)(-[\w!]+)?\s*(?::\s*|\s+|(?=\}))(.*?)\s*\}", line.strip())
    if not m:
        return None
    name = m.group(1).lower()
    return ("x_" + name if m.group(2) else SHORT.get(name, name)), m.group(3)     # {title-guitar}: not for everybody


INLINE = re.compile(r"\[[A-G][^\]\s]{0,12}\]\s*[^\s\[]")         # a chord inside the words: [Am]word


def looks_like(text: str) -> bool:
    """Whether a text file is ChordPro (an external file's kind, SPEC §2.2c): a section of ChordPro's ({soc},
    {start_of_verse}, {chorus}…), or chords written inside the words ([Am]word) on two lines at least. A {title: …}
    alone is not enough: other texts have it too."""
    inline = 0
    for line in text.splitlines():
        d = directive(line)
        if d and (d[0].startswith(("start_of_", "end_of_")) or d[0] == "chorus"):
            return True
        inline += bool(INLINE.search(line))
        if inline >= 2:
            return True
    return False


def value_of(text: str) -> str:
    """A value safe inside a .chs directive."""
    return text.replace("\\", "\\\\").replace("{", "\\{").replace("}", "\\}")


def chord(raw: str, song: _Song) -> str:
    """A bracket of a ChordPro line, as a .chs one."""
    raw = raw.strip()
    optional = len(raw) > 2 and raw[0] == "(" and raw[-1] == ")"
    name = (raw[1:-1] if optional else raw).replace("♯", "#").replace("♭", "b")
    if NO_CHORD.match(name):
        return "[N.C.]"
    if CHORD.match(name):
        return f"[({name})]" if optional else f"[{name}]"
    if not raw.startswith("*"):
        song.note(f"[{raw}] is not a chord this program knows: kept as an annotation")
    text = raw.lstrip("*").replace("\\", "\\\\").replace('"', "'").strip()
    return f'["{text}"]' if text else ""                 # an annotation alone (SPEC §2.4b), over no chord


def music(line: str, song: _Song) -> str:
    """A line of words and chords: the brackets are chords, the rest is text (escaped)."""
    out = []
    for part in re.split(r"(\[[^\]]*\])", line.strip()):
        if part.startswith("[") and part.endswith("]"):
            out.append(chord(part[1:-1], song))
        else:
            out.append(re.sub(r"([\\|{}\[\]])", r"\\\1", part))
    return "".join(out)


def _label(value: str) -> str:
    """The label of a section: the value, or its label="…" attribute."""
    m = re.search(r'label\s*=\s*(?:"([^"]*)"|\'([^\']*)\')', value)
    return (m.group(1) or m.group(2) or "") if m else ("" if re.search(r'\w+\s*=\s*["\']', value) else value)


def convert(text: str) -> list[Conversion]:
    """The songs of a ChordPro text (several if it has {new_song}), each as a .chs."""
    songs, song = [], _Song()
    raw_until = ""                       # inside a tab or grid (kept) or a block for another program (commented)
    comment_block = False
    opened = ""                          # the section being read
    for line in text.lstrip("﻿").splitlines():
        d = directive(line)
        if raw_until:
            if d and d[0] == raw_until:
                if not comment_block:
                    song.body.append("{" + raw_until + "}")
                raw_until = ""
            else:
                song.body.append(("# " if comment_block else "") + line.rstrip())
            continue
        if d is None:
            stripped = line.strip()
            song.body.append(stripped if not stripped or stripped.startswith("#") else music(line, song))
            continue
        name, value = d
        if name == "meta":
            name, _, value = value.partition(" ")
            name, value = name.lower(), value.strip()
        if name == "new_song":
            songs.append(song)
            song, opened = _Song(), ""
        elif name in KEEP:
            _meta(song, name, value)
        elif name in PRINTED:
            if value:
                song.body.append(f"{{text: {value_of(value)}}}")
        elif name.startswith("start_of_"):
            kind, label = name.removeprefix("start_of_"), _label(value)
            if kind in DELEGATED:
                raw_until, comment_block = "end_of_" + kind, True
                song.note(f"block '{kind}' is for another program: kept as a comment")
                continue
            if kind == "chorus":
                base, n = label or "Chorus", 2
                label = base
                while label.lower() in song.labels:          # {ref} finds the first section with a name
                    label, n = f"{base} {n}", n + 1
                song.chorus = label
            if label:
                song.labels.add(label.lower())
            song.body.append(f"{{{name}: {value_of(label)}}}" if label else f"{{{name}}}")
            if kind in ("tab", "grid"):
                raw_until, comment_block = "end_of_" + kind, False
            else:
                opened = kind
        elif name.startswith("end_of_"):
            if opened:
                song.body.append(f"{{end_of_{opened}}}")
            opened = ""
        elif name == "chorus":
            if song.chorus:
                shown = _label(value)
                song.body.append(f"{{ref: {value_of(song.chorus)}" + (f" = {value_of(shown)}" if shown else "") + "}")
            else:
                song.body.append("{text: Chorus}")
                song.note("{chorus} before any chorus: written as text")
        else:
            song.body.append(f"# {name}: {value}" if value else f"# {name}")
            if name in ("define", "chord", "image"):
                song.note(f"{{{name}}} is not supported: kept as a comment")
            elif not QUIET.match(name):
                song.note(f"unknown directive {{{name}}}: kept as a comment")
    songs.append(song)
    return [_write(s) for s in songs if s.meta or any(x.strip() for x in s.body)]


def _meta(song: _Song, name: str, value: str) -> None:
    if not value:
        return
    good = {"time": r"\d+\s*/\s*\d+", "tempo": r"\d+", "capo": r"\d+", "key": r"[A-G][#b]?m?", "columns": r"[12]"}.get(name)
    if good and not re.fullmatch(good, value):
        m = re.match(good, value)
        if not m or name == "key":
            song.body.append(f"# {name}: {value}")
            song.note(f"{name} '{value}' not understood: kept as a comment")
            return
        value = m.group(0)
    if name in song.meta:
        if name in ("key", "time"):
            song.body.append(f"{{{name}: {value}}}")          # a change during the song
        elif value not in song.meta[name]:
            song.meta[name] += ", " + value                   # several artists, several subtitles
    else:
        song.meta[name] = value


def _write(song: _Song) -> Conversion:
    head = [f"{{format: v{CURRENT}}}", "{view: lyrics}"]
    head += [f"{{{k}: {value_of(song.meta[k])}}}" for k in KEEP if k in song.meta]
    head.append("{tags: chordpro" + (", import_warn" if song.notes else "") + "}")
    head += [f"# conversion note: {n}" for n in song.notes]
    body = "\n".join(song.body).strip("\n")
    chs = "\n".join(head) + "\n\n" + re.sub(r"\n{3,}", "\n\n", body) + "\n"
    return Conversion(keyfind.add_key(chs), song.notes, song.meta.get("title", ""))     # no {key}: the one found


def import_text(dest: Path, text: str, name: str = "") -> tuple[list[Path], int]:
    """Save the songs of a ChordPro text in `dest`, never overwriting; `name` (the file's) is the title of a song without
    one. Returns the files and how many are to check."""
    out, to_check = [], 0
    for c in convert(text):
        chs = c.chs
        if not c.title and name:
            chs = chs.replace("{view: lyrics}\n", "{view: lyrics}\n{title: " + value_of(name) + "}\n", 1)
        if parse(chs).warnings and "import_warn" not in chs:
            chs = chs.replace("{tags: chordpro}", "{tags: chordpro, import_warn}", 1)
        to_check += "import_warn" in chs
        path = new_song_path(dest, c.title or name or "ChordPro")
        path.write_text(chs, encoding="utf-8")
        out.append(path)
    return out, to_check
