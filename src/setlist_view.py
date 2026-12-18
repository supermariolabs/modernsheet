"""Setlists in the app (SPEC §8.2d), a part of main.App: the "Setlist" folder of the library, the screen of a setlist (its
songs on the left, the selected one's sheet on the right, in the key of the setlist) and the live mode: full screen, one page
at a time, from the last page of a song straight to the next one, whose name is always at the top. The songs are never
changed; the file is written by modernsheet/setlist.py."""
from __future__ import annotations

import asyncio
import contextlib
import dataclasses
import time
from dataclasses import dataclass, field
from datetime import date, datetime
from pathlib import Path

import flet as ft

import palette as pal
import flet.canvas as cv

import devlog
from modernsheet import keyfind, library, parse, report, setlist
from modernsheet import ui_icons as ic
from modernsheet.flet_view import page_shapes
from modernsheet.fonts import registry
from modernsheet.i18n import tr, tr_count, tr_datetime
from modernsheet.theory import pretty_chord

COLOR = pal.TEAL                # dark magenta: folders are amber, examples purple, songs blue or green
BG = pal.TEAL_BG
LIST_W = 400                     # the songs' column of the setlist screen
STRIP_H = 44                     # the line at the top of the live mode
SYNC_AFTER = 3                   # seconds without changes before a setlist is synced


def picked_day(value: datetime | date) -> date:
    """The day chosen in Flet's calendar. It arrives as midnight of that day turned into UTC, the evening before in Italy
    (flet #6145): back to the time of here before taking the day."""
    if isinstance(value, datetime):
        return (value.astimezone() if value.tzinfo else value).date()
    return value


def offset_label(semis: int) -> str:
    return f"{semis:+d}".replace("-", "−")


@dataclass
class Live:
    """A setlist being played: the songs there are (their places in the setlist), and where we are."""
    places: list[int]
    at: int
    ready: dict[int, asyncio.Task] = field(default_factory=dict)     # songs laid out in advance, by position in `places`
    busy: bool = False


class Setlists:
    def init_setlists(self):
        self.sl: setlist.Setlist | None = None               # the setlist on the screen (also behind one of its songs)
        self.sl_at = -1                                      # its selected row (-1: none, new rows go at the end)
        self.live: Live | None = None
        self.sl_free: set[int] = set()                        # rows whose sheet is unlocked (id of the entry)
        self._sl_preview = self._sl_sync = 0
        self.wakelock = ft.Wakelock()

    # ================================================================ the folder in the library
    @property
    def setlists_home(self) -> Path:
        """The "Setlist" folder of the library screen: not the real one, which holds the files."""
        return self.root / ".setlists"

    def at_setlists(self) -> bool:
        """The library screen is in the "Setlist" folder, or in one of its folders."""
        return self.root is not None and self.cwd is not None and self.cwd.is_relative_to(self.setlists_home)

    @property
    def sl_folder(self) -> str:
        """The open folder of setlists: "" for "Setlist" itself, "Jazz/2026" inside it."""
        rel = self.cwd.relative_to(self.setlists_home).as_posix() if self.at_setlists() else "."
        return "" if rel == "." else rel

    def sl_place(self, folder: str) -> Path:
        """Where the library screen shows a folder of setlists."""
        return self.setlists_home / folder if folder else self.setlists_home

    def only_setlists(self, folder: library.Folder) -> bool:
        """The real folder of the files: not shown among the others, unless it holds songs too."""
        return folder.path == self.root / setlist.FOLDER and not folder.count()

    def setlists_card(self) -> ft.Control:
        return self.special_card("list-music", tr("sl.folder"), tr_count(len(setlist.load_all(self.root)), "setlists"), COLOR, BG,
                                 tr("sl.folder_tip"), lambda e: self.go(self.setlists_home))

    def setlists_tile(self) -> ft.Control:
        return ft.ListTile(
            leading=ic.icon("list-music", 22, COLOR), title=ft.Text(tr("sl.folder")),
            subtitle=ft.Text(tr_count(len(setlist.load_all(self.root)), "setlists")), trailing=ic.icon("chevron-right"),
            tooltip=tr("sl.folder_tip"), on_click=lambda e: self.go(self.setlists_home))

    @staticmethod
    def special_card(icon: str, title: str, sub: str, color: str, bg: str, tip: str, on_click, menu=None,
                     foot: str = "", alert: str = "") -> ft.Control:
        return ft.Card(
            elevation=0, margin=0, bgcolor=bg, clip_behavior=ft.ClipBehavior.ANTI_ALIAS,
            # fit EXPAND: the clickable area fills the whole card, not just its text; the ⋮ above it keeps its own clicks
            content=ft.Stack(fit=ft.StackFit.EXPAND, expand=True, controls=[
                ft.Container(
                    padding=ft.Padding.only(left=14, right=14, top=12, bottom=12), ink=True, on_click=on_click, expand=True,
                    tooltip=tip, content=ft.Column(spacing=5, controls=[
                        ft.Row(spacing=8, controls=[ic.icon(icon, 30, color), *([ft.Container(
                            ft.Text(alert, size=11, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE), bgcolor=pal.RED,
                            border_radius=8, padding=ft.Padding.symmetric(horizontal=6, vertical=1))] if alert else [])]),
                        ft.Container(ft.Text(title, size=16, weight=ft.FontWeight.W_600, max_lines=2,
                                             overflow=ft.TextOverflow.ELLIPSIS), padding=ft.Padding.only(right=24)),
                        ft.Text(sub, size=12, color=ft.Colors.ON_SURFACE_VARIANT, max_lines=1 if foot else 2,
                                overflow=ft.TextOverflow.ELLIPSIS),
                        *([ft.Text(foot, size=11, color=ft.Colors.ON_SURFACE_VARIANT, max_lines=1,
                                   overflow=ft.TextOverflow.ELLIPSIS)] if foot else [])])),
                *([ft.Container(menu, right=0, top=0)] if menu else [])]))

    def setlist_items(self, cards: bool) -> list[ft.Control]:
        """The folders and setlists of the open folder, as cards or as a list. A search looks in it and in the folders
        inside it, and shows only setlists."""
        here = self.sl_folder
        words = [w for w in library.fold(self.query).split() if w]
        lists = setlist.load_all(self.root, None if words else here)
        folders = [] if words else setlist.folders(self.root, here)
        if words:                                 # the search box, in this folder: the setlists, by name, date, note, songs
            lists = [s for s in lists if not here or (setlist.folder_of(self.root, s) + "/").startswith(here + "/")]

            self.sl_songs = {x.path: x for x in self.tree.walk()}

            def text(s: setlist.Setlist) -> str:
                songs = [self.sl_song(e) for e in s.entries]
                return library.fold(" ".join([s.name, setlist.show_date(s.date), s.note] + [e.note for e in s.entries] +
                                             [x.title for x in songs if x] + [Path(e.song).stem for e in s.entries]))
            lists = [s for s in lists if all(w in text(s) for w in words)]

        def sub(s: setlist.Setlist) -> str:
            songs = [e for e in s.entries if not e.brk]
            lost = sum(1 for e in songs if not setlist.song_path(self.root, e))
            return " · ".join([x for x in (setlist.show_date(s.date), tr_count(len(songs), "songs"),
                                           tr("sl.lost_count", n=lost) if lost else "", s.note) if x])
        def changed(s: setlist.Setlist) -> str:        # when it was last changed: two copies of one tell which is newer
            try:
                return tr("sl.modified", date=tr_datetime(datetime.fromtimestamp(s.path.stat().st_mtime)))
            except (OSError, AttributeError):
                return ""

        names = [s.name.casefold() for s in lists]

        def where(s: setlist.Setlist) -> str:          # found in a folder further down: which one; and two with one
            rel = setlist.folder_of(self.root, s)[len(here):].strip("/")      # name (a sync's conflict copy): the file
            same = names.count(s.name.casefold()) > 1 and s.path is not None and s.path.stem != s.name
            found = setlist.CONFLICT.search(s.path.stem) if same else None       # "conflitto iPad 2026-12-17 17-18"
            tag = found.group(0)[1:-1] if found else s.path.stem if same else ""
            return " · ".join(x for x in (" › ".join(rel.split("/")) if rel else "", tag) if x)

        def name(f: str) -> str:
            return f.rsplit("/", 1)[-1]
        if cards:
            return [self.special_card("folder", name(f), tr_count(setlist.count(self.root, f), "setlists"), pal.AMBER, pal.AMBER_BG,
                                      None, lambda e, f=f: self.go(self.sl_place(f)), self.sl_folder_menu(f)) for f in folders] + \
                [self.special_card("list-music", s.name, " · ".join(x for x in (where(s), sub(s)) if x),
                                   pal.RED if setlist.is_conflict(s) else COLOR, BG,
                                   tr("sl.conflict_tip") if setlist.is_conflict(s) else s.note or s.name,
                                   lambda e, s=s: self.show_setlist(s), self.setlist_menu(s), changed(s),
                                   tr("sl.conflict") if setlist.is_conflict(s) else "") for s in lists]
        return [ft.ListTile(leading=ic.icon("folder", 22, pal.AMBER), title=ft.Text(name(f)),
                            subtitle=ft.Text(tr_count(setlist.count(self.root, f), "setlists")),
                            trailing=ft.Row(tight=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.CENTER,
                                            controls=[self.sl_folder_menu(f), ic.icon("chevron-right")]),
                            on_click=lambda e, f=f: self.go(self.sl_place(f))) for f in folders] + \
            [ft.ListTile(leading=ic.icon("list-music", 22, pal.RED if setlist.is_conflict(s) else COLOR),
                         title=ft.Text(s.name, spans=[ft.TextSpan("  " + tr("sl.conflict"), ft.TextStyle(
                             size=12, weight=ft.FontWeight.W_700, color=pal.RED))] if setlist.is_conflict(s) else None),
                         tooltip=tr("sl.conflict_tip") if setlist.is_conflict(s) else None,
                         subtitle=ft.Text(" · ".join(x for x in (where(s), sub(s), changed(s)) if x)),
                         trailing=self.setlist_menu(s), on_click=lambda e, s=s: self.show_setlist(s)) for s in lists]

    def sl_folder_menu(self, folder: str) -> ft.Control:
        """⋮ on a folder of setlists: rename, delete (when it is empty)."""
        def item(icon: str, key: str, action, color=ic.COLOR):
            return ft.PopupMenuItem(content=ft.Text(tr(key)), icon=ic.icon(icon, ic.SMALL + 2, color),
                                    on_click=lambda e: self.run(action(folder)))
        return self.watch_menu(ft.PopupMenuButton(icon=ic.icon("ellipsis-vertical"), tooltip=tr("lib.folder_actions"), items=[
            item("pencil-line", "lib.rename", self.rename_sl_folder), ft.PopupMenuItem(),
            item("trash-2", "lib.delete_folder", self.delete_sl_folder, ft.Colors.ERROR)]))

    async def new_sl_folder(self):
        """A folder inside the open folder of setlists, then open it."""
        name = ft.TextField(label=tr("lib.folder_name"), autofocus=True, value="")
        if await self.ask(tr("new_folder"), ft.Column(tight=True, controls=[name, ft.Text(
                tr("lib.new_in", folder=self.place_label(self.cwd)), size=12, color=ft.Colors.ON_SURFACE_VARIANT)]),
                [(tr("cancel"), None), (tr("lib.create"), "ok")]) != "ok":
            return
        try:
            folder = setlist.new_folder(self.root, self.sl_folder, (name.value or "").strip())
        except OSError as err:
            self.toast(tr("lib.folder_failed", err=err))
            return
        self.set_query("")
        self.go(self.sl_place(folder))

    async def rename_sl_folder(self, folder: str):
        name = ft.TextField(label=tr("lib.folder_name"), value=folder.rsplit("/", 1)[-1], autofocus=True)
        if await self.ask(tr("lib.rename"), ft.Column(tight=True, controls=[name]),
                          [(tr("cancel"), None), (tr("lib.rename"), "ok")]) != "ok" or not (name.value or "").strip():
            return
        try:
            setlist.rename_folder(self.root, folder, name.value.strip())
        except OSError as err:
            self.toast(tr("lib.folder_failed", err=err))
            return
        self.setlists_changed()

    async def delete_sl_folder(self, folder: str):
        """Only an empty one: its setlists are moved or deleted first, one by one, as one sees what goes."""
        path = self.root / setlist.FOLDER / folder
        if setlist.count(self.root, folder):
            self.toast(tr("sl.folder_not_empty"))
            return
        if await self.ask(tr("sl.folder_delete_title", name=path.name), ft.Text(tr("sl.folder_delete_text")),
                          [(tr("cancel"), None), (tr("ed.delete_confirm"), "delete")], danger=True) != "delete":
            return
        try:
            for p in sorted(path.rglob("*"), reverse=True):      # empty folders inside it, hidden leftovers
                p.rmdir() if p.is_dir() else p.unlink()
            path.rmdir()
        except OSError as err:
            self.toast(tr("ed.delete_failed", err=err))
            return
        self.setlists_changed()

    async def move_setlist(self, s: setlist.Setlist):
        """To another folder of setlists, or to a new one inside it."""
        here, places = setlist.folder_of(self.root, s), setlist.all_folders(self.root)
        choice = ft.RadioGroup(value=here, content=ft.Column(spacing=0, controls=[
            ft.Radio(value=f, label=self.place_label(self.sl_place(f))) for f in places]))
        new = ft.TextField(label=tr("lib.move_new"), dense=True)
        content = ft.Container(width=420, content=ft.Column(tight=True, spacing=12, controls=[
            ft.Container(height=min(320, 48 * len(places)), content=ft.Column([choice], scroll=ft.ScrollMode.AUTO)), new]))
        if await self.ask(tr("lib.move_title", name=s.name), content, [(tr("cancel"), None), (tr("lib.move"), "ok")]) != "ok":
            return
        folder = choice.value or ""
        try:
            if (new.value or "").strip():
                folder = setlist.new_folder(self.root, folder, new.value.strip())
            setlist.move(self.root, s, folder)
        except OSError as err:
            self.toast(tr("sl.failed", err=err))
            return
        self.toast(tr("sl.moved", where=self.place_label(self.sl_place(folder))))
        self.setlists_changed()

    def setlist_menu(self, s: setlist.Setlist) -> ft.Control:
        def item(icon: str, key: str, action, color=ic.COLOR):
            return ft.PopupMenuItem(content=ft.Text(tr(key)), icon=ic.icon(icon, ic.SMALL + 2, color),
                                    on_click=lambda e: self.run(action(s)))
        return self.watch_menu(ft.PopupMenuButton(icon=ic.icon("ellipsis-vertical"), tooltip=tr("sl.actions"), items=[
            item("pencil-line", "sl.edit", self.edit_setlist), item("copy-plus", "sl.duplicate", self.duplicate_setlist),
            item("folder-input", "lib.move", self.move_setlist), ft.PopupMenuItem(), item("trash-2", "ed.delete_confirm", self.delete_setlist, ft.Colors.ERROR)]))

    async def setlist_form(self, title: str, name: str = "", date: str | None = "", note: str = "",
                           ok: str = "lib.create") -> tuple[str, str, str] | None:
        """Name, date and note of a setlist; `date` None: the name alone. A wrong date is said and asked again."""
        f_name = ft.TextField(label=tr("sl.name"), value=name, autofocus=True)
        f_date = ft.TextField(label=tr("sl.date"), value=setlist.show_date(date or ""), hint_text=tr("sl.date_hint"),
                              keyboard_type=ft.KeyboardType.DATETIME)
        f_date.suffix_icon = ic.button("calendar", tr("sl.calendar"), lambda e: self.pick_date(f_date), size=ic.SMALL + 4)
        f_note = ft.TextField(label=tr("sl.notes"), value=note)
        while True:
            choice = await self.ask(title, ft.Column(tight=True, spacing=12, controls=[f_name] + (
                [f_date, f_note] if date is not None else [])), [(tr("cancel"), None), (tr(ok), "ok")])
            if choice != "ok" or not (f_name.value or "").strip():
                return None
            typed = (f_date.value or "").strip()
            iso = setlist.read_date(typed)
            if iso or not typed:
                return f_name.value.strip(), iso, (f_note.value or "").strip()
            f_date.error = tr("sl.date_wrong")

    def pick_date(self, field_: ft.TextField):
        """The calendar over the form, on the date already written, or today; it only fills the field in."""
        def chosen(e):
            if e.control.value is not None:
                field_.value, field_.error = setlist.show_date(picked_day(e.control.value).isoformat()), None
                field_.update()
        day = date.fromisoformat(setlist.read_date(field_.value or "") or date.today().isoformat())
        day = min(max(day, date(2000, 1, 1)), date(2100, 12, 31))
        self.page.show_dialog(ft.DatePicker(
            value=datetime(day.year, day.month, day.day, 12),                    # noon: the same day in UTC too
            first_date=datetime(2000, 1, 1, 12), last_date=datetime(2100, 12, 31, 12),
            entry_mode=ft.DatePickerEntryMode.CALENDAR_ONLY, on_change=chosen))

    async def new_setlist(self, e=None):
        got = await self.setlist_form(tr("sl.new"), date=date.today().isoformat())
        if not got:
            return
        try:
            s = setlist.create(self.root, *got, folder=self.sl_folder)
        except OSError as err:
            self.toast(tr("sl.failed", err=err))
            return
        self.show_setlist(s)
        await self.pick_songs()

    def setlists_changed(self):
        if self.screen == "setlist":
            self.draw_setlist()
        else:
            self.draw_library()
        self.run(self.sync_now())

    async def edit_setlist(self, s: setlist.Setlist):
        got = await self.setlist_form(tr("sl.edit"), s.name, s.date, s.note, "save")
        if not got:
            return
        try:
            name, s.date, s.note = got
            if name != s.name:
                setlist.rename(self.root, s, name)
            else:
                setlist.save(s)
        except OSError as err:
            self.toast(tr("sl.failed", err=err))
        self.setlists_changed()

    async def duplicate_setlist(self, s: setlist.Setlist):
        got = await self.setlist_form(tr("sl.duplicate"), tr("sl.copy_of", name=s.name), None)
        if not got:
            return
        try:
            new = setlist.duplicate(self.root, s, got[0])
        except OSError as err:
            self.toast(tr("sl.failed", err=err))
            return
        if self.screen == "setlist":
            self.show_setlist(new)
        else:
            self.draw_library()
        self.run(self.sync_now())

    async def delete_setlist(self, s: setlist.Setlist):
        synced = self.sync_state() is not None
        if await self.ask(tr("sl.delete_title", name=s.name), ft.Column(tight=True, spacing=6, controls=[
                ft.Text(tr("sl.delete_text")), ft.Text(tr("ed.delete_synced") if synced else tr("ed.delete_final"))]),
                [(tr("cancel"), None), (tr("ed.delete_confirm"), "delete")], danger=True) != "delete":
            return
        try:
            if synced:                           # to the sync's trash, like the songs
                library.to_trash(s.path, self.root, self.sync_state() / "trash")
            else:
                s.path.unlink(missing_ok=True)
        except OSError as err:
            self.toast(tr("ed.delete_failed", err=err))
            return
        if self.screen == "setlist":
            self.leave_setlist()
        else:
            self.draw_library()
        self.toast(tr("ed.deleted", name=s.name))
        self.run(self.sync_now())

    # ================================================================ the screen of a setlist
    def build_setlist_screen(self):
        self.sl_title = ft.Text("", size=18, weight=ft.FontWeight.W_600, no_wrap=True)
        self.sl_menu_box = ft.Container()
        self.sl_start = ft.FilledButton(tr("sl.start"), icon=ic.icon("play", ic.SMALL + 2, ft.Colors.WHITE), tooltip=tr("sl.start_tip"),
                                        on_click=self.start_live, style=ft.ButtonStyle(bgcolor=COLOR, color=ft.Colors.WHITE))
        self.sl_appbar = ft.AppBar(
            leading=ic.button("arrow-left", tr("sl.folder"), lambda e: self.leave_setlist()), title=self.sl_title,
            actions=[self.sl_start, self.sl_share_menu(), self.sl_menu_box, ft.Container(width=8)])
        self.sl_rows = ft.ReorderableListView(expand=True, show_default_drag_handles=False, on_reorder=self.on_sl_reorder,
                                              padding=ft.Padding.only(bottom=12))
        self.sl_pages = ft.ListView(expand=True, spacing=14, padding=ft.Padding.all(16))
        # over the preview, for an unlocked row: the sheet's own − / + (SPEC §8.2d)
        self.sl_sheet_bar = ft.Container(visible=False, bgcolor=BG, padding=ft.Padding.only(left=14, right=8, top=4, bottom=4),
                                         border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)))
        self.sl_body = ft.Row(expand=True, spacing=0, vertical_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
            ft.Container(width=LIST_W, bgcolor=ft.Colors.SURFACE, content=ft.Column(spacing=0, controls=[
                self.sl_rows,
                ft.Container(ft.Row(spacing=8, controls=[
                    ft.FilledTonalButton(tr("sl.add_songs"), icon=ic.icon("plus", ic.SMALL + 2), on_click=self.pick_songs),
                    ft.OutlinedButton(tr("sl.add_break"), icon=ic.icon("coffee", ic.SMALL + 2), on_click=self.add_break,
                                      tooltip=tr("sl.add_break_tip"))]),
                             padding=ft.Padding.all(12))])),
            ft.VerticalDivider(width=1), ft.Column([self.sl_sheet_bar, self.sl_pages], spacing=0, expand=True)])

    def sl_share_menu(self) -> ft.Control:
        """Share (SPEC §8.2d): the running order as a PDF, or the setlist with all its songs as a .zip for another user."""
        def item(icon: str, key: str, action):
            return ft.PopupMenuItem(content=ft.Text(tr(key)), icon=ic.icon(icon, ic.SMALL + 2), on_click=lambda e: self.run(action()))
        return self.watch_menu(ft.PopupMenuButton(
            icon=ic.icon("share" if self.page.platform == ft.PagePlatform.IOS else "share-2"), tooltip=tr("sl.share"),
            menu_position=ft.PopupMenuPosition.UNDER,
            items=[item("file-down", "sl.share_pdf", self.share_setlist_pdf),
                   item("book-open", "sl.share_full", self.share_setlist_full),
                   item("archive", "sl.share_zip", self.share_setlist_zip)]))

    def sl_rows_for_print(self) -> list[setlist.PrintRow]:
        """Each entry as the running order prints it: title, artist, key as played (as in the key column)."""
        rows = []
        for e in self.sl.entries:
            if e.brk:
                rows.append(setlist.PrintRow(tr("sl.break"), e.note, brk=True))
                continue
            song = self.sl_song(e)
            if song is None:
                rows.append(setlist.PrintRow(Path(e.song).stem, missing=True))
                continue
            found = "" if song.key else self.found_key(song)
            key = setlist.effective_key(song.key, e.key, found)
            sheet = setlist.sheet_semis(song.key, e)
            read = setlist.effective_key(song.key, setlist.key_for(sheet), found) if e.transpose else ""
            rows.append(setlist.PrintRow(song.title, song.artist, key, found=bool(key) and not song.key,
                                         semis=setlist.semitones(song.key, e.key), own=song.key or found,
                                         sheet=read or (offset_label(sheet) if e.transpose and sheet else ""),
                                         inst=setlist.instrument(song.key, e), tempo=song.tempo, time=song.time, note=e.note))
        return rows

    async def print_fields(self, title: str) -> tuple | None:
        """What the running order prints (SPEC §8.2d): a box for each of setlist.PRINT_FIELDS, as chosen the last time."""
        chosen = set(self.settings.setlist_print)
        boxes = [ft.Checkbox(label=tr(f"sl.print.{f}"), value=f in chosen, data=f) for f in setlist.PRINT_FIELDS]
        if await self.ask(title, ft.Column(tight=True, spacing=0, controls=[
                ft.Text(tr("sl.print_help"), size=12, color=ft.Colors.ON_SURFACE_VARIANT), *boxes]),
                [(tr("cancel"), None), (tr("sl.print_ok"), "ok")]) != "ok":
            return None
        fields = tuple(b.data for b in boxes if b.value)
        if list(fields) != list(self.settings.setlist_print):
            self.settings.setlist_print = list(fields)
            self.run(self.save_settings())
        return fields

    def running_order(self, rows, fields):
        return setlist.running_order(self.sl, rows, str(self.opts.get("paper", "A4")), tr("sl.from_key", own="{own}"),
                                     tr("sl.not_found"), fields, tr("sl.sheet_in", tone="{tone}"), tr("sl.inst_word", n="{n}"))

    async def share_setlist_pdf(self):
        from modernsheet.pdf import pdf_bytes
        fields = await self.print_fields(tr("sl.share_pdf"))
        if fields is None:
            return
        rows = self.sl_rows_for_print()
        data = await asyncio.to_thread(lambda: pdf_bytes(self.running_order(rows, fields)))
        await self.send_file(data, library.safe_filename(self.sl.name) + ".pdf", "pdf", "application/pdf", tr("sl.share_pdf"))

    async def share_setlist_full(self):
        """The running order and then every song there is, in its order, as the setlist shows it: in the evening's key,
        with its note over the title (lay_out). A song that cannot be drawn is left out and said."""
        from modernsheet.pdf import pdf_bytes_joined
        fields = await self.print_fields(tr("sl.share_full"))
        if fields is None:
            return
        rows = self.sl_rows_for_print()
        entries = [e for e in self.sl.entries if setlist.song_path(self.root, e)]

        def make():
            dls, failed = [self.running_order(rows, fields)], []
            for e in entries:
                try:
                    *_, built = self.lay_out(e)
                    dls.append(built[0])
                except Exception as err:                 # noqa: BLE001 — one song must not stop the others
                    report.remember(err)
                    failed.append(Path(e.song).stem)
            return pdf_bytes_joined(dls, self.sl.name), failed
        data, failed = await asyncio.to_thread(make)
        await self.send_file(data, f"{library.safe_filename(self.sl.name)} - {tr('sl.full_suffix')}.pdf", "pdf",
                             "application/pdf", tr("sl.share_full"))
        if failed:
            self.toast(tr("sl.full_failed", names=", ".join(failed)))

    async def share_setlist_zip(self):
        data = await asyncio.to_thread(setlist.share_zip, self.root, self.sl)
        await self.send_file(data, library.safe_filename(self.sl.name) + ".zip", "zip", "application/zip", tr("sl.share_zip"))

    async def send_file(self, data: bytes, name: str, ext: str, mime: str, title: str):
        """Shared on iPad/iPhone and Android, saved through the system dialog elsewhere (as the song's exports)."""
        if self.page.platform in (ft.PagePlatform.IOS, ft.PagePlatform.ANDROID):
            await self.share_file(ft.ShareFile.from_bytes(data, mime_type=mime, name=name))
        else:
            await self.save_bytes(data, name, ext, title)

    def show_setlist(self, s: setlist.Setlist | None, at: int = -1):
        try:
            self.sl = setlist.load(s.path)                   # as it is now on the disk
        except (OSError, UnicodeDecodeError) as err:
            self.toast(tr("sl.failed", err=err))
            self.leave_setlist()
            return
        self.screen, self.sl_at, self.sl_entry = "setlist", at, None
        if getattr(self, "sl_open", None) != s.path:          # another setlist: every row locked again
            self.sl_free, self.sl_open = set(), s.path
        self.report_btn.visible = self.report_on
        self.tree = self.read_tree(self.root)
        self.sl_songs = {x.path: x for x in self.tree.walk()}
        # a key reached ("Bb", before 0.106) becomes the semitones it is from the song's {key} now (SPEC §8.2d)
        changed = setlist.as_semitones(self.sl, lambda e: (self.sl_song(e).key if self.sl_song(e) else ""))
        if changed:
            for e, old in changed:
                devlog.log("setlist_key", setlist=self.sl.name, song=e.song, before=old, after=e.key or "0", via="semitones")
            try:
                setlist.save(self.sl)
            except OSError as err:
                self.toast(tr("sl.failed", err=err))
        self.page.appbar, self.page.floating_action_button = self.sl_appbar, None
        self.page.controls = [ft.SafeArea(expand=True, content=self.sl_body)]
        self.draw_setlist()

    def leave_setlist(self):
        """Back to the folder of the setlist (to "Setlist" if that folder is gone)."""
        folder = setlist.folder_of(self.root, self.sl) if self.sl is not None and self.sl.path else ""
        self.sl = None
        self.cwd = self.sl_place(folder if (self.root / setlist.FOLDER / folder).is_dir() else "")
        self.show_library()

    def reload_setlist(self):
        """After a sync: the setlist or its songs may have changed."""
        if self.sl.path.is_file():
            self.show_setlist(self.sl, self.sl_at)
        else:
            self.leave_setlist()

    def sl_song(self, e: setlist.Entry) -> library.SongFile | None:
        """What the library knows of an entry's song; None if the file is not there."""
        path = setlist.song_path(self.root, e)
        return self.sl_songs.get(path) or library.read_info(path) if path else None

    def draw_setlist(self, preview: bool = True):
        if self.screen != "setlist":
            return
        self.sl_songs = {x.path: x for x in self.tree.walk()}
        self.sl_at = min(self.sl_at, len(self.sl.entries) - 1)            # -1: none selected
        self.sl_title.value = self.sl.name
        self.sl_menu_box.content = self.setlist_menu(self.sl)
        numbers, n = [], 0                                   # the songs are numbered, the breaks are not
        for e in self.sl.entries:
            n += not e.brk
            numbers.append(n)
        self.sl_rows.controls = [self.break_row(i, e) if e.brk else self.setlist_row(i, e, numbers[i])
                                 for i, e in enumerate(self.sl.entries)]
        self.sl_start.disabled = not any(setlist.song_path(self.root, e) for e in self.sl.entries)
        self.draw_sheet_bar()
        self.page.update()
        if preview:
            self.run(self.preview_song())

    def break_row(self, i: int, e: setlist.Entry) -> ft.Control:
        """A planned break: the word and its note on a grey band, no key; its menu: note, remove."""
        def item(icon: str, key: str, action, color=ic.COLOR):
            return ft.PopupMenuItem(content=ft.Text(tr(key)), icon=ic.icon(icon, ic.SMALL + 2, color),
                                    on_click=lambda ev: self.run(action(i)))
        on = i == self.sl_at
        fg = ft.Colors.WHITE if on else ft.Colors.ON_SURFACE_VARIANT
        text = [ft.Text(tr("sl.break"), weight=ft.FontWeight.W_600, color=fg)]
        if e.note:
            text.append(ft.Text(e.note, size=12, italic=True, color=fg, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS))
        return ft.Container(
            key=f"sl{id(e)}", ink=True, on_click=lambda ev: self.select_entry(i),
            bgcolor=COLOR if on else ft.Colors.SURFACE_CONTAINER_HIGHEST,
            padding=ft.Padding.only(left=4, top=5, bottom=5),
            border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
            content=ft.Row(spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.ReorderableDragHandle(mouse_cursor=ft.MouseCursor.GRAB, content=ft.Container(
                    ic.icon("grip-vertical", 18, ft.Colors.WHITE_70 if on else ft.Colors.OUTLINE), padding=ft.Padding.all(6))),
                ft.Container(ic.icon("coffee", 16, fg), width=24),
                ft.Column(text, spacing=1, expand=True),
                self.watch_menu(ft.PopupMenuButton(icon=ic.icon("ellipsis-vertical", 18, ft.Colors.WHITE if on else ic.COLOR),
                                                   tooltip=tr("lib.song_actions"), items=[
                    item("pencil", "sl.note", self.note_entry),
                    item("trash-2", "sl.remove", self.remove_entry, ft.Colors.ERROR)]))]))

    async def add_break(self, e=None):
        """A break right after the selected row, or at the end with none selected; then selected (SPEC §8.2d)."""
        at = self.sl_at + 1 if self.sl_at >= 0 else len(self.sl.entries)
        self.sl.entries.insert(at, setlist.Entry("", brk=True))
        self.sl_at = at
        self.save_setlist()

    def setlist_row(self, i: int, e: setlist.Entry, number: int = 0) -> ft.Control:
        """A song of the setlist; the selected one in inverted colours (light on the setlists' teal, like Start)."""
        song = self.sl_song(e)
        one_line = dict(max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
        on = i == self.sl_at
        fg, dim = (ft.Colors.WHITE, ft.Colors.WHITE_70) if on else (None, ft.Colors.ON_SURFACE_VARIANT)
        icons = ft.Colors.WHITE if on else ic.COLOR

        def item(icon: str, key: str, action, color=ic.COLOR):
            return ft.PopupMenuItem(content=ft.Text(tr(key)), icon=ic.icon(icon, ic.SMALL + 2, color),
                                    on_click=lambda ev: self.run(action(i)))
        menu = [item("trash-2", "sl.remove", self.remove_entry, ft.Colors.ERROR)]
        free = id(e) in getattr(self, "sl_free", ())          # the sheet unlocked: it moves, the key of the evening stays
        if song:
            menu = [item("eye", "sl.open_song", self.open_entry), item("pencil", "sl.note", self.note_entry),
                    item("lock" if free else "lock-open", "sl.lock" if free else "sl.unlock", self.toggle_free)] + menu
            text = [ft.Text(song.title, weight=ft.FontWeight.W_600, color=fg, **one_line)]
            if e.note or song.artist:
                text.append(ft.Text(e.note or song.artist, size=12, italic=bool(e.note), **one_line, color=dim))
            # the key of the evening between − and + (SPEC §8.2d); an unlocked row moves the sheet from the bar over the
            # preview instead: its − / + stay in place, invisible, so that nothing in the row moves
            def pm(icon: str, tip: str, action) -> ft.Control:
                return ft.Container(ic.button(icon, tip, action, size=14, color=icons), opacity=0 if free else 1, disabled=free)
            right = [
                pm("minus", tr("sl.key_down"), lambda ev: self.step_entry(i, -1)),
                self.offset_label(song, e, on),
                pm("plus", tr("sl.key_up"), lambda ev: self.step_entry(i, 1)),
                self.key_column(song, e, on)]
        else:                                                # red and struck through, and said in words too
            menu = [item("refresh-cw", "sl.relink", self.relink_entry)] + menu
            red = ft.Colors.WHITE if on else pal.RED
            text = [ft.Text(Path(e.song).stem, color=red, style=ft.TextStyle(decoration=ft.TextDecoration.LINE_THROUGH), **one_line),
                    ft.Row(spacing=5, controls=[ic.icon("x", 13, red), ft.Text(tr("sl.not_found"), size=12, color=red)])]
            right = []
        return ft.Container(
            # the key is the entry's, not the place's: with the same keys in the same places Flet would change the rows where
            # they are, and the list, which the drag had already reordered on the screen, would look as before
            key=f"sl{id(e)}", ink=True, on_click=lambda ev: self.select_entry(i), bgcolor=COLOR if on else None,
            padding=ft.Padding.only(left=4, top=5, bottom=5), tooltip=e.song,
            border=ft.Border.only(bottom=ft.BorderSide(1, ft.Colors.OUTLINE_VARIANT)),
            content=ft.Row(spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.ReorderableDragHandle(mouse_cursor=ft.MouseCursor.GRAB, content=ft.Container(
                    ic.icon("grip-vertical", 18, ft.Colors.WHITE_70 if on else ft.Colors.OUTLINE), padding=ft.Padding.all(6))),
                ft.Text(str(number or i + 1), width=24, size=13, color=dim),
                ft.Column(text, spacing=1, expand=True), *right,
                self.watch_menu(ft.PopupMenuButton(icon=ic.icon("ellipsis-vertical", 18, icons), tooltip=tr("lib.song_actions"),
                                                   items=menu))]))

    @staticmethod
    def offset_label(song: library.SongFile, e: setlist.Entry, on: bool = False) -> ft.Control:
        """Between − and +: the semitones of the key of the evening from the song's ("0" its own); light on a selected row."""
        semis = setlist.semitones(song.key, e.key)
        color = (ft.Colors.WHITE if semis else ft.Colors.WHITE_70) if on else COLOR if semis else ft.Colors.ON_SURFACE_VARIANT
        return ft.Container(width=30, height=30, alignment=ft.Alignment.CENTER, tooltip=tr("sl.offset_tip"),
                            content=ft.Text(offset_label(semis) if semis else "0", size=12,
                                            weight=ft.FontWeight.W_700 if semis else None, color=color))

    def found_key(self, song: library.SongFile) -> str:
        """The key found from the chords of a song without a {key} (keyfind, SPEC §8.2e), cached by file and time."""
        cache = self.__dict__.setdefault("_sl_found", {})
        at = (song.path, song.mtime)
        if at not in cache:
            try:
                found = keyfind.find(parse(song.path.read_text(encoding="utf-8")))
                cache[at] = found.key if found else ""
            except Exception as err:                 # noqa: BLE001 — an unreadable song just has no key
                report.remember(err)
                cache[at] = ""
        return cache[at]

    def key_column(self, song: library.SongFile, e: setlist.Entry, on: bool = False) -> ft.Control:
        """The column of the key the song is played in, with the setlist's transposition (SPEC §8.2d); under it, small,
        the song's own key when they differ. Without a {key}, the one found from the chords, marked with "≈"."""
        written = bool(song.key)
        found = "" if song.key else self.found_key(song)
        key = setlist.effective_key(song.key, e.key, found)
        own = song.key or found
        moved = setlist.semitones(song.key, e.key) != 0
        text = (pretty_chord(key) if key else "—") if written or not key else "≈" + pretty_chord(key)
        color = ft.Colors.WHITE if on else COLOR if moved else ft.Colors.ON_SURFACE
        lines = [ft.Text(text, size=15, weight=ft.FontWeight.W_700, color=color, text_align=ft.TextAlign.CENTER)]
        if moved and own:
            lines.append(ft.Text(tr("sl.from_key", own=pretty_chord(own)), size=10,
                                 color=ft.Colors.WHITE_70 if on else ft.Colors.ON_SURFACE_VARIANT,
                                 text_align=ft.TextAlign.CENTER))
        tip = tr("sl.key_tip", own=pretty_chord(own) if own else "—") + ("" if song.key else "\n" + tr("sl.key_found"))
        inst = setlist.instrument(song.key, e)
        column = ft.Container(width=56, alignment=ft.Alignment.CENTER, content=ft.Column(
            lines, spacing=0, tight=True, horizontal_alignment=ft.CrossAxisAlignment.CENTER))
        if inst:
            tip += "\n" + tr("sl.inst_tip", n=offset_label(inst))
        # the same shape with or without the badge: a row never moves when it comes or goes
        badge = ft.Container(ft.Text(offset_label(inst), size=10, weight=ft.FontWeight.W_700, color=ft.Colors.WHITE),
                             bgcolor=pal.RED, border_radius=8, padding=ft.Padding.symmetric(horizontal=4, vertical=0),
                             right=0, top=0, visible=bool(inst))
        return ft.Container(tooltip=tip, content=ft.Stack([ft.Container(column, padding=ft.Padding.only(top=8)), badge],
                                                           width=60))

    def save_setlist(self, preview: bool = True):
        """Every change is written at once; the sync waits for a pause."""
        try:
            setlist.save(self.sl)
        except OSError as err:
            self.toast(tr("sl.failed", err=err))
        self.draw_setlist(preview)
        self._sl_sync += 1
        self.run(self.sync_after_pause(self._sl_sync), background=True)

    async def sync_after_pause(self, ticket: int):
        await asyncio.sleep(SYNC_AFTER)
        if ticket == self._sl_sync:
            await self.sync_now()

    def select_entry(self, i: int):
        """Click: select the row, or unselect it if it already was (then new rows go at the end)."""
        self.sl_at = -1 if i == self.sl_at else i
        self.draw_setlist()

    def on_sl_reorder(self, e: ft.OnReorderEvent):
        if e.old_index is None or e.new_index is None or e.old_index == e.new_index:
            return
        selected = self.sl.entries[self.sl_at] if self.sl_at >= 0 else None
        self.sl.entries.insert(e.new_index, self.sl.entries.pop(e.old_index))
        self.sl_at = next((i for i, x in enumerate(self.sl.entries) if x is selected), -1)
        self.save_setlist(preview=False)

    async def toggle_free(self, i: int):
        """Sblocca / Blocca trasposizione: on this row the − / + move the sheet, the key of the evening stays; locked again,
        they move the key and the sheet with it. Only while the setlist is open."""
        self.sl_free ^= {id(self.sl.entries[i])}
        self.sl_at = i                                       # selected: the bar over its preview has the sheet's − / +
        self.draw_setlist()

    def draw_sheet_bar(self):
        """The bar over the preview, when the selected row is unlocked: the sheet's semitones and the key it is read in
        between − and +, the instrument's transposition, and Lock."""
        e = self.sl.entries[self.sl_at] if 0 <= self.sl_at < len(self.sl.entries) else None
        song = self.sl_song(e) if e is not None and not e.brk else None
        self.sl_sheet_bar.visible = bool(song) and id(e) in self.sl_free
        if not self.sl_sheet_bar.visible:
            return
        i, own = self.sl_at, song.key
        semis, inst = setlist.sheet_semis(own, e), setlist.instrument(own, e)
        found = "" if own else self.found_key(song)
        read = setlist.effective_key(own, setlist.key_for(semis), found)
        value = (offset_label(semis) if semis else "0") + (f" · {pretty_chord(read)}" if read else "")
        self.sl_sheet_bar.content = ft.Row(spacing=4, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
            ic.icon("lock-open", ic.SMALL + 2, COLOR), ft.Text(tr("sl.sheet_label"), size=13, weight=ft.FontWeight.W_600),
            ic.button("minus", tr("sl.sheet_down"), lambda ev: self.step_sheet(i, -1), size=14, color=ic.COLOR),
            ft.Container(ft.Text(value, size=13, weight=ft.FontWeight.W_700, color=COLOR if semis else None),
                         tooltip=tr("sl.offset_tip"), padding=ft.Padding.symmetric(horizontal=4)),
            ic.button("plus", tr("sl.sheet_up"), lambda ev: self.step_sheet(i, 1), size=14, color=ic.COLOR),
            ft.Container(expand=True),
            ft.Text(tr("sl.inst_word", n=offset_label(inst)) if inst else "", size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ic.button("lock", tr("sl.lock"), lambda ev: self.run(self.toggle_free(i)), size=16, color=COLOR)])

    def key_names(self, e: setlist.Entry) -> tuple[str, str]:
        """(key of the evening, key the sheet is read in) of an entry, as shown ("" when unknown)."""
        song = self.sl_song(e)
        if song is None:
            return "", ""
        own, found = song.key, "" if song.key else self.found_key(song)
        name = lambda semis: pretty_chord(setlist.effective_key(own, setlist.key_for(semis), found))
        return name(setlist.semitones(own, e.key)), name(setlist.sheet_semis(own, e))

    def key_changed(self, e: setlist.Entry, before: tuple[str, str], sheet: bool) -> None:
        """A key changed with − / +: say so for a few seconds, with Undo (a click by mistake shows at once)."""
        old, new = self.key_names(dataclasses.replace(e, key=before[0], transpose=before[1])), \
            self.key_names(e)
        which = 1 if sheet else 0
        title = (self.sl_song(e).title if self.sl_song(e) else "") or Path(e.song).stem
        msg = tr("sl.changed_sheet" if sheet else "sl.changed_key", song=title, new=new[which] or "?", old=old[which] or "?")
        sl = self.sl

        def undo(ev=None):
            if self.sl is not sl or e not in sl.entries:
                return
            e.key, e.transpose = before
            devlog.log("setlist_key", setlist=sl.name, song=e.song, before="undo", after=e.key or "0", via="undo")
            self.save_setlist()
        self.notice(msg, tr("sl.undo"), undo)

    def twice(self, what) -> bool:
        """The same − / + again within 0.15 s: one click delivered twice (seen in a log, 7 ms apart), not a second step."""
        now, (last, at) = time.monotonic(), getattr(self, "sl_last_step", (None, 0.0))
        self.sl_last_step = (what, now)
        return what == last and now - at < 0.15

    def step_entry(self, i: int, d: int):
        """− / + on the key of the evening: the sheet moves with it, the instrument's transposition stays."""
        if self.twice(("key", i, d)):
            return
        e = self.sl.entries[i]
        own = (self.sl_song(e).key if self.sl_song(e) else "")
        old, before = e.key, (e.key, e.transpose)
        sheet = setlist.sheet_semis(own, e) + d
        e.key, self.sl_at = setlist.step(own, e.key, d), i
        if e.transpose:
            e.transpose = setlist.transpose_for(own, e, sheet)
        devlog.log("setlist_key", setlist=self.sl.name, song=e.song, before=old or "0", after=e.key or "0", via="row")
        self.save_setlist()
        self.key_changed(e, before, sheet=False)

    def step_sheet(self, i: int, d: int):
        """− / + on the sheet as read: the key of the evening stays, the instrument makes up the difference."""
        if self.twice(("sheet", i, d)):
            return
        e = self.sl.entries[i]
        own = (self.sl_song(e).key if self.sl_song(e) else "")
        old, before = e.transpose, (e.key, e.transpose)
        e.transpose, self.sl_at = setlist.step_sheet(own, e, d), i
        devlog.log("setlist_key", setlist=self.sl.name, song=e.song, before=old or "=", after=e.transpose or "=", via="sheet")
        self.save_setlist()
        self.key_changed(e, before, sheet=True)

    def entry_transposed(self, semis: int):
        """The song opened from the setlist was transposed in the editor (− 0 +): the setlist keeps it (SPEC §8.2d)."""
        e = getattr(self, "sl_entry", None)
        if not self.sl or e is None or e not in self.sl.entries or setlist.song_path(self.root, e) != self.path:
            return
        song = self.sl_song(e)
        old, e.transpose = e.transpose, setlist.transpose_for(song.key if song else "", e, semis)
        if e.transpose != old:                               # the sheet as read: the key of the evening stays
            devlog.log("setlist_key", setlist=self.sl.name, song=e.song, before=old or "=", after=e.transpose or "=", via="editor")
            self.save_setlist(preview=False)

    async def remove_entry(self, i: int):
        del self.sl.entries[i]
        self.sl_at = -1 if i == self.sl_at else self.sl_at - (i < self.sl_at)
        self.save_setlist()

    async def open_entry(self, i: int):
        """The song in the evening's key; − and + over it change the setlist's key (entry_transposed). "Back" returns
        to the setlist."""
        e = self.sl.entries[i]
        path = setlist.song_path(self.root, e)
        self.sl_at = i
        if path:
            song = self.sl_song(e)
            self.open_song(path, transpose=setlist.sheet_semis(song.key if song else "", e))
            self.sl_entry = e

    async def note_entry(self, i: int):
        e = self.sl.entries[i]
        text = ft.TextField(label=tr("sl.note"), value=e.note, autofocus=True)
        if await self.ask(tr("sl.note"), text, [(tr("cancel"), None), (tr("save"), "ok")]) == "ok":
            e.note = (text.value or "").strip()
            self.save_setlist(preview=False)

    async def relink_entry(self, i: int):
        """Another song for a missing one: key and note stay."""
        got = await self.song_picker(tr("sl.relink_title", name=Path(self.sl.entries[i].song).stem), many=False)
        if got:
            self.sl.entries[i].song, self.sl_at = got[0], i
            self.save_setlist()

    async def pick_songs(self, e=None):
        got = await self.song_picker(tr("sl.add_songs"), many=True)
        if got:
            self.insert_songs(got)

    def insert_songs(self, songs: list[str]):
        """Right after the selected row, or at the end with none selected; the last one added is selected, so that the next
        ones go on from there."""
        at = self.sl_at + 1 if self.sl_at >= 0 else len(self.sl.entries)
        self.sl.entries[at:at] = [setlist.Entry(x) for x in songs]
        self.sl_at = at + len(songs) - 1
        self.save_setlist()

    async def song_picker(self, title: str, many: bool) -> list[str]:
        """Songs of the library, found by typing: several, in the order they are ticked, or one."""
        songs = library.sort_songs(list(self.tree.walk()))
        chosen: list[str] = []
        count = ft.Text("", size=13, color=ft.Colors.ON_SURFACE_VARIANT)
        results = ft.ListView(expand=True, spacing=0)

        def tick(rel: str, on: bool):
            if not many:
                chosen.clear()
            if on:
                chosen.append(rel)
            elif rel in chosen:
                chosen.remove(rel)
            fill()

        def fill(e=None):
            found = library.search(self.tree, search.value) if (search.value or "").strip() else songs
            found = library.sort_songs(found)
            results.controls = [ft.Checkbox(
                value=self.rel(s.path) in chosen, on_change=lambda ev, r=self.rel(s.path): tick(r, ev.control.value),
                label=" · ".join(x for x in (s.title, s.artist, pretty_chord(s.key) if s.key else "") if x)) for s in found[:100]]
            count.value = " · ".join([tr("sl.chosen", n=len(chosen))] + ([tr("sl.more", n=len(found) - 100)] if len(found) > 100 else []))
            self.page.update()
        search = ft.TextField(hint_text=tr("lib.search_hint"), dense=True, autofocus=True, on_change=fill)
        fill()
        choice = await self.ask(title, ft.Container(width=480, height=460, content=ft.Column(
            spacing=10, horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[search, results, count])),
                                [(tr("cancel"), None), (tr("sl.add") if many else tr("sl.relink"), "ok")])
        return chosen if choice == "ok" else []

    # ---- the sheet on the right
    def lay_out(self, e: setlist.Entry):
        """(path, text, semitones, options, what App.build returns) of an entry, for a thread: ready to be shown."""
        path = setlist.song_path(self.root, e)
        text = path.read_text(encoding="utf-8")
        semis = setlist.sheet_semis(library.read_info(path).key, e)                 # the sheet as read
        opts = {**self.settings.layout_options(), "evening_note": e.note}     # the note over the title (SPEC §8.2d)
        return path, text, semis, opts, self.build(text, semis, opts, path.parent)

    async def preview_song(self):
        self._sl_preview += 1
        ticket = self._sl_preview
        e = self.sl.entries[self.sl_at] if self.sl_at >= 0 else None
        if e is None and self.sl.entries:                    # nothing selected: say how to see a song
            self.sl_pages.controls = [ft.Container(padding=ft.Padding.all(24), content=ft.Text(
                tr("sl.pick_row"), color=ft.Colors.ON_SURFACE_VARIANT))]
        elif e is not None and e.brk:
            self.sl_pages.controls = [ft.Container(padding=ft.Padding.all(24), content=ft.Column(spacing=6, controls=[
                ft.Row(spacing=8, controls=[ic.icon("coffee", 22, ft.Colors.ON_SURFACE_VARIANT),
                                            ft.Text(tr("sl.break"), size=20, weight=ft.FontWeight.W_600)]),
                ft.Text(e.note or tr("sl.break_help"), color=ft.Colors.ON_SURFACE_VARIANT)]))]
        elif e is None or not setlist.song_path(self.root, e):
            self.sl_pages.controls = [ft.Container(padding=ft.Padding.all(24), content=ft.Text(
                tr("sl.missing_help") if e else tr("sl.empty"), color=ft.Colors.ON_SURFACE_VARIANT))]
        else:
            try:
                *_, (dl, _, _, _) = await asyncio.to_thread(self.lay_out, e)
                if ticket != self._sl_preview or self.screen != "setlist":
                    return
                pw, ph = dl.page_size
                scale = max(0.3, min(1.6, ((self.page.width or 1000) - LIST_W - 2 * 16 - 8) / pw))
                metrics = registry(self.settings.theme)
                self.sl_pages.controls = [ft.Row(alignment=ft.MainAxisAlignment.CENTER, controls=[ft.Container(
                    width=pw * scale, height=ph * scale, bgcolor=ft.Colors.WHITE,
                    shadow=ft.BoxShadow(blur_radius=8, color=ft.Colors.with_opacity(0.25, ft.Colors.BLACK)),
                    content=cv.Canvas(shapes=page_shapes(dl, n, metrics, scale), width=pw * scale, height=ph * scale))])
                    for n in range(len(dl.pages))]
            except Exception as err:                         # noqa: BLE001 — a song that cannot be drawn must not block the list
                report.remember(err)
                self.sl_pages.controls = [ft.Text(tr("ed.engine_error", err=err), color=pal.RED)]
        self.page.update()

    # ================================================================ live
    async def start_live(self, e=None):
        """Full screen from the selected song (or the first there is after it)."""
        places = [i for i, x in enumerate(self.sl.entries) if setlist.song_path(self.root, x)]
        lost = sum(not x.brk for x in self.sl.entries) - len(places)
        if not places:
            return
        if lost and await self.ask(tr("sl.start"), ft.Text(tr("sl.start_lost", n=lost)),
                                   [(tr("cancel"), None), (tr("sl.start"), "ok")]) != "ok":
            return
        self.live = Live(places, next((n for n, i in enumerate(places) if i >= self.sl_at), 0))
        with contextlib.suppress(Exception):                 # not on every system: the show goes on
            await self.wakelock.enable()
        await self.show_live(self.live.at, first=True)

    def live_strip(self) -> ft.Control:
        """Where we are and what comes next, above the sheet (never over it); a tap opens the list."""
        self.strip_text = ft.Text("", size=14, weight=ft.FontWeight.W_600, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
        return ft.Container(
            height=STRIP_H, bgcolor=BG, padding=ft.Padding.only(left=14, right=4), ink=True, tooltip=tr("sl.jump"),
            on_click=self.jump_live, content=ft.Row(vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("list-music", 18, COLOR), self.strip_text,
                self.turn_bar, self.view_bar, self.zoom_bar, ft.Container(width=4), ic.button("x", tr("sl.stop"), lambda e: self.set_fullscreen(False), size=18)]))

    def strip_label(self) -> str:
        live = self.live
        where = f"{live.at + 1}/{len(live.places)}"
        now = self.sl.entries[live.places[live.at]]
        song = self.sl_song(now)
        key = self.key_and_offset(song, now)
        if key:                                              # the song being played: its key, and the instrument's transposition
            where += f" · {key}"
        if live.at + 1 == len(live.places):
            return f"{where} · {tr('sl.last')}"
        e = self.sl.entries[live.places[live.at + 1]]
        song = self.sl_song(e)
        key = self.key_and_offset(song, e)
        pause = any(x.brk for x in self.sl.entries[live.places[live.at] + 1:live.places[live.at + 1]])
        return f"{where} · {tr('sl.next')}: " + (f"{tr('sl.break')} · " if pause else "") + \
            f"{song.title if song else Path(e.song).stem}" + (f" ({key})" if key else "")

    @staticmethod
    def key_and_offset(song: library.SongFile | None, e: setlist.Entry) -> str:
        """"A" or "A, instrument +1": the key of the evening and, when the sheet is read in another, the transposition to set
        on the instrument; "+2" alone for a song without a key."""
        key = setlist.played_key(song.key, e.key) if song else ""
        inst = setlist.instrument(song.key, e) if song else 0
        return pretty_chord(key) + (", " + tr("sl.inst_word", n=offset_label(inst)) if inst else "") if key else ""

    def prepare_live(self, n: int) -> asyncio.Task:
        """Lay out the n-th song in a thread (once)."""
        live = self.live
        if n not in live.ready:
            task = asyncio.ensure_future(asyncio.to_thread(self.lay_out, self.sl.entries[live.places[n]]))
            task.add_done_callback(lambda t: t.cancelled() or t.exception())       # reported when it is shown
            live.ready[n] = task
        return live.ready[n]

    async def show_live(self, n: int, last_page: bool = False, first: bool = False):
        live = self.live
        if live.busy:
            return                                           # a second press while the song arrives
        live.busy = True
        try:
            path, text, semis, opts, built = await self.prepare_live(n)
        except Exception as err:                             # noqa: BLE001 — stay on the song we are on
            report.remember(err)
            live.ready.pop(n, None)
            self.toast(tr("sl.song_failed", name=Path(self.sl.entries[live.places[n]].song).stem))
            if first:
                await self.end_live()
            return
        finally:
            live.busy = False
        if self.live is not live:
            return                                           # stopped meanwhile
        live.at = n
        self.open_live_song(path, text, semis, opts, built)
        self.current_page = len(self.dl.pages) - 1 if last_page else 0
        if first:
            self.screen = "editor"
            self.set_fullscreen(True)
        else:
            self.strip_text.value = self.strip_label()
            self.draw()
            await self.full_go(None, 1e9 if last_page and not self.single_mode() else 0)
        for k in [k for k in live.ready if abs(k - n) > 1]:
            del live.ready[k]
        for k in (n + 1, n - 1):                             # the next one is ready before it is needed
            if 0 <= k < len(live.places):
                self.prepare_live(k)
        if self.song_midi and (self.settings.midi_port or self.settings.midi_aliases):
            self.run(self.send_midi(auto=True), background=True)       # now that it is the song being played

    async def live_turn(self, d: int):
        """A page on or back; past the last page, the next song; before the first, the end of the previous one."""
        if not self.single_mode():                           # by portions, or continuous: first the rest of the song
            moved = await (self.full_portion(d) if self.page_mode() else self.continuous_step(d))
            if not moved and 0 <= self.live.at + d < len(self.live.places):
                await self.show_live(self.live.at + d, last_page=d < 0)
            return
        at = self.current_page + d
        if 0 <= at < len(self.dl.pages):
            self.current_page = at
            self.draw_single()
            self.page.update()
            await self.full_go(None, 0)
        elif 0 <= self.live.at + d < len(self.live.places):
            await self.show_live(self.live.at + d, last_page=d < 0)

    async def jump_live(self, e=None):
        """Another song of the setlist, without leaving the full screen."""
        live = self.live

        def go(n: int):
            self.page.pop_dialog()
            self.run(self.show_live(n))
        rows = []
        for n, i in enumerate(live.places):
            x = self.sl.entries[i]
            song = self.sl_song(x)
            key = self.key_and_offset(song, x)
            rows.append(ft.ListTile(
                title=ft.Text(f"{n + 1}. {song.title if song else Path(x.song).stem}",
                              weight=ft.FontWeight.W_700 if n == live.at else None),
                trailing=ft.Text(key) if key else None, dense=True, bgcolor=BG if n == live.at else None,
                on_click=lambda ev, n=n: go(n)))
        self.page.show_dialog(ft.AlertDialog(
            title=ft.Text(self.sl.name), content=ft.Container(width=420, height=460, content=ft.ListView(rows, spacing=0)),
            actions=[ft.TextButton(tr("close"), on_click=lambda ev: self.page.pop_dialog())]))

    async def end_live(self):
        """Back to the setlist, on the song that was playing."""
        live, self.live = self.live, None
        with contextlib.suppress(Exception):
            await self.wakelock.disable()
        self.show_setlist(self.sl, live.places[live.at])
