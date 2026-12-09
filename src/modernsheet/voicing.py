"""Piano voicings of a chord (SPEC §2.4c): [C7 $left=3,7 $right=9,b5] says which degrees of the chord each hand
plays; the app shows them on a small piano keyboard over the chord when the mouse is on it in the preview.

Standard library only. The source keeps the degrees, not the notes, so a voicing follows the chord when the song is
transposed. Each hand stacks its degrees upwards in the order written; the left hand starts in the octave under
middle C, the right hand just above the left's highest note (or in middle C's octave, with no left hand).
"""
from __future__ import annotations

import re

LEFT_RGB = (0.902, 0.494, 0.133)        # the left hand's keys: orange (#E67E22)
RIGHT_RGB = (0.153, 0.682, 0.376)       # the right hand's keys: green (#27AE60)

# the degrees of the major scale, in semitones from the root; 9, 11, 13 are 2, 4, 6 an octave up
MAJOR = {1: 0, 2: 2, 3: 4, 4: 5, 5: 7, 6: 9, 7: 11, 8: 12, 9: 14, 10: 16, 11: 17, 12: 19, 13: 21}
DEGREE_RE = re.compile(r"^(?P<acc>[b#♭♯]?)(?P<n>\d{1,2})$")
ROOT_RE = re.compile(r"^([A-G])([b#♭♯]?)")
PC = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
LEFT_START = 48                          # C3: the octave under middle C
RIGHT_START = 60                         # C4, middle C


def read_degrees(value: str) -> tuple[list[str], list[str]]:
    """'3,7' → (['3', '7'], []); 'b9, #11' → (['b9', '#11'], []); the second list holds what is not a degree."""
    good, bad = [], []
    for part in (p.strip() for p in value.split(",")):
        if not part:
            continue
        m = DEGREE_RE.match(part)
        if m and 1 <= int(m.group("n")) <= 13:
            good.append(part.replace("♭", "b").replace("♯", "#"))
        else:
            bad.append(part)
    return good, bad


def chord_root(name: str | None) -> tuple[int, str] | None:
    """(pitch class of the root, quality with bass removed) of a chord name; None for no chord or a symbol."""
    m = ROOT_RE.match(name or "")
    if not m:
        return None
    pc = PC[m.group(1)] + {"b": -1, "♭": -1, "#": 1, "♯": 1}.get(m.group(2), 0)
    quality = re.sub(r"/[A-G][b#♭♯]?$", "", name[m.end():])      # the bass goes; the "/" of 6/9 stays
    return pc % 12, quality


def interval(degree: str, quality: str) -> int:
    """Semitones from the root of a degree of the chord: written plainly it is the chord's own (3 of Cm is E♭,
    7 of C7 is B♭, 7 of Cmaj7 is B, 5 of Cm7b5 is G♭, 9 of C7b9 is D♭); one the chord does not say is the major
    scale's (7 of C is B). A ♭ or ♯ alters the major scale's degree (b5 is G♭ in any C chord)."""
    m = DEGREE_RE.match(degree)
    acc, n = m.group("acc"), int(m.group("n"))
    base = MAJOR[n]
    if acc:
        return base + (-1 if acc in "b♭" else 1)
    q = quality.replace("♭", "b").replace("♯", "#")
    low = q.lower()
    major7 = bool(re.search(r"maj|ma7|M7|Δ|\^", q))
    minor = (q.startswith("m") and not q.startswith("maj")) or q.startswith("-") or "min" in low
    dim = "dim" in low or "°" in q or q.startswith("o")
    half = "ø" in q or "m7b5" in q
    if n in (3, 10):
        return base - 1 if (minor or dim or half) else base
    if n in (5, 12):
        if dim or half or re.search(r"b5|-5", q):
            return base - 1
        if "aug" in low or "+" in q or "#5" in q:
            return base + 1
        return base
    if n == 7:
        if dim and "7" in q and not half:
            return base - 2                     # the diminished seventh (B𝄫 in Cdim7)
        if major7:
            return base
        if "6" in q and "7" not in q:
            return base                         # C6/9: no seventh in the name
        if half or re.search(r"(?<![b#])(7|9|11|13)", q):
            return base - 1                     # the dominant or minor seventh
        return base
    ext = {2: 9, 4: 11, 6: 13}.get(n, n)
    if ext in (9, 11, 13):
        flats, sharps = re.findall(rf"b{ext}(?!\d)", q), re.findall(rf"#{ext}(?!\d)", q)
        if len(flats) + len(sharps) == 1:       # one alteration of that degree in the name: the plain degree is it
            return base + (-1 if flats else 1)
    return base


def chord_degrees(name: str | None) -> list[str]:
    """The degrees of a chord from its name, from the root up, for the default voicing (right hand only): C → 1,3,5;
    Cm7 → 1,3,5,7; C7b9 → 1,3,5,7,b9; Csus4 → 1,4,5; C6/9 → 1,3,5,6,9; C13 → 1,3,5,7,9,13; [] when not a chord."""
    root = chord_root(name)
    if root is None:
        return []
    q = root[1].replace("♭", "b").replace("♯", "#")
    low = q.lower()
    out = ["1"]
    if "sus2" in low:
        out.append("2")
    elif "sus" in low:
        out.append("4")
    else:
        out.append("3")
    out.append("5")
    if "6" in q and not re.search(r"[b#]13", q):
        out.append("6")
    altered = re.findall(r"[b#](?:9|11|13)(?!\d)", q)
    plain = {int(n) for n in re.findall(r"(?<![b#\d])(9|11|13)(?!\d)", q)}
    seventh = re.search(r"(?<![b#\d])(7|9|11|13)(?!\d)", re.sub(r"add\s*\d+|6/9", "", q)) or \
        re.search(r"maj|ma7|M7|Δ|\^|ø|alt", q) or ("dim" in low and "7" in q) or ("°" in q and "7" in q)
    if seventh:
        out.append("7")
    if "alt" in low:
        altered += ["b9", "#9", "b13"]
    # the extensions: 11 and 13 bring the 9 with them, unless an altered 9 is written
    nines = [a for a in altered if a[1:] == "9"]
    if (plain & {9, 11, 13} or re.search(r"add\s*(9|2)", low)) and not nines:
        out.append("9")
    out += nines
    if 11 in plain and not [a for a in altered if a[1:] == "11"]:
        out.append("11")
    out += [a for a in altered if a[1:] == "11"]
    if 13 in plain and not [a for a in altered if a[1:] == "13"]:
        out.append("13")
    out += [a for a in altered if a[1:] == "13"]
    return out


def default_pitches(name: str | None) -> tuple[list[int], list[int]] | None:
    """The chord's own notes from the root up, right hand only, from middle C's octave: the voicing shown for a chord
    whose source says none (SPEC §2.4c)."""
    degrees = chord_degrees(name)
    return pitches(name, [], degrees) if degrees else None


def pitches(name: str | None, left: list[str], right: list[str]) -> tuple[list[int], list[int]] | None:
    """The MIDI notes of each hand, or None when the name is not a chord. Each hand goes upwards in the order
    written: a degree lands on the lowest key above the previous note."""
    root = chord_root(name)
    if root is None:
        return None
    pc, quality = root

    def stack(degrees: list[str], start: int, above: int | None) -> list[int]:
        out: list[int] = []
        for d in degrees:
            p = (pc + interval(d, quality)) % 12
            if not out and above is None:
                out.append(start + p)
            else:
                prev = out[-1] if out else above
                out.append(prev + 1 + (p - prev - 1) % 12)
        return out
    lh = stack(left, LEFT_START, None)
    rh = stack(right, RIGHT_START, lh[-1] if lh else None)
    return lh, rh


# -- the keyboard ---------------------------------------------------------------------------------------------
WHITE_W, WHITE_H = 7.0, 26.0             # points
BLACK_W, BLACK_H = 4.4, 16.0
PAD = 3.0
WHITE_PCS = [0, 2, 4, 5, 7, 9, 11]
BLACK_AFTER = {1: 0, 3: 1, 6: 3, 8: 4, 10: 5}      # black key pc → index of the white key on its left


def octaves(lh: list[int], rh: list[int]) -> range:
    """The fewest whole octaves, C to B, that hold every note."""
    notes = lh + rh
    return range(min(notes) // 12, max(notes) // 12 + 1)


def size(lh: list[int], rh: list[int], k: float = 1.0) -> tuple[float, float]:
    """Width and height of the keyboard with its frame, in points, at scale k."""
    return (len(octaves(lh, rh)) * 7 * WHITE_W + 2 * PAD) * k, (WHITE_H + 2 * PAD) * k


def keyboard_ops(lh: list[int], rh: list[int], x: float, y: float, k: float = 1.0) -> list[tuple]:
    """The keyboard as DisplayList operations (display.py), its lower left corner at (x, y), at scale k: a white
    frame, the octaves from C to B, the left hand's keys orange and the right hand's green."""
    from .display import moved
    return [_shift(moved(o, k), x, y) for o in _keyboard_ops(lh, rh)]


def _shift(o: tuple, x: float, y: float) -> tuple:
    """An operation moved by (x, y) (rects and circles: the only ones a keyboard has)."""
    return (o[0], o[1] + x, o[2] + y, *o[3:])


def _keyboard_ops(lh: list[int], rh: list[int]) -> list[tuple]:
    x = y = 0.0
    w, h = size(lh, rh)
    octs = octaves(lh, rh)
    color = {n: LEFT_RGB for n in lh} | {n: RIGHT_RGB for n in rh}
    white, grey, ink = (1.0, 1.0, 1.0), (0.55, 0.55, 0.55), (0.12, 0.12, 0.12)
    ops: list[tuple] = [("rect", x, y, w, h, 3.0, white, grey, 0.8)]
    kx, ky = x + PAD, y + PAD
    for i, o in enumerate(octs):
        for j, p in enumerate(WHITE_PCS):
            n = o * 12 + p
            ops.append(("rect", kx + (i * 7 + j) * WHITE_W, ky, WHITE_W, WHITE_H, 0.0,
                        color.get(n, white), grey, 0.5))
    for i, o in enumerate(octs):
        for p, j in BLACK_AFTER.items():
            n = o * 12 + p
            bx = kx + (i * 7 + j + 1) * WHITE_W - BLACK_W / 2
            ops.append(("rect", bx, ky + WHITE_H - BLACK_H, BLACK_W, BLACK_H, 0.6, color.get(n, ink), ink, 0.5))
    if 60 // 12 in octs:                                 # middle C: a small dot at the bottom of its key
        cx = kx + (list(octs).index(5) * 7) * WHITE_W + WHITE_W / 2
        ops.append(("circle", cx, ky + 3.2, 1.1, grey, None, 0.0))
    return ops
