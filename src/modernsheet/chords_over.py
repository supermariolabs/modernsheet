"""Text with the chords written over the words → ChordPro (SPEC §9e).

The way most song sites and many people write a song: a line of chords, spaced so that each chord stands over the
syllable it falls on, then the line of words. Here each chord goes into the words at its column, as a ChordPro
bracket; a line of chords with no words under it stays a line of chords. Labels on a line of their own ("Intro:",
"Rit.", "[Chorus]", "Strofa 2") open a section, which ends at the first empty line after it; "Rit." with nothing under
it is a repeat of the chorus ({chorus}). A heading on top, with no chords, gives the title. Chords in Italian (Do Re Mi, also in capitals: DO#m) are written with letters,
and the Italian ways of writing them are read: 7+ is maj7, 7/9 is 9, 7/4 is 7sus4, SI4 is Bsus4, LA- is Am.

The result is a standard ChordPro text; chordpro.py then makes a .chs of it, in the lyrics view."""
from __future__ import annotations

import html
import re
from pathlib import Path

from . import chordpro

ITALIAN = {"do": "C", "re": "D", "mi": "E", "fa": "F", "sol": "G", "la": "A", "si": "B"}
ROOT = r"(?:[A-G]|[Dd][Oo]|[Rr][Ee]|[Mm][Ii]|[Ff][Aa]|[Ss][Oo][Ll]|[Ll][Aa]|[Ss][Ii])"
ACC = r"(?:#|b|♯|♭)?"
SUFFIX = r"(?:maj|min|dim|aug|sus|add|alt|omit|no|mi|ma|M|m|\d|#|b|♯|♭|\+|-|°|ø|Δ|\(|\)|,|/\d+[+-]?)*"
TOKEN = re.compile(rf"({ROOT})({ACC})({SUFFIX})(?:/({ROOT})({ACC}))?")
# what may stand between chords on a line of chords: bar lines, repeats, "no chord"
FILLER = re.compile(r"\||\|\||/|-|%|\.|:?\|:?|\(?x\s?\d+\)?|\(?\d+\s?x\)?|n\.?\s*c\.?", re.I)
LABELS = {
    "intro": "intro", "introduzione": "intro",
    "verse": "verse", "strofa": "verse", "strofe": "verse",
    "chorus": "chorus", "refrain": "chorus", "ritornello": "chorus", "rit": "chorus",
    "bridge": "bridge", "ponte": "bridge", "special": "bridge", "inciso": "bridge",
    "solo": "solo", "assolo": "solo",
    "instrumental": "instrumental", "strumentale": "instrumental", "interlude": "instrumental",
    "interludio": "instrumental",
    "outro": "outro", "finale": "outro", "coda": "coda", "ending": "outro",
    "pre-chorus": "part", "prechorus": "part", "pre chorus": "part", "pre-ritornello": "part", "pre ritornello": "part",
    "pre-rit": "part",
}
LABEL = re.compile(r"[\[(]?\s*(" + "|".join(sorted((re.escape(k) for k in LABELS), key=len, reverse=True)) +
                   r")\.?\s*(\d+)?\s*[\])]?\s*:?\s*(.*)", re.I)
CAPO = re.compile(r"(?:capo|capotasto)\D{0,12}(\d{1,2})\b.*", re.I)


def chord(token: str) -> str | None:
    """The chord a token stands for, with letters ("DO7+/9" → "Cmaj9"), or None if it is not one. A root in Italian all
    in small letters is a word ("la", "mi", "do"), not a chord."""
    m = TOKEN.fullmatch(token.replace("♯", "#").replace("♭", "b"))
    if not m:
        return None
    root, acc, suffix, bass, bass_acc = m.groups()
    for name in (root, bass or ""):
        if len(name) > 1 and name.islower():
            return None
    out = _letter(root) + acc + _suffix(suffix)
    if bass:
        out += "/" + _letter(bass) + (bass_acc or "")
    return out if chordpro.CHORD.match(out) else None


def _letter(root: str) -> str:
    return ITALIAN.get(root.lower(), root.upper() if len(root) == 1 else root)


def _suffix(s: str) -> str:
    """The Italian ways of writing a chord, as the usual ones: 7+ → maj7, /9 /11 /13 over a seventh → 9 11 13,
    /4 → sus4, 4 alone → sus4, + alone → aug, /5- → b5."""
    s = s.replace("7+", "maj7")
    s = re.sub(r"/5[-b]|/b5|5-", "b5", s)
    s = re.sub(r"/(\d+)\+", r"#\1", s)
    s = re.sub(r"/(\d+)-", r"b\1", s)
    if re.fullmatch(r"(m|maj)?7/(9|11|13)", s):
        return re.sub(r"7/(\d+)", r"\1", s)
    s = re.sub(r"/4$", "sus4", s)
    s = re.sub(r"^(m?)/(\d+)$", r"\1add\2", s)
    s = re.sub(r"/(\d+)", r"(\1)", s)                      # any other extension after a slash: in parentheses
    if s == "4":
        return "sus4"
    if s == "+":
        return "aug"
    return s


def chords_of(line: str) -> list[tuple[int, str]] | None:
    """The chords of a line made only of chords (and bar lines, repeats, N.C.), with their columns; None for any other
    line."""
    found, any_chord = [], False
    for m in re.finditer(r"\S+", line):
        name = chord(m.group())
        if name:
            found.append((m.start(), name))
            any_chord = True
        elif FILLER.fullmatch(m.group()):
            if re.fullmatch(r"n\.?\s*c\.?", m.group(), re.I):
                found.append((m.start(), "N.C."))
            elif re.search(r"\d", m.group()):
                found.append((m.start(), m.group()))       # x2: kept as text after the chords
        else:
            return None
    return found if any_chord else None


def label(line: str) -> tuple[str, str, str] | None:
    """(kind, label, rest) of a line that names a section: "Intro:", "[Chorus]", "Rit. 2", "Strofa 1: DO SOL". The
    rest may only be chords."""
    m = LABEL.fullmatch(line.strip())
    if not m:
        return None
    word, number, rest = m.groups()
    if rest and chords_of(rest) is None:
        return None
    shown = word + (" " + number if number else "")
    return LABELS[word.lower()], shown[:1].upper() + shown[1:], rest


# ---- transposing such a text as it is (a draft, SPEC §2.2c) ---------------------------------------------------------

ITALIAN_OF = {v: k.upper() for k, v in ITALIAN.items()}           # "C" → "DO"


def _moved_root(root: str, acc: str, semis: int, names: list[str]) -> str:
    """A root (and its accidental) moved by `semis`, spelled with `names`, in the notation it was written in:
    letters, or Italian ("DO", "Do", "do")."""
    from .theory import PITCH
    name = names[(PITCH[_letter(root) + acc.replace("♯", "#").replace("♭", "b")] + semis) % 12]
    if len(root) == 1:
        return name
    word = ITALIAN_OF[name[0]] + name[1:]
    return word if root.isupper() else word[:1] + word[1:].lower() if root[:1].isupper() else word.lower()


def transpose_token(token: str, semis: int, key: str) -> str:
    """A chord as written moved by `semis`: root and bass only, the rest as it is ("DO7+/9" up 2 → "RE7+/9")."""
    from .theory import transposed_names
    m = TOKEN.fullmatch(token)
    if not m or not chord(token):
        return token
    root, acc, suffix, bass, bass_acc = m.groups()
    names = transposed_names(semis, key)
    out = _moved_root(root, acc, semis, names) + suffix
    if bass:
        out += "/" + _moved_root(bass, bass_acc or "", semis, names)
    return out


def chord_columns(line: str) -> int | None:
    """Where the chords of a line start, if it is a line of chords (also after a label: "Intro: G D"); None if not."""
    if chords_of(line) is not None:
        return 0
    m = LABEL.fullmatch(line.strip())
    if m and m.group(3) and chords_of(m.group(3)) is not None:
        return len(line) - len(line.lstrip()) + m.start(3)
    return None


def transpose_line(line: str, semis: int, key: str) -> str:
    """A line of chords with every chord moved, each still at its column where it fits (a longer one pushes the next
    along, one space apart); any other line as it is."""
    start = chord_columns(line)
    if start is None or semis % 12 == 0:
        return line
    out = line[:start]
    for m in re.finditer(r"\S+", line[start:]):
        col = start + m.start()
        if len(out) < col:
            out += " " * (col - len(out))
        elif out and not out.endswith(" "):
            out += " "
        out += transpose_token(m.group(), semis, key)
    return out


def guess_key(text: str) -> str:
    """The key to spell a transposed text in, when the song does not say it: the first chord of its lines of chords
    (minor if it is)."""
    for line in text.splitlines():
        start = chord_columns(line)
        if start is None:
            continue
        for _, name in chords_of(line[start:]) or []:
            m = re.match(r"([A-G][#b]?)(m(?!aj))?", name)
            if m:
                return m.group(1) + ("m" if m.group(2) else "")
    return "C"


def transpose_text(text: str, semis: int, key: str = "") -> str:
    """A text with the chords written over the words (a draft) transposed: every line of chords moved by `semis`,
    spelled for `key` (already transposed; guessed from the first chord, then transposed, if not given). The words
    and every other line stay as they are."""
    from .theory import transpose_key
    if semis % 12 == 0:
        return text
    key = key or transpose_key(guess_key(text), semis)
    def one(ln: str) -> str:                     # a Windows line end (\r\n) stays as it was
        cr = ln.endswith("\r")
        return transpose_line(ln[:-1] if cr else ln, semis, key) + ("\r" if cr else "")
    return "\n".join(one(ln) for ln in text.split("\n"))


def merge(chords: list[tuple[int, str]], words: str) -> str:
    """The words with each chord put in at its column; the chords past the end of the words follow them, in order."""
    words = words.rstrip()

    def mark(name: str) -> str:
        return f"[{name}]" if chord(name) or name == "N.C." else f" ({name.strip('()')})"      # x2: text
    out = words
    for col, name in sorted((c for c in chords if c[0] < len(words)), reverse=True):
        out = out[:col] + mark(name) + out[col:]
    for _, name in sorted(c for c in chords if c[0] >= len(words)):
        out += " " + mark(name)
    return tidy(out)


def chord_line(chords: list[tuple[int, str]]) -> str:
    return tidy(" ".join(f"[{n}]" if not re.search(r"x|\d+\s?x", n, re.I) or chord(n) else f"({n.strip('()')})"
                         for _, n in chords))


def tidy(line: str) -> str:
    """Words as they are read: no held-syllable underscores (fa__cile), no runs of spaces."""
    line = re.sub(r"_+", "", line)
    return re.sub(r" {2,}", " ", line).strip()


def looks_like(text: str) -> bool:
    """Whether a text is written with chords over the words: some lines of chords, with words under most of them."""
    lines = [ln for ln in _lines(text) if ln.strip()]
    chord_lines = [i for i, ln in enumerate(lines) if chords_of(ln) is not None]
    if len(chord_lines) < 2:
        return False
    has_words = sum(1 for i in chord_lines if i + 1 < len(lines) and chords_of(lines[i + 1]) is None
                    and not label(lines[i + 1]))
    return has_words >= 1 and not any(re.search(r"\[[^\]\s]+\]", ln) for ln in lines[:200])     # ChordPro has brackets


def _lines(text: str) -> list[str]:
    return html.unescape(text.lstrip("﻿")).expandtabs(8).splitlines()


def to_chordpro(text: str, title: str = "", artist: str = "") -> str:
    """The ChordPro text of a song written with chords over the words."""
    lines = _lines(text)
    out = []
    # a heading on top (up to three lines with no chords before the first empty one): its first line is the title,
    # the others are printed as they are ({comment}), "Capo 2" is the capo
    top = next((n for n, ln in enumerate(lines) if not ln.strip()), len(lines))
    head = lines[:top]
    if head and top <= 3 and top < len(lines) and not any(chords_of(ln) is not None or label(ln) for ln in head):
        lines = lines[top:]
        first, *others = [ln.strip() for ln in head]
        if CAPO.fullmatch(first):
            others.insert(0, first)
        elif not title:
            title = first
        elif first.lower() != title.lower():
            others.insert(0, first)
        for ln in others:
            cap = CAPO.fullmatch(ln)
            out.append(f"{{capo: {cap.group(1)}}}" if cap else f"{{comment: {ln}}}")
    meta = ([f"{{title: {title}}}"] if title else []) + ([f"{{artist: {artist}}}"] if artist else [])
    out[:0] = meta
    if out:
        out.append("")
    opened, content, chorus_seen = "", False, False

    def close():
        nonlocal opened, content
        if opened:
            out.append(f"{{end_of_{opened}}}")
        opened, content = "", False

    i = 0
    while i < len(lines):
        line = lines[i]
        i += 1
        if not line.strip():
            if opened and content:
                close()
            out.append("")
            continue
        cap = CAPO.fullmatch(line.strip())
        if cap:
            out.append(f"{{capo: {cap.group(1)}}}")
            continue
        found = label(line) if chords_of(line) is None else None
        if found:
            kind, name, rest = found
            close()
            nxt = next((ln for ln in lines[i:] if ln.strip()), "")
            empty = not rest and (i >= len(lines) or not lines[i].strip() or label(nxt) is not None)
            if empty and kind == "chorus" and chorus_seen:
                out.append("{chorus}")
                continue
            if empty:
                out.append(f"{{comment: {name}}}")
                continue
            out.append(f"{{start_of_{kind}: {name}}}")
            opened, chorus_seen = kind, chorus_seen or kind == "chorus"
            if rest:
                out.append(chord_line(chords_of(rest)))
                content = True
            continue
        chords = chords_of(line)
        if chords is not None:
            under = lines[i] if i < len(lines) else ""
            if under.strip() and chords_of(under) is None and not label(under):
                out.append(merge(chords, under))
                i += 1
            else:
                out.append(chord_line(chords))
        else:
            out.append(tidy(line))
        content = True
    close()
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out).strip("\n")) + "\n"


def heading_title(text: str) -> str:
    """The title the heading on top gives, if there is one."""
    m = re.match(r"\{title: (.*)\}", to_chordpro(text))
    return m.group(1) if m else ""


def import_text(dest: Path, text: str, name: str = "") -> tuple[list[Path], int]:
    """Save the song as a .chs in `dest` (through ChordPro, in the lyrics view); `name` (the file's) is its title."""
    return chordpro.import_text(dest, to_chordpro(text), name)
