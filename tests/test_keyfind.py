"""Regression tests — key finding (keyfind.py, SPEC §8.2e): the key of a song and its key changes from the chords,
the commented {key} lines written into the source, and the chords out of a key in the editor's colours."""
import pytest

from modernsheet import keyfind, parse, syntax

from helpers import EX


def song(rows: str, head: str = "{title: X}\n") -> str:
    return head + "{start_of_verse: A}\n" + rows + "\n{end_of_verse}\n"


@pytest.mark.parametrize("chord,tones", [
    ("C", [0, 4, 7]), ("Am7", [9, 0, 4, 7]), ("G7", [7, 11, 2, 5]), ("Fmaj7", [5, 9, 0, 4]),
    ("Bm7b5", [11, 2, 5, 9]), ("Bø", [11, 2, 5, 9]), ("Cdim7", [0, 3, 6, 9]), ("Caug", [0, 4, 8]),
    ("D7sus4", [2, 7, 9, 0]), ("C6", [0, 4, 7, 9]), ("C/E", [0, 4, 7, 4]), ("C-7", [0, 3, 7, 10]),
    ("Cm(maj7)", [0, 3, 7, 11]), ("C9", [0, 4, 7, 10]), ("C5", [0, 7]), ("%", None), ("N.C.", None),
])
def test_chord_tones(chord, tones):
    assert keyfind.chord_tones(chord) == tones


def test_outside():
    assert not any(keyfind.outside(c, "C") for c in ("C", "Dm7", "Em", "Fmaj7", "G7", "Am", "Bm7b5", "G/B"))
    assert all(keyfind.outside(c, "C") for c in ("D7", "Bb", "F#m7", "Eb", "E7"))
    assert not any(keyfind.outside(c, "Am") for c in ("Am", "Dm", "E7", "F", "G", "Bm7b5", "C"))   # harmonic minor
    assert keyfind.outside("Bb7", "Am") and not keyfind.outside("%", "C") and not keyfind.outside("C", "")


@pytest.mark.parametrize("rows,key", [
    ("| [C] | [Am] | [F] | [G] |\n| [C] | [F] | [G7] | [C] |", "C"),
    ("| [Am] | [Dm] | [E7] | [Am] |\n| [F] | [Dm] | [E7] | [Am] |", "Am"),
    ("| [Dm7] | [G7] | [Cmaj7] | [Cmaj7] |\n| [Em7] | [A7] | [Dm7] [G7] | [Cmaj7] |", "C"),
    ("| [F7] | [Bb7] | [F7] | [F7] |\n| [Bb7] | [Bb7] | [F7] | [D7] |\n| [Gm7] | [C7] | [F7] | [C7] |", "F"),  # blues
    ("| [Bb] | [Gm] | [Eb] | [F7] |\n| [Bb] | [Eb] | [F7] | [Bb] |", "Bb"),
    ("| [F#m] | [D] | [A] | [E] |\n| [F#m] | [D] | [C#7] | [F#m] |", "F#m"),
])
def test_find_the_key(rows, key):
    assert keyfind.find(parse(song(rows))).key == key


def test_find_a_key_change():
    """Sixteen bars in C, then sixteen in D (a modulation up a tone, the last chorus): one change, where D starts."""
    c = "\n".join(["| [C] | [Am] | [Dm7] | [G7] |", "| [C] | [F] | [G7] | [C] |"] * 2)
    d = "\n".join(["| [D] | [Bm] | [Em7] | [A7] |", "| [D] | [G] | [A7] | [D] |"] * 2)
    found = keyfind.find(parse(song(c + "\n" + d)))
    assert found.key == "C" and found.changes == [(16, "D")]
    short = "| [C] | [Am] | [Dm7] | [G7] |\n| [D7] | [G7] | [C] | [C] |"     # a secondary dominant is no change
    assert keyfind.find(parse(song(short))).changes == []
    assert keyfind.find(parse(song("| % | / |"))) is None


C_ROWS = "\n".join(["| [C] | [Am] | [Dm7] | [G7] |", "| [C] | [F] | [G7] | [C] |"] * 2)
D_ROWS = "\n".join(["| [D] | [Bm] | [Em7] | [A7] |", "| [D] | [G] | [A7] | [D] |"] * 2)


def two_keys(head_key: str = "", chorus_key: str = "") -> str:
    """Sixteen bars in C (lines 4-7 or 5-8), then a chorus of sixteen in D."""
    return ("{title: X}\n" + (f"{{key: {head_key}}}\n" if head_key else "") + "\n{start_of_verse: A}\n" + C_ROWS +
            "\n{end_of_verse}\n{start_of_chorus: B}\n" + (f"{{key: {chorus_key}}}\n" if chorus_key else "") + D_ROWS +
            "\n{end_of_chorus}\n")


def test_check_finds_the_keys_and_their_lines():
    text = two_keys()
    found = keyfind.check(text)
    lines = text.split("\n")
    assert [k for k, _ in found.keys] == ["C", "D"] and not found.written and found.issues == []
    assert lines[found.keys[0][1] - 1].startswith("| [C]") and lines[found.keys[1][1] - 1].startswith("| [D]")
    assert keyfind.check("{title: X}\n| % |\n") is None


@pytest.mark.parametrize("head,chorus,issues", [
    ("C", "D", []),                                   # as written: nothing to say
    ("C", "", [(11, "C", "D")]),                      # a change not written: at the row where it was found
    ("G", "", [(2, "G", "C"), (11, "G", "D")]),       # the key written is wrong: at its {key} line, then the change
    ("C", "E", [(11, "E", "D")]),                     # a change written wrong: at that {key} line
    ("", "D", []),                                    # no {key} before the verse: nothing to compare it with
])
def test_check_compares_with_the_keys_written(head, chorus, issues):
    found = keyfind.check(two_keys(head, chorus))
    assert found.written and [i[:3] for i in found.issues] == issues
    lines = two_keys(head, chorus).split("\n")
    for line, written, _ in issues:
        assert f"{{key: {written}}}" in lines[line - 1] or lines[line - 1].startswith("| [D]")


def test_check_wants_a_clear_difference():
    """A close second is not a disagreement: a song in C with its key written as Am (the relative) is left alone
    when the chords could be either; a commented {key} is not written."""
    text = "{title: X}\n{key: Am}\n" + song("| [Am] | [F] | [C] | [G] |\n| [Am] | [F] | [C] | [E7] |", "")
    assert keyfind.check(text).issues == []
    assert not keyfind.check("{title: X}\n# {key: G}\n" + song(C_ROWS, "")).written


@pytest.mark.parametrize("path", sorted(EX.glob("*.chs")), ids=lambda p: p.stem)
def test_examples_agree_with_their_key(path):
    """Every example with chords: a key found, and no disagreement with the {key} written."""
    found = keyfind.check(path.read_text(encoding="utf-8"))
    if found:
        assert found.issues == [] and not found.off, found.issues
        if found.written:
            assert keyfind.same_key(found.keys[0][0], parse(path.read_text(encoding="utf-8")).meta["key"])


def test_editor_marks_chords_out_of_the_key():
    text = "{title: X}\n| [C] | [F#m7] |\n{key: G}\n| [<(F#m7b5)~:2 fermata] [C] [F] [D7/F#] |\n# {key: C}\n| [F] |"
    toks = [(k, s) for k, s in syntax.tokens(text) if k.startswith("chord")]
    assert ("chord", "[F#m7]") in toks                                 # no {key} yet: nothing is out
    out = [s for k, s in toks if k == "chord_out"]
    assert out == ["F", "F"]                                           # F in G; a commented {key} does not count
    marked = [(k, s) for k, s in syntax.tokens("{key: G}\n| [<(F7)~ fermata] |") if k.startswith("chord")]
    assert marked == [("chord", "[<("), ("chord_out", "F7"), ("chord", ")~ fermata]")]   # only the name is red
    assert "".join(s for _, s in syntax.tokens(text)) == text


def test_ignore_a_disagreement():
    """The editor's ✕: {key_check: off} before the row where the stretch starts hides that disagreement only; in
    the header it hides them all; the parser reads it without warnings, and only "off"."""
    text = two_keys("G")
    first, second = keyfind.check(text).issues
    one = keyfind.ignore(text, first[3])
    assert one.split("\n")[first[3] - 1] == "{key_check: off}" and one.split("\n")[first[3]].startswith("| [C]")
    assert [i[1:3] for i in keyfind.check(one).issues] == [second[1:3]]          # the other one stays
    both = keyfind.ignore(one, keyfind.check(one).issues[0][3])
    assert keyfind.check(both).issues == [] and parse(both).warnings == []
    assert [k for k, _ in keyfind.check(both).keys] == ["C", "D"]                  # the keys are still found
    head = text.replace("{key: G}", "{key: G}\n{key_check: off}")
    found = keyfind.check(head)
    assert found.off and found.issues == [] and parse(head).warnings == []
    assert keyfind.check(text.replace("{key: G}", "{key: G}\n# {key_check: off}")).issues   # commented: not there
    assert parse(text.replace("{key: G}", "{key: G}\n{key_check: on}")).warnings


def test_warning_without_a_key():
    """A song with chords and no {key} before the music: a warning at its first bar (it is read in C); none with a
    {key}, without chords, or with only a key change later. The importers write the key found instead."""
    from modernsheet import chordpro, chords_over
    plain = "{title: X}\n\n{start_of_verse: A}\n| [E] | [F#m7] | [B7] | [E] |\n{end_of_verse}\n"
    assert [w for w in parse(plain).warnings if "no {key}" in w] == [
        "line 4: no {key} before the music: the song is read in C (write {key: …} in the header)"]
    assert parse(plain.replace("{title: X}", "{title: X}\n{key: E}")).warnings == []
    assert parse("{title: X}\n{view: lyrics}\nsolo parole\n").warnings == []
    later = plain.replace("| [E] | [F#m7]", "| [E] | {key: A} [F#m7]")
    assert any("no {key}" in w for w in parse(later).warnings)
    assert keyfind.add_key(plain).split("\n")[:2] == ["{title: X}", "{key: E}"] and not parse(keyfind.add_key(plain)).warnings
    assert keyfind.add_key("{title: X}\n") == "{title: X}\n"
    chs = chordpro.convert("{title: Y}\n[Am]Uno [Dm]due [E7]tre [Am]quattro\n")[0].chs
    assert "{key: Am}" in chs and not parse(chs).warnings
    over = chordpro.convert(chords_over.to_chordpro("G       C      D\nparole sotto gli accordi\nG\nfine\n"))[0].chs
    assert "{key: G}" in over


def test_accept_writes_the_keys_found():
    """A song with no key: "Accept" writes the first key in the header and each change before its row; then the
    song has no warning, no disagreement, and nothing more to accept. A song with a {key} is left as it is."""
    text = two_keys()
    new, written = keyfind.accept(text)
    lines = new.split("\n")
    assert written == [("C", 2), ("D", 11)] and lines[1] == "{key: C}" and lines[10] == "{key: D}"
    assert lines[11].startswith("| [D]") and lines[9] == "{start_of_chorus: B}"
    assert parse(new).warnings == [] and keyfind.check(new).issues == [] and keyfind.check(new).written
    assert keyfind.accept(new) == (new, [])
    assert keyfind.accept(two_keys("G")) == (two_keys("G"), [])
    assert keyfind.accept("{title: X}\n") == ("{title: X}\n", [])


def test_a_blues_ending_on_its_i7_is_in_the_key_of_the_i7():
    """A 12-bar blues in E that ends on E7: the E7 is the tonic, not the V7 of A (SPEC §8.2e); secondary dominants in a
    jazz tune (C7 F7 G7 among m7 and 6 chords) are not a blues, and its final F7 still points to Bb."""
    blues = "| [E7] | [A7] | [E7] | |\n| [A7] | | [E7] | |\n| [B7] | [A7] | [E7] | [E7] [B7] |\n| [E7] | | | |\n" \
            "| [A7] | | [E7] | |\n| [B7] | [A7] | [E7] | |"
    assert keyfind.find(parse(song(blues))).key == "E"
    bop = "| [Cm7] | [F7] | [Bb6] | [G7] | [C7] | [F7] | [Bb6] | [Cm7] [F7] |\n| [Bb6] | [Bb7] | [Ebmaj7] | [Ab7] |" \
          " [Bbmaj7] | [G7] | [C7] | |\n| [Cm7] | [F7] | [Bb6] | [G7] | [C7] | [F7] | [Bb6] | [Cm7] [F7] |"
    assert keyfind.find(parse(song(bop))).key == "Bb"
