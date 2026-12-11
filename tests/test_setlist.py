"""Setlists (src/modernsheet/setlist.py) and what moves under them: songs and folders renamed, moved, deleted."""
import unicodedata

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
    for want in ("Ab", "A", "Bb"):
        key = S.step("G", key, 1)
        assert key == want
    assert S.step("G", "Ab", -1) == "" and S.step("", "", -1) == "-1" and S.step("", "-1", 1) == ""
    key = ""
    for _ in range(12):
        key = S.step("Em", key, 1)
    assert key == ""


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
    assert app.strip_label().startswith("1/2") and app.strip_label() == f"1/2 · {main.tr('sl.next')}: Blue Bossa (Am, \u22123)"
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
    assert len(shown) == 2 and app.strip_label().startswith("2/2 · \u22123 · ")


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


def test_the_key_column_shows_the_key_played_and_the_offset_beside_it():
    import main
    app = main.App.__new__(main.App)
    app.found_key = lambda song: "F"                     # (the key found from the chords, for a song without {key})
    def row(song_key, key):
        song, e = L.SongFile(None, "x", key=song_key), S.Entry("x", key)
        col = main.App.key_column(app, song, e).content.controls
        return [c.value for c in col], main.App.offset_label(song, e).content.value
    assert row("G", "A") == (["A", "da G"], "+2")
    assert row("G", "") == (["G"], "0")
    assert row("", "+2") == (["≈G", "da F"], "+2")    # found from the chords, moved by the setlist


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
