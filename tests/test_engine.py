"""Regression tests — Engine: examples, layout, PDF and screen output, transposition, navigation and rhythm
marks, bar widths and row spacing. Run with `pytest` from the project folder."""
import pytest
import os
import sys

from modernsheet import layout, parse
from modernsheet.fonts import registry
from modernsheet.layout import DEFAULT_LABEL_COLOR, Layout, hex_rgb, layout_class
from modernsheet.pdf import pdf_bytes
from modernsheet.screen import screen_ops
from modernsheet.theory import transpose_chord

from helpers import EX, OPTIONS, SONGS, csm_song, load, nokey


@pytest.mark.parametrize("path", SONGS, ids=lambda p: p.stem)
def test_examples_parse_without_warnings(path):
    song = load(path)
    assert song.sections and song.bars
    assert song.warnings == []


@pytest.mark.parametrize("opts", OPTIONS)
@pytest.mark.parametrize("path", SONGS, ids=lambda p: p.stem)
def test_layout_and_pdf(path, opts):
    dl = layout(load(path), **opts)
    assert dl.pages and all(dl.pages)
    assert pdf_bytes(dl).startswith(b"%PDF")


@pytest.mark.parametrize("path", SONGS, ids=lambda p: p.stem)
def test_screen_ops_stay_on_page(path):
    dl = layout(load(path))
    m = registry("realbook")
    w, h = dl.page_size
    for i in range(len(dl.pages)):
        for op in screen_ops(dl, i, 1.0, m):
            if op[0] == "line":
                assert -1 <= op[1] <= w + 1 and -1 <= op[2] <= h + 1


def test_flet_shapes_build():
    flet = pytest.importorskip("flet")  # noqa: F841
    from modernsheet.flet_view import page_shapes
    path = EX / "019_note_da_musicxml.chs"
    dl = layout(load(path))
    shapes = page_shapes(dl, 0, registry("realbook"), 1.5)
    assert len(shapes) > 100


def test_transpose_octave_is_identity():
    for ch in ["C7", "Bbmaj7", "F#m7b5", "Em7/D", "Ab13"]:
        assert transpose_chord(ch, 12, "C") == ch


def test_transposed_song_has_no_warnings():
    song = load(EX / "019_note_da_musicxml.chs", transpose=-2)
    assert song.warnings == []
    assert song.meta["key"] == "Eb"


# ---- navigation marks (segno, coda, D.C./D.S., Fine) and free text lines
NAV = """{title: N}
{start_of_verse: A}
{text: Prima volta piano}
{segno}
| [C] | [F] {to_coda} | [G] |
[Am] [Dm] {fine} [E7] {coda} [A]
| [C] | {ds: al Coda}
{text: Poi alla Coda}
{end_of_verse}
"""


def test_navigation_marks_go_on_the_right_bars():
    song = parse(NAV)
    assert nokey(song) == []
    b = song.bars
    assert b[0].marks_start == ["segno"] and b[0].text_before == ["Prima volta piano"]
    assert b[1].marks_end == [("to_coda", "")]                       # written inside the bar
    assert b[4].marks_end == [("fine", "")] and b[4].double_after     # implicit line: after Dm; Fine = ||
    assert b[6].marks_start == ["coda"]                               # implicit line: before A
    assert b[7].marks_end == [("ds", "al Coda")]                      # right after a bar line: the bar before
    assert song.sections[0].text_after == ["Poi alla Coda"]
    # a {text} between rows starts a new row
    two = parse("{start_of_verse}\n| [C] | [F] |\n{text: x}\n| [G] |\n{end_of_verse}\n")
    assert two.bars[2].text_before == ["x"] and two.bars[2].break_before


def test_navigation_marks_warnings_and_references():
    song = parse("{fine}\n{text: fuori}\n{start_of_verse: A}\n| [C] |\n{segno}\n{end_of_verse}\n")
    assert any("before any bar" in w for w in song.warnings)
    assert any("outside a section" in w for w in song.warnings)
    assert any("no bar follows" in w for w in song.warnings)
    ref = parse("{start_of_verse: A}\n{text: t}\n{segno}\n| [C] {to_coda} |\n{end_of_verse}\n{ref: A}\n")
    copy = ref.sections[1].bars[0]                                    # signs and notes stay with the original
    assert not (copy.marks_start or copy.marks_end or copy.text_before)


@pytest.mark.parametrize("theme", ["realbook", "clean"])
def test_navigation_marks_and_text_are_drawn(theme):
    dl = layout(parse(NAV), theme=theme)
    texts = [op[3] for page in dl.pages for op in page if op[0] == "text"]
    for s in ("To Coda", "Fine", "D.S. al Coda", "Prima volta piano", "Poi alla Coda"):
        assert any(s in t for t in texts), s
    assert "" in texts and texts.count("") == 2          # segno; coda sign + To Coda ⊕
    plain = layout(parse(NAV.replace("{segno}\n", "").replace("{to_coda}", "").replace("{fine}", "")
                         .replace("{coda}", "").replace("{ds: al Coda}", "")), theme=theme)
    ys = lambda d: sorted(op[2] for op in d.pages[0] if op[0] == "text" and op[3] == "C")
    assert ys(dl)[0] < ys(plain)[0]                                   # the mark lane makes room


def test_csm_navigation_and_text_lines():
    conv, song = csm_song("= A\n- piano\n$ C D o E fine\n= B\nF G D.S. al coda con rep.\n= Coda\nO A B\n")
    b = song.bars
    assert b[0].marks_start == ["segno"] and b[1].marks_end == [("to_coda", "")]
    assert b[2].marks_end == [("fine", "")] and b[4].marks_end == [("ds", "al Coda con rep.")]
    assert b[5].marks_start == ["coda"] and b[0].text_before == ["piano"]
    assert "{segno}" in conv.chs and "{text: piano}" in conv.chs and not conv.notes


def test_signs_sit_lower_in_rows_without_lyrics():
    def gap(src):                     # segno baseline above the chord baseline of the same row
        dl = layout(parse("{start_of_verse}\n{segno}\n" + src + "\n{end_of_verse}\n"))
        ops = [op for op in dl.pages[0] if op[0] == "text"]
        segno = next(op for op in ops if op[3] == "")
        chord = next(op for op in ops if op[3] == "C")
        return segno[2] - chord[2]
    bare, sung, volta = gap("| [C] | [F] |"), gap("| [C]la la | [F]la |"), gap("| [C] | {volta: 1} [F] :|")
    assert bare < sung - 10 and bare < volta - 10        # lowered only when nothing else is above the staff
    assert bare > 8                                      # but still above the staff


# ---- rhythm marks and optional chords (inside the chord brackets)
def test_chord_marks_are_parsed_and_transposed():
    song = parse("{key: C}\n{start_of_verse}\n| [<C] [(F)] | [C~] | [C,,, fermata] | [<<(G7):3 diamond] [C?] |\n"
                 "[Am~] [(Dm7~)]\n| [C <>] [C tie] | [<(G7?)] |\n{end_of_verse}\n", transpose=2)
    assert song.warnings == []
    ev = [e for b in song.bars for e in b.events if e.chord]
    mk = lambda e: (e.chord, e.optional, e.push, e.tie, e.strokes, e.fermata, e.diamond)
    assert mk(ev[0]) == ("D", False, 1, False, 0, False, False)
    assert mk(ev[1]) == ("G", True, 0, False, 0, False, False)
    assert mk(ev[2]) == ("D", False, 0, True, 0, False, False)
    assert mk(ev[3]) == ("D", False, 0, False, 3, True, False)
    assert mk(ev[4]) == ("A7", True, 2, False, 0, False, True) and ev[4].dur == 3
    assert mk(ev[5]) == ("D", True, 0, False, 0, False, False)
    assert ev[6].tie and ev[7].tie and ev[7].optional and ev[7].chord == "Em7"     # implicit line, ~ inside ( )
    assert ev[8].diamond and ev[9].tie and mk(ev[10]) == ("A7", True, 1, False, 0, False, False)
    bad = parse("{start_of_verse}\n| [C foo] | [<<<C] |\n{end_of_verse}\n").warnings
    assert any("unknown chord mark 'foo'" in w for w in bad) and any("at most two" in w for w in bad)


@pytest.mark.parametrize("theme", ["realbook", "clean"])
def test_chord_marks_are_drawn(theme):
    src = ("{start_of_verse}\n| [<C] [(F)] | [G7,,,] | [C fermata] | [Am diamond] |\n"
           "| [Dm~] | [G7] | [C~] | [C~] |\n| [F] |\n{end_of_verse}\n")
    dl = layout(parse(src), theme=theme)
    texts = [op[3] for page in dl.pages for op in page if op[0] == "text"]
    assert "<" in texts and "(" in texts and ")" in texts
    assert texts.count("") == 3 and "" in texts and "" in texts      # slashes, fermata, diamond
    paths = sum(1 for page in dl.pages for op in page if op[0] == "path")
    plain = layout(parse(src.replace("~", "")), theme=theme)
    assert paths - sum(1 for page in plain.pages for op in page if op[0] == "path") == 4   # 2 ties + carried one twice


def test_csm_rhythm_marks_and_optional_chords():
    conv, song = csm_song("<C <<F_G,, Am^ Dm7fermata Em7<> A7? ^\nG6 [G_D+7] G6")
    ev = [e for b in song.bars for e in b.events if e.chord]
    assert ev[0].push == 1 and ev[1].push == 2 and ev[3].tie
    # G,, (two strokes on the site) is the chord and a [/] for each stroke in format v2 (SPEC §2.14)
    g = next(b for b in song.bars if any(e.chord == "G" for e in b.events))
    assert [e.symbol for e in g.events if e.chord is None] == ["/", "/"]
    assert ev[4].fermata and ev[5].diamond and ev[6].optional and ev[6].tie        # lone ^ ties the last chord
    assert [e.optional for e in ev[7:11]] == [False, True, True, False]            # [ … ] group
    assert not conv.notes


# ---- bar width per section ({bar_width} inside a section overrides the song's / the app's)
def _row_widths(song, **opts):
    from modernsheet.layout import Layout
    lay = Layout(song, **opts)
    lay.plan()
    out = {}
    for sec, rows, bpl in lay.layout:
        lay.bar_width = lay.section_mode(sec)
        x = lay.st.margin + (lay.max_prefix if lay.bar_width == "uniform" else lay.prefix_width(rows[0], False))
        out[sec.label] = (lay.bar_width, [lay.bar_widths(r, bpl, x) for r in rows])
    return out


def test_bar_width_per_section():
    src = ("{key: C}\n{start_of_verse: A}\n| [C] | [F] | [G] |\n{end_of_verse}\n"
           "{start_of_chorus: B}\n{bar_width: fit}\n| [C] | [F] | [G] | [C] |\n{end_of_chorus}\n"
           "{start_of_bridge: C}\n| [C] | [F] |\n{end_of_bridge}\n{ref: B}\n")
    s = parse(src)
    assert s.warnings == [] and "bar_width" not in s.meta
    assert [sec.bar_width for sec in s.sections] == [None, "fit", None, "fit"]     # the {ref} keeps it
    w = _row_widths(s)                                                            # app option: uniform
    mode_a, (a,) = w["A"][0], w["A"][1]
    assert mode_a == "uniform" and len({round(x, 3) for x in a}) == 1
    assert w["C"][0] == "uniform" and round(w["C"][1][0][0], 3) == round(a[0], 3)  # same grid as A
    mode_b, (b,) = w["B"][0], w["B"][1]
    assert mode_b == "fit" and sum(b) > 4 * a[0] + 10                             # a full row fills the width
    # the song header and the app option set the rest; a section still wins
    s = parse("{bar_width: fit}\n" + src.replace("{bar_width: fit}", "{bar_width: uniform}"))
    assert {k: v[0] for k, v in _row_widths(s, bar_width="uniform").items()} == {"A": "fit", "B": "uniform",
                                                                                   "C": "fit"}
    assert {k: v[0] for k, v in _row_widths(parse(src), bar_width="fit").items()} == {"A": "fit", "B": "fit",
                                                                                       "C": "fit"}
    assert "expected uniform or fit" in parse("{start_of_verse}\n{bar_width: wide}\n| [C] |\n{end_of_verse}\n").warnings[0]


def test_fit_rows_wrap_only_when_needed():
    """Fit mode: one crowded bar does not push the 4th bar to a new line when the others have room,
    a row closed for lack of room spans the whole width, no bar is narrower than it needs."""
    from modernsheet.layout import Layout
    src = ("{key: C}\n{start_of_verse: A}\n| [Bm7b5:1.5] [E7:2.5] | [Am] [%] [Am/G] | [F] [/] | |\n"
           "| [Cmaj7] [Am7] [Dm7] [G7] | [Em7] [A7] [Dm7] [G7] | [Cmaj7] [C7] [Fmaj7] [Fm6] | [Em7] [A7] [Dm7] [G7] |\n"
           "{end_of_verse}\n")
    for theme in ("realbook", "clean"):
        lay = Layout(parse(src), theme=theme, bar_width="fit")
        lay.plan()
        (sec, rows, bpl), = lay.layout
        assert len(rows[0]) == 4                                    # was 3 + 1 in the clean theme
        for i, r in enumerate(rows):
            x = lay.st.margin + lay.prefix_width(r, i == 0)
            w = lay.bar_widths(r, bpl, x)
            assert all(wi >= lay.bar_need(b, j == 0) - 0.5 for j, (b, wi) in enumerate(zip(r, w)))
            if i < len(rows) - 1:                                   # every row but the last reaches the margin
                assert abs(x + sum(w) - (lay.page_w - lay.st.margin)) < 0.5


# ---- space between rows: app option, a song's {row_spacing} wins
def test_row_spacing():
    from modernsheet.layout import Layout
    from modernsheet.model import row_spacing_factor
    assert [row_spacing_factor(v) for v in ("compact", "normal", "wide", "extra", "120%", "1,5", "0.4", "x")] == \
           [0.75, 1.0, 1.3, 1.6, 1.2, 1.5, None, None]
    body = "{start_of_verse}\n| [C] | [F] |\n| [G] | [C] |\n{end_of_verse}\n"

    def height(src, **opts):
        lay = Layout(parse(src), **opts)
        lay.plan()
        return lay.row_height(lay.layout[0][1][0])
    normal = height(body)
    gap = Layout(parse(body)).st.row_height - 20 - Layout(parse(body)).STAFF_H
    assert abs(height(body, row_spacing="wide") - (normal + 0.3 * gap)) < 1e-6         # the app option
    assert abs(height(body, row_spacing="compact") - (normal - 0.25 * gap)) < 1e-6
    assert abs(height("{row_spacing: 150%}\n" + body, row_spacing="compact") - (normal + 0.5 * gap)) < 1e-6
    assert height("{row_spacing: 120%}\n" + body) > normal
    s = parse("{row_spacing: huge}\n" + body)
    assert "row_spacing 'huge'" in s.warnings[0] and "row_spacing" not in s.meta
    # the page gets longer with more space: a long song needs more pages
    long = "{start_of_verse}\n" + "| [C] | [F] | [G] | [C] |\n" * 40 + "{end_of_verse}\n"
    assert len(layout(parse(long), row_spacing="extra").pages) > len(layout(parse(long), row_spacing="compact").pages)


def test_chord_annotations():
    song = parse('{start_of_verse}\n| [A "1°"] [Bm:2 "ad  lib.." fermata] | [<(C)~ "opz"] | [% "again"] |\n'
                 '| [G "piano"]la la |\n{end_of_verse}\n')
    assert nokey(song) == []
    ev = [e for b in song.bars for e in b.events]
    assert [e.note for e in ev[:3]] == ["1°", "ad lib..", "opz"] and ev[1].fermata and ev[2].tie and ev[2].optional
    assert ev[3].chord is None and ev[3].note == "again"
    dl = layout(song)
    texts = [op for op in dl.pages[0] if op[0] == "text"]
    y = {op[3]: op[2] for op in texts}
    assert {"ad lib..", "opz", "again", "piano"} <= set(y) and "1" in y    # "°" comes from the music font
    assert y["piano"] > y["la la"]                       # over the lyrics in a row that has them


def test_later_ending_longer_than_the_first_keeps_its_staff():
    song = parse("{start_of_verse}\n|: [C] | [Em] | [Am] | [D] |\n{volta: 1} [D] | [C] :|\n"
                 "{volta: 2} [D] | [C] [D7] | [G] |\n{end_of_verse}\n")           # 2nd ending: 3 bars, 1st: 2
    dl = layout(song)
    lines = [op for op in dl.pages[0] if op[0] == "line" and op[2] == op[4]]          # horizontal staff lines
    bars = [op for op in dl.pages[0] if op[0] == "text" and op[3] == "G"]
    last_g = max(bars, key=lambda op: (-op[2], op[1]))                                # the 2nd ending's last G
    under = [l for l in lines if min(l[1], l[3]) <= last_g[1] + 5 <= max(l[1], l[3]) and abs(l[2] - last_g[2]) < 20]
    assert len(under) >= 5                                                            # all five staff lines


@pytest.mark.parametrize("theme", ["realbook", "clean"])
def test_key_change_is_spelled_under_the_staff(theme):
    src = "{key: C}\n{start_of_verse}\n| [C] | [G7] || {key: Db} [Db] | [Gb] |\n{key: F#m}\n| [F#m] | [C#7] |\n{end_of_verse}\n"
    labels = lambda text: [op for op in layout(parse(text), theme=theme).pages[0]
                           if op[0] == "text" and op[3].startswith("Key ")]
    keys = labels(src)
    assert [op[3][:5] for op in keys] == ["Key C", "Key D", "Key F"]   # header, mid-row change, change at a row start
    ops = [op for op in layout(parse(src), theme=theme).pages[0] if op[0] == "text"]
    db = next(op for op in ops if op[3] == "D" and op[2] < 700)          # the Db chord of the first row
    assert keys[1][2] < db[2] - 10                                       # under the staff
    plain = src.replace("{key: Db} ", "").replace("{key: F#m}\n", "")
    assert len(labels(plain)) == 1                                       # no change: only the header


def test_key_and_time_changes_in_a_song_without_header(tmp_path):
    """Once a bar exists, {key} and {time} are changes even if the song has no header (before 0.44.1
    the first one became the song's key or time, and the change was not drawn)."""
    s = parse("{start_of_verse: V}\n| [G7] || {key: Db} [Db] | [Gb] |\n| [Gm7] | {time: 2/4} [C7] | {time: 4/4} [F7] |\n"
              "{end_of_verse}\n")
    assert nokey(s) == [] and (s.meta["key"], s.meta["time"]) == ("C", "4/4")
    assert [(b.key, b.key_change, b.prev_key) for b in s.bars[:2]] == [("C", False, None), ("Db", True, "C")]
    assert s.bars[0].double_after                                   # double bar before the new key
    assert [((b.num, b.den), b.time_change) for b in s.bars[4:]] == [((2, 4), True), ((4, 4), True)]
    # the header still works as before, also inside the first section before any bar
    s = parse("{start_of_verse: V}\n{key: F}\n{time: 3/4}\n| [F] |\n{end_of_verse}\n")
    assert (s.meta["key"], s.meta["time"]) == ("F", "3/4") and not s.bars[0].key_change and not s.bars[0].time_change
    # a MusicXML in another time after the first bars: a time change, too
    (tmp_path / "w.musicxml").write_text(
        '<score-partwise><part-list><score-part id="P1"><part-name>M</part-name></score-part></part-list>'
        '<part id="P1"><measure number="1"><attributes><divisions>1</divisions><key><fifths>0</fifths></key>'
        '<time><beats>3</beats><beat-type>4</beat-type></time></attributes><note><rest measure="yes"/>'
        '<duration>3</duration></note></measure></part></score-partwise>', encoding="utf-8")
    s = parse("{start_of_intro}\n| [C] |\n{musicxml: w.musicxml}\n{end_of_intro}\n", base_dir=tmp_path)
    assert nokey(s) == [] and s.meta["time"] == "4/4" and ((s.bars[1].num, s.bars[1].den), s.bars[1].time_change) == ((3, 4), True)


def test_reference_shown_under_another_label():
    """{ref: Label = New label}: the copy shows the new label, keeps the original's colour (also a
    section_colors entry keyed by the original label), is transposed and repeated as usual."""
    s = parse("{key: G}\n{section_colors: Ritornello=#ff9900}\n{start_of_chorus: Ritornello}\n| [G] | [C] |\n"
              "{end_of_chorus}\n{key: A}\n{ref: Ritornello x2 = Ritornello finale | tutti insieme}\n{ref: chorus}\n"
              "{ref: Ritornello =}\n")
    assert s.warnings == []
    orig, renamed, by_kind, empty = s.sections
    assert (renamed.label, renamed.ref_label, renamed.times, renamed.note) == ("Ritornello finale", "Ritornello", 2,
                                                                                 "tutti insieme")
    assert [e.chord for b in renamed.bars for e in b.events] == ["A", "D", "A", "D"]
    assert by_kind.label == "Ritornello" and empty.label == "Ritornello"          # no new label: the original's
    from modernsheet.layout import Layout
    lay = Layout(s)
    assert {lay.label_color(sec) for sec in s.sections} == {(1.0, 0.6, 0.0)}
    assert "Strofa finale" in str(layout(load(EX / "024_stile_clean.chs")).pages)   # the example shows it


def test_reference_straight_to_one_ending():
    """{ref: Label volta N}: one pass through the section straight to its ending N, without the repeat,
    the other endings or the brackets; repeats outside the endings stay; no such ending: a warning."""
    src = ("{start_of_chorus: Rit}\n|: [C] | [D] |\n{volta: 1} [E] :|\n{volta: 2} [F] | [G] || {volta_end}\n| [A] |\n{end_of_chorus}\n"
           "{start_of_verse: V}\n|: [C] :|\n{end_of_verse}\n")
    s = parse(src + "{ref: Rit $volta 2 = Finale | dritti}\n{ref: Rit x2 $volta 1}\n{ref: V $volta 2}\n")
    rit, verse, fin, twice, whole = s.sections
    assert [[e.chord for e in b.events] for b in fin.bars] == [["C"], ["D"], ["F"], ["G"], ["A"]]
    assert (fin.label, fin.note) == ("Finale", "dritti")
    assert not any(b.repeat_start or b.repeat_end or b.volta or b.volta_end for b in fin.bars)
    assert [[e.chord for e in b.events] for b in twice.bars] == [["C"], ["D"], ["E"], ["A"]] * 2   # bars after the endings too
    assert nokey(s) == ["line 12: ref: section 'V' has no ending 2: copied whole"]
    assert whole.bars[0].repeat_start and whole.bars[0].repeat_end == 2
    assert [b.volta for b in rit.bars if b.volta] == ["1.", "2."]          # the original is untouched
    ex = load(EX / "009_ripetizioni_e_volte.chs")
    assert nokey(ex) == [] and any(sec.label == "Ultimo ritornello" for sec in ex.sections)


def test_reference_of_a_section_with_its_own_key():
    """A {key} inside a section, before its music, is the section's key: a {ref} later transposes from
    it (until 0.45.0 it transposed from the key before the section: A + 4 semitones gave Db, not B)."""
    s = parse("{key: G}\n{start_of_verse: V}\n| [G] | [D] |\n{end_of_verse}\n"
              "{start_of_chorus: Chorus}\n{key: A}\n| [A] | [E/G#] | [F#m] |\n{end_of_chorus}\n"
              "{key: B}\n{ref: Chorus}\n{ref: V}\n")
    assert s.warnings == []
    chorus, ref, verse = s.sections[1], s.sections[2], s.sections[3]
    assert chorus.key == "A"
    assert [e.chord for b in ref.bars for e in b.events] == ["B", "F#/A#", "G#m"]
    assert ref.bars[0].key == "B" and [e.chord for b in verse.bars for e in b.events] == ["B", "F#"]


def test_reference_once_without_repeats():
    """{ref: Label $once}: the section without repeats, each repeated part once; at a group of endings
    the last one (the way out), or ending N with `volta N`; combines with xN and = label."""
    src = ("{start_of_intro: I}\n|: [G] | [C] :| x3\n{end_of_intro}\n"
           "{start_of_chorus: Rit}\n|: [C] | [D] |\n{volta: 1} [E] :|\n{volta: 2} [F] || {volta_end}\n| [A] |\n|: [B] :|\n"
           "{end_of_chorus}\n")
    s = parse(src + "{ref: I $once}\n{ref: Rit $once = Fine | piano}\n{ref: Rit $once $volta 1}\n{ref: Rit x2 $once}\n"
                    "{ref: Rit $volta 3 $once}\n")
    chords = lambda sec: [e.chord for b in sec.bars for e in b.events]
    intro, rit, i1, fin, v1, twice, missing = s.sections
    assert chords(i1) == ["G", "C"] and chords(fin) == ["C", "D", "F", "A", "B"]
    assert (fin.label, fin.note) == ("Fine", "piano")
    assert not any(b.repeat_start or b.repeat_end or b.volta or b.volta_end for sec in (i1, fin, v1, twice) for b in sec.bars)
    assert chords(v1) == ["C", "D", "E", "A", "B"] and chords(twice) == chords(fin) * 2
    assert chords(missing) == chords(fin)
    assert nokey(s) == ["line 15: ref: section 'Rit' has no ending 3: the last ending of each repeat"]
    assert intro.bars[0].repeat_start and intro.bars[-1].repeat_end == 3      # the originals are untouched
    ex = load(EX / "009_ripetizioni_e_volte.chs")
    assert nokey(ex) == [] and any(sec.label == "Chiusura" for sec in ex.sections)


def test_short_reference_is_just_the_box():
    """{ref: Label $short}: a section with no bars (only its box: label, xN, note); in another key the box
    says it, and the key change is drawn on the next bar written."""
    s = parse("{key: G}\n{start_of_chorus: Rit}\n|: [G] | [C] :|\n{end_of_chorus}\n"
              "{ref: Rit x2 $short | tutti}\n{key: A}\n{ref: Rit $short = Fine}\n{start_of_outro: O}\n| [A] |\n{end_of_outro}\n")
    assert s.warnings == []
    _, same, other, outro = s.sections
    assert (same.short, same.bars, same.times, same.note, same.ref_key) == (True, [], 2, "tutti", "")
    assert (other.label, other.ref_key, other.bars) == ("Fine", "A", [])
    assert outro.bars[0].key_change and outro.bars[0].prev_key == "G"
    texts = [op[3] for op in layout(s).pages[0] if op[0] == "text"]
    assert "[R] Rit  x2" in texts and "tutti" in texts and "Key A" in texts and "reprise" not in " ".join(texts)
    ex = load(EX / "005_tempi_e_tonalita.chs")
    assert ex.warnings == [] and any(sec.short and sec.ref_key == "Eb" for sec in ex.sections)


def test_reference_options_with_dollar():
    """$volta N, $once, $short are the options of a {ref}; without the $ the words belong to the section's
    name, so a section called "Prima volta 2" (or "Coro once") is referenced by its name."""
    src = ("{start_of_chorus: Rit}\n|: [C] | [D] |\n{volta: 1} [E] :|\n{volta: 2} [F] ||\n{end_of_chorus}\n"
           "{start_of_verse: Prima volta 2}\n| [G] |\n{end_of_verse}\n")
    s = parse(src + "{ref: Rit $volta 2}\n{ref: Rit x2 $once = Fine | piano}\n{ref: Rit $short}\n"
                    "{ref: Prima volta 2}\n{ref: Prima volta 2 $short}\n{ref: Rit once}\n")
    chords = lambda sec: [e.chord for b in sec.bars for e in b.events]
    v2, once, short, named, named_short = s.sections[2:]
    assert chords(v2) == ["C", "D", "F"]
    assert chords(once) == ["C", "D", "F"] * 2 and (once.label, once.note) == ("Fine", "piano")
    assert short.short and short.bars == []
    assert named.label == "Prima volta 2" and chords(named) == ["G"]
    assert named_short.short and named_short.label == "Prima volta 2"
    assert nokey(s) == ["line 14: ref: 'once' is an old syntax, now written with $: {ref: Rit $once}"]
    s = parse(src + "{ref: Rit x2 volta 2 short}\n{ref: Nessuna once}\n{ref: Rit once = Fine | piano}\n")
    assert nokey(s) == ["line 9: ref: 'volta 2', 'short' is an old syntax, now written with $: "
                          "{ref: Rit x2 $volta 2 $short}",
                          "line 10: ref: section 'Nessuna once' not found (only earlier sections can be referenced)",
                          "line 11: ref: 'once' is an old syntax, now written with $: {ref: Rit $once = Fine | piano}"]


def test_text_and_option_ambiguities():
    """A {ref} whose whole text is a section's name refers to it even if the name looks like options
    ("Strofa x2", "Do = La", "A | B"); a line of text with no chord and no bar line gives a warning
    instead of disappearing."""
    s = parse("{start_of_verse: Strofa x2}\n| [C] |\n{end_of_verse}\n{start_of_bridge: Do = La}\n| [D] |\n"
              "{end_of_bridge}\n{start_of_chorus: A | B}\n| [E] |\n{end_of_chorus}\n"
              "{ref: Strofa x2}\n{ref: Do = La}\n{ref: A | B}\n{ref: Strofa x2 x2}\n")
    assert nokey(s) == []
    refs = [sec for sec in s.sections if sec.is_ref]
    assert [(r.label, r.times, [e.chord for b in r.bars for e in b.events]) for r in refs] == [
        ("Strofa x2", 1, ["C"]), ("Do = La", 1, ["D"]), ("A | B", 1, ["E"]), ("Strofa x2", 2, ["C", "C"])]
    s = parse("{start_of_verse: V}\n| [C]Prima |\nsolo testo senza accordi\n{end_of_verse}\n")
    assert nokey(s) == ["line 3: text without chords or bar lines: ignored (a line of text in the sheet: {text: …})"]


def test_repeat_end_glued_to_lyrics_is_text():
    """`:|` ends a repeat at the start of a line or after a space, a chord, a bar line or a directive;
    glued to a word the colon is lyrics ("Dico:|" = "Dico:" and a bar line)."""
    s = parse("{start_of_verse: V}\n| [C]Dico:| [G]sì |\n|: [C] | [G]:|\n|: [F] | [G] {fine}:|\n| [A] |\n:| x3\n"
              "{end_of_verse}\n")
    assert nokey(s) == []
    b = s.bars
    assert (b[0].events[0].lyric, b[0].repeat_end, len(b)) == ("Dico:", 0, 7)
    assert b[3].repeat_end == 2                              # [G]:| right after a chord
    assert b[5].repeat_end == 2                              # right after a directive
    assert b[6].repeat_end == 3                              # at the start of a line


def test_comment_is_printed_like_chordpro():
    """{comment: …} and {c: …} print a line of text, as in ChordPro (same as {text}); hidden notes are #."""
    s = parse("{start_of_verse: V}\n{c: Solo chitarra}\n# nascosto\n| [C] |\n{comment: Tutti}\n| [G] |\n{end_of_verse}\n")
    assert nokey(s) == [] and [b.text_before for b in s.bars] == [["Solo chitarra"], ["Tutti"]]
    texts = [op[3] for op in layout(s).pages[0] if op[0] == "text"]
    assert "Solo chitarra" in texts and "Tutti" in texts and not any("nascosto" in t for t in texts)


def test_layout_directives_between_sections_hold_from_there_on():
    """Between sections {bar_width}, {notation} and {bars_per_line} hold for the sections that follow;
    inside a section only for it; song-wide directives after the first section warn."""
    s = parse("{start_of_verse: A}\n| [C] |\n{end_of_verse}\n{bar_width: fit}\n{notation: tab}\n{bars_per_line: 2}\n"
              "{start_of_verse: B}\n| [C] |\n{end_of_verse}\n{start_of_chorus: C}\n{bar_width: uniform}\n| [C] |\n"
              "{end_of_chorus}\n{start_of_outro: D}\n| [C] |\n{end_of_outro}\n{tempo: 90}\n")
    assert [(x.label, x.bar_width, x.notation, x.bars_per_line) for x in s.sections] == [
        ("A", None, None, None), ("B", "fit", "tab", 2), ("C", "uniform", "tab", 2), ("D", "fit", "tab", 2)]
    assert "bar_width" not in s.meta and "notation" not in s.meta and s.meta["tempo"] == "90"
    assert nokey(s) == ["line 17: {tempo} applies to the whole song: write it in the header, before the first section"]


def test_durations_count_notes_of_the_denominator():
    """[C:n] counts notes of the time signature's denominator: quarters in 4/4, eighths in 6/8 and 7/8,
    halves in 2/2; chords without a duration share the rest in steps of half such a note."""
    def durs(time, row):
        s = parse(f"{{time: {time}}}\n{{start_of_verse: V}}\n{row}\n{{end_of_verse}}\n")
        assert nokey(s) == []
        return [(e.chord, e.dur) for b in s.bars for e in b.events]    # in quarters
    assert durs("4/4", "| [C:3] [G] |") == [("C", 3.0), ("G", 1.0)]
    assert durs("6/8", "| [C:3] [G:3] |") == [("C", 1.5), ("G", 1.5)]
    assert durs("6/8", "| [C:4] [G] |") == [("C", 2.0), ("G", 1.0)]
    assert durs("7/8", "| [C:4] [G:3] |") == [("C", 2.0), ("G", 1.5)]
    assert durs("2/2", "| [C:1] [G:1] |") == [("C", 2.0), ("G", 2.0)]
    assert durs("2/2", "| [C] [G] [D] |") == [("C", 1.0), ("G", 1.0), ("D", 2.0)]
    s = parse("{time: 6/8}\n{start_of_verse: V}\n| [C:7] |\n{end_of_verse}\n")
    assert nokey(s) and "bar too long" in nokey(s)[0]


def test_ending_goes_on_past_the_end_of_the_line():
    """An ending closes at :|, at the next {volta}, at {volta_end} or at the end of the section, never at
    the end of a line of the file: a long ending can take several lines."""
    s = parse("{start_of_chorus: R}\n|: [C] | [D] |\n{volta: 1} [E] :|\n{volta: 2} [F] | [G] |\n| [A] | [B] |\n"
              "| [C] || {volta_end}\n| [D] |\n{end_of_chorus}\n")
    assert nokey(s) == []
    b = s.bars
    assert [x.volta for x in b] == [None, None, "1.", "2.", None, None, None, None, None]
    assert b[7].volta_end == "open" and all(x.volta_end is None for x in b[3:7])   # 2nd ending: F G A B C
    assert b[8].events[0].chord == "D"                        # after {volta_end}: outside the ending


def test_backslash_escapes(tmp_path):
    r"""\| \[ \] \{ \} \" \\ \# write the character itself in lyrics, {text}/{c}, annotations, names and
    the header; the editor colours them as text; the library card shows the plain title."""
    src = ('{title: Brano \\{demo\\}}\n{start_of_verse: Strofa \\| 1}\n{c: Ritornello \\{x2\\}}\n'
           '| [C]lei \\| lui | [G]\\[parlato\\] | [A "\\"forte\\""]\\#1 | [D]C:\\\\x |\n{end_of_verse}\n{ref: Strofa \\| 1}\n')
    s = parse(src)
    assert nokey(s) == [] and s.meta["title"] == "Brano {demo}"
    assert [x.label for x in s.sections] == ["Strofa | 1", "Strofa | 1"]
    assert s.bars[0].text_before == ["Ritornello {x2}"]
    assert [(e.lyric, e.note) for e in s.sections[0].bars[0].events + s.sections[0].bars[1].events
            + s.sections[0].bars[2].events + s.sections[0].bars[3].events] == [
        ("lei | lui", ""), ("[parlato]", ""), ("#1", '"forte"'), ("C:\\x", "")]
    from modernsheet import syntax, library
    toks = syntax.tokens(src)
    assert "".join(t for _, t in toks) == src and ("bar", "|") not in [t for t in toks if "lei" in t[1]]
    assert any(k == "text" and "lei \\| lui" in t for k, t in toks)
    f = tmp_path / "a.chs"
    f.write_text(src, encoding="utf-8")
    assert library.read_info(f).title == "Brano {demo}"


def test_volta_end_takes_hook_only():
    """{volta_end} takes hook or nothing (English keywords only); closed/chiusa still close it, with a warning."""
    def last(v):
        s = parse(f"{{start_of_verse: V}}\n{{volta: 1}} [C] | {{volta_end{v}}}\n{{end_of_verse}}\n")
        return s.bars[0].volta_end, nokey(s)
    assert last("") == ("open", []) and last(": hook") == ("hook", [])
    assert last(": chiusa") == ("hook", ["line 2: volta_end 'chiusa': write {volta_end: hook}"])
    assert last(": boh")[0] == "open" and "expected hook" in last(": boh")[1][0]


def test_equivalent_chord_spellings_are_drawn_alike():
    """Chord qualities are written freely and drawn one way: Maj7/M7/ma7/Δ = maj7, -/min/mi = m, ø = m7b5,
    °/o = dim, + = aug; standard or jazz symbols; transposition and the file are untouched."""
    from modernsheet.theory import normalize_quality
    cases = {"Maj7": "maj7", "M7": "maj7", "ma7": "maj7", "Δ": "maj7", "Δ9": "maj9", "M": "", "-": "m",
             "-7": "m7", "min7": "m7", "mi7": "m7", "ø": "m7b5", "ø7": "m7b5", "-7b5": "m7b5", "°7": "dim7",
             "o7": "dim7", "+": "aug", "+7": "aug7", "madd9": "madd9", "m(maj7)": "m(maj7)", "7#9": "7#9", "sus4": "sus4"}
    assert {q: normalize_quality(q) for q in cases} == cases
    row = lambda chords: "{start_of_verse: V}\n| " + " | ".join(f"[{c}]" for c in chords) + " |\n{end_of_verse}\n"
    written = ["CMaj7", "F#-", "Bmin7", "Dø", "G+", "Eb°7", "AΔ", "Cmadd9"]
    standard = ["Cmaj7", "F#m", "Bm7", "Dm7b5", "Gaug", "Ebdim7", "Amaj7", "Cmadd9"]
    texts = lambda src, **o: [op[3:6] for op in layout(parse(src), **o).pages[0] if op[0] == "text"]
    for opts in ({}, {"chord_symbols": "jazz"}, {"theme": "clean"}):
        assert texts(row(written), **opts) == texts(row(standard), **opts)
    assert [e.chord for b in parse(row(written)).bars for e in b.events] == written   # the song keeps them as written


def test_italian_note_names_are_display_only():
    """note_names = italian draws roots, basses and keys as Do Re Mi (with ♯/♭, quality untouched, jazz too);
    the song keeps the letters and the default stays letters."""
    src = ("{key: Bb}\n{start_of_verse: V}\n| [F#m7/C#] | [Bbmaj7] | [G] | [N.C.] |\n{end_of_verse}\n"
           "{start_of_chorus: R}\n{key: Em}\n| [B7] |\n{end_of_chorus}\n")
    texts = lambda **o: [op[3] for op in layout(parse(src), **o).pages[0] if op[0] == "text"]
    it, en = texts(note_names="italian"), texts()
    for s in ("Fa", "♯", "m", "7", "/Do", "Si", "♭", "maj7", "Sol", "N.C.", "Key Si♭", "Key Mim"):
        assert s in it, s
    assert "Key B♭" in en and "/C" in en and "Fa" not in en and "Key Em" in en
    jazz = texts(note_names="italian", chord_symbols="jazz")
    assert "Si" in jazz and "maj7" not in jazz and jazz != it      # Δ (a music-font glyph in realbook)
    assert [e.chord for b in parse(src).bars for e in b.events][:2] == ["F#m7/C#", "Bbmaj7"]
    from modernsheet.settings import Settings
    assert Settings().note_names == "letters" and Settings().layout_options()["note_names"] == "letters"
    assert Settings.from_json('{"note_names": "italian"}').note_names == "italian"
    assert Settings.from_json('{"note_names": "greek"}').note_names == "letters"


def test_section_directive_after_chords_on_the_same_line():
    """`[C] {end_of_verse}` (and with bar lines): the bars read before the directive belong to the
    section it ends; the parser used to stop with an error (0.55)."""
    for text, bars in [("{start_of_verse}\n| [C] |\n[C] {end_of_verse}\n", [2]),
                       ("{start_of_verse}\n[C] {end_of_verse}\n", [1]),
                       ("{start_of_verse}\n| [C] [D] {end_of_verse}\n", [1]),
                       ("{start_of_verse}\n[C] {end_of_verse} {start_of_chorus} [D]\n{end_of_chorus}\n", [1, 1]),
                       ("{start_of_verse}\n| [C] | [D] {end_of_verse} {start_of_chorus} [E] |\n{end_of_chorus}\n", [2, 1])]:
        song = parse(text)
        assert nokey(song) == [] and [len(s.bars) for s in song.sections] == bars, text


def test_layout_records_where_notes_and_bars_are():
    """DisplayList.hits: a box per bar and per stem (note, notes on one stem, rest), for the note editor."""
    from modernsheet import parse
    from modernsheet.layout import FragmentLayout
    from modernsheet.screen import screen_hits
    song = parse("{start_of_verse}\n{start_of_notes}\n| C D <E G> R | [F] |\n{end_of_notes}\n{end_of_verse}\n")
    dl = FragmentLayout(song, width=400).run()
    assert len(dl.pages) == 1
    bars = [h for h in dl.hits if h[1] == "bar"]
    notes = [h for h in dl.hits if h[1] == "note"]
    assert [h[2] for h in bars] == [0, 1]
    assert [(h[2], h[3]) for h in notes] == [(0, 0), (0, 1), (0, 2), (0, 3)]
    xs = [h[4] for h in notes]
    assert xs == sorted(xs) and bars[0][4] < xs[0] and notes[-1][6] < bars[1][4]
    _, _, _, x, y, w, h = screen_hits(dl, 0, 2.0)[0]
    assert w > 0 and h > 0 and y >= 0


def test_layout_records_where_chords_are():
    """DisplayList.hits: a box per chord event of a bar of chords (none for a bar without chords)."""
    from modernsheet import parse
    from modernsheet.layout import FragmentLayout
    song = parse("{start_of_verse}\n| [C] [G7 fermata] | | [%:2] [F:2] |\n{end_of_verse}\n")
    dl = FragmentLayout(song, width=400).run()
    chords = [(h[2], h[3]) for h in dl.hits if h[1] == "chord"]
    assert chords == [(0, 0), (0, 1), (2, 0), (2, 1)]
    boxes = [h for h in dl.hits if h[1] == "chord"]
    assert boxes[0][4] < boxes[1][4] and boxes[0][6] > boxes[0][4]


def test_fragment_layout_draws_a_window_of_rows():
    """The editors' pages: only the rows asked for are drawn (and take room); all rows are counted."""
    from modernsheet import parse
    from modernsheet.layout import FragmentLayout
    song = parse("{start_of_verse}\n" + "| [C] | [F] | [G] | [C] |\n" * 5 + "{end_of_verse}\n")
    whole = FragmentLayout(song, width=500, bars_per_line=4).run()
    lay = FragmentLayout(song, width=500, bars_per_line=4, rows=(2, 2))
    dl = lay.run()
    assert lay.row_count == 5 and lay.bar_rows[0] == 0 and lay.bar_rows[19] == 4
    assert sorted({h[2] for h in dl.hits if h[1] == "bar"}) == list(range(8, 16))
    assert len(dl.pages[0]) < len(whole.pages[0])
    heights = set()
    for first in (0, 2, 4):                          # every page knows the tallest page: the editors keep it
        lay = FragmentLayout(song, width=500, bars_per_line=4, rows=(first, 2))
        lay.run()
        assert lay.used <= lay.max_used
        heights.add(round(lay.max_used, 3))
    assert len(heights) == 1


def test_layout_sizes():
    """Bigger staff, chords, lyrics and annotations: larger glyphs and taller rows, never overlapping rows."""
    from modernsheet import layout, parse
    src = (EX / "025_tutto_insieme.chs").read_text(encoding="utf-8")
    sizes = {}
    for k in (80, 100, 140):
        dl = layout(parse(src, base_dir=EX), staff_size=k, chord_size=k, lyric_size=k, note_size=k)
        chords = [op[5] for page in dl.pages for op in page if op[0] == "text" and op[3] in ("A", "B", "C", "D", "E", "F", "G")]
        bars = [h for h in dl.hits if h[1] == "bar"]
        sizes[k] = (max(chords), len(dl.pages), bars[0][7] - bars[0][5])
    assert sizes[80][0] < sizes[100][0] < sizes[140][0]          # chord symbols
    assert sizes[80][2] < sizes[100][2] < sizes[140][2]          # staff height
    assert sizes[140][1] >= sizes[100][1] >= sizes[80][1]        # pages


def test_song_view_sizes():
    """{staff_size} {chord_size} {lyric_size} {note_size}: the song's sizes win over the options (preferences),
    view_force (the Aspect panel) wins over the song; invalid values warn."""
    from modernsheet import layout, parse
    from modernsheet.layout import Layout
    body = "{start_of_verse}\n| [C] | [G] |\n{end_of_verse}\n"
    s = parse("{staff_size: 120%}\n{chord_size: 1.3}\n{lyric_size: 90}\n{note_size: 400%}\n" + body)
    assert (s.meta["staff_size"], s.meta["chord_size"], s.meta["lyric_size"]) == (120, 130, 90)
    assert "note_size" not in s.meta and len(nokey(s)) == 1 and "note_size" in nokey(s)[0]
    base = Layout(parse(body)).th.chord_size
    assert Layout(s, chord_size=100).th.chord_size == base * 1.3              # the song's
    assert Layout(s, chord_size=80, view_force=True).th.chord_size == base * 0.8   # the panel's
    assert Layout(parse(body), chord_size=80).th.chord_size == base * 0.8     # the preferences'
    wide = parse("{row_spacing: wide}\n" + body)
    assert Layout(wide, row_spacing="normal").row_spacing == 1.3
    assert Layout(wide, row_spacing="normal", view_force=True).row_spacing == 1.0


def test_long_section_label_wraps():
    """A section label wider than the page goes on over more lines inside the page; a short one keeps its height."""
    from modernsheet import parse as _parse
    from modernsheet.layout import Layout as _Layout
    long = " + ".join(["A (una riga piuttosto lunga)"] * 6)
    song = _parse(f"{{format: v1}}\n{{title: T}}\n{{start_of_part: {long}}}\n{{end_of_part}}\n"
                  "{start_of_part: B}\n| [C] |\n{end_of_part}\n")
    for theme in ("realbook", "clean"):
        lay = _Layout(song, theme=theme)
        lay.run()
        lines, _, _ = lay.header_lines(song.sections[0])
        room = lay.page_w - 2 * lay.st.margin
        assert len(lines) > 1 and " ".join(lines) == long
        assert all(lay.text_width(ln, lay.th.label, lay.th.label_size) + 14 <= room for ln in lines)
        assert lay.header_height(song.sections[0]) > lay.header_height(song.sections[1]) == lay.st.section_height


def _fit_song(rows):
    from modernsheet import parse as _parse
    return _parse("{format: v1}\n{title: T}\n{start_of_verse: A}\n" + "| [C] | [F] | [G7] | [C] |\n" * rows + "{end_of_verse}\n")


def _texts(dl):
    return [o for p in dl.pages for o in p if o[0] == "text"]


def test_page_fit_one():
    """page_fit "one": the whole song on one page, everything shrunk by the same factor, never enlarged; what does
    not fit even at the smallest scale keeps its pages, with a warning."""
    from modernsheet import layout as _layout
    assert _layout(_fit_song(4), page_fit="one") == _layout(_fit_song(4))          # already one page: untouched
    full, one = _layout(_fit_song(24)), _layout(_fit_song(24), page_fit="one")
    w, h = full.page_size
    assert len(full.pages) > 1 and len(one.pages) == 1 and one.page_size == (w, h)
    k = max(o[5] for o in _texts(one)) / max(o[5] for o in _texts(full))
    assert 0.25 <= k < 1
    assert abs(min(o[5] for o in _texts(one)) / min(o[5] for o in _texts(full)) - k) < 1e-6   # all by the same factor
    assert all(0 <= o[1] <= w and 0 <= o[2] <= h for o in _texts(one))
    assert all(hit[0] == 0 and 0 <= hit[4] <= w and 0 <= hit[5] <= h for hit in one.hits)
    long = _layout(_fit_song(900), page_fit="one")
    assert len(long.pages) > 1 and [x for x in long.warnings if "page fit" in x] == ["page fit: the song is too long for one page"]


def test_page_fit_two():
    """page_fit "two": landscape sheets with two pages side by side, as many as needed (4 pages: 2 sheets), always
    at the same scale; the editor's hits follow the pages."""
    from modernsheet import layout as _layout
    for rows in (4, 24, 40, 60):
        full, two = _layout(_fit_song(rows)), _layout(_fit_song(rows), page_fit="two")
        w, h = full.page_size
        assert two.page_size == (h, w) and len(two.pages) == (len(full.pages) + 1) // 2
        k = h / 2 / w
        assert [round(o[5] * k, 6) for o in _texts(full)] == [round(o[5], 6) for o in _texts(two)]
        for (n, *_, x0, y0, x1, y1), (m, *_, a0, b0, a1, b1) in zip(full.hits, two.hits):
            assert m == n // 2 and abs(a0 - (x0 * k + n % 2 * h / 2)) < 1e-6 and abs(b1 - y1 * k) < 0.1      # A4 is not exactly 1:√2
    assert len(full.pages) >= 4 and len(two.pages) >= 2                            # a long song takes more sheets
    assert _layout(_fit_song(4), page_fit="two", paper="Letter").page_size == (792.0, 612.0)


def test_sections_without_bars_share_a_line():
    """Titles without bars and short {ref}s go side by side while there is room; {br} before one starts a new line, and
    a section with bars or text always has its own."""
    from modernsheet import layout as _layout, parse as _parse

    def boxes(body, **opts):
        song = _parse("{format: v1}\n{title: T}\n{start_of_part: A}\n| [C] |\n{end_of_part}\n" + body)
        assert nokey(song) == []
        dl = _layout(song, **opts)
        w = dl.page_size[0]
        found = {}
        for op in (o for p in dl.pages for o in p):
            name = op[3].removeprefix("[R] ") if op[0] == "text" else ""
            if name in ("A", "B", "C", "D"):
                found.setdefault(name, []).append((op[1], op[2]))
                assert 0 < op[1] < w
        return found

    def empty(n):
        return f"{{start_of_part: {n}}}\n{{end_of_part}}\n"
    for theme in ("realbook", "clean"):
        f = boxes(empty("B") + empty("D"), theme=theme)
        assert f["B"][0][1] == f["D"][0][1] and f["D"][0][0] > f["B"][0][0]
        f = boxes(empty("B") + "{br}\n" + empty("D"), theme=theme)
        assert f["D"][0][1] < f["B"][0][1] and f["D"][0][0] == f["B"][0][0]
        f = boxes("{ref: A $short}\n{ref: A $short}\n{br}\n{ref: A $short}\n" + empty("B"), theme=theme)
        (_, (x1, y1), (x2, y2), (x3, y3)) = f["A"]
        assert y1 == y2 and x2 > x1 and y3 < y2 and x3 == x1 and f["B"][0][1] == y3
        f = boxes(empty("B") + "{start_of_part: D}\n{text: note}\n{end_of_part}\n", theme=theme)
        assert f["D"][0][1] < f["B"][0][1]
    ys = [op[2] for p in _layout(_parse("{format: v1}\n{title: T}\n" + empty("Una sezione") * 30)).pages for op in p
          if op[0] == "text" and op[3] == "Una sezione"]
    assert 1 < len(set(ys)) < 30                                    # they wrap at the margin


def test_annotations_are_highlighted():
    """An annotation has a hand-made yellow stroke under it: irregular, around the whole text, the same at every drawing
    and different from one annotation to the next; nothing is highlighted without annotations."""
    from modernsheet import layout as _layout, parse as _parse
    from modernsheet.layout import Layout as _Layout
    yellow = (_Layout.HIGHLIGHT, _Layout.HIGHLIGHT_DENSE)

    def draw(body, **opts):
        ops = _layout(_parse("{format: v1}\n{title: T}\n{start_of_verse: A}\n" + body + "\n{end_of_verse}\n"), **opts).pages[0]
        return ops, [(i, o) for i, o in enumerate(ops) if o[0] == "path" and o[2] in yellow]

    def points(op):
        return [(s[k], s[k + 1]) for s in op[1] for k in range(1, len(s), 2)]
    assert draw("| [C] | [F] |")[1] == []
    body = '| [C "piano"] | [F "piano"] | [% "tutti"] | [G] |'
    for opts in ({}, {"theme": "clean"}, {"note_size": 180}):
        ops, strokes = draw(body, **opts)
        assert len(strokes) == 6 and draw(body, **opts)[0] == ops                # two passes each, always the same
        texts = [(i, o) for i, o in enumerate(ops) if o[0] == "text" and o[3] in ("piano", "tutti")]
        assert len(texts) == 3
        for n, (ti, t) in enumerate(texts):
            i, stroke = strokes[2 * n]
            xs, ys = zip(*points(stroke))
            assert i < strokes[2 * n + 1][0] < ti                                # under the text
            assert min(xs) < t[1] and min(ys) < t[2] and max(ys) > t[2] + t[5] * 0.6
            assert len({round(y, 3) for y in ys}) > 4                            # not a rectangle
        shape = [[(round(x - t[1], 3), round(y - t[2], 3)) for x, y in points(strokes[2 * n][1])] for n, (_, t) in enumerate(texts[:2])]
        assert shape[0] != shape[1]                                              # the same word, another stroke


def test_text_before_the_first_chord_without_bar_lines():
    """"La [G]luna": the text before the first chord goes with it, as between bar lines; the whole line, chords included,
    used to be dropped. A line with no chord at all is still reported."""
    s = parse("{start_of_verse: A}\nLa [G]luna di car[Em]ta\nE can[C]to\nsolo parole\n{end_of_verse}\n")
    assert [(b.events[0].chord, b.events[0].lyric) for b in s.bars] == [("G", "La luna di car"), ("Em", "ta"), ("C", "E canto")]
    assert len(nokey(s)) == 1 and nokey(s)[0].startswith("line 4: text without chords")


def test_lyrics_view():
    """The lyrics view: every chord over its own syllable, words kept in lines, {ref} repeated in the key in force,
    sections, tabs as typed; {view: lyrics} makes it the song's own view, the option wins over it."""
    from modernsheet import layout as _layout, parse as _parse
    head = "{view: lyrics}\n{title: T}\n{key: G}\n"
    s = _parse(head + "La [G]luna di car[Em]ta\nsolo parole\n\naltra [C]riga\n{start_of_chorus}\nE can[C]to\n{end_of_chorus}\n"
               "{start_of_tab}\ne|--0--|\n{end_of_tab}\n{key: A}\n{ref: Chorus}\n{c: fine}\n")
    assert s.warnings == []
    assert [(x.kind, x.untitled) for x in s.sections] == [("verse", True), ("chorus", False), ("tab", False), ("chorus", False), ("verse", True)]
    assert [ln.kind for ln in s.sections[0].lines] == ["music", "music", "blank", "music"]
    assert s.sections[3].lines[0].segs[1].event.chord == "D"                    # the chorus, a tone up
    auto, lead, lyrics = _layout(s), _layout(s, view="lead"), _layout(s, view="lyrics")
    assert auto.pages == lyrics.pages != lead.pages
    at = {}
    for op in auto.pages[0]:
        if op[0] == "text":
            at.setdefault(op[3], (op[1], op[2]))
    assert at["luna"][0] == at["G"][0] and at["G"][1] > at["luna"][1] and at["La"][0] < at["G"][0]
    assert at["ta"][0] == at["E"][0] > at["car"][0]         # the E of Em, in the middle of "carta"
    assert "solo" in at and "parole" in at and "fine" in at and "Verse" not in at and "Chorus" in at
    plain = _parse("{title: T}\n{start_of_verse}\nsolo parole\n{end_of_verse}\n")
    assert len(plain.warnings) == 1                                              # without {view} it is still reported
    assert "view 'x'" in _parse("{view: x}\n").warnings[0]
    song = _parse(head + "\n".join("[G]parole " * 40 for _ in range(30)))
    for opts in ({}, {"theme": "clean"}, {"page_fit": "one"}, {"page_fit": "two"}, {"lyric_size": 180}):
        dl = _layout(song, **opts)
        w = dl.page_size[0]
        for page in dl.pages:
            assert all(0 < op[1] < w for op in page if op[0] == "text")          # long lines wrap inside the page
    assert len(_layout(song, page_fit="one").pages) == 1


@pytest.mark.parametrize("path", sorted(EX.glob("*.chs")), ids=lambda p: p.stem)
def test_lyrics_view_of_every_example(path):
    """Every song can be read as words and chords: no chord of the source is lost."""
    s = parse(path.read_text(encoding="utf-8"), base_dir=EX)
    from modernsheet import layout as _layout
    assert _layout(s, view="lyrics").pages[0]
    for sec in s.sections:
        if not sec.is_ref:
            there = [g.event.chord for ln in sec.lines for g in ln.segs if g.event is not None and g.event.chord]
            bars = [e.chord for b in sec.bars for e in b.events if e.chord]
            assert there == bars


@pytest.mark.parametrize("path", sorted(EX.glob("*.chs")), ids=lambda p: p.stem)
def test_lyrics_view_ignores_staff_options(path):
    """The options the app hides in the lyrics view really change nothing there."""
    from modernsheet import layout as _layout
    s = parse(path.read_text(encoding="utf-8"), base_dir=EX)
    base = _layout(s, view="lyrics", view_force=True).pages
    for opts in ({"bar_width": "fit"}, {"notation": "tab", "notation_force": True}, {"staff_size": 150}):
        assert _layout(s, view="lyrics", view_force=True, **opts).pages == base


def test_lyrics_view_in_two_columns():
    """{columns: 2} or the option: the header across the page, the song down the left column, then the right one."""
    from modernsheet import parse, layout
    verses = "\n\n".join(f"{{start_of_verse: Strofa {n}}}\n" + "\n".join(
        f"[G]Riga {n}.{k} delle [C]parole [D]scritte" for k in range(8)) + "\n{end_of_verse}" for n in range(1, 9))
    text = "{title: Lungo}\n{view: lyrics}\n\n" + verses
    one, two = layout(parse(text)), layout(parse(text), columns="2")
    assert len(two.pages) < len(one.pages)
    assert layout(parse(text.replace("{view: lyrics}", "{view: lyrics}\n{columns: 2}"))).pages == two.pages
    assert layout(parse(text.replace("{view: lyrics}", "{view: lyrics}\n{columns: 2}")), columns="1").pages == one.pages
    w = two.page_size[0]
    words = [o for o in two.pages[0] if o[0] == "text" and o[3].startswith("Riga")]
    left, right = [o for o in words if o[1] < w / 2], [o for o in words if o[1] > w / 2]
    assert left and right and min(o[1] for o in right) > w / 2 + 5
    assert max(o[1] for o in left) < w / 2                          # each line stays in its column
    title = next(o for o in two.pages[0] if o[0] == "text" and o[3] == "Lungo")
    assert title[1] < w / 4                                         # the header as on one column
    rule = [o for o in two.pages[0] if o[0] == "line" and abs(o[1] - w / 2) < 1 and o[1] == o[3]]
    assert rule                                                     # the hairline between the columns
    footer = next(o for o in two.pages[0] if o[0] == "text" and o[3].startswith("Lungo - p."))
    assert abs(footer[1] + layout_width(footer) / 2 - w / 2) < 30   # centred on the page
    assert layout(parse(text + "\n"), columns="2", page_fit="one").pages     # with the pages options too
    lead = layout(parse(text.replace("{view: lyrics}", "{view: lead}")), columns="2")          # the lead sheet too:
    alone = layout(parse(text.replace("{view: lyrics}", "{view: lead}")))                     # its pages side by side
    assert lead.page_size == alone.page_size and len(lead.pages) <= (len(alone.pages) + 1) // 2
    bad = parse(text.replace("{view: lyrics}", "{view: lyrics}\n{columns: 3}"))
    assert any("columns '3'" in w for w in bad.warnings)


def layout_width(op):
    from modernsheet import fonts
    return fonts.registry("realbook").stringWidth(op[3], op[4], op[5])


def test_chordpro_columns_kept():
    from modernsheet import chordpro
    chs = chordpro.convert("{title: X}\n{columns: 2}\n[G]Ciao\n")[0].chs
    assert "{columns: 2}" in chs
    assert "{columns: 2}" not in chordpro.convert("{title: X}\n{columns: 3}\n[G]Ciao\n")[0].chs


def test_lyrics_view_without_chords():
    """{chords: hide} or the option, for singers: the words, whole again, with the annotations over them; chords-only
    lines, signs, tablatures and a lone (x2) go; a section with no words keeps its box."""
    from modernsheet import parse, layout
    text = ("{title: T}\n{view: lyrics}\n\n{start_of_intro: Intro}\n[G] [C] [D] (x2)\n{end_of_intro}\n\n"
            "{start_of_verse: Strofa}\nLa [G]luna di car[Em]ta [D \"piano\"]sul mare\n|: [C]notte :|\n{end_of_verse}\n\n"
            "{start_of_tab: Riff}\ne|--3--|\n{end_of_tab}\n")

    def words(dl):
        return [o[3] for p in dl.pages for o in p if o[0] == "text"]
    shown, hidden = words(layout(parse(text))), words(layout(parse(text), chords="hide"))
    assert "Em" in "".join(shown) and "e|--3--|" not in hidden
    assert not any(w in hidden for w in ("G", "C", "D", "Em", "(x2)", ":|", "e"))
    assert "piano" in hidden                                                    # the annotation stays, without its D
    hl = layout(parse(text), chords="hide").pages[0]
    piano = next(o for o in hl if o[0] == "text" and o[3] == "piano")
    sul = next(o for o in hl if o[0] == "text" and o[3].startswith("sul"))
    assert abs(piano[1] - sul[1]) < 1 and piano[2] > sul[2]                    # over its syllable
    assert any(o[0] == "path" for o in hl)                                     # with its highlighter
    assert "carta" in hidden and "La" in hidden and "Intro" in hidden and "Riff" in hidden   # boxes stay
    assert words(layout(parse(text.replace("{view: lyrics}", "{view: lyrics}\n{chords: hide}")))) == hidden
    assert words(layout(parse(text.replace("{view: lyrics}", "{view: lyrics}\n{chords: hide}")), chords="show")) == shown
    assert layout(parse(text.replace("{view: lyrics}", "{view: lead}")), chords="hide").pages == \
        layout(parse(text.replace("{view: lyrics}", "{view: lead}"))).pages          # the lead sheet keeps its chords
    assert any("chords 'no'" in w for w in parse("{chords: no}\n").warnings)


def test_theme_fonts():
    """Each style has its fonts (SPEC §4.1): {font}, the option; a font of the other style is the style's own; the
    glyphs a font lacks come from MS Hand; no Reserved Font Name of the original fonts is left (OFL, FONTLOG.txt)."""
    import io
    from pathlib import Path
    from fontTools.ttLib import TTFont
    from modernsheet import fonts, layout, parse, render_pdf
    assert fonts.font_choice("realbook", "brush") == "brush" and fonts.font_choice("realbook", "engraved") == "hand"
    assert fonts.font_choice("clean", "") == "sans" and fonts.font_choice("clean", "engraved") == "engraved"
    text = ("{title: T}\n{key: F}\n{tempo: 100}\n\n{start_of_verse}\n| [Fmaj7]la | [Bbm7b5] | [/] |\n"
            "{start_of_notes}\n| [C] C4 D E F |\n{end_of_notes}\n{end_of_verse}\n")
    faces = {}
    for theme, font in (("realbook", "hand"), ("realbook", "brush"), ("clean", "sans"), ("clean", "engraved"),
                        ("clean", "legible")):
        dl = layout(parse(text), theme=theme, font=font, chord_symbols="jazz")
        faces[font] = {o[4] for o in dl.pages[0] if o[0] == "text"}
        assert set(dl.fonts) >= faces[font] and not parse(text).warnings
        out = io.BytesIO()
        render_pdf(parse(text), out, theme=theme, font=font)
        assert not any(w in out.getvalue() for w in (b"Petaluma", b"MuseJazz", b"Leland", b"Edwin"))
    assert {"Brush", "BrushText"} <= faces["brush"] and "HandScript" not in faces["brush"]
    assert "Hand" in faces["brush"]                                            # the jazz triangle MS Brush lacks
    assert {"Engraved", "Serif", "SerifB"} <= faces["engraved"]
    assert {"Legible", "LegibleB"} <= faces["legible"] and "Sans" not in faces["legible"]
    assert layout(parse(text.replace("{tempo: 100}", "{tempo: 100}\n{font: brush}"))).pages == \
        layout(parse(text), font="brush").pages
    assert any("font 'comic'" in w for w in parse("{font: comic}\n").warnings)
    for name, file in fonts.FONT_FILES.items():
        path = next(d / file for d in fonts.FONT_DIRS if (d / file).exists())
        if file.startswith("MS"):
            names = TTFont(str(path))["name"]
            for rec in names.names:
                if rec.nameID not in (0, 7, 13, 14):
                    assert not any(w in rec.toUnicode() for w in ("Petaluma", "MuseJazz", "Leland", "Edwin")), (file, rec.nameID)
    assert not list((Path(fonts.FONT_DIRS[0])).glob("Petaluma*.ttf"))


def test_annotation_alone():
    """["---"]: an annotation with no chord, as [% "---"], with no warning; in sung lyrics too (SPEC §2.4b)."""
    song = parse('{title: X}\n{start_of_verse: A}\n| C | ["---"] |\n| [G]la ["ad lib."]vita |\n{end_of_verse}\n')
    assert nokey(song) == []
    events = [e for b in song.bars for e in b.events]
    assert [(e.chord, e.note) for e in events if e.note] == [(None, "---"), (None, "ad lib.")]
    assert nokey(parse('{title: X}\n| [""] |\n'))                # nothing at all is still a wrong chord
    lyr = parse('{title: X}\n{view: lyrics}\n{start_of_verse: A}\nla [C]vita ["---"]bella\n{end_of_verse}\n')
    assert nokey(lyr) == [] and layout(lyr).pages


def section_boxes(dl, page, label):
    return [o[3] for o in dl.pages[page] if o[0] == "text" and o[3].endswith(label)]


@pytest.mark.parametrize("theme", ["realbook", "clean"])
def test_section_split_by_a_page_carries_its_box(theme):
    """A section that goes on to the next page has its box again on top of it, "← Name" (SPEC §4.6)."""
    rows = "\n".join("| C | Am | F | G |" for _ in range(30))
    text = f"{{title: X}}\n{{start_of_verse: Strofa}}\n{rows}\n{{end_of_verse}}\n{{start_of_chorus: Rit}}\n| F | G |\n{{end_of_chorus}}\n"
    dl = layout(parse(text), theme=theme)
    assert len(dl.pages) >= 2
    assert section_boxes(dl, 0, "Strofa") == ["Strofa"]
    arrow = "<-" if theme == "realbook" else "←"                   # MS Hand Script has no arrow
    assert section_boxes(dl, 1, "Strofa") == [f"{arrow} Strofa"]
    top = next(o for o in dl.pages[1] if o[0] == "text" and o[3].endswith("Strofa"))
    assert all(top[2] >= o[2] for o in dl.pages[1] if o[0] == "text")       # on top of the page
    assert section_boxes(dl, len(dl.pages) - 1, "Rit") == ["Rit"]        # a new section: its own box only
    short = layout(parse(text.replace(rows, "| C | Am |")), theme=theme)
    assert len(short.pages) == 1 and not any("Strofa" in o[3] and o[3] != "Strofa"
                                             for o in short.pages[0] if o[0] == "text")


def test_lyrics_section_split_carries_its_box():
    """In the lyrics view too, to the next page and to the second column; a verse with no name has no box."""
    lines = "\n".join(f"riga [C]numero {i} del [G]testo" for i in range(60))
    text = f"{{title: X}}\n{{view: lyrics}}\n{{theme: realbook}}\n{{start_of_verse: Strofa}}\n{lines}\n{{end_of_verse}}\n"
    one = layout(parse(text))
    assert len(one.pages) >= 2 and section_boxes(one, 1, "Strofa") == ["<- Strofa"]
    two = layout(parse(text), columns="2")
    w = two.page_size[0]
    boxes = [o for o in two.pages[0] if o[0] == "text" and o[3].endswith("Strofa")]
    assert [o[3] for o in boxes] == ["Strofa", "<- Strofa"] and boxes[1][1] > w / 2     # the right column
    assert all(o[1] < w / 2 for o in two.pages[1] if o[0] == "text" and o[3].endswith("Strofa"))
    bare = layout(parse(text.replace("{start_of_verse: Strofa}\n", "").replace("{end_of_verse}\n", "")))
    assert len(bare.pages) >= 2 and not any(o[0] == "text" and "<-" in o[3] for p in bare.pages for o in p)


def test_header_key_only_when_written():
    """Without a {key} before the music the engine reads in C, but the header does not say "Key C" (SPEC §4.1)."""
    def header_texts(text, transpose=0):
        dl = layout(parse(text, transpose=transpose))
        return [o[3] for o in dl.pages[0] if o[0] == "text" and o[3].startswith("Key")]
    body = "{start_of_verse: A}\n| [E] | [F#m7] | [B7] | [E] |\n{end_of_verse}\n"
    assert header_texts("{title: X}\n" + body) == []
    assert header_texts("{title: X}\n" + body, transpose=2) == []
    assert header_texts("{title: X}\n{view: lyrics}\n" + body) == []
    assert header_texts("{title: X}\n{key: E}\n" + body) == ["Key E"]
    late = parse("{title: X}\n" + body.replace("| [E] | [F#m7]", "| [E] | {key: A} [F#m7]"))
    assert not late.key_written and late.meta["key"] == "C"            # a change after the music: not the song's key
    assert parse("{title: X}\n{key: E}\n" + body).key_written


def test_annotations_on_notated_chords():
    """[C "1° giro"] and ["a tempo"] on notes: drawn over their chord, highlighted, with room for them in the row;
    the chord (or the annotation alone) is a "notechord" hit on its stem, for the visual editor."""
    body = ('{start_of_notes}\n| [C "1° giro"]E@4 E F G | ["a tempo"]C C D E |\n{end_of_notes}\n')
    song = parse("{title: X}\n{key: C}\n{time: 4/4}\n{start_of_verse: A}\n" + body + "{end_of_verse}\n")
    assert song.warnings == []
    dl = layout(song)
    texts = [o for o in dl.pages[0] if o[0] == "text"]
    giro = next(o for o in texts if "giro" in o[3])
    chord = next(o for o in texts if o[3] == "C")
    assert any("a tempo" in o[3] for o in texts) and giro[2] > chord[2]   # over the chord
    marked = [o for o in dl.pages[0] if o[0] == "path" and o[2] and o[2][0] > 0.9 and o[2][2] < 0.6]
    assert len(marked) >= 2                                               # yellow highlighter strokes
    assert [(h[1], h[2], h[3]) for h in dl.hits if h[1] == "notechord"] == [("notechord", 0, 0), ("notechord", 1, 0)]


def test_link_directive():
    """{link: URL | label $pdf}: references of the song, in order; in the PDF's header only with $pdf, clickable;
    a song directive (header only), and only web addresses."""
    from modernsheet.pdf import pdf_bytes
    text = ("{title: X}\n{artist: Y}\n{key: C}\n{link: https://youtu.be/abc | Versione  live $pdf}\n"
            "{link: https://example.com/a}\n{start_of_verse: A}\n| [C] |\n{end_of_verse}\n")
    song = parse(text)
    assert song.warnings == []
    assert [(lk.url, lk.label, lk.pdf, lk.text) for lk in song.links] == [
        ("https://youtu.be/abc", "Versione live", True, "Versione live"),
        ("https://example.com/a", "", False, "https://example.com/a")]
    dl = layout(song)
    links = [o for o in dl.pages[0] if o[0] == "link"]
    assert [o[5] for o in links] == ["https://youtu.be/abc"]                 # only $pdf
    shown = [o[3] for o in dl.pages[0] if o[0] == "text"]
    assert any("Versione live" in s for s in shown) and not any("example.com" in s for s in shown)
    assert b"https://youtu.be/abc" in pdf_bytes(dl)
    assert list(screen_ops(dl, 0, 1.0, registry("realbook")))               # screens skip the link
    bad = parse("{title: X}\n{link: youtube watch}\n{start_of_verse: A}\n| [C] |\n{end_of_verse}\n{link: https://x.it}\n")
    assert any("not a web address" in w for w in bad.warnings) and any("whole song" in w for w in bad.warnings)
    assert layout(parse(text.replace(" $pdf", ""))).pages[0] and not [
        o for o in layout(parse(text.replace(" $pdf", ""))).pages[0] if o[0] == "link"]


def test_beat_symbols_v2():
    """Format v2 (SPEC §2.4): [_] [/] [%] in place of a chord take beats as a chord does; [/] prints a slash, [%] a
    repeat sign where they start, [_] nothing (a place to pick in the visual editor); [N.C.] is the stop; a bar
    alone with [%] (or empty) is the big repeat sign, one with [_] alone is blank. In format v1 [/] is the stop."""
    from modernsheet.layout import SMUFL

    def drawn(bar, version=2):
        song = parse(f"{{format: v{version}}}\n{{title: X}}\n{{key: C}}\n{{time: 4/4}}\n{{start_of_verse: A}}\n"
                     f"{bar}\n{{end_of_verse}}\n")
        assert song.warnings == [], song.warnings
        dl = layout(song)
        texts = [o[3] for o in dl.pages[0] if o[0] == "text"]
        return song, texts, [h for h in dl.hits if h[1] == "chord"]
    song, texts, hits = drawn("| [C] [/] [/] [G] |")
    assert [(e.chord, e.symbol, e.start) for e in song.bars[0].events] == [
        ("C", "", 0.0), (None, "/", 1.0), (None, "/", 2.0), ("G", "", 3.0)]
    assert texts.count(SMUFL["slash"]) == 2 and len(hits) == 4
    song, texts, _ = drawn("| [C:2] [%:2] |")
    assert "%" in texts and song.bars[0].events[1].start == 2.0
    song, texts, hits = drawn("| [C:1] [_:1] [G:2] |")
    assert "_" not in texts and SMUFL["slash"] not in texts and len(hits) == 3       # [_]: not printed, pickable
    assert drawn("| [C] [N.C.] [G:2] |")[1].count("N.C.") == 1
    assert "%" not in drawn("| [_] |")[1] and drawn("| [%] |")[0].bars[0].events[0].symbol == "%"
    v1 = drawn("| [C] [/] [G:2] |", version=1)
    assert v1[0].bars[0].events[1].chord == "/" and "N.C." in v1[1]                 # v1: [/] is the stop


def test_page_columns_and_orientation():
    """Page options of both views (SPEC §4.2): {orientation: landscape} turns the sheet; two columns put two lead-sheet
    pages side by side (in landscape exactly as the old page_fit "two"), the lyrics view has real columns on the
    turned sheet; the options win over nothing, the song's directives over the app's (auto)."""
    from modernsheet import parse, layout
    body = "\n".join(f"{{start_of_verse: S{n}}}\n| [C] | [G] | [Am] | [F] |\n| [C] | [G] | [F] | [C] |\n{{end_of_verse}}"
                     for n in range(12))
    lead = "{format: v2}\n{title: P}\n{key: C}\n" + body + "\n"
    w, h = layout(parse(lead)).page_size
    land = layout(parse(lead.replace("{key: C}", "{key: C}\n{orientation: landscape}")))
    assert land.page_size == (h, w) and land.pages
    assert layout(parse(lead), orientation="landscape").page_size == (h, w)
    two_land = layout(parse(lead), columns="2", orientation="landscape")
    assert two_land.pages == layout(parse(lead), page_fit="two").pages                  # = the old "2 side by side"
    two_up = layout(parse(lead), columns="2")
    assert two_up.page_size == (w, h) and len(two_up.pages) <= len(layout(parse(lead)).pages)
    lyr = "{format: v2}\n{title: P}\n{view: lyrics}\n{orientation: landscape}\n{columns: 2}\n" + \
        "\n".join(f"{{start_of_verse}}\n[C]riga {n} [G]di parole\n{{end_of_verse}}" for n in range(40)) + "\n"
    turned = layout(parse(lyr))
    assert turned.page_size == (h, w)
    assert any(o[0] == "line" and abs(o[1] - h / 2) < 1 and o[1] == o[3] for o in turned.pages[0])   # real columns
    bad = parse("{format: v2}\n{orientation: sideways}\n")
    assert any("orientation 'sideways'" in x for x in bad.warnings)



def test_chords_view():
    """The chords view (SPEC §4.9b): {view: chords} (format 2) or view="chords" draws the song's chord grid: the notated
    bars become bars of chords, no words, no notes; the source's song is not changed; format 1 does not know it."""
    from modernsheet.layout import ChordsLayout, Layout, chord_grid, layout_class
    src = (EX / "017_note_nel_brano.chs").read_text(encoding="utf-8")
    song = parse(src, base_dir=EX)
    assert layout_class(song, "chords") is ChordsLayout and layout_class(song) is Layout
    grid = chord_grid(song)
    assert not any(b.notation for b in grid.bars) and not any(e.lyric for b in grid.bars for e in b.events)
    assert [[e.chord for e in b.events] for b in grid.bars] == [[e.chord for e in b.events] for b in song.bars]
    assert any(b.notation for b in song.bars)                  # the song itself keeps its notes
    lead = layout(song)
    chords = layout(song, view="chords")
    texts = {op[3] for p in chords.pages for op in p if op[0] == "text"}
    assert "Il" not in texts and len(chords.pages) <= len(lead.pages)
    opened = parse(src.replace("{key: F}", "{view: chords}\n{key: F}"), base_dir=EX)
    assert opened.meta["view"] == "chords" and not opened.warnings
    assert layout_class(opened) is ChordsLayout
    old = parse("{format: v1}\n{view: chords}\n{start_of_verse: A}\n| [C] |\n{end_of_verse}\n")
    assert "view" not in old.meta and old.warnings


@pytest.mark.parametrize("width", ["uniform", "fit"])
def test_bars_per_line_beyond_the_page(width):
    """More bars per line than fit the page (SPEC §2.10): fewer, the same number in every row (but the last), with a
    warning; a number that fits is kept as asked, without warnings."""
    from modernsheet.layout import Layout
    row = "| [C] | [Am7] | [Dm7] | [G7] | [C] | [F] | [Bbmaj7] | [E7b9] "

    def rows(n):
        song = parse(f"{{format: v2}}\n{{title: T}}\n{{key: C}}\n{{time: 4/4}}\n{{bars_per_line: {n}}}\n"
                     f"{{bar_width: {width}}}\n{{start_of_verse: A}}\n{row * 6}||\n{{end_of_verse}}\n")
        lay = Layout(song)
        lay.plan()
        return [len(r) for _, rs, _ in lay.layout for r in rs], song.warnings
    counts, warnings = rows(8)
    assert set(counts) == {8} and not warnings
    counts, warnings = rows(24)
    assert 4 <= counts[0] < 24 and set(counts[:-1]) == {counts[0]} and counts[-1] <= counts[0]
    assert warnings == [f"24 bars per line do not fit the page: {counts[0]} per line"]


def test_piano_voicing():
    """[C7 $left=3,7 $right=9,b5] (SPEC §2.4c): the degrees each hand plays (a chord without: its own notes from
    the root, right hand), the chord's own when written plainly
    (7 of C7 is B♭, of Cmaj7 B; 3 of Cm E♭), the major scale's altered by b/#; each hand stacked upwards, the left
    from the octave under middle C, the right above the left; a keyboard of the fewest octaves C–B over the chord,
    kept for the app (DisplayList.voicings), never drawn on the page; it follows a transposition; the visual
    editor keeps it; wrong degrees warn."""
    from modernsheet import parser, voicing
    from modernsheet.chords_edit import Chord
    from modernsheet.layout import layout_sheets

    assert voicing.pitches("C7", ["3", "7"], ["9", "b5"]) == ([52, 58], [62, 66])
    assert voicing.pitches("Cmaj7", ["7", "3"], ["9"]) == ([59, 64], [74])
    assert voicing.pitches("Cm7b5", ["3"], ["5"]) == ([51], [54])
    assert voicing.pitches("C7b9", [], ["9"]) == ([], [61])
    assert voicing.pitches("Bb7/D", ["3", "7"], []) == ([50, 56], [])
    assert voicing.pitches("%", ["3"], []) is None
    assert list(voicing.octaves([52, 58], [62, 66])) == [4, 5]
    assert voicing.read_degrees("3, 7,x") == (["3", "7"], ["x"])

    src = ("{format: v2}\n{title: X}\n{key: C}\n{time: 4/4}\n\n{start_of_verse}\n"
           "| [C7 $left=3,7 $right=9,b5 \"$ text\"] [F] | [% $left=3] [G $hand=1] [A $left=3,15] |\n{end_of_verse}\n")
    song = parser.parse(src)
    e = song.sections[0].bars[0].events[0]
    assert (e.chord, e.left, e.right, e.note) == ("C7", ("3", "7"), ("9", "b5"), "$ text")
    assert len(song.warnings) == 3, song.warnings          # a voicing on %, $hand, degree 15
    plain = parser.parse(src.replace(' $left=3,7 $right=9,b5', ''))
    dl, dl0 = layout_sheets(song), layout_sheets(plain)
    assert dl.pages == dl0.pages                             # nothing on the page
    assert len(dl.voicings) == len(dl0.voicings) == 4         # every chord: C7 written, F G A (A's 15 is not a degree)
    assert voicing.chord_degrees("C6/9") == ["1", "3", "5", "6", "9"]
    assert voicing.chord_degrees("C7#9b13") == ["1", "3", "5", "7", "#9", "b13"]
    assert voicing.chord_degrees("Cm7b5") == ["1", "3", "5", "7"] and voicing.chord_degrees("Csus4") == ["1", "4", "5"]
    assert voicing.default_pitches("Cm7") == ([], [60, 63, 67, 70])        # from the root, right hand only
    assert voicing.default_pitches("Bb/D") == ([], [70, 74, 77]) and voicing.default_pitches("N.C.") is None
    f_ops = dl.voicings[1][5]
    assert voicing.LEFT_RGB not in {o[6] for o in f_ops if o[0] == "rect"}
    page, x0, y0, x1, y1, ops = dl.voicings[0]
    assert page == 0 and ops[0][0] == "rect" and ops[0][2] >= y1   # the keyboard over the chord
    assert len([o for o in ops if o[0] == "rect"]) == 1 + 2 * 12   # frame + two octaves of keys
    colors = {o[6] for o in ops if o[0] == "rect"}
    assert voicing.LEFT_RGB in colors and voicing.RIGHT_RGB in colors
    up = parser.parse(src, transpose=2).sections[0].bars[0].events[0]
    assert up.chord == "D7" and up.left == ("3", "7")

    c = Chord.read('C7:2 fermata $left=3,7 $right=9,b5 "x"')
    assert c.write() == '[C7:2 fermata $left=3,7 $right=9,b5 "x"]'
    c.name = "/"
    assert c.write() == '[/:2 fermata "x"]'


def test_used_height_leaves_out_the_space_over_the_footer():
    """Full screen, whole page (SPEC §8.2): the pages are shown down to their lowest content (DisplayList.bottoms,
    measured before the footer), so a short song comes out bigger; the tallest page decides, the same scale for all;
    a page without a footer (chords view) keeps the whole height; two pages on a sheet keep their bottoms."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from main import single_page_scale
    from modernsheet.layout import layout_sheets, layout_two_up

    short = layout_sheets(load(EX / "001_primi_accordi.chs"))
    pw, ph = short.page_size
    used = short.used_height()
    assert 150 < used < ph / 2
    footer = [o for o in short.pages[0] if o[0] == "text" and " - p. 1" in o[3]][0]
    assert ph - used + 14 > footer[2]                       # the footer is left out
    assert single_page_scale((pw, used), 1000, 800) > 1.5 * single_page_scale((pw, ph), 1000, 800)
    long = layout_sheets(load(EX / "025_tutto_insieme.chs"))
    assert len(long.pages) == 2 and long.used_height() == ph - min(long.bottoms.values()) + 14
    two = layout_two_up(load(EX / "025_tutto_insieme.chs"))
    assert len(two.pages) == 1 and 0 in two.bottoms


def test_voicings_on_the_sheet():
    """{voicings: hide|show|all} (SPEC §2.4c), also the Appearance panel and --voicings: hide (default) nothing on
    the sheet; show the written voicings; all every chord the first time it comes (a written voicing once more);
    the keyboards take a lane on top of their row, so the row grows and nothing overlaps."""
    from modernsheet import parser, voicing
    from modernsheet.layout import layout_sheets

    src = ("{format: v2}\n{title: X}\n{key: C}\n{time: 4/4}\n\n{start_of_verse}\n"
           "| [C7 $left=3,7] [F] | [C7] | [F] [G7] | [C7 $left=3,7] |\n| [A] | [A] | [A] | [A] |\n{end_of_verse}\n")

    def keyboards(dl):        # the frames of the printed keyboards
        return [o for o in dl.pages[0] if o[0] == "rect" and o[6] == (1.0, 1.0, 1.0) and o[5] > 1]
    base = layout_sheets(parser.parse(src))
    assert keyboards(base) == []
    show = layout_sheets(parser.parse(src.replace("{key: C}", "{key: C}\n{voicings: show}")))
    assert len(keyboards(show)) == 2                        # the two written ones
    every = parser.parse(src.replace("{key: C}", "{key: C}\n{voicings: all}"))
    dl = layout_sheets(every)
    assert len(keyboards(dl)) == 5                          # C7 written, F, C7, G7 (first times), A once
    assert len(keyboards(layout_sheets(parser.parse(src), voicings="all"))) == 5        # the option (CLI)
    assert len(keyboards(layout_sheets(every, voicings="hide"))) == 0
    colors = {o[6] for o in dl.pages[0] if o[0] == "rect"}
    assert voicing.LEFT_RGB in colors and voicing.RIGHT_RGB in colors
    frames = sorted(keyboards(dl), key=lambda o: (-o[2], o[1]))
    row1 = [f for f in frames if abs(f[2] - frames[0][2]) < 1]
    assert all(a[1] + a[3] <= b[1] for a, b in zip(row1, row1[1:]))      # side by side, never on top of each other
    assert min(f[2] for f in frames) > 0
    assert ops_bottom_of(dl) < ops_bottom_of(base)          # the rows grew
    bad = parser.parse(src.replace("{key: C}", "{key: C}\n{voicings: maybe}"))
    assert any("voicings 'maybe'" in w for w in bad.warnings)


def ops_bottom_of(dl):
    return dl.bottoms[0]


def test_draft_pages(tmp_path):
    """{ext: file.txt} (or {draft: $tmp=file.txt}, as before; SPEC §2.2c): the file's text on pages of its own after the
    header, without the ribbon (from 0.107), the song's sections from the page after, each page of these with the
    "draft" ribbon (an "rtext" operation); without sections only the file; a file that is not there, or not a .txt,
    is a warning; {ext} after a section a warning."""
    from modernsheet import layout
    (tmp_path / "b.draft.txt").write_text("G   D\nciao\n" * 60)
    head = "{format: v2}\n{title: B}\n{key: G}\n{draft: $tmp=b.draft.txt}\n"
    only = parse(head, base_dir=tmp_path)
    assert only.draft and only.draft_file == "b.draft.txt" and only.draft_text.startswith("G   D") and not only.warnings
    dl = layout(only)
    ribbons = [sum(1 for o in p if o[0] == "rtext") for p in dl.pages]
    assert len(dl.pages) >= 2 and ribbons == [0] * len(dl.pages) and "Mono" in dl.fonts
    both = layout(parse(head + "\n{start_of_verse: A}\n| [G] | [D] |\n{end_of_verse}\n", base_dir=tmp_path))
    assert [sum(1 for o in p if o[0] == "rtext") for p in both.pages] == [0] * len(dl.pages) + [1]
    ext = layout(parse(head.replace("{draft:", "{ext:") + "\n{start_of_verse: A}\n| [G] |\n" * 1 + "{end_of_verse}\n",
                       base_dir=tmp_path))
    assert [sum(1 for o in p if o[0] == "rtext") for p in ext.pages] == [0] * len(dl.pages) + [1]   # {ext}: the same
    assert any(o[0] == "text" and o[3] == "B" for o in both.pages[0])          # the header on the draft's first page
    lyr = layout(parse(head + "\n{start_of_verse: A}\nla [G]la\n{end_of_verse}\n", base_dir=tmp_path), view="lyrics")
    assert [sum(1 for o in p if o[0] == "rtext") for p in lyr.pages] == [0] * (len(lyr.pages) - 1) + [1]
    plain = parse("{format: v2}\n{title: B}\n{draft}\n")
    assert plain.draft and plain.draft_text is None and not plain.warnings
    assert not any(o[0] == "rtext" for p in layout(plain).pages for o in p)
    assert parse("{format: v2}\n{title: B}\n{draft: $tmp=none.txt}\n", base_dir=tmp_path).warnings
    assert parse("{format: v2}\n{title: B}\n{draft: $tmp=x.doc}\n").warnings
    # "$tmp=" may be there or not, quotes too: the same file (0.108.4)
    for value in ("b.draft.txt", "$tmp=b.draft.txt", '"b.draft.txt"', ' $tmp = "b.draft.txt" '):
        s = parse("{format: v2}\n{title: B}\n{ext: " + value + "}\n", base_dir=tmp_path)
        assert s.draft_file == "b.draft.txt" and s.draft_text.startswith("G   D") and not s.warnings, value
    assert parse("{format: v2}\n{title: B}\n{start_of_verse}\n| [C] |\n{end_of_verse}\n{draft}\n").warnings
    # a line too long for the page goes on below, the text never smaller than DRAFT_MIN
    (tmp_path / "long.txt").write_text("x" * 400)
    wide = layout(parse("{format: v2}\n{title: B}\n{draft: $tmp=long.txt}\n", base_dir=tmp_path))
    mono = [o for o in wide.pages[0] if o[0] == "text" and o[4] == "Mono"]
    assert len(mono) >= 3 and min(o[5] for o in mono) >= 7.0


def test_draft_pdf_pages(tmp_path, monkeypatch):
    """{draft: $tmp=file.pdf} (SPEC §2.2c): where the platform draws PDFs (pdf_pages; macOS/iPadOS with Quartz) each of
    its pages fills one of ours ("image" operation) with the ribbon and no footer, the sections from the page after;
    elsewhere one page with the header saying it is not implemented. All the backends draw it."""
    from modernsheet import layout, pdf_pages
    from modernsheet.pdf import pdf_bytes
    from modernsheet.svg import page_svg
    from modernsheet.fonts import registry
    two = layout(parse("{format: v2}\n{title: Due}\n" + "{start_of_verse: A}\n" + "| [C] | [F] |\n" * 40 + "{end_of_verse}\n"))
    assert len(two.pages) == 2
    (tmp_path / "x.draft.pdf").write_bytes(pdf_bytes(two))
    src = "{format: v2}\n{title: B}\n{key: G}\n{draft: $tmp=x.draft.pdf}\n\n{start_of_verse: A}\n| [G] |\n{end_of_verse}\n"
    song = parse(src, base_dir=tmp_path)
    assert song.draft_pdf.endswith("x.draft.pdf") and not song.warnings
    if os.environ.get("MODERNSHEET_EXPECT_PDF_RENDER"):     # CI on Linux (Poppler installed) and Windows
        assert pdf_pages.renderer() is not None, "no PDF renderer on " + sys.platform
    if pdf_pages.renderer() is not None:
        assert [len(s) for s in [pdf_pages.sizes(song.draft_pdf)]] == [2]
        picture = pdf_pages.render(song.draft_pdf, 1, 1.0)
        assert picture[:3] == b"\xff\xd8\xff" or picture[:4] == b"\x89PNG"           # a JPEG or a PNG
        dl = layout(song)
        assert [[o[0] for o in p if o[0] in ("image", "rtext")] for p in dl.pages] == [["image"]] * 2 + [["rtext"]]
        assert not any(o[0] == "text" and " - p. " in o[3] for p in dl.pages[:2] for o in p)    # no footer on them
        assert b"/Image" in pdf_bytes(dl) or b"/XObject" in pdf_bytes(dl)
        assert f"data:{pdf_pages.mime(picture)};base64," in page_svg(dl, 0, registry())
    R = pdf_pages
    assert [R.renderer_class(p) for p in ("darwin", "ios", "win32", "linux", "emscripten")] == \
        [R.QuartzRenderer, R.QuartzRenderer, R.WindowsRenderer, R.PopplerRenderer, None]
    assert R.renderer_class("linux", android=True) is R.AndroidRenderer
    with pytest.raises(OSError):                       # each platform's own, elsewhere it does not load
        (R.QuartzRenderer if sys.platform == "win32" else R.WindowsRenderer)()
    monkeypatch.setattr(pdf_pages, "_RENDERER", [None])
    dl = layout(parse(src, base_dir=tmp_path))
    assert len(dl.pages) == 2 and not any(o[0] == "image" for p in dl.pages for o in p)
    assert any(o[0] == "text" and o[3] == "Rendering PDF non ancora implementato su questa piattaforma" for o in dl.pages[0])
    assert parse("{format: v2}\n{title: B}\n{draft: $tmp=none.pdf}\n", base_dir=tmp_path).warnings


def test_draft_text_transposed(tmp_path):
    """A draft's text follows the transposition (SPEC §2.2c): its lines of chords (also after a label, with bar lines,
    repeats, N.C.) move, root and bass only, in the notation they were written in (Italian too), spelled for the song's
    key (or, without one, the first chord's) and each chord at its column where it fits; words stay as they are."""
    from modernsheet.chords_over import transpose_text, transpose_token
    text = "Intro: G  D  Em  C\n\nC              Am\nGira la luce, gira sul mare\nla luna e il mare\n"
    up = transpose_text(text, 2)
    assert up.splitlines() == ["Intro: A  E  F#m D", "", "D              Bm", "Gira la luce, gira sul mare",
                               "la luna e il mare"]
    assert transpose_text(text, 0) == text and transpose_text(text, 12) == text
    assert transpose_text("DO7+   LA-   Sol#m/Re#  FA\nE la luna\n", 2, "D") == "RE7+   SI-   La#m/Fa    SOL\nE la luna\n"
    assert transpose_text("C  G/B  Am7  x2\nEm7b5 A7 N.C. | Dm\n", 3, "Eb").splitlines() == \
        ["Eb Bb/D Cm7  x2", "Gm7b5 C7 N.C. | Fm"]
    assert transpose_text("F  Bb  C7\nsole\n", 1).startswith("F# B   C#7")      # as the .chs: up with sharps
    assert transpose_token("parola", 2, "C") == "parola"
    assert transpose_text("G     D\r\nciao\r\n", 2) == "A     E\r\nciao\r\n"            # Windows line ends kept
    (tmp_path / "d.txt").write_bytes(b"G     D\nciao a tutti\n")        # the same bytes on Windows
    head = "{format: v2}\n{title: T}\n{draft: $tmp=d.txt}\n"
    assert parse(head, transpose=2, base_dir=tmp_path).draft_text == "A     E\nciao a tutti\n"
    assert parse("{format: v2}\n{title: T}\n{key: G}\n" + head[24:], transpose=-1, base_dir=tmp_path).draft_text \
        .startswith("Gb    Db")                                    # the song's key, transposed, spells it
    assert parse(head, base_dir=tmp_path).draft_text == "G     D\nciao a tutti\n"


def page_texts(dl, i):
    """The strings drawn on page i, in order."""
    return [op[3] for op in dl.pages[i] if op[0] == "text"]


def test_grid_theme():
    """The grid style (SPEC §4.0, {theme: grid}): no staff, clef, key or time signature, every row closed on the
    left; section labels in an outlined box; the title in capitals; always the grid of chords (notated bars are
    bars of their chords); rows closer than the other styles'."""
    src = ("{format: v2}\n{title: Griglia}\n{key: D}\n{theme: grid}\n\n{start_of_verse: A}\n"
           "| [D] | [Bm] | [Em7] [A7] | [D] |\n{end_of_verse}\n")
    song = parse(src)
    assert song.meta["theme"] == "grid" and not song.warnings
    grid = Layout(song, theme="grid").run()
    book = Layout(parse(src), theme="realbook").run()
    texts = page_texts(grid, 0)
    assert "GRIGLIA" in texts and "Griglia" not in texts
    staff = [op for op in book.pages[0] if op[0] == "line" and op[2] == op[4]]           # horizontal lines
    long = [op for op in grid.pages[0] if op[0] == "line" and op[2] == op[4] and op[3] - op[1] > 300]
    assert len(long) == 1 and len(staff) >= 6                       # the header's rule only: no staff lines
    first_chord = min(op[1] for op in grid.pages[0] if op[0] == "text" and op[3] == "D")
    assert first_chord < 42 + 20                                    # no clef or key signature before the first bar
    boxes = [op for op in grid.pages[0] if op[0] == "rect" and op[7] is not None and op[6] is not None]
    assert boxes and boxes[0][7] == DEFAULT_LABEL_COLOR      # the label's box: a line in the section colour,
    assert all(v > 0.85 for v in boxes[0][6])                       # a light tint inside
    two = src.replace("{end_of_verse}\n", "{end_of_verse}\n{start_of_chorus: R}\n| [G] |\n{end_of_chorus}\n")
    strokes = lambda dl: [op[7] for op in dl.pages[0] if op[0] == "rect" and op[7] is not None and op[6] is not None]
    by_type = strokes(Layout(parse(two), theme="grid", label_colors="by_type").run())
    assert len(set(by_type)) == 2                                   # one colour per kind of section, as the other styles
    assert set(strokes(Layout(parse(two), theme="grid", label_colors="#CC3300").run())) == {hex_rgb("#CC3300")}
    assert Layout(song, theme="grid").st.row_height < Layout(song, theme="realbook").st.row_height
    notated = parse("{format: v2}\n{title: N}\n{theme: grid}\n{start_of_notes}\n[C]c4 d e f |\n{end_of_notes}\n")
    assert not any(b.notation for b in Layout(notated, theme="grid").song.bars)
    assert parse("{format: v2}\n{title: T}\n{theme: grille}\n").warnings     # an unknown style is still a warning


CSM_SOURCE = "= Intro\n(C Am7 Dm7_G7 G7)x2\n\n= Strofa\nC % Fmaj7 %\n- piano\n"


def test_draft_chordsheet_source(tmp_path):
    """A draft whose .txt is a chordsheet.com source (SPEC §2.2c) is converted as the import does and drawn as a chart
    in the grid style, with the ribbon, before the sections; it takes the song's header where it has none of its own and
    follows the transposition. A text with words and chords over them stays text."""
    from modernsheet.chordsheet_com import is_source
    assert is_source(CSM_SOURCE)
    assert not is_source((EX / "026_file_esterno.draft.txt").read_text())
    assert not is_source("C     G\nla luna e il mare\nsotto la luce del faro\n")
    (tmp_path / "d.draft.txt").write_text(CSM_SOURCE)
    head = "{format: v2}\n{title: Idea}\n{key: C}\n{draft: $tmp=d.draft.txt}\n"
    song = parse(head + "\n{start_of_verse: B}\n| [F] | [G] |\n{end_of_verse}\n", base_dir=tmp_path)
    assert song.draft_text is None and song.draft_song is not None and not song.warnings
    assert song.draft_song.meta["title"] == "Idea" and song.draft_song.meta["key"] == "C"
    dl = layout_class(song)(song).run()
    assert len(dl.pages) == 2
    assert [any(op[0] == "rtext" for op in p) for p in dl.pages] == [False, True]   # the ribbon on the .chs only
    assert "IDEA" in page_texts(dl, 0) and "Intro" in page_texts(dl, 0)
    assert "BrushText" in dl.fonts                                  # the chart's faces, for the PDF
    pdf_bytes(dl)
    up = parse(head, transpose=3, base_dir=tmp_path)
    assert up.draft_song.meta["key"] == "Eb" and up.draft_song.bars[0].events[0].chord == "Eb"
    (tmp_path / "t.draft.txt").write_text("Title: Sorgente\n" + CSM_SOURCE)
    own = parse(head.replace("d.draft", "t.draft"), base_dir=tmp_path)
    assert own.draft_song.meta["title"] == "Sorgente"


def test_transposition_direction_spelling():
    """Up with sharps, down with flats (SPEC §2.4): C +1 is C#, D -1 is Db, so -11 gives Db where +1 gives C#; the key
    too, when it exists spelled that way (G +1 is Ab, with its chords: there is no G# major); natural names stay."""
    from modernsheet.theory import transpose_key
    assert transpose_key("C", 1) == "C#" and transpose_key("D", -1) == "Db" and transpose_key("C", -11) == "Db"
    assert transpose_key("C", -1) == "B" and transpose_key("G", 1) == "Ab" and transpose_key("Dm", -1) == "C#m"
    assert transpose_chord("C", 1, "C#") == "C#" and transpose_chord("D/F#", 1, "C#") == "D#/G"
    assert transpose_chord("D", -1, "Db") == "Db" and transpose_chord("C", 1, "Ab") == "Db"
    song = parse("{format: v2}\n{title: T}\n{key: C}\n{start_of_verse}\n| [C] | [F] | [G7] |\n{end_of_verse}\n", 1)
    assert song.meta["key"] == "C#" and [b.events[0].chord for b in song.bars] == ["C#", "F#", "G#7"]
    down = parse("{format: v2}\n{title: T}\n{key: D}\n{start_of_verse}\n| [D] | [A7] |\n{end_of_verse}\n", -1)
    assert down.meta["key"] == "Db" and [b.events[0].chord for b in down.bars] == ["Db", "Ab7"]


def test_draft_chart_follows_the_options(tmp_path):
    """A chordsheet.com draft's chart takes the song's options that make sense on it (SPEC §2.2c): chord size, row
    spacing, bar widths, font among the grid's; the lyrics view keeps its uniform grid (the panel hides bar widths)."""
    (tmp_path / "d.draft.txt").write_text(CSM_SOURCE)
    song = lambda extra="": parse("{format: v2}\n{title: Idea}\n" + extra + "{draft: $tmp=d.draft.txt}\n", base_dir=tmp_path)

    def chord_sizes(dl):
        return {op[5] for op in dl.pages[0] if op[0] == "text" and op[3] in ("C", "Am")}
    base = layout_class(song())(song()).run()
    big = layout_class(song())(song(), chord_size=150).run()
    assert max(chord_sizes(big)) > max(chord_sizes(base))
    assert layout_class(song())(song("{chord_size: 150%}\n")).run().pages == big.pages        # the song's own too
    assert layout_class(song())(song(), row_spacing="wide").run().pages != base.pages
    assert layout_class(song())(song(), font="hand").run().fonts.get("HandScript")
    fit = Layout(song(), bar_width="fit").run().pages
    assert fit != base.pages
    from modernsheet.lyrics_view import LyricsLayout
    assert LyricsLayout(song(), bar_width="fit").run().pages == LyricsLayout(song()).run().pages


@pytest.mark.parametrize("theme", ["grid", "realbook", "clean"])
def test_annotations_clear_of_large_chords(theme):
    """Annotations over large chords, or large annotations (sizes over 140 %), go up over the chord (and the row makes
    room), so the highlighter never covers it (Layout.annotation_base); at the normal size nothing moves."""
    src = ('{format: v2}\n{title: T}\n{start_of_verse: A}\n| [A "1°"] [Bm] | [C "2°"] |\n| [D "ad lib."] | [E] |\n'
           '{end_of_verse}\n')
    for k, n in ((100, 100), (150, 160), (200, 200)):              # chords, annotations (%)
        dl = Layout(parse(src), theme=theme, chord_size=k, note_size=n).run()
        ops = dl.pages[0]
        notes = [op for op in ops if op[0] == "text" and op[3] in ("1°", "2°", "ad lib.")]
        chords = [op for op in ops if op[0] == "text" and op[3] in ("A", "C", "D") and op[5] > 12]   # not the label
        for n in notes:
            chord = min(chords, key=lambda c: abs(c[1] - n[1]) + abs(c[2] - n[2]))
            chord_top = chord[2] + chord[5] * 0.79              # a capital's height over its baseline (the fonts')
            assert n[2] - 0.24 * n[5] >= chord_top + 1, (theme, k, n[3])     # the highlighter's lower edge


def test_grid_default_sizes():
    """The grid at 100 % is what it was before 0.90 with chords at 150 % and rows at 80 % (Theme.chord_scale,
    row_scale); a draft's chart (drawn as a grid) follows, and the other styles do not change."""
    src = "{format: v2}\n{title: T}\n{start_of_verse: A}\n| [C] | [G7] |\n| [Am] | [F] |\n{end_of_verse}\n"
    new = Layout(parse(src), theme="grid").run().pages
    th = Layout(parse(src), theme="grid").th
    assert th.chord_size == 19 * 1.5
    assert new != Layout(parse(src), theme="grid", chord_size=150).run().pages     # 150 % is now larger still
    assert Layout(parse(src), theme="grid").row_spacing == 0.8
    big = Layout(parse(src), theme="grid", chord_size=200).th.chord_size
    assert big == 19 * 1.5 * 2                                      # the panel's percentages start from there
    assert Layout(parse(src), theme="realbook").th.chord_size == 17


def test_grid_compact_header():
    """Grid header (compact_header): key, time and tempo on one line joined by " - ", the title smaller and the
    music starting higher than in the other styles."""
    src = "{format: v2}\n{title: T}\n{key: F}\n{tempo: 112}\n{start_of_verse: A}\n| [F] |\n{end_of_verse}\n"
    texts = [op[3] for op in Layout(parse(src), theme="grid").run().pages[0] if op[0] == "text"]
    assert "Key F - 4/4 - ♩ = 112" in texts
    assert Layout(parse(src), theme="grid").th.title_size == 21
    rb = [op[3] for op in Layout(parse(src), theme="realbook").run().pages[0] if op[0] == "text"]
    assert "Key F" in rb and not any(" - 4/4" in s for s in rb)                  # the other styles: two lines


def test_grid_first_row_closer_to_its_label():
    """Grid: a section's first row goes 10 pt closer to its label (label_gap), unless something sits over its chords
    (here an annotation), which keeps its room; the other styles do not change."""
    def chord_y(src, theme="grid"):
        ops = Layout(parse(src), theme=theme).run().pages[0]
        return next(op[2] for op in ops if op[0] == "text" and op[3] == "C" and op[5] > 12)
    plain = "{format: v2}\n{title: T}\n{start_of_verse: A}\n| [C] | [G] |\n{end_of_verse}\n"
    noted = plain.replace("[G]", '[G "1°"]')
    assert chord_y(plain, "grid") - chord_y(noted, "grid") > 9
    assert Layout(parse(plain), theme="realbook").label_gap(None) == 0                # the other styles: as before


@pytest.mark.parametrize("theme", ["grid", "realbook"])
def test_boxes_side_by_side_keep_apart(theme):
    """Sections without bars go side by side (draw_box), with a gap between their boxes: header_width counts the
    box's sides in every style, the grid's outlined box too."""
    src = ("{format: v2}\n{title: T}\n{start_of_verse: A}\n| [C] |\n{end_of_verse}\n"
           "{start_of_chorus: Ritornello}\n{end_of_chorus}\n{start_of_verse: Strofa}\n{end_of_verse}\n")
    ops = Layout(parse(src), theme=theme).run().pages[0]
    boxes = sorted((op[1], op[1] + op[3]) for op in ops if op[0] == "rect" and op[6] is not None and op[3] < 200
                   and op[6] != (1, 1, 1))
    pairs = [(a, b) for a, b in zip(boxes, boxes[1:])]
    assert pairs and all(b[0] - a[1] >= 8 for a, b in pairs[-1:]), boxes


def test_highlighted_words_get_the_highlighter_and_lose_their_marks():
    """==words== (SPEC §2.4d): the marks are not printed; an open highlight goes on over the next syllables of the row;
    the chords never read the marks."""
    from modernsheet import layout, parse
    base = "{format: v2}\n{title: T}\n{key: C}\n{start_of_verse}\n%s\n{end_of_verse}\n"

    def ops(body):
        return [o for page in layout(parse(base % body)).pages for o in page]

    def yellow(os_):                                   # the highlighter strokes (Layout.HIGHLIGHT and its denser line)
        return [o for o in os_ if o[0] == "path" and o[2] and o[2][0] > 0.95 and o[2][2] < 0.5]
    plain = ops("| [C]canta | [G]piano | [F]qui |")
    marked = ops("| [C]==canta | [G]piano== | [F]qui |\n{text: un ==avviso== qui}")
    texts = [o[3] for o in marked if o[0] == "text"]
    assert "canta" in texts and "piano" in texts and "qui" in texts and not any("==" in t for t in texts)
    assert not yellow(plain)
    assert len(yellow(marked)) == 3 * 2                # canta, piano (still open), avviso: a stroke and its dense line each


def test_a_long_chord_and_a_short_one_share_one_slot():
    """[F#m7] [_] [_] [G#m7]: on their beats the G#m7 would need a second slot; side by side they fit in one, so the row
    keeps its four bars (SPEC §4.2). Chords one per beat keep their beats (and a second slot if they must)."""
    for theme in ("grid", "realbook", "clean"):
        src = ("{format: v2}\n{key: E}\n{start_of_verse: A}\n| [F#m7] [_] [_] [G#m7] | [C#m7] | | [_] [_] [Amaj7] [B] |\n"
               "{end_of_verse}\n")
        lay = Layout(parse(src), theme=theme)
        lay.plan()
        (_, rows, _), = lay.layout
        assert [len(r) for r in rows] == [4], theme
        b = rows[0][0]
        assert lay.packs(b, lay.proportional_need(b)) and lay.slots(b, 4) == 1
    even = parse("{start_of_verse: A}\n| [Em7] [A7] [Dm7] [G7] |\n{end_of_verse}\n").sections[0].bars[0]
    lay = Layout(parse("{start_of_verse: A}\n| [C] |\n{end_of_verse}\n"))
    assert not lay.packs(even, lay.proportional_need(even))
    slash = parse("{format: v2}\n{start_of_verse: A}\n| [F#m7] [/] [/] [G#m7] |\n{end_of_verse}\n").sections[0].bars[0]
    assert not lay.packable(slash)                                  # beat slashes stay where they are: no packing
    from modernsheet.layout import layout_sheets
    dl = layout_sheets(parse(src), theme="grid")
    x = {o[3]: o[1] for o in dl.pages[0] if o[0] == "text" and o[3] in ("F", "G")}
    assert x["G"] > x["F"]                                           # in order, G#m7 after F#m7


def test_highlighter_strokes_over_an_external_pdf(tmp_path):
    """{highlight: page color size x,y …} (SPEC §2.2d): read, written back the same, put after the last one (else after
    {ext}); bad values warned; only with an external PDF; drawn over its page as see-through "mark" operations, the
    same every time, in the PDF, the SVG and the Flet shapes."""
    from modernsheet import marks
    from modernsheet.display import DisplayList, moved
    from modernsheet.screen import screen_ops
    m = marks.parse("1 green 20 80,368 480,369 600,380")
    assert (m.page, m.color, m.size, m.points) == (1, "green", 20, [(80, 368), (480, 369), (600, 380)])
    assert marks.parse(marks.directive(m)[len("{highlight: "):-1]) == m
    assert marks.parse("1 #ff0000 20 1,2 3,4").rgb == (1.0, 0.0, 0.0)
    for bad in ("1 green 20", "0 green 20 1,2", "1 grey 20 1,2", "1 green 900 1,2", "1 green 20 1;2"):
        assert isinstance(marks.parse(bad), str), bad
    text = "{format: v2}\n{title: T}\n{ext: a.pdf}\n\n{start_of_verse}\n"
    once, at = marks.insert(text, "{highlight: A}")
    assert once.splitlines()[3] == "{highlight: A}" and once[at:].startswith("{highlight: A}")
    assert marks.insert(once, "{highlight: B}")[0].splitlines()[3:5] == ["{highlight: A}", "{highlight: B}"]
    # a stroke drawn by hand: thinned, whole thousandths
    wobbly = [(100 + i, 300 + (i % 2) * 0.4) for i in range(300)]
    assert marks.stroke_points(wobbly, 20) == [(100, 300), (399, 300)]
    assert parse("{format: v2}\n{title: T}\n{highlight: 1 yellow 20 1,2 3,4}\n").warnings      # no external PDF
    assert parse("{format: v2}\n{title: T}\n{highlight: 1 grey 20 1,2}\n").warnings
    # the layout: over the PDF's page, translucent, the same outline every time
    pdf = tmp_path / "x.draft.pdf"
    pdf.write_bytes((EX.parent.parent / "examples-pdf" / "001_primi_accordi.pdf").read_bytes())
    src = "{format: v2}\n{title: B}\n{ext: x.draft.pdf}\n{highlight: 1 yellow 20 80,100 500,100}\n"
    song = parse(src, base_dir=tmp_path)
    assert not song.warnings and len(song.draft_marks) == 1
    from modernsheet import pdf_pages
    if not pdf_pages.sizes(str(pdf)):
        return                                        # PDFs not drawn on this platform
    dl = layout(song)
    ops = dl.pages[0]
    kinds = [o[0] for o in ops]
    assert kinds.index("image") < kinds.index("mark")
    m_ops = [o for o in ops if o[0] == "mark"]
    assert all(o[2] == marks.COLORS["yellow"] and o[3] == marks.ALPHA for o in m_ops) and len(m_ops) == 2
    assert m_ops == [o for o in layout(parse(src, base_dir=tmp_path)).pages[0] if o[0] == "mark"]
    assert moved(m_ops[0], 2.0)[0] == "mark"
    assert any(o[0] == "mark" for o in screen_ops(dl, 0, 1.0, None))
    from modernsheet.svg import page_svg
    from modernsheet.fonts import registry
    assert "mix-blend-mode:multiply" in page_svg(dl, 0, registry("realbook"))


def test_a_highlighter_stroke_going_back_over_itself_adds_up():
    """A stroke that turns back over the same words is cut into passes, each filled on its own: their ink adds up
    instead of one self-crossing outline leaving a hole (SPEC §2.2d)."""
    from modernsheet import marks
    back_and_forth = [(100, 300), (400, 302), (120, 305), (420, 303)]
    assert [p[0] for p in marks.passes(back_and_forth)] == [(100, 300), (400, 302), (120, 305)]
    assert len(marks.strokes(back_and_forth, 20, 1)) == 4                    # three passes and the denser streak
    assert len(marks.passes([(0, 0), (10, 0), (20, 1), (30, 0), (40, 8)])) == 1   # a wavy line is one pass


def test_pen_notes_over_an_external_pdf(tmp_path):
    """{pen: page color size x,y "text"} (SPEC §2.2d): read and written back the same (quotes and new lines escaped),
    bad values warned, only with an external PDF; drawn over the page in the handwritten font, a line per line."""
    from modernsheet import marks
    n = marks.parse_pen('1 red 24 600,255 "Attenzione: \\"qui\\"\\nentra la voce"')
    assert (n.page, n.color, n.size, n.x, n.y) == (1, "red", 24, 600, 255)
    assert n.text == 'Attenzione: "qui"\nentra la voce' and n.rgb == marks.PEN_COLORS["red"]
    assert marks.parse_pen(marks.pen_directive(n)[len("{pen: "):-1]) == n
    for bad in ('1 red 24 1,2', '1 green 24 1,2 "x"', '0 red 24 1,2 "x"', '1 red 24 1;2 "x"', '1 red 999 1,2 "x"'):
        assert isinstance(marks.parse_pen(bad), str), bad
    text, _ = marks.insert("{title: T}\n{ext: a.pdf}\n{highlight: 1 yellow 20 1,2 3,4}\n", '{pen: 1 blue 24 1,2 "x"}')
    assert text.splitlines()[3].startswith("{pen:")
    assert parse('{format: v2}\n{title: T}\n{pen: 1 blue 24 1,2 "x"}\n').warnings      # no external PDF
    pdf = tmp_path / "x.draft.pdf"
    pdf.write_bytes((EX.parent.parent / "examples-pdf" / "001_primi_accordi.pdf").read_bytes())
    song = parse('{format: v2}\n{title: B}\n{ext: x.draft.pdf}\n{pen: 1 blue 24 500,300 "uno\\ndue"}\n',
                 base_dir=tmp_path)
    assert not song.warnings and len(song.draft_notes) == 1
    from modernsheet import pdf_pages
    if not pdf_pages.sizes(str(pdf)):
        return
    for theme in ("realbook", "clean"):
        dl = layout(song, theme=theme)
        written = [o for o in dl.pages[0] if o[0] == "text" and o[4] == marks.PEN_FONT and o[3] in ("uno", "due")]
        assert [o[3] for o in written] == ["uno", "due"] and written[0][2] > written[1][2]
        assert written[0][6] == marks.PEN_COLORS["blue"] and marks.PEN_FONT in dl.fonts


def test_pen_notes_found_rewritten_and_taken_away():
    """The app's pen rewrites or moves a note by its line (SPEC §2.2d): pen_lines finds the notes that read, with
    their lines; replace_line rewrites one, or takes it away."""
    from modernsheet import marks
    text = '{title: T}\n{ext: a.pdf}\n{pen: 1 blue 24 10,20 "uno"}\n{pen: bad}\n{pen: 2 red 18 5,6 "due"}\n'
    found = marks.pen_lines(text)
    assert [(i, n.text, n.page) for i, n in found] == [(2, "uno", 1), (4, "due", 2)]
    i, n = found[0]
    moved = marks.PenNote(n.page, n.color, n.size, 300, 400, n.text)
    assert marks.replace_line(text, i, marks.pen_directive(moved)).splitlines()[2] == '{pen: 1 blue 24 300,400 "uno"}'
    assert "uno" not in marks.replace_line(text, i, None)


def test_writing_by_hand_over_an_external_pdf(tmp_path):
    """{ink: page color size x,y …} (SPEC §2.2d): a pen's ink, read and written back the same, bad values warned;
    drawn over the page as short round-ended lines along a smooth curve, in the ink, over the highlighter."""
    from modernsheet import marks
    m = marks.parse("1 red 3 10,20 30,25 50,20", ink=True)
    assert isinstance(m, marks.Ink) and m.rgb == marks.PEN_COLORS["red"] and m.points == [(10, 20), (30, 25), (50, 20)]
    assert marks.directive(m) == "{ink: 1 red 3 10,20 30,25 50,20}"
    assert marks.parse(marks.directive(m)[len("{ink: "):-1], ink=True) == m
    for bad in ("1 yellow 3 1,2", "1 red 0 1,2", "1 red 3", "x red 3 1,2"):
        assert isinstance(marks.parse(bad, ink=True), str), bad
    assert marks.ink_points([(0, 0), (0.2, 0.1), (5, 5), (10, 10)]) == [(0, 0), (10, 10)]
    assert marks.ink_lines([(5, 5)], 2) == [(5, 5, 5, 5)]                  # a dot
    pieces = marks.ink_lines([(0, 0), (10, 10), (20, 0)], 1)
    assert pieces[0][:2] == (0, 0) and pieces[-1][2:] == (20, 0) and len(pieces) > 4
    text, _ = marks.insert("{title: T}\n{ext: a.pdf}\n{pen: 1 blue 18 1,2 \"x\"}\n{x}\n", "{ink: 1 red 3 1,2}")
    assert text.splitlines()[3] == "{ink: 1 red 3 1,2}"
    pdf = tmp_path / "x.draft.pdf"
    pdf.write_bytes((EX.parent.parent / "examples-pdf" / "001_primi_accordi.pdf").read_bytes())
    song = parse("{format: v2}\n{title: B}\n{ext: x.draft.pdf}\n{highlight: 1 yellow 20 100,100 300,100}\n"
                 "{ink: 1 blue 3 100,100 200,150 300,100}\n{ink: 1 green 3 1,1}\n", base_dir=tmp_path)
    assert len(song.warnings) == 1 and "ink" in song.warnings[0]
    from modernsheet import pdf_pages
    if not pdf_pages.sizes(str(pdf)):
        return
    ops = layout(song).pages[0]
    lines = [i for i, o in enumerate(ops) if o[0] == "line" and o[5] == marks.PEN_COLORS["blue"] and o[7] == 1]
    mark = max(i for i, o in enumerate(ops) if o[0] == "mark")
    assert len(lines) > 4 and min(lines) > mark


def test_a_song_pdf_carries_its_chs(tmp_path):
    """SPEC §7: the PDF of a single song that stands by itself has its .chs attached, found again as it was; not a
    song citing other files, not a PDF of several songs; tags added once."""
    from modernsheet import pdf_source, render_pdf
    from modernsheet.pdf import pdf_bytes_joined
    text = (EX / "001_primi_accordi.chs").read_text(encoding="utf-8")
    assert pdf_source.standalone(text) and pdf_source.standalone("# {ext: a.pdf} in a comment\n")
    for cites in ("{ext: a.pdf}", "{draft: a.txt}", " {musicxml: a.musicxml | 1-4}"):
        assert not pdf_source.standalone(f"{{title: T}}\n{cites}\n")
    out = tmp_path / "a.pdf"
    render_pdf(parse(text), str(out), source=(text, "001_primi_accordi.chs"))
    data = out.read_bytes()
    assert pdf_source.attached(data) == text and b"/EmbeddedFiles" in data and b"(001_primi_accordi.chs)" in data
    accented = "{title: Così è}\n[C] perché\n"
    assert pdf_source.attached(pdf_bytes(layout(parse(accented)), (accented, "Così.chs"))) == accented
    assert pdf_source.attached(pdf_bytes(layout(parse(text)))) is None
    assert pdf_source.attached(pdf_bytes(layout(parse(text)), ("{ext: x.pdf}\n" + text, "x.chs"))) is None
    assert pdf_source.attached(pdf_bytes_joined([layout(parse(text))] * 2, "set")) is None
    assert pdf_source.attached(b"%PDF-1.4 nothing") is None
    assert pdf_source.attached(pdf_bytes(layout(parse("")), (" \n", "vuoto.chs"))) is None    # an empty song: nothing
    assert pdf_source.tagged("{title: T}\n[C]") == "{title: T}\n{tags: pdf}\n[C]"
    assert pdf_source.tagged("{tags: a,  B}\n") == "{tags: a, b, pdf}\n"
    assert pdf_source.tagged("{tags: pdf, x}") == "{tags: pdf, x}"
    assert pdf_source.tagged("[C]") == "{tags: pdf}\n[C]"


def test_the_white_marker_covers_the_pdf_under_the_notes(tmp_path):
    """{whiteout: page size x,y …} (SPEC §2.2d): read and written back the same, bad values warned; drawn in white over
    the PDF's page and under the highlighter; the eraser finds it, the whiteout leaves it (keep_white)."""
    from modernsheet import marks
    m = marks.parse_whiteout("1 16 10,20 30,20")
    assert isinstance(m, marks.Whiteout) and m.rgb == (1.0, 1.0, 1.0) and m.points == [(10, 20), (30, 20)]
    assert marks.directive(m) == "{whiteout: 1 16 10,20 30,20}"
    for bad in ("1 16", "1 0 1,2", "x 16 1,2", "1 16 a"):
        assert isinstance(marks.parse_whiteout(bad), str), bad
    text = "{ext: a.pdf}\n{whiteout: 1 16 1,1}\n{ink: 1 red 2 1,1}\n"
    assert [type(m).__name__ for _, m in marks.mark_lines(text)] == ["Whiteout", "Ink"]
    assert marks.insert(text, "{whiteout: 1 8 5,5}")[0].splitlines()[3] == "{whiteout: 1 8 5,5}"
    pdf = tmp_path / "x.draft.pdf"
    pdf.write_bytes((EX.parent.parent / "examples-pdf" / "001_primi_accordi.pdf").read_bytes())
    song = parse("{format: v2}\n{title: B}\n{ext: x.draft.pdf}\n{highlight: 1 yellow 20 100,100 300,100}\n"
                 "{whiteout: 1 30 100,100 300,100}\n{whiteout: 1 bad}\n", base_dir=tmp_path)
    assert len(song.warnings) == 1 and "whiteout" in song.warnings[0]
    from modernsheet import pdf_pages
    if not pdf_pages.sizes(str(pdf)):
        return
    ops = layout(song).pages[0]
    white = [i for i, o in enumerate(ops) if o[0] == "line" and o[5] == (1, 1, 1) and o[7] == 1]
    image = max(i for i, o in enumerate(ops) if o[0] == "image")
    mark = min(i for i, o in enumerate(ops) if o[0] == "mark")
    assert white and image < min(white) and max(white) < mark


def test_the_eraser_finds_and_takes_away_strokes():
    """The app's eraser (SPEC §2.2d): highlighter strokes and lines written by hand with their source lines, whether a
    point is near one or near a pen note's rectangle, and the song without them."""
    from modernsheet import marks
    text = ('{ext: a.pdf}\n{highlight: 1 yellow 20 0,0 100,0}\n{pen: 1 blue 18 5,5 "x"}\n'
            '{ink: 1 red 2 0,50 100,50}\n{ink: 1 red 2 70,70}\n{ink: bad}\n')
    found = marks.mark_lines(text)
    assert [(i, type(m).__name__) for i, m in found] == [(1, "Mark"), (3, "Ink"), (4, "Ink")]
    assert marks.touches([(0, 50), (100, 50)], 50, 55, 6) and not marks.touches([(0, 50), (100, 50)], 50, 60, 6)
    assert marks.touches([(70, 70)], 72, 71, 3) and not marks.touches([(70, 70)], 80, 70, 3)
    assert marks.parse("1 grey 2 0,0 9,9", ink=True).rgb == marks.PEN_COLORS["grey"]       # the pencil's grey
    assert marks.parse_pen('1 grey 18 5,5 "x"').rgb == marks.PEN_COLORS["grey"]
    assert marks.near_box((10, 10, 50, 20), 30, 20, 0) and marks.near_box((10, 10, 50, 20), 63, 33, 5)
    assert not marks.near_box((10, 10, 50, 20), 70, 20, 5) and not marks.near_box((10, 10, 50, 20), 30, 36, 5)
    assert marks.remove_lines(text, {1, 2, 4}).splitlines() == ["{ext: a.pdf}", "{ink: 1 red 2 0,50 100,50}",
                                                               "{ink: bad}"]
    assert marks.remove_lines(text, {1, 4}).splitlines() == ["{ext: a.pdf}", '{pen: 1 blue 18 5,5 "x"}',
                                                            "{ink: 1 red 2 0,50 100,50}", "{ink: bad}"]


def test_the_lyrics_view_is_clean_and_legible_by_default():
    """{view: lyrics} without a {theme} or {font} of its own (SPEC §4.9): the Clean style in the Legible font, whatever
    the options say; the song's {theme} or {font} wins; the lead sheet keeps the options."""
    from modernsheet import lyrics_look

    def faces(text, **opts):
        return {o[4] for p in layout(parse(text), **opts).pages for o in p if o[0] == "text"}
    body = "{title: X}\n{start_of_verse: A}\nla [C]luna [G]va\n{end_of_verse}\n"
    lyrics = body.replace("{title: X}\n", "{title: X}\n{view: lyrics}\n")
    assert all(f.startswith("Legible") for f in faces(lyrics, theme="realbook", font="hand"))
    assert not any(f.startswith("Legible") for f in faces(body, theme="realbook"))
    assert any(f.startswith("Legible") for f in faces(body, view="lyrics"))         # the view asked by the options too
    own = lyrics.replace("{view: lyrics}\n", "{view: lyrics}\n{theme: realbook}\n")
    assert not any(f.startswith("Legible") for f in faces(own))
    sans = lyrics.replace("{view: lyrics}\n", "{view: lyrics}\n{font: sans}\n")
    assert not any(f.startswith("Legible") for f in faces(sans))
    assert lyrics_look({}) == {"theme": "clean", "font": "legible"} and lyrics_look({"theme": "realbook"}) == {}
    assert lyrics_look({"font": "engraved"}) == {"theme": "clean"}


def test_a_modern_sheet_pdf_as_an_external_file_moves_with_the_transposition(tmp_path):
    """{ext: file.pdf} of a Modern Sheet PDF (its .chs attached, SPEC §2.2c): at the written key its pages, with their
    marks; transposed, the song attached to it, transposed and drawn as itself (the lyrics view's own style too), the
    marks not drawn (they belong to the pages); another PDF stays its pages."""
    from modernsheet.pdf import pdf_bytes
    lead = "{format: v2}\n{title: Prova}\n{key: C}\n{start_of_verse: A}\n| [C] | [F] | [G7] | [C] |\n{end_of_verse}\n"
    (tmp_path / "ms.pdf").write_bytes(pdf_bytes(layout(parse(lead)), (lead, "Prova.chs")))
    (tmp_path / "other.pdf").write_bytes(pdf_bytes(layout(parse(lead))))      # no .chs in it
    song = "{format: v2}\n{title: Prova}\n{ext: ms.pdf}\n{highlight: 1 yellow 20 100,100 300,100}\n"

    def drawn(text, semis):
        s = parse(text, transpose=semis, base_dir=tmp_path)
        dl = layout(s)
        return s, {o[0] for p in dl.pages for o in p}, [o[3] for p in dl.pages for o in p if o[0] == "text"]
    s, kinds, _ = drawn(song, 0)
    assert s.draft_pdf_song is None and "image" in kinds
    s, kinds, texts = drawn(song, 2)
    assert s.draft_pdf_song is not None and "image" not in kinds and {"D", "G", "A"} <= set(texts)
    assert not s.warnings

    def strokes(text):                                  # the highlighter's marks: the only paths of this sheet
        return sum(o[0] == "mark" for p in layout(parse(text, transpose=2, base_dir=tmp_path)).pages for o in p)
    shown = song.replace("{ext:", "{pdf_notes: show}\n{ext:")
    assert strokes(song) == 0 and strokes(shown) > 0      # hidden by default, drawn where they were when shown
    _, kinds, _ = drawn(song.replace("ms.pdf", "other.pdf"), 2)
    assert "image" in kinds                                                  # a PDF of no song cannot move
    words = "{format: v2}\n{view: lyrics}\n{title: Parole}\n{key: C}\nla [C]luna [G]va\n"
    (tmp_path / "words.pdf").write_bytes(pdf_bytes(layout(parse(words)), (words, "Parole.chs")))
    dl = layout(parse(song.replace("ms.pdf", "words.pdf"), transpose=2, base_dir=tmp_path), theme="realbook")
    assert any(o[0] == "text" and o[4].startswith("Legible") for p in dl.pages for o in p)
