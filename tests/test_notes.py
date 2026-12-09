"""Regression tests — Notes written in the .chs ({start_of_notes}). Run with `pytest` from the project
folder."""
import pytest

from modernsheet import parse

from helpers import EX, notes_song


# ---- notes written in the .chs ({start_of_notes}, SPEC §2.12b)
from modernsheet import notes as notes_mod  # noqa: E402


def _pitches(bar):
    return [("R" if n.step is None else n.step + {0: "", 1: "#", -1: "b", 2: "##", -2: "bb"}[n.alter]
             + str(n.octave)) for n in bar.notation.notes]


def test_notes_pitches_durations_octaves():
    s = notes_song("| [Gm7] G8 Bb D F [C7] A G E C | [Am7] C E G Bn [D7] C# A 3(F E D) |\n"
                    "| [Gm7] D4. C8 [C7] E Eb D C | [F7] F2- F4 R4 |\n"
                    "| [F7] C@5/4 A F D | [Bb7] Bb@3/8 D F Ab C Bb Ab F |")
    assert s.warnings == []
    b = s.bars
    assert _pitches(b[0]) == ["G4", "Bb4", "D5", "F5", "A5", "G5", "E5", "C5"]   # first note near B4, then nearest
    assert [n.type for n in b[0].notation.notes] == ["eighth"] * 8                # the figure is kept
    assert [(e.chord, e.start, e.dur) for e in b[0].events] == [("Gm7", 0.0, 2.0), ("C7", 2.0, 2.0)]
    trip = [n for n in b[1].notation.notes if n.tuplet]
    assert len(trip) == 3 and trip[0].tuplet == (3, 2) and trip[0].tuplet_start and trip[-1].tuplet_stop
    assert abs(sum(n.dur for n in b[1].notation.notes) - 4) < 1e-9
    d = b[2].notation.notes[0]
    assert (d.type, d.dots, d.dur) == ("quarter", 1, 1.5)
    f1, f2, r = b[3].notation.notes
    assert f1.tie_start and f2.tie_stop and r.step is None
    assert _pitches(b[4]) == ["C5", "A4", "F4", "D4"]                              # @5 fixes the octave
    assert _pitches(b[5])[:3] == ["Bb3", "D4", "F4"] and b[5].notation.notes[0].type == "eighth"


def test_notes_relative_octave_marks_and_stacks():
    s = notes_song("| C G G' G,, <C E G>2 |", key="C")
    assert _pitches(s.bars[0]) == ["C5", "G4", "G5", "G3", "C4", "E4", "G4"]
    stack = s.bars[0].notation.notes[4:]
    assert [n.chord for n in stack] == [False, True, True] and all(n.type == "half" for n in stack)
    rest = notes_song("| R* |").bars[0].notation.notes[0]
    assert rest.measure_rest and rest.dur == 4


def test_notes_lyrics():
    s = notes_song("| [F7] D2 Ab | [Bb7] C4 A- A F |\n"
                    "w: Blues, blues | del lu- ne-")
    a, b = s.bars[0].notation.notes, s.bars[1].notation.notes
    assert [n.lyric for n in a] == ["Blues,", "blues"]
    assert [n.lyric for n in b] == ["del", "lu-", "", "ne-"]          # tied continuation skipped
    s = notes_song("| C D E F |\nw: a _ c")
    assert [n.lyric for n in s.bars[0].notation.notes] == ["a", "", "c", ""]
    assert "more than the notes" in notes_song("| C2 D |\nw: a b c").warnings[0]


def test_notes_warnings():
    def warns(body, **kw):
        return " ".join(notes_song(body, **kw).warnings)
    assert "key signature has Bb" in warns("| B1 |")                     # in F: B without accidental
    assert warns("| Bn1 |") == "" and warns("| Bb1 |") == ""
    assert "3 beats in 4/4" in warns("| C2 D4 |")
    assert "after @N" in warns("| C@54 D E F |")
    assert "same pitch" in warns("| C2- D2 |")
    assert "unrecognised note" in warns("| C H |")
    assert "not closed" in warns("| 3(C8 D E | F2. |")
    assert "no duration on chords" in warns("| [C:2] C1 |")
    s = parse("{start_of_verse}\n{start_of_notes}\n| C1 |\n{end_of_verse}\n")
    assert any("not closed" in w for w in s.warnings) and len(s.bars) == 1


def test_notes_chords_only_bar_and_repeats():
    s = notes_song("|: [F7] C1 | [Bb7] [F7] :| {volta: 2} [C7] C1 |", key="C")
    a, b, c = s.bars
    assert a.repeat_start and a.notation and b.notation is None and b.repeat_end == 2
    assert [e.chord for e in b.events] == ["Bb7", "F7"] and c.volta == "2."


def test_notes_transpose():
    s = notes_song("| [F7] F4 A C Eb |", transpose=2)
    assert _pitches(s.bars[0]) == ["G4", "B4", "D5", "F5"] and s.bars[0].events[0].chord == "G7"


def test_notes_beams():
    s = notes_song("| G8 A B C D E F G |", key="C")
    assert [n.beams.get(1) for n in s.bars[0].notation.notes] == ["begin", "continue", "continue", "end"] * 2
    s = notes_song("| G8 A B C D4 E |", key="C", time="3/4")         # 3/4: one beam per beat
    assert [n.beams.get(1) for n in s.bars[0].notation.notes] == ["begin", "end", "begin", "end", None, None]
    s = notes_song("| G8 A B C D E |", key="C", time="6/8")          # 6/8: per dotted quarter
    assert [n.beams.get(1) for n in s.bars[0].notation.notes] == ["begin", "continue", "end"] * 2
    s = notes_song("| G8 R A B C2 |", key="C")                       # a rest breaks the beam
    assert [n.beams.get(1) for n in s.bars[0].notation.notes] == [None, None, "begin", "end", None]


def _note_sig(n):
    return (n.step, n.alter, n.octave, round(n.start, 6), round(n.dur, 6), n.type, n.dots, n.chord, n.tie_start,
            n.tie_stop, n.lyric, n.measure_rest, n.tuplet, n.tuplet_start, n.tuplet_stop)


@pytest.mark.parametrize("path", sorted(EX.glob("*.musicxml")), ids=lambda p: p.stem)
def test_notes_from_musicxml_round_trip(path):
    from modernsheet.musicxml import read_musicxml
    measures, _ = read_musicxml(path)
    block = notes_mod.to_notes_text(measures, "F")
    a = parse(f"{{key: F}}\n{{start_of_intro}}\n{{musicxml: {path.name}}}\n{{end_of_intro}}\n", base_dir=EX)
    b = parse(f"{{key: F}}\n{{start_of_intro}}\n{block}{{end_of_intro}}\n")
    assert b.warnings == []
    assert [[_note_sig(n) for n in x.notation.notes] for x in a.bars] == \
           [[_note_sig(n) for n in x.notation.notes] for x in b.bars]
    assert [[(e.chord, round(e.start, 6), round(e.dur, 6)) for e in x.events] for x in a.bars] == \
           [[(e.chord, round(e.start, 6), round(e.dur, 6)) for e in x.events] for x in b.bars]
    assert [(x.repeat_start, x.repeat_end, x.volta, x.volta_end) for x in a.bars] == \
           [(x.repeat_start, x.repeat_end, x.volta, x.volta_end) for x in b.bars]


def test_notes_example_matches_musicxml_example():
    a = parse((EX / "019_note_da_musicxml.chs").read_text(encoding="utf-8"), base_dir=EX)
    b = parse((EX / "017_note_nel_brano.chs").read_text(encoding="utf-8"), base_dir=EX)
    assert a.warnings == b.warnings == []
    assert [[_note_sig(n) for n in x.notation.notes] if x.notation else None for x in a.bars] == \
           [[_note_sig(n) for n in x.notation.notes] if x.notation else None for x in b.bars]


def test_notes_editor_support():
    from modernsheet import syntax
    text = (EX / "017_note_nel_brano.chs").read_text(encoding="utf-8")
    toks = syntax.tokens(text)
    assert "".join(s for _, s in toks) == text
    kinds = {k for k, _ in toks}
    assert {"note", "rest", "duration"} <= kinds
    assert ("directive", "w:") in toks
    head = "{start_of_verse}\n{"
    assert "start_of_notes" in [c.name for c in syntax.suggestions(head, len(head))]
    head = "{start_of_verse}\n{start_of_notes}\n| C1 |\n{"
    assert syntax.suggestions(head, len(head))[0].name == "end_of_notes"
    assert syntax.open_section(head, len(head)) == "verse"


# ---- visual note editor: the block model and its operations (notes_edit.py, SPEC §2.12c)
from modernsheet import notes_edit as ne  # noqa: E402


def _signature(song):
    """What a notes block means: bars, chords, notes (pitch, rhythm, ties, tuplets, lyrics, strings)."""
    return [(b.num, b.den, b.repeat_start, b.repeat_end, b.volta, b.double_after,
             [(e.chord, e.start, e.dur) for e in b.events],
             [(n.step, n.alter, n.octave, n.start, n.dur, n.type, n.dots, n.chord, n.tie_start, n.tie_stop,
               n.lyric, n.tuplet, n.measure_rest, n.tab_string) for n in (b.notation.notes if b.notation else [])])
            for b in song.bars]


def _rewrite_blocks(src):
    lines = src.splitlines(keepends=True)
    out, i, count = list(lines), 0, 0
    while i < len(lines):
        if lines[i].strip() == "{start_of_notes}":
            f = ne.find_block(src, i)
            block = ne.Block.read("".join(lines[f.start:f.end + 1]), f.key, f.num, f.den)
            out[f.start:f.end + 1] = [block.write()] + [""] * (f.end - f.start)
            count, i = count + 1, f.end + 1
        else:
            i += 1
    return "".join(out), count


@pytest.mark.parametrize("name", ["017_note_nel_brano.chs", "022_accordatura_drop_d.chs", "021_tablatura_per_chitarra.chs"])
def test_note_editor_roundtrip_examples(name):
    src = (EX / name).read_text(encoding="utf-8")
    new, count = _rewrite_blocks(src)
    assert count > 0
    assert _signature(parse(new, base_dir=EX)) == _signature(parse(src, base_dir=EX))


def test_note_editor_roundtrip_details():
    body = ("|: [Gm7 fermata] G8 Bb D F [C7] A G E C | {volta: 1} [Am7] C E G Bn [D7] C# A 3(F E D) :|\n"
            "| {volta: 2} [Gm7] D4. C8 E Eb D C || [F7] F2- F4 R4 |\n"
            "w: la la la la | do re mi _\n"
            "| R* | <C E G>2 A~3 [Bb] | | [C7] |")
    src = ("{key: F}\n{time: 4/4}\n{start_of_intro}\n  {start_of_notes}\n" + body + "\n  {end_of_notes}\n"
           "{end_of_intro}\n")
    new, _ = _rewrite_blocks(src)
    assert _signature(parse(new)) == _signature(parse(src))
    assert "  {start_of_notes}" in new and "[Gm7 fermata]" in new           # indentation and chord text kept
    assert [ln for ln in new.splitlines() if ln.lstrip().startswith("|")][0].count("|") >= 2
    block = ne.Block.read(body, "F")
    assert block.rows == [2, 2, 4]                                         # rows of the source kept


@pytest.mark.parametrize("body,what", [
    ("| C D E F |\n# a comment", "comment"),
    ("| C D E F |\n{time: 3/4}\n| C D E |", "time"),
    ("| {segno} C D E F |", "segno"),
    ("| [C] [F] C D E F |", "C"),
])
def test_note_editor_refuses_what_it_would_lose(body, what):
    with pytest.raises(ne.Unsupported) as e:
        ne.Block.read(body)
    assert what in str(e.value)


def _edit(body="| |", key="F", num=4, den=4):
    return ne.Editor(ne.Block.read("{start_of_notes}\n" + body + "\n{end_of_notes}", key, num, den))


def _text(ed):
    return [ln for ln in ed.block.write().splitlines() if ln.startswith(("|", "w:"))]


def test_note_editor_typing_notes():
    ed = _edit()
    for s in "FGAB":                         # B in F is Bb, octaves follow the previous note
        ed.note(s)
    assert _text(ed) == ["| F G A Bb |"]
    assert ed.block.fill(0) == 0
    ed.duration(8)
    assert _text(ed) == ["| F G A Bb8 |"] and ed.block.fill(0) == -1
    ed.note("C")
    ed.dot()
    assert _text(ed) == ["| F G A Bb8 C8. |"] and ed.block.fill(0) == 1
    ed.undo()
    assert _text(ed) == ["| F G A Bb8 C |"]


def test_note_editor_changes():
    ed = _edit("| C D E F |", key="C")
    ed.left()                                # current: E
    ed.step(1)
    assert _text(ed) == ["| C D F F |"]
    ed.accidental(1)
    assert _text(ed) == ["| C D F# F |"]
    ed.accidental(1)                         # again: back to the key's (natural)
    assert _text(ed) == ["| C D F F |"]
    ed.step(7)                               # an octave up
    assert _text(ed) == ["| C D F' F, |"]
    ed.toggle_tie()
    assert ed.current().tie
    ed.to_rest()
    assert _text(ed) == ["| C D R F |"]
    ed.set_chord("Dm7 fermata")
    assert _text(ed) == ["| C D [Dm7 fermata] R F |"]
    ed.backspace()
    assert _text(ed) == ["| C D F |"] and ed.block.fill(0) == -1


def test_note_editor_heads_ties_and_bars():
    ed = _edit("| C D F2- |", key="C")
    ed.add_bar()
    ed.duration(2)
    ed.note("F")
    ed.note("E")
    assert _text(ed) == ["| C D F2- | F E |"]
    assert parse("{start_of_verse}\n" + ed.block.write() + "{end_of_verse}\n").warnings == []
    ed.left()
    ed.add_head("A")
    assert _text(ed) == ["| C D F2- | <F A> E |"]
    ed.right()
    ed.delete_bar()
    assert len(ed.block.measures) == 1 and ed.cur.bar == 0
    ed.home()
    ed.left()                                # at the start of the first bar: stays
    assert (ed.cur.bar, ed.cur.index) == (0, 0) and ed.current() is None


def test_note_editor_keeps_lyrics_and_finds_block():
    src = ("{key: Bb}\n{start_of_verse}\n{time: 3/4}\n{start_of_notes}\n| [Bb] F4 G A | Bb2. |\n"
           "w: lu- ne- dì blues\n{end_of_notes}\n{end_of_verse}\n")
    f = ne.find_block(src, 5)
    assert (f.start, f.end, f.key, f.num, f.den) == (3, 6, "Bb", 3, 4)
    assert ne.find_block(src, 1) is None
    ed = ne.Editor(ne.Block.read("\n".join(src.splitlines()[3:7]), f.key, f.num, f.den))
    ed.select(0, 1)
    ed.set_lyric("so")
    assert _text(ed) == ["| [Bb] F G A | Bb2. |", "w: lu- so dì | blues"]


def test_note_editor_irregular_groups():
    ed = _edit("| |", key="C")
    ed.note("C")
    ed.fig = 8                                       # the duration for the next notes (as chosen in the palette)
    ed.note("D")
    ed.toggle_group()                                # on: the chosen D and the next notes are collected
    for s in "EF":
        ed.note(s)
    assert ed.group_notes() == [(0, 1), (0, 2), (0, 3)]
    assert ed.toggle_group() == 3                    # off: a triplet (3 in the time of 2)
    ed.fig = 4
    ed.note("G")
    ed.note("A")
    assert _text(ed) == ["| C 3(D8 E F) G4 A |"] and ed.block.fill(0) == 0
    assert parse("{start_of_verse}\n" + ed.block.write() + "{end_of_verse}\n").warnings == []
    ed.fig = 16
    ed.toggle_group()                                # the chosen A is the first of the group
    for s in "CDEFG":
        ed.note(s)
    assert ed.toggle_group() == 6                    # a sextuplet: 6 in the time of 4
    assert "6:4(" in ed.block.write() or "6(" in ed.block.write()
    ed.select(0, 1)
    assert ed.ungroup() and "3(" not in ed.block.write()
    ed.home()                                        # no note chosen…
    ed.toggle_group()
    ed.note("B")
    assert ed.toggle_group() == 0                    # …and a single note is not a group


def test_note_editor_chords():
    ed = _edit("| |", key="F")
    ed.fig = 2
    assert ed.toggle_chord() is True                 # on: the notes typed next stack on one stem
    for s in "CEG":
        ed.note(s)
    assert len(ed.block.measures[0].events) == 1 and ed.building() is not None
    ed.accidental(-1)                                # while building: on the last note added (G → Gb)
    assert ed.toggle_chord() is False                # off: the chord is closed
    ed.note("D")                                     # a single note…
    ed.toggle_chord()                                # …that becomes the first note of a chord
    for s in "FB":                                  # B in F major: Bb, from the key signature
        ed.note(s)
    ed.backspace()                                   # only the last note of the chord being written
    ed.note("A")
    ed.step(1)                                       # ↑ moves only the last note: A → Bb
    assert _text(ed) == ["| <C E Gb>2 <D F Bb> |"] and ed.block.fill(0) == 0   # the duration carries on
    song = parse("{key: F}\n{start_of_verse}\n" + ed.block.write() + "{end_of_verse}\n")
    notes = song.bars[0].notation.notes
    assert song.warnings == [] and len(notes) == 6 and sum(n.chord for n in notes) == 4   # two stems of 3
    assert ed.toggle_chord() is False                # off: letters make single notes again
    ed.note("C")
    assert len(ed.block.measures[0].events) == 3
    ed.undo()
    ed.undo()                                        # undo goes back one note of the chord at a time
    assert _text(ed) == ["| <C E Gb>2 <D F A> |"]


def test_note_editor_chord_ends_when_moving():
    ed = _edit("| C4 D E F |", key="C")
    ed.end()
    ed.toggle_chord()                                # on, with F chosen: F is the chord's first note
    ed.note("A")
    ed.note("C")
    assert _text(ed) == ["| C D E <F A C> |"]
    ed.toggle_chord()
    ed.home()                                        # no note chosen (start of the bar)
    ed.toggle_chord()
    ed.note("G")                                     # a new chord, starting with this note
    ed.right()
    ed.right()                                       # the chord is no longer the chosen note (D is)
    ed.note("B")                                     # a new note (and a new chord), not a head on G
    assert _text(ed) == ["| G C D B E <F A C> |"]
    ed.toggle_chord()                                # off
    ed.end()
    ed.toggle_group()                                # with Group on too, a chord counts as one note
    ed.note("C")
    ed.toggle_chord()                                # on the C just typed
    ed.note("E")
    ed.toggle_chord()                                # off
    ed.note("D")
    ed.toggle_chord()                                # on the D
    ed.note("F")
    ed.toggle_chord()
    assert ed.toggle_group() == 3                    # the chosen <F A C>, then <C E> and <D F>
    assert "<C E> <D F>)" in ed.block.write() and "(<F A C>" in ed.block.write()


def test_note_editor_group_starts_from_the_chosen_note():
    ed = _edit("| |", key="C")
    ed.fig = 8
    ed.note("C")                                     # C chosen…
    ed.toggle_group()                                # …is the group's first note
    ed.note("D")
    ed.note("E")
    assert ed.group_notes() == [(0, 0), (0, 1), (0, 2)]
    assert ed.toggle_group() == 3 and _text(ed) == ["| 3(C8 D E) |"]
    ed.toggle_group()                                # E is in a group already: not taken again
    ed.note("F")
    ed.note("G")
    assert ed.toggle_group() == 2 and "3(C8 D E)" in ed.block.write()
    ed.home()
    ed.toggle_group()                                # no note chosen: only the notes inserted next
    ed.note("A")
    ed.note("B")
    assert ed.group_notes() == [(0, 0), (0, 1)]


def test_notes_sixty_fourths():
    """64 = semibiscroma (1/16 of a beat): read and written back; alone it has 4 flags (32nds 3), in a group 4 beams;
    a 64th rest has its own glyph; the note palette has its button (key 5)."""
    from modernsheet.layout import FragmentLayout
    from helpers import nokey
    s = notes_song("| C8 R8 D32 R32 R16 E64 R64 R32 R16 R4 R4 | C32 D E F G64 A B C D C B A R2. |", key="C")
    assert nokey(s.warnings) == []
    b0, b1 = s.bars[0].notation.notes, s.bars[1].notation.notes
    assert [n.type for n in b0[:6]] == ["eighth", "eighth", "32nd", "32nd", "16th", "64th"]
    assert b0[5].dur == 0.0625 and b0[6].step is None and b0[6].type == "64th"
    texts = [o[3] for page in FragmentLayout(s, width=900).run().pages for o in page if o[0] == "text"]
    assert any(t in ("", "") for t in texts)              # the 32nd's flag (it had none before)
    assert any(t in ("", "") for t in texts)              # the 64th's flag
    assert "" in texts                                          # the 64th rest
    beams = [o for page in FragmentLayout(notes_song("| C64 D E F G A B C R2. R8 R16 |", key="C"),
                                          width=900).run().pages for o in page if o[0] == "path"]
    assert len(beams) >= 4                                            # one primary beam and three more
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    import note_editor
    assert (64, "5") in note_editor.FIGS and 64 in note_editor.GLYPHS


def test_musicxml_parts(tmp_path):
    """A MusicXML with several parts (SPEC §2.12, format 2): | part=N or part="Name" chooses the part (also with a
    range); a part without chord symbols takes them from the part that has them; with none chosen the first is read,
    with a warning naming the others; an unknown part is a warning. Format 1 reads the first part, as it always did.
    The conversion to notes writes the part chosen."""
    import shutil
    from helpers import nokey
    from modernsheet import library
    from modernsheet.musicxml import musicxml_parts, split_options
    shutil.copy(EX / "due_parti.musicxml", tmp_path / "due_parti.musicxml")
    assert [name for _, name in musicxml_parts(tmp_path / "due_parti.musicxml")] == ["Accordi", "Voce"]
    assert split_options('3-4 part="Voce"') == ("3-4", "Voce") and split_options("part=2") == ("", 2)
    assert split_options("2-3") == ("2-3", None)

    def song(ref, fmt="{format: v2}\n"):
        return parse(f"{fmt}{{key: C}}\n{{time: 4/4}}\n{{start_of_verse}}\n{{musicxml: {ref}}}\n{{end_of_verse}}\n",
                     base_dir=tmp_path)
    for ref in ('due_parti.musicxml | part="Voce"', "due_parti.musicxml | part=2", "due_parti.musicxml | part=voce"):
        s = song(ref)
        assert nokey(s.warnings) == [] and len(s.bars) == 4
        assert s.bars[0].notation.notes[0].lyric == "Due"                       # the melody of "Voce"
        assert [(e.chord, e.start) for e in s.bars[0].events] == [("C", 0.0), ("Am", 2.0)]   # chords from "Accordi"
    s = song("due_parti.musicxml | 2-3 part=2")
    assert len(s.bars) == 2 and s.bars[0].events[0].chord == "Dm7"
    first = song("due_parti.musicxml")
    assert any("2 parts" in w and "Voce" in w for w in first.warnings)
    assert first.bars[0].notation.notes[0].step is None                          # the rests of "Accordi"
    assert any("no part 'Basso'" in w for w in song('due_parti.musicxml | part="Basso"').warnings)
    old = song("due_parti.musicxml", fmt="")                                     # format 1: as before, silently
    assert not any("parts" in w for w in old.warnings) and old.bars[0].notation.notes[0].step is None
    text = "{format: v2}\n{key: C}\n{time: 4/4}\n{start_of_verse}\n{musicxml: due_parti.musicxml}\n{end_of_verse}\n"
    assert library.refs_without_part(text, "due_parti.musicxml")
    conv = library.convert_musicxml(text, "due_parti.musicxml", tmp_path, part=2)
    assert conv.count == 1 and conv.exact and "w: Due par- ti nel" in conv.text and "| [C] E D" in conv.text
    assert "# {musicxml: due_parti.musicxml | part=2}" in conv.text              # the part chosen, as a trace


def test_note_editor_reads_a_row_that_begins_with_its_ending():
    """A notes row may begin with its ending ({volta: 2} [D]R* | R* ||, as chord rows do): the note editor reads it
    (it used to refuse it as an unknown directive) and writes it back with the same meaning."""
    src = ("{start_of_notes}\n|: [D]R* | [E7]R* | {volta: 1} [A7]R* | R* :|\n{volta: 2} [D]R* | R* ||\n"
           "{end_of_notes}\n")
    blk = ne.Block.read(src, "D", 4, 4)
    assert [m.volta for m in blk.measures] == [None, None, "1", None, "2", None]
    assert blk.measures[3].repeat_end == 2 and blk.measures[5].double_bar

    def shape(text):
        song = parse("{key: D}\n{time: 4/4}\n{start_of_verse}\n" + text + "{end_of_verse}\n")
        return [(b.volta, b.repeat_start, b.repeat_end, [e.chord for e in b.events]) for b in song.bars]
    assert shape(blk.write()) == shape(src)


@pytest.mark.parametrize("path", sorted(EX.glob("*.chs")), ids=lambda p: p.stem)
def test_musicxml_export_round_trip(path, tmp_path):
    """MusicXML export (SPEC §9f): well formed; read back, every bar has the same chords, the same notes and the same
    repeats and endings as the song."""
    import xml.dom.minidom
    from modernsheet.musicxml import read_musicxml
    from modernsheet.musicxml_out import to_musicxml
    song = parse(path.read_text(encoding="utf-8"), base_dir=EX)
    if not song.bars:
        return                                                    # words only (lyrics view): nothing to export
    text = to_musicxml(song)
    xml.dom.minidom.parseString(text.encode("utf-8"))
    out = tmp_path / "out.musicxml"
    out.write_text(text, encoding="utf-8")
    measures, _ = read_musicxml(out)
    assert len(measures) == len(song.bars)

    def norm(c):
        return "N.C." if c in ("/", "N.C.") else c.strip("()")
    assert [[norm(e.chord) for e in b.events if e.chord and not e.symbol] for b in song.bars] == \
        [[norm(c) for _, c in ms["harmonies"]] for ms in measures]
    for b, ms in zip(song.bars, measures):
        assert (b.repeat_start, b.repeat_end, bool(b.volta)) == (ms["repeat_start"], ms["repeat_end"], bool(ms["volta"]))
        if b.notation:
            assert [(n.step, n.alter, n.octave, round(n.dur, 6), n.chord, n.tie_start, n.lyric.rstrip("-"))
                    for n in b.notation.notes] == \
                [(n.step, n.alter, n.octave, round(n.dur, 6), n.chord, n.tie_start, n.lyric.rstrip("-"))
                 for n in ms["notes"]]


def test_musicxml_export_chords_and_cli(tmp_path):
    """Chord qualities as MusicXML kinds and degrees (7b9, 7sus4, 6/9…; 'other' when it cannot be said); transposed
    export from the command line."""
    from modernsheet import cli
    from modernsheet.musicxml_out import harmony_xml, kind_and_degrees
    assert kind_and_degrees("7b9#11") == ("dominant", [(9, -1, "add"), (11, 1, "add")])
    assert kind_and_degrees("7sus4") == ("suspended-fourth", [(7, 0, "add")])
    assert kind_and_degrees("m7b5") == ("half-diminished", []) and kind_and_degrees("7alt") == ("other", [])
    x = harmony_xml("Bbmaj7/F")
    assert "<root-step>B</root-step><root-alter>-1</root-alter>" in x and "<bass-alter>0" not in x
    assert "<bass-step>F</bass-step>" in x and ">major-seventh</kind>" in x
    assert 'text="N.C."' in harmony_xml("/")
    song = tmp_path / "s.chs"
    song.write_text("{format: v2}\n{title: S}\n{key: C}\n{time: 4/4}\n{start_of_verse}\n| [C] | [G7] ||\n"
                    "{end_of_verse}\n", encoding="utf-8")
    assert cli.main([str(song), "--musicxml", "-t", "2"]) == 0
    text = (tmp_path / "s.musicxml").read_text(encoding="utf-8")
    assert "<root-step>D</root-step>" in text and "<fifths>2</fifths>" in text and "<notehead>slash</notehead>" in text


def test_placeholders_keep_time_and_print_nothing(tmp_path):
    """`_` (SPEC §2.12b): as long as a rest of its figure, a chord, an annotation and a syllable on it, nothing drawn
    on the sheet (a grey mark only in the note editors), a rest not printed in MusicXML, and back."""
    from modernsheet.layout import FragmentLayout, Layout
    from modernsheet.musicxml_out import to_musicxml
    from modernsheet import musicxml_in
    body = '| [F]F4 G A Bb | [C7]_4 ["rit."]_ _2 | [F]_2. C4 | _1 |\nw: la la la la | lu _ li | _ ta | fine'
    song = notes_song(body)
    assert song.warnings == []
    bars = [b.notation.notes for b in song.bars]
    assert [(n.placeholder, n.dur) for n in bars[1]] == [(True, 1.0), (True, 1.0), (True, 2.0)]
    assert [n.lyric for n in bars[1]] == ["lu", "", "li"] and bars[3][0].lyric == "fine"
    assert [e.chord for e in song.bars[1].events if e.chord] == ["C7"]
    assert notes_mod.to_notes_text([dict(notes=b, harmonies=[]) for b in bars], "F").splitlines()[1] == \
        "| F G A Bb | _ _ _2 | _2. C4 | _1 |"

    def marks(dl):                               # the grey marks of the placeholders
        return sum(1 for p in dl.pages for op in p if op[0] == "rect" and op[6] and
                   tuple(round(v, 2) for v in op[6][:3]) == (0.72, 0.75, 0.8))
    assert marks(Layout(song).run()) == 0 and marks(FragmentLayout(song, width=560).run()) == 5
    xml = to_musicxml(song, "t")
    assert xml.count('print-object="no"') == 5
    root = musicxml_in.read_root(xml.encode(), "p.musicxml")
    ps = musicxml_in.parts(root)
    c = musicxml_in.chord_part(ps)
    chs = musicxml_in.to_chs(root, c, musicxml_in.default_notes(ps, c), "T").chs
    assert "_ _ _2 |" in chs and "| _1 ||" in chs and "lu _ li | _ ta | fine" in chs


def test_note_editor_placeholders():
    """The note editor (SPEC §2.12c): a new bar is one placeholder per beat; what is written over them takes their
    place, the rest stays aligned to the beats, and they follow a note's length when it changes."""
    ed = _edit("| C4 D E F |", key="C")
    ed.end()
    ed.add_bar()
    assert _text(ed) == ["| C D E F | _ _ _ _ |"]
    ed.duration(2)
    ed.note("G")
    assert _text(ed) == ["| C D E F | G2 _4 _ |"]
    ed.duration(8)                               # shorter: placeholders after it, on the beats
    assert _text(ed) == ["| C D E F | G8 _ _4 _ _ |"]
    ed.note("A")
    ed.dot()
    assert _text(ed) == ["| C D E F | G8 A8. _16 _8 _4 _ |"] and ed.block.fill(1) == 0
    ed.set_lyric("la")
    ed.rest()                                    # a rest takes the place of a placeholder too
    assert _text(ed)[0] == "| C D E F | G8 A8. R _4 _ |"       # R8. (the duration in force) over _16 _8
    ed.right()
    ed.set_chord("D7")
    ed.set_lyric("yeah")                         # a placeholder holds a chord and a syllable
    ed.left()
    ed.fig, ed.dots = 4, 0
    ed.note("B")                                 # written over it: the chord and the syllable pass to the note
    assert ed.block.measures[1].events[3].chord == "D7" and ed.block.measures[1].events[3].lyric == "yeah"
    assert parse("{key: C}\n{start_of_verse}\n" + ed.block.write() + "{end_of_verse}\n").warnings == []
    ed.right()
    ed.set_chord("G7")                           # a placeholder with its own chord is not taken by a longer note
    ed.left()
    ed.duration(2)
    assert ed.block.measures[1].events[4].chord == "G7" and ed.block.fill(1) == 1
    six = ne.Editor(ne.Block.read("{start_of_notes}\n{end_of_notes}", "C", 6, 8))
    assert [ln for ln in six.block.write().splitlines() if ln.startswith("|")] == ["| _4. _ |"]
    two = _edit("| C1 |", key="C", num=2, den=2)
    two.end()
    two.add_bar()
    two.space()                                  # the _ button: a placeholder with the current duration
    assert _text(two) == ["| C1 | _4 _ _2 |"]          # a quarter over the first half: a quarter left


def test_note_editor_piano():
    """The piano palette (SPEC §2.12c): a key writes its pitch in the octave nearest to the note before (middle C's at
    first), spelt in the key (flats in F, sharps in D); ⇧ adds it on the chosen note's stem, above its top note."""
    ed = ne.Editor(ne.Block.read("{start_of_notes}\n{end_of_notes}", "F", 4, 4))
    for pc in (0, 4, 7, 10):                     # C E G Bb, from middle C
        ed.piano(pc)
    assert _text(ed) == ["| C, E G Bb |"]
    assert ed.block.measures[0].events[0].heads == [("C", 0, 4)]
    assert [ed.piano_name(pc) for pc in (1, 3, 6, 8, 10)] == [("D", -1), ("E", -1), ("G", -1), ("A", -1), ("B", -1)]
    ed.left()                                    # the G chosen
    ed.piano(2, add=True)                        # D above it, on its stem
    assert ed.block.measures[0].events[2].heads == [("G", 0, 4), ("D", 0, 5)]
    sharp = ne.Editor(ne.Block.read("{start_of_notes}\n{end_of_notes}", "D", 4, 4))
    assert [sharp.piano_name(pc) for pc in (1, 6)] == [("C", 1), ("F", 1)]
    sharp.piano(11)                              # the first note: in middle C's octave, B4
    sharp.piano(0)                               # C after B4: the nearest is C5
    assert [e.heads[0] for e in sharp.block.measures[0].events[:2]] == [("B", 0, 4), ("C", 0, 5)]
    in_g = ne.Editor(ne.Block.read("{start_of_notes}\n{end_of_notes}", "G", 4, 4))
    in_g.piano(5)                                # F against the key's F#: a natural, written
    assert in_g.block.measures[0].events[0].heads == [("F", 0, 4)] and "Fn" in in_g.block.write()
    assert set(ne.PIANO_KEYS) == set("ZSXDCVGBHNJM") and sorted(ne.PIANO_KEYS.values()) == list(range(12))


def test_note_editor_bars_before_and_after():
    """‹ Bar and Bar › (SPEC §2.12c): a bar of placeholders before or after the cursor's bar, the cursor at its
    start; ⌫ at the start of a bar with nothing written in it takes the bar away."""
    ed = _edit("| C4 D E F |", key="C")
    ed.add_bar_before()
    assert _text(ed) == ["| _ _ _ _ | C D E F |"] and (ed.cur.bar, ed.cur.index) == (0, 0)
    ed.cur = ne.Cursor(1, 4)
    ed.add_bar()
    assert _text(ed) == ["| _ _ _ _ | C D E F | _ _ _ _ |"] and (ed.cur.bar, ed.cur.index) == (2, 0)
    ed.backspace()                               # nothing written in it: the bar goes
    assert _text(ed) == ["| _ _ _ _ | C D E F |"] and ed.cur.bar == 1
    ed.cur = ne.Cursor(1, 0)
    ed.backspace()                               # a bar with notes: only the cursor moves back
    assert len(ed.block.measures) == 2 and ed.cur.bar == 0


def test_note_editor_dot_buttons():
    """"." and ".." (SPEC §2.12c): one or two dots on the chosen note, the same button again takes them away; the
    placeholders after it make room or fill the bar again."""
    ed = _edit("| C4 D E F |", key="C")
    ed.cur = ne.Cursor(0, 1)                     # on the C
    ed.set_dots(2)
    assert _text(ed) == ["| C4.. D8 E4 F |"] or _text(ed)[0].startswith("| C4..")
    ed.set_dots(1)
    assert ed.block.measures[0].events[0].dots == 1
    ed.set_dots(1)
    assert ed.block.measures[0].events[0].dots == 0


def test_note_editor_semitones():
    """↑ ↓ and ⇧↑ ⇧↓ (SPEC §2.12c): the chosen note moves a semitone, spelt in the key (in F: B → Bb → A; in G:
    F → F# → G); building a chord, only its last note moves."""
    ed = ne.Editor(ne.Block.read("{start_of_notes}\n{end_of_notes}", "F", 4, 4))
    ed.piano(11)                                 # B natural, in F (the note just written is the chosen one)
    ed.semitone(-1)
    assert ed.block.measures[0].events[0].heads == [("B", -1, 4)]
    ed.semitone(-1)
    assert ed.block.measures[0].events[0].heads == [("A", 0, 4)]
    g = ne.Editor(ne.Block.read("{start_of_notes}\n{end_of_notes}", "G", 4, 4))
    g.piano(5)
    g.semitone(1)
    assert g.block.measures[0].events[0].heads == [("F", 1, 4)]
    g.semitone(1)
    assert g.block.measures[0].events[0].heads == [("G", 0, 4)]
    g.semitone(5)                                # across the octave: C5
    assert g.block.measures[0].events[0].heads == [("C", 0, 5)]


def test_note_editor_group_over_placeholders():
    """Group on in a new bar (SPEC §2.12c): its notes take the placeholders' place as any note; made into a group,
    what it saves goes back to placeholders, and ungrouping takes it again: the bar keeps its length."""
    ed = ne.Editor(ne.Block.read("{start_of_notes}\n{end_of_notes}", "C", 4, 4))
    ed.duration(8)
    ed.toggle_group()
    for pc in (0, 2, 4):
        ed.piano(pc)
    assert ed.toggle_group() == 3
    assert _text(ed) == ["| 3(C,8 D E) _ _ _4 _ |"] and ed.block.fill(0) == 0
    ed.piano(5)
    ed.left()
    ed.left()
    assert ed.ungroup()
    assert _text(ed) == ["| C,8 D E F _4 _ |"] and ed.block.fill(0) == 0
