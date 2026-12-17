"""What the ⋮ menus of the library do to songs and folders (SPEC §8.2): rename, move, delete, add to a setlist. A part of
main.App, with the dialogs; the files themselves are changed by library.py and setlist.py. The setlists follow a renamed or
moved song, and deleting says which of them use it."""
from __future__ import annotations

import asyncio
import contextlib
import time
from pathlib import Path

import flet as ft

from modernsheet import library, setlist
from modernsheet import ui_icons as ic
from modernsheet.i18n import tr, tr_count


MENU_MAX = 60                    # seconds a menu may hold a redrawing back


class FileOps:
    _menu_open: float | None = None          # when the menu now open was opened

    def song_menu(self, path: Path, title: str, color: str | None = ic.COLOR) -> ft.Control:
        """⋮ on a song of the library (the examples have none: they are read only)."""
        def item(icon: str, key: str, action, icon_color=ic.COLOR) -> ft.PopupMenuItem:
            return ft.PopupMenuItem(content=ft.Text(tr(key)), icon=ic.icon(icon, ic.SMALL + 2, icon_color),
                                    on_click=lambda e: self.run(action(path, title)))
        return self.watch_menu(ft.PopupMenuButton(icon=ic.icon("ellipsis-vertical", color=color), tooltip=tr("lib.song_actions"), items=[
            item("list-music", "sl.add_to", self.add_to_setlist),
            item("pencil-line", "lib.rename", self.rename_song), item("folder-input", "lib.move", self.move_song),
            ft.PopupMenuItem(), item("trash-2", "ed.delete", self.delete_file, ft.Colors.ERROR)]))

    # ---- a menu open in the library: what it belongs to must not be drawn again under it (by a sync)
    def watch_menu(self, menu: ft.PopupMenuButton) -> ft.PopupMenuButton:
        def opened(e):
            self._menu_open = time.monotonic()

        def closed(e):
            self._menu_open = None
        menu.on_open, menu.on_cancel, menu.on_select = opened, closed, closed
        return menu

    async def menu_closed(self):
        """Wait for the open menu, if any, and for the click it may have ended with; a minute at most."""
        if self._menu_open is None:
            return
        while self._menu_open is not None and time.monotonic() - self._menu_open < MENU_MAX:
            await asyncio.sleep(0.1)
        self._menu_open = None
        await asyncio.sleep(0.3)

    # ---- helpers
    def rel(self, path: Path) -> str:
        return path.relative_to(self.root).as_posix()

    def setlist_warning(self, rels: list[str], key: str) -> list[ft.Control]:
        """The line that says which setlists use these songs (nothing if none does)."""
        names = setlist.using(self.root, rels)
        return [ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.START, controls=[
            ic.icon("list-music", ic.SMALL + 2, ft.Colors.ERROR),
            ft.Text(tr(key, names=", ".join(names)), weight=ft.FontWeight.W_600, expand=True)])] if names else []

    @contextlib.asynccontextmanager
    async def files_moving(self):
        """The sync paused while files move (delete, rename, move): none starts, and a running one is stopped after
        the file in hand (its progress is saved, so the sync started right after the operation goes on from there;
        waiting for it to end took minutes on a big library). Yields False if it does not stop (about a minute)."""
        self._renaming = True
        try:
            if self._syncing and getattr(self, "_running_syncer", None) is not None:
                self._running_syncer.stop.set()
            for _ in range(300):
                if not self._syncing:
                    break
                await asyncio.sleep(0.2)
            yield not self._syncing
        finally:
            self._renaming = False

    async def relocate(self, path: Path, work) -> bool:
        """Rename or move a song with `work()` (a library.RenameResult) and show the result: the open song stays open."""
        open_here = self.screen == "editor" and self.path == path
        if open_here and not await self.confirm_discard():
            return False
        async with self.files_moving() as free:
            if not free:
                self.toast(tr("lib.rename_busy"))
                return False
            try:
                result = await asyncio.to_thread(work)
            except ValueError:
                self.toast(tr("lib.song_name_used"))
                return False
            except (OSError, UnicodeDecodeError) as err:
                self.toast(tr("lib.rename_failed", err=err))
                return False
        if open_here:
            self.text = self.saved_text           # the changes were saved or given up above: do not ask again
            self.open_song(result.path)
        else:
            self.rescan()
        self.toast(tr("lib.song_now", where=self.place_label(result.path)) +
                   (tr("lib.setlists_followed", names=", ".join(result.setlists)) if result.setlists else ""))
        self.run(self.sync_now())
        return True

    # ---- songs
    async def rename_song(self, path: Path, title: str = ""):
        """Title and file name together: the file name follows the title until it is changed by hand."""
        title = library.read_title(path)
        name = ft.TextField(label=tr("ed.file_name"), value=path.stem, suffix=ft.Text(library.EXT))
        follows = [library.safe_filename(title) == path.stem]

        def typed(e):
            if follows[0]:
                name.value = library.safe_filename(field.value) if field.value.strip() else ""
                name.update()
        field = ft.TextField(label=tr("sort.title"), value=title, autofocus=True, on_change=typed)
        name.on_change = lambda e: follows.__setitem__(0, False)
        if await self.ask(tr("lib.rename_title", name=title), ft.Column(tight=True, spacing=12, controls=[field, name]),
                          [(tr("cancel"), None), (tr("lib.rename"), "ok")]) == "ok":
            await self.relocate(path, lambda: library.rename_song(path, field.value or "", name.value or "", self.root))

    async def move_song(self, path: Path, title: str = ""):
        """Choose a folder of the library, or a new one inside it. The MusicXML files stay where they are."""
        folders, todo = [], [self.tree]
        while todo:
            f = todo.pop(0)
            folders.append(f.path)
            todo = [x for x in f.folders if not self.only_setlists(x)] + todo
        choice = ft.RadioGroup(value=str(path.parent), content=ft.Column(
            spacing=0, controls=[ft.Radio(value=str(f), label=self.place_label(f)) for f in folders]))
        new = ft.TextField(label=tr("lib.move_new"), dense=True)
        content = ft.Container(width=420, content=ft.Column(tight=True, spacing=12, controls=[
            ft.Container(height=min(320, 48 * len(folders)), content=ft.Column([choice], scroll=ft.ScrollMode.AUTO)), new]))
        if await self.ask(tr("lib.move_title", name=title or path.stem), content,
                          [(tr("cancel"), None), (tr("lib.move"), "ok")]) != "ok":
            return
        folder = Path(choice.value)
        if (new.value or "").strip():
            folder = library.new_folder_path(folder, new.value.strip())
            try:
                folder.mkdir()
            except OSError as err:
                self.toast(tr("lib.folder_failed", err=err))
                return
        if folder != path.parent:
            await self.relocate(path, lambda: library.move_song(path, folder, self.root))

    async def add_to_setlist(self, path: Path, title: str = ""):
        """At the end of one of the setlists, or of a new one."""
        lists = setlist.load_all(self.root)
        new = ft.TextField(label=tr("sl.new_name"), dense=True, autofocus=not lists)
        choice = ft.RadioGroup(value="0" if lists else None, content=ft.Column(
            spacing=0, controls=[ft.Radio(value=str(i), label=setlist.label(self.root, s)) for i, s in enumerate(lists)]))
        content = ft.Container(width=380, content=ft.Column(tight=True, spacing=12, controls=[
            *([ft.Container(height=min(280, 48 * len(lists)), content=ft.Column([choice], scroll=ft.ScrollMode.AUTO))]
              if lists else []), new]))
        if await self.ask(tr("sl.add_to"), content, [(tr("cancel"), None), (tr("sl.add"), "ok")]) != "ok":
            return
        name = (new.value or "").strip()
        if not name and choice.value is None:
            return
        try:
            s = setlist.create(self.root, name) if name else setlist.load(lists[int(choice.value)].path)
            s.entries.append(setlist.Entry(self.rel(path)))
            setlist.save(s)
        except (OSError, UnicodeDecodeError) as err:
            self.toast(tr("sl.failed", err=err))
            return
        if self.screen == "library":
            self.draw_library()
        self.toast(tr("sl.added", name=s.name))
        self.run(self.sync_now())

    # ---- folders
    async def delete_folder(self, path: Path):
        """Delete a folder of the library with all it holds, after saying what that is."""
        songs = [p for p in path.rglob("*" + library.EXT) if not any(x.startswith(".") for x in p.relative_to(path).parts)]
        others = sum(1 for p in path.rglob("*") if p.is_file() and not p.name.startswith(".")) - len(songs)
        synced = self.sync_state() is not None
        lines: list[ft.Control] = [ft.Text(tr("lib.delete_folder_text", songs=tr_count(len(songs), "songs"), others=others))]
        lines += [ft.Text("•  " + self.rel(p), size=13) for p in songs[:8]]
        if len(songs) > 8:
            lines.append(ft.Text("•  …", size=13))
        lines += self.setlist_warning([self.rel(p) for p in songs], "lib.folder_in_setlists")
        refs = library.outside_refs(self.root, path)
        if refs:
            lines.append(ft.Text(tr("lib.delete_folder_refs", n=len({s for s, _ in refs}))))
        lines.append(ft.Text(tr("ed.delete_synced") if synced else tr("ed.delete_final")))
        if await self.ask(tr("lib.delete_folder_title", name=path.name),
                          ft.Column(lines, tight=True, spacing=6, scroll=ft.ScrollMode.AUTO),
                          [(tr("cancel"), None), (tr("ed.delete_confirm"), "delete")], danger=True) != "delete":
            return
        async with self.files_moving() as free:
            if not free:
                self.toast(tr("lib.rename_busy"))
                return
            try:
                await asyncio.to_thread(library.delete_folder, path, self.root, self.sync_state() / "trash" if synced else None)
            except (OSError, ValueError) as err:
                self.toast(tr("ed.delete_failed", err=err))
                return
            syncer = self.syncer() if synced else None
            if syncer is not None and path.is_relative_to(syncer.local):
                # the whole folder on the remote in one go, while the sync is paused (Syncer.delete_folder);
                # if that is not safe or not possible, the next sync deletes its files one by one, as before
                await asyncio.to_thread(syncer.delete_folder, path.relative_to(syncer.local).as_posix())
        if self.cwd and self.cwd.is_relative_to(path):
            self.cwd = path.parent
        self.rescan()
        self.toast(tr("ed.deleted", name=path.name))
        self.run(self.sync_now())
