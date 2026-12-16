"""Regression tests — Importers: chordsheet.com text, the fixes found on real songs, the account import
against a fake site. Run with `pytest` from the project folder."""
from pathlib import Path

import urllib.parse as _up

import pytest

from modernsheet import layout, parse
from modernsheet.pdf import pdf_bytes

from helpers import EX, csm_song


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

    # the "advanced edit" form: 12 filled in, 11 and 13 with everything empty
    _FORM = ('<input type="text" id="appbundle_song_style" name="appbundle_song[style]" value="{style}">'
             '<input type="text" name="appbundle_song[annotation]" placeholder="x" value="{ann}">'
             '<select name="appbundle_song[transpose]"><option value="0"{t0}>do not transpose</option>'
             '<option value="2"{t2}>up a major second (2 half steps)</option></select>'
             '<select name="appbundle_song[its_key]"><option value="0"{k0}>-</option>'
             '<option value="20"{k1}>A Minor</option><option value="1">Gb Major (6 b)</option></select>'
             '<input type="text" name="appbundle_song[bpm]" placeholder="enter BPM" value="{bpm}">'
             '<select name="appbundle_song[bpm_options]"><option value="4" selected="selected">♩ = quarter note</option></select>'
             '<select name="appbundle_song[time_signature]"><option value="0"{k0}>-</option>'
             '<option value="4"{k1}>3:4</option></select>'
             '<input type="text" name="appbundle_song[tags]" value="{tags}">')
    _ON = ' selected="selected"'
    EDIT = {"12": _FORM.format(style="Slow", ann="Capo V", t0="", t2=_ON, k0="", k1=_ON, bpm="126", tags="pop, live"),
            "11": _FORM.format(style="", ann="", t0=_ON, t2="", k0=_ON, k1="", bpm="", tags=""),
            "13": _FORM.format(style="", ann="", t0=_ON, t2="", k0=_ON, k1="", bpm="", tags="")}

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
        if m := re.match(r"/song/advanced-edit/(\d+)$", path):
            return self._R(url, self.EDIT.get(m.group(1), "<p>moved</p>"))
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
    assert len(amore.problems) == 1 and "trasposto" in amore.problems[0]            # transposed on the site: reported
    assert "# chordsheet.com: /song/12/l-amore" in amore.text
    for line in ("{key: Am}", "{tempo: 126}", "{time: 3/4}", "{subtitle: Slow - Capo V}", "{tags: pop, live, import_warn}"):
        assert line in amore.text.split("\n")
    assert "{tempo:" not in blue.text and "{key: C}" in blue.text            # no key on the site: the one found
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
    src = Path(__file__).resolve().parents[1] / "src"
    for f in src.rglob("*.py"):                       # the login to the site never enters the app
        assert "chordsheet_import" not in f.read_text() and "_csrf_token" not in f.read_text()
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
                 "{coda} [C6]", "[N.C.]", "[C6/E]", "[Em(maj7):3] [Am7:1]", "[G7] :| x3"):
        assert want in chs, (want, chs)
    assert "import_warn" not in chs and not conv.notes
    from modernsheet import parse
    assert parse(chs).warnings == []


def test_ireal_tool_outside_the_app(tmp_path, capsys):
    """ireal_cli.py reads links or files with links, lists, filters and writes one .chs per song without
    overwriting; nothing of it is in the app's package."""
    import importlib.util
    from ireal_import.cli import main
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
    assert "| [E] | [/] [G#m7] | [/:1] [D:1] [C#m7:2] | [C6] ||" in four      # a p at the start of a bar: [/]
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
    from modernsheet.chordsheet_com import convert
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
    from modernsheet.chordsheet_com import convert
    from modernsheet import parse
    c = convert('=A\nC"uno"_F % G\n=A + Chorus\n=End\nC')
    song = parse(c.chs)
    assert song.warnings == [] and [(s.label, len(s.bars)) for s in song.sections] == [("A", 3), ("A + Chorus", 0), ("End", 1)]
    assert c.chs.count('"uno"') == 1
    song = parse(convert('=A\nr2_* "D E D A"_*\nF').chs)
    assert len(song.sections[0].bars) == 2 and song.warnings == []


def test_chordsheet_convert_text_or_url(tmp_path, capsys):
    """`convert` takes source texts (no properties) or song addresses (source and properties, with the login);
    the edit page is only read, and a page without the form leaves a note instead of failing."""
    from chordsheet_import import account as A
    from chordsheet_import.cli import main
    for u in ("https://www.chordsheet.com/song/12/l-amore", "https://chordsheet.com/song/png/12/l-amore",
              "https://www.chordsheet.com/song/12/l-amore.pdf", "https://www.chordsheet.com/song/source/12?slug=x"):
        assert A.song_from_url(u).id == "12"
    assert A.song_from_url("https://example.com/song/12/x") is None
    site = FakeChordsheet()
    client = A.Client("https://chordsheet.test", site, sleep=lambda s: None)
    url = "https://www.chordsheet.com/song/12/l-amore"
    assert main(["convert", url, "-o", str(tmp_path)], client=client) == 1                     # no --email
    assert main(["convert", "https://example.com/song/12/x", "--email", "me@example.com"], client=client) == 1
    assert site.requests == []
    assert main(["convert", url, "--email", "me@example.com", "-o", str(tmp_path)], client=client,
                ask_password=lambda p: "secret") == 0
    text = (tmp_path / "L'amore.chs").read_text()
    assert "{key: Am}" in text and "{tempo: 126}" in text and "{time: 3/4}" in text
    assert len(site.posts) == 1                                          # the login is the only thing ever sent
    txt = tmp_path / "solo.txt"
    txt.write_text("= Strofa\nC Am F G", encoding="utf-8")
    assert main(["convert", str(txt)]) == 0
    plain = (tmp_path / "solo.chs").read_text()
    assert "{key: C}" in plain and "{tempo:" not in plain                # the key found from the chords
    site.EDIT = {}
    got = client.fetch(A.song_from_url(url))
    assert got.props == {} and "non lette" in got.notes[0] and "C" in got.source


def test_ireal_import_into_the_library(tmp_path):
    """The app's import: a pasted link or the exported HTML page; one song in the folder, a playlist in a new folder
    named after it, nothing overwritten."""
    from modernsheet import ireal, library
    music = "[*AT44C6   |F7   |D-7   |G7   Z "
    one = ireal.import_text(tmp_path, _ireal_link(music, playlist=""))
    assert one.folder is None and [p.name for p in one.songs] == ["Lunedì in Do.chs"] and one.to_check == 0
    assert ireal.import_text(tmp_path, _ireal_link(music, playlist="")).songs[0].name == "Lunedì in Do 2.chs"
    page = '<a href="' + _ireal_link(music, "C", "Prove", _ireal_song(music, title="Martedì")) + '">x</a>'
    for name in ("Prove", "Prove 2"):
        many = ireal.import_text(tmp_path, page)
        assert many.folder == tmp_path / name and len(many.songs) == 2
    assert len(list(tmp_path.rglob("*.chs"))) == 6 and library.scan(tmp_path)
    assert ireal.import_text(tmp_path, "no link here").songs == []


def test_the_import_window_takes_one_source():
    """The one import window (SPEC §9): a file or a link; filling one disables the other, and Import needs something to
    import. It says what it found."""
    from import_dialog import ImportDialog

    class Page:
        def update(self, *a):
            pass
    d = ImportDialog(Page(), None)
    music = "[*AT44C6   |F7   |D-7   |G7   Z "

    def state():
        return d.choose.disabled, d.link.disabled, d.ok.disabled
    d.refresh()
    assert state() == (False, False, True) and d.status.value == ""
    d.link.value = "hello"
    d.refresh()
    assert state() == (True, False, True) and d.status.value
    d.link.value = _ireal_link(music, playlist="")
    d.refresh()
    assert state() == (True, False, False) and "Lunedì in Do" in d.status.value
    p = d.picked
    assert (p.kind, p.importer.id) == ("link", "ireal") and p.text == d.link.value and p.name is None
    d.clear_link()
    assert state() == (False, False, True)
    d.set_file("Prove.html", '<a href="' + _ireal_link(music, "C", "Prove", _ireal_song(music, title="Martedì")) + '">')
    assert state() == (False, True, False) and "2" in d.status.value and "Prove" in d.status.value
    d.clear_file()
    assert state() == (False, False, True) and d.file is None
    d.link.value = "https://www.chordsheet.com/public/ABCDEF"
    d.refresh()
    assert not d.ok.disabled and d.picked.importer.id == "chordsheet" and "ABCDEF" in d.status.value
    d.link.value = "https://www.chordsheet.com/song/12/x"
    d.refresh()
    assert d.ok.disabled


def test_the_import_window_and_external_files():
    """External file (SPEC §9, §2.2c): a text file can be converted or, with the box ticked, copied as it is with an
    {ext} song; a PDF, or a text with no chords recognised, only as an external file (the box ticked and fixed); other
    kinds (a .chs, a .zip, MusicXML, a link) never."""
    from import_dialog import ImportDialog, what_is

    class Page:
        def update(self, *a):
            pass
    d = ImportDialog(Page(), None)

    def box():
        return d.external.value, d.external.disabled, d.ok.disabled, d.picked.kind
    d.set_file("x.txt", "= A\nC F G")                      # a chordsheet.com source
    assert box() == (False, False, False, "chordsheet") and "3" in d.status.value and not d.picked.external
    d.external.value = True
    d.refresh()
    assert box() == (True, False, False, "chordsheet") and d.picked.external and d.picked.data == b"= A\nC F G"
    d.set_file("foglio.pdf", b"%PDF-1.4")
    assert box() == (True, True, False, "pdf") and d.picked.external
    d.set_file("song.chs", "{title: X}\n")
    assert box() == (False, True, False, "chs") and not d.picked.external
    d.set_file("appunti.txt", "solo parole, niente accordi")
    assert box() == (True, True, False, "text")
    d.set_file("vuoto.txt", "")
    assert d.ok.disabled
    assert [what_is(n, b).kind for n, b in [("a.cho", b"{t: X}\n[C]la"), ("b.txt", b"{soc}\n[C]la [G]la\n{eoc}"),
                                             ("c.txt", (EX / "026_file_esterno.draft.txt").read_bytes()), ("d.zip", b"PK"), ("e.mxl", b"PK")]] == \
        ["chordpro", "chordpro", "chords", "zip", "musicxml"]
    assert what_is("a.cho", b"[C]la").external and not what_is("d.zip", b"PK").external


def test_a_modern_sheet_pdf_comes_back_as_its_song():
    """SPEC §7, §8.2g: a PDF with its .chs attached is imported as that song, tagged pdf; with External file ticked one
    more window asks whether to import it as an editable song (the suggested answer), else the PDF as it is."""
    import asyncio
    from import_dialog import ImportDialog
    from modernsheet import pdf_source
    from modernsheet.pdf import pdf_bytes
    text = "{format: v2}\n{title: Prova}\n{tags: jazz}\n{key: C}\n{time: 4/4}\n[C] [G]\n"
    data = pdf_bytes(layout(parse(text)), (text, "Prova.chs"))

    class Page:
        def __init__(self):
            self.dialogs, self.tasks = [], []

        def update(self, *a):
            pass

        def show_dialog(self, d):
            self.dialogs.append(d)

        def pop_dialog(self):
            pass

        def run_task(self, fn):
            self.tasks.append(fn)
    page = Page()
    d = ImportDialog(page, None)
    d.set_file("foglio.pdf", b"%PDF-1.4")                  # a PDF of no song first: External file ticked and fixed
    assert d.external.value and d.external.disabled
    d.set_file("Prova_+2.pdf", data)                       # then a Modern Sheet one (exported transposed): unticked
    assert d.found.kind == "pdf_chs" and not d.external.value and not d.external.disabled and not d.ok.disabled
    p = d.picked
    assert (p.kind, p.name, p.external) == ("chs", "Prova.chs", False)      # named by its title, not the PDF
    assert pdf_source.song_name("{title: }\n", "x") == "x.chs" and pdf_source.song_name("[C]", "y") == "y.chs"
    assert p.data.decode() == text.replace("{tags: jazz}", "{tags: jazz, pdf}")

    async def answer(yes: bool):
        d.fut = asyncio.get_running_loop().create_future()
        d.external.value = True
        d.done(True)
        task = asyncio.ensure_future(page.tasks.pop()())
        await asyncio.sleep(0)
        ask = page.dialogs[-1]
        assert "(Suggerito)" in ask.content.value or "(Suggested)" in ask.content.value
        no, yes_btn = ask.actions
        assert yes_btn.autofocus                       # the suggested answer
        (yes_btn if yes else no).on_click(None)
        await task
        return d.fut.result()
    song = asyncio.run(answer(True))
    assert song.kind == "chs" and not song.external
    pdf = asyncio.run(answer(False))
    assert pdf.kind == "pdf_chs" and pdf.external and pdf.data == data


def test_a_modern_sheet_pdf_as_an_external_file_keeps_its_header(tmp_path):
    """SPEC §8.2g: a Modern Sheet PDF imported as an external file gives its song's header (title, artist, key, time,
    tempo, tags, links: the first of each) to the new song citing it."""
    from modernsheet import library, pdf_source
    from modernsheet.pdf import pdf_bytes
    text = ("{format: v2}\n{artist: Io}\n{title: Prova}\n{tags: jazz}\n{key: C}\n{time: 4/4}\n{tempo: 96}\n"
            "{link: https://example.com | video}\n{theme: clean}\n{start_of_verse}\n[C] [G]\n{key: D}\n[D]\n")
    data = pdf_bytes(layout(parse(text)), (text, "Prova.chs"))
    assert pdf_source.header(text) == ["{title: Prova}", "{artist: Io}", "{tags: jazz}", "{key: C}", "{time: 4/4}",
                                       "{tempo: 96}", "{link: https://example.com | video}"]
    song = library.new_draft(tmp_path, "Prova.pdf", data).read_text(encoding="utf-8").splitlines()
    assert song[1:8] == ["{title: Prova}", "{artist: Io}", "{tags: jazz}", "{key: C}", "{time: 4/4}", "{tempo: 96}",
                         "{link: https://example.com | video}"]
    assert song[8].startswith("{ext: ") and song[8].endswith(".pdf}") and (tmp_path / song[8][6:-1]).is_file()
    rest = song[song.index("") + 2:]                  # after the empty line and the comment that says what it is
    assert song[song.index("") + 1].startswith("# ")
    assert rest == ["# {theme: clean}", "# {start_of_verse}", "# [C] [G]", "# {key: D}", "# [D]"]
    assert pdf_source.commented_rest("{title: T}\n\n[C]\n\n") == ["# [C]"]
    plain = library.new_draft(tmp_path, "foglio.pdf", b"%PDF-1.4").read_text(encoding="utf-8").splitlines()
    assert plain[1] == "{title: Foglio}" and plain[2].startswith("{ext: ")


def test_chordsheet_public_link_and_text_into_the_library(tmp_path):
    """The app's import from chordsheet.com: a public link (one request to an address made from its code, no login) or a
    source text; nothing overwritten."""
    import io
    import urllib.error
    from modernsheet import chordsheet_com as C
    for u in ("https://www.chordsheet.com/public/ABCDEF", "chordsheet.com/public/ABCDEF", "https://www.chordsheet.com/public/png/ABCDEF",
              " https://www.chordsheet.com/public/source/ABCDEF ", "https://www.chordsheet.com/public/ABCDEF.pdf"):
        assert C.public_code(u) == "ABCDEF"
    for u in ("https://www.chordsheet.com/song/12/x", "https://example.com/public/ABCDEF", "https://evil.test/?u=https://www.chordsheet.com/public/ABCDEF",
              "https://www.chordsheet.com.evil.test/public/ABCDEF", "https://www.chordsheet.com/public/../song", ""):
        assert C.public_code(u) == ""
    asked = []

    def site(page):
        def open_url(req, timeout=None):
            asked.append(req.full_url)
            return io.BytesIO(page.encode())
        return open_url
    page = "<title>Prova · Band&middot; Chord Sheet Maker Online</title><pre class='x'>= Strofa\nC Am F G</pre>"
    text, title, artist = C.fetch_public("https://www.chordsheet.com/public/ABCDEF", site(page))
    assert asked == ["https://www.chordsheet.com/public/source/ABCDEF"] and (title, artist) == ("Prova", "Band")
    with pytest.raises(C.SiteError):
        C.fetch_public("https://www.chordsheet.com/public/ZZZZZZ", site("<p>nothing</p>"))     # an unknown code
    with pytest.raises(C.SiteError):
        C.fetch_public("https://example.com/x", site(page))

    def down(req, timeout=None):
        raise urllib.error.URLError("no network")
    with pytest.raises(C.SiteError):
        C.fetch_public("https://www.chordsheet.com/public/ABCDEF", down)
    path, problems = C.import_text(tmp_path, text, title, artist, "https://www.chordsheet.com/public/ABCDEF")
    chs = path.read_text()
    assert path.name == "Prova.chs" and problems == [] and "{artist: Band}" in chs and "/public/ABCDEF" in chs
    assert "{key: C}" in chs and "{tempo:" not in chs
    assert C.import_text(tmp_path, text, title)[0].name == "Prova 2.chs"
    assert C.import_text(tmp_path, "Title: Mio\nC F", "nome file")[0].name == "Mio.chs"         # its own title wins
    assert C.bar_count("= A\nC F G") == 3 and C.bar_count("") == 0 == C.bar_count("hello world, this is not one")


# ---- import from standard ChordPro (SPEC §9d)
def test_chordpro_import(tmp_path):
    """Short names spelled out, {chorus} → {ref}, N.C. and annotations, lines of words kept, tabs as typed, several songs in
    a file; the result opens in the lyrics view and reads without warnings."""
    from modernsheet import chordpro, library, parse
    text = ("{t: Luna}\n{st: Prova}\n{artist: Uno}\n{artist: Due}\n{key: G}\n{capo: 2}\n{meta: tempo 92}\n{time: 4/4}\n"
            "{copyright: nessuno}\n{np}\n\n{sov: Strofa}\nLa [G]luna | di car[Em7/B]ta\nsolo parole\n[N.C.]fer[*forte]mo [(C)]qui\n{eov}\n\n"
            "{soc}\nE can[C]to\n{eoc}\n{soc}\nAltro [D]coro\n{eoc}\n{chorus}\n{c: Assolo {x}\n{sot}\ne|--0--|  [1]\n{eot}\n"
            "Riga senza [Bb]sezione\n{new_song}\n{title: Seconda}\n[A]Ciao\n")
    songs = chordpro.convert(text)
    assert [s.title for s in songs] == ["Luna", "Seconda"] and all(s.notes == [] for s in songs)
    chs = songs[0].chs
    for line in ("{view: lyrics}", "{subtitle: Prova}", "{artist: Uno, Due}", "{tempo: 92}", "{capo: 2}", "# copyright: nessuno",
                 "{start_of_verse: Strofa}", "La [G]luna \\| di car[Em7/B]ta", "solo parole", '[N.C.]fer["forte"]mo [(C)]qui',
                 "{start_of_chorus: Chorus}", "{start_of_chorus: Chorus 2}", "{ref: Chorus 2}", "e|--0--|  [1]", "{end_of_tab}"):
        assert line in chs.split("\n"), line
    for s in songs:
        assert parse(s.chs).warnings == []
    odd = chordpro.convert("{title: X}\n{define: A frets 0 0 2 2 2 0}\n{boh: 1}\n{start_of_abc}\nX:1\n{end_of_abc}\n[Assolo]ciao [A]qui\n{chorus}\n")[0]
    assert len(odd.notes) == 5 and "import_warn" in odd.chs and '["Assolo"]ciao' in odd.chs and "# X:1" in odd.chs
    assert parse(odd.chs).warnings == []
    paths, to_check = chordpro.import_text(tmp_path, text, "file")
    assert [p.name for p in paths] == ["Luna.chs", "Seconda.chs"] and to_check == 0
    assert chordpro.import_text(tmp_path, "[A]Ciao", "nome file")[0][0].name == "nome file.chs"
    assert library.read_info(tmp_path / "Luna.chs").view == "lyrics"
    (tmp_path / "Luna.chs").write_text(chs.replace("{view: lyrics}\n", ""))      # without the directive it is like any other
    assert library.read_info(tmp_path / "Luna.chs").view == ""
    assert chordpro.decode("perché".encode("cp1252")) == "perché" == chordpro.decode("﻿perché".encode())


# ---- text with the chords over the words (chords_over.py, SPEC §9e)

ROOT = Path(__file__).resolve().parent.parent
EXAMPLES_IMPORT = ROOT / "examples-import"


def test_chords_over_italian_names_and_conventions():
    from modernsheet import chords_over as C
    for raw, want in (("DO7+", "Cmaj7"), ("DO7+/9", "Cmaj9"), ("DO7/9", "C9"), ("SI7/4", "B7sus4"), ("SI4", "Bsus4"),
                      ("LA-", "A-"), ("FA#m", "F#m"), ("Fa#m7/5-", "F#m7b5"), ("RE/9", "Dadd9"), ("Sol/Si", "G/B"),
                      ("SIb7", "Bb7"), ("RE/FA#", "D/F#"), ("Am7", "Am7"), ("G/B", "G/B"), ("C7(b9)", "C7(b9)")):
        assert C.chord(raw) == want, raw
    for word in ("la", "mi", "do", "sol", "Casa", "x", "fare"):               # words, not chords
        assert C.chord(word) is None, word
    assert C.chords_of("Passo per la strada") is None
    assert C.chords_of("La la la") is None                                   # "la" in small letters is a word
    assert C.chords_of("LA  MI  re") is None
    assert C.chords_of("SOL   RE  |  MIm  (x2)") == [(0, "G"), (6, "D"), (13, "Em"), (18, "(x2)")]


def test_chords_over_words_at_their_column():
    from modernsheet import chords_over as C
    assert C.merge([(0, "G"), (6, "C"), (40, "D"), (44, "E")], "Passo per la strada") == "[G]Passo [C]per la strada [D] [E]"
    assert C.merge([(3, "Am")], "fa__vole") == "fa[Am]vole"                  # held syllables: no underscores
    assert C.merge([(0, "G"), (9, "x2")], "Ciao") == "[G]Ciao (x2)"


def test_chords_over_example_to_chordpro_and_chs(tmp_path):
    from modernsheet import chords_over as C, parse
    text = (EXAMPLES_IMPORT / "esempio_accordi_sopra.txt").read_text(encoding="utf-8")
    assert C.looks_like(text)
    cho = C.to_chordpro(text)
    assert cho.startswith("{title: La strada del mercato}\n{comment: (testo e accordi originali")      # the heading
    assert "{capo: 2}" in cho and cho.count("La strada del mercato") == 1
    assert C.to_chordpro(text, "Altro titolo").startswith("{title: Altro titolo}\n{comment: La strada del mercato}")
    assert "{start_of_intro: Intro}\n[G] [D/F#] [Em7] [Cmaj7]\n{end_of_intro}" in cho
    assert "{start_of_verse: Strofa 1}\n[G]Passo per la [D/F#]strada del mercato\n" in cho
    assert "c'è [Em7]chi vende pane e chi [Cmaj7]vende favole\n" in cho                # fa__vole: no underscores
    assert "e la [G]mattina sa di caf[D/F#]fè\n" in cho                                # on a syllable
    assert "[Am7]e di cose da [D7sus4]fare [D7]\n" in cho                              # past the words: after them
    assert "{start_of_chorus: Rit}" in cho and "\n{chorus}\n" in cho                     # "Rit." alone: the chorus again
    assert "{start_of_outro: Finale}\n[C] [D] [G] (x2)\n{end_of_outro}" in cho
    assert C.to_chordpro("Intro:\nG  C\n").startswith("{start_of_intro: Intro}")      # no heading: no title
    paths, to_check = C.import_text(tmp_path, text, "La strada del mercato")
    chs = paths[0].read_text(encoding="utf-8")
    song = parse(chs)
    assert not song.warnings and to_check == 0 and "{view: lyrics}" in chs and "{ref: Rit}" in chs


def test_chords_over_is_not_chordpro_nor_plain_words():
    from modernsheet import chords_over as C
    assert not C.looks_like("{title: X}\n[G]Passo per la [C]strada\n[D]e poi\n")
    assert not C.looks_like("Passo per la strada\ndel mercato\n\nE poi a casa\n")
    assert C.looks_like("G  C\nPasso per la strada\nD   G\ndel mercato\n")


def test_chordpro_cli(tmp_path):
    import subprocess, sys
    src = tmp_path / "brano.txt"
    src.write_text("Intro:\nG  C\n\nSOL          DO\nPasso per la strada\nRE    SOL\ndel mercato\n", encoding="utf-8")
    run = subprocess.run([sys.executable, str(ROOT / "chordpro_cli.py"), str(src), "-o", str(tmp_path / "out")],
                         capture_output=True, text=True)
    assert run.returncode == 0, run.stderr
    assert "[G]Passo per la [C]strada" in (tmp_path / "out" / "brano.cho").read_text(encoding="utf-8")
    run = subprocess.run([sys.executable, str(ROOT / "chordpro_cli.py"), str(src), "--chs", "-o", str(tmp_path / "lib")],
                         capture_output=True, text=True)
    assert run.returncode == 0 and [f.name for f in (tmp_path / "lib").iterdir()] == ["Brano.chs"]     # the title's case
    plain = tmp_path / "plain.txt"
    plain.write_text("solo parole\nsenza accordi\n", encoding="utf-8")
    assert subprocess.run([sys.executable, str(ROOT / "chordpro_cli.py"), str(plain)], capture_output=True).returncode == 1


# ---- import from MusicXML (SPEC §9g)
EXAMPLES = Path(__file__).resolve().parent.parent / "src" / "examples"


@pytest.mark.parametrize("path", sorted(EXAMPLES.glob("*.chs")), ids=lambda p: p.stem)
def test_musicxml_import_round_trip(path):
    """Export (§9f) then import (§9g), with chords only and with the notes: the same chords, repeats, endings and keys
    in every bar, the same notes in the notated ones, no warnings."""
    from modernsheet import musicxml_in as mi
    from modernsheet import parse
    from modernsheet.musicxml_out import to_musicxml
    song = parse(path.read_text(encoding="utf-8"), base_dir=EXAMPLES)
    if not song.bars:
        return
    root = mi.read_root(to_musicxml(song).encode("utf-8"), "x.musicxml")
    infos = mi.parts(root)
    chords = mi.chord_part(infos)

    def norm(c):
        return "N.C." if c in ("/", "N.C.") else c.strip("()")
    for notes in (None, mi.default_notes(infos, chords)):
        back = parse(mi.to_chs(root, chords, notes).chs)
        assert not back.warnings
        assert [[norm(e.chord) for e in b.events if e.chord and not e.symbol] for b in back.bars] == \
            [[norm(e.chord) for e in b.events if e.chord and not e.symbol] for b in song.bars]
        assert [(b.repeat_start, b.repeat_end, b.volta, b.key) for b in back.bars] == \
            [(b.repeat_start, b.repeat_end, b.volta, b.key) for b in song.bars]
        if notes:
            for a, b in zip(song.bars, back.bars):
                if a.notation:
                    assert [(n.step, n.alter, n.octave, round(n.dur, 6)) for n in a.notation.notes] == \
                        [(n.step, n.alter, n.octave, round(n.dur, 6)) for n in b.notation.notes]


def _note(pitch, dur=4, kind="quarter", slash=False, lyric=""):
    head = "<notehead>slash</notehead>" if slash else ""
    lyr = f"<lyric><syllabic>single</syllabic><text>{lyric}</text></lyric>" if lyric else ""
    if pitch is None:
        return f"<note><rest/><duration>{dur}</duration><voice>1</voice><type>{kind}</type></note>"
    return (f"<note><pitch><step>{pitch[0]}</step><octave>{pitch[1]}</octave></pitch><duration>{dur}</duration>"
            f"<voice>1</voice><type>{kind}</type>{head}{lyr}</note>")


def _harm(step, kind="major"):
    return f"<harmony><root><root-step>{step}</root-step></root><kind>{kind}</kind></harmony>"


LEAD = """<?xml version="1.0"?><score-partwise version="4.0"><work><work-title>Prova</work-title></work>
<identification><creator type="composer">Qualcuno</creator></identification>
<part-list><score-part id="P1"><part-name>Voce</part-name></score-part><score-part id="P2"><part-name>Accordi</part-name>
</score-part><score-part id="P3"><part-name>Basso</part-name></score-part></part-list>
<part id="P1">{voice}</part><part id="P2">{chords}</part><part id="P3">{bass}</part></score-partwise>"""
ATTRS = ('<attributes><divisions>4</divisions><key><fifths>-1</fifths><mode>major</mode></key>'
         '<time><beats>4</beats><beat-type>4</beat-type></time></attributes>')


def _lead_sheet() -> str:
    """Four bars: a voice without chord symbols that sings in bars 3–4, chords on slashes (a double bar after bar 2),
    a bass line."""
    voice = "".join(f'<measure number="{i}">{ATTRS if i == 1 else ""}' +
                    (_note(None, 16, "whole") if i < 3 else _note(("F", 4), 8, "half", lyric="la") +
                     _note(("A", 4), 8, "half")) + "</measure>" for i in range(1, 5))
    slashes = "".join(_note(("B", 4), slash=True) for _ in range(4))
    chords = "".join(f'<measure number="{i}">{ATTRS if i == 1 else ""}{_harm(c, k)}{slashes}'
                     + ('<barline location="right"><bar-style>light-light</bar-style></barline>' if i == 2 else "")
                     + "</measure>" for i, (c, k) in enumerate([("F", "major"), ("G", "minor-seventh"),
                                                                ("F", "major"), ("G", "minor-seventh")], 1))
    bass = "".join(f'<measure number="{i}">{ATTRS if i == 1 else ""}{_note(("F", 2), 16, "whole")}</measure>'
                   for i in range(1, 5))
    return LEAD.format(voice=voice, chords=chords, bass=bass)


def test_musicxml_import_parts_and_sections(tmp_path):
    """The chord part is found by itself (slashes are not notes), the notes come from the part chosen; sections at the
    double bar, the same letter for the same chords; a compressed .mxl is read too; the song is saved and opens."""
    import zipfile

    from modernsheet import musicxml_in as mi
    from modernsheet import parse
    text = _lead_sheet()
    root = mi.read_root(text.encode(), "s.musicxml")
    infos = mi.parts(root)
    assert [(p.name, p.chords, p.notes, p.lyrics) for p in infos] == \
        [("Voce", 0, 4, True), ("Accordi", 4, 0, False), ("Basso", 0, 4, False)]
    chords = mi.chord_part(infos)
    assert chords.name == "Accordi" and mi.default_notes(infos, chords).name == "Voce"
    only = parse(mi.to_chs(root, chords, None).chs)
    assert only.meta["title"] == "Prova" and only.meta["composer"] == "Qualcuno" and only.meta["key"] == "F"
    assert [s.label for s in only.sections] == ["A", "A"]          # same chords after the double bar: A again
    assert not any(b.notation for b in only.bars)
    voice = parse(mi.to_chs(root, chords, infos[0]).chs)
    assert [bool(b.notation) for b in voice.bars] == [False, False, True, True]
    assert [e.chord for e in voice.bars[3].events] == ["Gm7"] and voice.bars[2].notation.notes[0].lyric == "la"
    assert not voice.warnings
    mxl = tmp_path / "s.mxl"
    with zipfile.ZipFile(mxl, "w") as z:
        z.writestr("META-INF/container.xml", '<container><rootfiles><rootfile full-path="s.xml"/></rootfiles></container>')
        z.writestr("s.xml", text)
    path, warnings = mi.import_file(tmp_path, mxl.read_bytes(), "s.mxl", 3)
    assert path.name == "Prova.chs" and not warnings
    song = parse(path.read_text(encoding="utf-8"))
    assert all(b.notation for b in song.bars) and song.bars[0].notation.notes[0].octave == 2 and not song.warnings
    with pytest.raises(ValueError):
        mi.read_root(b"<score-timewise/>", "t.xml")


def test_musicxml_bars_preview_and_insert(tmp_path):
    """MusicXML import with a range of bars (SPEC §9g): to_chs keeps only bars a–b, the first in the section its
    rehearsal mark began; import_file the same; Insert › From MusicXML writes the bars at the caret as notes
    (musicxml_in.insertion: {key}/{time} where they differ from the song's there, the file's sections left out inside
    a section) or as a {musicxml} line citing the file (musicxml_in.reference), copied next to the song without
    overwriting anything (library.place_file); the window (XmlImportDialog) checks the range."""
    from modernsheet import blocks, library, musicxml_in as mi, parse
    ex = Path(__file__).resolve().parents[1] / "src" / "examples"
    data = (ex / "due_parti.musicxml").read_bytes()
    root = mi.read_root(data, "due_parti.musicxml")
    infos = mi.parts(root)
    chords, voice = mi.chord_part(infos), infos[1]
    assert mi.measure_count(root) == 4 and mi.bar_range((3, 9), 4) == (3, 4) and mi.bar_range(None, 4) == (1, 4)
    whole = parse(mi.to_chs(root, chords, voice).chs)
    part = parse(mi.to_chs(root, chords, voice, bars=(2, 3)).chs)
    assert len(whole.bars) == 4 and len(part.bars) == 2 and not part.warnings
    assert [e.chord for e in part.bars[0].events if e.chord] == [e.chord for e in whole.bars[1].events if e.chord]
    path, _ = mi.import_file(tmp_path, data, "due_parti.musicxml", voice.index, (2, 3))
    assert len(parse(path.read_text()).bars) == 2

    chs = mi.to_chs(root, chords, voice, bars=(2, 3)).chs
    inside = mi.insertion(chs, "F", "3/4", True)
    assert inside.startswith("{key: C}\n{time: 4/4}\n{start_of_notes}") and "start_of_part" not in inside
    assert mi.insertion(chs, "C", "4/4", True).startswith("{start_of_notes}")
    assert mi.insertion(chs, "F", "3/4", True, bars_after=True).endswith("{end_of_notes}\n{key: F}\n{time: 3/4}")
    song = "{format: v2}\n{title: S}\n{key: C}\n{time: 4/4}\n\n{start_of_verse: A}\n| [C] | [G] |\n{end_of_verse}\n"
    caret = song.index("| [G] |") + len("| [G] |")
    ctx = blocks.context(song, blocks.target(song, caret))
    new, a, b = blocks.insert(song, caret, blocks.MUSICXML_BLOCK,
                              {"snippet": mi.insertion(chs, ctx.key, ctx.time, bool(ctx.section))})
    out = parse(new)
    assert len(out.bars) == 4 and not out.warnings and out.bars[2].notation is not None

    assert mi.reference("due_parti.musicxml", (2, 3), 4, 2, 2) == "{musicxml: due_parti.musicxml | 2-3 part=2}"
    assert mi.reference("x.mxl", None, 4, 1, 1) == "{musicxml: x.mxl}"
    (tmp_path / "song").mkdir()
    d = tmp_path / "song"
    assert library.place_file(d, "due_parti.musicxml", data) == "due_parti.musicxml"
    assert library.place_file(d, "due_parti.musicxml", data) == "due_parti.musicxml"          # the same: that one
    assert library.place_file(d, "due_parti.musicxml", b"<other/>") == "due_parti-2.musicxml"    # never overwritten
    (d / "sub").mkdir()
    (d / "sub" / "x.musicxml").write_bytes(data)
    assert library.place_file(d, "x.musicxml", data, d / "sub" / "x.musicxml") == "sub/x.musicxml"
    ref = mi.reference("due_parti.musicxml", (2, 3), 4, 2, 2)
    linked = parse(song.replace("| [C] | [G] |", ref), base_dir=d)
    assert len(linked.bars) == 2 and not linked.warnings, linked.warnings


def test_xml_import_dialog_checks_bars_and_mode():
    """XmlImportDialog: Import/Insert only with a range of the file's bars; keeping the file needs a part with notes;
    the answer says part, bars and mode."""
    import sys
    from types import SimpleNamespace as NS
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import musicxml_in as mi
    from import_dialog import XmlImportDialog
    ex = Path(__file__).resolve().parents[1] / "src" / "examples"
    root = mi.read_root((ex / "due_parti.musicxml").read_bytes(), "due_parti.musicxml")
    infos = mi.parts(root)
    page = NS(width=900, update=lambda *a: None, run_task=lambda *a: None, pop_dialog=lambda: None)
    d = XmlImportDialog(page, "due_parti.musicxml", root, infos, mi.chord_part(infos), infos[1], insert=True)
    assert d.bars() == (1, 4) and not d.ok.disabled
    d.first.value, d.last.value = "3", "2"
    d.refresh()
    assert d.bars() is None and d.ok.disabled
    d.first.value, d.last.value = "2", "3"
    d.mode.value = "file"
    d.notes.value = d.NONE
    d.refresh()
    assert d.ok.disabled                                 # the file kept, but no notes to show
    d.notes.value = "2"
    d.refresh()
    assert not d.ok.disabled
    import asyncio
    d.fut = asyncio.new_event_loop().create_future()
    d.done(True)
    assert d.fut.result() == {"notes": 2, "bars": (2, 3), "mode": "file"}


def test_csm_properties_as_comments(tmp_path):
    """The song's properties at the top of a chordsheet.com source as comments, with the site's names (SPEC §9): the
    header of the song; "-" is an empty field, other properties stay comments; the options still win; a draft reads
    them too (SPEC §2.2c)."""
    from modernsheet.chordsheet_com import convert
    from modernsheet.formats import parse
    text = ("# Title: Chupa toda\n# Artist: -\n# Small caption: Bossa\n# Annotation: capo 2\n# Key: C# Minor\n"
            "# BPM: 120\n# Time signature: 3:4\n# Progress: draft\n# Tags: latin, live\n# Remark: piano\n"
            "# chordsheet.com: /song/1/chupa-toda\n\n=Intro\n(E A E A_Bm)\n")
    chs = convert(text).chs
    for line in ("{title: Chupa toda}", "{subtitle: Bossa - capo 2}", "{key: C#m}", "{tempo: 120}", "{time: 3/4}",
                 "{tags: latin, live}", "# Progress: draft", "# Remark: piano", "# chordsheet.com: /song/1/chupa-toda"):
        assert line in chs.split("\n"), line
    assert "{artist" not in chs and not parse(chs).warnings
    assert "{title: Altro}" in convert(text, title="Altro").chs
    assert "{time: 4/4}" in convert("# Time signature: -\n= A\nC\n").chs
    assert "{key: Em}" in convert("# Key: E Minor (1 #)\n= A\nEm\n").chs        # the site's name with its accidentals
    assert "{start_of_bridge: Ponte}" in convert("= Ponte\nC\n").chs              # Italian section names
    (tmp_path / "b.draft.txt").write_text(text)
    song = parse("{format: v2}\n{title: Bozza}\n{draft: $tmp=b.draft.txt}\n", base_dir=tmp_path)
    assert song.draft_song.meta["title"] == "Chupa toda" and song.draft_song.meta["key"] == "C#m"


def test_a_draft_is_imported_in_the_key_it_is_shown_in(tmp_path):
    """Import as a song (SPEC §2.2c) takes the preview's transposition: chords and {key} moved, spelled for the new key."""
    from modernsheet import chordsheet_com
    src = (Path(__file__).parent.parent / "src/examples/027_esterno_da_chordsheet.draft.txt").read_text(encoding="utf-8")
    path, _ = chordsheet_com.import_text(tmp_path, src, "Giro", transpose=3)
    chs = path.read_text(encoding="utf-8")
    assert "{key: Eb}" in chs and "[Abmaj7]" in chs and "[Fm7] [Bb7]" in chs and "[C]" not in chs
    plain, _ = chordsheet_com.import_text(tmp_path, src, "Giro")
    assert "{key: C}" in plain.read_text(encoding="utf-8")
    assert chordsheet_com.transpose_chs('| [C:2 "uno"] [G/B] |\n# [C] resta\n{key: C}', 2) == \
        '| [D:2 "uno"] [A/C#] |\n# [C] resta\n{key: D}'



def test_import_an_external_pdf_into_the_library(tmp_path, monkeypatch):
    """Import with External file (SPEC §8.2g): the PDF copied into the open folder with a {ext} song, opened in the
    editor; the development log on (it once stopped the import: a field named like its own argument)."""
    import asyncio
    import io
    import devlog
    import main
    from import_dialog import Picked
    from modernsheet import library
    monkeypatch.setattr(devlog, "_file", io.StringIO())
    monkeypatch.setattr(devlog, "_start", 0.0)

    class Dialog:
        def __init__(self, *a):
            pass

        async def run(self):
            return Picked("pdf", "Foglio.pdf", b"%PDF-1.4 fake", None, external=True)
    monkeypatch.setattr(main, "ImportDialog", Dialog)
    app = object.__new__(main.App)
    app.root, app.page, app.picker = tmp_path, None, None
    opened, toasts = [], []
    app.target_folder = lambda: tmp_path
    app.rescan, app.toast = lambda: None, toasts.append
    app.open_song = lambda path, edit=False: opened.append((path, edit))
    app.place_label = lambda p: p.name

    async def nothing():
        return None
    app.sync_now = nothing
    app.run = lambda coro: coro.close()
    asyncio.run(app.open_import())
    (song, edit), = opened
    assert not edit and "{ext: Foglio.draft.pdf}" in song.read_text()      # opened closed, like every song
    assert (tmp_path / "Foglio.draft.pdf").read_bytes() == b"%PDF-1.4 fake" and library.read_info(song).ext == "pdf"
    assert '"import"' in devlog._file.getvalue()


# ---- link import plugins (SPEC §9h)
PLUGIN_DIR = Path(__file__).resolve().parents[1] / "examples-import" / "esempio_plugin"


def _manifest(**changes):
    import json
    data = json.loads((PLUGIN_DIR / "plugin.json").read_text(encoding="utf-8"))
    data.update(changes)
    return data


def test_a_plugin_is_rules_checked_before_it_is_installed():
    """plugin.json (SPEC §9h): the fields it needs, every pattern on a named site, a known `as`; nothing else is read."""
    import pytest
    from modernsheet import plugins
    p = plugins.parse_manifest(_manifest())
    assert (p.id, p.kind, p.extract.cls, p.extract.inside) == ("app.modernsheet.esempio", "chords", "chiave", "pre")
    assert p.matches("https://example.com/brani/la-strada") and p.matches("https://www.example.com/brani/x")
    assert not p.matches("https://example.org/brani/x") and not p.matches("ftp://example.com/brani/x")
    for bad in ({"plugin_format": 2}, {"id": "Con Spazi"}, {"match": ["*"]}, {"match": ["https://*/x"]},
                {"match": []}, {"as": "python"}, {"extract": {"class": "x"}}, {"name": ""},
                {"extract": {"tag": "div", "pattern": "("}}):
        with pytest.raises(plugins.PluginError):
            plugins.parse_manifest(_manifest(**bad))
    with pytest.raises(plugins.PluginError):
        plugins.read_package(b"PK\x03\x04 not a zip")
    with pytest.raises(plugins.PluginError):
        plugins.read_package(b"x" * (plugins.MAX_ZIP + 1))


def test_plugins_installed_switched_off_updated_and_removed(tmp_path):
    """A plugin installed from its .zip or its plugin.json, into a folder of its own; switched off it is kept but not
    offered to Import; a new version replaces it and stays as it was; removed, it is gone."""
    import json
    from modernsheet import link_import, plugins
    zipped = (PLUGIN_DIR.parent / "esempio_plugin.zip").read_bytes()
    p, old = plugins.install(tmp_path, zipped)
    assert old is None and (tmp_path / p.id / "plugin.json").exists()
    assert [x.id for x in plugins.installed(tmp_path)] == [p.id]
    link = "https://example.com/brani/la-strada-del-mare"
    found = link_import.for_link(link, link_import.link_importers(plugins.installed(tmp_path)))
    assert found and found[0].id == p.id and "Esempio di plugin" in found[1]
    plugins.set_enabled(tmp_path, p.id, False)
    assert not plugins.installed(tmp_path)[0].enabled
    assert link_import.for_link(link, link_import.link_importers(plugins.installed(tmp_path))) is None
    newer, old = plugins.install(tmp_path, json.dumps(_manifest(version="1.1.0")).encode())
    assert old.version == "1.0.0" and newer.version == "1.1.0" and not plugins.installed(tmp_path)[0].enabled
    plugins.remove(tmp_path, p.id)
    assert plugins.installed(tmp_path) == [] and not (tmp_path / p.id).exists()
    assert plugins.installed(tmp_path / "nothing") == [] and plugins.installed(None) == []


def test_a_plugin_reads_its_part_of_the_page():
    """The page read with the example plugin: only the <pre><div class="chiave"> (chords over their syllables, spaces
    kept, the chord spans gone), the title and artist from their tags; the song imported as chords over the words."""
    import pytest
    from modernsheet import chordpro, chords_over, parse, plugins
    page = (PLUGIN_DIR / "pagina.html").read_text(encoding="utf-8")
    p = plugins.parse_manifest(_manifest())
    got = plugins.run(p, "https://example.com/brani/la-strada-del-mare", fetch=lambda link: page)
    assert (got.kind, got.title, got.artist) == ("chords", "La strada del mare", "Modern Sheet")
    assert got.text.startswith("C             Am\nScendo piano") and "pubblicita" not in got.text
    assert "\n\nF            C\nOh, strada del mare," in got.text and "<span" not in got.text
    assert chords_over.looks_like(got.text)
    chs = chordpro.convert(chords_over.to_chordpro(got.text, title=got.title, artist=got.artist))[0].chs
    song = parse(chs)
    assert not song.warnings and song.meta["title"] == "La strada del mare"
    by_url = plugins.run(plugins.parse_manifest(_manifest(title="from_url", artist="")),
                         "https://example.com/brani/la-strada-del-mare.html", fetch=lambda link: page)
    assert (by_url.title, by_url.artist) == ("La strada del mare", "")
    with pytest.raises(plugins.PluginError):                     # a page without the part: said, nothing imported
        plugins.run(p, "https://example.com/brani/x", fetch=lambda link: "<html><pre>niente</pre></html>")
    only = plugins.Rule(tag="div", cls="chiave", inside="pre", pattern=r"Oh, (strada del mare)")
    assert plugins.extract(page, only) == "strada del mare"


def test_the_import_window_offers_a_plugin_for_its_links():
    """A link of a plugin's site in Import: the plugin named, Import enabled, the link handed to it."""
    from import_dialog import ImportDialog
    from modernsheet import link_import, plugins

    class Page:
        def update(self, *a):
            pass
    d = ImportDialog(Page(), None, link_import.link_importers([plugins.parse_manifest(_manifest())]))
    d.link.value = "https://example.com/brani/la-strada-del-mare"
    d.refresh()
    assert not d.ok.disabled and "Esempio di plugin" in d.status.value
    assert (d.picked.kind, d.picked.importer.id) == ("link", "app.modernsheet.esempio")
    d.link.value = "https://example.org/brani/x"                 # no importer knows it
    d.refresh()
    assert d.ok.disabled


def test_the_app_imports_what_a_link_importer_gives(tmp_path):
    """App.import_link: the importer read in a thread, then the import of the kind it gives; an error is said."""
    import asyncio
    import types
    import main
    from modernsheet import plugins
    app = object.__new__(main.App)
    done, said = [], []
    app.target_folder = lambda: tmp_path
    app.toast = said.append
    app.import_ireal = lambda text: _record(done, "ireal", text)
    app.import_chordsheet = lambda text, title, artist="", origin="": _record(done, "chordsheet", title, origin)
    app.import_chordpro = lambda dest, text, name: _record(done, "chordpro", name, "{title: La strada" in text)
    app.import_chs_file = lambda name, data, src: _record(done, "chs", name)

    class Fake:
        id = "x"

        def __init__(self, got):
            self.got = got

        def fetch(self, link):
            if isinstance(self.got, Exception):
                raise self.got
            return self.got
    page = (PLUGIN_DIR / "pagina.html").read_text(encoding="utf-8")
    got = plugins.run(plugins.parse_manifest(_manifest()), "https://example.com/brani/a", fetch=lambda link: page)
    for fetched in (got, plugins.Fetched("ireal", "irealb://x"), plugins.Fetched("chordsheet", "C", "T", "", "u"),
                    plugins.Fetched("chs", "{title: Uno}\n", "Uno/Due")):
        asyncio.run(app.import_link(Fake(fetched), "https://example.com/brani/a"))
    assert done == [("chordpro", "La strada del mare", True), ("ireal", "irealb://x"), ("chordsheet", "T", "u"),
                    ("chs", "Uno Due.chs")]
    asyncio.run(app.import_link(Fake(plugins.PluginError("niente")), "https://example.com/brani/a"))
    assert len(said) == 1 and "niente" in said[0]


async def _record(done, *what):
    done.append(what)


def test_make_plugin_builds_the_zip_the_app_installs(tmp_path, capsys):
    """tools/make_plugin.py: the JSON checked as the app checks it, then a .zip named <id>-<version>.zip with it as
    plugin.json; a wrong JSON writes nothing and says why."""
    import importlib.util
    import json
    from modernsheet import plugins
    spec = importlib.util.spec_from_file_location("make_plugin", PLUGIN_DIR.parents[1] / "tools" / "make_plugin.py")
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    src = tmp_path / "mio.json"
    src.write_text(json.dumps(_manifest(version="2.0.0")), encoding="utf-8")
    assert tool.main([str(src), "--check"]) == 0 and not list(tmp_path.glob("*.zip"))
    assert tool.main([str(src), "-o", str(tmp_path / "out")]) == 0
    built = tmp_path / "out" / "app.modernsheet.esempio-2.0.0.zip"
    plugin, _ = plugins.install(tmp_path / "plugins", built.read_bytes())
    assert plugin.version == "2.0.0"
    src.write_text(json.dumps(_manifest(match=["*"])), encoding="utf-8")
    assert tool.main([str(src)]) == 1 and "match" in capsys.readouterr().err
