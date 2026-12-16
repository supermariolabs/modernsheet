"""Regression tests — Song library: folders, index, tags, search, sorting. Run with `pytest` from the project
folder."""
from pathlib import Path

import pytest

from modernsheet import parse
from modernsheet.settings import Settings

from helpers import V1_SONG, nokey


# ---- song library (app browser and editor)
def test_library_scan_and_search(tmp_path):
    from modernsheet import library
    (tmp_path / "Jazz" / "Blues").mkdir(parents=True)
    (tmp_path / ".hidden").mkdir()
    (tmp_path / "Empty").mkdir()
    (tmp_path / "Jazz" / "Blues" / "lunedi.chs").write_text("# c\n{title: Blues del lunedì}\n", encoding="utf-8")
    (tmp_path / "Jazz" / "notes.txt").write_text("not a song", encoding="utf-8")
    (tmp_path / "b_song.chs").write_text("{key: C}\n", encoding="utf-8")
    (tmp_path / "A song.CHS").write_text("{title: Alba}\n", encoding="utf-8")
    (tmp_path / ".hidden" / "x.chs").write_text("{title: X}\n", encoding="utf-8")

    tree = library.scan(tmp_path)
    assert [f.name for f in tree.folders] == ["Empty", "Jazz"]        # hidden folders skipped, empty ones kept
    assert tree.find(tmp_path / "Empty").count() == 0
    assert [s.title for s in tree.songs] == ["Alba", "b song"]        # sorted by name, title or file name
    assert tree.count() == 3
    blues = tree.find(tmp_path / "Jazz" / "Blues")
    assert blues and [s.path.name for s in blues.songs] == ["lunedi.chs"]
    assert tree.find(tmp_path / "Nope") is None

    assert [s.title for s in library.search(tree, "LUNEDI")] == ["Blues del lunedì"]   # case and accents
    assert [s.title for s in library.search(tree, "jazz blues")] == ["Blues del lunedì"]  # folder names too
    assert library.search(tree, "  ") == []


def test_library_new_song(tmp_path):
    from modernsheet import library
    assert library.safe_filename(' Il mio/brano: "uno" ') == "Il mio brano uno"
    assert library.safe_filename("..") == "Nuovo brano"
    p1 = library.new_song_path(tmp_path, "Brano")
    p1.write_text(library.new_song_text("Brano"), encoding="utf-8")
    assert p1.name == "Brano.chs"
    assert library.new_song_path(tmp_path, "Brano").name == "Brano 2.chs"
    song = parse(p1.read_text(encoding="utf-8"))                         # the template reads without warnings
    assert song.meta["title"] == "Brano" and song.bars and song.warnings == []


def test_library_warning_lines():
    from modernsheet import library
    text = "a\nbb\nccc"
    assert [library.line_offset(text, n) for n in (1, 2, 3, 9)] == [0, 2, 5, 8]   # clamped to the end
    song = parse("{start_of_verse: S}\n| [Xyz] |\n{end_of_verse}\n")
    assert [library.warning_line(w) for w in nokey(song)] == [2]
    assert library.warning_line("no line") is None


# ---- tags, song index, card view helpers
def test_tags_directive():
    song = parse("{format: v1}\n{tags: Jazz,  Bossa   Nova , }\n{tags: jazz, ballad}\n" + V1_SONG)
    assert song.tags == ["jazz", "bossa nova", "ballad"] and nokey(song) == []


def test_read_info_header(tmp_path):
    from modernsheet import library
    p = tmp_path / "x_y.chs"
    p.write_text("{format: v1}\n{composer: C}\n{key: Bb}\n{time: 3/4}\n{tempo: 96}\n{tags: a, B}\n"
                 "{start_of_verse}\n| [C] |\n{key: G}\n{tags: c}\n{end_of_verse}\n", encoding="utf-8")
    info = library.read_info(p)
    assert (info.title, info.artist, info.key, info.time, info.tempo) == ("x y", "C", "Bb", "3/4", "96")
    assert info.tags == ["a", "b", "c"] and info.format == 1


def test_library_index_reads_only_changed_files(tmp_path):
    from modernsheet import library
    root, data = tmp_path / "songs", tmp_path / "data"
    (root / "sub").mkdir(parents=True)
    (root / "a.chs").write_text("{title: A}\n{tags: x}\n", encoding="utf-8")
    (root / "sub" / "b.chs").write_text("{title: B}\n", encoding="utf-8")
    file = library.index_path(data, root)
    assert file.parent == data / "index" and file == library.index_path(data, root / "sub" / "..")

    idx = library.Index(file)
    tree = library.scan(root, idx)
    assert (idx.hits, idx.misses) == (0, 2) and file.exists()
    idx = library.Index(file)
    library.scan(root, idx)
    assert (idx.hits, idx.misses) == (0 + 2, 0)                     # nothing re-read

    import os
    (root / "a.chs").write_text("{title: A2}\n{tags: y, z}\n", encoding="utf-8")
    os.utime(root / "a.chs", ns=(1, 1))                              # changed mtime (and size)
    (root / "sub" / "b.chs").unlink()
    (root / "c.chs").write_text("{title: C}\n", encoding="utf-8")
    idx = library.Index(file)
    tree = library.scan(root, idx)
    assert (idx.hits, idx.misses) == (0, 2)
    assert {s.title: s.tags for s in tree.walk()} == {"A2": ["y", "z"], "C": []}
    assert set(library.Index(file).entries) == {"a.chs", "c.chs"}   # deleted files leave the index

    file.write_text("not json", encoding="utf-8")                    # a broken index is rebuilt
    idx = library.Index(file)
    assert [s.title for s in library.scan(root, idx).walk()] == ["A2", "C"] and idx.misses == 2


def test_library_search_artist_and_tags(tmp_path):
    from modernsheet import library
    (tmp_path / "one.chs").write_text("{title: Uno}\n{artist: Miles}\n{tags: jazz, ballad}\n", encoding="utf-8")
    (tmp_path / "two.chs").write_text("{title: Due}\n{tags: jazzy}\n", encoding="utf-8")
    tree = library.scan(tmp_path)
    names = lambda q: sorted(s.title for s in library.search(tree, q))   # noqa: E731
    assert names("miles") == ["Uno"]
    assert names("jazz") == ["Due", "Uno"]                           # plain words: substring
    assert names("#jazz") == ["Uno"]                                 # #tag: exact tag
    assert names("#jazz due") == [] and names("#BALLAD") == ["Uno"]


def test_sort_songs():
    from modernsheet.library import SongFile, sort_songs
    P = Path("x.chs")
    songs = [SongFile(P, "b", artist="Zed", key="G", tempo="120", mtime=3),
             SongFile(P, "a", key="Bbm", tempo="80", mtime=1),
             SongFile(P, "c", artist="Amy", key="Bb", mtime=2),
             SongFile(P, "D", key="C#")]
    title = lambda by, d=False: [s.title for s in sort_songs(songs, by, d)]   # noqa: E731
    assert title("title") == ["a", "b", "c", "D"] and title("title", True) == ["D", "c", "b", "a"]
    assert title("artist") == ["c", "b", "a", "D"]                  # no artist: last
    assert title("artist", True) == ["b", "c", "a", "D"]            # …also when descending
    assert title("key") == ["D", "b", "c", "a"]                     # C#, G, Bb, Bbm
    assert title("tempo") == ["a", "b", "c", "D"]
    assert title("modified", True) == ["b", "c", "a", "D"]
    assert title("bogus") == title("title")


def test_settings_library_view_and_sort():
    s = Settings.from_json('{"library_view": "list", "sort_by": "tempo", "sort_desc": true}')
    assert (s.library_view, s.sort_by, s.sort_desc) == ("list", "tempo", True)
    assert "sort_by" not in s.layout_options()
    assert Settings.from_json('{"library_view": "grid", "sort_desc": "yes"}') == Settings()


def test_library_groups_songs_by_letter():
    from modernsheet import library as L
    assert [L.index_letter(t) for t in ("(Out here) on my own", "È la luna", "50 special", "àbc", "123", "")] == \
        ["O", "E", "S", "A", "#", "#"]
    mk = lambda t, a="": L.SongFile(Path(t + ".chs"), t, artist=a)
    songs = L.sort_songs([mk("beta", "Zed"), mk("(Out here)"), mk("Alpha", "abba"), mk("123"), mk("avanti", "Zed")])
    groups = L.group_by_letter(songs)
    assert [(k, [s.title for s in g]) for k, g in groups] == \
        [("A", ["Alpha", "avanti"]), ("B", ["beta"]), ("O", ["(Out here)"]), ("#", ["123"])]
    assert [k for k, _ in L.group_by_letter(songs, descending=True)] == ["O", "B", "A", "#"]   # "#" always last
    by_artist = L.group_by_letter(L.sort_songs(songs, "artist"), "artist")
    assert [(k, len(g)) for k, g in by_artist] == [("A", 1), ("Z", 2), ("#", 2)]
    assert L.GROUPED_SORTS == {"title": "title", "artist": "artist"}


def test_library_search_patterns_and_or():
    from modernsheet import library as L
    root = Path("/lib")
    mk = lambda t, a="", tags=(), sub="": L.SongFile(root / sub / f"{t}.chs", t, artist=a, tags=list(tags))
    songs = [mk("Amazing Grace", "Traditional", ["gospel"]), mk("Àncora tu", "Battisti", ["pop"]),
             mk("(Out here) on my own", "N. Costa", ["pop"]), mk("Blues del lunedì", "Modern", ["blues", "jazz"]),
             mk("Hey Jude", "Beatles", ["pop"], sub="Beatles"), mk("Bossa", "Jobim", ["jazz"])]
    tree = L.Folder(root, songs=songs)
    q = lambda query: sorted(s.title for s in L.search(tree, query))
    assert q("a*") == ["Amazing Grace", "Àncora tu"]                       # title starts with, accents ignored
    assert q("o*") == ["(Out here) on my own"]                             # leading brackets ignored
    assert q("*own") == ["(Out here) on my own"] and q("*JUDE") == ["Hey Jude"]   # title ends with
    assert q("*tu") == ["Àncora tu"] and q("*grace") == ["Amazing Grace"]
    assert q("*ra*") == ["Amazing Grace", "Àncora tu"]                     # contains (title, artist…)
    assert q("*hey jude*") == ["Hey Jude"] and q("*BEATLES*") == ["Hey Jude"]
    assert q("b* & #jazz") == ["Blues del lunedì", "Bossa"]
    assert q("a* | b*") == ["Amazing Grace", "Blues del lunedì", "Bossa", "Àncora tu"]
    assert q("a* & #pop | #blues") == ["Blues del lunedì", "Àncora tu"]   # & binds tighter than |
    assert q("blues lunedi") == ["Blues del lunedì"] and q("#jazz") == ["Blues del lunedì", "Bossa"]
    assert q("") == [] and q(" | & ") == []


def test_new_installation_library_and_merge(tmp_path):
    import main
    from modernsheet import library as L
    root = main.default_library(str(tmp_path / "data"))
    assert root.name == "Modern Sheet" and list(root.iterdir()) == []        # empty: the examples are the app's own
    (root / "examples").mkdir()                                              # a library made by a version up to 0.63
    (root / "examples" / "025_tutto_insieme.chs").write_text("old copy", encoding="utf-8")
    (root / "mine.chs").write_text("x", encoding="utf-8")
    assert main.default_library(str(tmp_path / "data")) == root and (root / "mine.chs").exists()  # made once
    # joining a synced library that already has examples/ (and other songs): only what it lacks is copied
    synced = tmp_path / "synced"
    (synced / "examples").mkdir(parents=True)
    (synced / "examples" / "025_tutto_insieme.chs").write_text("remote version", encoding="utf-8")
    (synced / "import").mkdir()
    added = L.merge_into(root, synced, lambda rel: rel.endswith(".chs"))
    assert "examples/025_tutto_insieme.chs" not in added and (synced / "examples" / "025_tutto_insieme.chs").read_text() == "remote version"
    assert "mine.chs" in added and not [p for p in synced.glob("*.chs") if p.name != "mine.chs"]   # no strays
    assert L.merge_into(root, synced, lambda rel: rel.endswith(".chs")) == []                      # idempotent


def test_rename_folder(tmp_path):
    from modernsheet import library as L
    root = tmp_path / "lib"
    (root / "Jazz" / "Ballads").mkdir(parents=True)
    (root / "Pop").mkdir()
    (root / "Jazz" / "riff.musicxml").write_text("<x/>", encoding="utf-8")
    (root / "Jazz" / "Ballads" / "b.chs").write_text("{musicxml: ../riff.musicxml}\n", encoding="utf-8")
    (root / "Pop" / "p.chs").write_text("{title: P}\n{musicxml: ../Jazz/riff.musicxml | 1-2}\n", encoding="utf-8")
    (root / "top.chs").write_text("{musicxml: Jazz/riff.musicxml}\n", encoding="utf-8")
    assert sorted(s.name for s, _ in L.outside_refs(root, root / "Jazz")) == ["p.chs", "top.chs"]
    with pytest.raises(ValueError):
        L.rename_folder(root, "X", root)                                 # never the main folder
    with pytest.raises(ValueError):
        L.rename_folder(root / "Jazz", "Pop", root)                      # name in use
    with pytest.raises(ValueError):
        L.rename_folder(root / "Jazz", "  . ", root)                     # blank
    r = L.rename_folder(root / "Jazz", "Jazz: standard/2", root)        # cleaned name
    assert r.path == root / "Jazz standard 2" and not (root / "Jazz").exists()
    assert sorted(p.name for p in r.updated) == ["p.chs", "top.chs"]
    assert (root / "Pop" / "p.chs").read_text() == "{title: P}\n{musicxml: ../Jazz standard 2/riff.musicxml | 1-2}\n"
    assert (root / "top.chs").read_text() == "{musicxml: Jazz standard 2/riff.musicxml}\n"
    assert (r.path / "Ballads" / "b.chs").read_text() == "{musicxml: ../riff.musicxml}\n"   # inside: unchanged
    assert (root / "Pop" / "../Jazz standard 2/riff.musicxml").is_file()          # the new reference resolves
    r2 = L.rename_folder(r.path, "jazz STANDARD 2", root)               # case only
    assert r2.path.name == "jazz STANDARD 2" and [p.name for p in root.iterdir() if p.is_dir() and "azz" in p.name.lower()] == ["jazz STANDARD 2"]


def test_import_song_into_the_library(tmp_path):
    from modernsheet import library as L
    src = tmp_path / "outside" / "songs"
    (src.parent / "shared").mkdir(parents=True)
    src.mkdir()
    (src / "intro.musicxml").write_text("<a/>", encoding="utf-8")
    (src.parent / "shared" / "riff.musicxml").write_text("<b/>", encoding="utf-8")
    text = "{title: S}\n{musicxml: intro.musicxml}\n{musicxml: ../shared/riff.musicxml | 1-2}\n{musicxml: gone.musicxml}\n"
    lib = tmp_path / "lib" / "Jazz"
    lib.mkdir(parents=True)
    (lib / "intro.musicxml").write_text("<a/>", encoding="utf-8")         # same name and content: reused
    (lib / "riff.musicxml").write_text("<other/>", encoding="utf-8")      # same name, other content
    (lib / "Song.chs").write_text("x", encoding="utf-8")
    r = L.import_song(lib, "Song.chs", text, src)
    assert r.path == lib / "Song 2.chs" and (lib / "Song.chs").read_text() == "x"          # never overwrites
    assert r.copied == ["riff 2.musicxml"] and r.missing == ["gone.musicxml"]
    assert (lib / "riff 2.musicxml").read_text() == "<b/>" and (lib / "riff.musicxml").read_text() == "<other/>"
    assert r.path.read_text() == ("{title: S}\n{musicxml: intro.musicxml}\n{musicxml: riff 2.musicxml | 1-2}\n"
                                  "{musicxml: gone.musicxml}\n")
    phone = L.import_song(lib, "Phone", "{musicxml: a.musicxml}\n")                      # no folder: kept, missing
    assert phone.path.name == "Phone.chs" and phone.missing == ["a.musicxml"] and not phone.copied


def test_song_card_key_and_time_only_from_the_header(tmp_path):
    from modernsheet import library
    (tmp_path / "a.chs").write_text("{title: A}\n{start_of_verse}\n| [C] | {key: Db} [Db] |\n{key: E}\n{time: 3/4}\n"
                                    "| [E] |\n{end_of_verse}\n", encoding="utf-8")
    (tmp_path / "b.chs").write_text("{title: B}\n{key: G}\n{time: 3/4}\n{start_of_verse}\n| [G] |\n{key: A}\n"
                                    "{end_of_verse}\n", encoding="utf-8")
    a, b = library.read_info(tmp_path / "a.chs"), library.read_info(tmp_path / "b.chs")
    assert (a.key, a.time) == ("", "")              # only changes, after the music: no key on the card
    assert (b.key, b.time) == ("G", "3/4")


def test_store_mode_keeps_the_library_inside_the_app(tmp_path, monkeypatch):
    """Store mode (iPad/iPhone, Android, Mac App Store sandbox, SPEC §8.6): a folder chosen in the settings
    and folder sync are ignored, the library is the app's own (on iOS in Documents, moved there once)."""
    import main
    from modernsheet import library as L
    from modernsheet.settings import Settings
    assert L.store_mode("ios") and L.store_mode("android") and not L.store_mode("macos", {})
    assert L.store_mode("macos", {"APP_SANDBOX_CONTAINER_ID": "app.modernsheet"})
    assert not L.store_mode("windows", {"APP_SANDBOX_CONTAINER_ID": "x"}) and not L.store_mode("linux", {})
    data, docs = tmp_path / "data", tmp_path / "Documents"
    old = main.default_library(str(data))
    (old / "mine.chs").write_text("x", encoding="utf-8")
    assert L.move_library(old, docs / "Modern Sheet") and (docs / "Modern Sheet" / "mine.chs").exists()
    assert not old.exists() and not L.move_library(old, docs / "Modern Sheet")         # once only
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(data))
    monkeypatch.delenv("MODERNSHEET_LIBRARY", raising=False)
    monkeypatch.delenv("CHORDSHEET_LIBRARY", raising=False)
    elsewhere = tmp_path / "chosen"
    elsewhere.mkdir()
    app = object.__new__(main.App)
    app.settings = Settings(library_root=str(elsewhere), sync_mode="folder", sync_folder=str(tmp_path / "remote"))
    app.home, app.store = str(docs), True
    assert app.sync_state() is None                                    # no folder sync in store mode
    assert app.library_root() == docs / "Modern Sheet"                 # not the folder chosen earlier
    app.store = False                                                  # desktop: as before
    assert app.sync_state() is not None and app.library_root().name == "library"   # the synced local copy
    app.settings.sync_mode = "none"
    assert app.library_root() == elsewhere


def test_song_and_library_zip_roundtrip(tmp_path):
    """A song goes out as a .zip with its MusicXML (references made local), the library as a .zip with
    its folders; importing never overwrites, and unsafe or foreign entries are left out (SPEC §8.6)."""
    import io
    import zipfile
    from modernsheet import library as L
    lib, shared = tmp_path / "lib", tmp_path / "lib" / "shared"
    (lib / "Jazz").mkdir(parents=True)
    shared.mkdir()
    (shared / "x.musicxml").write_text("<x/>", encoding="utf-8")
    src = "{title: A}\n{start_of_verse: V}\n  {musicxml: ../shared/x.musicxml | 1-2}\n{end_of_verse}\n"
    (lib / "Jazz" / "A.chs").write_text(src, encoding="utf-8")
    (lib / "Jazz" / "B.chs").write_text("{title: B}\n", encoding="utf-8")
    (lib / ".trash").mkdir()
    (lib / ".trash" / "old.chs").write_text("x", encoding="utf-8")
    (lib / "notes.txt").write_text("x", encoding="utf-8")
    z = zipfile.ZipFile(io.BytesIO(L.song_zip(src, "A.chs", lib / "Jazz")))
    assert sorted(z.namelist()) == ["A.chs", "x.musicxml"]
    assert "  {musicxml: x.musicxml | 1-2}" in z.read("A.chs").decode()
    dest = tmp_path / "phone"
    dest.mkdir()
    (dest / "A.chs").write_text("mine", encoding="utf-8")
    r = L.import_zip(dest, L.song_zip(src, "A", lib / "Jazz"), "A.zip")
    assert r.songs == [dest / "A 2.chs"] and r.copied == ["x.musicxml"] and r.missing == [] and r.folder is None
    assert (dest / "A.chs").read_text() == "mine"
    assert L.library_files(lib) == ["Jazz/A.chs", "Jazz/B.chs", "shared/x.musicxml"]
    r = L.import_zip(dest, L.library_zip(lib), "Modern Sheet.zip")
    assert r.folder == dest / "Modern Sheet" and sorted(p.relative_to(r.folder).as_posix() for p in r.songs) == [
        "Jazz/A.chs", "Jazz/B.chs"]
    assert (r.folder / "shared" / "x.musicxml").exists()                       # references still work
    assert L.import_zip(dest, L.library_zip(lib), "Modern Sheet.zip").folder == dest / "Modern Sheet 2"
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as w:
        for name in ("../evil.chs", "/abs.chs", "C:/win.chs", "__MACOSX/._a.chs", "Song/.hidden.chs", "Song/run.sh"):
            w.writestr(name, "x")
        w.writestr("Song/a.chs", "{title: a}")
        w.writestr("Song/b.chs", "{title: b}")
    r = L.import_zip(dest, buf.getvalue(), "evil.zip")
    assert r.skipped == 6 and sorted(p.name for p in r.songs) == ["a.chs", "b.chs"]
    assert not (tmp_path / "evil.chs").exists() and all(p.is_relative_to(dest) for p in tmp_path.rglob("*.chs")
                                                         if "lib" not in p.parts)
    with pytest.raises(L.BadZip):
        L.import_zip(dest, b"not a zip")
    empty = io.BytesIO()
    with zipfile.ZipFile(empty, "w") as w:
        w.writestr("readme.txt", "x")
    with pytest.raises(L.BadZip):
        L.import_zip(dest, empty.getvalue())


def test_drive_copy_is_visible_on_ios(tmp_path, monkeypatch):
    """With Google Drive on iPad/iPhone the local copy of the library lives in the app's Documents (shown
    by the Files app), one folder per Drive folder and account; an older copy in the app data moves there."""
    import main
    from modernsheet.settings import Settings
    data, docs = tmp_path / "data", tmp_path / "Documents"
    monkeypatch.setenv("FLET_APP_STORAGE_DATA", str(data))
    monkeypatch.delenv("MODERNSHEET_LIBRARY", raising=False)
    monkeypatch.delenv("CHORDSHEET_LIBRARY", raising=False)
    app = object.__new__(main.App)
    app.settings = Settings(sync_mode="gdrive", sync_account="me@example.com")
    app.home, app.store = None, True                                     # Android: in the app data
    hidden = app.library_root()
    assert hidden == app.sync_state() / "library"
    (hidden / "old.chs").write_text("x", encoding="utf-8")
    app.home = str(docs)                                                 # iPad/iPhone
    visible = app.library_root()
    assert visible == docs / "Modern Sheet (Google Drive · me@example.com)" and (visible / "old.chs").exists()
    assert not hidden.exists() and app.local_copy(app.sync_state()) == visible
    app.root = visible
    assert app.home_label() == "Google Drive"
    app.settings.sync_account = "other@example.com"                      # another account: its own copy
    assert app.library_root() == docs / "Modern Sheet (Google Drive · other@example.com)"


def test_built_in_examples_are_read_only(tmp_path):
    """The "Examples" folder is the app's own files: new songs and imports go to the library, names and folders are found;
    a copy of an example takes its MusicXML files along and leaves the original as it is."""
    import main
    from modernsheet import library as L
    app = object.__new__(main.App)
    app._examples, app.root, app.cwd, app.query, app.tree = None, tmp_path, main.EXAMPLES, "", L.scan(tmp_path)
    demo = main.EXAMPLES / "025_tutto_insieme.chs"
    assert app.is_example(demo) and not app.is_example(tmp_path / "025_tutto_insieme.chs") and not app.is_example(None)
    assert app.find_folder(main.EXAMPLES).count() == len(list(main.EXAMPLES.glob("*.chs")))
    assert app.target_folder() == tmp_path                                   # never into the examples
    sub = tmp_path / "Jazz"
    sub.mkdir()
    app.cwd = sub
    assert app.target_folder() == sub
    before = demo.read_bytes()
    result = L.import_song(tmp_path, "025_tutto_insieme", demo.read_text(encoding="utf-8"), main.EXAMPLES)
    assert result.path == tmp_path / "025_tutto_insieme.chs" and result.copied == ["demo_intro.musicxml"] and not result.missing
    assert demo.read_bytes() == before
    app.root = main.EXAMPLES                                                 # development: the examples as the library
    assert not app.is_example(demo)


def test_long_lists_are_filled_near_the_screen():
    """A long list has all its rows at once, empty but of their height; only those near the screen get a content."""
    from types import SimpleNamespace as NS
    import main
    app = object.__new__(main.App)
    app._lazy, app._unfilled, app.lib_scroll, app.page = True, {}, 0.0, NS(height=800)
    rows = app.lazy_rows(list(range(1000)), 4, 236, lambda part: main.ft.Text(str(part)))
    assert len(rows) == 250 and all(r.height == 236 and r.content is None for r in rows)
    app.lib_results = NS(content=NS(controls=rows, spacing=10))

    def filled():
        return [i for i, r in enumerate(rows) if r.content is not None]
    app.fill_visible(update=False)
    assert filled() == list(range(filled()[-1] + 1)) and 4 <= filled()[-1] <= 7          # two screens
    app.lib_scroll = 100 * 246.0
    app.fill_visible(update=False)
    assert set(range(97, 106)) <= set(filled()) and len(filled()) < 25 and rows[50].content is None
    assert rows[100].content.value == "[400, 401, 402, 403]"
    app._lazy = False
    assert all(r.content is not None for r in app.lazy_rows([1, 2, 3], 2, 236, lambda part: main.ft.Text(str(part))))


def test_running_commit_only_in_development(tmp_path):
    """The commit next to the version: only when the app runs from its git repository."""
    import subprocess
    import main
    assert main.running_commit(tmp_path) == ""                               # a published app
    (tmp_path / "pyproject.toml").write_text("")
    (tmp_path / "src").mkdir()

    def git(*a):
        subprocess.run(["git", "-C", str(tmp_path), "-c", "user.name=t", "-c", "user.email=t@example.com",
                        "-c", "commit.gpgsign=false", *a], check=True, capture_output=True)
    git("init")
    git("add", "-A")
    git("commit", "-m", "x")
    commit = main.running_commit(tmp_path)
    assert len(commit) >= 4 and not commit.endswith("+")
    (tmp_path / "src" / "a.py").write_text("x")
    assert main.running_commit(tmp_path) == commit + "+"


def test_songs_appear_while_a_sync_runs(tmp_path, monkeypatch):
    """Every SYNC_SHOW seconds the library is read again and drawn, only if something arrived (a song, a folder, a setlist)."""
    import asyncio
    import main
    monkeypatch.setattr(main, "SYNC_SHOW", 0.02)
    monkeypatch.delenv("FLET_APP_STORAGE_DATA", raising=False)
    app = object.__new__(main.App)
    app.root, app.cwd, app.screen, app._closing, drawn = tmp_path, tmp_path, "library", False, []
    app.draw_library = lambda: drawn.append(app.tree.count())
    app.show_tree(app.read_tree(tmp_path))

    async def scene():
        done = asyncio.Event()
        task = asyncio.ensure_future(app.show_arrivals(tmp_path, done))
        await asyncio.sleep(0.15)
        assert drawn == [0]                                                    # nothing new, nothing drawn
        (tmp_path / "a.chs").write_text("{title: A}")
        await asyncio.sleep(0.15)
        assert drawn == [0, 1]
        (tmp_path / "Setlist").mkdir()
        (tmp_path / "Setlist" / "x.setlist").write_text("{setlist: X}")
        await asyncio.sleep(0.15)
        shown = len(drawn)
        assert shown > 2
        await asyncio.sleep(0.1)
        assert len(drawn) == shown
        done.set()
        await asyncio.wait_for(task, 1)
    asyncio.run(scene())


def test_nothing_is_drawn_under_an_open_menu(tmp_path, monkeypatch):
    import asyncio
    import flet as ft
    import file_ops
    import main
    monkeypatch.delenv("FLET_APP_STORAGE_DATA", raising=False)
    app = object.__new__(main.App)
    app.root, app.cwd, drawn = tmp_path, tmp_path, []
    app.draw_library = lambda: drawn.append(app.tree.count())
    app.show_tree(app.read_tree(tmp_path))
    menu = app.watch_menu(ft.PopupMenuButton())

    async def arrives(name, close):
        (tmp_path / name).write_text("{title: A}")
        menu.on_open(None)
        before = len(drawn)
        task = asyncio.ensure_future(app.rescan_in_background(only_changes=True))
        await asyncio.sleep(0.4)
        assert len(drawn) == before                             # the menu is open
        close()
        await asyncio.wait_for(task, 2)
        assert len(drawn) == before + 1

    async def scene():
        await arrives("a.chs", lambda: menu.on_select(None))
        await arrives("b.chs", lambda: menu.on_cancel(None))
        monkeypatch.setattr(file_ops, "MENU_MAX", 0.5)
        await arrives("c.chs", lambda: None)                    # a closing never told does not stop the library for good
    asyncio.run(scene())


def test_sync_badge_says_how_far_it_is():
    from types import SimpleNamespace as NS
    import main
    app = object.__new__(main.App)
    app.sync_count = NS(visible=False, content=NS(value=""))
    app._running_syncer = NS(progress=(234, 500))
    app.draw_sync_count(1)
    assert not app.sync_count.visible                        # a short sync shows nothing
    app.draw_sync_count(3)
    assert app.sync_count.visible and app.sync_count.content.value == "234/500"
    for nothing in (NS(progress=None), NS(progress=(0, 0)), None):
        app._running_syncer = nothing
        app.draw_sync_count(9)
        assert not app.sync_count.visible


def test_folder_zip(tmp_path):
    """⋮ › Export as .zip of a folder: its songs with their subfolders and MusicXML files; a MusicXML cited from outside
    the folder goes beside its song with the reference rewritten; imported back it is a new folder with the same songs."""
    import io
    import zipfile
    from modernsheet import library
    root = tmp_path / "lib"
    (root / "Jazz" / "Ballads").mkdir(parents=True)
    (root / "shared").mkdir()
    (root / "shared" / "tema.musicxml").write_text("<xml>shared</xml>")
    (root / "Jazz" / "riff.musicxml").write_text("<xml>riff</xml>")
    (root / "Jazz" / "Blues.chs").write_text("{title: Blues}\n{musicxml: riff.musicxml}\n{musicxml: ../shared/tema.musicxml}\n")
    (root / "Jazz" / "Ballads" / "Lenta.chs").write_text("{title: Lenta}\n")
    (root / "Jazz" / ".nascosto.chs").write_text("{title: no}\n")
    (root / "Altro.chs").write_text("{title: Altro}\n")
    data = library.folder_zip(root / "Jazz")
    z = zipfile.ZipFile(io.BytesIO(data))
    assert sorted(z.namelist()) == ["Ballads/Lenta.chs", "Blues.chs", "riff.musicxml", "tema.musicxml"]
    blues = z.read("Blues.chs").decode()
    assert "{musicxml: riff.musicxml}" in blues and "{musicxml: tema.musicxml}" in blues
    assert z.read("tema.musicxml") == b"<xml>shared</xml>"
    assert (root / "Jazz" / "Blues.chs").read_text().count("../shared/tema.musicxml") == 1     # the song is untouched
    back = library.import_zip(tmp_path / "dest", data, "Jazz.zip")
    assert back.folder.name == "Jazz" and sorted(p.name for p in back.songs) == ["Blues.chs", "Lenta.chs"]
    (root / "Vuota").mkdir()
    (root / "Vuota" / "x.musicxml").write_text("<xml/>")
    assert library.folder_zip(root / "Vuota") is None


def test_library_key_as_the_parser_reads_it(tmp_path):
    """A card's key is the song's key as the parser reads it: a {key} after lines of words alone (lyrics view) is the
    song's key; after bars or chords it is a change. Saved with Accept, the card shows it."""
    from modernsheet import keyfind, library
    cases = {
        "{title: X}\n{view: lyrics}\n(senza accordi)\nparole\n{key: E}\n[E]Ta [A]ta\n": "E",
        "{title: X}\n| [C] |\n{key: D}\n| [D] |\n": "",
        "{title: X}\n{view: lyrics}\n[E]Ta ta\n{key: A}\n[A]ta\n": "",
        "{title: X}\n{start_of_notes}\n| C4 D E F |\n{end_of_notes}\n{key: G}\n": "",
    }
    for i, (text, key) in enumerate(cases.items()):
        path = tmp_path / f"s{i}.chs"
        path.write_text(text)
        song = parse(text)
        assert library.read_info(path).key == key == (song.meta["key"] if song.key_written else ""), text
    lyrics = "{title: Y}\n{view: lyrics}\n{tags: chordpro}\n\n(intro)\n[Emaj7]Ta [F#m7]ta [B7]ta [Emaj7]ta\n"
    path = tmp_path / "accept.chs"
    path.write_text(keyfind.accept(lyrics)[0])
    assert library.read_info(path).key == "E"


def test_index_target_goes_to_the_next_letter_there_is():
    """The A–Z index of the cards: a letter without songs goes to the next group shown (Z→A when descending),
    past the last one to the last; "#" is always last."""
    from modernsheet.library import index_target
    present = ["A", "D", "M", "#"]
    assert index_target(present, "A") == "A"
    assert index_target(present, "B") == "D"
    assert index_target(present, "N") == "#"
    assert index_target(["A", "D"], "Z") == "D"
    assert index_target(["M", "D", "A"], "K", descending=True) == "D"
    assert index_target([], "A") is None


def test_drafts_in_the_library(tmp_path):
    """Import › Draft (SPEC §2.2c): a new song citing its file, copied next to it as name.draft.txt (synced and zipped;
    other .txt files not); the card knows it is a draft; the file goes with the song when it moves."""
    from modernsheet import library as L, sync
    path = L.new_draft(tmp_path, "Idea veloce.txt", b"C  G\nla la\n")
    text = path.read_text()
    assert "{ext: Idea veloce.draft.txt}" in text and (tmp_path / "Idea veloce.draft.txt").exists()
    info = L.read_info(path)
    assert info.ext == "txt" and info.title == "Idea veloce"
    song = parse(text, base_dir=tmp_path)
    assert song.draft_text == "C  G\nla la\n" and not song.warnings
    assert L.cited_files(text) == ["Idea veloce.draft.txt"]
    assert sync.is_synced("Idea veloce.draft.txt") and not sync.is_synced("notes.txt")
    assert sync.is_synced("a.draft.pdf") and not sync.is_synced("a.pdf") and L.draft_name("Foglio.PDF") == "Foglio.draft.pdf"
    pdf = L.new_draft(tmp_path, "Foglio.pdf", b"%PDF-1.4 fake")
    assert "{ext: Foglio.draft.pdf}" in pdf.read_text() and L.read_info(pdf).title == "Foglio"
    assert L.read_info(pdf).ext == "pdf"
    assert L.new_draft(tmp_path, "Idea veloce.txt", b"other").name == "Idea veloce 2.chs"
    assert (tmp_path / "Idea veloce-2.draft.txt").read_bytes() == b"other"
    (tmp_path / "Sub").mkdir()
    moved = L.move_song(path, tmp_path / "Sub", tmp_path)
    assert '{ext: ../Idea veloce.draft.txt}' in moved.path.read_text()
    renamed = L.rewrite_musicxml_refs("{draft: $tmp=a.draft.txt}\n", {"a.draft.txt": "x/a b.draft.txt"})
    assert renamed == '{draft: $tmp="x/a b.draft.txt"}\n'                  # an old {draft} stays {draft}
    assert not L.read_info(tmp_path / "Idea veloce 2.chs").view and "draft" in __import__("modernsheet.blocks", fromlist=["HEADER"]).HEADER


def test_draft_of_a_chordsheet_source(tmp_path):
    """Import › Draft of a chordsheet.com source (a backup's .txt, SPEC §2.2c): the song's header from the properties
    written as comments (title, artist, key, time, tags), not from the file's name; the file next to the song."""
    from modernsheet import library
    from modernsheet.formats import parse
    text = "# Title: Chupa toda\n# Artist: -\n# Key: E Major\n# Tags: latin\n\n=Intro\n(E A E A_Bm)\n"
    path = library.new_draft(tmp_path, "Chupa toda - Ignoto.txt", text.encode())
    src = path.read_text()
    assert path.name == "Chupa toda.chs" and "{title: Chupa toda}" in src and "{key: E}" in src and "{tags: latin}" in src
    assert "{artist" not in src and (tmp_path / "Chupa toda - Ignoto.draft.txt").is_file()
    song = parse(src, base_dir=tmp_path)
    assert not song.warnings and song.draft_song is not None



def test_the_kind_of_an_external_file(tmp_path):
    """The badge of a song with an external file ({ext}, or {draft} as before; SPEC §2.2c): PDF by its name, a text by
    what it is: a chordsheet.com source, ChordPro, else TXT; a song without one has none."""
    from modernsheet import library as L
    CSM_SOURCE = "= Intro\n(C Am7 Dm7_G7 G7)x2\n\n= Strofa\nC % Fmaj7 %\n- piano\n"       # as test_engine's
    files = {"a.pdf": b"%PDF", "b.txt": CSM_SOURCE.encode(), "c.txt": b"{title: X}\n{soc}\n[C]la [G]la\n{eoc}\n",
             "d.txt": b"C   G\nla luna\n", "e.txt": b"[Am]la luna\n[G]il mare\n"}
    for name, data in files.items():
        (tmp_path / name).write_bytes(data)
    for (name, _), want, d in zip(files.items(), ["pdf", "chordsheet", "chordpro", "txt", "chordpro"],
                                  ["ext", "draft", "ext", "ext", "ext"]):
        song = tmp_path / f"{name}.chs"
        song.write_text(f"{{title: S}}\n{{{d}: {'$tmp=' if d == 'draft' else ''}{name}}}\n")
        assert L.read_info(song).ext == want, name
    assert L.EXT_KINDS[L.read_info(tmp_path / "c.txt.chs").ext] == "ChordPro"
    (tmp_path / "plain.chs").write_text("{title: P}\n")
    assert L.read_info(tmp_path / "plain.chs").ext == ""
    assert L.draft_import_kind("{soc}\n[C]la\n{eoc}\n") == "chordpro"


def test_a_search_without_results_keeps_the_list_on_the_page(tmp_path):
    """A search that finds nothing says so in a row of the list, never in its place: a list taken off the page and put
    back came back empty when the search was cleared, with no way back but typing again (SPEC §8.2)."""
    import types
    import flet as ft
    import main
    from modernsheet import library
    from modernsheet.settings import Settings
    (tmp_path / "Uno.chs").write_text("{title: Uno}\n")
    app = object.__new__(main.App)
    app.page = types.SimpleNamespace(width=1000, height=700, update=lambda *a: None, floating_action_button=None)
    app.settings, app.root = Settings.from_json(None), tmp_path
    app.settings.show_examples = False
    app.tree = app.cwd = library.scan(tmp_path)
    app.cwd = tmp_path
    app.screen, app.query, app._drawn, app._remounted, app._filling, app.lib_scroll = "library", "", None, False, False, 0.0
    app.run = lambda coro: coro.close()
    app.items, app.cards = ft.ListView(), ft.ListView()
    app.lib_results, app.lib_main, app.lib_body, app.lib_index = ft.Container(), ft.Container(), ft.Container(), ft.Container()
    app.crumbs, app.search, app.clear_btn, app.view_btn = ft.Row(), ft.TextField(), ft.IconButton(), main.ic.button(
        "list", "", None)
    app.fit_cards = lambda: (3, 250.0)
    for name in ("draw_sort_menu", "place_actions", "draw_letter_index", "fill_visible"):
        setattr(app, name, lambda *a, **k: None)
    for views in ("cards", "list"):
        app.settings.library_view = views
        shown = []
        for query in ("uno", "zzzz", ""):
            app.query = query
            app.draw_library()
            shown.append(app.lib_results.content)
        assert len(set(map(id, shown))) == 1 and shown[0] in (app.cards, app.items), views
        assert app.lib_results.content.controls                                    # the song again, after the search


def test_search_results_show_their_folder(tmp_path):
    """Search results say the folder each song is in (from the main folder; the main folder's name for its own songs),
    on cards and rows, and a click on it opens that folder (SPEC §8.2)."""
    import types
    import main
    from modernsheet import library
    (tmp_path / "Jazz" / "Ballads").mkdir(parents=True)
    for p in (tmp_path / "Uno.chs", tmp_path / "Jazz" / "Ballads" / "Due.chs"):
        p.write_text("{title: X}\n")
    app = object.__new__(main.App)
    app.root, app.tell_apart, app.query = tmp_path, {}, "x"
    app.search = types.SimpleNamespace(value="x")
    app.home_label = lambda: "Libreria"
    went = []
    app.go = went.append
    one, two = (library.read_info(p) for p in (tmp_path / "Uno.chs", tmp_path / "Jazz" / "Ballads" / "Due.chs"))
    assert app.song_folder(one) == "Libreria" and app.song_folder(two) == "Jazz › Ballads"
    spans = app.song_tile(two, show_folder=True).subtitle.spans
    assert spans[0].text == "Jazz › Ballads" and "Jazz" not in "".join(s.text for s in spans[1:])
    spans[0].on_click(None)
    assert went == [tmp_path / "Jazz" / "Ballads"] and app.query == "" and app.search.value == ""
    assert app.song_tile(two).subtitle.spans[0].text != "Jazz › Ballads"          # outside a search: as before


def test_song_cards_have_their_lines_aligned(tmp_path):
    """Every card has the same lines in the same places, with or without tags, external file, key or dates: the
    cards side by side (a search mixes them) are aligned (SPEC §8.2)."""
    import main
    from modernsheet import library
    (tmp_path / "a.chs").write_text("{title: A}\n{key: C}\n{tags: jazz}\n{created_at: 2026-01-02}\n")
    (tmp_path / "b.chs").write_text("{title: B}\n")
    app = object.__new__(main.App)
    app.root, app.tell_apart = tmp_path, {}
    app.is_example = lambda p: False
    app.place_label = app.home_label = lambda *a: "Libreria"

    def lines(name, folder):
        card = app.song_card(library.read_info(tmp_path / name), show_folder=folder)
        column = card.content.content.controls[1].content
        return [(type(c).__name__, getattr(c, "height", None)) for c in column.controls]
    for folder in (False, True):
        assert lines("a.chs", folder) == lines("b.chs", folder)


def test_the_window_is_remembered(monkeypatch):
    """Desktop: the window's size, place and maximized state saved when they change and given back at the next start
    (SPEC §8.2); full screen and minimized never; nonsense left out."""
    import asyncio
    import types
    import flet as ft
    import main
    from modernsheet.settings import Settings, window_box
    assert window_box({"width": 1200.4, "height": 800, "left": 10, "top": 20}) == \
        {"width": 1200, "height": 800, "left": 10, "top": 20}
    assert window_box({"width": 100, "height": 80, "maximized": True}) == {"maximized": True}
    assert window_box("x") == {} and window_box({"width": True, "height": "2"}) == {}
    assert Settings.from_json('{"window": {"width": 900, "height": 700}}').window == {"width": 900, "height": 700}
    win = types.SimpleNamespace(width=500.0, height=400.0, left=0, top=0, maximized=False, full_screen=False,
                                minimized=False)
    app = object.__new__(main.App)
    app.page = types.SimpleNamespace(platform=ft.PagePlatform.MACOS, window=win, update=lambda *a: None)
    app.settings, app.fullscreen = Settings.from_json('{"window": {"width": 1300, "height": 900, "left": 40, "top": 30}}'), False
    app.restore_window()
    assert (win.width, win.height, win.left, win.top, win.maximized) == (1300, 900, 40, 30, False)
    saved = []

    async def save():
        saved.append(dict(app.settings.window))
    app.save_settings = save
    coros = []
    app.run = coros.append
    monkeypatch.setattr(main, "WINDOW_SAVE_PAUSE", 0)
    win.width, win.left = 1500, 60
    app.remember_window()
    win.maximized = True
    app.remember_window()
    win.full_screen = True
    win.width = 3000
    app.remember_window()                                        # full screen: not remembered

    async def all_():
        for c in coros:
            await c
    asyncio.run(all_())
    assert saved == [{"width": 1500, "height": 900, "left": 60, "top": 30, "maximized": True}]   # only the last


def test_a_song_card_shows_a_placeholder_for_what_the_song_does_not_say():
    """Card (SPEC §8.2): artist, key, time and tempo always there; missing ones dimmed (Unknown artist, "–", "–/–")."""
    import main
    from modernsheet.i18n import tr

    def texts(c):
        out = []
        for attr in ("content", "controls"):
            v = getattr(c, attr, None)
            for x in (v if isinstance(v, list) else [v] if v is not None else []):
                if isinstance(x, main.ft.Text):
                    out.append(x.value)
                else:
                    out += texts(x)
        return out
    bare = main.meta_item("music", None, tr("lib.no_key"))
    assert texts(bare) == ["–"] and bare.opacity == 0.5 and bare.tooltip == tr("lib.no_key")
    assert texts(main.meta_item(None, None, blank="–/–")) == ["–/–"]
    full = main.meta_item("metronome", "96 BPM")
    assert texts(full) == ["96 BPM"] and full.opacity in (None, 1)
