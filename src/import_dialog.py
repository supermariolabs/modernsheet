"""The windows that import songs from another program (SPEC §9, §9c, §9g). ImportDialog: a file chosen from the disk or a
pasted link. One of the two: filling one disables the other, clearing it enables both again. It says what it found, and
Import is enabled only when there is something to import. `IREAL` and `CHORDSHEET` describe the two imports.
PartsDialog: the parts of a MusicXML file to import (the chords found by themselves, the notes chosen)."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import flet as ft

from modernsheet import chordsheet_com, ireal
from modernsheet import ui_icons as ic
from modernsheet.i18n import tr


@dataclass(frozen=True)
class Source:
    """One import: texts (i18n keys under `key`), file types and how to check what was given."""
    key: str                                     # ireal | csm: "<key>.title", ".help", ".choose"
    extensions: tuple[str, ...]
    hint: str                                    # an example of link
    check: Callable[[str, bool], tuple[bool, str]]      # (text, is it a link) → (can be imported, what to say)


def check_ireal(text: str, is_link: bool) -> tuple[bool, str]:
    tunes = ireal.read(text)
    if not tunes:
        return False, tr("ireal.none")
    if len(tunes) == 1:
        return True, tr("ireal.found_one", title=tunes[0].title)
    return True, tr("ireal.found", n=len(tunes), name=tunes[0].playlist or "iReal Pro")


def check_chordsheet(text: str, is_link: bool) -> tuple[bool, str]:
    """A link is only recognised here: the sheet is read from the site when the user presses Import."""
    if is_link:
        code = chordsheet_com.public_code(text)
        return bool(code), tr("csm.link_ok", code=code) if code else tr("csm.link_bad")
    n = chordsheet_com.bar_count(text)
    return n > 0, tr("csm.found", n=n) if n else tr("csm.none")


IREAL = Source("ireal", ("html", "htm"), "irealb://…", check_ireal)
CHORDSHEET = Source("csm", ("txt",), "https://www.chordsheet.com/public/…", check_chordsheet)


@dataclass
class Picked:
    text: str                                    # the content of the file, or the link
    file_name: str | None                        # None: it is a link


class ImportDialog:
    """`await run()` returns what to import, or None if cancelled."""

    def __init__(self, page: ft.Page, picker: ft.FilePicker, source: Source):
        self.page, self.picker, self.source = page, picker, source
        self.file_text: str | None = None
        self.fut: asyncio.Future | None = None
        self.choose = ft.OutlinedButton(tr(f"{source.key}.choose"), on_click=self.pick,
                                        icon=ic.icon("file-text", ic.SMALL + 2, ft.Colors.PRIMARY))
        self.file_name = ft.Text("", size=13, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
        self.file_clear = ic.button("x", tr("import.clear"), self.clear_file, size=ic.SMALL + 2, visible=False)
        self.link = ft.TextField(label=tr("import.link"), hint_text=source.hint, multiline=True, min_lines=3, max_lines=5,
                                 autocorrect=False, enable_suggestions=False, on_change=lambda e: self.refresh())
        self.link_clear = ic.button("x", tr("import.clear"), self.clear_link, size=ic.SMALL + 2, visible=False)
        self.status = ft.Text("", size=13)
        self.ok = ft.FilledButton(tr("import.ok"), disabled=True, on_click=lambda e: self.done(True))
        self.content = ft.Container(width=480, content=ft.Column(tight=True, spacing=12, controls=[
            ft.Text(tr(f"{source.key}.help"), size=13, color=ft.Colors.BLUE_GREY_700),
            ft.Row([self.choose, self.file_name, self.file_clear]),
            ft.Row([ft.Container(ft.Divider(), expand=True),
                    ft.Text(tr("import.or"), size=12, color=ft.Colors.BLUE_GREY_600),
                    ft.Container(ft.Divider(), expand=True)]),
            ft.Row([ft.Container(self.link, expand=True), self.link_clear]),
            self.status]))

    @property
    def picked(self) -> Picked:
        if self.file_text is not None:
            return Picked(self.file_text, self.file_name.value)
        return Picked((self.link.value or "").strip(), None)

    def refresh(self):
        by_file, by_link = self.file_text is not None, bool((self.link.value or "").strip())
        self.link.disabled = by_file
        self.choose.disabled = by_link
        self.choose.icon.color = ft.Colors.PRIMARY if not by_link else ft.Colors.BLUE_GREY_300
        self.file_clear.visible, self.link_clear.visible = by_file, by_link
        good, says = self.source.check(self.picked.text, by_link) if by_file or by_link else (False, "")
        self.status.value = says
        self.status.color = ft.Colors.GREEN_700 if good else ft.Colors.RED_700
        self.ok.disabled = not good
        self.page.update()

    async def pick(self, e=None):
        files = await self.picker.pick_files(dialog_title=tr(f"{self.source.key}.choose"), with_data=True,
                                             allowed_extensions=list(self.source.extensions))
        if files:
            f = files[0]
            try:
                data = Path(f.path).read_bytes() if f.path and Path(f.path).exists() else f.bytes or b""
            except OSError:
                data = b""                       # nothing found: the status says so
            self.set_file(f.name, data.decode("utf-8-sig", "replace"))

    def set_file(self, name: str, text: str):
        self.file_name.value, self.file_text = name, text
        self.refresh()

    def clear_file(self, e=None):
        self.file_name.value, self.file_text = "", None
        self.refresh()

    def clear_link(self, e=None):
        self.link.value = ""
        self.refresh()

    def done(self, ok: bool):
        self.page.pop_dialog()
        if self.fut and not self.fut.done():
            self.fut.set_result(self.picked if ok else None)

    async def run(self) -> Picked | None:
        self.fut = asyncio.get_running_loop().create_future()
        self.page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(tr(f"{self.source.key}.title")), content=self.content,
            actions=[ft.TextButton(tr("cancel"), on_click=lambda e: self.done(False)), self.ok]))
        return await self.fut


class PartsDialog:
    """MusicXML import (SPEC §9g): the part with the chords, found by itself, and a menu for the part whose notes are
    imported (or none: only the chords). `await run()` returns ("ok", part number or None), or None if cancelled."""
    NONE = "none"

    def __init__(self, page: ft.Page, file_name: str, infos: list, chords, default):
        self.page, self.fut = page, None
        self.chords = chords
        melody = [p for p in infos if p.melody]
        opts = [ft.DropdownOption(key=self.NONE, text=tr("mxl.notes_none"))] + [
            ft.DropdownOption(key=str(p.index), text=tr("mxl.part_notes", name=p.name, n=p.notes) +
                              (tr("mxl.with_lyrics") if p.lyrics else "")) for p in melody]
        self.notes = ft.Dropdown(label=tr("mxl.notes"), options=opts, dense=True, width=440,
                                 value=str(default.index) if default else self.NONE,
                                 on_select=lambda e: self.refresh())
        said = tr("mxl.chords_in", name=chords.name, n=chords.chords) if chords else tr("mxl.no_chords")
        self.status = ft.Text("", size=13)
        self.ok = ft.FilledButton(tr("import.ok"), on_click=lambda e: self.done(True))
        self.content = ft.Container(width=480, content=ft.Column(tight=True, spacing=14, controls=[
            ft.Row([ic.icon("file-music", ic.SMALL + 2, ft.Colors.PRIMARY),
                    ft.Text(file_name, size=13, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)]),
            ft.Text(said, size=13, color=ft.Colors.GREEN_700 if chords else ft.Colors.ORANGE_800),
            self.notes,
            ft.Text(tr("mxl.help"), size=12, color=ft.Colors.BLUE_GREY_600),
            self.status]))
        self.refresh(update=False)

    @property
    def part(self) -> int | None:
        return None if self.notes.value in (None, self.NONE) else int(self.notes.value)

    def refresh(self, update: bool = True):
        empty = self.chords is None and self.part is None          # nothing to import
        self.ok.disabled = empty
        self.status.value = tr("mxl.nothing") if empty else ""
        self.status.color = ft.Colors.RED_700
        if update:
            self.page.update()

    def done(self, ok: bool):
        self.page.pop_dialog()
        if self.fut and not self.fut.done():
            self.fut.set_result(("ok", self.part) if ok else None)

    async def run(self):
        self.fut = asyncio.get_running_loop().create_future()
        self.page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(tr("mxl.title")), content=self.content,
            actions=[ft.TextButton(tr("cancel"), on_click=lambda e: self.done(False)), self.ok]))
        return await self.fut
