"""Setlists (src/modernsheet/setlist.py) and what moves under them: songs and folders renamed, moved, deleted."""
import asyncio
import unicodedata
from pathlib import Path

import pytest

from modernsheet import library as L, setlist as S, sync


@pytest.fixture
def root(tmp_path):
    for rel, key in (("Jazz/Blue Bossa.chs", "Cm"), ("Jazz/Autumn.chs", "Gm"), ("Pop/Luna.chs", "")):
        p = tmp_path / rel
        p.parent.mkdir(exist_ok=True)
        p.write_text("{format: v1}\n{title: " + p.stem + "}\n" + (f"{{key: {key}}}\n" if key else ""), encoding="utf-8")
    return tmp_path


def gig(root, *songs):
    s = S.create(root, "Gig")
    s.entries = [S.Entry(x) for x in songs]
    S.save(s)
    return s


def songs(root):
    return [e.song for e in S.load_all(root)[0].entries]


def test_file_round_trip():
    text = ("{setlist: Wedding}\n{date: 2026-12-13}\n{note: dinner at 8}\n{future: x}\nJazz/Blue Bossa.chs | key: Bb | note: voice: alone\n"
            "./#1 hit.chs | key: +2\nPop/Luna.chs\n")
    s = S.parse(text)
    assert (s.name, s.date, s.note, s.extra) == ("Wedding", "2026-12-13", "dinner at 8", ["{future: x}"])
    assert s.entries == [S.Entry("Jazz/Blue Bossa.chs", "Bb", "voice: alone"), S.Entry("#1 hit.chs", "+2"), S.Entry("Pop/Luna.chs")]
    assert S.to_text(s) == text
    s.name, s.entries[0].note = "A } b", "two\nlines | bar"
    again = S.parse(S.to_text(s))
    assert len(again.entries) == 3 and again.entries[0].note == "two lines / bar"


def test_keys():
    assert S.semitones("Cm", "Am") == -3 and S.semitones("G", "Bb") == 3 and S.semitones("", "+2") == 2
    assert S.semitones("G", "") == 0 == S.semitones("", "Bb") == S.semitones("G", "rubbish")
    assert S.played_key("G", "") == "G" and S.played_key("G", "Bb") == "Bb" and S.played_key("", "+2") == "+2"
    assert S.played_key("G", "+2") == "A"
    key = ""
    for want in ("+1", "+2", "+3"):                     # the semitones are kept, not the key reached (0.106)
        key = S.step("G", key, 1)
        assert key == want
    assert S.step("G", "Ab", -1) == "" and S.step("G", "Bb", 1) == "+4" and S.step("", "", -1) == "-1" and S.step("", "-1", 1) == ""
    key = ""
    for _ in range(12):
        key = S.step("Em", key, 1)
    assert key == ""
    # − keeps going down as the song's own transposition does: never from −5 to +6 (SPEC §8.2d)
    key, seen = "", []
    for _ in range(11):
        key = S.step("C", key, -1)
        seen.append(S.semitones("C", key))
    assert seen == list(range(-1, -12, -1)) and key == "-11" and S.effective_key("C", key) == "Db"
    assert S.step("C", key, -1) == "" and S.step("C", "-6", 1) == "-5" and S.step("C", "F#", 1) == "+7"


def test_create_duplicate_rename(root):
    a, b = gig(root, "Pop/Luna.chs"), S.create(root, "Gig")
    assert a.path != b.path and a.path.parent.name == S.FOLDER
    c = S.duplicate(root, a, "Next")
    assert [e.song for e in S.load(c.path).entries] == ["Pop/Luna.chs"]
    old = c.path
    S.rename(root, c, "Other")
    assert not old.exists() and S.load(c.path).name == "Other"
    c.note, c.date = "at {8}\nsharp", "2027-01-01"
    S.save(c)
    assert S.load(c.path).note == "at {8) sharp"
    assert [s.name for s in S.load_all(root)] == ["Other", "Gig", "Gig"]
    old = S.parse("{setlist: A}\n{date: 2026-12-13}\n")                # written by 0.65.0
    assert (old.date, old.note) == ("2026-12-13", "")
    old = S.parse("{setlist: A}\n{date: Saturday, at 9}\n")
    assert (old.date, old.note) == ("", "Saturday, at 9") and "{date" not in S.to_text(old)
    assert S.duplicate(root, c, "Copy").date == "" and c.date
    assert [S.read_date(x) for x in ("03/12/2026", "3/12/2026", " 3.12.2026 ", "2026-12-03")] == ["2026-12-03"] * 4
    assert [S.read_date(x) for x in ("31/02/2026", "12/13/2026", "3/12/26", "soon", "")] == [""] * 5
    assert S.show_date("2026-12-03") == "03/12/2026" and S.show_date("") == ""
    assert not list((root / S.FOLDER).glob(".*"))


def test_setlists_follow_songs_and_folders(root):
    gig(root, "Jazz/Blue Bossa.chs", "Jazz/Autumn.chs", "Pop/Luna.chs")
    r = L.rename_song(root / "Jazz/Blue Bossa.chs", "Bossa Blu", "Bossa Blu", root)
    assert r.setlists == ["Gig"] and L.read_title(r.path) == "Bossa Blu" and not (root / "Jazz/Blue Bossa.chs").exists()
    L.move_song(root / "Jazz/Autumn.chs", root / "Pop", root)
    assert songs(root) == ["Jazz/Bossa Blu.chs", "Pop/Autumn.chs", "Pop/Luna.chs"]
    L.rename_folder(root / "Pop", "Popular", root)
    assert songs(root) == ["Jazz/Bossa Blu.chs", "Popular/Autumn.chs", "Popular/Luna.chs"]
    with pytest.raises(ValueError):
        L.rename_song(root / "Popular/Autumn.chs", "x", "Luna", root)                 # never overwrites
    with pytest.raises(ValueError):
        L.rename_song(root / "Popular/Autumn.chs", " ", "x", root)
    (root / "Jazz/Luna.chs").write_text("other")
    with pytest.raises(ValueError):
        L.move_song(root / "Popular/Luna.chs", root / "Jazz", root)
    assert (root / "Jazz/Luna.chs").read_text() == "other" and (root / "Popular/Luna.chs").exists()
    L.rename_song(root / "Popular/Luna.chs", "Luna", "luna", root)                    # the case alone
    assert [p.name for p in (root / "Popular").iterdir() if p.name.lower() == "luna.chs"] == ["luna.chs"]


def test_moving_a_song_rewrites_its_musicxml_references(root):
    (root / "Jazz/riff.musicxml").write_text("<x/>")
    song = root / "Jazz/Autumn.chs"
    song.write_text("{title: Autumn}\n{musicxml: riff.musicxml | 1-2}\n")
    new = L.move_song(song, root / "Pop", root).path
    assert "{musicxml: ../Jazz/riff.musicxml | 1-2}" in new.read_text() and (root / "Jazz/riff.musicxml").exists()
    back = L.move_song(new, root / "Jazz", root).path
    assert "../Jazz/riff.musicxml" not in back.read_text() and "{musicxml: riff.musicxml | 1-2}" in back.read_text()


def test_missing_songs_stay_in_the_setlist(root):
    s = gig(root, "Jazz/Autumn.chs", "Pop/Luna.chs")
    assert S.using(root, ["Pop/Luna.chs"]) == ["Gig"] and S.using(root, ["Jazz/Blue Bossa.chs"]) == []
    L.delete_song(root / "Pop/Luna.chs", root)
    assert songs(root) == ["Jazz/Autumn.chs", "Pop/Luna.chs"]
    assert S.song_path(root, s.entries[0]) and S.song_path(root, s.entries[1]) is None
    (root / unicodedata.normalize("NFC", "Perché.chs")).write_text("x")
    assert S.song_path(root, S.Entry(unicodedata.normalize("NFD", "Perché.chs")))


def test_delete_folder(root, tmp_path_factory):
    trash = tmp_path_factory.mktemp("trash")
    L.delete_folder(root / "Jazz", root, trash, "2026-12-03")
    assert not (root / "Jazz").exists() and (trash / "2026-12-03/Jazz/Autumn.chs").exists()
    L.delete_folder(root / "Pop", root)
    assert not (root / "Pop").exists()
    for bad in (root, root.parent):
        with pytest.raises(ValueError):
            L.delete_folder(bad, root)


def test_setlists_are_synced_and_in_the_backup(root):
    gig(root, "Pop/Luna.chs", "Jazz/Autumn.chs")
    assert sync.is_synced("Setlist/Gig.setlist")
    r = L.import_zip(root, L.library_zip(root), "Backup.zip", root)
    assert len(r.songs) == 3 and not (r.folder / "Setlist").exists()
    copies = S.load_all(root)
    assert len(copies) == 2
    assert all(S.song_path(root, e) for s in copies for e in s.entries)
    assert {e.song.split("/")[0] for s in copies for e in s.entries} == {"Pop", "Jazz", "Backup"}


def test_live_goes_through_the_songs_that_are_there(root):
    """Page turns cross from a song to the next and back; a missing song is skipped; the strip says what comes next."""
    import asyncio
    from types import SimpleNamespace as NS
    import main
    from setlist_view import Live
    s = gig(root, "Jazz/Autumn.chs", "Jazz/gone.chs", "Jazz/Blue Bossa.chs")
    s.entries[2].key = "Am"
    app = object.__new__(main.App)
    app.root, app.sl, app.tree, app.page = root, s, L.scan(root), NS(update=lambda: None)
    app.sl_songs = {x.path: x for x in app.tree.walk()}
    app.live, app.dl, app.current_page, app.zoom = Live([0, 2], 0), NS(pages=[1, 2]), 0, 1
    app.fullscreen, app.full_fit, app.settings = True, "page", NS(page_turn="single")       # by page, whole pages
    app.draw_single = lambda: None

    async def full_go(x, y):
        pass
    app.full_go = full_go
    shown = []

    async def show_live(n, last_page=False):
        shown.append((n, last_page))
    app.show_live = show_live
    # the key of the song being played, then the next one in its key of the evening (the sheet follows it: no instrument)
    assert app.strip_label() == f"1/2 · Gm · {main.tr('sl.next')}: Blue Bossa (Am)"
    asyncio.run(app.live_turn(1))
    assert app.current_page == 1 and not shown
    asyncio.run(app.live_turn(1))
    app.live.at, app.current_page = 1, 0
    asyncio.run(app.live_turn(-1))
    assert shown == [(1, False), (0, True)]
    app.current_page = 1
    asyncio.run(app.live_turn(1))                                     # the end: stays there
    app.full_fit, app.live.at, room = "width", 0, [True, False]        # as wide as the screen: first the rest of the
                                                                       # song, by portions, then the next one
    async def full_portion(d):
        return room.pop(0)
    app.full_portion = full_portion
    asyncio.run(app.live_turn(1))
    assert len(shown) == 2
    asyncio.run(app.live_turn(1))
    assert shown.pop() == (1, False)
    app.settings.page_turn, app.full_fit, app.live.at, room = "scroll", "page", 0, [True, False]   # continuous: the
                                                                       # rest of the song first, then the next one
    async def continuous_step(d):
        return room.pop(0)
    app.continuous_step = continuous_step
    asyncio.run(app.live_turn(1))
    assert len(shown) == 2                                             # still in the song
    asyncio.run(app.live_turn(1))
    assert shown.pop() == (1, False)
    app.settings.page_turn, app.full_fit, app.live.at = "single", "page", 1
    assert len(shown) == 2 and app.strip_label().startswith("2/2 · Am · ")


def test_rows_keep_their_key_when_reordered(root):
    """Dragging a row works only if its key moves with the song (Flet then moves the row instead of rewriting it)."""
    import main
    s = gig(root, "Jazz/Autumn.chs", "Jazz/gone.chs", "Pop/Luna.chs")
    app = object.__new__(main.App)
    app.root, app.sl, app.sl_at, app.tree = root, s, 0, L.scan(root)
    app.sl_songs = {x.path: x for x in app.tree.walk()}

    def keys():
        return [app.setlist_row(i, e).key for i, e in enumerate(s.entries)]
    before = keys()
    assert len(set(before)) == 3
    app.save_setlist = lambda preview=True: None
    from types import SimpleNamespace as NS
    app.on_sl_reorder(NS(old_index=0, new_index=2))
    assert keys() == [before[1], before[2], before[0]] and app.sl_at == 2          # the selected song stays selected


def test_new_songs_go_after_the_selected_one(root):
    import main
    app = object.__new__(main.App)
    app.sl, app.sl_at, app.save_setlist = S.Setlist("x"), 0, lambda preview=True: None
    app.insert_songs(["a", "d"])
    app.sl_at = 0
    app.insert_songs(["b"])
    app.insert_songs(["c"])                                        # goes on from the one just added
    assert [e.song for e in app.sl.entries] == ["a", "b", "c", "d"] and app.sl_at == 2
    app.select_entry = main.App.select_entry.__get__(app)
    app.draw_setlist = lambda preview=True: None
    app.select_entry(2)                                            # a click on the selected row unselects it:
    assert app.sl_at == -1                                         # then new rows go at the end
    asyncio.run(app.add_break())
    app.insert_songs(["e"])
    assert [(e.song, e.brk) for e in app.sl.entries][-3:] == [("d", False), ("", True), ("e", False)]
    app.sl_at = 1
    asyncio.run(app.remove_entry(1))                               # the selected row removed: none is selected
    assert app.sl_at == -1


def test_the_key_column_shows_the_key_played_and_the_offset_beside_it():
    import main
    app = main.App.__new__(main.App)
    app.found_key = lambda song: "F"                     # (the key found from the chords, for a song without {key})
    import flet as ft

    def texts(c):
        if not c.visible:
            return []
        out = [c.value] if isinstance(c, ft.Text) else []
        for k in ("content", "controls"):
            v = getattr(c, k, None)
            for x in (v if isinstance(v, list) else [v] if v is not None else []):
                out += texts(x)
        return out

    def row(song_key, key, transpose=""):
        song, e = L.SongFile(None, "x", key=song_key), S.Entry("x", key, transpose=transpose)
        return texts(main.App.key_column(app, song, e)), main.App.offset_label(song, e).content.value
    assert row("G", "A") == (["A", "da G"], "+2")       # the sheet follows the key of the evening
    assert row("G", "") == (["G"], "0")
    assert row("", "+2") == (["≈G", "da F"], "+2")    # found from the chords, moved by the setlist
    assert row("E", "+1", "0") == (["F", "da E", "+1"], "+1")   # key F read in E: a "+1" badge over F
    assert row("C", "", "-2") == (["C", "+2"], "0")        # read in B♭, played in C: the instrument +2


@pytest.mark.parametrize("zone", ["Europe/Rome", "America/Los_Angeles", "Asia/Tokyo", "UTC"])
def test_the_day_of_the_calendar_does_not_slip(zone, monkeypatch):
    """Flet's calendar gives midnight of the chosen day as UTC: in Italy, the evening before."""
    import time
    from datetime import date, datetime, timezone
    from setlist_view import picked_day
    if not hasattr(time, "tzset"):
        pytest.skip("no time zones to set here")
    monkeypatch.setenv("TZ", zone)
    time.tzset()
    try:
        for day in (date(2026, 12, 3), date(2026, 7, 1), date(2026, 3, 29)):
            sent = datetime(day.year, day.month, day.day).astimezone(timezone.utc)
            assert picked_day(sent) == day == picked_day(datetime(day.year, day.month, day.day)) == picked_day(day)
    finally:
        monkeypatch.undo()
        time.tzset()


def test_effective_key_with_the_setlists_transposition():
    assert S.effective_key("G", "") == "G"
    assert S.effective_key("G", "A") == "A"
    assert S.effective_key("", "+2", found="F") == "G"      # no {key}: the one found from the chords, moved
    assert S.effective_key("", "", found="Dm") == "Dm"
    assert S.effective_key("", "+2") == ""                   # nothing known


def test_the_search_in_the_setlists_folder_filters_the_setlists(tmp_path):
    """In the Setlist folder the search box looks for setlists (name, date, note, songs), never lists the library's songs."""
    from types import SimpleNamespace as NS
    import main
    root = tmp_path / "lib"
    (root / "Jazz").mkdir(parents=True)
    (root / "Jazz" / "Creep.chs").write_text("{title: Creep}\n", encoding="utf-8")
    (root / "Jazz" / "Autumn.chs").write_text("{title: Autumn Leaves}\n", encoding="utf-8")
    a = S.create(root, "Matrimonio"); a.entries = [S.Entry("Jazz/Creep.chs")]; S.save(a)
    b = S.create(root, "Serata jazz"); b.entries = [S.Entry("Jazz/Autumn.chs")]; S.save(b)
    app = object.__new__(main.App)
    app.root, app.tree, app.sl_songs = root, L.scan(root), {}
    app.cwd = app.setlists_home
    app.special_card = lambda icon, title, *a, **k: NS(title=title)
    app.setlist_menu = lambda s: None
    names = lambda q: (setattr(app, "query", q), [c.title for c in app.setlist_items(True)])[1]   # noqa: E731
    assert names("") == ["Matrimonio", "Serata jazz"]
    assert names("creep") == ["Matrimonio"]          # by a song in it
    assert names("SERATA") == ["Serata jazz"]       # by name, case ignored
    assert names("nulla") == []


def test_the_library_search_starts_from_the_open_folder(tmp_path):
    root = tmp_path / "lib"
    (root / "Jazz" / "Bossa").mkdir(parents=True)
    (root / "Pop").mkdir()
    for rel in ("Jazz/Blue.chs", "Jazz/Bossa/Blue Bossa.chs", "Pop/Blue Moon.chs"):
        (root / rel).write_text("{title: %s}\n" % Path(rel).stem, encoding="utf-8")
    tree = L.scan(root)
    jazz = tree.find(root / "Jazz")
    assert sorted(s.title for s in L.search(jazz, "blue")) == ["Blue", "Blue Bossa"]      # its subfolders, not Pop
    assert len(L.search(tree, "blue")) == 3


def test_a_setlist_is_shared_as_a_zip_laid_out_as_a_library(tmp_path):
    """Setlist/<name>.setlist pointing to <name>/<song>.chs, the cited files beside the songs, references rewritten
    (SPEC §8.2d): importing it is unpacking it into a library."""
    import io
    import zipfile
    root = tmp_path / "lib"
    (root / "Jazz").mkdir(parents=True)
    (root / "Pop").mkdir()
    (root / "shared").mkdir()
    (root / "shared" / "intro.musicxml").write_text("<score/>", encoding="utf-8")
    (root / "Jazz" / "Blue.chs").write_text("{title: Blue}\n{musicxml: ../shared/intro.musicxml}\n", encoding="utf-8")
    (root / "Pop" / "Blue.chs").write_text("{title: Blue pop}\n", encoding="utf-8")
    s = S.create(root, "Serata 13")
    s.entries = [S.Entry("Jazz/Blue.chs", key="A", note="voce sola"), S.Entry("Pop/Blue.chs"), S.Entry("Jazz/gone.chs"),
                 S.Entry("Jazz/Blue.chs")]
    S.save(s)
    z = zipfile.ZipFile(io.BytesIO(S.share_zip(root, s)))
    names = sorted(z.namelist())
    assert names == ["Serata 13/Blue 2.chs", "Serata 13/Blue.chs", "Serata 13/intro.musicxml", "Setlist/Serata 13.setlist"]
    assert "{musicxml: intro.musicxml}" in z.read("Serata 13/Blue.chs").decode()
    shared = S.parse(z.read("Setlist/Serata 13.setlist").decode())
    assert [(e.song, e.key, e.note) for e in shared.entries] == [
        ("Serata 13/Blue.chs", "A", "voce sola"), ("Serata 13/Blue 2.chs", "", ""), ("Jazz/gone.chs", "", ""),
        ("Serata 13/Blue.chs", "", "")]
    other = tmp_path / "other"                          # unpacked into another library: every song is found
    z.extractall(other)
    loaded = S.load(other / "Setlist" / "Serata 13.setlist")
    assert [bool(S.song_path(other, e)) for e in loaded.entries] == [True, True, False, True]


def test_the_running_order_is_a_table_in_one_or_two_columns():
    """Clean style, Legible font; artist under the title; key as played, "+2 · from G" under a transposed one; more than
    15 songs: two columns, 30 a page (SPEC §8.2d)."""
    from modernsheet.pdf import pdf_bytes
    s = S.Setlist("Matrimonio", date="2026-12-13", note="cena alle 20")
    rows = [S.PrintRow("Alba", "Duo Rossi", "A", semis=2, own="G"), S.PrintRow("Sera", "", "Bb"),
            S.PrintRow("Senza chiave", key="G", found=True), S.PrintRow("Manca", missing=True)]
    dl = S.running_order(s, rows)
    texts = [o[3] for p in dl.pages for o in p if o[0] == "text"]
    fonts = {o[4] for p in dl.pages for o in p if o[0] == "text"}
    assert texts[:2] == ["Matrimonio", "13/12/2026 · cena alle 20"] and fonts <= {"Legible", "LegibleB", "Sym"}
    assert {"Duo Rossi", "+2 · from G", "≈G", "file not found", "♭"} <= set(texts) and len(dl.pages) == 1
    xs = lambda page: {round(o[1]) for o in page if o[0] == "text" and o[3] in {"1", "16"}}
    assert len(xs(dl.pages[0])) == 1
    many = S.running_order(s, [S.PrintRow(f"Brano {n}") for n in range(40)])
    assert len(many.pages) == 2 and len(xs(many.pages[0])) == 2         # 1 and 16 side by side; 31-40 on page 2
    assert pdf_bytes(many).startswith(b"%PDF")


def test_a_break_is_a_line_of_its_own_among_the_songs(root):
    """{break} / {break: note} in its place (SPEC §8.2d): kept on saving, never a missing song, unnumbered in the PDF,
    left as it is in the shared .zip, and said in the live strip before the song after it."""
    import io
    import zipfile
    import main
    s = S.parse("{setlist: Sera}\nJazz/Autumn.chs\n{break: 20 minuti}\nJazz/Blue Bossa.chs\n{break}\n{futuro}\n")
    assert [(e.song, e.note, e.brk) for e in s.entries] == [
        ("Jazz/Autumn.chs", "", False), ("", "20 minuti", True), ("Jazz/Blue Bossa.chs", "", False), ("", "", True)]
    assert s.extra == ["{futuro}"]
    assert S.to_text(s).splitlines()[1:] == ["{futuro}", "Jazz/Autumn.chs", "{break: 20 minuti}", "Jazz/Blue Bossa.chs",
                                            "{break}"]
    assert S.song_path(root, s.entries[1]) is None
    dl = S.running_order(s, [S.PrintRow("Autumn"), S.PrintRow("Break", "20 minuti", brk=True), S.PrintRow("Blue")])
    texts = [o[3] for p in dl.pages for o in p if o[0] == "text"]
    assert "Break · 20 minuti" in texts and "2" in texts and "3" not in texts
    s.path = root / "Setlist" / "Sera.setlist"
    z = zipfile.ZipFile(io.BytesIO(S.share_zip(root, s)))
    assert "{break: 20 minuti}" in z.read("Setlist/Sera.setlist").decode()
    app = object.__new__(main.App)
    app.root, app.sl, app.tree = root, s, L.scan(root)
    app.sl_songs = {x.path: x for x in app.tree.walk()}
    from setlist_view import Live
    app.live = Live([0, 2], 0)
    assert app.strip_label() == f"1/2 · Gm · {main.tr('sl.next')}: {main.tr('sl.break')} · Blue Bossa (Cm)"


def test_the_note_for_the_evening_is_over_the_song_title(root):
    """Opened from a setlist, the song shows the entry's note over its title, blue on a highlighter stroke (SPEC §8.2d);
    the same song from the library does not."""
    import main
    from modernsheet.layout import EVENING_INK
    app = object.__new__(main.App)
    app.root, app.settings = root, __import__("modernsheet.settings", fromlist=["Settings"]).Settings.from_json(None)
    *_, built = app.lay_out(S.Entry("Jazz/Autumn.chs", note="attacca la voce"))
    ops = built[0].pages[0]
    note = next(o for o in ops if o[0] == "text" and o[3] == "attacca la voce")
    title = next(o for o in ops if o[0] == "text" and o[3] == "Autumn")
    assert note[6] == EVENING_INK and note[2] > title[2]
    assert any(o[0] == "path" for o in ops[:ops.index(note)])
    *_, plain = app.lay_out(S.Entry("Jazz/Autumn.chs"))
    assert not any(o[0] == "text" and o[3] == "attacca la voce" for o in plain[0].pages[0])


def test_after_a_break_the_running_order_goes_on_in_the_next_column():
    """Two columns: the set after a break starts at the top of the next column, if the pages stay as many."""
    song = [S.PrintRow(f"Song {i}") for i in range(30)]
    brk = S.PrintRow("Break", brk=True)
    assert [len(c) for c in S.column_split(song[:12] + [brk] + song[:14], 2)] == [13, 14]
    assert [len(c) for c in S.column_split(song[:20] + [brk] + song[:9], 2)] == [15, 15]       # no room: as before
    assert [len(c) for c in S.column_split(song[:5] + [brk] + song[:5], 1)] == [11]            # one column: as before


def test_the_full_pdf_is_the_running_order_and_then_every_song(root):
    """Share › Full PDF: the running order, then each song there is in the setlist's order, in its key (SPEC §8.2d);
    breaks and missing songs only in the running order."""
    import re
    import main
    from modernsheet.pdf import pdf_bytes_joined
    from modernsheet.settings import Settings
    app = object.__new__(main.App)
    app.root, app.settings, app.opts, app.tree = root, Settings.from_json(None), {}, L.scan(root)
    app.sl_songs = {x.path: x for x in app.tree.walk()}
    app.sl = S.Setlist("Gig", entries=[S.Entry("Jazz/Autumn.chs", key="Am"), S.Entry("", brk=True),
                                       S.Entry("Jazz/gone.chs"), S.Entry("Pop/Luna.chs", note="voce")])
    app.found_key = lambda song: ""
    sent = []

    async def send_file(data, name, ext, mime, title):
        sent.append((data, name))

    async def print_fields(title):
        return S.PRINT_FIELDS
    app.send_file, app.toast, app.print_fields = send_file, lambda text: sent.append(text), print_fields
    asyncio.run(app.share_setlist_full())
    (data, name), = sent
    assert name == f"Gig - {main.tr('sl.full_suffix')}.pdf"
    assert len(re.findall(rb"/Type /Page\b", data)) == 3                    # running order + Autumn + Luna
    one = S.running_order(S.Setlist("x"), [])
    wide = S.running_order(S.Setlist("y"), [])
    wide.page_size = (842, 595)
    two = pdf_bytes_joined([one, wide])
    assert b"/MediaBox [ 0 0 842 595 ]" in two and b"/MediaBox [ 0 0 595.2756 841.8898 ]" in two



def test_a_setlist_keeps_semitones_so_a_changed_song_key_does_not_move_it(root):
    """Old setlists keep the key reached ("Bb"): read as semitones from the song's {key} now and rewritten (SPEC §8.2d,
    0.106); then a {key} changed in the song leaves the transposition as it was."""
    s = S.Setlist("Gig", entries=[S.Entry("a.chs", key="Bb"), S.Entry("b.chs", key="-2"), S.Entry("", brk=True),
                                  S.Entry("c.chs", key="G"), S.Entry("d.chs", key="Bb")])
    own = {"a.chs": "C", "b.chs": "C", "c.chs": "G", "d.chs": ""}
    changed = S.as_semitones(s, lambda e: own[e.song])
    assert [(e.song, old) for e, old in changed] == [("a.chs", "Bb"), ("c.chs", "G")]
    assert [e.key for e in s.entries] == ["-2", "-2", "", "", "Bb"]        # d: song key unknown, left as it was
    assert S.played_key("D", "-2") == "C" and S.key_for(14) == "+2" and S.key_for(-12) == ""


def test_a_song_opened_from_a_setlist_is_in_its_key_and_its_transposition_goes_back(root):
    """Apri il brano from a setlist: the sheet as read (the key of the evening if it follows it); − and + in the editor change
    the sheet as read, never the key of the evening (SPEC §8.2d)."""
    import main
    from setlist_view import Setlists
    app = object.__new__(main.App)
    app.root = root
    app.sl = S.Setlist("Gig", path=root / "Setlist" / "Gig.setlist", entries=[S.Entry("Pop/Luna.chs", key="+3")])
    app.sl_songs = {x.path: x for x in L.scan(root).walk()}
    opened, saved = [], []
    app.open_song = lambda path, transpose=0: opened.append((path, transpose))
    app.save_setlist = lambda preview=True: saved.append((app.sl.entries[0].key, app.sl.entries[0].transpose))
    asyncio.run(Setlists.open_entry(app, 0))
    assert opened == [(root / "Pop" / "Luna.chs", 3)]
    app.path = root / "Pop" / "Luna.chs"
    app.entry_transposed(1)
    assert saved == [("+3", "+1")]                              # the sheet read 2 semitones lower: the instrument +2
    assert S.instrument("", app.sl.entries[0]) == 2
    app.entry_transposed(1)                                     # unchanged: not written again
    app.entry_transposed(3)                                     # back in the key of the evening: it follows it again
    assert saved == [("+3", "+1"), ("+3", "")]
    app.path = root / "Jazz" / "Autumn.chs"                    # another song open: the setlist is left alone
    app.entry_transposed(5)
    assert len(saved) == 2


def test_setlists_in_folders_move_and_duplicate(root):
    """Folders inside "Setlist" (SPEC §8.2d): a setlist is made, renamed and duplicated in its folder, moves to another one,
    and is found among all the setlists; a duplicate is called "Copia di …" by default."""
    from modernsheet.i18n import tr
    jazz = S.new_folder(root, "", "Jazz")
    y26 = S.new_folder(root, jazz, "2026")
    assert (jazz, y26) == ("Jazz", "Jazz/2026")
    assert S.all_folders(root) == ["", "Jazz", "Jazz/2026"] and S.folders(root, "Jazz") == ["Jazz/2026"]
    a = S.create(root, "Club", folder=y26)
    assert a.path == root / "Setlist" / "Jazz" / "2026" / "Club.setlist" and S.folder_of(root, a) == "Jazz/2026"
    top = S.create(root, "Wedding")
    assert S.folder_of(root, top) == ""
    assert [s.name for s in S.load_all(root)] == ["Club", "Wedding"]          # all of them
    assert [s.name for s in S.load_all(root, "")] == ["Wedding"]              # one folder
    assert [s.name for s in S.load_all(root, y26)] == ["Club"]
    assert S.count(root, "Jazz") == 1 and S.label(root, a) == "Jazz › 2026 › Club"
    c = S.duplicate(root, a, tr("sl.copy_of", name=a.name))
    assert c.name in ("Copia di Club", "Copy of Club") and S.folder_of(root, c) == y26
    S.rename(root, c, "Club 2")
    assert c.path.parent == a.path.parent and c.path.name == "Club 2.setlist"
    S.move(root, top, jazz)                                                    # with its name; the old file is gone
    assert top.path == root / "Setlist" / "Jazz" / "Wedding.setlist" and S.files(root, "") == []
    S.move(root, c, jazz); S.move(root, S.create(root, "Club 2"), jazz)        # a name taken there: a number after it
    assert sorted(p.name for p in S.files(root, jazz)) == ["Club 2 2.setlist", "Club 2.setlist", "Wedding.setlist"]
    assert S.rename_folder(root, jazz, "Jazz") == "Jazz"                        # the same name: nothing changes
    assert S.rename_folder(root, jazz, "Swing") == "Swing" and S.count(root, "Swing") == 4
    gigs = S.load_all(root)
    assert S.using(root, []) == [] and len(gigs) == 4                          # songs moving still rewrite them all
    gigs[0].entries = [S.Entry("Jazz/Autumn.chs")]; S.save(gigs[0])
    assert S.retarget(root, "Jazz/Autumn.chs", "Pop/Autumn.chs") == [gigs[0].name]


def test_the_setlists_screen_shows_folders_then_setlists(root):
    """The library screen in "Setlist" and in its folders: folders first, then that folder's setlists; a search looks in
    the folders further down too and says where a setlist is."""
    from types import SimpleNamespace as NS
    import main
    S.create(root, "Top")
    S.create(root, "Club", folder=S.new_folder(root, "", "Jazz"))
    app = object.__new__(main.App)
    app.root, app.tree, app.sl_songs, app.query = root, L.scan(root), {}, ""
    app.special_card = lambda icon, title, sub, *a, **k: NS(title=title, sub=sub, icon=icon, foot=(a[5:6] or [""])[0])
    app.setlist_menu = app.sl_folder_menu = lambda x: None
    app.cwd = app.setlists_home
    assert [(c.icon, c.title) for c in app.setlist_items(True)] == [("folder", "Jazz"), ("list-music", "Top")]
    import os, re
    os.utime(root / "Setlist" / "Top.setlist", (1797521978, 1797521978))      # 17/12/2026 16:39:38, as two copies tell apart
    foot = app.setlist_items(True)[1].foot
    (root / "Setlist" / "Top (conflitto iPad 2026-12-17 17-18).setlist").write_text("{setlist: Top}\n", encoding="utf-8")
    subs = {c.sub.split(" · ")[0] for c in app.setlist_items(True) if c.title == "Top"}
    assert "conflitto iPad 2026-12-17 17-18" in subs           # two with one name: the conflict copy says whose and when
    from modernsheet import setlist
    copies = {s.path.name: setlist.is_conflict(s) for s in setlist.load_all(root)}
    assert copies["Top (conflitto iPad 2026-12-17 17-18).setlist"] and not copies["Top.setlist"]
    assert setlist.is_conflict(setlist.Setlist(name="X", path=Path("X (conflict Mac 2026-01-02 03-04).setlist")))
    assert not setlist.is_conflict(setlist.Setlist(name="X", path=Path("Conflitto di idee.setlist")))
    assert foot.startswith(main.tr("sl.modified", date="").strip()) and re.search(r"2026 \d\d:39:38$", foot)
    app.cwd = app.sl_place("Jazz")
    assert app.at_setlists() and app.sl_folder == "Jazz"
    assert [c.title for c in app.setlist_items(True)] == ["Club"]
    app.cwd, app.query = app.setlists_home, "club"
    found = app.setlist_items(True)
    assert [c.title for c in found] == ["Club"] and found[0].sub.startswith("Jazz")


def test_the_key_of_the_evening_and_the_sheet_as_read_are_apart(root):
    """SPEC §8.2d (0.123): `key` is the key of the evening, the one played (the setlists' keys so far stay that); `transpose`
    is the sheet as read. The instrument makes up the difference, −5…+6."""
    s = S.parse("{setlist: Gig}\na.chs | key: +1 | transpose: 0\nb.chs | key: +2\nc.chs | transpose: −2\nd.chs | transpose: x\n")
    a, b, c, d = s.entries
    assert (a.key, a.transpose, b.transpose, c.transpose, d.transpose) == ("+1", "0", "", "-2", "")
    assert S.to_text(s).splitlines()[1:] == ["a.chs | key: +1 | transpose: 0", "b.chs | key: +2", "c.chs | transpose: -2", "d.chs"]
    assert [S.sheet_semis("E", e) for e in s.entries] == [0, 2, -2, 0]
    assert [S.instrument("E", e) for e in s.entries] == [1, 0, 2, 0]            # F read in E: +1
    assert S.norm(6) == 6 and S.norm(-6) == 6 and S.norm(7) == -5 and S.norm(-7) == 5
    assert S.step_sheet("E", a, -1) == "-1" and S.step_sheet("E", a, 1) == ""   # back in the key of the evening: ""
    assert S.step_sheet("E", b, -2) == "0" and S.transpose_for("E", b, 14) == ""  # an octave away is the same
    old = S.parse("{setlist: Old}\nx.chs | key: +3\n").entries[0]              # a setlist of before: its key is the target,
    assert (S.sheet_semis("C", old), S.instrument("C", old)) == (3, 0)          # and the sheet is read in it, as before


def test_the_key_moves_the_sheet_unless_it_is_unlocked(root):
    """Locked (as every row starts): − / + in the row move the key of the evening and the sheet with it, the instrument
    stays. Sblocca trasposizione: the row's − / + go idle (invisible, in place) and a bar over the preview moves the sheet
    alone, the key of the evening staying; the menu says which one it is."""
    import flet as ft
    import main
    from setlist_view import Setlists
    app = object.__new__(main.App)
    app.root, app.sl_at, app.sl_free = root, -1, set()
    app.sl = S.Setlist("Gig", entries=[S.Entry("Jazz/Blue Bossa.chs", key="", transpose="-1")])
    app.sl_songs = {x.path: x for x in L.scan(root).walk()}
    app.save_setlist = lambda preview=True: None
    app.draw_setlist = lambda preview=True: app.draw_sheet_bar()
    app.watch_menu = lambda m: m
    app.found_key = lambda song: ""
    app.sl_sheet_bar = ft.Container(visible=False)
    shown = []
    app.page = type("P", (), {"show_dialog": lambda self, d: shown.append(d)})()
    app.notice = lambda *a, **k: main.App.notice(app, *a, **k)
    e = app.sl.entries[0]
    assert S.instrument("Cm", e) == 1                         # read in Bm, played in Cm
    song_file = root / "Jazz" / "Blue Bossa.chs"
    before = song_file.read_bytes()

    def row():
        r = app.setlist_row(0, e)
        idle = [c.opacity == 0 for c in r.content.controls if isinstance(c, ft.Container) and c.disabled is not None]
        return len(r.content.controls), [x.content.value for x in r.content.controls[-1].items], r
    n, menu, r = row()
    assert main.tr("sl.unlock") in menu and not app.sl_sheet_bar.visible
    Setlists.step_entry(app, 0, 2)                            # the key up, the sheet with it: instrument still +1
    assert (e.key, e.transpose, S.instrument("Cm", e)) == ("+2", "+1", 1)
    bar = shown[-1]                                            # every change says so, with Undo: a stray click shows
    assert bar.content.controls[0].value == main.tr("sl.changed_key", song="Blue Bossa", new="Dm", old="Cm")
    assert bar.persist is False and bar.content.controls[1].content == main.tr("ok")      # goes by itself; Ok closes
    assert bar.action.label == main.tr("sl.undo")
    bar.action.on_click(None)
    assert (e.key, e.transpose) == ("", "-1")
    Setlists.step_entry(app, 0, 2)                            # at once again: one click delivered twice, no second step
    assert (e.key, e.transpose) == ("", "-1")
    app.sl_last_step = (None, 0.0)
    Setlists.step_entry(app, 0, 2)
    asyncio.run(Setlists.toggle_free(app, 0))
    n2, menu, r = row()
    assert n2 == n and main.tr("sl.lock") in menu                   # the same row, its − / + idle
    assert [c.opacity for c in r.content.controls if isinstance(c, ft.Container) and c.disabled] == [0, 0]
    assert app.sl_at == 0 and app.sl_sheet_bar.visible            # selected, and the bar over its preview
    Setlists.step_sheet(app, 0, 1)                            # the sheet up to the key of the evening: it follows it again
    assert (e.key, e.transpose, S.instrument("Cm", e)) == ("+2", "", 0)
    Setlists.step_sheet(app, 0, -4)                           # read in B♭m, played in Dm: the instrument +4
    assert (e.key, e.transpose, S.instrument("Cm", e)) == ("+2", "-2", 4)
    asyncio.run(Setlists.toggle_free(app, 0))
    assert not app.sl_free and not app.sl_sheet_bar.visible
    assert song_file.read_bytes() == before                   # both are the setlist's: the .chs never changes


def test_the_running_order_prints_what_is_chosen():
    """Share › PDF: a window chooses what is printed (setlist.PRINT_FIELDS), remembered in the settings."""
    from modernsheet.settings import Settings
    rows = [S.PrintRow("Alba", "Rossi", "F", semis=1, own="E", sheet="E", inst=1, tempo="96", time="3/4", note="piano")]

    def words(fields):
        dl = S.running_order(S.Setlist("Gig"), rows, fields=fields, sheet_in="spartito in {tone}", inst_word="strumento {n}")
        return " ".join(op[3] for op in dl.pages[0] if op[0] == "text")
    every = words(S.PRINT_FIELDS)
    for part in ("Alba", "Rossi", "piano", "96 BPM", "3/4", "F", "+1 · from E", "spartito in E", "+1"):
        assert part in every, part
    bare = words(())
    assert "Alba" in bare and not any(x in bare for x in ("Rossi", "BPM", "from E", "spartito"))
    assert "strumento +1" in words(("instrument",))          # without the key, the instrument said in words
    assert Settings.from_json('{"setlist_print": ["note", "nonsense", "artist"]}').setlist_print == ["artist", "note"]
    assert Settings.from_json(None).setlist_print == list(S.PRINT_DEFAULT)


def test_the_running_orders_small_lines_never_overlap():
    """Under the title the artist and a note, on the right "−2 · from C · sheet in C": the two small lines of a row
    stay apart, however long (they overlapped in a real gig's PDF)."""
    s = S.Setlist("Gig")
    row = S.PrintRow(title="(You Make Me Feel Like) A Natural Woman", artist="Aretha Franklin", key="B♭", semis=-2,
                     own="C", sheet="C", inst=-2, note="Suonare in Bb con (-2 di transpose)")
    dl = S.running_order(s, [row] * 30, fields=S.PRINT_FIELDS)
    from modernsheet.fonts import registry
    reg = registry("clean", "legible")
    reg.load(["Sym"])
    lines = {}                                                 # small text by line: [start, end] of each run
    for o in dl.pages[0]:
        if o[0] == "text" and o[5] < 12:
            lines.setdefault(round(o[2], 1), []).append((o[1], o[1] + reg.stringWidth(o[3], o[4], o[5])))
    for runs in lines.values():
        runs.sort()
        groups = [list(runs[0])]                               # runs that touch make one piece of text
        for a, b in runs[1:]:
            if a <= groups[-1][1] + 0.5:
                if a < groups[-1][1] - 0.5:
                    raise AssertionError(f"overlap at {a:.1f} < {groups[-1][1]:.1f}")
                groups[-1][1] = max(groups[-1][1], b)
            else:
                groups.append([a, b])
