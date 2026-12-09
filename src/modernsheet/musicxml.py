"""MusicXML reader for notated zones (notes, chord symbols, lyrics, tuplets, repeats, endings)."""
from __future__ import annotations

import re

from dataclasses import dataclass, field
from pathlib import Path

from .theory import *  # noqa: F401,F403

# =============================================================================
# MusicXML (notated zones)
# =============================================================================

STEPS = "CDEFGAB"
STEP_PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NOTE_TYPES = {"whole": 4.0, "half": 2.0, "quarter": 1.0, "eighth": 0.5, "16th": 0.25, "32nd": 0.125, "64th": 0.0625}
HARMONY_KINDS = {
    "major": "", "minor": "m", "augmented": "aug", "diminished": "dim", "dominant": "7",
    "major-seventh": "maj7", "minor-seventh": "m7", "diminished-seventh": "dim7",
    "augmented-seventh": "aug7", "half-diminished": "m7b5", "major-minor": "m(maj7)",
    "major-sixth": "6", "minor-sixth": "m6", "dominant-ninth": "9", "major-ninth": "maj9",
    "minor-ninth": "m9", "dominant-11th": "11", "major-11th": "maj11", "minor-11th": "m11",
    "dominant-13th": "13", "major-13th": "maj13", "minor-13th": "m13",
    "suspended-second": "sus2", "suspended-fourth": "sus4", "power": "5", "none": "N.C.",
}


@dataclass
class Note:
    step: str | None            # None = rest
    alter: int = 0
    octave: int = 4
    start: float = 0.0          # quarters from bar start
    dur: float = 1.0            # quarters
    type: str = "quarter"
    dots: int = 0
    chord: bool = False         # stacked on the previous note's stem
    tie_start: bool = False
    tie_stop: bool = False
    beams: dict = field(default_factory=dict)   # {1: 'begin'|'continue'|'end'|'forward hook'|'backward hook', 2: ...}
    lyric: str = ""
    measure_rest: bool = False
    placeholder: bool = False   # `_` (SPEC §2.12b): a rest that is not printed, shown only in the note editors
    tuplet: tuple | None = None   # (actual, normal), e.g. (3, 2) for a triplet
    tuplet_start: bool = False
    tuplet_stop: bool = False
    string: int | None = None   # guitar tablature (tab.py): string index, 0 = lowest … n-1 = highest
    fret: int | None = None
    tab_string: int | None = None   # wanted string, guitar numbering (1 = highest): "~3", MusicXML <string>
    tab_fret: int | None = None     # fret given by a MusicXML file (<fret>, with <string>)
    tab_pos: int | None = None      # hand position asked by {tab_position: N} for this note

    @property
    def diatonic(self) -> int:
        return self.octave * 7 + STEPS.index(self.step)

    @property
    def midi(self) -> int:
        return 12 * (self.octave + 1) + STEP_PC[self.step] + self.alter


@dataclass
class Notation:
    notes: list[Note]
    source: str = ""


def _text(el, path, default=None):
    found = el.find(path)
    return found.text.strip() if found is not None and found.text else default


PART_RE = re.compile(r'\bpart\s*=\s*(?:"([^"]*)"|(\S+))', re.I)


def split_options(spec: str) -> tuple[str, int | str | None]:
    """What follows the `|` of a `{musicxml: file | …}` reference: (the measure range, the part). The part is
    `part=2` (its number, from 1) or `part="Voce"` / `part=Voce` (its name); None: not given."""
    m = PART_RE.search(spec or "")
    if not m:
        return spec or "", None
    value = m.group(1) if m.group(1) is not None else m.group(2)
    rest = (spec[:m.start()] + spec[m.end():]).strip()
    return rest, int(value) if value.isdigit() else value


def measure_range(measures: list[dict], spec: str) -> list[dict]:
    """The measures a `{musicxml: file | N-M}` reference asks for: `spec` is what follows the `|`
    ("3-6", "5"; empty or without a number: all of them). From format 2 the `|` may also hold a part: the
    range is then split_options(spec)[0]."""
    m = re.search(r"(\d+)\s*(?:-\s*(\d+))?", spec)
    return measures[int(m.group(1)) - 1:int(m.group(2) or m.group(1))] if m else measures


def score_parts(root) -> list[tuple[str, str]]:
    """The parts of a partwise score, in order: (id, name)."""
    names = {sp.get("id"): (_text(sp, "part-name") or "").strip() for sp in root.findall("part-list/score-part")}
    return [(p.get("id"), names.get(p.get("id")) or p.get("id") or "") for p in root.findall("part")]


def _root(path: Path, text: str | None):
    import xml.etree.ElementTree as ET
    import zipfile
    if text is not None:
        root = ET.fromstring(text)
    elif path.suffix.lower() == ".mxl":
        with zipfile.ZipFile(path) as z:
            container = ET.fromstring(z.read("META-INF/container.xml"))
            root_file = container.find(".//rootfile").get("full-path")
            root = ET.fromstring(z.read(root_file))
    else:
        root = ET.parse(path).getroot()
    if root.tag != "score-partwise":
        raise ValueError("only partwise MusicXML is supported")
    return root


def musicxml_parts(path: Path, text: str | None = None) -> list[tuple[str, str]]:
    """The parts of a MusicXML file: (id, name), in order (the app asks which one, when there are several)."""
    return score_parts(_root(path, text))


def read_musicxml(path: Path, text: str | None = None, part: int | str | None = None,
                  parts_aware: bool = False) -> tuple[list[dict], list[str]]:
    """Read one part of a MusicXML (.musicxml/.xml) or compressed (.mxl) file: `part` is its number (from 1) or
    its name (or id); None: the first. With `parts_aware` (format 2, SPEC §2.12): if the part has no chord symbols
    they are taken from the first part that has some (scores often keep them in a part of their own), and a file
    with several parts and none chosen gives a warning naming them (format 1 read the first part alone, silently). `text`: the file's content, if already in memory (e.g. unsaved in the app's editor).
    Returns one dict per measure: {notes, harmonies [(start, chord)], beats, beat_type, fifths}, and the warnings."""
    warnings: list[str] = []
    root = _root(path, text)
    parts = root.findall("part")
    info = score_parts(root)
    if not parts:
        raise ValueError("no part in the file")
    if part is None:
        k = 0
        if len(parts) > 1 and parts_aware:
            others = ", ".join(f"{i + 1} {name}" for i, (_, name) in enumerate(info[1:], 1))
            warnings.append(f"{len(parts)} parts: read the first ({info[0][1]}), not {others} "
                            f"(choose one with | part=N)")
    elif isinstance(part, int):
        if not 1 <= part <= len(parts):
            raise ValueError(f"no part {part}: the file has {len(parts)}")
        k = part - 1
    else:
        want = part.strip().casefold()
        k = next((i for i, (pid, name) in enumerate(info) if want in (name.casefold(), (pid or "").casefold())), -1)
        if k < 0:
            raise ValueError(f"no part '{part}': the parts are " + ", ".join(name for _, name in info))
    measures = _read_part(parts[k])
    if parts_aware and not any(ms["harmonies"] for ms in measures):
        for j, other in enumerate(parts):
            if j == k:
                continue
            chords = _read_part(other)
            if any(ms["harmonies"] for ms in chords):
                for ms, src in zip(measures, chords):
                    ms["harmonies"] = src["harmonies"]
                break
    return measures, warnings


def _read_part(part) -> list[dict]:
    """The measures of one <part>: voice 1 (grace notes and other voices are skipped)."""
    divisions, beats, beat_type, fifths = 1, 4, 4, 0
    measures = []
    for m in part.findall("measure"):
        attrs = m.find("attributes")
        if attrs is not None:
            divisions = int(_text(attrs, "divisions", divisions))
            if attrs.find("key") is not None:
                fifths = int(_text(attrs, "key/fifths", fifths))
            if attrs.find("time") is not None:
                beats, beat_type = int(_text(attrs, "time/beats", beats)), int(_text(attrs, "time/beat-type", beat_type))
        t, last_start = 0.0, 0.0
        notes, harmonies = [], []
        repeat_start, repeat_end, volta, volta_end = False, 0, None, None
        double_bar = False
        for el in m:
            if el.tag == "harmony":
                step = _text(el, "root/root-step")
                if step is None:
                    continue
                alter = int(float(_text(el, "root/root-alter", "0")))
                kind_el = el.find("kind")
                kind = kind_el.text.strip() if kind_el is not None and kind_el.text else "major"
                suffix = HARMONY_KINDS.get(kind)
                if suffix is None:
                    suffix = kind_el.get("text", "") if kind_el is not None else ""
                for deg in el.findall("degree"):
                    val, alt = _text(deg, "degree-value"), int(_text(deg, "degree-alter", "0"))
                    suffix += {-1: "b", 1: "#"}.get(alt, "add" if _text(deg, "degree-type") == "add" else "") + (val or "")
                # how chord charts write these: a sus with an added 7th is 7sus4, a sixth with an added 9th is 6/9
                suffix = {"sus4add7": "7sus4", "sus2add7": "7sus2", "6add9": "6/9"}.get(suffix, suffix)
                # kind "none": no chord (N.C.), whatever the root says (a root is required even there)
                name = "N.C." if kind == "none" else step + {-1: "b", 1: "#"}.get(alter, "") + suffix
                bass = _text(el, "bass/bass-step")
                if bass:
                    name += "/" + bass + {-1: "b", 1: "#"}.get(int(float(_text(el, "bass/bass-alter", "0"))), "")
                off = int(_text(el, "offset", "0")) / divisions
                harmonies.append((t + off, name))
            elif el.tag == "note":
                if el.find("grace") is not None or _text(el, "voice", "1") != "1":
                    continue
                dur = int(_text(el, "duration", "0")) / divisions
                is_chord = el.find("chord") is not None
                start = last_start if is_chord else t
                rest = el.find("rest")
                n = Note(step=None if rest is not None else _text(el, "pitch/step"), start=start, dur=dur,
                         chord=is_chord)
                if rest is None:
                    n.alter = int(float(_text(el, "pitch/alter", "0")))
                    n.octave = int(_text(el, "pitch/octave", "4"))
                else:
                    n.measure_rest = rest.get("measure") == "yes"
                    n.placeholder = el.get("print-object") == "no" and not n.measure_rest   # read back as `_`
                n.type = _text(el, "type") or ("whole" if n.measure_rest else "quarter")
                n.dots = len(el.findall("dot"))
                for tie in el.findall("tie"):
                    n.tie_start |= tie.get("type") == "start"
                    n.tie_stop |= tie.get("type") == "stop"
                for b in el.findall("beam"):
                    n.beams[int(b.get("number", "1"))] = b.text.strip()
                tm = el.find("time-modification")
                if tm is not None:
                    n.tuplet = (int(_text(tm, "actual-notes", "3")), int(_text(tm, "normal-notes", "2")))
                for tp in el.findall("notations/tuplet"):
                    n.tuplet_start |= tp.get("type") == "start"
                    n.tuplet_stop |= tp.get("type") == "stop"
                tech_s, tech_f = _text(el, "notations/technical/string"), _text(el, "notations/technical/fret")
                if tech_s and tech_s.isdigit():                  # guitar parts: string and fret from the file
                    n.tab_string = int(tech_s)
                    if tech_f and tech_f.isdigit():
                        n.tab_fret = int(tech_f)
                lyr = el.find("lyric")
                if lyr is not None and _text(lyr, "text"):
                    syl = _text(lyr, "syllabic", "single")
                    n.lyric = _text(lyr, "text") + ("-" if syl in ("begin", "middle") else "")
                notes.append(n)
                if not is_chord:
                    last_start = t
                    t += dur
            elif el.tag == "barline":
                rep_el, end_el = el.find("repeat"), el.find("ending")
                if el.get("location", "right") == "right" and _text(el, "bar-style") in ("light-light", "light-heavy", "heavy-heavy"):
                    double_bar = True
                if rep_el is not None:
                    if rep_el.get("direction") == "forward":
                        repeat_start = True
                    else:
                        repeat_end = int(rep_el.get("times", "2"))
                if end_el is not None:
                    kind = end_el.get("type")
                    if kind == "start":
                        nums = [x.strip() for x in end_el.get("number", "1").replace(" ", "").split(",") if x.strip()]
                        volta = ", ".join(f"{x}." for x in nums)
                    elif kind in ("stop", "discontinue"):
                        volta_end = "hook" if kind == "stop" else "open"
            elif el.tag == "backup":
                t -= int(_text(el, "duration", "0")) / divisions
            elif el.tag == "forward":
                t += int(_text(el, "duration", "0")) / divisions
        measures.append(dict(notes=notes, harmonies=sorted(harmonies), beats=beats, beat_type=beat_type,
                             fifths=fifths, length=t, number=m.get("number"), repeat_start=repeat_start,
                             repeat_end=repeat_end, volta=volta, volta_end=volta_end, double_bar=double_bar))
    return measures


def transpose_notes(notes: list[Note], semis: int, key: str) -> None:
    """Transpose in place, spelling pitches with the target key's note names."""
    if semis % 12 == 0:
        return
    names = spelling_for(key)
    for n in notes:
        if n.step is None:
            continue
        midi = n.midi + semis
        name = names[midi % 12]
        n.step, n.alter = name[0], {"": 0, "b": -1, "#": 1}[name[1:]]
        n.octave = (midi - STEP_PC[n.step] - n.alter) // 12 - 1

