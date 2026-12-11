"""Setlists (SPEC §8.2d): the songs of a concert, in order, each in the key of that concert. A setlist is a small text file,
`Setlist/<name>.setlist` in the library, so it is synced and backed up like the songs:

    {setlist: Wedding}
    {date: 2026-12-13}
    {note: dinner at 8}
    Jazz/Blue Bossa.chs | key: Bb | note: the voice starts alone

Paths are relative to the library. `key` is the key to play in, or "+2" / "-3" for a song without a key: the song itself is
never touched, and may be in several setlists in different keys. Standard library only, no Flet."""
from __future__ import annotations

import os
import re
import unicodedata
from dataclasses import dataclass, field, replace
from datetime import date
from pathlib import Path

from .theory import parse_key, semitones_between, transpose_key

EXT = ".setlist"
FOLDER = "Setlist"                       # in every language: it is the same library on every device


@dataclass
class Entry:
    song: str                            # path in the library, with "/"
    key: str = ""                        # "" as written, "Bb", "+2"
    note: str = ""


@dataclass
class Setlist:
    name: str
    path: Path | None = None
    date: str = ""                       # "2026-12-13"; shown and typed as 13/12/2026
    note: str = ""                       # free text
    entries: list[Entry] = field(default_factory=list)
    extra: list[str] = field(default_factory=list)       # lines of a newer version, kept as they are


def _one_line(text: str) -> str:
    return re.sub(r"\s+", " ", text.replace("|", "/")).strip()


def read_date(text: str) -> str:
    """A date as typed (13/12/2026, also 13.12.2026 or 13-12-2026) or as in the file → "2026-12-13"; "" if it is not one."""
    text = text.strip()
    m = re.fullmatch(r"(\d{1,2})[/.-](\d{1,2})[/.-](\d{4})", text)
    y, mo, d = (m.group(3), m.group(2), m.group(1)) if m else (text.split("-") + ["", "", ""])[:3]
    try:
        return date(int(y), int(mo), int(d)).isoformat()
    except ValueError:
        return ""


def show_date(iso: str) -> str:
    """ "2026-12-13" → "13/12/2026" """
    return "/".join(reversed(iso.split("-"))) if iso else ""


def parse(text: str, path: Path | None = None) -> Setlist:
    s = Setlist(path.stem if path else "", path)
    for line in text.lstrip("﻿").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        m = re.fullmatch(r"\{\s*(\w+)\s*:\s*(.*?)\s*\}", line)
        if m and m.group(1) == "setlist":
            s.name = m.group(2) or s.name
        elif m and m.group(1) == "date" and read_date(m.group(2)):
            s.date = read_date(m.group(2))
        elif m and m.group(1) in ("note", "date"):           # 0.65.0 took any text as a date: that is a note
            s.note = " · ".join(x for x in (s.note, m.group(2)) if x)
        elif m:
            s.extra.append(line)
        else:
            song, *rest = re.split(r"\s+\|\s+", line)
            options = dict(re.split(r"\s*:\s*", x, maxsplit=1) for x in rest if ":" in x)
            s.entries.append(Entry(song[2:] if song.startswith("./") else song, options.get("key", ""), options.get("note", "")))
    return s


def to_text(s: Setlist) -> str:
    out = [f"{{setlist: {_one_line(s.name).replace('}', ')')}}}"]
    if s.date:
        out.append(f"{{date: {s.date}}}")
    if s.note.strip():
        out.append(f"{{note: {_one_line(s.note).replace('}', ')')}}}")
    out += s.extra
    for e in s.entries:
        line = "./" + e.song if e.song[:1] in "#{" else e.song
        line += f" | key: {e.key}" if e.key else ""
        line += f" | note: {_one_line(e.note)}" if e.note.strip() else ""
        out.append(line)
    return "\n".join(out) + "\n"


def save(s: Setlist) -> None:
    """Write the file in one go: a sync or a crash never finds half a setlist."""
    s.path.parent.mkdir(parents=True, exist_ok=True)
    tmp = s.path.with_name(f".{s.path.name}.tmp")
    tmp.write_text(to_text(s), encoding="utf-8")
    os.replace(tmp, s.path)


def load(path: Path) -> Setlist:
    return parse(path.read_text(encoding="utf-8"), path)


def load_all(root: Path) -> list[Setlist]:
    """The setlists of a library: the dated ones first, the latest date on top, then by name."""
    out = []
    for p in sorted((root / FOLDER).glob("*" + EXT)):
        if p.name.startswith("."):
            continue
        try:
            out.append(load(p))
        except (OSError, UnicodeDecodeError):
            continue
    out.sort(key=lambda s: s.name.casefold())
    out.sort(key=lambda s: s.date, reverse=True)
    return out


def free_path(root: Path, name: str) -> Path:
    from .library import safe_filename
    base = safe_filename(name).lstrip(".") or FOLDER
    path, n = root / FOLDER / (base + EXT), 2
    while path.exists():
        path, n = root / FOLDER / f"{base} {n}{EXT}", n + 1
    return path


def create(root: Path, name: str, date: str = "", note: str = "") -> Setlist:
    s = Setlist(name.strip(), free_path(root, name), date, note)
    save(s)
    return s


def duplicate(root: Path, s: Setlist, name: str) -> Setlist:
    new = replace(s, name=name.strip(), path=free_path(root, name), date="", entries=[replace(e) for e in s.entries])
    save(new)
    return new


def rename(root: Path, s: Setlist, name: str) -> None:
    """A new name, for the file too."""
    old, s.name = s.path, name.strip()
    s.path = free_path(root, name)
    save(s)
    old.unlink(missing_ok=True)


# ---- the songs
def song_path(root: Path, e: Entry) -> Path | None:
    """The entry's song file, or None if it is not there. Names with accents may be written in two Unicode forms by two
    systems: both are tried."""
    for form in (None, "NFC", "NFD"):
        p = root / (unicodedata.normalize(form, e.song) if form else e.song)
        if p.is_file():
            return p
    return None


def _same(a: str, b: str) -> bool:
    return unicodedata.normalize("NFC", a) == unicodedata.normalize("NFC", b)


def using(root: Path, rels: list[str]) -> list[str]:
    """Names of the setlists that have any of these songs (paths in the library)."""
    return [s.name for s in load_all(root) if any(_same(e.song, r) for e in s.entries for r in rels)]


def retarget(root: Path, old: str, new: str) -> list[str]:
    """A song or a folder moved from `old` to `new` (paths in the library): the setlists follow it. Returns their names."""
    old_nfc, changed = unicodedata.normalize("NFC", old), []
    for s in load_all(root):
        hit = False
        for e in s.entries:
            song = unicodedata.normalize("NFC", e.song)
            if song == old_nfc or song.startswith(old_nfc + "/"):
                e.song, hit = new + song[len(old_nfc):], True
        if hit:
            save(s)
            changed.append(s.name)
    return changed


# ---- keys
def semitones(song_key: str, key: str) -> int:
    """How far the song is transposed to be played in `key` (-5…+6, or as written: "+2")."""
    if re.fullmatch(r"[+-]\d+", key):
        return int(key)
    try:
        return semitones_between(song_key, key) if key else 0
    except ValueError:
        return 0


def played_key(song_key: str, key: str) -> str:
    """The key to show: the one of the setlist, or the song's; "+2" if the song has none."""
    try:
        parse_key(song_key)
    except ValueError:
        return key
    return transpose_key(song_key, int(key)) if re.fullmatch(r"[+-]\d+", key) else key or song_key


def effective_key(song_key: str, key: str, found: str = "") -> str:
    """The key the song is played in with the setlist's transposition: played_key; for a song without a {key}, the key
    `found` from its chords moved by the setlist's semitones ("" if neither is known)."""
    try:
        parse_key(song_key)
        return played_key(song_key, key)
    except ValueError:
        pass
    if not found:
        return ""
    try:
        return transpose_key(found, semitones("", key))
    except ValueError:
        return ""


def step(song_key: str, key: str, d: int) -> str:
    """The key after a press of − or +: "" when it is the song's own again."""
    semis = semitones(song_key, key) + d
    semis = (semis + 5) % 12 - 5                              # an octave away is the same key
    if not semis:
        return ""
    try:
        return transpose_key(song_key, semis)
    except ValueError:
        return f"{semis:+d}"
