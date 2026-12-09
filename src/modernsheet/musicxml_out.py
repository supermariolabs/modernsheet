"""MusicXML export (SPEC §9f): a parsed Song → a partwise MusicXML 4.0 score with one part, as the song is shown
(transposed). Standard library only.

- Rows of chords: the chord symbols as <harmony> over rhythm slashes, one per beat (an eighth in x/8, a smaller one where
  a chord falls between beats), the lyrics under them; annotations as words, fermatas on their slash.
- Notated bars (MusicXML or notes written in the .chs): the notes, with figures, dots, ties, tuplets, beams, stacked
  notes and syllables; the chords over them as <harmony> before the note they fall on.
- Repeats and endings, double and final bar lines, Segno / Coda / To Coda / Fine / D.C. / D.S., section names as
  rehearsal marks, {text} lines as words, key and time changes, tempo, title and authors.
"""
from __future__ import annotations

import re
from datetime import date
from xml.sax.saxutils import escape

from .model import Bar, Song
from .musicxml import HARMONY_KINDS
from .theory import CHORD_RE, key_signature

DIV = 960                         # divisions per quarter: 64ths, triplets and quintuplets come out whole
TYPES = {4.0: "whole", 2.0: "half", 1.0: "quarter", 0.5: "eighth", 0.25: "16th", 0.125: "32nd", 0.0625: "64th"}
# chord qualities → MusicXML kind + degrees (the written quality also goes in the kind's text, which readers show)
SUFFIX_KIND = {s: k for k, s in HARMONY_KINDS.items() if k != "none" and s != "N.C."}
SPECIAL = {"7sus4": ("suspended-fourth", "add7"), "7sus2": ("suspended-second", "add7"), "6/9": ("major-sixth", "add9"),
           "69": ("major-sixth", "add9"), "9sus4": ("suspended-fourth", "add7add9")}
DEGREE_RE = re.compile(r"(add|b|#)?(\d+)")


def _degrees(rest: str) -> list[tuple[int, int, str]] | None:
    """ "b9#11" → [(9, -1, "add"), (11, 1, "add")] (value, alter, type); None if the rest is not made of degrees."""
    rest = rest.replace("(", "").replace(")", "").replace(",", "")
    out, at = [], 0
    for m in DEGREE_RE.finditer(rest):
        if m.start() != at:
            return None
        sign, value = m.group(1), int(m.group(2))
        alter = {"b": -1, "#": 1}.get(sign or "", 0)
        out.append((value, alter, "alter" if value == 5 and alter else "add"))
        at = m.end()
    return out if at == len(rest) else None


def kind_and_degrees(quality: str) -> tuple[str, list[tuple[int, int, str]]]:
    """A chord quality as MusicXML describes it: a kind and the degrees added or altered; "other" (shown by its text)
    when it cannot be: 7b9 → dominant + b9; 7sus4 → suspended-fourth + 7; 7alt → other."""
    if not quality:
        return "major", []
    if quality in SPECIAL:
        kind, rest = SPECIAL[quality]
        return kind, _degrees(rest) or []
    for suffix in sorted(SUFFIX_KIND, key=len, reverse=True):
        if quality.startswith(suffix):
            degrees = _degrees(quality[len(suffix):])
            if degrees is not None:
                return SUFFIX_KIND[suffix], degrees
    degrees = _degrees(quality)                       # add9, b5…: a major chord with degrees
    return ("major", degrees) if degrees else ("other", [])


MARK_WORDS = {"to_coda": "To Coda", "fine": "Fine", "dc": "D.C.", "ds": "D.S."}


def _alter(acc: str, tag: str) -> str:
    return {"#": f"<{tag}>1</{tag}>", "b": f"<{tag}>-1</{tag}>"}.get(acc, "")


def harmony_xml(chord: str, offset: float = 0.0) -> str:
    """A chord name as <harmony>: root, kind (its text = the quality as written), bass; N.C. for the stop."""
    off = f"<offset>{round(offset * DIV)}</offset>" if abs(offset) > 1e-9 else ""
    name = chord.strip().strip("()")
    if name in ("/", "N.C.", "NC"):
        return f'<harmony><root><root-step>C</root-step></root><kind text="N.C.">none</kind>{off}</harmony>'
    m = CHORD_RE.match(name)
    if not m:
        return ""
    root, quality, bass = m.group(1), m.group(2) or "", m.group(3)
    kind, degrees = kind_and_degrees(quality)
    xml = f"<harmony><root><root-step>{root[0]}</root-step>{_alter(root[1:], 'root-alter')}</root>"
    xml += f'<kind text="{escape(quality, {chr(34): "&quot;"})}">{kind}</kind>'
    if bass:
        xml += f"<bass><bass-step>{bass[0]}</bass-step>{_alter(bass[1:], 'bass-alter')}</bass>"
    for value, alter, dtype in degrees:
        xml += (f"<degree><degree-value>{value}</degree-value><degree-alter>{alter}</degree-alter>"
                f"<degree-type>{dtype}</degree-type></degree>")
    return xml + off + "</harmony>"


def _words(text: str, placement: str = "above") -> str:
    return (f'<direction placement="{placement}"><direction-type><words>{escape(text)}</words></direction-type>'
            "</direction>")


def _syllabic(lyrics: list[str]):
    """Syllables with their MusicXML syllabic: "so-" begins a word, the next one ends (or goes on with) it."""
    open_word = False
    for text in lyrics:
        if not text:
            yield "", ""
            continue
        goes_on = text.endswith("-")
        word = text.rstrip("-").strip()
        kind = ("middle" if goes_on else "end") if open_word else ("begin" if goes_on else "single")
        open_word = goes_on
        yield word, kind


def _lyric(text: str, kind: str) -> str:
    return f'<lyric number="1"><syllabic>{kind}</syllabic><text>{escape(text)}</text></lyric>' if text else ""


def _slash_pitch(key: str) -> str:
    """The pitch of a rhythm slash: the middle line (B4), with the key's own alteration so that no accidental shows."""
    fifths = key_signature(key)
    alter = -1 if fifths <= -1 else 1 if fifths >= 7 else 0
    return f"<pitch><step>B</step>{f'<alter>{alter}</alter>' if alter else ''}<octave>4</octave></pitch>"


def _slash_bar(bar: Bar, lyrics) -> str:
    """A bar of chords: one slash per beat (an eighth in x/8); a chord, annotation, lyric or fermata goes on the slash
    it falls on, a chord between two beats with its offset."""
    unit = 0.5 if bar.den == 8 else 1.0
    n = round(bar.beats / unit)
    if abs(n * unit - bar.beats) > 1e-6 or n < 1:          # a bar that the beat does not divide: one slash
        unit, n = bar.beats, 1
    out = []
    pitch = _slash_pitch(bar.key)
    for k in range(n):
        at = k * unit
        here = [e for e in bar.events if at - 1e-6 <= e.start < at + unit - 1e-6]
        words = [e.lyric.strip() for e in here if e.lyric.strip()]
        for e in here:
            if e.note:
                out.append(_words(e.note))
            if e.chord and not e.symbol:
                out.append(harmony_xml(e.chord, e.start - at))
        text, kind = ("", "")
        for _ in words:                                   # every syllable counts (the next word's begin/end)
            w, kd = next(lyrics)
            text, kind = (f"{text} {w}".strip(), kd if not text else "single")
        notations = "<notations><fermata/></notations>" if any(e.fermata for e in here) else ""
        dur = TYPES.get(unit)
        out.append(f"<note>{pitch}<duration>{round(unit * DIV)}</duration><voice>1</voice>"
                   f"{f'<type>{dur}</type>' if dur else ''}<stem>none</stem><notehead>slash</notehead>"
                   f"{notations}{_lyric(text, kind)}</note>")
    return "".join(out)


def _notes_bar(bar: Bar, syllables) -> str:
    """A notated bar: the notes, with the chords of the bar (bar.events) before the note each falls on."""
    out = []
    chords = [e for e in bar.events if (e.chord and not e.symbol) or e.note]
    stems = [n for n in bar.notation.notes if not n.chord]
    done = set()
    for n in bar.notation.notes:
        if not n.chord:
            for i, e in enumerate(chords):
                if i in done:
                    continue
                nxt = next((s.start for s in stems if s.start > n.start + 1e-6), bar.beats)
                if n.start - 1e-6 <= e.start < nxt - 1e-6:          # on this note, or between it and the next one
                    if e.note:
                        out.append(_words(e.note))
                    if e.chord and not e.symbol:
                        out.append(harmony_xml(e.chord, e.start - n.start))
                    done.add(i)
        # a placeholder `_` is a rest that is not printed (print-object="no"), as notation programs write one
        xml = ('<note print-object="no">' if n.placeholder else "<note>") + ("<chord/>" if n.chord else "")
        if n.step is None:
            xml += '<rest measure="yes"/>' if n.measure_rest else "<rest/>"
        else:
            xml += f"<pitch><step>{n.step}</step>{f'<alter>{n.alter}</alter>' if n.alter else ''}" \
                   f"<octave>{n.octave}</octave></pitch>"
        xml += f"<duration>{max(1, round(n.dur * DIV))}</duration>"
        xml += ('<tie type="stop"/>' if n.tie_stop else "") + ('<tie type="start"/>' if n.tie_start else "")
        xml += "<voice>1</voice>"
        if n.type and not n.measure_rest:
            xml += f"<type>{n.type}</type>" + "<dot/>" * n.dots
        if n.tuplet:
            xml += (f"<time-modification><actual-notes>{n.tuplet[0]}</actual-notes>"
                    f"<normal-notes>{n.tuplet[1]}</normal-notes></time-modification>")
        for k in sorted(n.beams):
            xml += f'<beam number="{k}">{n.beams[k]}</beam>'
        marks = ('<tied type="stop"/>' if n.tie_stop else "") + ('<tied type="start"/>' if n.tie_start else "")
        marks += '<tuplet type="start"/>' if n.tuplet_start else ""
        marks += '<tuplet type="stop"/>' if n.tuplet_stop else ""
        if marks:
            xml += f"<notations>{marks}</notations>"
        if (n.step is not None or n.placeholder) and not n.chord:      # a placeholder can hold a syllable
            text, kind = next(syllables) if n.lyric else ("", "")
            xml += _lyric(text, kind)
        out.append(xml + "</note>")
    return "".join(out)


def _numbers(label: str) -> str:
    """ "1." → "1"; "1., 2." → "1, 2" (an ending's number attribute)."""
    return ", ".join(re.findall(r"\d+", label or "")) or "1"


def to_musicxml(song: Song, software: str = "Modern Sheet") -> str:
    """The song as a MusicXML document (a string)."""
    meta = song.meta
    title = meta.get("title", "") or "Untitled"
    bars = song.bars
    # the lyrics in order, so that a word split over two notes gets its begin / end
    words = []
    for b in bars:
        if b.notation:
            words += [n.lyric for n in b.notation.notes if (n.step is not None or n.placeholder) and not n.chord
                      and n.lyric]
        else:
            words += [e.lyric.strip() for e in b.events if e.lyric.strip()]
    syll = iter(_syllabic(words))
    head = ['<?xml version="1.0" encoding="UTF-8"?>',
            '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 4.0 Partwise//EN" '
            '"http://www.musicxml.org/dtds/partwise.dtd">',
            '<score-partwise version="4.0">',
            f"<work><work-title>{escape(title)}</work-title></work>"]
    creators = "".join(f'<creator type="{kind}">{escape(meta[key])}</creator>'
                       for key, kind in (("composer", "composer"), ("artist", "artist")) if meta.get(key))
    head.append(f"<identification>{creators}<encoding><software>{escape(software)}</software>"
                f"<encoding-date>{date.today().isoformat()}</encoding-date></encoding></identification>")
    if meta.get("subtitle"):
        head.append(f'<credit page="1"><credit-type>subtitle</credit-type><credit-words>{escape(meta["subtitle"])}'
                    "</credit-words></credit>")
    head.append(f'<part-list><score-part id="P1"><part-name>{escape(title)}</part-name></score-part></part-list>')
    head.append('<part id="P1">')
    firsts = {id(s.bars[0]): s for s in song.sections if s.bars}
    out = []
    ending = None                                   # the number of the ending being drawn
    prev = None
    for i, b in enumerate(bars):
        m = [f'<measure number="{i + 1}">']
        attrs = ""
        if i == 0:
            attrs += f"<divisions>{DIV}</divisions>"
        if i == 0 or b.key_change or (prev and b.key != prev.key):
            minor = b.key.endswith("m") and not b.key.endswith("dim")
            attrs += f"<key><fifths>{key_signature(b.key)}</fifths><mode>{'minor' if minor else 'major'}</mode></key>"
        if i == 0 or b.time_change or (prev and (b.num, b.den) != (prev.num, prev.den)):
            attrs += f"<time><beats>{b.num}</beats><beat-type>{b.den}</beat-type></time>"
        if i == 0:
            attrs += "<clef><sign>G</sign><line>2</line></clef>"
        if attrs:
            m.append(f"<attributes>{attrs}</attributes>")
        left = ""
        if b.repeat_start:
            left += '<bar-style>heavy-light</bar-style><repeat direction="forward"/>'
        if b.volta:
            ending = _numbers(b.volta)
            left += f'<ending number="{ending}" type="start">{escape(b.volta.strip())}</ending>'
        if left:
            m.append(f'<barline location="left">{left}</barline>')
        sec = firsts.get(id(b))
        if sec is not None and sec.label and not sec.untitled:
            m.append(f'<direction placement="above"><direction-type><rehearsal>{escape(sec.label)}</rehearsal>'
                     "</direction-type></direction>")
        if i == 0 and str(meta.get("tempo", "")).strip().isdigit():
            bpm = meta["tempo"].strip() if isinstance(meta["tempo"], str) else str(meta["tempo"])
            m.append('<direction placement="above"><direction-type><metronome><beat-unit>quarter</beat-unit>'
                     f'<per-minute>{bpm}</per-minute></metronome></direction-type><sound tempo="{bpm}"/></direction>')
        for t in b.text_before:
            m.append(_words(t))
        for mark in b.marks_start:
            tag = "segno" if mark == "segno" else "coda"
            m.append(f'<direction placement="above"><direction-type><{tag}/></direction-type>'
                     f'<sound {tag}="{tag}"/></direction>')
        m.append(_notes_bar(b, syll) if b.notation else _slash_bar(b, syll))
        for kind, text in b.marks_end:
            m.append(_words(" ".join(x for x in (MARK_WORDS.get(kind, kind), text) if x)))
        right = ""
        last = i == len(bars) - 1
        if b.repeat_end:
            right += "<bar-style>light-heavy</bar-style>"
        elif b.double_after or last:
            right += f"<bar-style>{'light-heavy' if last and not b.double_after else 'light-light'}</bar-style>"
        if b.volta_end and ending:
            right += f'<ending number="{ending}" type="{"stop" if b.volta_end == "hook" else "discontinue"}"/>'
            ending = None
        if b.repeat_end:
            times = f' times="{b.repeat_end}"' if b.repeat_end > 2 else ""
            right += f'<repeat direction="backward"{times}/>'
        if right:
            m.append(f'<barline location="right">{right}</barline>')
        m.append("</measure>")
        out.append("".join(m))
        prev = b
    return "\n".join(head + out + ["</part>", "</score-partwise>", ""])
