"""The key of a song from its chords, the key changes inside it, and the chords outside a key (SPEC §8.2e).

Standard library only. The chords are read as pitch classes (root, third, fifth, seventh and bass: extensions and
alterations aside), weighted by how long they last, and compared with the key profiles of Krumhansl and Kessler
(the Krumhansl-Schmuckler method): the best correlation is the key. A lead sheet says more than the notes alone, so
the first and above all the last chord count a little more (songs mostly end on their tonic).

Key changes: every bar gets the fit of each of the 24 keys over a few bars around it, and a path through the bars
(Viterbi) chooses one key per bar, paying a price for each change; changes that last less than MIN_BARS bars are not
changes (a borrowed chord or a passing II-V is not a modulation).

`check(text)` compares what it found with the {key} written in the song, for the editor (SPEC §8.2e).
`outside(chord, key)`: a chord with a note out of the key (for the editor's colours)."""
from __future__ import annotations

import math
import re
from dataclasses import dataclass

from .theory import CHORD_RE, KEY_RE, MAJOR_SIG, PITCH, normalize_quality, parse_key, spelling_for

# Krumhansl & Kessler (1982), from the tonic up
MAJOR_PROFILE = [6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88]
MINOR_PROFILE = [6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17]
MAJOR_SCALE = {0, 2, 4, 5, 7, 9, 11}
MINOR_SCALES = {0, 2, 3, 5, 7, 8, 10} | {11} | {9}      # natural, harmonic (raised 7th), melodic (raised 6th)

WINDOW = 2              # bars on each side of a bar in its local fit
PROFILE_SHARE = 0.3    # the pitch profiles' part in a key's fit, beside the chord functions
BLUES_BONUS = 0.15     # I7, IV7 and V7 all there
BLUES_SHARE = 0.5      # … and this much of the chords' time: then the I7 is the tonic (first and last chord)
ISSUE_MARGIN = 0.15    # the key found must fit this much better than the key written
FIRST_BONUS = 0.05     # the first chord on the tonic
LAST_BONUS = 0.12      # the last chord on the tonic
DOMINANT_END = 0.6     # … or on its dominant: this much of it
CHANGE_COST = 2.2       # what a key change costs on the path (in correlation units)
MIN_BARS = 8            # a key that lasts less is not a key change


def chord_tones(chord: str | None) -> list[int] | None:
    """Pitch classes of a chord symbol: root, third, fifth, a sixth or seventh, then the bass. None if it is not
    a chord ("%", "/", "N.C.")."""
    if not chord:
        return None
    m = CHORD_RE.match(chord.strip())
    if not m or m.group(1) not in PITCH:
        return None
    root, quality, bass = PITCH[m.group(1)], normalize_quality(m.group(2) or ""), m.group(3)
    q = quality.replace("(", "").replace(")", "")
    if q.startswith("m7b5"):
        steps = [0, 3, 6, 10]
    elif q.startswith("dim"):
        steps = [0, 3, 6] + ([9] if q.startswith("dim7") else [])
    elif q.startswith("aug"):
        steps = [0, 4, 8] + ([10] if re.match(r"aug(7|9|11|13)", q) else [])
    elif q.startswith("sus") or re.match(r"(7|9|11|13)sus", q):
        steps = [0, 2 if "sus2" in q else 5, 7] + ([10] if re.match(r"(7|9|11|13)", q) else [])
    elif q.startswith("5"):
        steps = [0, 7]
    else:
        minor = q.startswith("m") and not q.startswith("maj")
        rest = q[1:] if minor else q
        steps = [0, 3 if minor else 4, 7]
        if rest.startswith("maj") or rest.startswith("M"):
            steps.append(11)                                         # maj7, maj9, m(maj7)
        elif rest.startswith("6"):
            steps.append(9)
        elif re.match(r"(7|9|11|13)", rest):
            steps.append(10)
        if re.search(r"b5|#11|-5", rest) and not rest.startswith(("maj", "6")):
            steps[2] = 6                                             # 7b5
        if re.search(r"#5|\+5|aug", rest):
            steps[2] = 8
    out = [(root + s) % 12 for s in steps]
    if bass and bass in PITCH:
        out.append(PITCH[bass])
    return out


def scale_of(key: str) -> set[int]:
    pc, minor = parse_key(key)
    return {(pc + s) % 12 for s in (MINOR_SCALES if minor else MAJOR_SCALE)}


def outside(chord: str, key: str) -> bool:
    """Whether a chord has a note out of the key (its major scale; for a minor key the natural, harmonic and
    melodic minor scales together): "potentially" out of the key, a secondary dominant is out too."""
    tones = chord_tones(chord)
    if tones is None or not KEY_RE.match(key.strip() or "-"):
        return False
    try:
        allowed = scale_of(key)
    except ValueError:
        return False
    return any(t not in allowed for t in tones)


# ---------------------------------------------------------------- key finding

KEYS = [(pc, False) for pc in range(12)] + [(pc, True) for pc in range(12)]


def _profile(pc: int, minor: bool) -> list[float]:
    base = MINOR_PROFILE if minor else MAJOR_PROFILE
    return [base[(i - pc) % 12] for i in range(12)]


PROFILES = [_profile(pc, minor) for pc, minor in KEYS]


def correlation(x: list[float], y: list[float]) -> float:
    mx, my = sum(x) / 12, sum(y) / 12
    num = sum((a - mx) * (b - my) for a, b in zip(x, y))
    den = math.sqrt(sum((a - mx) ** 2 for a in x) * sum((b - my) ** 2 for b in y))
    return num / den if den else 0.0


def weights(chords: list[tuple[str, float]]) -> list[float]:
    """Pitch-class weights of (chord, duration) pairs: each tone its duration, the root (and bass) half again."""
    w = [0.0] * 12
    for chord, dur in chords:
        tones = chord_tones(chord)
        if not tones:
            continue
        for i, t in enumerate(tones):
            w[t] += dur * (1.5 if i == 0 else 1.0)
    return w


# how well a chord fits a key, by its degree (semitones above the tonic) and kind: what lead sheets do
MAJOR_FUNCTIONS = {
    (0, "maj"): 1.0, (0, "dom"): 0.5, (2, "min"): 0.6, (4, "min"): 0.45, (5, "maj"): 0.65, (5, "dom"): 0.35,
    (5, "min"): 0.25, (7, "dom"): 0.75, (7, "maj"): 0.55, (9, "min"): 0.55, (11, "hdim"): 0.4, (10, "dom"): 0.3,
    (10, "maj"): 0.3, (9, "dom"): 0.2, (2, "dom"): 0.25, (4, "dom"): 0.2, (8, "maj"): 0.2, (11, "dim"): 0.3,
    (1, "dim"): 0.2, (3, "dim"): 0.2, (7, "sus"): 0.6, (0, "sus"): 0.4, (2, "maj"): 0.15,
}
MINOR_FUNCTIONS = {
    (0, "min"): 1.0, (2, "hdim"): 0.6, (2, "min"): 0.25, (3, "maj"): 0.5, (5, "min"): 0.6, (5, "dom"): 0.3,
    (7, "dom"): 0.75, (7, "min"): 0.35, (8, "maj"): 0.55, (10, "dom"): 0.4, (10, "maj"): 0.35, (11, "dim"): 0.35,
    (0, "dom"): 0.2, (7, "sus"): 0.5, (0, "sus"): 0.3, (8, "dom"): 0.3, (1, "maj"): 0.2,
}


def chord_kind(chord: str) -> tuple[int, str] | None:
    """(root, kind) of a chord: maj, min, dom, hdim, dim, aug, sus, five."""
    tones = chord_tones(chord)
    if not tones:
        return None
    root = tones[0]
    steps = {(t - root) % 12 for t in tones[:4]}
    if 3 in steps and 6 in steps:
        return root, "hdim" if 10 in steps else "dim"
    if 3 in steps:
        return root, "min"
    if 4 in steps and 8 in steps:
        return root, "aug"
    if 4 in steps:
        return root, "dom" if 10 in steps else "maj"
    if 5 in steps or 2 in steps:
        return root, "sus"
    return root, "five"


def blues_tonics(chords: list[tuple[str, float]], share: float = 0.0) -> set[int]:
    """The tonics of the blues the chords can be: dominant sevenths on I, IV and V all there (E7, A7, B7 → E) and,
    with `share`, at least that part of the chords' duration (secondary dominants in a jazz tune are not a blues)."""
    dur: dict[int, float] = {}
    total = 0.0
    for c, d in chords:
        kind = chord_kind(c)
        if kind:
            total += d
            if kind[1] == "dom":
                dur[kind[0]] = dur.get(kind[0], 0.0) + d
    return {pc for pc in dur if (pc + 5) % 12 in dur and (pc + 7) % 12 in dur
            and sum(dur[(pc + s) % 12] for s in (0, 5, 7)) >= share * total}


def functions(chords: list[tuple[str, float]]) -> list[float]:
    """For each of the 24 keys, how well the chords fit it as degrees of it (duration weighted, 0..1)."""
    out = [0.0] * 24
    total = 0.0
    for chord, dur in chords:
        kind = chord_kind(chord)
        if kind is None:
            continue
        total += dur
        root, k = kind
        for i, (pc, minor) in enumerate(KEYS):
            table = MINOR_FUNCTIONS if minor else MAJOR_FUNCTIONS
            out[i] += dur * table.get(((root - pc) % 12, k), -0.25)
    # a blues: dominant sevenths on I, IV and V; the I7 is the tonic, not the V7 of the key a fourth up
    blues = blues_tonics(chords)
    for i, (pc, minor) in enumerate(KEYS):
        if not minor and pc in blues:
            out[i] += BLUES_BONUS * total
    return [v / total for v in out] if total else out


def key_name(pc: int, minor: bool, flats: bool | None = None) -> str:
    """A key's name with the fewest accidentals (F# or Gb as the chords are written: `flats`)."""
    major_pc = (pc + 3) % 12 if minor else pc
    names = [n for n in MAJOR_SIG if PITCH.get(n) == major_pc]
    if len(names) > 1 and flats is not None:
        names.sort(key=lambda n: (MAJOR_SIG[n] < 0) != flats)
        major = names[0]
    else:
        major = min(names, key=lambda n: abs(MAJOR_SIG[n]))
    return spelling_for(major)[pc] + "m" if minor else major


@dataclass
class Finding:
    key: str                         # the key of the song (of its beginning, if it changes)
    score: float                     # its correlation, 0..1 (how sure)
    changes: list[tuple[int, str]]   # (index of the bar in `bars`, the new key)
    bars: list                       # the bars looked at, in order (model.Bar)
    per_bar: list = None             # their (chord, duration) pairs, a % holding the chord before it
    flats: bool = False              # the chords are written with flats rather than sharps (key names follow)


def fit(chords: list[tuple[str, float]]) -> list[float]:
    """How well (chord, duration) pairs fit each of the 24 keys: chord functions and, in part, pitch profiles."""
    w = weights(chords)
    return [PROFILE_SHARE * correlation(w, p) + f for p, f in zip(PROFILES, functions(chords))]


def tonic_bonus(k: int, first_chord: str | None, last_chord: str | None, blues: set[int] = frozenset()) -> float:
    """The first chord on the tonic, the last on the tonic or on its dominant (a turnaround back to the top). In a blues
    (`blues`: its possible tonics, blues_tonics) the I7 is the tonic: an E7 that ends a blues in E is not the V7 of A."""
    pc, minor = KEYS[k]
    bonus = 0.0
    for chord, value, last in ((first_chord, FIRST_BONUS, False), (last_chord, LAST_BONUS, True)):
        kind = chord_kind(chord) if chord else None
        if not kind:
            continue
        root, sort = kind
        if root == pc and (sort == ("min" if minor else "maj") or (not minor and sort == "dom" and pc in blues)):
            bonus += value
        elif last and sort in ("dom", "sus") and (root + 5) % 12 == pc and root not in blues:
            bonus += value * DOMINANT_END
    return bonus


def best_key(chords: list[tuple[str, float]], first: str | None = None, last: str | None = None) -> int | None:
    """Index in KEYS of the key that fits the chords best (None without chords)."""
    if not any(chord_tones(c) for c, _ in chords):
        return None
    w, blues = fit(chords), blues_tonics(chords, BLUES_SHARE)
    return max(range(24), key=lambda j: w[j] + tonic_bonus(j, first, last, blues))


def bar_chords(bar) -> list[tuple[str, float]]:
    """(chord, duration) of a bar; a bar of continuation (%) holds the chord before it (see find)."""
    return [(e.chord, e.dur or 1.0) for e in bar.events if e.chord and e.chord != "/"]


def find(song) -> Finding | None:
    """The key of a parsed song and its key changes; None if it has no chords."""
    bars = [b for s in song.sections if not s.is_ref for b in s.bars]
    per_bar, last = [], None
    for b in bars:
        chords = bar_chords(b)
        if not chords and last:                                  # % : the chord goes on
            chords = [(last, sum(e.dur or 1.0 for e in b.events) or 4.0)]
        if chords:
            last = chords[-1][0]
        per_bar.append(chords)
    every = [c for cs in per_bar for c in cs]
    if not any(chord_tones(c) for c, _ in every):
        return None
    flats = sum(c.count("b") for c, _ in every) > sum(c.count("#") for c, _ in every)
    firsts = [c for c, _ in every if chord_tones(c)]
    first, final = firsts[0], firsts[-1]
    blues = blues_tonics(every, BLUES_SHARE)

    # the path: one key per bar
    local = []
    for i in range(len(bars)):
        lo, hi = max(0, i - WINDOW), min(len(bars), i + WINDOW + 1)
        local.append(fit([c for cs in per_bar[lo:hi] for c in cs]))
    whole = fit(every)
    n = len(bars)
    score = [whole[k] + tonic_bonus(k, first, None, blues) + local[0][k] for k in range(24)]
    back = [[0] * 24 for _ in range(n)]
    for i in range(1, n):
        best = max(range(24), key=lambda k: score[k])
        new = []
        for k in range(24):
            stay, move = score[k], score[best] - CHANGE_COST
            back[i][k] = k if stay >= move else best
            new.append(max(stay, move) + local[i][k])
        score = new
    end = max(range(24), key=lambda k: score[k] + tonic_bonus(k, None, final, blues) * n)
    path = [end]
    for i in range(n - 1, 0, -1):
        path.append(back[i][path[-1]])
    path.reverse()
    # runs shorter than MIN_BARS join the run before them (or after, at the start)
    runs = _runs(path)
    while len(runs) > 1 and min(r[2] - r[1] for r in runs) < MIN_BARS:
        i = min(range(len(runs)), key=lambda j: runs[j][2] - runs[j][1])
        k, a, b = runs[i]
        if i == 0:
            runs[1] = (runs[1][0], a, runs[1][2])
        else:
            runs[i - 1] = (runs[i - 1][0], runs[i - 1][1], b)
        del runs[i]
        merged = [runs[0]]
        for r in runs[1:]:
            if r[0] == merged[-1][0]:
                merged[-1] = (r[0], merged[-1][1], r[2])
            else:
                merged.append(r)
        runs = merged
    # each run's key from all of its chords (the path only chose where the changes are)
    keys = []
    for idx, (k, a, b) in enumerate(runs):
        w = fit([c for cs in per_bar[a:b] for c in cs])
        last_chord = final if idx == len(runs) - 1 else None
        first_chord = first if idx == 0 else None
        best = max(range(24), key=lambda j: w[j] + tonic_bonus(j, first_chord, last_chord, blues))
        keys.append((best, a, w[best]))
    out, changes = [], []
    for best, a, w in keys:
        if out and out[-1] == best:
            continue
        out.append(best)
        if a:
            changes.append((a, key_name(*KEYS[best], flats)))
    k0 = keys[0][0]
    return Finding(key_name(*KEYS[k0], flats), max(0.0, keys[0][2]), changes, bars, per_bar, flats)


def _runs(path: list[int]) -> list[tuple[int, int, int]]:
    """(key, first bar, bar after the last) of each run of the same key."""
    runs = []
    for i, k in enumerate(path):
        if runs and runs[-1][0] == k:
            runs[-1] = (k, runs[-1][1], i + 1)
        else:
            runs.append((k, i, i + 1))
    return runs


# ---------------------------------------------------------------- into the source

def same_key(a: str, b: str) -> bool:
    try:
        return parse_key(a) == parse_key(b)
    except ValueError:
        return False


def add_key(text: str) -> str:
    """A song source without a {key} before its music, with the key found from its chords written in its header
    (the importers: a .chs without a key has a warning, SPEC §2.8). As it is if it has one, or no chords."""
    from . import parse
    from .blocks import update_header
    song = parse(text)
    if song.key_written:
        return text
    found = find(song)
    return update_header(text, {"key": found.key})[0] if found else text


def accept(text: str) -> tuple[str, list[tuple[str, int]]]:
    """A song with no {key} written: the keys found written in, the first in the header and each change on a line
    of its own before the row where it starts (the editor's "Accept", SPEC §8.2e). Returns the new text and what
    was written: (key, line in the new text). As it is if a {key} is written already, or there are no chords."""
    found = check(text)
    if found is None or found.written:
        return text, []
    from .blocks import update_header
    lines = text.split("\n")
    for key, row in sorted(found.keys[1:], key=lambda k: -k[1]):        # from the bottom: the lines above stay
        at = max(0, min(row - 1, len(lines)))
        indent = re.match(r"[ \t]*", lines[at]).group() if at < len(lines) else ""
        lines[at:at] = [f"{indent}{{key: {key}}}"]
    new = update_header("\n".join(lines), {"key": found.keys[0][0]})[0]
    written = [(m.group(1), n + 1) for n, ln in enumerate(new.split("\n"))
               if (m := re.fullmatch(r"\s*\{key: ([^}]*)\}\s*", ln))]
    return new, written


_WRITTEN_KEY = re.compile(r"\{\s*key\s*:")
_KEY_CHECK_OFF = re.compile(r"\{\s*key_check\s*:\s*off\s*\}", re.I)
IGNORE = "{key_check: off}"


def ignore(text: str, row_line: int) -> str:
    """The source with {key_check: off} on a line of its own before the row at `row_line` (1-based): the
    disagreement found for the stretch starting there is not shown any more."""
    lines = text.split("\n")
    at = max(0, min(row_line - 1, len(lines)))
    indent = re.match(r"[ \t]*", lines[at]).group() if at < len(lines) else ""
    return "\n".join(lines[:at] + [indent + IGNORE] + lines[at:])


@dataclass
class Check:
    """What the editor shows (SPEC §8.2e): the keys found and where the key written disagrees with the chords."""
    keys: list[tuple[str, int]]            # the keys found: (key, source line where it starts), the first one first
    written: bool                          # a {key} is written in the song (not in a comment)
    issues: list[tuple[int, str, str, int]]   # (source line, key written, key found, line of the row it starts
                                              # at: where an ignoring {key_check: off} goes) where they disagree
    found: Finding
    off: bool = False                      # {key_check: off} in the header: no disagreements looked for


def check(text: str) -> Check | None:
    """Find the key of a song source and compare it with the {key} written in it: each stretch with the same key
    written is cut where a key change is found, and each part (of MIN_BARS / 2 bars at least, or the whole stretch)
    has the key its chords fit best; where it is not the key written, an issue at the {key} line (or at the row
    where the change was found). None without chords."""
    from . import parse
    from .blocks import _header_end
    song = parse(text)
    found = find(song)
    if found is None:
        return None
    bars, lines = found.bars, text.split("\n")
    starts = [i for i, b in enumerate(bars) if b.line and (i == 0 or b.line != bars[i - 1].line)]

    def row_start(i: int) -> int:
        """The bar where the row nearest to bar i begins (a {key} goes between rows)."""
        return min(starts, key=lambda j: (abs(j - i), j < i)) if starts else i

    def line_of(i: int) -> int:
        return bars[i].line or 1
    keys = [(found.key, line_of(0))] + [(k, line_of(row_start(i))) for i, k in found.changes]
    written_lines = [n + 1 for n, ln in enumerate(lines) if not ln.lstrip().startswith("#") and _WRITTEN_KEY.search(ln)]
    if not written_lines:
        return Check(keys, False, [], found)
    # {key_check: off}: in the header no disagreement at all, before a row none for the stretch starting there
    head = text[:_header_end(text)].count("\n") + 1
    offs = [n + 1 for n, ln in enumerate(lines) if not ln.lstrip().startswith("#") and _KEY_CHECK_OFF.search(ln)]
    off = any(n < head for n in offs)
    ignored = {next((b.line for b in bars if b.line > n), None) for n in offs if n >= head}
    # stretches of bars with the same key written
    segments = []
    for i, b in enumerate(bars):
        if segments and same_key(segments[-1][0], b.key):
            segments[-1][2] = i + 1
        else:
            segments.append([b.key, i, i + 1])
    # stretches with the same key found (the changes put at row starts)
    cuts = sorted({0, len(bars)} | {row_start(i) for i, _ in found.changes})
    issues: list[tuple[int, str, str]] = []
    for key, a, b in segments if not off else []:
        before = [ln for ln in written_lines if ln <= line_of(a)]
        if not before:
            continue                                          # no {key} written before it: nothing to compare
        for x, y in zip(cuts, cuts[1:]):
            x, y = max(a, x), min(b, y)
            if y - x < min(MIN_BARS // 2, b - a):
                continue                                      # a few bars of another stretch: not enough to tell
            chords = [c for cs in found.per_bar[x:y] for c in cs]
            firsts = [c for c, _ in chords if chord_tones(c)]
            if not firsts:
                continue
            first, last = firsts[0] if x == 0 else None, firsts[-1] if y == len(bars) else None
            w = fit(chords)
            score = [w[j] + tonic_bonus(j, first, last) for j in range(24)]
            best = max(range(24), key=lambda j: score[j])
            name = key_name(*KEYS[best], found.flats)
            try:
                mine = KEYS.index(parse_key(key))
            except ValueError:
                continue
            if score[best] - score[mine] > ISSUE_MARGIN and line_of(x) not in ignored:   # clearly another key
                issue = (before[-1] if x == a else line_of(x), key, name, line_of(x))
                if not issues or issues[-1][1:3] != issue[1:3]:
                    issues.append(issue)
    return Check(keys, True, issues, found, off)
