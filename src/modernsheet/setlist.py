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
    key: str = ""                        # the key of the evening (SPEC §8.2d): semitones from the song's {key}, "+2"; "" as written
    note: str = ""
    brk: bool = False                    # a planned break in the evening ({break} or {break: note}), not a song
    transpose: str = ""                  # the sheet as read, semitones from the song as written ("0", "-1"); "" in the key above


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
            sheet = options.get("transpose", "").replace("−", "-")
            s.entries.append(Entry(song[2:] if song.startswith("./") else song, options.get("key", ""), options.get("note", ""),
                                   transpose=sheet if re.fullmatch(r"[+-]?\d+", sheet) else ""))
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
        line += f" | transpose: {e.transpose}" if e.transpose else ""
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


def _hidden(root: Path, p: Path) -> bool:
    return any(x.startswith(".") for x in p.relative_to(root / FOLDER).parts)


def files(root: Path, folder: str | None = None) -> list[Path]:
    """The setlist files: of one folder ("" the "Setlist" folder itself, "Jazz/2026" one inside it), or of all of them
    (None). Folders and files starting with a dot are not setlists (temporary files, the sync's own)."""
    base = root / FOLDER / (folder or "")
    found = base.glob("*" + EXT) if folder is not None else base.rglob("*" + EXT)
    return sorted(p for p in found if p.is_file() and not _hidden(root, p))


def load_all(root: Path, folder: str | None = None) -> list[Setlist]:
    """The setlists of a library, all of them or those of one folder (see `files`): the dated ones first, the latest
    date on top, then by name."""
    out = []
    for p in files(root, folder):
        try:
            out.append(load(p))
        except (OSError, UnicodeDecodeError):
            continue
    out.sort(key=lambda s: s.name.casefold())
    out.sort(key=lambda s: s.date, reverse=True)
    return out


# ---- folders of setlists (SPEC §8.2d): real folders inside "Setlist", written as "Jazz" or "Jazz/2026"
def folder_of(root: Path, s: Setlist) -> str:
    """The folder of a setlist: "" for the "Setlist" folder itself."""
    rel = s.path.parent.relative_to(root / FOLDER).as_posix() if s.path else "."
    return "" if rel == "." else rel


def folders(root: Path, folder: str = "") -> list[str]:
    """The folders inside one folder of setlists, by name, as paths from the "Setlist" folder."""
    base = root / FOLDER / folder
    if not base.is_dir():
        return []
    found = [p for p in base.iterdir() if p.is_dir() and not p.name.startswith(".")]
    return [p.relative_to(root / FOLDER).as_posix() for p in sorted(found, key=lambda p: p.name.casefold())]


def all_folders(root: Path) -> list[str]:
    """Every folder of setlists, the "Setlist" folder ("") first, each followed by those inside it."""
    out, todo = [], [""]
    while todo:
        f = todo.pop(0)
        out.append(f)
        todo = folders(root, f) + todo
    return out


def count(root: Path, folder: str) -> int:
    """Setlists in a folder and in the folders inside it."""
    return sum(1 for p in (root / FOLDER / folder).rglob("*" + EXT) if p.is_file() and not _hidden(root, p))


def new_folder(root: Path, folder: str, name: str) -> str:
    """Make a folder inside `folder`; another name if that one is taken. Returns its path."""
    from .library import new_folder_path
    path = new_folder_path(root / FOLDER / folder, name)
    path.mkdir(parents=True)
    return path.relative_to(root / FOLDER).as_posix()


def rename_folder(root: Path, folder: str, name: str) -> str:
    """A new name for a folder of setlists (another one if it is taken next to it). Returns its new path."""
    from .library import new_folder_path, safe_filename
    old = root / FOLDER / folder
    if safe_filename(name).lstrip(".") == old.name:
        return folder
    path = new_folder_path(old.parent, name)
    old.rename(path)
    return path.relative_to(root / FOLDER).as_posix()


CONFLICT = re.compile(r"\((?:conflitto|conflict) .+ \d{4}-\d{2}-\d{2} \d{2}-\d{2}\)$")    # sync.conflict_name, both languages


def is_conflict(s: Setlist) -> bool:
    """A conflict copy made by the sync ("Gig (conflitto iPad 2026-12-17 17-18).setlist"): two devices changed it."""
    return s.path is not None and bool(CONFLICT.search(s.path.stem))


def label(root: Path, s: Setlist) -> str:
    """ "Jazz › 2026 › Name": a setlist among all of them."""
    return " › ".join([*filter(None, folder_of(root, s).split("/")), s.name])


def free_path(root: Path, name: str, folder: str = "") -> Path:
    from .library import safe_filename
    base, where = safe_filename(name).lstrip(".") or FOLDER, root / FOLDER / folder
    path, n = where / (base + EXT), 2
    while path.exists():
        path, n = where / f"{base} {n}{EXT}", n + 1
    return path


def create(root: Path, name: str, date: str = "", note: str = "", folder: str = "") -> Setlist:
    s = Setlist(name.strip(), free_path(root, name, folder), date, note)
    save(s)
    return s


def duplicate(root: Path, s: Setlist, name: str) -> Setlist:
    """A copy in the same folder, with no date (it is for another evening)."""
    new = replace(s, name=name.strip(), path=free_path(root, name, folder_of(root, s)), date="",
                  entries=[replace(e) for e in s.entries])
    save(new)
    return new


def rename(root: Path, s: Setlist, name: str) -> None:
    """A new name, for the file too; it stays in its folder."""
    old, s.name = s.path, name.strip()
    s.path = free_path(root, name, folder_of(root, s))
    save(s)
    old.unlink(missing_ok=True)


def move(root: Path, s: Setlist, folder: str) -> None:
    """To another folder of setlists, with the same name (a number after it if that one is taken there)."""
    if folder == folder_of(root, s):
        return
    old, s.path = s.path, free_path(root, s.name, folder)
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


def norm(semis: int) -> int:
    """Semitones as −5…+6: the way between two keys that is shortest (+6 rather than −6)."""
    return (semis + 5) % 12 - 5


def sheet_semis(song_key: str, e: Entry) -> int:
    """How far the sheet is transposed when it is read: the entry's `transpose`, or the key of the evening."""
    return int(e.transpose) if e.transpose else semitones(song_key, e.key)


def instrument(song_key: str, e: Entry) -> int:
    """The semitones between the sheet as read and the key of the evening (−5…+6): the transposition to set on the
    instrument (a keyboard's transpose, a capo…). Key F read in E: +1."""
    return norm(semitones(song_key, e.key) - sheet_semis(song_key, e))


def step_sheet(song_key: str, e: Entry, d: int) -> str:
    """`transpose` after a press of − or + on the sheet; back in the key of the evening it follows that key again ("")."""
    return transpose_for(song_key, e, sheet_semis(song_key, e) + d)


def transpose_for(song_key: str, e: Entry, semis: int) -> str:
    """What an entry keeps for the sheet transposed by `semis` ("0" as written, "" when it is the key of the evening)."""
    semis = (abs(semis) % 12) * (1 if semis > 0 else -1)
    if norm(semis - semitones(song_key, e.key)) == 0:
        return ""
    return f"{semis:+d}" if semis else "0"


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
    """One song of the running order: its key of the evening and, when it differs, its own key; the sheet as read and
    the transposition on the instrument; what else is chosen to be printed (`fields`, PRINT_FIELDS)."""
    title: str
    artist: str = ""
    key: str = ""                        # of the evening ("Bb"); "" unknown
    found: bool = False                  # the key comes from the chords (no {key}): printed with "≈"
    semis: int = 0                       # the key of the evening, in semitones from the song's
    own: str = ""                        # the song's own key, shown under a transposed one
    sheet: str = ""                      # the key the sheet is read in, when it is not the key of the evening
    inst: int = 0                        # the instrument's transposition (sheet read in E, key F: +1)
    tempo: str = ""
    time: str = ""
    note: str = ""                       # the note for the evening
    missing: bool = False                # its file is not there
    brk: bool = False                    # a break: `title` is its word ("Break"), `artist` its note


PRINT_FIELDS = ("artist", "key", "own", "sheet", "instrument", "tempo", "time", "note")   # what a running order may print
PRINT_DEFAULT = ("artist", "key", "own", "instrument")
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
                  missing: str = "file not found", fields=PRINT_DEFAULT, sheet_in: str = "sheet in {tone}",
                  inst_word: str = "instrument {n}"):
    """The running order of a setlist as pages to print (a DisplayList, for pdf.pdf_bytes), in the Clean style with the
    Legible font: name, date and note, then the songs in a table, numbered, the artist small and dark grey under the
    title, on the right the key of the evening (as in the app: in the setlists' teal when transposed, "+2 · from G" under
    it, the instrument's transposition as a badge over it; `from_key`, `missing`, `sheet_in` and `inst_word` are the app's
    words). `fields` (PRINT_FIELDS) says what is printed besides number and title. Up to PER_COLUMN songs in one column, then two columns (2 × PER_COLUMN a page)."""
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
                sub = " · ".join(x for x in (
                    r.artist if "artist" in fields else "", r.note if "note" in fields else "",
                    f"{r.tempo} BPM" if "tempo" in fields and r.tempo else "", r.time if "time" in fields else "") if x)
                text(x0, mid - size * 0.35 + (small * 0.55 if sub else 0), f"{n}", size, grey)
                num_w = width("00", size, reg_f) + 8
                show_key = "key" in fields and r.key
                badge = f"{r.inst:+d}".replace("-", "−") if "instrument" in fields and r.inst else ""
                moved = r.semis != 0
                under = [x for x in (
                    f"{r.semis:+d} · " + from_key.format(own=pretty_chord(r.own)) if "own" in fields and moved and r.own else "",
                    sheet_in.format(tone=pretty_chord(r.sheet)) if "sheet" in fields and r.sheet else "",
                    inst_word.format(n=badge) if badge and not show_key else "") if x]
                key_w = (width("≈C♯m", size, bold) + (width("+6", small, bold) + 8 if badge else 0) + 4) if show_key else 0
                # the small line on the right is drawn whole: measured whole, at most half the column, and the small
                # line on the left (artist, note…) stops before it — they used to overlap
                line = fit(" · ".join(under), small, reg_f, (col_w - num_w) / 2) if under else ""
                line_w = width(line, small, reg_f) if line else 0
                room = col_w - num_w - key_w - 6
                sub_room = col_w - num_w - (line_w + 10 if line else 0)
                t_y = mid - size * 0.35 + (small * 0.55 if sub or r.missing else 0)
                text(x0 + num_w, t_y, fit(r.title, size, bold, room), size, red if r.missing else ink, bold)
                if r.missing:
                    text(x0 + num_w, t_y - small - 3, missing, small, red)
                elif sub:
                    text(x0 + num_w, t_y - small - 3, fit(sub, small, reg_f, sub_room), small, dark)
                k_y = mid - size * 0.35 + (small * 0.55 if under else 0)
                if show_key:
                    key = ("≈" if r.found else "") + pretty_chord(r.key)
                    right = x0 + col_w
                    if badge:                    # a badge at the top right of the key, as on the app's key
                        b_w = width(badge, small, bold) + 6
                        pages[-1].append(("rect", right - b_w, k_y + size * 0.45, b_w, small + 3, (small + 3) / 2, red, None, 0))
                        text(right - b_w + 3, k_y + size * 0.45 + 2.2, badge, small, (1, 1, 1), bold)
                        right -= b_w + 1
                    text(right, k_y, key, size, teal if moved else ink, bold, right=True)
                if line:
                    text(x0 + col_w, k_y - small - 3, line, small, dark, right=True)
                pages[-1].append(("line", x0, yy - step, x0 + col_w, yy - step, rule, 0.5, 0))
    used = {reg_f, bold, "Sym"}
    return DisplayList((w, h), pages, title=s.name, fonts={n: p for n, p in reg.paths().items() if n in used})
