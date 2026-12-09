"""The windows that import songs from another program (SPEC §9, §9c, §9g). ImportDialog: a file chosen from the disk or a
pasted link. One of the two: filling one disables the other, clearing it enables both again. It says what it found, and
Import is enabled only when there is something to import. `IREAL` and `CHORDSHEET` describe the two imports.
XmlImportDialog: a MusicXML file to import, into a new song or the open one: its parts (the chords found by
themselves, the notes chosen), the bars, and a preview of what will be imported."""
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


class XmlImportDialog:
    """MusicXML import (SPEC §9g), for a new song and for bars put into the open one (Insert › MusicXML): the part with
    the chords, found by itself; a menu for the part whose notes are imported (or none: only the chords); the bars, from
    and to; for the open song, whether the bars become notes of the .chs or stay in the file ({musicxml} line); and a
    preview, the bars drawn as they will be. `await run()` returns a dict (notes: part number or None, bars: (first,
    last), mode: "notes" | "file"), or None if cancelled."""
    NONE = "none"
    PREVIEW_H = 360

    def __init__(self, page: ft.Page, file_name: str, root, infos: list, chords, default, *,
                 insert: bool = False, keep_file: bool = True):
        from modernsheet import musicxml_in
        self.page, self.fut = page, None
        self.root, self.infos, self.chords, self.file_name = root, infos, chords, file_name
        self.total = musicxml_in.measure_count(root)
        self.insert = insert
        self.width = max(360, min(760, (page.width or 900) - 80))
        self.preview_gen = 0
        melody = [p for p in infos if p.melody]
        opts = [ft.DropdownOption(key=self.NONE, text=tr("mxl.notes_none"))] + [
            ft.DropdownOption(key=str(p.index), text=tr("mxl.part_notes", name=p.name, n=p.notes) +
                              (tr("mxl.with_lyrics") if p.lyrics else "")) for p in melody]
        self.notes = ft.Dropdown(label=tr("mxl.notes"), options=opts, dense=True, width=360,
                                 value=str(default.index) if default else self.NONE,
                                 on_select=lambda e: self.refresh())
        said = tr("mxl.chords_in", name=chords.name, n=chords.chords) if chords else tr("mxl.no_chords")

        def bar_field(tip, value):
            return ft.TextField(value=str(value), dense=True, width=72, text_size=14, tooltip=tip,
                                text_align=ft.TextAlign.CENTER, keyboard_type=ft.KeyboardType.NUMBER,
                                on_change=lambda e: self.refresh())
        self.first = bar_field(tr("mxl.from"), 1)
        self.last = bar_field(tr("mxl.to"), max(self.total, 1))
        # Insert: the bars become notes of the song, or the file stays outside it ({musicxml} line)
        self.mode = ft.RadioGroup(value="notes", on_change=lambda e: self.refresh(), content=ft.Column(
            tight=True, spacing=0, controls=[
                ft.Radio(value="notes", label=tr("mxl.mode_notes")),
                ft.Radio(value="file", label=tr("mxl.mode_file"), disabled=not keep_file)]))
        self.status = ft.Text("", size=13)
        self.preview = ft.Column(spacing=8, scroll=ft.ScrollMode.AUTO,
                                 horizontal_alignment=ft.CrossAxisAlignment.CENTER)
        self.ok = ft.FilledButton(tr("wiz.insert" if insert else "import.ok"), on_click=lambda e: self.done(True))
        self.content = ft.Container(width=self.width, content=ft.Column(tight=True, spacing=12, scroll=ft.ScrollMode.AUTO, controls=[
            ft.Row([ic.icon("file-music", ic.SMALL + 2, ft.Colors.PRIMARY),
                    ft.Text(file_name, size=13, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)]),
            ft.Text(said, size=13, color=ft.Colors.GREEN_700 if chords else ft.Colors.ORANGE_800),
            ft.Row(wrap=True, spacing=12, run_spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                self.notes,
                ft.Row(tight=True, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ft.Text(tr("mxl.bars"), size=14), self.first, ft.Text("–"), self.last,
                    ft.Text(tr("mxl.of_bars", n=self.total), size=12, color=ft.Colors.BLUE_GREY_600)])]),
            *([self.mode] if insert else []),
            ft.Text(tr("mxl.help"), size=12, color=ft.Colors.BLUE_GREY_600),
            ft.Container(self.preview, height=self.PREVIEW_H, bgcolor=ft.Colors.BLUE_GREY_50, border_radius=8,
                         padding=8),
            self.status]))
        self.refresh(update=False)

    @property
    def part(self) -> int | None:
        return None if self.notes.value in (None, self.NONE) else int(self.notes.value)

    def bars(self) -> tuple[int, int] | None:
        """The range written in the two fields, or None if it is not a range of the file's bars."""
        try:
            a, b = int(self.first.value or ""), int(self.last.value or "")
        except ValueError:
            return None
        return (a, b) if 1 <= a <= b <= self.total else None

    def refresh(self, update: bool = True):
        bars = self.bars()
        empty = self.chords is None and self.part is None          # nothing to import
        keep_needs_notes = self.insert and self.mode.value == "file" and self.part is None
        self.first.error = self.last.error = None if bars else " "
        self.ok.disabled = empty or bars is None or keep_needs_notes
        self.status.value = (tr("mxl.nothing") if empty else tr("mxl.bad_bars", n=self.total) if bars is None
                             else tr("mxl.file_needs_notes") if keep_needs_notes else "")
        self.status.color = ft.Colors.RED_700
        if not self.ok.disabled:
            self.page.run_task(self.draw_preview, bars, self.part)
        if update:
            self.page.update()

    async def draw_preview(self, bars, part):
        """The bars as they will be imported, drawn by the engine (the song the import writes, laid out)."""
        from modernsheet import musicxml_in, parse
        from modernsheet.flet_view import page_shapes
        from modernsheet.fonts import registry
        from modernsheet.layout import layout_sheets
        import flet.canvas as cv
        self.preview_gen += 1
        gen = self.preview_gen
        notes = next((p for p in self.infos if p.index == part), None) if part else None

        def build():
            chs = musicxml_in.to_chs(self.root, self.chords, notes, Path(self.file_name).stem, bars).chs
            return layout_sheets(parse(chs))
        try:
            dl = await asyncio.to_thread(build)
        except Exception as err:                    # noqa: BLE001  a file the conversion cannot read
            if gen == self.preview_gen:
                self.preview.controls = [ft.Text(tr("mxl.preview_failed", err=err), size=12, color=ft.Colors.RED_700)]
                self.page.update()
            return
        if gen != self.preview_gen:                  # another change came meanwhile: its preview wins
            return
        pw, ph = dl.page_size
        scale = (self.width - 16 - 14) / pw
        metrics = registry("realbook")
        self.preview.controls = [
            ft.Container(cv.Canvas(shapes=page_shapes(dl, i, metrics, scale), width=pw * scale,
                                   height=ph * scale), bgcolor=ft.Colors.WHITE, width=pw * scale,
                         height=min(ph, ph - dl.bottoms.get(i, 0) + 14) * scale,
                         clip_behavior=ft.ClipBehavior.HARD_EDGE)
            for i in range(len(dl.pages))]
        self.page.update()

    def done(self, ok: bool):
        self.page.pop_dialog()
        if self.fut and not self.fut.done():
            self.fut.set_result({"notes": self.part, "bars": self.bars(), "mode": self.mode.value} if ok else None)

    async def run(self):
        self.fut = asyncio.get_running_loop().create_future()
        self.page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(tr("mxl.insert_title" if self.insert else "mxl.title")), content=self.content,
            actions=[ft.TextButton(tr("cancel"), on_click=lambda e: self.done(False)), self.ok]))
        return await self.fut
