"""MusicXML import (SPEC §9g): a lead sheet (.musicxml, .xml, .mxl) → a new .chs in the current format. Standard library
only.

The chords come from the part that has chord symbols (the most of them: `chord_part`); the notes, if wanted, from one part
chosen by the user (`PartInfo.melody`: parts with real notes, not only rhythm slashes), or none. A bar where the chosen
part has notes becomes part of a {start_of_notes} block (notes.to_notes_text, with the chords over the notes); the other
bars are rows of chords, with the lyrics of the chord part (if any) and durations where the chords do not split the bar
evenly. Sections from the rehearsal marks; repeats, endings, double bars, Segno / Coda / To Coda / Fine / D.C. / D.S.,
key and time changes, tempo, title, subtitle, composer and artist from the file; other words as annotations."""
from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
import zipfile
from dataclasses import dataclass, field, replace
from pathlib import Path

from .formats import CURRENT
from .keyfind import key_name
from .musicxml import _read_part, _text, score_parts
from .notes import to_notes_text

EXTENSIONS = ("musicxml", "xml", "mxl")
SECTION_KINDS = {"intro": "intro", "verse": "verse", "strofa": "verse", "chorus": "chorus", "ritornello": "chorus",
                 "refrain": "chorus", "bridge": "bridge", "inciso": "bridge", "solo": "solo", "outro": "outro",
                 "coda": "outro", "finale": "outro", "interlude": "instrumental", "interludio": "instrumental"}
WORD_MARKS = [(re.compile(r"^\s*(to\s+coda|al\s+coda)\b", re.I), "to_coda"),
              (re.compile(r"^\s*fine\s*$", re.I), "fine"),
              (re.compile(r"^\s*d\.?\s*c\.?\b", re.I), "dc"),
              (re.compile(r"^\s*d\.?\s*s\.?\b", re.I), "ds")]


@dataclass
class PartInfo:
    index: int                  # from 1, as `| part=N`
    id: str
    name: str
    chords: int                 # chord symbols
    notes: int                  # notes with a pitch that are not rhythm slashes
    lyrics: bool = False

    @property
    def melody(self) -> bool:
        return self.notes > 0


def read_root(data: bytes, name: str = ""):
    """The <score-partwise> of a file's bytes: plain MusicXML or compressed (.mxl, a zip)."""
    if name.lower().endswith(".mxl") or data[:2] == b"PK":
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            container = ET.fromstring(z.read("META-INF/container.xml"))
            root = ET.fromstring(z.read(container.find(".//rootfile").get("full-path")))
    else:
        root = ET.fromstring(data)
    if root.tag != "score-partwise":
        raise ValueError("only partwise MusicXML is supported")
    if not root.findall("part"):
        raise ValueError("no part in the file")
    return root


def _real(note) -> bool:
    """A note with a pitch that is not a rhythm slash (voice 1, no grace note)."""
    if note.find("rest") is not None or note.find("grace") is not None or note.find("pitch") is None:
        return False
    if _text(note, "voice", "1") != "1":
        return False
    head = _text(note, "notehead", "")
    return head not in ("slash", "none")


def parts(root) -> list[PartInfo]:
    """What each part has: chord symbols, real notes, lyrics."""
    out = []
    for i, ((pid, name), part) in enumerate(zip(score_parts(root), root.findall("part")), 1):
        chords = len([h for h in part.iter("harmony") if h.find("root/root-step") is not None])
        notes = [n for n in part.iter("note") if _real(n)]
        out.append(PartInfo(i, pid or "", name or f"{i}", chords, len(notes),
                            any(n.find("lyric/text") is not None for n in notes)))
    return out


def chord_part(infos: list[PartInfo]) -> PartInfo | None:
    """The part with the chord symbols: the one with the most (the first on a tie); None if no part has any."""
    best = max(infos, key=lambda p: (p.chords, -p.index), default=None)
    return best if best and best.chords else None


def default_notes(infos: list[PartInfo], chords: PartInfo | None) -> PartInfo | None:
    """The notes proposed: the chord part's own melody (a lead sheet), else the first part with notes."""
    if chords and chords.melody:
        return chords
    return next((p for p in infos if p.melody), None)


# ---- what the parser cannot read from <measure>: directions, slashes, the key's mode
@dataclass
class Extra:
    rehearsal: str = ""
    words: list[tuple[float, str]] = field(default_factory=list)     # (quarters from the bar's start, text)
    segno: bool = False
    coda: bool = False
    ends: list[tuple[str, str]] = field(default_factory=list)    # (to_coda | fine | dc | ds, text)
    tempo: str = ""
    minor: bool | None = None
    real: bool = False          # the measure has real notes (not slashes)


def _extras(part) -> list[Extra]:
    out = []
    minor = None
    divisions = 1
    for m in part.findall("measure"):
        ex = Extra()
        divisions = int(_text(m, "attributes/divisions", divisions))
        at = 0.0
        for el in m:                                   # where each direction falls: the time of voice 1 so far
            if el.tag == "note" and el.find("chord") is None and el.find("grace") is None:
                if _text(el, "voice", "1") == "1":
                    at += int(_text(el, "duration", "0")) / divisions
            elif el.tag == "backup":
                at -= int(_text(el, "duration", "0")) / divisions
            elif el.tag == "forward":
                at += int(_text(el, "duration", "0")) / divisions
            elif el.tag == "direction":
                el.set("_at", str(at + int(_text(el, "offset", "0")) / divisions))
        mode = _text(m, "attributes/key/mode")
        if mode:
            minor = mode.lower() == "minor"
            ex.minor = minor
        # notes, or placeholders (rests not printed, `_`): the bar belongs to a notes block
        ex.real = any(_real(n) or (n.find("rest") is not None and n.get("print-object") == "no"
                                   and _text(n, "voice", "1") == "1") for n in m.findall("note"))
        for d in m.findall("direction"):
            for dt in d.findall("direction-type"):
                for el in dt:
                    if el.tag == "rehearsal" and (el.text or "").strip():
                        ex.rehearsal = el.text.strip()
                    elif el.tag == "segno":
                        ex.segno = True
                    elif el.tag == "coda":
                        ex.coda = True
                    elif el.tag == "words" and (el.text or "").strip():
                        text = " ".join(el.text.split())
                        kind = next((k for rx, k in WORD_MARKS if rx.match(text)), None)
                        if kind:
                            ex.ends.append((kind, text))
                        else:
                            ex.words.append((float(d.get("_at", "0")), text))
                    elif el.tag == "metronome" and _text(el, "beat-unit") == "quarter" and _text(el, "per-minute"):
                        ex.tempo = _text(el, "per-minute")
            snd = d.find("sound")
            if snd is not None and snd.get("tempo") and not ex.tempo:
                ex.tempo = snd.get("tempo")
        for snd in m.findall("sound"):
            if snd.get("tempo") and not ex.tempo:
                ex.tempo = snd.get("tempo")
        out.append(ex)
    return out


def _key(fifths: int, minor: bool) -> str:
    major = (fifths * 7) % 12
    return key_name((major + 9) % 12 if minor else major, minor, fifths < 0 if fifths else None)


def _escape(text: str) -> str:
    return re.sub(r"([{}\[\]|\\])", r"\\\1", text)


def _annotation(text: str) -> str:
    return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'


def _num(x: float) -> str:
    return str(int(round(x))) if abs(x - round(x)) < 1e-6 else f"{x:g}"


def _chord_bar(ms: dict, ex: Extra, lyric_notes: list) -> str:
    """A bar of chords as .chs: the chords at their beats (durations only when they do not split the bar evenly, in
    the time signature's unit), the lyrics after the chord they fall on, the words as annotations of the first chord."""
    beats = ms["beats"] * 4 / ms["beat_type"]
    unit = 4 / ms["beat_type"]                          # quarters per counted beat (:n counts in these)
    harm = [(round(s * 2) / 2, c) for s, c in ms["harmonies"] if s < beats - 1e-6]
    merged: list[list] = []
    for s, c in harm:
        if merged and abs(merged[-1][0] - s) < 1e-6:
            merged[-1][1] = c                           # two symbols on the same beat: the last one
        else:
            merged.append([s, c])
    syll = [(n.start, n.lyric) for n in lyric_notes if n.lyric and not n.chord and n.step is not None]
    if merged and merged[0][0] > 1e-6:
        merged.insert(0, [0.0, None])                   # the bar begins with the chord before: [_]
    if not merged:                                      # no chord: the one before goes on
        text = " ".join(w for _, w in syll)
        lead = f"[{_annotation(' '.join(w for _, w in ex.words))}]" if ex.words else ""
        return " ".join(x for x in (lead, _lyrics(text)) if x)
    starts = [s for s, _ in merged] + [beats]
    durs = [b - a for a, b in zip(starts, starts[1:])]
    even = len(set(round(d, 6) for d in durs)) == 1 and merged[0][0] == 0
    out = []
    for k, ((s, c), d) in enumerate(zip(merged, durs)):
        name = "_" if c is None else c
        if not even:
            name += f":{_num(d / unit)}"
        # the words that fall on this chord (before the next one; those before the first chord go on the first)
        mine = [w for at, w in ex.words if (k == 0 or at >= s - 1e-6) and (k == len(merged) - 1 or at < s + d - 1e-6)]
        if mine:
            name += " " + _annotation(" ".join(mine))
        text = " ".join(w for t, w in syll if s - 1e-6 <= t < s + d - 1e-6)
        out.append(f"[{name}]" + _lyrics(text))
    return " ".join(out)


def _lyrics(text: str) -> str:
    return _escape(text) if text else ""


@dataclass
class Imported:
    chs: str
    title: str
    warnings: list[str]


def measure_count(root) -> int:
    """How many bars the file has (its first part's)."""
    first = root.find("part")
    return len(first.findall("measure")) if first is not None else 0


def bar_range(bars: tuple[int, int] | None, total: int) -> tuple[int, int]:
    """A range of bars from 1, kept inside the file: (first, last); None: all of them."""
    if not bars:
        return 1, max(total, 1)
    a = max(1, min(int(bars[0]), total))
    return a, max(a, min(int(bars[1]), total))


def to_chs(root, chords: PartInfo | None, notes: PartInfo | None, title: str = "",
           bars: tuple[int, int] | None = None) -> Imported:
    """The .chs of a lead sheet: chords from `chords`, notes from `notes` (None: only chords); only the bars from
    bars[0] to bars[1] (from 1, both included; None: all), the first of them in the section its rehearsal mark began."""
    all_parts = root.findall("part")
    if chords is None and notes is None:
        raise ValueError("nothing to import: no chord symbols and no notes")
    base = chords or notes
    cms = _read_part(all_parts[base.index - 1])
    nms = _read_part(all_parts[notes.index - 1]) if notes else None
    cex = _extras(all_parts[base.index - 1])
    nex = _extras(all_parts[notes.index - 1]) if notes else None
    if notes and chords and notes.index != chords.index:
        for a, b in zip(nms, cms):                       # the chords over the notes of the other part
            a["harmonies"] = b["harmonies"]
    if chords is None:
        for a in cms:
            a["harmonies"] = []
    exs = [_extras(p) for p in all_parts]
    if bars:                                             # only the bars asked for (SPEC §9g)
        first, last = bar_range(bars, len(cms))
        mark = next((e.rehearsal for e in reversed(cex[:first]) if e.rehearsal), "")
        mark = mark or next((x[i].rehearsal for x in exs for i in range(min(first, len(x)) - 1, -1, -1)
                             if x[i].rehearsal), "")
        cms, cex = cms[first - 1:last], cex[first - 1:last]
        nms, nex = (nms[first - 1:last], nex[first - 1:last]) if nms is not None else (nms, nex)
        exs = [x[first - 1:last] for x in exs]
        if cex and not cex[0].rehearsal and mark:
            cex[0].rehearsal = mark                      # the first bar in the section it was in
    n = len(cms) if nms is None else min(len(cms), len(nms))
    # directions may sit in any part: a measure's rehearsal mark, signs and words from the first part that has them
    for i in range(n):
        ex = cex[i]
        for other in exs:
            if i < len(other):
                o = other[i]
                ex.rehearsal = ex.rehearsal or o.rehearsal
                ex.segno, ex.coda = ex.segno or o.segno, ex.coda or o.coda
                ex.tempo = ex.tempo or o.tempo
                ex.ends = ex.ends or o.ends
                ex.words = ex.words or o.words
                if ex.minor is None:
                    ex.minor = o.minor
    # which bars carry notes: real notes in the chosen part; a bar of rests between two such bars too
    notated = [bool(nex and nex[i].real) for i in range(n)]
    for i in range(1, n - 1):
        if not notated[i] and nex and notated[i - 1] and notated[i + 1] and not any(
                x.step for x in nms[i]["notes"]) and not cex[i].rehearsal and not cex[i + 1].rehearsal:
            notated[i] = True
    warnings: list[str] = []
    meta = _meta(root)
    title = meta.get("title") or title or "MusicXML"
    minor = next((e.minor for e in cex[:n] if e.minor is not None), False)
    key = _key(cms[0]["fifths"], bool(minor)) if n else "C"
    head = [f"# MusicXML: {title}", f"{{format: v{CURRENT}}}", f"{{title: {_escape(title)}}}"]
    for k in ("subtitle", "composer", "artist"):
        if meta.get(k):
            head.append(f"{{{k}: {_escape(meta[k])}}}")
    head.append(f"{{key: {key}}}")
    if n:
        head.append(f"{{time: {cms[0]['beats']}/{cms[0]['beat_type']}}}")
    tempo = next((e.tempo for e in cex[:n] if e.tempo), "")
    if tempo:
        head.append(f"{{tempo: {_num(float(tempo))}}}")
    head.append("{tags: musicxml}")

    # an ending closed by the file (stop / discontinue) without a repeat: {volta_end} at the start of the next bar
    open_ending = False
    for i in range(n):
        for ms in (cms[i], *([nms[i]] if nms else [])):
            ms["volta_close"] = False
        if cms[i]["volta"]:
            open_ending = True
        if open_ending and cms[i]["repeat_end"]:
            open_ending = False
        elif open_ending and cms[i]["volta_end"] and i + 1 < n and not cms[i + 1]["volta"]:
            for ms in (cms[i + 1], *([nms[i + 1]] if nms else [])):
                ms["volta_close"] = True
            open_ending = False

    # sections at the rehearsal marks; without any, after each double bar line, named A, B, C… (the same letter
    # again for a section with the same chords as an earlier one: A A B A)
    marks = any(cex[i].rehearsal for i in range(n))
    if marks:
        starts = [i for i in range(n) if cex[i].rehearsal]
    else:
        starts = [i + 1 for i in range(n - 1) if cms[i]["double_bar"] and not cms[i]["repeat_end"]]
    if not starts or starts[0] != 0:
        starts = [0] + starts
    bounds = list(zip(starts, starts[1:] + [n]))
    letters: dict[tuple, str] = {}
    names = []
    for a, b in bounds:
        if marks:
            names.append(cex[a].rehearsal or "Intro")
            continue
        chords = tuple(tuple(c for _, c in cms[i]["harmonies"]) for i in range(a, b))
        if chords not in letters:
            letters[chords] = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"[min(len(letters), 25)]
        names.append(letters[chords])
    body: list[str] = []
    cur_key, cur_time = key, (cms[0]["beats"], cms[0]["beat_type"]) if n else (4, 4)
    for (a, b), label in zip(bounds, names):
        kind = SECTION_KINDS.get(re.sub(r"[\s\d.]+$", "", label).strip().lower(), "part")
        if body:
            body.append("")
        body.append(f"{{start_of_{kind}: {_escape(label)}}}")
        i = a
        while i < b:
            if notated[i]:
                j = i
                while j < b and notated[j] and (j == i or (nms[j]["fifths"] == nms[i]["fifths"] and
                                                           (nms[j]["beats"], nms[j]["beat_type"]) ==
                                                           (nms[i]["beats"], nms[i]["beat_type"]))):
                    j += 1
                cur_key, cur_time = _changes(body, nms[i], cex[i], cur_key, cur_time)
                block = [_with_words(nms[k], cex[k], warnings, k) for k in range(i, j)]
                last = block[-1]["notes"]                # a tie out of the block has nothing to tie to
                end = max((nt.start for nt in last), default=0.0)
                last[:] = [replace(nt, tie_start=False) if nt.tie_start and nt.start >= end - 1e-6 else nt
                           for nt in last]
                body.append(to_notes_text(block, cur_key).rstrip("\n"))
                i = j
            else:
                j = i
                while j < b and not notated[j]:
                    j += 1
                rows, cur_key, cur_time = _chord_rows(cms, cex, nms, i, j, cur_key, cur_time)
                body += rows
                i = j
        body.append(f"{{end_of_{kind}}}")
    return Imported("\n".join(head) + "\n\n" + "\n".join(body) + "\n", title, warnings)


def _with_words(ms: dict, ex: Extra, warnings: list[str], k: int) -> dict:
    """A measure of notes with its words as annotations of the chord they fall on (the first one before them, else
    the first of the bar); signs over notes are not imported (a warning says so)."""
    ms = dict(ms, notes=list(ms["notes"]), harmonies=list(ms["harmonies"]))
    if ex.segno or ex.coda or ex.ends:
        warnings.append(f"bar {k + 1}: Segno, Coda, Fine, D.C. or D.S. over notes are not imported")
    if not ex.words:
        return ms
    if not ms["harmonies"]:
        warnings.append(f"bar {k + 1}: words over notes without a chord are not imported")
        return ms
    harm = ms["harmonies"]
    notes_of: dict[int, list[str]] = {}
    for at, text in ex.words:
        i = max((n for n, (s, _) in enumerate(harm) if s <= at + 1e-6), default=0)
        notes_of.setdefault(i, []).append(text)
    ms["harmonies"] = [(s, f"{c} {_annotation(' '.join(notes_of[n]))}" if n in notes_of else c)
                       for n, (s, c) in enumerate(harm)]
    return ms


def _changes(body, ms, ex, cur_key, cur_time):
    """{key} and {time} lines (before a block of notes) where the file changes them."""
    minor = ex.minor if ex.minor is not None else cur_key.endswith("m")
    key = _key(ms["fifths"], minor)
    sig = (ms["beats"], ms["beat_type"])
    if key != cur_key:
        body.append(f"{{key: {key}}}")
    if sig != cur_time:
        body.append(f"{{time: {sig[0]}/{sig[1]}}}")
    return key, sig


def _chord_rows(cms, cex, nms, a, b, cur_key, cur_time):
    """Bars a…b-1 as rows of chords, four to a row."""
    rows, line = [], []
    for i in range(a, b):
        ms, ex = cms[i], cex[i]
        if (i - a) % 4 == 0 and line:
            rows.append(" ".join(line))
            line = []
        opener = "|:" if ms["repeat_start"] else "|"
        if not line:
            line.append(opener)
        elif ms["repeat_start"]:
            if line[-1] == "|":
                line[-1] = "|:"
            else:
                line.append("|:")
        parts = []
        if ms.get("volta_close"):
            parts.append("{volta_end}")
        if ms["volta"]:
            parts.append("{volta: " + ms["volta"].replace(".", "").replace(" ", "") + "}")
        minor = ex.minor if ex.minor is not None else cur_key.endswith("m")
        key, sig = _key(ms["fifths"], minor), (ms["beats"], ms["beat_type"])
        if key != cur_key and i:
            parts.append(f"{{key: {key}}}")
        if sig != cur_time and i:
            parts.append(f"{{time: {sig[0]}/{sig[1]}}}")
        cur_key, cur_time = key, sig
        if ex.segno:
            parts.append("{segno}")
        if ex.coda:
            parts.append("{coda}")
        lyric_notes = (nms[i]["notes"] if nms is not None and i < len(nms) and not any(
            nt.lyric for nt in ms["notes"]) else ms["notes"])
        parts.append(_chord_bar(ms, ex, lyric_notes))
        for kind, text in ex.ends:
            default = {"to_coda": "", "fine": ""}.get(kind)
            parts.append(f"{{{kind}}}" if default is not None or not text else f"{{{kind}: {_escape(text)}}}")
        line.append(" ".join(p for p in parts if p) or "")
        if ms["repeat_end"]:
            line.append(":|" + (f" x{ms['repeat_end']}" if ms["repeat_end"] > 2 else ""))
        elif ms.get("double_bar"):
            line.append("||")
        else:
            line.append("|")
    if line:
        rows.append(" ".join(line))
    return rows, cur_key, cur_time


def _meta(root) -> dict:
    meta = {}
    title = _text(root, "work/work-title") or _text(root, "movement-title")
    for c in root.findall("credit"):
        kind = _text(c, "credit-type")
        words = " ".join(" ".join((w.text or "").split()) for w in c.findall("credit-words")).strip()
        if kind == "title" and not title:
            title = words
        elif kind == "subtitle" and words:
            meta["subtitle"] = words
    if title:
        meta["title"] = title
    for c in root.findall("identification/creator"):
        kind = (c.get("type") or "").lower()
        if kind in ("composer", "artist") and (c.text or "").strip():
            meta[kind] = " ".join(c.text.split())
    return meta


def import_file(dest: Path, data: bytes, name: str, notes_part: int | None,
                bars: tuple[int, int] | None = None) -> tuple[Path, list[str]]:
    """Save the .chs of a MusicXML file under `dest` (never overwriting): the chords from the chord part, the notes
    from part number `notes_part` (None: no notes), the bars `bars` (None: all). Returns the new song and the
    conversion's warnings."""
    from .library import new_song_path
    root = read_root(data, name)
    infos = parts(root)
    chords = chord_part(infos)
    notes = next((p for p in infos if p.index == notes_part), None) if notes_part else None
    result = to_chs(root, chords, notes, Path(name).stem, bars)
    chs = result.chs
    if result.warnings:
        chs = chs.replace("{tags: musicxml}", "{tags: musicxml, import_warn}", 1)
        chs = chs.replace("{tags:", "".join(f"# conversion note: {w}\n" for w in result.warnings) + "{tags:", 1)
    path = new_song_path(dest, result.title)
    path.write_text(chs, encoding="utf-8")
    return path, result.warnings


def fragment(chs: str) -> tuple[str, str, str]:
    """The bars of a converted file (to_chs) to put into a song (SPEC §9g): (its key, its time signature, the body:
    sections with rows of chords and blocks of notes, without the header)."""
    head, _, body = chs.partition("\n\n")
    key = re.search(r"\{key:\s*([^}]*)\}", head)
    time = re.search(r"\{time:\s*([^}]*)\}", head)
    return (key.group(1).strip() if key else "C"), (time.group(1).strip() if time else "4/4"), body.strip("\n")


def insertion(chs: str, ctx_key: str, ctx_time: str, in_section: bool, bars_after: bool = False) -> str:
    """What converted bars write into a song at the caret: {key} and {time} where they differ from the song's there,
    then the bars; inside a section without the file's own sections (their lines are left out). With bars after the
    caret in the section (`bars_after`), the song's key and time again after the bars."""
    key, time, body = fragment(chs)
    lines = body.split("\n")
    if in_section:
        lines = [ln for ln in lines if not re.match(r"\s*\{(start|end)_of_(?!notes|midi)\w+", ln) and ln.strip()]
    pre = ([f"{{key: {key}}}"] if key != ctx_key else []) + ([f"{{time: {time}}}"] if time.replace(" ", "") !=
                                                            ctx_time.replace(" ", "") else [])
    back = ([f"{{key: {ctx_key}}}"] if key != ctx_key else []) + \
        ([f"{{time: {ctx_time}}}"] if time.replace(" ", "") != ctx_time.replace(" ", "") else [])
    if not in_section and pre:                           # outside a section: the changes go into its first lines
        first = next((i for i, ln in enumerate(lines) if re.match(r"\{start_of_(?!notes|midi)", ln)), -1)
        lines[first + 1:first + 1] = pre
        pre = []
    return "\n".join(pre + lines + (back if in_section and bars_after else []))


def reference(name: str, bars: tuple[int, int] | None, total: int, part: int | None, parts_count: int) -> str:
    """The {musicxml} line that shows bars of a file kept outside the song: `| 3-6` for some of its bars,
    `part=N` when the file has several parts (SPEC §2.12)."""
    opts = []
    a, b = bar_range(bars, total)
    if (a, b) != (1, total):
        opts.append(f"{a}-{b}" if b != a else f"{a}")
    if part and parts_count > 1:
        opts.append(f"part={part}")
    return f"{{musicxml: {name}" + (" | " + " ".join(opts) if opts else "") + "}"
