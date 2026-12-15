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
    song: str                            # path in the library, with "/" ("" for a break)
    key: str = ""                        # "" as written, "Bb", "+2"
    note: str = ""
    brk: bool = False                    # a planned break in the evening ({break} or {break: note}), not a song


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
        m = re.fullmatch(r"\{\s*(\w+)\s*(?::\s*(.*?))?\s*\}", line)
        if m and m.group(1) == "break":                      # in its place among the songs (0.103)
            s.entries.append(Entry("", note=m.group(2) or "", brk=True))
            continue
        if m and m.group(2) is None:
            s.extra.append(line)
            continue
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
        if e.brk:
            out.append(f"{{break: {_one_line(e.note).replace('}', ')')}}}" if e.note.strip() else "{break}")
            continue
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
    systems: both are tried. A break has none."""
    if e.brk:
        return None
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
    """How far the song is transposed to be played in `key` (-5…+6, or as written: "+2", "-7")."""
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


def key_for(semis: int) -> str:
    """What an entry keeps for a transposition (SPEC §8.2d, from 0.106): the semitones with their sign ("-2", "+7"),
    so that a {key} changed in the song later does not move it; "" as written (an octave away is the same)."""
    semis = (abs(semis) % 12) * (1 if semis > 0 else -1)
    return f"{semis:+d}" if semis else ""


def step(song_key: str, key: str, d: int) -> str:
    """The key after a press of − or +, going on the same way as the song's own transposition (−5, −6, −7…)."""
    return key_for(semitones(song_key, key) + d)


def as_semitones(s: Setlist, song_key) -> list[tuple[Entry, str]]:
    """Entries kept as a key reached ("Bb", before 0.106) rewritten as the semitones they are now from their song's
    {key} (`song_key(entry)`: "" if unknown, then the entry stays). Returns (entry, the key it had) of the changed."""
    changed = []
    for e in s.entries:
        if e.brk or not e.key or re.fullmatch(r"[+-]\d+", e.key):
            continue
        own = song_key(e)
        try:
            parse_key(own)
            parse_key(e.key)
        except ValueError:
            continue
        old, e.key = e.key, key_for(semitones(own, e.key))
        changed.append((e, old))
    return changed


# ---- sharing (SPEC §8.2d): the setlist with its songs for another Modern Sheet user, and its running order as a PDF
def share_zip(root: Path, s: Setlist) -> bytes:
    """The setlist and its songs as a .zip laid out as a library, so that importing it is unpacking it into one:

        Setlist/<name>.setlist           its entries point to the songs below (key and note kept)
        <name>/<song>.chs                every song found, side by side (two with the same file name: "<song> 2.chs")
        <name>/<file>                    the files they cite (MusicXML, a draft's file), their references rewritten

    A song that is not there keeps its entry as it was (it is "not found" for the other user too)."""
    import io
    import zipfile
    from .library import cited_files, rewrite_musicxml_refs, safe_filename
    folder = safe_filename(s.name) or "Setlist"
    files: dict[str, bytes] = {}                 # path in the archive → content
    done: dict[Path, str] = {}                   # a song already added (the same song twice in a setlist)

    def place(name: str, data: bytes) -> str:
        """`name` in the folder, or "name 2"… if another file has it; the same content reuses it."""
        stem, ext, n = Path(name).stem, Path(name).suffix, 2
        target = name
        while f"{folder}/{target}" in files and files[f"{folder}/{target}"] != data:
            target, n = f"{stem} {n}{ext}", n + 1
        files[f"{folder}/{target}"] = data
        return target

    entries = []
    for e in s.entries:
        src = song_path(root, e)
        if src is None:
            entries.append(e)
            continue
        if src not in done:
            text = src.read_text(encoding="utf-8")
            mapping = {}
            for ref in cited_files(text):
                f = Path(os.path.normpath(src.parent / ref))
                if f.is_file():
                    mapping[ref] = place(f.name, f.read_bytes())
            new = rewrite_musicxml_refs(text, mapping).encode("utf-8")
            stem, n, name = src.stem, 2, src.name
            while f"{folder}/{name}" in files:     # another song with the same file name: never one for the other
                name, n = f"{stem} {n}{src.suffix}", n + 1
            files[f"{folder}/{name}"] = new
            done[src] = f"{folder}/{name}"
        entries.append(replace(e, song=done[src]))
    shared = replace(s, entries=entries, path=None)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{FOLDER}/{folder}{EXT}", to_text(shared).encode("utf-8"))
        for name, data in files.items():
            z.writestr(name, data)
    return buf.getvalue()


@dataclass
class PrintRow:
    """One song of the running order: its key as played and, when transposed, the semitones and its own key."""
    title: str
    artist: str = ""
    key: str = ""                        # as played ("Bb"); "" unknown
    found: bool = False                  # the key comes from the chords (no {key}): printed with "≈"
    semis: int = 0                       # the setlist's transposition
    own: str = ""                        # the song's own key, shown under a transposed one
    missing: bool = False                # its file is not there
    brk: bool = False                    # a break: `title` is its word ("Break"), `artist` its note


PER_COLUMN = 15                          # songs in one column; more than that: two columns, 30 songs a page


def column_split(rows: list[PrintRow], across: int) -> list[list[int]]:
    """The rows (their indexes) of each column of the running order, PER_COLUMN at most, `across` columns a page. After
    a break the next set starts at the top of the next column, if there is room: each break does it only when the pages
    stay as many (SPEC §8.2d)."""
    def split(after: set[int]) -> list[list[int]]:
        cols: list[list[int]] = [[]]
        for i, r in enumerate(rows):
            if len(cols[-1]) == PER_COLUMN:
                cols.append([])
            cols[-1].append(i)
            if i in after and i < len(rows) - 1 and len(cols[-1]) < PER_COLUMN:
                cols.append([])
        return cols

    def pages(cols) -> int:
        return -(-len(cols) // across)
    after: set[int] = set()
    if across > 1:
        for i, r in enumerate(rows):
            if r.brk and pages(split(after | {i})) <= pages(split(after)):
                after.add(i)
    return split(after)


def running_order(s: Setlist, rows: list[PrintRow], paper: str = "A4", from_key: str = "from {own}",
                  missing: str = "file not found"):
    """The running order of a setlist as pages to print (a DisplayList, for pdf.pdf_bytes), in the Clean style with the
    Legible font: name, date and note, then the songs in a table, numbered, the artist small and dark grey under the
    title, on the right the key as played (as in the app: in the setlists' teal when transposed, "+2 · from G" under
    it; `from_key` and `missing` are the app's words). Up to PER_COLUMN songs in one column, then two columns (2 × PER_COLUMN a page)."""
    from .display import DisplayList
    from .fonts import registry
    from .layout import PAGE_SIZES
    from .theory import pretty_chord
    w, h = PAGE_SIZES.get(paper.lower(), PAGE_SIZES["a4"])
    reg = registry("clean", "legible")
    reg.load(["Sym"])
    reg_f, bold = "Legible", "LegibleB"
    ink, dark, grey, rule = (0.08, 0.08, 0.1), (0.3, 0.3, 0.34), (0.55, 0.55, 0.6), (0.82, 0.82, 0.85)
    teal, red = (2 / 255, 128 / 255, 144 / 255), (244 / 255, 91 / 255, 105 / 255)
    margin, gutter = 48.0, 28.0
    pages: list[list[tuple]] = []

    def runs(t: str, font: str):
        """(text, font, scale): ♭ and ♯ from the symbols' font, which the Legible font lacks."""
        out = []
        for ch in t:
            f, sc = ("Sym", 1.15) if ch in "♭♯" else (font, 1.0)
            if out and out[-1][1] == f:
                out[-1][0] += ch
            else:
                out.append([ch, f, sc])
        return out

    def width(t, size, font):
        return sum(reg.stringWidth(r, f, size * sc) for r, f, sc in runs(t, font))

    def text(x, y, t, size, color=ink, font=reg_f, right=False):
        if right:
            x -= width(t, size, font)
        for r, f, sc in runs(t, font):
            pages[-1].append(("text", x, y, r, f, size * sc, color, 0.0))
            x += reg.stringWidth(r, f, size * sc)

    def fit(t, size, font, room):
        """`t` cut with "…" to fit in `room` points."""
        if width(t, size, font) <= room:
            return t
        while t and width(t + "…", size, font) > room:
            t = t[:-1]
        return t.rstrip() + "…"

    numbers, n = [], 0                           # the songs are numbered, the breaks are not
    for r in rows:
        n += not r.brk
        numbers.append(n)
    two = len(rows) > PER_COLUMN
    across = 2 if two else 1
    columns = column_split(rows, across)
    col_w = (w - 2 * margin - (gutter if two else 0)) / across
    for start in range(0, max(len(columns), 1), across):
        pages.append([])
        y = h - margin
        if start == 0:
            text(margin, y - 24, fit(s.name, 26, bold, w - 2 * margin), 26, font=bold)
            y -= 34
            sub = " · ".join(x for x in (show_date(s.date), s.note) if x)
            if sub:
                text(margin, y - 12, fit(sub, 12, reg_f, w - 2 * margin), 12, dark)
                y -= 20
            y -= 10
        top = y
        step = (top - margin) / PER_COLUMN
        step = min(step, 46.0)
        for col in range(across):
            x0 = margin + col * (col_w + gutter)
            chunk = columns[start + col] if start + col < len(columns) else []
            if not chunk:
                break
            pages[-1].append(("line", x0, top, x0 + col_w, top, rule, 0.8, 0))
            for k, i in enumerate(chunk):
                r, n = rows[i], numbers[i]
                yy = top - k * step
                size, small = (14, 9.5) if two else (16, 10.5)
                mid = yy - step / 2
                if r.brk:                                    # a band across the column, the word and its note
                    pages[-1].append(("rect", x0, yy - step + 3, col_w, step - 6, 4, (0.93, 0.93, 0.94), None, 0))
                    label = r.title + (f" · {r.artist}" if r.artist else "")
                    text(x0 + 10, mid - size * 0.35, fit(label, size, bold, col_w - 20), size, dark, bold)
                    pages[-1].append(("line", x0, yy - step, x0 + col_w, yy - step, rule, 0.5, 0))
                    continue
                text(x0, mid - size * 0.35 + (small * 0.55 if r.artist else 0), f"{n}", size, grey)
                num_w = width("00", size, reg_f) + 8
                key_w = width("≈C♯m", size, bold) + 4
                room = col_w - num_w - key_w - 6
                t_y = mid - size * 0.35 + (small * 0.55 if r.artist or r.missing else 0)
                text(x0 + num_w, t_y, fit(r.title, size, bold, room), size, red if r.missing else ink, bold)
                if r.missing:
                    text(x0 + num_w, t_y - small - 3, missing, small, red)
                elif r.artist:
                    text(x0 + num_w, t_y - small - 3, fit(r.artist, small, reg_f, room), small, dark)
                if r.key:
                    key = ("≈" if r.found else "") + pretty_chord(r.key)
                    moved = r.semis != 0
                    k_y = mid - size * 0.35 + (small * 0.55 if moved and r.own else 0)
                    text(x0 + col_w, k_y, key, size, teal if moved else ink, bold, right=True)
                    if moved and r.own:
                        text(x0 + col_w, k_y - small - 3, f"{r.semis:+d} · " + from_key.format(own=pretty_chord(r.own)), small, dark,
                             right=True)
                pages[-1].append(("line", x0, yy - step, x0 + col_w, yy - step, rule, 0.5, 0))
    used = {reg_f, bold, "Sym"}
    return DisplayList((w, h), pages, title=s.name, fonts={n: p for n, p in reg.paths().items() if n in used})
