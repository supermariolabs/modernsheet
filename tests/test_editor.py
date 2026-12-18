"""Regression tests — Pure Python parts of the app: settings, editor support, languages, MusicXML tabs and
their conversion, XML indentation, changed parts and undo/redo. Run with `pytest` from the project folder."""
from pathlib import Path

import pytest

from modernsheet import parse

from helpers import EX, SONGS, nokey


# ---- app settings and editor support (pure Python parts of the app)
from modernsheet import syntax  # noqa: E402
from modernsheet.settings import Settings  # noqa: E402


def test_settings_roundtrip_and_validation():
    s = Settings(library_root="/x", pdf_dir="/y", theme="clean", bar_width="fit", row_spacing="wide",
                 notation="both", chord_symbols="jazz", label_colors="by_type")
    assert Settings.from_json(s.to_json()) == s
    assert s.layout_options() == dict(theme="clean", font="", bar_width="fit", row_spacing="wide", notation="both",
                                      chord_symbols="jazz", note_names="letters", label_colors="by_type",
                                      staff_size=100, chord_size=100, lyric_size=100, note_size=100)
    assert "page_fit" not in s.layout_options() and "page_fit" not in s.to_json()      # a view option, never saved
    bad = Settings.from_json('{"theme": "neon", "row_spacing": "huge", "pdf_dir": 3, "library_root": "  ", "extra": 1}')
    assert bad == Settings()
    assert Settings.from_json(None) == Settings() == Settings.from_json("not json") == Settings.from_json("[1]")


@pytest.mark.parametrize("path", SONGS, ids=lambda p: p.stem)
def test_syntax_tokens_cover_the_source(path):
    text = path.read_text(encoding="utf-8")
    toks = syntax.tokens(text)
    assert "".join(s for _, s in toks) == text
    assert {k for k, _ in toks} <= {"text", "comment", "brace", "directive", "section", "value", "chord", "chord_out",
                                    "duration", "bar", "note", "rest"}


def test_syntax_token_kinds():
    toks = syntax.tokens("# c\n{start_of_verse: A}\n|: [C:2] la :| x3\n[G7 \n{titl")
    assert ("comment", "# c") in toks
    assert ("section", "start_of_verse:") in toks and ("value", " A") in toks
    assert ("chord", "[C") in toks and ("duration", ":2") in toks
    assert ("bar", "|:") in toks and ("bar", ":| x3") in toks
    assert ("chord", "[G7 ") in toks                  # unclosed chord: up to the end of the line
    assert toks[-2:] == [("brace", "{"), ("directive", "titl")]


def test_completion_context_and_suggestions():
    assert syntax.context("ab", 2) is None
    assert syntax.context("{ti", 3) == (1, "ti")
    assert syntax.context("{title: x", 9) is None                # past the name
    assert syntax.context("{\nx", 3) is None                     # other line
    names = [c.name for c in syntax.suggestions("{t", 2)]
    assert names[:3] == ["title", "time", "tempo"]
    assert "subtitle" in names                                   # contains "t" too, listed after
    inside = "{start_of_chorus: R}\n| [C] |\n{"
    names = [c.name for c in syntax.suggestions(inside, len(inside))]
    assert names[0] == "end_of_chorus" and "start_of_notes" in names      # a notes block goes inside a section
    assert "start_of_verse" in names                             # a new section too: it goes after this one


def test_completion_apply():
    by = {c.name: c for c in syntax.directives()}
    assert syntax.apply("x {ti", 5, by["title"]) == ("x {title: }", 10, 10)
    assert syntax.apply("{", 1, by["time"]) == ("{time: 4/4}", 7, 10)          # placeholder selected
    text, a, b = syntax.apply("{st", 3, by["start_of_verse"])
    assert text == "{start_of_verse: Strofa}" and text[a:b] == "Strofa"          # only the tag, never a block
    assert syntax.apply("{ti: X}", 3, by["title"]) == ("{title: X}", 6, 6)     # only the name is completed
    text = "{start_of_verse}\n{"
    end = syntax.suggestions(text, len(text))[0]
    assert syntax.apply(text, len(text), end)[0] == "{start_of_verse}\n{end_of_verse}"
    # every completed directive is understood by the parser
    for c in syntax.directives():
        src, _, _ = syntax.apply("{", 1, c)
        if c.name in ("ref", "musicxml", "key"):
            continue                                             # need a real value
        song = parse("{format: v2}\n{title: T}\n" + src + "\n{start_of_verse}\n| [C] |\n{end_of_verse}\n")   # current format
        assert not [w for w in song.warnings if "unknown directive" in w], c.name


def test_caret_row_col_wraps_between_words():
    f = syntax.caret_row_col
    assert f("", 0, 5) == (0, 0)
    assert f("ab cd", 4, 3) == (1, 1)                 # "cd" does not fit after "ab ": new row
    assert f("ab cd ef", 7, 5) == (1, 1)              # "ab cd" fits exactly, the space hangs
    assert f("abcdefgh", 7, 3) == (2, 1)              # a word longer than a row is split
    assert f("x\nab cd", 6, 3) == (2, 1)              # rows of previous lines count
    assert f("abc\n", 4, 10) == (1, 0)


# ---- user interface languages
def test_i18n_catalog_is_complete():
    import string
    from modernsheet import i18n
    for key, entry in i18n.CATALOG.items():
        assert set(entry) == set(i18n.LANGUAGES), key
        fields = [{f for _, f, _, _ in string.Formatter().parse(entry[lang]) if f} for lang in i18n.LANGUAGES]
        assert all(f == fields[0] for f in fields), key           # same placeholders in every language


def test_i18n_every_key_used_by_the_app_exists():
    import re
    from modernsheet import i18n
    src = "".join((Path(__file__).resolve().parents[1] / "src" / f).read_text(encoding="utf-8")
                  for f in ("main.py", "note_editor.py", "chord_editor.py"))
    used = set(re.findall(r'\btr\(\s*"([^"{]+)"', src)) | {f"{k}.{n}" for k in re.findall(r'tr_count\([^,]+,\s*"([^"]+)"', src)
                                                            for n in ("one", "many")}
    used |= {f"sort.{k}" for k in library_sort_keys()} | {f"hint.{c.name}" for c in syntax.directives()
                                                         if not c.name.startswith("start_of_")}
    assert used and not (used - set(i18n.CATALOG))


def library_sort_keys():
    from modernsheet import library
    return library.SORT_KEYS


def test_app_icons_are_bundled_lucide_svgs():
    """Every icon of the app is a Lucide SVG in src/assets/lucide (one style), never a Material icon."""
    import re
    from modernsheet import ui_icons
    src = "".join((Path(__file__).resolve().parents[1] / "src" / f).read_text(encoding="utf-8")
                  for f in ("main.py", "note_editor.py", "chord_editor.py"))
    assert "ft.Icons." not in src and "ft.Icon(" not in src
    used = set(re.findall(r'\bic\.(?:icon|button)\(\s*"([a-z0-9-]+)"', src))
    for call in re.findall(r'ic\.set_icon\(([^\n]+(?:\n\s+else[^\n]+)*)', src):   # set_icon(btn, "a" if … else "b")
        used |= set(re.findall(r'"([a-z0-9-]+)"', call))
    for expr in re.findall(r"\{'([a-z0-9-]+)' if [^}]+ else '([a-z0-9-]+)'\}\.svg", src):   # f"…/{'a' if … else 'b'}.svg"
        used |= set(expr)
    assert len(used) > 30 and not (used - set(ui_icons.NAMES)), used - set(ui_icons.NAMES)
    assert (ui_icons.ASSETS / "LICENSE").read_text().startswith("ISC License")
    for name in ui_icons.NAMES:                       # plain Lucide files: outline, tinted by the app
        svg = (ui_icons.ASSETS / f"{name}.svg").read_text()
        assert svg.startswith("<svg") and 'stroke="currentColor"' in svg and 'stroke-width="2"' in svg, name


def test_i18n_switch_language():
    from modernsheet import i18n, library
    try:
        assert i18n.tr("new_song", "en") == "New song" and i18n.tr_count(1, "songs", "en") == "1 song"
        assert i18n.tr("lib.results", "it", n=3, folder="x") == "3 risultati in x"
        assert i18n.tr("no.such.key") == "no.such.key"
        i18n.set_language("en")
        assert "{start_of_verse: Verse}" in library.new_song_text("T")
        verse = next(c for c in syntax.directives() if c.name == "start_of_verse")
        assert verse.hint == "Verse section" and "‹Verse›" in verse.snippet
        i18n.set_language("xx")                                        # unknown: default language
        assert i18n.language() == "it" and "{start_of_verse: Strofa}" in library.new_song_text("T")
    finally:
        i18n.set_language(i18n.DEFAULT)
    assert Settings.from_json('{"language": "en"}').language == "en"
    assert Settings.from_json('{"language": "fr"}').language == "it"


def test_library_new_folder(tmp_path):
    from modernsheet import library
    a = library.new_folder_path(tmp_path, "Jazz: standard/2")
    assert a == tmp_path / "Jazz standard 2"
    a.mkdir()
    assert library.new_folder_path(tmp_path, "Jazz standard 2") == tmp_path / "Jazz standard 2 2"
    assert library.new_folder_path(tmp_path, ".nascosta") == tmp_path / "nascosta"
    assert library.new_folder_path(tmp_path, "  ").name == "Nuova cartella"
    (tmp_path / "x.chs").write_text("{title: X}", encoding="utf-8")
    assert library.new_folder_path(tmp_path, "x.chs") == tmp_path / "x.chs 2"   # no clash with files either
    assert [f.name for f in library.scan(tmp_path).folders] == ["Jazz standard 2"]


# ---- editor tabs: MusicXML files of a song
from modernsheet import xml_syntax  # noqa: E402


def _xml_one_measure(beats=4, beat_type=4, fifths=0):
    """A minimal MusicXML: one measure with a whole-bar rest."""
    return (f'<?xml version="1.0" encoding="UTF-8"?>\n<score-partwise version="4.0"><part-list><score-part id="P1">'
            f'<part-name>M</part-name></score-part></part-list><part id="P1"><measure number="1"><attributes>'
            f'<divisions>1</divisions><key><fifths>{fifths}</fifths></key><time><beats>{beats}</beats>'
            f'<beat-type>{beat_type}</beat-type></time></attributes><note><rest measure="yes"/>'
            f'<duration>{beats * 4 // beat_type}</duration></note></measure></part></score-partwise>\n')


def test_musicxml_refs(tmp_path):
    from modernsheet import library
    text = "{start_of_intro}\n{musicxml: a.musicxml}\n{musicxml: b.xml | 3-4}\n{musicxml: a.musicxml | 1}\n" \
           "| {musicxml: inline.musicxml} [C] |\n{end_of_intro}\n"
    assert library.musicxml_refs(text) == ["a.musicxml", "b.xml"]          # own line only, no duplicates
    (tmp_path / "a.musicxml").write_text(_xml_one_measure(3, 4, -1), encoding="utf-8")
    song = parse("{key: F}\n{time: 3/4}\n{start_of_intro}\n{musicxml: a.musicxml}\n{end_of_intro}\n",
                 base_dir=tmp_path)
    assert len(song.bars) == 1 and song.warnings == []


def test_parse_uses_unsaved_musicxml(tmp_path):
    f = tmp_path / "a.musicxml"
    f.write_text(_xml_one_measure(4, 4, 0), encoding="utf-8")
    src = "{start_of_intro}\n{musicxml: a.musicxml}\n{end_of_intro}\n"
    two = _xml_one_measure(4, 4, 0).replace("</measure>", '</measure>\n<measure number="2"><note>'
                                                     '<rest measure="yes"/><duration>4</duration></note></measure>')
    assert len(parse(src, base_dir=tmp_path).bars) == 1
    assert len(parse(src, base_dir=tmp_path, files={f: two}).bars) == 2     # the edited text wins
    assert "a.musicxml" in parse(src, base_dir=tmp_path, files={f: "<broken"}).warnings[0]   # warning, no crash


@pytest.mark.parametrize("path", sorted(EX.glob("*.musicxml")), ids=lambda p: p.stem)
def test_xml_tokens_cover_the_source(path):
    text = path.read_text(encoding="utf-8")
    toks = xml_syntax.tokens(text)
    assert "".join(s for _, s in toks) == text
    assert {k for k, _ in toks} <= {"text", "comment", "decl", "brace", "tag", "attr", "value", "entity"}


def test_xml_token_kinds():
    toks = xml_syntax.tokens('<?xml v="1"?>\n<!-- c -->\n<note a="1">&amp;<rest/></note>\n<mea')
    assert toks[0] == ("decl", '<?xml v="1"?>') and ("comment", "<!-- c -->") in toks
    assert ("tag", "note") in toks and ("attr", "a") in toks and ("value", '"1"') in toks
    assert ("entity", "&amp;") in toks and ("tag", "rest") in toks and ("brace", "/></") in toks
    assert toks[-2:] == [("brace", "<"), ("tag", "mea")]                   # unclosed tag while typing


def test_convert_musicxml_examples():
    """Every MusicXML of the examples converts to notes that read back identical, references commented."""
    from modernsheet import library
    for chs in sorted(EX.glob("*.chs")):
        text = original = chs.read_text(encoding="utf-8")
        refs = library.musicxml_refs(text)
        for ref in refs:
            c = library.convert_musicxml(text, ref, EX, "converted")
            assert c.count >= 1 and c.exact, (chs.name, ref)
            assert f"# {{musicxml: {ref}" in c.text and "(converted)" in c.text
            text = c.text
        if refs:
            assert library.musicxml_refs(text) == []                 # commented: no tab, not read
            assert parse(text, base_dir=EX).warnings == []
            assert text.count("{start_of_notes}") >= sum(l.startswith("{musicxml:") for l in original.splitlines())


def test_convert_musicxml_range_time_and_key(tmp_path):
    from modernsheet import library
    xml = _xml_one_measure(3, 4, -1).replace("</measure>", '</measure><measure number="2"><note><pitch><step>B</step>'
                                             '<alter>-1</alter><octave>4</octave></pitch><duration>3</duration>'
                                             '<type>half</type><dot/></note></measure>')
    (tmp_path / "a.musicxml").write_text(xml, encoding="utf-8")
    src = ("{key: F}\n{time: 4/4}\n{start_of_intro}\n  {musicxml: a.musicxml | 2}\n{end_of_intro}\n"
           "{start_of_verse}\n| [F] | [C] |\n{end_of_verse}\n# {musicxml: a.musicxml}\n")
    c = library.convert_musicxml(src, "a.musicxml", tmp_path)
    assert c.count == 1 and c.exact                        # the commented reference is left alone
    assert "  # {musicxml: a.musicxml | 2}\n  {time: 3/4}\n{start_of_notes}\n| Bb2. |\n{end_of_notes}\n" in c.text
    assert c.text.endswith("# {musicxml: a.musicxml}\n")
    song = parse(c.text, base_dir=tmp_path)
    assert song.warnings == [] and (song.bars[1].num, song.bars[1].den) == (3, 4)
    with pytest.raises(OSError):
        library.convert_musicxml(src, "missing.musicxml", tmp_path)


# ---- MusicXML editor: indentation and collapsed elements
XML_COMPACT = ('<?xml version="1.0"?>\n<score-partwise><part id="P1"><measure number="1"><note><pitch><step>C</step>'
               '<octave>4</octave></pitch><duration>1</duration></note><note><rest/></note></measure>'
               '<measure number="2"><note><pitch><step>D</step></pitch></note></measure></part></score-partwise>')


def _xml_canon(text):
    import xml.etree.ElementTree as ET
    root = ET.fromstring(text.encode())
    for e in root.iter():
        e.text = e.text if e.text and e.text.strip() else None
        e.tail = e.tail if e.tail and e.tail.strip() else None
    return ET.tostring(root)


@pytest.mark.parametrize("path", sorted(EX.glob("*.musicxml")), ids=lambda p: p.stem)
def test_xml_indent_keeps_the_content(path):
    text = path.read_text(encoding="utf-8")
    out = xml_syntax.format_xml(text)
    assert _xml_canon(out) == _xml_canon(text)
    assert xml_syntax.format_xml(out) == out                    # stable


def test_xml_format_one_element_per_line():
    out = xml_syntax.format_xml(XML_COMPACT)
    lines = out.splitlines()
    assert lines[2] == '  <part id="P1">'
    assert '          <step>C</step>' in lines                    # text-only elements stay on one line
    assert '        <rest/>' in lines and lines[-1] == "</score-partwise>"
    assert xml_syntax.xml_error(XML_COMPACT) is None
    assert xml_syntax.xml_error("<a>\n<b></a>")[0] == 2


# ---- editor: changed parts and undo / redo (edits.py)
from modernsheet import edits  # noqa: E402


def test_changes_since_saved():
    base = "{title: A}\n| [C] | [F] |\n{end}\n"
    assert edits.changes(base, base) == []
    text = "{title: AB}\n| [C] | [F] |\nnew line\n{end}\n"
    r = edits.changes(base, text)
    assert [(text[a:b], lvl) for a, b, lvl in r] == [("{title: A", 1), ("B", 2), ("}", 1), ("new line", 2)]
    assert edits.changes(base, base.replace("| [C] | [F] |\n", "")) == []     # a removed line: nothing to paint
    pieces = edits.mark([("x", text[:5]), ("y", text[5:])], r)
    assert "".join(s for _, s, _ in pieces) == text                         # nothing lost or repeated
    assert ("y", "B", 2) in pieces and pieces[0] == ("x", "{titl", 1)
    assert all(lvl == 0 for _, s, lvl in pieces if s.startswith("\n| [C]"))


def test_history_steps_and_grouping():
    h = edits.History()
    s, t = "", 0.0
    for ch in "ciao mondo":                       # typed one character at a time
        h.record(s, s + ch, t)
        s, t = s + ch, t + 0.1
    h.record(s, s + "\n", t)                       # a new line is a step of its own
    s += "\n"
    h.record(s, s + "x", t + 5)                    # after a pause: a new step
    s += "x"
    assert h.undo() == ("ciao mondo\n", 11)
    assert h.undo() == ("ciao mondo", 10)
    assert h.undo() == ("ciao", 4)                 # one word per step
    assert h.undo() == ("", 0) and h.undo() is None and not h.can_undo
    assert h.redo() == ("ciao", 4) and h.can_redo
    h.record("ciao", "ciao!", 100)                 # a new edit drops what could be redone
    assert not h.can_redo
    # backspaces in a row are one step; an edit elsewhere is another
    h = edits.History()
    h.record("abcdef", "abcde", 0)
    h.record("abcde", "abcd", 0.1)
    h.record("abcd", "Xabcd", 0.2)
    assert h.undo() == ("abcd", 0) and h.undo() == ("abcdef", 6)


def test_history_recognises_the_fields_own_undo():
    h = edits.History()
    h.record("a", "a b", 0)
    assert h.observe("a b", "a", 1) == "undo" and h.can_redo      # the text field undid our step
    assert h.observe("a", "a b", 2) == "redo" and not h.can_redo
    assert h.observe("a b", "a bc", 3) == "edit" and h.undo() == ("a b", 3)


# ---- guided editor: blocks written from the dialogs (modernsheet.blocks)
from modernsheet import blocks as B  # noqa: E402

GUIDED_SONG = ("{format: v1}\n{title: Prova}\n{key: KEY}\n{time: TIME}\n\n"
               "{start_of_verse: Strofa}\n| [C] | [G] |\n{end_of_verse}\n\n"
               "{start_of_chorus: Ritornello}\n{start_of_notes}\n| R* |\n{end_of_notes}\n| [F] |\n{end_of_chorus}\n")


def guided_carets(text):
    """Caret positions to try: header, inside a section (start, middle of a line, end), between
    sections, inside a notes block, end of the file."""
    return [text.index("{title"), text.index("| [C]"), text.index("[G]"), text.index("{end_of_verse"),
            text.index("{start_of_chorus"), text.index("| R*"), len(text)]


def variants(block, ctx):
    """The defaults, then every value of every choice and every switch flipped, one at a time."""
    base = block.defaults(ctx)
    yield base
    for f in block.fields:
        if f.kind == "choice":
            for value, _ in f.choices(ctx, base):
                yield block.normalize({**base, f.key: value}, ctx)
        elif f.kind == "switch":
            yield {**base, f.key: not base.get(f.key)}
        elif f.kind == "text":
            yield {**base, f.key: 'Testo | con [segni] {speciali} "e" virgolette'}


@pytest.mark.parametrize("key,time", [("C", "4/4"), ("Bb", "3/4"), ("F#m", "6/8"), ("Ebm", "12/8"), ("Db", "2/2")])
def test_guided_blocks_always_give_a_song_without_warnings(key, time):
    text = GUIDED_SONG.replace("KEY", key).replace("TIME", time)
    for block in B.BLOCKS:
        for caret in guided_carets(text):
            ctx = B.context(text, B.target(text, caret))
            if block.ready and not block.ready(ctx):
                continue
            for values in variants(block, ctx):
                if block.blocked(values, ctx):
                    continue                     # the dialog says why and does not insert
                if block.id == "chord" and values.get("duration"):
                    continue                     # a chosen duration may not fit the bar: the parser says so
                new, a, b = B.insert(text, caret, block, values)
                song = parse(new)
                assert nokey(song) == [], (block.id, values, caret, new, nokey(song))
                assert new[a:b] == B.preview(block, values, text, caret) or block.placement(values) == "header"


def test_guided_scale_and_example_chords():
    assert B.scale("Bb") == ["Bb", "C", "D", "Eb", "F", "G", "A"]
    assert B.scale("F#m") == ["F#", "G#", "A", "B", "C#", "D", "E"]
    assert B.scale("C#") == ["C#", "D#", "E#", "F#", "G#", "A#", "B#"]
    assert B.progression("G", 5) == ["G", "Em", "Am7", "D7", "G"]
    assert B.progression("Dm", 4) == ["Dm", "Bb", "Gm", "A7"]


def test_guided_placement():
    text = GUIDED_SONG.replace("KEY", "C").replace("TIME", "4/4")
    inside = text.index("[G]")
    # a section asked for from inside another goes after its end, with blank lines around it
    new, a, b = B.insert(text, inside, B.BY_ID["section"], {**B.SECTION_BLOCK.defaults(B.context(text, inside)),
                                                            "kind": "bridge", "label": "Ponte"})
    assert new.index("{end_of_verse}") < a and new[a:].startswith("{start_of_bridge: Ponte}")
    assert new[a - 2:a] == "\n\n" and "Ponte}\n# ▼" in new
    # bars outside any section go into a new verse
    top = text.index("{start_of_chorus")
    new, a, b = B.insert(text, top, B.BY_ID["repeat"], B.REPEAT_BLOCK.defaults(B.context(text, top)))
    assert new[a:b].startswith("{start_of_verse:") and new[a:b].endswith("{end_of_verse}")
    # a chord goes at the caret, with a space where it touches other text
    new, a, b = B.insert("| [C]x |", 5, B.BY_ID["chord"], {**B.CHORD_BLOCK.defaults(B.context("", 0)),
                                                           "root": "D", "quality": "m7", "duration": "2"})
    assert new == "| [C] [Dm7:2] x |"
    # notes asked for inside a notes block go after it
    at = text.index("| R*")
    new, a, b = B.insert(text, at, B.BY_ID["notes"], B.NOTES_BLOCK.defaults(B.context(text, at)))
    assert new.index("{end_of_notes}") < a


def test_guided_header_updated_in_place():
    text = "{format: v1}\n{title: Vecchio}\n{artist: Qualcuno}\n# nota\n\n{start_of_verse}\n| [C] |\n{end_of_verse}\n"
    values = {**{f.key: "" for f in B.HEADER_BLOCK.fields}, "title": "Nuovo", "key": "Eb", "tempo": "96"}
    new, end = B.update_header(text, {k: v for k, v in values.items()})
    assert new.startswith("{format: v1}\n{title: Nuovo}\n{key: Eb}\n{tempo: 96}\n# nota\n")
    assert "artist" not in new and new[:end].endswith("{tempo: 96}\n")
    assert B.header_values(new) == {"title": "Nuovo", "key": "Eb", "tempo": "96"}
    # a {key} after the music is a change, not the song's key: never touched
    text = "{start_of_verse}\n| [C] |\n{key: D}\n| [D] |\n{end_of_verse}\n"
    new, _ = B.update_header(text, {"key": "G"})
    assert new == "{key: G}\n" + text and B.context(new, len(new)).key == "D"


def test_guided_chord_and_ref_syntax():
    ctx = B.Context(key="C", sections=["Strofa", "Ritornello"])
    chord = {**B.CHORD_BLOCK.defaults(ctx), "root": "B", "accidental": "b", "quality": "m7b5", "bass": "E",
             "duration": "1.5", "optional": True, "anticipation": "<", "tie": True, "slashes": "2",
             "fermata": True, "annotation": 'ad "lib"'}
    assert B.CHORD_BLOCK.build(chord, ctx) == '[<(Bbm7b5/E):1.5~,, fermata "ad \\"lib\\""]'
    ref = {**B.REF_BLOCK.defaults(ctx), "section": "Ritornello", "times": "2", "mode": "once", "volta": "2",
           "rename": "Finale", "note": "piano"}
    assert B.REF_BLOCK.build(ref, ctx) == "{ref: Ritornello x2 $once $volta 2 = Finale | piano}"
    assert not B.REF_BLOCK.ready(B.Context())                 # nothing to refer to yet
    assert B.REF_BLOCK.defaults(ctx)["section"] == "Ritornello"   # the last section before the caret


def test_guided_labels_follow_the_language():
    from modernsheet import i18n
    try:
        for lang in i18n.LANGUAGES:
            i18n.set_language(lang)
            for block in B.BLOCKS:
                assert block.icon in ui_icons_names(), block.icon
                assert f"wiz.{block.id}" in i18n.CATALOG and f"wiz.{block.id}.help" in i18n.CATALOG, block.id
                ctx = B.Context(sections=["S"])
                for f in block.fields:
                    assert not B.field_label(block, f).startswith("wiz."), (block.id, f.key)
                    for value, label in f.choices(ctx, block.defaults(ctx)) if f.kind == "choice" else []:
                        assert label and not label.startswith("wiz."), (block.id, f.key, value, label)
    finally:
        i18n.set_language(i18n.DEFAULT)


def ui_icons_names():
    from modernsheet import ui_icons
    return ui_icons.NAMES


def test_guided_insert_menu_groups_and_availability():
    """Every block is in exactly one group of the Insert menu; blocks written at the caret are greyed
    outside a section, a reference without sections before the caret."""
    ids = [i for _, group in B.GROUPS for i in group]
    assert sorted(ids) == sorted(b.id for b in B.BLOCKS) and len(ids) == len(set(ids))
    text = GUIDED_SONG.replace("KEY", "C").replace("TIME", "4/4")
    between = B.context(text, B.target(text, text.index("{start_of_chorus")))
    inside = B.context(text, text.index("[G]"))
    notes = B.context(text, text.index("| R*"))
    assert B.unavailable(B.BY_ID["chord"], between) == "wiz.need_section"
    assert B.unavailable(B.BY_ID["chord"], inside) is None and B.unavailable(B.BY_ID["chord"], notes) is None
    assert B.unavailable(B.BY_ID["nav"], notes) == "wiz.not_in_notes"
    assert B.unavailable(B.BY_ID["layout"], between) is None          # its other options go anywhere
    assert B.unavailable(B.BY_ID["ref"], B.context(text, 0)) == "wiz.ref.not_ready"
    assert all(B.unavailable(B.BY_ID[i], between) is None for i in ("section", "header", "repeat", "notes", "text"))


# ---- visual chord editor: the section model and its operations (chords_edit.py)
from modernsheet import chords_edit as ce  # noqa: E402


def _chord_sig(song):
    return ([(b.num, b.den, b.key, b.repeat_start, b.repeat_end, b.volta, b.volta_end, b.double_after, b.key_change,
              b.time_change, b.break_before, b.marks_start, b.marks_end, b.text_before,
              [(e.chord, e.start, e.dur, e.lyric, e.optional, e.push, e.tie, e.strokes, e.fermata, e.diamond, e.note)
               for e in b.events], bool(b.notation)) for b in song.bars],
            [(s.label, len(s.bars)) for s in song.sections], sorted(song.warnings))


@pytest.mark.parametrize("path", SONGS, ids=lambda p: p.name)
def test_chord_editor_rewrites_every_row_identically(path):
    """Every row of bars of every section, read into the model and written back: the same song."""
    src = path.read_text(encoding="utf-8")
    lines = src.splitlines()
    out, i = list(lines), 0
    while i < len(lines):
        f = ce.find_section(src, i)
        if f and f.start == i:
            sec = ce.Section(lines[f.start:f.end + 1], f.key, f.num, f.den, f.label)
            assert not [r for r in sec.rows.values() if r.kind == "locked"]
            for r in sec.rows.values():
                r.dirty = r.kind == "explicit"
            out[f.start:f.end + 1] = [sec.text().rstrip("\n")] + [None] * (f.end - f.start)
            i = f.end + 1
        else:
            i += 1
    new = "\n".join(x for x in out if x is not None) + "\n"
    assert _chord_sig(parse(new, base_dir=path.parent)) == _chord_sig(parse(src, base_dir=path.parent))


SEC = """{key: F}
{time: 3/4}
{start_of_verse: Strofa}
# a comment
|: [F]Ama-[C7 fermata]zing | [<(Bb):1~,, "ad lib."] {segno} grace | | {volta: 1} [F] :|
[Gm7:6] [C7:3]
{start_of_notes}
| C D E |
{end_of_notes}
{end_of_verse}
"""


def _sec(src=SEC, line=4):
    f = ce.find_section(src, line)
    lines = src.splitlines()
    return ce.Section(lines[f.start:f.end + 1], f.key, f.num, f.den, f.label), f


def _row(sec, n):
    return sec.text().splitlines()[n]


def test_chord_editor_finds_the_section_and_its_rows():
    sec, f = _sec()
    assert (f.start, f.end, f.key, f.num, f.den, f.label) == (2, 9, "F", 3, 4, "Strofa")
    assert ce.find_section(SEC, 0) is None
    assert [r.kind for r in sec.rows.values()] == ["explicit", "implicit"]
    assert len(sec.bars) == 4 + 3 + 1                  # 4 explicit, 3 implicit, 1 of notes
    assert sec.bars[4] == (3, 0) and sec.bars[7][1] == -1
    c = ce.Chord.read('<(Bb):1~,, "ad lib."')
    assert (c.name, c.dur, c.push, c.optional, c.tie, c.strokes, c.note) == ("Bb", "1", 1, True, True, 2, "ad lib.")
    assert c.write() == '[<(Bb):1~,, "ad lib."]'


def test_chord_editor_changes_only_what_it_touches():
    sec, _ = _sec()
    ed = ce.Editor(sec)
    ed.select(0, 1)                                    # C7 in bar 1
    ed.set_name("C7b9")
    ed.toggle("fermata")
    ed.set_duration("2")
    text = sec.text().splitlines()
    assert text[2] == "|: [F]Ama- [C7b9:2]zing | [<(Bb):1~,, \"ad lib.\"] {segno} grace | | {volta: 1} [F] :|"
    assert text[1] == "# a comment" and text[3] == "[Gm7:6] [C7:3]"       # untouched lines stay verbatim
    song = parse("{key: F}\n{time: 3/4}\n" + sec.text())
    assert [(e.chord, e.dur, e.lyric) for e in song.bars[0].events] == [("F", 1.0, "Ama-"), ("C7b9", 2.0, "zing")]
    assert song.bars[1].marks_start == ["segno"]           # {segno} inside a bar: that bar
    for _ in range(3):
        ed.undo()
    assert ed.sec.text().splitlines()[2].startswith("|: [F]Ama-[C7 fermata]zing")    # verbatim again


def test_chord_editor_inserts_deletes_and_lyrics():
    sec, _ = _sec()
    ed = ce.Editor(sec, bar=2)                         # the empty bar
    ed.insert("Dm")
    ed.set_lyric("o-ver")
    ed.insert("G7")
    assert "| [Dm]o-ver [G7] |" in _row(ed.sec, 2)
    ed.backspace()
    ed.toggle("push")
    ed.toggle("strokes")
    ed.set_note("1°")
    assert '| [<Dm, "1°"]o-ver |' in _row(ed.sec, 2)
    ed.select(1, 0)                                    # Bb: delete it, the lyric and {segno} stay in the bar
    ed.backspace()
    assert "| {segno} grace |" in _row(ed.sec, 2)
    assert nokey(parse("{start_of_verse}\n" + _row(ed.sec, 2) + "\n{end_of_verse}\n")) == []
    ed.select(0, 1)                                    # C7 with its lyric "zing": the lyric stays, after "Ama-"
    ed.backspace()
    assert _row(ed.sec, 2).startswith("|: [F]Ama- zing |")


def test_chord_editor_bars_and_repeats():
    sec, _ = _sec()
    ed = ce.Editor(sec, bar=0)
    ed.add_bar(copy_current=True)
    assert _row(ed.sec, 2).startswith("|: [F]Ama- [C7 fermata]zing | [F]Ama- [C7 fermata]zing |")
    ed.repeat_end()
    assert ":| [<(Bb)" in _row(ed.sec, 2)
    ed.repeat_end()
    ed.double_bar()
    assert "zing || [<(Bb)" in _row(ed.sec, 2)
    ed.select(2, 0)
    ed.repeat_start()
    song = parse("{key: F}\n{time: 3/4}\n" + ed.sec.text())
    assert [b.repeat_start for b in song.bars[:3]] == [True, False, True]
    ed.delete_bar()
    assert len(ed.sec.bars) == 8


def test_chord_editor_implicit_rows_and_locked_bars():
    sec, _ = _sec()
    ed = ce.Editor(sec)
    before = [(e.chord, e.start, e.dur) for b in sec.song.bars[4:7] for e in b.events]
    ed.select(6, 0)                                    # C7, in the 3rd bar of the implicit row
    assert ed.current().chord.name == "C7"
    ed.set_name("C7sus4")                              # the first change writes the row with bar lines
    assert _row(ed.sec, 3) == "| [Gm7] | | [C7sus4] |"
    after = [(e.chord, e.start, e.dur) for b in ed.sec.song.bars[4:7] for e in b.events]
    assert [x[1:] for x in after] == [x[1:] for x in before]
    ed.cur = ce.Cursor(7, 0)                           # the bar of notes cannot be changed here
    with pytest.raises(ce.Locked):
        ed.insert("C")
    assert ed.fill(0) == 0
    ed.cur = ce.Cursor(0, 1)
    ed.set_duration("4")
    assert ed.fill(0) == 1


def test_visual_editors_redo():
    from modernsheet import notes_edit as ne
    ed = ne.Editor(ne.Block.read("| |", "C"))
    for s in "CDE":
        ed.note(s)
    ed.undo()
    ed.undo()
    assert ed.redo() and len(ed.block.measures[0].events) == 2
    ed.note("G")                                   # a new change drops what could be redone
    assert not ed.redo() and len(ed.block.measures[0].events) == 3
    sec, _ = _sec()
    ced = ce.Editor(sec, bar=2)
    ced.insert("Dm")
    ced.undo()
    assert ced.count() == 0 and ced.redo() and ced.count() == 1
    ced.cur = ce.Cursor(7, 0)
    with pytest.raises(ce.Locked):                 # a refused change keeps the redo history
        ced.insert("C")
    ced.undo()
    assert ced.redo()


def test_visual_editors_ask_before_discarding_changes():
    import flet as ft
    from note_editor import editor_actions

    class Page:
        def update(self):
            pass
    dialog, results, changed = ft.AlertDialog(), [], [False]
    editor_actions(dialog, Page(), results.append, lambda: changed[0])
    dialog.actions[0].on_click(None)                 # Cancel without changes: closes at once
    assert results == [False]
    changed[0] = True
    dialog.actions[0].on_click(None)                 # with changes: asks, in place of the buttons
    assert len(results) == 1 and len(dialog.actions) == 3
    dialog.actions[1].on_click(None)                 # Keep editing: the buttons come back
    assert dialog.actions[1].content == "Applica" or len(dialog.actions) == 2
    dialog.actions[0].on_click(None)
    dialog.actions[2].on_click(None)                 # Discard changes
    assert results == [False, False]


def test_settings_sizes():
    """The Aspect panel's sizes: percentages kept between 60 and 180, row spacing also as a percentage."""
    s = Settings.from_json('{"staff_size": 130, "chord_size": 999, "lyric_size": true, "note_size": "x",'
                           ' "row_spacing": "120%"}')
    assert (s.staff_size, s.chord_size, s.lyric_size, s.note_size, s.row_spacing) == (130, 180, 100, 100, "120%")
    assert Settings.from_json('{"row_spacing": "huge"}').row_spacing == "normal"


def test_header_size_directives():
    """Aspect › Save in the song: the sizes go into the header (100 % removes them)."""
    from modernsheet import blocks
    src = "{title: T}\n{key: C}\n{chord_size: 110%}\n\n{start_of_verse}\n| [C] |\n{end_of_verse}\n"
    new, _ = blocks.update_header(src, {"staff_size": "120%", "chord_size": "", "lyric_size": "", "note_size": "",
                                        "row_spacing": "wide"})
    assert "{staff_size: 120%}" in new and "{row_spacing: wide}" in new and "chord_size" not in new
    assert parse(new).warnings == []


def full_screen_app(pages=3, zoom=1.0, turn="single", window=(1000, 800)):
    """An app in full screen with blank pages, drawn as the real one does; its viewer moves as Flet's."""
    from types import SimpleNamespace as NS
    import flet as ft
    import main
    app = object.__new__(main.App)
    app.page, app.live, app.fullscreen, app.zoom, app.current_page = NS(width=window[0], height=window[1]), None, True, zoom, 0
    app.dl, app.settings = NS(pages=[0] * pages, page_size=(595, 842), hits=[]), NS(page_turn=turn, full_fit="page")
    app.build_full_view()

    async def save_settings():
        pass
    app.save_settings = save_settings
    app.run = lambda coro: coro.close()
    app.full_room = window                                            # as Flet measured it
    at = [0.0, 0.0]

    class Viewer:
        async def get_transform(self):
            return NS(translation_x=-at[0], translation_y=-at[1])

        async def pan(self, dx, dy=0):
            at[0], at[1] = at[0] - dx, at[1] - dy
    app.viewer = Viewer()

    def draw():
        app.scale = 784 / 842 * app.zoom                              # 100%: the whole page
        if app.page_mode():                                           # by page: the fit, never the zoom
            app.scale = app.fit_scale(app.full_fit)
        elif not app.zoom_custom and app.full_fit == "width":
            app.follow_fit()
            app.scale = 784 / 842 * app.zoom
        app.page_views = [ft.Container(width=595 * app.scale, height=842 * app.scale) for _ in range(pages)]
        app.draw_full(main.PAGE_GAP)
    app.draw = draw
    app.zoom = zoom
    draw()
    return app, at


def test_full_screen_moves_by_dragging_and_zooms_with_buttons():
    import asyncio
    import main
    app, at = full_screen_app(zoom=1.25, turn="scroll")
    real = object.__new__(main.App)
    real.build_full_view()
    assert real.viewer.pan_enabled and not real.viewer.scale_enabled          # two fingers never zoom
    assert tuple(round(v) for v in app.full_size) == (999, 3 * 980 + 2 * main.PAGE_GAP + 32)

    async def scene():
        await app.full_go(50, 900)
        assert at == [0, 900]                                                 # as wide as the screen: not sideways
        await app.full_go(None, 1e6)
        assert at == [0, app.full_size[1] - 800]
        await app.full_go(0, 500)
        middle = await app.middle()
        for _ in range(3):
            await app.step_zoom(1)
        assert app.zoom == 2.0 and app.zoom_text.content.value == "200%" and round(app.full_size[0]) == 1108
        assert all(abs(a - b) < 2e-3 for a, b in zip(await app.middle(), middle))       # around what was in the middle
        await app.full_go(100, None)
        assert at[0] == 100                                                   # wider than the screen: now sideways too
        for _ in range(9):
            await app.step_zoom(1)
        assert app.zoom == 3.0
        await app.set_zoom(1.0)
        assert at[0] == 0
    asyncio.run(scene())


def test_enlarged_it_always_scrolls():
    """Continuous and enlarged: the pages follow one another, a tap turns nothing, keys and pedal go on by a screen."""
    import asyncio
    from types import SimpleNamespace as NS
    app, at = full_screen_app(turn="scroll")
    app.current_page = 1
    app.draw()
    tap = NS(global_position=NS(y=700), local_position=None)

    async def scene():
        await app.scroll_to_page(1, 0)                                         # continuous: on the second page
        await app.set_zoom(1.5)
        assert not app.single_mode() and app.full_size[1] > 3 * 1100
        assert (await app.middle())[0] == 1                                    # still on the second page
        before = list(at)
        await app.on_single_tap(tap)
        assert at == before and app.current_page == 1
        await app.turn_page(1)
        assert abs(at[1] - before[1] - 800 * 0.85) < 1e-6
        for _ in range(9):
            await app.turn_page(1)
        assert at[1] == app.full_size[1] - 800 and not await app.full_scroll(1)
        await app.set_zoom(1.0)
        assert not app.single_mode() and (await app.middle())[0] == 2           # the page reached, whole again
    asyncio.run(scene())


def test_continuous_full_screen_stops_between_two_pages():
    """100% is the whole page in both ways; in the continuous one the pages follow one another, and a tap turns nothing."""
    import asyncio
    from types import SimpleNamespace as NS
    app, at = full_screen_app(turn="scroll")
    page, gap = app.page_views[0].height, app.full_gap
    assert page <= 800 and not app.single_mode() and app.full_size[1] == 3 * page + 2 * gap + 800 - page

    async def scene():
        await app.full_go(None, page / 2)                                      # half of the first, half of the second
        assert at[1] == page / 2
        before = list(at)
        await app.on_single_tap(NS(global_position=NS(y=700), local_position=None))
        assert at == before
        await app.turn_page(1)
        assert app.current_page in (1, 2) and abs(at[1] - app.current_page * (page + gap)) < 1
        await app.turn_page(-1)
        app.live = object()
        assert not app.single_mode()                                           # live follows the mode chosen too
    asyncio.run(scene())


def test_entering_full_screen_moves_nothing():
    """The first page begins centred, at position zero; the real room told by Flet draws it again around the same page, and
    across nothing is ever wider than that room unless the sheet itself is."""
    import asyncio
    from types import SimpleNamespace as NS
    app, at = full_screen_app(turn="scroll")
    drawn = app.draw

    def draw():
        app.page.width, app.page.height = app.viewport()
        drawn()
    app.draw = draw

    async def scene():
        app.full_start = 0
        await app.scroll_to_page(0, 1)
        assert at == [0, 0] and app.page_corner(0)[1] == (800 - app.page_views[0].height) / 2
        await app.on_full_size(NS(width=960, height=790))                       # less than the window: insets, a notch…
        assert app.viewport() == (960, 790) and app.full_size[0] == 959 and at == [0, 0]
        app.full_start = 2                                                     # entered on the third page
        await app.on_full_size(NS(width=900, height=800))
        step = app.page_views[0].height + app.full_gap
        assert app.current_page == 2 and abs(at[1] - 2 * step) < 1 and at[0] == 0
        app.on_full_touched(None)
        await app.full_go(None, step * 1.5)
        await app.on_full_size(NS(width=1200, height=800))                     # the tablet turned: where the reader was
        assert abs(at[1] - step * 1.5) < 1.5
        count = at[1]
        await app.on_full_size(NS(width=1200, height=800))
        assert at[1] == count
    asyncio.run(scene())


def test_room_before_flet_tells_it():
    from types import SimpleNamespace as NS
    import flet as ft
    app, _ = full_screen_app()
    app.full_room, app.page = None, NS(width=1194, height=830)
    assert app.viewport() == (1174, 810)                                       # Flet's own padding around a page
    app.page.media = NS(padding=ft.Padding(left=0, top=24, right=0, bottom=20))
    assert app.viewport() == (1174, 766)


def test_a_page_that_fits_cannot_be_dragged_away():
    import asyncio
    app, at = full_screen_app()
    assert app.full_size == (999, 799)                                         # a point less: Flutter does not move it
    asyncio.run(app.full_go(300, 300))
    assert at == [0, 0]


def test_single_page_fullscreen():
    """Full screen: a tap above the middle of the screen goes back, below it ahead;
    the page is whole on screen, inside the safe areas, and starts from the one in view."""
    import flet as ft
    import main
    assert Settings().page_turn == "scroll" and "page_turn" not in Settings().layout_options()
    assert Settings.from_json(Settings(page_turn="single").to_json()).page_turn == "single"
    assert Settings.from_json('{"page_turn": "flip"}').page_turn == "scroll"
    assert [main.tap_turn(y, 800) for y in (0, 399, 400, 799)] == [-1, -1, 1, 1]
    for w, h in ((1194, 834), (834, 1194), (390, 844)):
        for insets in (None, ft.Padding(left=0, top=47, right=0, bottom=34)):
            for size in ((595.3, 841.9), (841.9, 595.3)):
                k = main.single_page_scale(size, w, h, insets)
                assert size[0] * k <= w and size[1] * k <= h - (81 if insets else 0)
    assert [main.visible_page(o, 800, 1000, 3) for o in (0, 700, 1018, 2100, 9999)] == [0, 1, 1, 2, 2]


def test_sync_icon_colours():
    """Sync button: orange while running, green when complete, red for problems, grey when out of reach or never run."""
    import main
    from modernsheet import sync as S
    from modernsheet import ui_icons as ic
    R = S.Report
    for syncing, report, want in (
            (True, None, ("refresh-cw", main.SYNC_RUNNING)), (True, R(conflicts=["x"]), ("refresh-cw", main.SYNC_RUNNING)),
            (False, None, ("cloud", ic.COLOR)), (False, R(), ("cloud-check", main.SYNC_DONE)),
            (False, R(offline=True, errors=["no network"]), ("cloud-off", ic.COLOR)),
            (False, R(errors=["x"]), ("cloud-alert", main.SYNC_PROBLEM)),
            (False, R(conflicts=["x"]), ("cloud-alert", main.SYNC_PROBLEM)),
            (False, R(auth_required=True, errors=["x"]), ("cloud-alert", main.SYNC_PROBLEM))):
        assert main.sync_look(syncing, report) == want and want[0] in ic.NAMES


def test_full_screen_waits_for_the_new_size():
    """Right after a drawing Flet's viewer still stops at the edges of the old content: the move is repeated."""
    import asyncio
    from types import SimpleNamespace as NS
    app, at = full_screen_app(zoom=1.25, turn="scroll")
    edge = [100.0]

    class Late:
        async def get_transform(self):
            return NS(translation_x=-at[0], translation_y=-at[1])

        async def pan(self, dx, dy=0):
            at[1] = min(at[1] - dy, edge[0])
            edge[0] = 1e6                                  # the new size arrives after the first try
    app.viewer = Late()
    asyncio.run(app.full_go(None, 900))
    assert at[1] == 900


def test_back_and_on_only_where_there_is_somewhere_to_go():
    import asyncio
    from types import SimpleNamespace as NS
    app, at = full_screen_app()

    def buttons():
        return not app.back_btn.disabled, not app.on_btn.disabled
    assert buttons() == (False, True)                                          # one page at a time, the first of three
    for page, want in ((1, (True, True)), (2, (True, False))):
        app.current_page = page
        app.draw()
        assert buttons() == want
    app.live = NS(at=0, places=[0, 1])                                          # live: the last page of the first song…
    app.draw()
    assert buttons() == (True, True)
    app.live.at = 1
    app.draw()
    assert buttons() == (True, False)                                          # …and of the last one
    app, at = full_screen_app(turn="scroll")

    async def scene():
        assert buttons() == (False, True)
        await app.full_go(None, 300)
        assert buttons() == (True, True)                                       # half of the first: back to its top
        await app.full_go(None, 1e9)
        assert buttons() == (True, False)
        await app.turn_page(-1)
        await app.turn_page(-1)
        assert at[1] == 0 and buttons() == (False, True)
    asyncio.run(scene())
    app, _ = full_screen_app(pages=1)
    assert buttons() == (False, False)


def test_full_screen_with_a_client_that_does_not_tell_where_the_sheet_is():
    """The preview app of a tablet may be older than the app: without get_transform "back" saw the sheet always at the top."""
    import asyncio
    from types import SimpleNamespace as NS
    app, at = full_screen_app(turn="scroll")

    class Old:
        async def get_transform(self):
            raise RuntimeError("Exception: Unknown InteractiveViewer method: get_transform")

        async def reset(self):
            at[:] = [0.0, 0.0]

        async def pan(self, dx, dy=0):
            at[0], at[1] = at[0] - dx, at[1] - dy

        def update(self):
            pass
    app.viewer = Old()
    step = app.page_views[0].height + app.full_gap

    async def scene():
        for d, page in ((1, 1), (1, 2), (-1, 1), (-1, 0)):
            await app.turn_page(d)
            assert app.current_page == page and abs(at[1] - page * step) < 1
        app.on_full_touched(NS(local_focal_point=NS(x=100, y=600)))             # a finger drags it up by 400
        app.on_full_dragged(NS(local_focal_point=NS(x=100, y=200)))
        assert await app.full_position() == (0, 400)
    asyncio.run(scene())


def test_appearance_panel_tabs_and_lyrics_view():
    """One tab at a time; in the lyrics view the options without effect are not there, the columns only there."""
    import look_panel
    p = _panel()
    for name in look_panel.TABS:
        p.show_look_tab(name, update=False)
        assert [n for n, c in p.look_pages.items() if c.visible] == [name]
    assert set(p.size_texts) == {"staff_size", "chord_size", "lyric_size", "note_size", "row_spacing"}
    for view in ("lyrics", "lead"):
        p.look_for_view(view)
        assert {p.width_row.visible, p.notation_row.visible, p.staff_stepper.visible} == {view == "lead"}
        assert p.hide_row.visible == (view == "lyrics")                    # columns and page: in both views


def test_appearance_on_a_grid_of_chords():
    """The grid style, or a song that is only a chordsheet.com draft (always drawn as a grid): the options that change
    nothing there stay, greyed and not active (staff, lyrics, notation; for such a draft also view and
    style); sizes of chords and annotations, rows, bars, symbols and the grid's fonts work (SPEC §8.2)."""
    import look_panel

    def off(p):
        return {name for name, row in (("view", p.view_row), ("theme", p.theme_row), ("colors", p.colors_row),
                                       ("notation", p.notation_row), ("staff", p.staff_stepper),
                                       ("lyrics", p.lyric_stepper)) if row.disabled}
    assert off(_panel()) == set()
    grid = _panel({"theme": "grid"})
    assert off(grid) == {"notation", "staff", "lyrics"}                # section colours work on the grid too
    assert grid.staff_stepper.opacity == look_panel.OFF_OPACITY and not grid.width_row.disabled
    grid.look_for_view("lyrics")                                   # the lyrics view of a grid song: words, all as usual
    assert off(grid) == set()
    chart = _panel({look_panel.CHART_ONLY: True})
    assert off(chart) == {"view", "theme", "notation", "staff", "lyrics"}
    assert chart.theme_seg.selected == ["grid"] and chart.view_seg.selected == ["chords"]      # as it is drawn
    assert [s.value for s in chart.font_seg.segments] == ["brush", "hand"] and chart.look_value("font") == "brush"
    chart.font_seg.pick("hand")
    assert chart.header_values() == {"font": "hand"}
    chart.font_seg.pick("brush")
    assert "font" not in chart.trial                                 # the grid's own font: no change



def test_appearance_on_a_song_that_is_only_an_external_file(tmp_path):
    """A song that is only an external file ({ext}, no sections; SPEC §2.2c, §8.2): every option that does nothing on it
    greyed and not active; a text keeps style, font and orientation (its header and page), a PDF only orientation.
    With sections written after it, all as usual."""
    import look_panel
    import main
    (tmp_path / "a.txt").write_text("C  G\nla la\n")
    (tmp_path / "b.pdf").write_bytes(b"%PDF-1.4")
    head = "{format: v2}\n{title: X}\n"

    def look(src):
        return main.App.build(head + src, 0, {}, tmp_path)[3][1]
    assert look("{ext: a.txt}\n")[look_panel.EXT_ONLY] == "text"
    assert look("{draft: $tmp=b.pdf}\n")[look_panel.EXT_ONLY] == "pdf"
    assert look_panel.EXT_ONLY not in look("{ext: a.txt}\n{start_of_verse}\n| [C] |\n{end_of_verse}\n")
    for kind, on in (("text", {"theme", "font", "orientation"}), ("pdf", {"orientation", "pdf_notes"})):
        p = _panel({look_panel.EXT_ONLY: kind})
        assert {k for k, row in p.look_rows.items() if not row.disabled} == on, kind
        assert all(row.opacity == look_panel.OFF_OPACITY for k, row in p.look_rows.items() if k not in on)
    assert set(_panel().look_rows) == set(look_panel.LOOK_KEYS)


def test_appearance_hides_the_notes_on_a_pdf(tmp_path):
    """Appearance › Page › Notes on the PDF (SPEC §2.2d): the row only for a song with notes over its external PDF;
    Hide is a trial written as {pdf_notes: hide} (Show, the default, takes it away); the engine then draws the pages
    without them."""
    import look_panel
    import main
    from modernsheet import layout, parse
    from modernsheet.pdf import pdf_bytes
    (tmp_path / "b.pdf").write_bytes(pdf_bytes(layout(parse("{title: B}\n{start_of_verse}\n| [C] |\n{end_of_verse}\n"))))
    head = "{format: v2}\n{title: X}\n{ext: b.pdf}\n"
    marked = head + "{highlight: 1 yellow 30 72,96 240,94}\n"
    assert main.App.build(marked, 0, {}, tmp_path)[3][1].get(look_panel.HAS_PDF_NOTES)
    assert not main.App.build(head, 0, {}, tmp_path)[3][1].get(look_panel.HAS_PDF_NOTES)
    assert not _panel({"view": "lead"}).look_rows["pdf_notes"].visible
    p = _panel({look_panel.HAS_PDF_NOTES: True})
    assert p.look_rows["pdf_notes"].visible and p.look_value("pdf_notes") == "show"
    p.set_look("pdf_notes", "hide")
    assert p.header_values() == {"pdf_notes": "hide"}
    moved = _panel({look_panel.HAS_PDF_NOTES: True, look_panel.PDF_MOVED: True})   # transposed: off by default
    assert moved.look_value("pdf_notes") == "hide"
    moved.set_look("pdf_notes", "show")
    assert moved.trial == {"pdf_notes": "show"} and moved.header_values() == {"pdf_notes": "show"}
    q = _panel({look_panel.HAS_PDF_NOTES: True, "pdf_notes": "hide"})
    q.set_look("pdf_notes", "show")
    assert q.header_values() == {"pdf_notes": ""}

    def marks_drawn(text):
        dl = layout(parse(text, base_dir=tmp_path))
        return sum(o[0] not in ("image", "text") for o in dl.pages[0])
    assert marks_drawn(marked) > marks_drawn(marked.replace("{ext:", "{pdf_notes: hide}\n{ext:"))
    assert not parse(marked.replace("{ext:", "{pdf_notes: hide}\n{ext:"), base_dir=tmp_path).warnings

def DEFAULT_SHOW(p):
    p.set_look("chords", "show")
    return "chords" not in p.trial                                             # showing them is what a song does


def _panel(song_look=None):
    import look_panel
    from modernsheet.settings import Settings

    class Panel(look_panel.LookPanel):
        def run(self, coro):
            coro.close() if hasattr(coro, "close") else None

        async def render(self):
            pass
    p = Panel()
    p.opts = Settings().layout_options()
    p.build_look_panel()
    p.song_look = dict(song_look or {})
    p.show_look()
    return p


def test_appearance_every_option_is_a_trial_saved_in_one_go():
    """Preferences < the song's directives < the panel's trial; one Save writes every change, a default takes the
    directive away; choosing again what the song shows is no change."""
    from types import SimpleNamespace as NS
    p = _panel({"theme": "clean", "chord_size": 120, "view": "lyrics"})
    assert p.look_value("theme") == "clean" and p.look_value("chord_size") == 120 and p.look_value("view") == "lyrics"
    assert p.look_value("chord_symbols") == "text" and p.look_value("columns") == "1" and p.look_value("row_spacing") == 100
    assert p.look_save.disabled and not p.look_drop.visible
    for seg, value in ((p.theme_seg, "realbook"), (p.jazz_seg, "jazz"), (p.columns_seg, "2"), (p.view_seg, "lead"),
                       (p.orient_seg, "landscape"), (p.notation_seg, "tab"), (p.colors_seg, "by_type"), (p.names_seg, "italian"),
                       (p.width_seg, "fit")):
        seg.pick(value)
    p.hide_seg.pick("hide")
    assert p.trial.pop("chords") == "hide" and p.header_values() and DEFAULT_SHOW(p)
    p.step_look("chord_size", -10)
    p.step_look("row_spacing", 30)
    p.step_look("staff_size", 10)
    p.step_look("staff_size", -10)                                             # back to what the song shows: no change
    assert p.trial == {"theme": "realbook", "chord_symbols": "jazz", "columns": "2", "view": "lead", "orientation": "landscape",
                       "notation": "tab", "label_colors": "by_type", "note_names": "italian", "bar_width": "fit",
                       "chord_size": 110, "row_spacing": 130}
    assert not p.look_save.disabled and p.look_drop.visible and "11" in p.look_note.value
    assert all(t.content.value.endswith(" •") for t in p.look_tabs.values())
    assert p.header_values() == {"theme": "realbook", "chord_symbols": "jazz", "columns": "2", "view": "",
                                 "orientation": "landscape", "notation": "tab", "label_colors": "by_type",
                                 "note_names": "italian", "bar_width": "fit", "chord_size": "110%", "row_spacing": "wide"}
    assert p.trial_meta()["row_spacing"] == "130%"
    p.jazz_seg.pick("text")                    # the song's own again
    assert "chord_symbols" not in p.trial
    p.drop_look()
    assert p.trial == {} and p.look_save.disabled and not any(t.content.value.endswith(" •") for t in p.look_tabs.values())


def test_appearance_saved_in_the_header():
    from modernsheet import blocks, parse
    p = _panel()
    p.set_look("theme", "clean")
    p.set_look("columns", "2")
    p.set_look("chord_size", 130)
    text = "{format: v1}\n{title: T}\n{view: lyrics}\n\nLa [G]luna\n"
    new, _ = blocks.update_header(text, p.header_values())
    song = parse(new)
    assert not nokey(song)
    assert (song.meta["theme"], song.meta["columns"], song.meta["chord_size"], song.meta["view"]) == ("clean", "2", 130, "lyrics")
    assert new.index("{view: lyrics}") < new.index("{columns: 2}") < new.index("{theme: clean}") < new.index("{chord_size")

def test_line_numbers_follow_the_wrapped_rows():
    """The editor's numbers stand on the first visual row of every source line, wrapped as the caret is."""
    text = "{title: T}\n" + "parola " * 30 + "\n\nfine"
    rows = syntax.rows_per_line(text, 40)
    assert len(rows) == 4 and rows[0] == 1 and rows[1] > 1 and rows[2:] == [1, 1]
    starts = [0]
    for n in rows[:-1]:
        starts.append(starts[-1] + n)
    offsets = [0]
    for line in text.split("\n")[:-1]:
        offsets.append(offsets[-1] + len(line) + 1)
    assert [syntax.caret_row_col(text, o, 40)[0] for o in offsets] == starts


def test_warning_click_goes_to_its_line():
    """A click on a warning runs goto_line (it is a coroutine: called bare, it did nothing)."""
    src = (Path(__file__).resolve().parents[1] / "src" / "main.py").read_text(encoding="utf-8")
    assert "self.run(self.goto_line(n))" in src and "lambda e, n=line: self.goto_line(n)" not in src


def test_appearance_trial_goes_over_the_song():
    """App.build: the trial wins over the song's directives (and notation over its sections' own)."""
    import main
    from modernsheet.settings import Settings
    text = ("{title: T}\n{theme: clean}\n{chord_size: 80%}\n\n{start_of_verse}\n{notation: staff}\n{start_of_notes}\n"
            "| [C] C4 D E F |\n{end_of_notes}\n{end_of_verse}\n")
    opts = Settings().layout_options()
    dl, _, _, (_, song_look, _, _, _) = main.App.build(text, 0, opts, None)
    assert song_look == {"theme": "clean", "chord_size": 80}
    fonts = {o[4] for o in dl.pages[0] if o[0] == "text"}
    dl2, _, _, (_, look2, _, _, _) = main.App.build(text, 0, opts, None, {"theme": "realbook", "chord_size": 130,
                                                                     "notation": "tab"})
    assert look2 == song_look                                                   # what the song says, not the trial
    assert {o[4] for o in dl2.pages[0] if o[0] == "text"} != fonts              # MS Hand again
    dl3, *_ = main.App.build(text, 0, opts, None, {"theme": "realbook", "chord_size": 130})
    assert dl3.pages != dl2.pages                                               # the tablature, over the section's staff


def test_appearance_fonts_follow_the_style():
    """Font: the choices of the style shown; a font of the other style goes when the style changes; the style's own
    font takes the directive away."""
    from types import SimpleNamespace as NS
    p = _panel()
    assert [s.value for s in p.font_seg.segments] == ["hand", "brush"] and p.look_value("font") == "hand"
    p.font_seg.pick("brush")
    assert p.trial == {"font": "brush"} and p.header_values() == {"font": "brush"}
    p.theme_seg.pick("clean")
    assert "font" not in p.trial and [s.value for s in p.font_seg.segments] == ["sans", "engraved", "legible"]
    assert p.look_value("font") == "sans"
    p.set_look("font", "engraved")
    p.set_look("theme", "realbook")                                            # back: engraved is not a Fake Book font
    assert p.trial == {} and p.look_value("font") == "hand"
    q = _panel({"theme": "clean", "font": "engraved"})
    q.set_look("font", "sans")
    assert q.header_values() == {"font": ""}                                   # the style's own: no directive
    # the lyrics view: Clean in Legible when the song does not say (SPEC §4.9); Sans then needs its directive
    r = _panel({"view": "lyrics"})
    assert r.look_value("theme") == "clean" and r.look_value("font") == "legible"
    r.set_look("font", "sans")
    assert r.header_values() == {"font": "sans"}
    r.set_look("font", "legible")
    assert r.header_values() in ({}, {"font": ""})
    r.set_look("theme", "realbook")
    assert r.look_value("font") == "hand"


def test_completion_writes_only_the_tag():
    """A {start_of_…} from the popup writes its opening tag alone, an {end_of_…} its closing tag alone, where they are
    typed: never a whole block (SPEC §8.2, from 0.106.2)."""
    by = {c.name: c for c in syntax.directives()}
    head = "{title: X}\n{key: G}\n\n"
    for name in ("start_of_chorus", "start_of_notes", "start_of_midi"):
        text = head + "{start_of_"
        new, a, b = syntax.apply(text, len(text), by[name])
        assert new.count("\n") == text.count("\n") and "end_of" not in new, name
    assert syntax.apply(head + "{start_of_n", len(head) + 10, by["start_of_notes"])[0] == head + "{start_of_notes}"
    src = head + "{start_of_verse: A}\n| [C] |\n{sta\n| [D] |\n{end_of_verse}\n"
    new, a, b = syntax.apply(src, src.index("{sta\n") + 4, by["start_of_chorus"])
    assert new == src.replace("{sta\n", "{start_of_chorus: Ritornello}\n") and new[a:b] == "Ritornello"


def test_visual_editor_switches_between_chords_and_notes():
    """The visual editor of a section (visual_editor.py): a tap on a note shows the note palette on its block, a tap
    on a chord the chord palette; changes of both are one text, undone and redone across the two; Apply gives the
    section's text. A block entered and left unchanged is written as it was."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit
    from visual_editor import VisualDialog, notes_blocks

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

    class Tap:
        def __init__(self, hit):
            self.local_position = type("P", (), {"x": hit[3] + hit[5] / 2, "y": hit[4] + hit[6] / 2})()

    text = ("{title: X}\n{key: C}\n{time: 4/4}\n\n{start_of_verse: Strofa}\n| [C] | [Am] | [F] | [G7] |\n"
            "{start_of_notes}\n| [C]C4 E G E | [G7]D4 F G B |\n{end_of_notes}\n| [C] | [F] | [G7] | [C] |\n"
            "{end_of_verse}\n")
    lines = text.splitlines()
    found = chords_edit.find_section(text, 5)
    sec = lines[found.start:found.end + 1]
    assert notes_blocks(sec) == [(2, 4)]
    d = VisualDialog(Page(), lines[:found.start], found, sec, {}, caret_line=1)
    d.draw()
    assert d.mode == "chords" and d.chord_palette.visible and not d.note_palette.visible
    d.tap(Tap(next(h for h in d.all_hits if h[0] == "note")))
    assert d.mode == "notes" and d.note_palette.visible and not d.chord_palette.visible
    assert "\n".join(d.current_lines()) == d.original                     # entered, not changed: as written
    d.notes.do(lambda: d.notes.ed.step(1))
    assert len(d.undos) == 1
    d.tap(Tap(next(h for h in d.all_hits if h[0] == "chord" and d.region(h[1])[0] == "chords" and h[1] >= 2)))
    assert d.mode == "chords" and d.chord_palette.visible
    d.chords.do(lambda: d.chords.ed.set_name("Dm7"))
    now = "\n".join(d.current_lines())
    assert "[Dm7]" in now and "[C] D E G E" in now and len(d.undos) == 2
    d.step(d.undo)
    assert "[Dm7]" not in "\n".join(d.current_lines())
    d.step(d.undo)
    assert "\n".join(d.current_lines()) == d.original and d.mode == "notes"
    d.step(d.redo)
    d.step(d.redo)
    assert "\n".join(d.current_lines()) == now
    new = "\n".join(lines[:found.start] + d.current_lines() + lines[found.end + 1:]) + "\n"
    assert parse(new).warnings == []
    on_block = VisualDialog(Page(), lines[:found.start], found, sec, {}, caret_line=3, block=0)
    assert on_block.mode == "notes"                                         # opened on the notes at the caret
    # a chord over a note of the block: its own palette, changing that note's chord
    on_block.draw()
    nc = [h for h in on_block.all_hits if h[0] == "notechord"]
    assert [(h[1], h[2]) for h in nc] == [(4, 0), (5, 0)]                  # bars 5 and 6 of the section: [C] and [G7]
    on_block.tap(Tap(nc[1]))
    assert on_block.on_chord and on_block.chord_palette.visible and not on_block.note_palette.visible
    assert on_block.nc_chord() == "G7"
    on_block.do(lambda: on_block.nc_quality("m7"))
    on_block.do(lambda: on_block.nc_root("A"))
    assert on_block.nc_chord() == "Am7" and "[Am7]" in "\n".join(on_block.current_lines())
    from visual_editor import chord_parts, chord_text
    for text in ('<(C7)~ fermata "1°"', 'Am:2 "ad lib."', '"---"', "G"):
        assert chord_text(*chord_parts(text)) == text
    on_block.do(lambda: on_block.nc_set_note("1°"))                     # the annotation, kept by name and quality
    on_block.do(lambda: on_block.nc_quality("7"))
    assert on_block.nc_chord() == 'A7 "1°"' and on_block.f_note.value == "1°"
    on_block.do(lambda: on_block.nc_set_name(""))                        # no name: the annotation alone
    assert on_block.nc_chord() == '"1°"'
    on_block.do(lambda: on_block.nc_set(None))
    assert '"1°"' not in "\n".join(on_block.current_lines())
    on_block.tap(Tap(next(h for h in on_block.all_hits if h[0] == "note" and h[1] == 4)))
    assert not on_block.on_chord and on_block.note_palette.visible
    # the common fields: the same three in every palette, acting on what is chosen
    on_block.apply_lyric("la")
    on_block.refresh()
    assert on_block.f_lyric.value == "la" and not on_block.f_lyric.disabled
    on_block.do(lambda: on_block.nc_set_name("Dm"))
    on_block.do(lambda: on_block.apply_note("piano"))
    assert '[Dm "piano"]' in "\n".join(on_block.current_lines())
    on_block.tap(Tap(next(h for h in on_block.all_hits if h[0] == "chord")))
    assert on_block.mode == "chords" and not on_block.f_note.disabled
    on_block.do(lambda: on_block.apply_note("1°"))
    on_block.do(lambda: on_block.apply_lyric("parola"))
    now = "\n".join(on_block.current_lines())
    assert '"1°"' in now and "parola" in now and on_block.f_note.value == "1°"


def test_visual_editor_turns_pages_from_any_choice():
    """Next / previous page with a note chosen (or a chord): the choice goes to the first bar of the new page, with
    its palette, and the sheet stays there (it follows the cursor, which used to pull it back)."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit
    from visual_editor import VisualDialog

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass
    text = (EX / "018_accordi_e_note.chs").read_text(encoding="utf-8")
    lines = text.splitlines()
    start = next(i for i, ln in enumerate(lines) if ln.startswith("{start_of_verse"))
    found = chords_edit.find_section(text, start + 1)
    sec = lines[found.start:found.end + 1]
    for block in (0, None):                          # on the notes, on the chords
        d = VisualDialog(Page(), lines[:found.start], found, sec, {}, caret_line=2, block=block)
        d.draw()
        assert d.rows > 2 and d.first == 0
        d.turn(1)
        assert d.first == 2 and d.mode == "chords"   # the third row: bars of chords
        d.turn(-1)
        assert d.first == 0
        assert "\n".join(d.current_lines()) == d.original            # turning pages changes nothing


def test_chord_editor_rhythm_slash_button():
    """The palette's rhythm slash: C, slash, slash, G → | [C] [%] [%] [G] |, "C / / G" with the G on beat 4."""
    from modernsheet import chords_edit as ce
    sec = ce.Section(["{start_of_verse: A}", "| [C] |", "{end_of_verse}"], "C", 4, 4, "A")
    ed = ce.Editor(sec, 0)
    ed.select(0, 0)
    for name in ("/", "/", "G"):
        ed.insert(name)
    text = ed.sec.text()
    assert "| [C] [/] [/] [G] |" in text
    song = parse("{format: v2}\n{key: C}\n{time: 4/4}\n" + text)
    assert [(e.chord, e.start, e.symbol) for e in song.bars[0].events] == [
        ("C", 0.0, ""), (None, 1.0, "/"), (None, 2.0, "/"), ("G", 3.0, "")]
    assert ce.Section(["{start_of_verse: A}", "| [C] |", "{end_of_verse}"], version=1).stop == "/"     # v1
    same = ce.Editor(ce.Section(["{start_of_verse: A}", "| [C] |", "{end_of_verse}"], "C", 4, 4, "A"), 0)
    same.select(0, 0)
    for name in ("C", "G"):                                  # two equal chords: each its own place
        same.insert(name)
    assert "| [C] [C] [G] |" in same.sec.text()
    same.select(0, 1)
    same.backspace()                                         # the second C goes, not the first
    assert "| [C] [G] |" in same.sec.text()


def test_visual_editor_root_changes_the_chosen_chord():
    """In the chord palette a root changes the chosen chord (its quality, bass and duration stay); Space makes an
    empty beat [_], chosen, that a root turns into a chord. In a format-1 song (no [_]) a root adds a chord."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit
    from visual_editor import VisualDialog

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass

    class Key:
        def __init__(self, key):
            self.key, self.shift, self.meta, self.ctrl, self.alt = key, False, False, False, False

    def dialog(version):
        text = (f"{{format: v{version}}}\n{{title: X}}\n{{key: C}}\n{{time: 4/4}}\n\n{{start_of_verse: A}}\n"
                "| [D7/F#:2] [G] |\n{end_of_verse}\n")
        lines = text.splitlines()
        found = chords_edit.find_section(text, 6)
        d = VisualDialog(Page(), lines[:found.start], found, lines[found.start:found.end + 1], {}, caret_line=1,
                         version=version)
        d.draw()
        return d
    d = dialog(2)
    c = d.chords
    c.ed.select(0, 0)                                          # D7/F#:2 chosen
    c.new_chord("A")
    assert "| [A7/F#:2] [G] |" in "\n".join(d.current_lines())
    assert d.key(Key(" "))                                     # Space: an empty beat after it, chosen
    assert "| [A7/F#:2] [_] [G] |" in "\n".join(d.current_lines()) and c.ed.current().chord.name == "_"
    c.new_chord("E")
    assert "| [A7/F#:2] [E] [G] |" in "\n".join(d.current_lines())
    old = dialog(1)                                            # v1: a root adds a chord, as before
    old.chords.ed.select(0, 0)
    old.chords.new_chord("A")
    assert "| [D7/F#:2] [A] [G] |" in "\n".join(old.current_lines())


def test_visual_editor_space_on_the_notes():
    """On the notes, Space goes to the next note with its chord to fill (the chord-on-note palette, an empty frame,
    nothing written yet); a root writes the chord there."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit
    from visual_editor import VisualDialog

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass

    class Key:
        def __init__(self, key):
            self.key, self.shift, self.meta, self.ctrl, self.alt = key, False, False, False, False
    text = ("{format: v2}\n{title: X}\n{key: C}\n{time: 4/4}\n\n{start_of_verse: A}\n{start_of_notes}\n"
            "| [C]C4 E G E | [G7]D4 F G B |\n{end_of_notes}\n{end_of_verse}\n")
    lines = text.splitlines()
    found = chords_edit.find_section(text, 7)
    d = VisualDialog(Page(), lines[:found.start], found, lines[found.start:found.end + 1], {}, caret_line=1, block=0)
    d.draw()
    d.notes.ed.select(0, 0)                                    # the first note, with its C
    assert d.key(Key(" "))
    assert d.on_chord and d.chord_palette.visible and d.notes.ed.current_pos() == (0, 1) and d.nc_chord() == ""
    assert "\n".join(d.current_lines()) == d.original          # nothing written yet
    assert any(isinstance(s, type(d.overlay.shapes[-1])) for s in d.overlay.shapes)   # the empty frame
    assert d.key(Key("V"))                                       # V: the piano's F
    assert d.nc_chord() == "F" and "[F]" in "\n".join(d.current_lines())
    # a note without a chord shows the empty frame in the note palette too: a tap on it chooses that chord
    d.on_chord = False
    d.notes.ed.select(0, 2)                                    # the third note: no chord
    d.refresh()
    assert d.note_palette.visible and d.empty_frame is not None

    class Tap:
        def __init__(self, x, y):
            self.local_position = type("P", (), {"x": x, "y": y})()
    fx, fy, fw, fh = d.empty_frame
    d.tap(Tap(fx + fw / 2, fy + fh / 2))
    assert d.on_chord and d.chord_palette.visible and d.notes.ed.current_pos() == (0, 2)
    d.notes.ed.select(0, 0)                                    # a note with a chord: no empty frame
    d.refresh()
    assert d.empty_frame is None


def test_visual_editor_one_chord_palette():
    """One chord palette for the chords of the rows and the chord over a note: on a note what has no sense there
    is off (durations, symbols, bar repeats, push, tie), its marks act on the note's chord; on a symbol chosen ♯ ♭
    and the qualities are off."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit
    from visual_editor import VisualDialog

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass
    text = ("{format: v2}\n{title: X}\n{key: C}\n{time: 4/4}\n\n{start_of_verse: A}\n| [C] [_] [G] |\n"
            "{start_of_notes}\n| [C]C4 E G E |\n{end_of_notes}\n{end_of_verse}\n")
    lines = text.splitlines()
    found = chords_edit.find_section(text, 6)
    d = VisualDialog(Page(), lines[:found.start], found, lines[found.start:found.end + 1], {}, caret_line=1)
    d.draw()
    c = d.chords
    c.ed.select(0, 0)                                          # C: everything on
    d.refresh()
    assert not any(b.disabled for b in c.row_only + c.name_only)
    c.ed.select(0, 1)                                          # the [_]: no ♯ ♭ nor qualities
    d.refresh()
    assert all(b.disabled for b in c.name_only) and not any(b.disabled for b in c.row_only)
    assert d.to_notes(0, 0)
    d.notes.ed.select(0, 0)
    d.on_chord = True                                          # the C over the first note
    d.refresh()
    assert d.chord_palette.visible and all(b.disabled for b in c.row_only)
    assert not any(b.disabled for b in c.name_only)
    d.nc_toggle("fermata")
    d.nc_toggle("optional")
    assert d.nc_chord() == "(C) fermata"
    d.nc_toggle("optional")
    assert d.nc_chord() == "C fermata"
    d.refresh()
    assert c.mark_buttons["fermata"].bgcolor != c.mark_buttons["diamond"].bgcolor



def test_visual_editor_bass_switch():
    """The Bass switch of the chord palette: while on, a root is the chosen chord's bass, ♯ ♭ alter it, ⌫ removes it;
    on the chords of the rows and on the chord over a note alike. Off, the roots change the root again."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit
    from chord_editor import bass_accidental, with_bass
    from visual_editor import VisualDialog

    assert with_bass("Am7", "G") == "Am7/G" and with_bass("Am7/G", "E") == "Am7/E" and with_bass("C/E", None) == "C"
    assert bass_accidental("C/E", "b") == "C/Eb" and bass_accidental("C/Eb", "b") == "C/E"
    assert bass_accidental("C", "#") == "C" and with_bass("_", "E") == "_"

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass
    text = ("{format: v2}\n{title: X}\n{key: C}\n{time: 4/4}\n\n{start_of_verse: A}\n| [C] [G] |\n"
            "{start_of_notes}\n| [Am]A4 C E C |\n{end_of_notes}\n{end_of_verse}\n")
    lines = text.splitlines()
    found = chords_edit.find_section(text, 6)
    d = VisualDialog(Page(), lines[:found.start], found, lines[found.start:found.end + 1], {}, caret_line=1)
    d.draw()
    c = d.chords
    c.ed.select(0, 0)
    c.toggle_bass()
    c.new_chord("E")
    c.do(lambda: c.accidental("b"))
    assert c.ed.current().chord.name == "C/Eb"
    c.do(c.erase)
    assert c.ed.current().chord.name == "C"
    c.toggle_bass()
    c.new_chord("D")
    assert c.ed.current().chord.name == "D"
    assert d.to_notes(0, 0)
    d.notes.ed.select(0, 0)
    d.on_chord = True
    c.toggle_bass()
    d.nc_root("C")
    assert d.nc_chord() == "Am/C"
    d.nc_accidental("#")
    assert d.nc_chord() == "Am/C#"
    d.nc_erase()
    assert d.nc_chord() == "Am"
    c.toggle_bass()
    d.nc_root("F")
    assert d.nc_chord() == "Fm"                                # a new root keeps the quality


def test_visual_editor_quality_menu():
    """The chord quality is a menu: it shows the chosen chord's quality (empty, with the written one as a hint, when it
    is not in the menu) and changes it keeping root and bass, on the rows and on the chord over a note."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit, theory
    from chord_editor import QUALITIES
    from visual_editor import VisualDialog

    for q, _ in QUALITIES:                                     # every quality of the menu is a chord the engine reads
        assert theory.CHORD_RE.match("C" + q) and theory.CHORD_RE.match("C" + q + "/E")

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass
    text = ("{format: v2}\n{title: X}\n{key: C}\n{time: 4/4}\n\n{start_of_verse: A}\n| [C/E] [G7alt] |\n"
            "{start_of_notes}\n| [Am]A4 C E C |\n{end_of_notes}\n{end_of_verse}\n")
    lines = text.splitlines()
    found = chords_edit.find_section(text, 6)
    d = VisualDialog(Page(), lines[:found.start], found, lines[found.start:found.end + 1], {}, caret_line=1)
    d.draw()
    c, label = d.chords, d.chords.quality_label
    c.ed.select(0, 0)
    d.refresh()
    assert label.value == "maggiore"
    c.pick_quality("6/9")
    assert c.ed.current().chord.name == "C6/9/E"
    c.ed.select(0, 1)
    d.refresh()
    assert label.value == "7alt" and label.color is not None
    assert d.to_notes(0, 0)
    d.notes.ed.select(0, 0)
    d.on_chord = True
    d.refresh()
    assert label.value == "minore"
    c.pick_quality("")
    assert d.nc_chord() == "A"


def test_visual_editor_arrows_walk_all_the_bars():
    """← → walk the section's bars in order: from the chords into a notes block and out of it, onto the next page
    and back, to the first and the last bar (SPEC §8.2)."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit
    from visual_editor import VisualDialog

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass

    class Key:
        def __init__(self, k):
            self.key, self.shift, self.meta, self.ctrl, self.alt = k, False, False, False, False
    text = (Path(__file__).resolve().parents[1] / "src/examples/018_accordi_e_note.chs").read_text()
    lines = text.splitlines()
    start = next(k for k, ln in enumerate(lines) if ln.startswith("{start_of_verse"))
    found = chords_edit.find_section(text, start + 1)
    d = VisualDialog(Page(), lines[:found.start], found, lines[found.start:found.end + 1], {}, caret_line=1)
    d.draw()
    seen = []
    for _ in range(40):
        d.key(Key("Arrow Right"))
        seen.append((d.mode, d.first))
    assert ("notes", 0) in seen and seen[-1] == ("chords", 2)          # through the notes, onto the next page
    assert d.chords.ed.cur.bar == len(d.drawn_bar_lines) - 1           # it stops at the last bar
    back = []
    for _ in range(40):
        d.key(Key("Arrow Left"))
        back.append((d.mode, d.first))
    assert ("notes", 0) in back and back[-1] == ("chords", 0)
    assert (d.chords.ed.cur.bar, d.chords.ed.cur.index) == (0, 0)


def test_visual_editor_syllables_one_after_the_other():
    """Syllables as chords: a syllable tapped chooses its note and puts the typing in the Syllable field; Space or →
    writes it and goes to the next note (rests skipped), ← to the one before; a Space alone skips a syllable; the
    walk goes on from the notes to the chords of the rows. The layout records where every syllable is ("lyric")."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit
    from visual_editor import VisualDialog

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass

    class Change:
        def __init__(self, control, value):
            control.value = value
            self.control = control
    text = ("{format: v2}\n{title: X}\n{key: C}\n{time: 4/4}\n\n{start_of_verse: A}\n"
            "{start_of_notes}\n| [C]C4 D R E |\nw: la li lu\n{end_of_notes}\n| [F]uno [G]due |\n{end_of_verse}\n")
    lines = text.splitlines()
    found = chords_edit.find_section(text, 6)
    d = VisualDialog(Page(), lines[:found.start], found, lines[found.start:found.end + 1], {}, caret_line=1)
    d.draw()
    assert sorted(h[2] for h in d.all_hits if h[0] == "lyric" and h[1] == 0) == [0, 1, 3]   # la li (rest) lu
    assert any(h[0] == "lyric" and h[1] == 1 for h in d.all_hits)                          # "uno" under F
    assert d.to_notes(0, 0)
    d.notes.ed.select(0, 0)
    d.refresh()
    d.type_syllable()
    d.f_lyric.on_change(Change(d.f_lyric, "do "))              # typed over "la", then Space
    assert d.notes.ed.current().lyric == "li" and d.f_lyric.value == "li"
    d.f_lyric.on_change(Change(d.f_lyric, " "))                # Space alone: "li" stays
    assert d.notes.ed.current().lyric == "lu"                  # the rest skipped
    d.f_lyric.value = "mi"
    d.next_syllable(1)                                        # →: from the last note to the chord F of the row
    assert d.mode == "chords" and d.chords.ed.current().chord.name == "F" and d.f_lyric.value == "uno"
    d.next_syllable(-1)                                       # ←: back to the last note
    assert d.mode == "notes" and d.notes.ed.current().lyric == "mi"
    assert "w: do li mi" in "\n".join(d.current_lines())


def test_full_screen_by_page_as_wide_as_the_screen():
    """By page, as wide as the screen (SPEC §8.2): on and back go by portions of a screen, cut after the last row of
    bars that fits whole, page after page; no zoom by page; a tap's half says back or on; continuous with the width fit
    starts its zoom from the width, and − + go on from there."""
    import asyncio
    from types import SimpleNamespace as NS
    app, at = full_screen_app(turn="single")
    rows = [(0, "bar", b, -1, 40, 790 - 70 * b - 30, 550, 790 - 70 * b) for b in range(11)]   # 11 rows, 70 pt apart
    rows += [(p, "bar", 11 + b, -1, 40, 790 - 70 * b - 30, 550, 790 - 70 * b) for p in (1, 2) for b in range(11)]
    app.dl.hits = rows
    app.full_fit = "width"
    app.draw()
    k, h = app.scale, app.viewport()[1]
    assert abs(k - app.fit_scale("width")) < 1e-9 and app.page_views[0].height > h        # taller than the screen
    starts = app.full_portions()
    page0 = [s for s in starts if s < app.page_corner(1)[1]]
    assert len(page0) >= 2 and all(b - a <= h + 1e-6 for a, b in zip(page0, page0[1:]))
    top0 = app.page_corner(0)[1]
    for s in page0[1:]:                                   # every cut just after a row: never through one
        y = (s - top0) / k
        assert not any(842 - y1 < y < 842 - y0 for _, _, _, _, _, y0, _, y1 in rows[:11])

    async def scene():
        await app.full_go(None, starts[0])
        await app.turn_page(1)
        assert at[1] == starts[1]
        await app.on_single_tap(NS(global_position=NS(y=100), local_position=None))     # upper half: back
        assert at[1] == starts[0]
        await app.on_single_tap(NS(global_position=NS(y=700), local_position=None))     # lower half: on
        assert at[1] == starts[1]
        before = app.zoom
        await app.step_zoom(1)
        assert app.zoom == before                                                      # by page: no zoom
        await app.set_full_mode("scroll")                                              # continuous, as wide
        assert not app.page_mode() and abs(app.zoom - app.fit_scale("width") / app.fit_scale("page")) < 1e-9
        await app.step_zoom(1)
        assert app.zoom_custom and app.zoom > app.fit_scale("width") / app.fit_scale("page")
        await app.choose_fit("page")
        assert app.zoom == 1.0 and not app.zoom_custom and app.settings.full_fit == "page"
    asyncio.run(scene())


def test_editor_text_size():
    """− T + over the source (SPEC §8.2): kept in the settings within 10–24 points; the field, its coloured copy and
    the line numbers change together, and every style made after reads the new size."""
    import main
    from types import SimpleNamespace as NS
    assert Settings.from_json('{"editor_size": 40}').editor_size == 24
    assert Settings.from_json('{"editor_size": "big"}').editor_size == 13
    saved = []
    app = NS(settings=Settings(), run=lambda c: saved.append(c), save_settings=lambda: "saved")
    try:
        main.App.set_code_size(app, 30, save=True)       # before the editor is built
        assert main.code_size == 24 and app.settings.editor_size == 24 and saved == ["saved"]
        assert main.code_style().size == 24
        painted = []
        app.editor, app.highlight, app.numbers = NS(), NS(), NS()
        app.code_size_text, app.page = NS(value=""), NS(update=lambda: None)
        app.paint_source = lambda: painted.append(True)
        main.App.set_code_size(app, 9, save=False)
        assert main.code_size == 10 and app.code_size_text.value == "10" and painted
        assert app.editor.text_style.size == app.editor.strut_style.size == app.highlight.style.size == 10
    finally:
        main.code_size = main.CODE_SIZE


def test_visual_editor_up_down_choose_above_and_below():
    """↑ ↓ choose the element above or below at the same place (SPEC §8.2): on notes syllable, note, chord; on a
    row of chords the chord and its syllable. ⇧↑ ⇧↓ move the note a step, ⇧⌥↑ ⇧⌥↓ an octave."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit
    from visual_editor import VisualDialog

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass

    class Key:
        def __init__(self, key, shift=False, alt=False):
            self.key, self.shift, self.meta, self.ctrl, self.alt = key, shift, False, False, alt
    text = ("{format: v2}\n{title: X}\n{key: C}\n{time: 4/4}\n\n{start_of_verse: A}\n| [F] | [G] |\n{start_of_notes}\n"
            "| [C]C4 E G E | [G7]D4 F G B |\nw: la li la li\n{end_of_notes}\n{end_of_verse}\n")
    lines = text.splitlines()
    found = chords_edit.find_section(text, 8)
    d = VisualDialog(Page(), lines[:found.start], found, lines[found.start:found.end + 1], {}, caret_line=2, block=0)
    d.draw()
    d.notes.ed.select(0, 0)
    assert d.level() == "item"
    assert d.key(Key("Arrow Up")) and d.level() == "chord" and d.chord_palette.visible
    assert d.key(Key("Arrow Up")) and d.level() == "chord"                 # the top: stays
    assert d.key(Key("Arrow Down")) and d.level() == "item"
    assert d.key(Key("Arrow Down")) and d.level() == "lyric" and d.f_lyric.value == "la"
    d.f_lyric.value = "lo"
    assert d.key(Key("Arrow Up")) and d.level() == "item"                  # what was typed is written
    assert d.notes.ed.current().lyric == "lo" and d.notes.ed.current().heads == [("C", 0, 5)]
    assert d.key(Key("Arrow Up", shift=True)) and d.notes.ed.current().heads == [("C", 1, 5)]      # a semitone
    assert d.key(Key("Arrow Down", shift=True, alt=True)) and d.notes.ed.current().heads == [("C", 1, 4)]
    assert d.level() == "item"                                             # moving the note keeps the choice
    d.to_chords(0)                                                         # a row of chords: the syllable is above
    d.chords.ed.select(0, 0)
    d.draw()
    assert d.key(Key("Arrow Down")) and d.level() == "item"                # the bottom: stays
    assert d.key(Key("Arrow Up")) and d.level() == "lyric"
    assert d.key(Key("Arrow Down")) and d.level() == "item"


def test_visual_editor_fields_apply_at_once():
    """The fields of the visual editor (SPEC §2.12c): what is typed is written at once, with no ✓; the letters typed
    in one field on one place are one undo step."""
    import sys
    from pathlib import Path
    from types import SimpleNamespace as NS
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit
    from visual_editor import VisualDialog

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass
    text = ("{format: v2}\n{title: X}\n{key: C}\n{time: 4/4}\n\n{start_of_verse: A}\n{start_of_notes}\n"
            "| [C]C4 E G E |\n{end_of_notes}\n{end_of_verse}\n")
    lines = text.splitlines()
    found = chords_edit.find_section(text, 7)
    d = VisualDialog(Page(), lines[:found.start], found, lines[found.start:found.end + 1], {}, caret_line=1, block=0)
    d.draw()
    d.notes.ed.select(0, 0)
    d.refresh()
    assert len(d.f_lyric.suffix_icon.controls) == 2                     # the X (and a margin): no ✓
    d.lyric_mode = True
    for typed in ("s", "so", "sol"):
        d.f_lyric.value = typed
        d.lyric_change(NS(control=d.f_lyric))
    assert d.notes.ed.current().lyric == "sol" and "w: sol" in "\n".join(d.current_lines())
    for typed in ("p", "pp"):                                            # the annotation field, on the note's chord
        d.f_note.value = typed
        d.f_note.on_change(NS(control=d.f_note))
    assert '[C "pp"]' in "\n".join(d.current_lines())
    d.undo()                                                             # the annotation, all of it
    assert "pp" not in "\n".join(d.current_lines()) and "w: sol" in "\n".join(d.current_lines())
    d.undo()                                                             # the syllable, all of it
    assert "w:" not in "\n".join(d.current_lines())


def test_note_editor_keys_are_a_piano():
    """The computer's keyboard on the notes (SPEC §2.12c): Z X C V B N M / S D G H J write the piano's notes; the
    letters of the notes' names no longer do (A, F, E…), nor + - 0 (♯ ♭ ♮)."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import notes_edit as ne
    from note_editor import NoteDialog

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass

    class Key:
        def __init__(self, key, shift=False):
            self.key, self.shift, self.meta, self.ctrl, self.alt = key, shift, False, False, False
    d = NoteDialog(Page(), ne.Block.read("{start_of_notes}\n{end_of_notes}", "C", 4, 4), {})
    d.palette()
    d.draw = lambda: None
    d.history_buttons = lambda: None
    assert d.key(Key("z")) and d.key(Key("S")) and d.key(Key("M"))
    assert [e.heads[0] for e in d.ed.block.measures[0].events[:3]] == [("C", 0, 4), ("C", 1, 4), ("B", 0, 3)]
    assert not d.key(Key("A")) and not d.key(Key("F")) and not d.key(Key("E"))
    assert not d.key(Key("+")) and not d.key(Key("0"))         # no ♯ ♭ ♮ keys: the piano writes the accidentals
    d.label_piano()
    assert d.piano_buttons[1].content.controls[-1].value == "S" and d.piano_buttons[1].tooltip.startswith("C♯")


def test_note_palette_is_a_grid():
    """The note palette (SPEC §2.12c) as a grid without gaps: Keyboard + Edit | Rest over Duration, then More + the
    fields; its groups' widths add up (the edges line up). Narrower: the columns stacked; very narrow: wrapping."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    import note_editor as N
    from modernsheet import notes_edit as ne

    class Page:
        width, overlay = 1300, []

        def update(self, *a):
            pass

    assert N.PIANO_W + N.GROUP_GAP + N.RIGHT_W == N.GRID_W
    assert N.EDIT_W == N.RIGHT_W and 9 * N.FIG_W + 8 * 6 + 20 == N.RIGHT_W
    assert 3 * N.MORE_W + 40 + 3 * 6 + 20 == N.PIANO_W
    for width, kind in ((1080, "grid"), (800, "stacked"), (400, "wrap")):
        d = N.NoteDialog(Page(), ne.Block.read("{start_of_notes}\n{end_of_notes}", "C", 4, 4), {})
        d.width = width
        pal = d.palette()
        groups = pal.controls[0].controls
        if kind == "wrap":
            assert d.fields_slot is None and len(groups) == 5
        else:
            assert d.fields_slot is not None and len(groups) == 1
            assert len(groups[0].controls) == (2 if kind == "grid" else 5)
            slot = N.RIGHT_W - N.REST_W - N.GROUP_GAP           # beside Rest
            assert d.chord in d.fields_slot.controls and d.chord.width == (slot - 18 - 20) / 2


def test_chord_palette_keyboard_and_grid():
    """The chord palette (SPEC §8.2) as the note palette: the Keyboard gives roots spelt in the key (Bb in F, A# in
    C, ♯/♭ switches), ↑ ↓ transpose a semitone, Edit is the notes' one (‹ Bar … ||), and it is a grid whose bottom
    row (Symbols, Marks) is as wide as the Keyboard."""
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    import note_editor as N
    from chord_editor import ChordDialog, enharmonic, piano_root, transpose_name

    assert piano_root(10, "F") == "Bb" and piano_root(10, "C") == "A#" and piano_root(1, "E") == "C#"
    assert transpose_name("C7/E", 1, "F") == "Db7/F" and transpose_name("Bbmaj7", -1, "C") == "Amaj7"
    assert enharmonic("A#7") == "Bb7" and enharmonic("C#m7/G#", bass=True) == "C#m7/Ab" and enharmonic("C") == "C"

    class Page:
        width, overlay = 1300, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass
    sec = ce.Section(["{start_of_verse: A}", "| [C] | [F] |", "{end_of_verse}"], "C", 4, 4, "A", version=2)
    d = ChordDialog(Page(), sec, {}, 0)
    d.width = 1080
    pal = d.palette()
    d.ed.select(0, 1)                                       # the C
    d.piano(10)                                             # A#: the key of C has no flats
    assert d.ed.current().chord.name == "A#"
    d.do(d.switch_enharmonic)
    assert d.ed.current().chord.name == "Bb"
    d.do(lambda: d.transpose(-1))
    assert d.ed.current().chord.name == "A"
    grid = pal.controls[0].controls[0]
    top, bottom = grid.controls
    assert top.controls[0].width == N.PIANO_W and sum(g.width for g in bottom.controls[0].controls) + \
        N.GROUP_GAP == N.PIANO_W
    assert d.fields_slot.width == N.RIGHT_W and d.name in d.fields_slot.controls
    d.ed.select(0, 0)
    d.do(d.ed.add_bar_before)
    assert len(d.ed.sec.bars) == 3
    d.do(d.erase)                                           # ⌫ at the start of the empty bar: it goes
    assert len(d.ed.sec.bars) == 2


def test_rename_folder_stops_a_running_sync(tmp_path):
    """Renaming a folder during a long sync (SPEC §8.3b) does not wait for its end: the sync is asked to stop after the
    file in hand, the folder is renamed as soon as it has, and a new sync starts (it goes on from the saved progress)."""
    import asyncio
    import threading
    import main
    root = tmp_path / "lib"
    (root / "Vecchia").mkdir(parents=True)
    (root / "Vecchia" / "a.chs").write_text("{title: A}\n")
    app = object.__new__(main.App)
    stop = threading.Event()
    toasts, synced = [], []
    app.root, app.cwd, app._syncing = root, root, True
    app._running_syncer = type("S", (), {"stop": stop})()
    app.sync_state = lambda: None
    app.rescan = lambda: None
    app.toast = toasts.append
    app.run = lambda coro: (coro.close(), synced.append(True))

    async def ask(title, content, buttons):
        content.controls[0].value = "Nuova"
        return "ok"
    app.ask = ask

    async def scene():
        async def sync_running():                    # the sync's thread: it ends once asked to stop
            while not stop.is_set():
                await asyncio.sleep(0.05)
            app._syncing = False
        running = asyncio.ensure_future(sync_running())
        t0 = asyncio.get_running_loop().time()
        await app.rename_folder(root / "Vecchia")
        await running
        return asyncio.get_running_loop().time() - t0
    took = asyncio.run(scene())
    assert stop.is_set() and took < 2
    assert (root / "Nuova" / "a.chs").is_file() and not (root / "Vecchia").exists()
    assert synced and not any("riprova" in t or "try again" in t for t in toasts)


def test_window_leaving_full_screen_by_itself():
    """Desktop: when the system takes the window out of full screen on its own (Esc on macOS, the green button), the
    app leaves its full screen too; a system toggle back into full screen right after the app left it (Esc handled by
    both) is undone; a full screen asked by the user with the window's button, later, stays (on_window_event)."""
    import asyncio
    import time
    from types import SimpleNamespace as NS
    import flet as ft
    import main
    app = object.__new__(main.App)
    calls = []
    app.fullscreen = True
    app.set_fullscreen = lambda on, redraw=True: (calls.append(on), setattr(app, "fullscreen", on))
    app.page = NS(window=NS(full_screen=True), update=lambda: None)
    ev = lambda t: asyncio.run(app.on_window_event(NS(type=t)))
    ev(ft.WindowEventType.LEAVE_FULL_SCREEN)
    assert calls == [False] and not app.fullscreen                  # the app followed the window
    app._window_full_at = time.monotonic()                          # the app had just left it itself
    ev(ft.WindowEventType.ENTER_FULL_SCREEN)
    assert app.page.window.full_screen is False                     # the system's late toggle: undone
    app._window_full_at = time.monotonic() - 10                     # long after: the user's own choice
    app.page.window.full_screen = True
    ev(ft.WindowEventType.ENTER_FULL_SCREEN)
    assert app.page.window.full_screen is True and calls == [False]


def test_settings_screen_can_be_sent_to_flet():
    """Every piece of the Settings screen is a Flet control that can be sent to the client (the font choice is a
    look_panel.Choice: its .control goes on the screen, not the Choice itself, which Flet cannot serialise)."""
    import msgpack
    import main
    from flet.messaging.protocol import configure_encode_object_for_msgpack
    from flet.controls.base_control import BaseControl
    from modernsheet import settings
    app = object.__new__(main.App)
    app.settings, app.page = settings.Settings(), None
    app.turn_info = app.turn_dd = app.turn_rows = None
    app.build_settings()
    msgpack.packb(app.set_body, default=configure_encode_object_for_msgpack(BaseControl))   # raises on a non-control


def test_draft_import_as_a_song(tmp_path):
    """A draft whose text can be a song shows "Import as a song" (library.draft_import_kind, App.build's fifth part):
    a chordsheet.com source or chords over the words, with the draft's text as written (not transposed), its title
    and artist; plain text or a PDF draft, nothing."""
    import main
    from modernsheet import library
    from modernsheet.settings import Settings
    (tmp_path / "c.draft.txt").write_bytes(b"= Intro\nC G | Am F\n")
    (tmp_path / "w.draft.txt").write_bytes(b"C       G\nla luna e il mare\nAm      F\ne le stelle in cielo\n")
    (tmp_path / "p.draft.txt").write_bytes(b"solo parole\nsenza accordi\n")
    head = "{format: v2}\n{title: Prova}\n{artist: Io}\n{draft: $tmp=%s}\n"
    opts = Settings().layout_options()
    kinds = {}
    for name in ("c", "w", "p"):
        *_, (_, _, _, _, draft) = main.App.build(head % f"{name}.draft.txt", 2, opts, tmp_path)
        kinds[name] = draft
    assert kinds["c"][0] == "chordsheet" and kinds["c"][2:] == ("Prova", "Io")
    assert kinds["w"][0] == "chords" and kinds["w"][1].startswith("C       G")      # as written, not moved by +2
    assert kinds["p"][0] is None and library.draft_import_kind(None) is None


def test_ipad_documents_only_when_they_are_here(tmp_path):
    """`flet run --ios` runs Python on the computer: the iPad's Documents path (/var/mobile/…) is not there, so the
    app keeps this machine's data folder instead of trying to write there (main.home_on_this_machine)."""
    import main
    assert main.home_on_this_machine(str(tmp_path))
    assert not main.home_on_this_machine("/var/mobile/Containers/Data/Application/X/Documents")
    assert not main.home_on_this_machine(None)


def test_devlog(tmp_path, monkeypatch):
    """The development log (devlog.py, SPEC §8.2f): one JSON line per operation; a control in a few words, the data of
    an event; the visual editors' actions with their cursor; off with MODERNSHEET_DEVLOG=0."""
    import json
    from types import SimpleNamespace as NS
    import flet as ft
    import devlog
    monkeypatch.setenv("MODERNSHEET_DEVLOG", "0")
    assert not devlog.wanted()
    f = (tmp_path / "x.log").open("a", encoding="utf-8")
    monkeypatch.setattr(devlog, "_file", f)
    assert devlog.describe(ft.TextButton(content=ft.Text("Applica"), tooltip="Applica le modifiche")) == \
        {"c": "TextButton", "tooltip": "Applica le modifiche", "text": "Applica"}
    assert devlog.event_data([NS(key="Arrow Left", shift=True, ctrl=False)]) == {"key": "Arrow Left", "shift": True}
    devlog.log("event", e="click", **devlog.describe(ft.IconButton(tooltip="Annulla")))
    devlog.log("text", text="x" * (devlog.TEXT_MAX + 5))

    import chord_editor
    import note_editor
    import visual_editor
    for cls, name in ((note_editor.NoteDialog, "do"), (chord_editor.ChordDialog, "do"),
                      (visual_editor.VisualDialog, "record"), (visual_editor.VisualDialog, "run")):
        monkeypatch.setattr(cls, name, getattr(cls, name))          # put back after the test
    monkeypatch.setattr(note_editor.NoteDialog, "do", lambda self, action: action())
    devlog._hook_editors()                                         # the real wrapping, on a stand-in panel

    def add_bar():
        pass
    note_editor.NoteDialog.do(NS(ed=NS(cur=NS(bar=1, index=2)), message=""), add_bar)
    f.close()
    lines = [json.loads(ln) for ln in (tmp_path / "x.log").read_text().splitlines()]
    assert lines[0]["k"] == "event" and lines[0]["c"] == "IconButton" and lines[0]["tooltip"] == "Annulla"
    assert lines[1]["text"].endswith("… (+5)")
    assert lines[2]["a"].endswith("add_bar") and lines[2]["cur"] == [1, 2]


def test_completion_by_hand():
    """Ctrl+Space (syntax.manual_context): in a directive's name as it is; on an empty line or after a bare name at
    the start of a line a `{` is written first; on chords, lyrics or a directive's value nothing."""
    from modernsheet import syntax
    t = "{title: X}\n{ti"
    assert syntax.manual_context(t, len(t)) == (t, len(t))
    t = "{title: X}\n"
    assert syntax.manual_context(t, len(t)) == (t + "{", len(t) + 1)
    t = "{title: X}\n  tem"
    new, caret = syntax.manual_context(t, len(t))
    assert new == "{title: X}\n  {tem" and caret == len(new) and syntax.suggestions(new, caret)[0].name == "tempo"
    for t in ("| [C] |", "{title: Pro", "la luna"):
        assert syntax.manual_context(t, len(t)) is None


def test_delete_folder_pauses_a_running_sync(tmp_path):
    """Deleting a folder during a long sync (SPEC §8.3b): the sync is paused (stopped after the file in hand, as for a
    rename: FileOps.files_moving), the folder goes to the sync's trash at once, and the sync starts again right after."""
    import asyncio
    import threading
    import main
    root = tmp_path / "lib"
    (root / "Vecchia").mkdir(parents=True)
    (root / "Vecchia" / "a.chs").write_text("{title: A}\n")
    state = tmp_path / "state"
    app = object.__new__(main.App)
    stop = threading.Event()
    toasts, synced = [], []
    app.root, app.cwd, app._syncing = root, root, True
    app._running_syncer = type("S", (), {"stop": stop})()
    app.sync_state = lambda: state
    app.syncer = lambda: None                         # (the whole folder at once on the remote: test_sync)
    app.rescan = lambda: None
    app.toast = toasts.append
    app.run = lambda coro: (coro.close(), synced.append(True))

    async def ask(title, content, buttons, danger=False):
        return "delete"
    app.ask = ask

    async def scene():
        async def sync_running():                    # the sync's thread: it ends once asked to stop
            while not stop.is_set():
                await asyncio.sleep(0.05)
            app._syncing = False
        running = asyncio.ensure_future(sync_running())
        t0 = asyncio.get_running_loop().time()
        await app.delete_folder(root / "Vecchia")
        await running
        return asyncio.get_running_loop().time() - t0
    took = asyncio.run(scene())
    assert stop.is_set() and took < 2
    assert not (root / "Vecchia").exists() and list(state.rglob("a.chs"))       # in the trash, not destroyed
    assert synced and not app._renaming


def test_appearance_follows_the_system_by_default_and_can_be_chosen():
    import flet as ft
    import main
    from modernsheet.settings import Settings
    assert Settings.from_json(None).appearance == "system"
    assert Settings.from_json('{"appearance": "sepia"}').appearance == "system"      # unknown value: the default
    app = main.App.__new__(main.App)
    app.page = type("P", (), {})()
    for mode, want in (("system", ft.ThemeMode.SYSTEM), ("light", ft.ThemeMode.LIGHT), ("dark", ft.ThemeMode.DARK)):
        app.settings = Settings.from_json(None); app.settings.appearance = mode
        app.apply_appearance()
        assert app.page.theme_mode == want


def test_the_first_start_asks_light_or_dark_with_a_picture_of_each():
    import asyncio
    import flet as ft
    import main
    app = main.App.__new__(main.App)
    shown = []

    class Page:
        def show_dialog(self, d): shown.append(d)
        def pop_dialog(self): pass
        def update(self): pass
    app.page = Page()
    app.settings = main.Settings.from_json(None)
    saved = []
    app.set_appearance = lambda mode: saved.append(mode)

    async def run():
        task = asyncio.ensure_future(app.choose_appearance())
        await asyncio.sleep(0)
        row = shown[0].content.controls[1]
        assert len(row.controls) == 2                       # light and dark, each with its picture
        row.controls[1].on_click(None)                      # dark: tried at once on the whole app, not saved yet
        assert app.page.theme_mode == ft.ThemeMode.DARK and not saved
        shown[0].actions[1].on_click(None)                  # Confirm
        await task
    asyncio.run(run())
    assert saved == ["dark"]


def test_folder_and_special_cards_are_clickable_all_over():
    """The click area fills the card (not just its text); the ⋮ stays above it, with its own clicks."""
    import flet as ft
    import main
    card = main.App.special_card("list-music", "Setlist", "1", "#000000", "#FFFFFF", "", lambda e: None, menu=ft.Text("⋮"))
    stack = card.content
    assert stack.fit == ft.StackFit.EXPAND and stack.controls[0].on_click and stack.controls[-1].right == 0


def test_the_highlight_marks_are_grey_in_the_editor():
    from modernsheet import syntax
    toks = syntax.tokens("| [C]==canta | [G]piano== |\n")
    assert ("brace", "==") in toks and "".join(s for _, s in toks) == "| [C]==canta | [G]piano== |\n"


def test_the_completion_popup_follows_the_caret():
    """The caret moved while the list is open (a click, ← →, SPEC §8.2): in a directive's name the list is worked out
    again there, so a choice writes where the caret is; elsewhere it closes; while a text change is still to come,
    nothing (on_edit sees to it)."""
    import asyncio
    import types
    import flet as ft
    import main
    app = object.__new__(main.App)
    text = "{title: X}\n{ti\n| [C] |\n{ke"
    app.editor = types.SimpleNamespace(value=text)
    app.docs, app.doc_index = [types.SimpleNamespace(kind="other", text=text)], 0
    app.ac_popup = types.SimpleNamespace(visible=True)
    app.ac_caret, app._nav_until = text.index("{ti") + 3, 0.0
    app.page = types.SimpleNamespace(update=lambda: None)
    app.paint_numbers = lambda row: False
    shown = []
    app.show_completions = lambda caret: shown.append(caret)
    app.hide_completions = lambda: shown.append("hidden")

    def move(caret):
        e = types.SimpleNamespace(selection=ft.TextSelection(base_offset=caret, extent_offset=caret), cause="tap")
        asyncio.run(app.on_caret(e))
    move(len(text))                                   # into another directive's name: the list moves there
    assert shown == [len(text)]
    move(text.index("[C]") + 1)                       # out of any name: closed
    assert shown[-1] == "hidden"
    app.editor.value = text + "y"                     # the text changed and on_edit has not heard yet: left to it
    shown.clear()
    move(len(text) + 1)
    assert shown == []
    # ↑/↓ choosing in the list: the field's own caret move (even after completion_key put it back) is undone
    import time
    app.editor.value, app.editor.selection = text, None
    app.ac_caret, app._nav_until = text.index("{ti") + 3, time.monotonic() + 0.4
    e = types.SimpleNamespace(selection=ft.TextSelection(base_offset=0, extent_offset=0),
                              cause=ft.TextSelectionChangeCause.KEYBOARD)
    asyncio.run(app.on_caret(e))
    assert app.editor.selection.extent_offset == app.ac_caret and shown == []
    first = app.editor.selection
    app.keep_caret()                                  # set again to the same place: still a different value, so sent
    assert app.editor.selection.extent_offset == app.ac_caret and app.editor.selection != first


def test_a_pen_note_written_on_the_pdf_is_kept(monkeypatch):
    """The note written on the page (SPEC §2.2d): a new one added, a corrected one rewritten (also when only its ink
    or size changed), an emptied one taken away; nothing when nothing changed."""
    import asyncio
    import types
    import flet as ft
    import main
    from modernsheet import edits, marks
    app = object.__new__(main.App)
    text = '{title: T}\n{ext: a.pdf}\n{pen: 1 blue 24 10,20 "uno"}\n'
    app.docs = [types.SimpleNamespace(text=text, history=edits.History())]
    app.show_doc = app.update_chrome = lambda: None

    async def nothing():
        return None
    app.render = nothing
    layer = types.SimpleNamespace(controls=[], update=lambda: None)

    def finish(value, line, note, was=None):
        field = ft.TextField(value=value)
        layer.controls.append(field)
        app.pen_edit = {"field": field, "layer": layer, "line": line, "note": note, "text": "uno",
                        "was": was or (note.color, note.size)}
        asyncio.run(app.finish_note())
        assert field not in layer.controls and app.pen_edit is None
        return app.docs[0].text.splitlines()
    old = marks.PenNote(1, "blue", 24, 10, 20, "uno")
    assert finish("uno", 2, old)[2] == '{pen: 1 blue 24 10,20 "uno"}'                     # untouched
    red = marks.PenNote(1, "red", 32, 10, 20, "uno")
    assert finish("uno", 2, red, ("blue", 24))[2] == '{pen: 1 red 32 10,20 "uno"}'        # ink and size changed
    assert finish("uno due", 2, red)[2] == '{pen: 1 red 32 10,20 "uno due"}'
    assert finish("nuova", None, marks.PenNote(1, "black", 18, 50, 60, ""))[3] == '{pen: 1 black 18 50,60 "nuova"}'
    assert len(finish("  ", 2, red)) == 3                                                   # emptied: taken away


def test_the_pen_starts_blue_and_small_and_a_corrected_note_leaves_it_so():
    """SPEC §2.2d: the pen's default is blue, small; correcting a note shows its ink and size, then the pen's are back."""
    import asyncio
    import types
    import flet as ft
    import main
    from modernsheet import edits, marks, settings
    st = settings.Settings()
    assert (st.pen_color, st.pen_pt) == ("blue", 11) and (st.ink_color, st.ink_size) == ("blue", "s")
    assert marks.pen_size_of(11) == 18 and marks.pen_pt(32) == 19 and marks.pen_size_of(marks.pen_pt(24)) == 24
    assert settings.Settings.from_json('{"pen_pt": 99, "pen_size": "l"}').pen_pt == 30
    app = object.__new__(main.App)
    app.settings = st
    text = '{title: T}\n{ext: a.pdf}\n{pen: 1 red 32 10,20 "uno"}\n'
    app.docs = [types.SimpleNamespace(text=text, history=edits.History())]
    app.show_doc = app.update_chrome = app.show_marker_choice = lambda: None
    app.mark_box = types.SimpleNamespace(update=lambda: None)
    app.pen_edit = None

    async def nothing():
        return None
    app.render = nothing
    layer = types.SimpleNamespace(controls=[], update=lambda: None)
    app.edit_note(layer, 0, (0, 0, 1000, 1400, 0), 2, marks.PenNote(1, "red", 32, 10, 20, "uno"))
    assert (st.pen_color, st.pen_pt) == ("red", 19)
    asyncio.run(app.finish_note())
    assert (st.pen_color, st.pen_pt) == ("blue", 11)


def test_each_tool_size_moves_with_minus_and_plus():
    """SPEC §2.2d: the highlighter 1–4, writing by hand and the eraser 1–3, the pen's writing in points; − and + stop
    at the ends and choose the tool."""
    import types
    import main
    from modernsheet import settings
    app = object.__new__(main.App)
    app.settings = st = settings.Settings()
    picked = []
    app.pick_marker = lambda size=None: (picked.append("highlight"), setattr(st, "marker_size", size))
    app.pick_ink = lambda size=None: (picked.append("ink"), setattr(st, "ink_size", size))
    app.pick_eraser = lambda size=None: (picked.append("erase"), setattr(st, "eraser_size", size))
    app.pick_pen = lambda size=None: (picked.append("text"), setattr(st, "pen_pt", size))
    for _ in range(5):
        app.step_size("marker", 1)
    assert st.marker_size == "xl" and picked[-1] == "highlight"
    app.step_size("ink", -1)
    assert st.ink_size == "s"
    app.step_size("eraser", 1)
    assert st.eraser_size == "l"
    app.step_size("pen", 1)
    app.step_size("pen", 1)
    assert st.pen_pt == 13 and picked[-1] == "text"
    st.pen_pt = 8
    app.step_size("pen", -1)
    assert st.pen_pt == 8


def test_inks_are_a_drop_down_with_the_pencil_grey():
    """SPEC §2.2d: each tool's inks in a drop-down showing the one in use; the pen and writing by hand have grey."""
    import marker_tool
    from modernsheet import marks
    picked = []
    menu = marker_tool.color_menu(marks.PEN_COLORS, "mk.pen", picked.append)
    assert len(menu.items) == 4
    menu.items[3].on_click(None)
    assert picked == ["grey"]
    marker_tool.show_color(menu, marks.PEN_COLORS, "grey")
    assert menu.content.content.controls[0].bgcolor == marker_tool.hex_rgb(marks.PEN_COLORS["grey"])


def test_the_eraser_is_a_drop_down_of_eraser_and_whiteout():
    """SPEC §2.2d: the Gomma's drop-down, the eraser (notes only) by default, then the whiteout (the PDF too)."""
    import marker_tool
    from modernsheet import settings
    assert settings.Settings().eraser_kind == "eraser"
    assert settings.Settings.from_json('{"eraser_kind": "whiteout"}').eraser_kind == "whiteout"
    assert settings.Settings.from_json('{"eraser_kind": "pen"}').eraser_kind == "eraser"
    picked = []
    menu = marker_tool.kind_menu(picked.append)
    for item in menu.items:
        item.on_click(None)
    assert picked == ["eraser", "whiteout"]


def test_notes_open_with_the_hand_and_the_page_scrolls():
    """SPEC §2.2d: Notes opens with the hand (no tool: nothing over the page, it scrolls), whatever tool was last used."""
    import types
    import main
    from modernsheet import settings
    app = object.__new__(main.App)
    app.settings = settings.Settings()
    app.pen_edit, app.ink_pending, app.marking, app.mark_mode = None, [], False, "ink"
    app.mark_box = types.SimpleNamespace(visible=False)
    app.mark_chevron = types.SimpleNamespace(src="")
    app.show_marker_choice = app.draw = lambda: None
    app.toggle_marker()
    assert app.marking and app.mark_box.visible and app.mark_mode == "scroll"
    app.mark_layers = {}
    dl = types.SimpleNamespace(page_size=(600, 800), pages=[[("image", 0, 0, 600, 800, ("a.pdf", 0))]])
    assert app.marker_layer(dl, 0, 1.0) == []


def test_lines_written_by_hand_go_into_the_song_together():
    """SPEC §2.2d: the lines written by hand wait while the hand writes, then are {ink} lines of the song, one undo
    step for them all."""
    import asyncio
    import types
    import main
    from modernsheet import edits, marks
    app = object.__new__(main.App)
    text = "{title: T}\n{ext: a.pdf}\n"
    app.docs = [types.SimpleNamespace(text=text, history=edits.History())]
    app.show_doc = app.update_chrome = lambda: None

    async def nothing():
        return None
    app.render = nothing
    app.ink_pending = [(marks.Ink(1, "red", 3, [(1, 2), (3, 4)]), None), (marks.Ink(1, "red", 3, [(5, 6)]), None)]
    asyncio.run(app.commit_ink())
    assert app.docs[0].text.splitlines()[2:4] == ["{ink: 1 red 3 1,2 3,4}", "{ink: 1 red 3 5,6}"]
    assert app.ink_pending == []
    assert app.docs[0].history.undo()[0] == text                    # one step for both


def test_appearance_shows_the_look_of_a_redrawn_modern_sheet_pdf(tmp_path):
    """A Modern Sheet PDF seen transposed is redrawn from its .chs (SPEC §2.2c): Appearance shows the style and font it
    is drawn in (a lyrics-view song: Clean in Legible), and a style tried there is the one drawn."""
    import look_panel
    import main
    from modernsheet import layout, parse
    from modernsheet.pdf import pdf_bytes
    words = "{format: v2}\n{view: lyrics}\n{title: Parole}\n{key: C}\nla [C]luna [G]va\n"
    (tmp_path / "w.pdf").write_bytes(pdf_bytes(layout(parse(words)), (words, "Parole.chs")))
    text = "{format: v2}\n{title: X}\n{ext: w.pdf}\n"
    song_look = main.App.build(text, 2, {}, tmp_path)[3][1]
    assert song_look[look_panel.PDF_SONG_LOOK] == {"theme": "clean", "font": "legible"}
    p = _panel(song_look)
    assert (p.look_value("theme"), p.look_value("font")) == ("clean", "legible")
    p.set_look("theme", "realbook")
    assert p.look_value("font") == "hand"
    assert "pdf_song" not in main.App.build(text, 0, {}, tmp_path)[3][1].get(look_panel.EXT_ONLY, "")

    def fonts_used(meta=""):
        dl = layout(parse(text.replace("{ext:", meta + "{ext:"), transpose=2, base_dir=tmp_path), theme="realbook")
        return {o[4].split("-")[0] for pg in dl.pages for o in pg if o[0] == "text"}
    assert any(f.startswith("Legible") for f in fonts_used())
    assert not any(f.startswith("Legible") for f in fonts_used("{theme: realbook}\n"))


def test_a_song_opens_closed(tmp_path):
    """Every song opens closed (SPEC §8.2): no editor, Notes and Appearance shut, even if they were open on the song
    before; they are opened by hand."""
    import inspect
    import main
    src = inspect.getsource(main.App.open_text)
    assert "self.show_editor = edit" in src and "self.marking = self.mark_box.visible = False" in src
    assert "self.look_panel.visible = False" in src
    assert "edit=True" not in inspect.getsource(main.App)          # new and imported songs open closed too


def test_enter_in_a_dialogs_text_field_confirms():
    """The one-line text fields of a dialog confirm with Enter, like its main button; multi-line ones do not."""
    import flet as ft
    import main
    name, note = ft.TextField(), ft.TextField(multiline=True)
    own = ft.TextField(on_submit=lambda e: None)
    hit = []
    main.submit_on_enter(ft.Column([ft.Row([name]), ft.Container(note), own]), lambda e: hit.append(1))
    name.on_submit(None)
    assert hit == [1] and note.on_submit is None and own.on_submit is not None and own.on_submit is not name.on_submit
