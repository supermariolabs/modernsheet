"""Regression tests — Importers: chordsheet.com text, the fixes found on real songs, the account import
against a fake site. Run with `pytest` from the project folder."""
from pathlib import Path

import urllib.parse as _up

import pytest

from modernsheet import layout
from modernsheet.pdf import pdf_bytes

from helpers import csm_song


# ---- import from Chord Sheet Maker (chordsheet.com)

CSM = Path(__file__).resolve().parent / "data" / "esempio_chordsheet_com.txt"


def test_csm_example_converts_cleanly():
    conv, song = csm_song(CSM.read_text(encoding="utf-8"))
    assert song.meta["title"] == "Esempio da Chord Sheet Maker"
    assert song.meta["key"] == "G" and song.meta["tempo"] == "96"
    assert [s.kind for s in song.sections] == ["intro", "verse", "chorus", "bridge", "coda"]
    assert pdf_bytes(layout(song)).startswith(b"%PDF")


def test_csm_bars_glue_repeats_and_simile():
    _, song = csm_song("(C Am_D7 % G)x3\n|:F G:| C || %% *")
    bars = song.bars
    assert [e.chord for e in bars[1].events] == ["Am", "D7"]
    assert bars[0].repeat_start and bars[3].repeat_end == 3
    assert [e.chord for e in bars[2].events] == ["Am", "D7"]       # % of a 2-chord bar copies it
    assert bars[5].repeat_end == 2 and bars[6].double_after
    assert [e.chord for e in bars[7].events] == ["G"] and [e.chord for e in bars[8].events] == ["C"]


def test_csm_endings():
    _, song = csm_song("(A B 1. C D 2. E F)")
    b = song.bars
    assert b[2].volta == "1." and b[3].repeat_end == 2
    assert b[4].volta == "2." and b[5].volta_end and b[5].double_after


def test_csm_time_rests_and_nashville():
    _, song = csm_song("3:4 1 4 5 r1\n4:4 6m_2m 5/7", key="D")
    chords = [[e.chord for e in b.events] for b in song.bars]
    assert chords[:4] == [["D"], ["G"], ["A"], ["/"]]
    assert chords[4] == ["Bm", "Em"] and chords[5] == ["A/C#"]
    assert song.bars[0].num == 3 and song.bars[4].num == 4


# ---- chord annotations [A "1°"] and the importer fixes found on real chordsheet.com songs
def test_csm_annotations_beats_indents_and_counts():
    conv, song = csm_song('(E A E A"1°"_Bm_A/C#_A?"2°")\nG Em "a minor chord" Am7\n*_B_*_* E\n'
                          '( A B ) x4\n(C C 1.D\nX X 2.F_X_G)\nA %"ripeti" P1 B P0')
    ev = [e for b in song.bars for e in b.events]
    notes = [e.note for e in ev if e.note]
    assert notes == ["1°", "2°", "a minor chord", "ripeti"]
    b = song.bars
    starts = [(e.chord, e.start) for e in b[7].events]
    assert starts == [(None, 0.0), ("B", 1.0), (None, 2.0), (None, 3.0)]   # B on beat 2
    assert b[10].repeat_end == 4                                           # "( … ) x4"
    assert not conv.notes and "[X]" not in conv.chs and "P1" not in conv.chs


# ---- import from a chordsheet.com account (fake site)
import html as _html  # noqa: E402
import re  # noqa: E402


class FakeChordsheet:
    """Just the pages the account importer reads: /login (Symfony form), /song/, /song/source/<id>."""
    LIST = ('<div class="row"><div class="card filter-me col-12"><div class="card-body">'
            '<h4 class="card-subtitle"><a href="/song/png/11/blue-night">Blue Night</a></h4>'
            '<h6 class="card-title">-</h6></div><div class="card-footer">'
            '<a href="/song/11/blue-night" title="PDF preview of Blue Night by -">x</a>'
            '<a href="/song/11/blue-night.pdf">pdf</a></div></div>'
            '<div class="card filter-me col-12"><div class="card-body">'
            '<h4 class="card-subtitle"><a href="/song/png/12/l-amore">L&#039;amore</a></h4>'
            '<h6 class="card-title">C. Baglioni</h6></div><div class="card-footer">'
            '<a href="/song/12/l-amore">x</a></div></div>'
            '<div class="card filter-me col-12"><div class="card-body">'
            '<h4 class="card-subtitle"><a href="/song/png/13/vuoto">Vuoto</a></h4><h6 class="card-title">-</h6>'
            '</div><div class="card-footer"><a href="/song/13/vuoto">x</a></div></div></div>')
    SOURCES = {"11": ("Blue Night · - · View Source", '= A\n(C F G"1°"_Am x)\nD.S. al coda'),
               "12": ("L'amore · C. Baglioni · View Source", "= Strofa\nC Am F G\n- piano"),
               "13": ("Vuoto · - · View Source", "")}

    def __init__(self):
        self.logged, self.posts, self.requests = False, [], []

    class _R:
        def __init__(self, url, body):
            self.url, self.body = url, body
        def geturl(self):
            return self.url
        def read(self):
            return self.body.encode()
        def __enter__(self):
            return self
        def __exit__(self, *a):
            return False

    def open(self, req, timeout=None):
        url = req.full_url
        path = url.split("chordsheet.test", 1)[1]
        self.requests.append(path)
        if path == "/login" and req.data is None:
            return self._R(url, '<form action="/login" method="post"><input name="_username"><input name="_password">'
                                '<input type="hidden" name="_csrf_token"\n   value="tok123"></form>')
        if path == "/login":
            form = dict(_up.parse_qsl(req.data.decode()))
            self.posts.append(form)
            if form == {"_username": "me@example.com", "_password": "secret", "_csrf_token": "tok123"}:
                self.logged = True
                return self._R("https://chordsheet.test/song/", self.LIST)
            return self._R("https://chordsheet.test/login", '<input name="_password">')
        if not self.logged:
            return self._R("https://chordsheet.test/login", '<input name="_password">')
        if path == "/song/":
            return self._R(url, self.LIST)
        m = re.match(r"/song/source/(\d+)\?slug=", path)
        title, src = self.SOURCES[m.group(1)]
        return self._R(url, f'<html><head><title>{_html.escape(title)}· Chord Sheet Maker</title></head>'
                            f'<pre class="fw-bold text-white p-3">{_html.escape(src)}</pre></html>')


def test_chordsheet_account_import():
    from chordsheet_import import account as A
    site = FakeChordsheet()
    client = A.Client("https://chordsheet.test", site, pause=0.5, sleep=lambda s: None)
    with pytest.raises(A.LoginFailed):
        client.login("me@example.com", "wrong")
    client.login("me@example.com", "secret")
    songs = client.songs()
    assert [(s.id, s.title, s.artist) for s in songs] == [("11", "Blue Night", ""), ("12", "L'amore", "C. Baglioni"),
                                                         ("13", "Vuoto", "")]
    got = list(client.fetch_all(songs))
    assert [type(f).__name__ for _, f in got] == ["Fetched", "Fetched", "Fetched"]
    blue, amore, vuoto = (A.to_chs(f) for _, f in got)
    assert not amore.problems and "{tags: import_warn}" not in amore.text and "# chordsheet.com: /song/12/l-amore" in amore.text
    assert '[G "1°"]' in blue.text and "{ds: al Coda}" in blue.text
    assert vuoto.problems == ["empty"] and "{tags: import_warn}" in vuoto.text
    assert A.imported_ids([amore.text, vuoto.text, "x"]) == {"12", "13"}
    assert "secret" not in "".join(map(str, site.requests))      # the password only travels in the POST body


def test_chordsheet_tool_outside_the_app(tmp_path, capsys):
    """The import is a separate command-line tool (chordsheet_cli.py), not part of the app's package:
    `convert` writes .chs (and PDF) from texts, `account` downloads only the songs not yet in the folder."""
    import importlib.util
    from chordsheet_import import account as A
    from chordsheet_import.cli import main
    assert importlib.util.find_spec("modernsheet.importers") is None          # nothing of it in the app
    assert "chordsheet" not in (Path(__file__).resolve().parents[1] / "src" / "main.py").read_text().replace(
        "chordsheet.settings", "").replace("chordsheet.library_root", "")
    txt = tmp_path / "blue.txt"
    txt.write_text("Title: Blue\nA B C D", encoding="utf-8")
    assert main(["convert", str(txt), "-o", str(tmp_path / "out"), "--pdf"]) == 0
    assert "{title: Blue}" in (tmp_path / "out" / "blue.chs").read_text() and (tmp_path / "out" / "blue.pdf").exists()
    lib = tmp_path / "lib"
    client = lambda: A.Client("https://chordsheet.test", FakeChordsheet(), sleep=lambda s: None)
    assert main(["account", "me@example.com", "-o", str(lib)], client=client(), ask_password=lambda p: "wrong") == 1
    assert main(["account", "me@example.com", "-o", str(lib), "--match", "amore"], client=client(),
                ask_password=lambda p: "secret") == 0
    assert [p.name for p in lib.glob("*.chs")] == ["L'amore.chs"]
    assert main(["account", "me@example.com", "-o", str(lib)], client=client(), ask_password=lambda p: "secret") == 0
    assert len(list(lib.glob("*.chs"))) == 3                                   # the two new ones only
    capsys.readouterr()
    assert main(["account", "me@example.com", "-o", str(lib), "--list"], client=client(),
                ask_password=lambda p: "secret") == 0
    out = capsys.readouterr().out
    assert "* " in out and "3 songs, 3 already in" in out and not list(lib.glob("*(*"))   # nothing overwritten or doubled


# ---- import from iReal Pro (irealb:// links, SPEC §9c)

def _ireal_song(music: str, title="Lunedì in Do", key="C", bpm=120) -> str:
    from ireal_import import scramble
    return f"{title}=Cartia Mario==Medium Swing={key}==1r34LbKcu7{scramble(music)}=Jazz-Medium Swing={bpm}=0"


def _ireal_link(music: str, key="C", playlist="Prove", *more: str) -> str:
    songs = [_ireal_song(music, key=key), *more]
    return "irealb://" + _up.quote("===".join(songs) + (f"==={playlist}" if playlist else ""))


def test_ireal_scramble_and_link():
    """irealb:// music is scrambled in blocks of 50 characters plus three substitutions; a link holds the
    songs separated by ===, the playlist name last."""
    from ireal_import import links, parse_link, scramble, unscramble
    music = "{*AT44C^7   |A-7   |D-7 G7 |C^7   }[*BF^7   |Bh7 E7b9 |A-7   |D7   Z" * 2
    assert unscramble(scramble(music)) == music and scramble(music) != music
    link = _ireal_link(music)
    assert len(parse_link(link)) == 1
    two = _ireal_link(music, "C", "Prove", _ireal_song(music, title="Martedì", key="Eb-"))
    page = f'<html><a href="{two}">Prove</a></html>'
    assert links(page) == [two]
    tunes = parse_link(two)
    assert [(t.title, t.key, t.bpm, t.playlist) for t in tunes] == [("Lunedì in Do", "C", 120, "Prove"),
                                                                     ("Martedì", "Eb-", 120, "Prove")]
    assert tunes[0].composer == "Cartia Mario" and tunes[0].style == "Medium Swing" and tunes[0].music == music


def test_ireal_to_chs():
    """Sections, repeats, endings, signs, comments, durations from the cells, qualities, N.C., repeated bars."""
    from ireal_import import parse_link, to_chs
    music = ("{*iT34C^7 F7|A-7   |D-7 G7 |C^7   }"
             "[*AT44Bh7 E7b9 |A-7 p p p |xS   |D7(Ab7)   ]"
             "{*BF^7   |N1G7sus   }   N2G7f   <D.C. al Coda>Z"
             "[*CQC6   |n   |W/E   |E-^7  A-7| x   ]"
             "{*DD-7   |G7   }<3x>   Z")
    conv = to_chs(parse_link(_ireal_link(music, key="A-"))[0])
    chs = conv.chs
    for want in ("{key: Am}", "{time: 3/4}", "{tempo: 120}", "{subtitle: Medium Swing}", "{composer: Cartia Mario}",
                 "{tags: ireal}", "{start_of_intro: Intro}", "{start_of_part: A}", "{start_of_part: C}",
                 "[Cmaj7:2] [F7:1]", "{time: 4/4}", "[Bm7b5] [E7b9]", "[%]", "{segno}", '[D7 "(Ab7)"]',
                 "|: [Fmaj7]", "{volta: 1} [G7sus] :|", "{volta: 2} [G7 fermata] {dc: al Coda} ||",
                 "{coda} [C6]", "[/]", "[C6/E]", "[Em(maj7):3] [Am7:1]", "[G7] :| x3"):
        assert want in chs, (want, chs)
    assert "import_warn" not in chs and not conv.notes
    from modernsheet import parse
    assert parse(chs).warnings == []


def test_ireal_tool_outside_the_app(tmp_path, capsys):
    """ireal_cli.py reads links or files with links, lists, filters and writes one .chs per song without
    overwriting; nothing of it is in the app's package."""
    import importlib.util
    from ireal_import.cli import main
    assert importlib.util.find_spec("modernsheet.ireal") is None
    music = "{*AT44C^7   |A-7   |D-7 G7 |C^7   Z"
    link = _ireal_link(music)
    assert main([link, "--list"]) == 0
    assert "Lunedì in Do — Cartia Mario — Medium Swing" in capsys.readouterr().out
    page = tmp_path / "playlist.html"
    page.write_text(f'<a href="{link}">x</a>', encoding="utf-8")
    out = tmp_path / "out"
    assert main([str(page), "-o", str(out), "--pdf"]) == 0
    assert main([str(page), "-o", str(out), "--literal"]) == 0
    files = sorted(p.name for p in out.glob("*.chs"))
    assert len(files) == 2 and (out / files[0]).with_suffix(".pdf").exists() or len(list(out.glob("*.pdf"))) == 1
    assert main([str(tmp_path / "playlist.html"), "--match", "nothing", "--list"]) == 0
    empty = tmp_path / "none.txt"
    empty.write_text("no links here", encoding="utf-8")
    assert main([str(empty)]) == 1


def test_ireal_form_repeats_and_refs():
    """Charts written out in full: a section whose halves repeat becomes |: :| (with 1st/2nd endings when only
    the last bars differ), a later section equal to the first one with its label becomes {ref}, or
    {ref: … $once} when it equals one pass; --literal keeps the chart as written."""
    from modernsheet import parse
    from ireal_import import parse_link, to_chs
    music = ("[*AC^7   |D-7   |E-7   |F^7   |C^7   |D-7   |E-7   |F^7   ]"
             "[*BG7   |G7   |C^7   |C^7   ]"
             "[*AC^7   |D-7   |E-7   |F^7   ]"
             "[*CC^7   |D-7   |G7   |C^7   |C^7   |D-7   |G7   |C7   ]"
             "[*CC^7   |D-7   |G7   |C^7   |C^7   |D-7   |G7   |C7   Z")
    tune = parse_link(_ireal_link(music))[0]
    chs = to_chs(tune).chs
    assert "|: [Cmaj7] | [Dm7] | [Em7] | [Fmaj7] :|" in chs
    assert "| [G7] | [G7] | [Cmaj7] | [Cmaj7] ||" in chs                     # different halves: as written
    assert "{ref: A $once}" in chs and chs.count("{start_of_part: A}") == 1
    assert "|: [Cmaj7] | [Dm7] | [G7] | {volta: 1} [Cmaj7] :|\n| {volta: 2} [C7] ||" in chs
    assert "{ref: C}" in chs and chs.count("{start_of_part: C}") == 1
    song = parse(chs)
    assert song.warnings == []
    literal = to_chs(tune, literal=True).chs
    assert "|:" not in literal and "{ref" not in literal and literal.count("{start_of_part: A}") == 2
    assert parse(literal).warnings == []
    assert len(song.sections) == len(parse(literal).sections)


def test_ireal_coda_after_indent():
    """D.C. al Coda: the Q after a double bar line and empty indent cells is the Coda, on the first real bar
    (no extra bar for the indent); the Q after a chord is the To Coda."""
    from ireal_import import parse_link, to_chs
    from modernsheet import parse as _parse
    music = ("[*AT44C-7   |F7   | x Q |Bb7   ][*BD-7   |G7   |C-7   |<D.C. al Coda>G7alt   ]       Q |"
             "B7#11   | x  |Bb7alt   |UEb-^7   Z ")
    for literal in (False, True):
        conv = to_chs(parse_link(_ireal_link(music, key="C-"))[0], literal=literal)
        assert conv.notes == []
        assert conv.chs.count("{to_coda}") == 1 and "[%] {to_coda} |" in conv.chs
        assert "{dc: al Coda} ||\n| {coda} [B7#11] | [%] | [Bb7alt] | [Ebm(maj7)] ||" in conv.chs
        song = _parse(conv.chs)
        assert song.warnings == [] and sum(len(s.bars) for s in song.sections) == 12


def test_ireal_two_bar_repeat_and_rare_symbols():
    """From a real 1460-song playlist: r repeats two bars (% when they are equal), hand-typed qualities, several
    alternate chords on a chord, comments with a position before "4x", durations rounded to whole beats."""
    from ireal_import import parse_link, to_chs
    from modernsheet import parse as _parse

    def chs(music):
        conv = to_chs(parse_link(_ireal_link(music))[0], literal=True)
        assert conv.notes == [] and _parse(conv.chs).warnings == []
        return conv.chs
    assert "| [C6] | [Dm7] [G7] | [C6] | [Dm7] [G7] ||" in chs("[*AT44C6   |D-7 G7 |   r|    Z ")
    assert "| [C6] | [F7] | [C6] | [F7] |\n| [C6] | [F7] ||" in chs("[*AT44C6 |F7 | r|  | r|  Z ")
    assert "| [C6] | [%] | [%] | [%] ||" in chs("[*AT44C6   | x  |   r|    Z ")
    assert "[Cm(maj7)] | [Edim(maj7)] ||" in chs("[*AT44C*-^*   |Eo^7   Z ")
    assert '[C6 "(Dm7) (G7)"]' in chs("[*AT44C6(D-7)(G7)   |F6   Z ")
    assert "|: [C6] | [F7] :| x4" in chs("{*AT44C6   |F7  <*624x> } ")
    assert "|: [C6] | [F7] :| x3" in chs("{*AT44C6   |F7  <x3> } ")
    assert "[F:2] [G7:1]" in chs("[*AT34F  G7|C   Z ")


def test_ireal_form_keeps_what_is_played():
    """A section already repeated in the link is recalled with $once by its single pass, and nothing is folded
    inside a repeat that covers several sections."""
    from ireal_import import parse_link, to_chs

    def chs(music):
        return to_chs(parse_link(_ireal_link(music))[0]).chs
    b = "[*BF6   |G7   |A-7   |D7   ]"
    assert "{ref: A $once}" in chs("{*AT44C6   |F7   |D-7   |G7   }" + b + "[*AC6   |F7   |D-7   |G7   Z ")
    endings = chs("{*AT44C6   |F7   |N1D-7   |G7   }|N2G7   |C6   ]" + b + "[*AC6   |F7   |G7   |C6   Z ")
    assert "{ref: A $once}" in endings
    # the last A closes a repeat opened in B: not a copy of the first A
    assert "{ref" not in chs("[*AT44C6   |F7   |D-7   |G7   ]{*BF6   |G7   |A-7   |D7   |*AC6   |F7   |D-7   |G7   }")
    spanning = chs("{*AT44C6   |F7   |C6   |F7   |*BD-7   |G7   |A-7   |D7   }")
    assert spanning.count("|:") == 1 and spanning.count(":|") == 1


def test_ireal_slashes_and_jumps():
    """Slashes (p) are beats: at the start of a bar the chord before goes on; D.C. / D.S. move to the double bar."""
    from ireal_import import parse_link, to_chs

    def chs(music):
        return to_chs(parse_link(_ireal_link(music))[0], literal=True).chs
    four = chs("[*AT44E   |ppG#-7 |spD,lC#-7 |C6   Z ")
    assert "| [E] | [%] [G#m7] | [%:1] [D:1] [C#m7:2] | [C6] ||" in four
    three = chs("[*AT34Csus C,p|C,pD,|C-7, F7b9, p |G   Z ")
    assert "| [Csus:1] [C:2] | [C:2] [D:1] | [Cm7:1] [F7b9:2] | [G] ||" in three
    assert "| [C6] | [F7] | [Dm7] | [G7] {ds: al 2nd ending} ||" in chs(
        "[*AT44C6   |F7   |<D.S. al 2nd ending>D-7   |G7   ]")


def test_ireal_fermata_verse_and_leading_alternates():
    """Found by comparing 1460 songs with the PDF iReal Pro makes: *v is a verse, f goes on the chord after it, and
    an alternate chord written before the first chord of a bar is kept."""
    from ireal_import import parse_link, to_chs

    def chs(music):
        return to_chs(parse_link(_ireal_link(music))[0], literal=True).chs
    assert "{start_of_verse: Verse}" in chs("[*vT44C6   |F7   Z ")
    assert "[Eb7#9 fermata] [Emaj7 fermata]" in chs("[*AT44C6   |flEb7#9 fE^7 Z ")
    assert "[D7 fermata] ||" in chs("[*AT44C6   |D7  f Z ")
    assert '[% "(Bbm7) (Eb7)"]' in chs("[*AT44Ab6   | (Bb-7)x (Eb7) |C6   Z ")


def test_csm_endings_and_quotes_from_real_songs():
    """Found by comparing 234 real songs with their source: a lone 1st ending goes back (:|), an ending over two
    lines adds no empty bar, an X-indented line after "1." is the 2nd ending, an unclosed quote keeps the chords."""
    from chordsheet_import.convert import convert
    from modernsheet import parse

    def bars(text):
        c = convert(text)
        assert not [w for w in parse(c.chs).warnings]
        return c, [b for s in parse(c.chs).sections for b in s.bars]
    c, b = bars("=B\n(F G 1.C)\nD E")
    assert len(b) == 5 and b[2].volta == "1." and b[2].repeat_end == 2 and "{volta_end}" not in c.chs
    c, b = bars("=A\n(F G 1.C D\nE F 2.C D\nG C)")
    assert len(b) == 10 and [x.volta for x in b if x.volta] == ["1.", "2."] and b[5].repeat_end == 2
    c, b = bars("=A\n(F G 1.C D\nX X E F)\nG")
    assert len(b) == 7 and [x.volta for x in b if x.volta] == ["1.", "2."] and b[3].repeat_end == 2
    assert any("2ª volta" in n for n in c.notes)
    c, b = bars('=A\nE7"B2 % Am %')
    assert len(b) == 4 and any("Virgolette" in n for n in c.notes)
    assert any("sola volta 4" in n for n in convert("=A\n(G C F %\nX X X 4.D)x4").notes)


def test_csm_titles_without_music_and_notes():
    """Found by comparing with the charts chordsheet.com draws: a title without music is kept (the song's form), a
    copied bar does not repeat its annotation, and a quoted note before "_" does not split the bar."""
    from chordsheet_import.convert import convert
    from modernsheet import parse
    c = convert('=A\nC"uno"_F % G\n=A + Chorus\n=End\nC')
    song = parse(c.chs)
    assert song.warnings == [] and [(s.label, len(s.bars)) for s in song.sections] == [("A", 3), ("A + Chorus", 0), ("End", 1)]
    assert c.chs.count('"uno"') == 1
    song = parse(convert('=A\nr2_* "D E D A"_*\nF').chs)
    assert len(song.sections[0].bars) == 2 and song.warnings == []
