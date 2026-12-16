"""The windows that import songs (SPEC §9, §9c, §9g). ImportDialog: the one import window of the library, a file chosen
from the disk or a pasted link, converted into a .chs or (External file) copied as it is with a .chs citing it; what_is
says what a file or a link is.
XmlImportDialog: a MusicXML file to import, into a new song or the open one: its parts (the chords found by
themselves, the notes chosen), the bars, and a preview of what will be imported."""
from __future__ import annotations

import asyncio
from dataclasses import dataclass
from pathlib import Path

import flet as ft

import palette as pal

from modernsheet import chordpro, chords_over, chordsheet_com, ireal, library, link_import, musicxml_in, pdf_source
from modernsheet import ui_icons as ic
from modernsheet.i18n import tr


TEXT_TYPES = ("txt", *chordpro.EXTENSIONS)
FILE_TYPES = ("chs", "zip", *TEXT_TYPES, *musicxml_in.EXTENSIONS, "html", "htm", "pdf")     # what the window takes


@dataclass
class Found:
    """What a file or a link is, for the import window (SPEC §9): how it is imported and what to say."""
    kind: str               # chs | zip | musicxml | ireal | chordsheet | chordpro | chords | pdf | pdf_chs (a Modern
    #                         Sheet PDF, its .chs attached) | text | "" (nothing)
    says: str               # what the window says about it
    convert: bool = True    # it can be converted into a .chs
    external: bool = False  # it can be imported as an external file instead (copied as it is, {ext})
    importer: link_import.LinkImporter | None = None     # a link: the importer that takes it (kind "link")


def what_is(name: str | None, data: bytes | str, link_importers: list | None = None) -> Found:
    """What the file `name` with `data`, or (name None) the pasted link `data`, is. A text file (.txt or ChordPro) can
    always be imported as an external file too; a PDF, or a text that is none of the known ones, only so. A link is
    taken by the first of `link_importers` that knows it (link_import.for_link; default: the built-in ones)."""
    if name is None:
        link = data.strip() if isinstance(data, str) else ""
        if not link:
            return Found("", "", convert=False)
        found = link_import.for_link(link, link_import.link_importers() if link_importers is None else link_importers)
        if found:
            return Found("link", found[1], importer=found[0])
        return Found("", tr("imp.link_bad"), convert=False)
    ext = Path(name).suffix.lower().lstrip(".")
    raw = data.encode() if isinstance(data, str) else data
    if ext == "pdf":                        # a Modern Sheet PDF: its .chs is the song (SPEC §9), or the PDF as it is
        if pdf_source.attached(raw) is not None:
            return Found("pdf_chs", tr("imp.pdf_chs"), external=True)
        return Found("pdf", tr("imp.pdf"), convert=False, external=True)
    if ext == "chs":
        return Found("chs", tr("imp.chs"))
    if ext == "zip":
        return Found("zip", tr("imp.zip"))
    if ext in musicxml_in.EXTENSIONS:
        return Found("musicxml", tr("imp.musicxml"))
    if ext in ("html", "htm"):
        tunes = ireal.read(raw.decode("utf-8", "replace"))
        if not tunes:
            return Found("", tr("ireal.none"), convert=False)
        return Found("ireal", tr("ireal.found_one", title=tunes[0].title) if len(tunes) == 1 else
                     tr("ireal.found", n=len(tunes), name=tunes[0].playlist or "iReal Pro"))
    text = chordpro.decode(raw)
    if ext in chordpro.EXTENSIONS:          # a ChordPro file by its name (as an external file: copied as a .txt)
        return Found("chordpro", tr("imp.chordpro"), external=True)
    kind = library.text_kind(text)
    if kind == "chordsheet":
        return Found("chordsheet", tr("csm.found", n=chordsheet_com.bar_count(text)), external=True)
    if kind == "chordpro":
        return Found("chordpro", tr("imp.chordpro"), external=True)
    if chords_over.looks_like(text):
        return Found("chords", tr("imp.chords"), external=True)
    return Found("text", tr("imp.text"), convert=False, external=bool(text.strip()))


@dataclass
class Picked:
    kind: str                                    # as Found.kind
    name: str | None                             # the file's name; None: a link
    data: bytes                                  # the file's bytes, or the link
    src: Path | None = None                      # the file on disk, if the picker gave it (its folder: MusicXML…)
    external: bool = False                       # import it as an external file ({ext}), not converted
    importer: link_import.LinkImporter | None = None   # a link: the importer that takes it

    @property
    def text(self) -> str:
        return chordpro.decode(self.data) if self.name is not None else self.data.decode()


class ImportDialog:
    """Import (SPEC §9): one window for every kind of import. A file chosen from the disk (.chs, .zip, ChordPro, .txt,
    MusicXML, iReal Pro's HTML page, PDF) or a pasted link (iReal Pro, chordsheet.com): one of the two, filling one
    disables the other. It says what it found; **External file** imports the file as it is, copied into the library
    with a .chs that cites it ({ext}), instead of converting it: for a text file it can be chosen, a PDF or a text of no
    known kind is imported only so. Import is enabled only when there is something to import.
    `await run()` returns the Picked, or None if cancelled."""

    def __init__(self, page: ft.Page, picker: ft.FilePicker, link_importers: list | None = None):
        self.page, self.picker = page, picker
        self.link_importers = link_import.link_importers() if link_importers is None else link_importers
        self.file: tuple[str, bytes, Path | None] | None = None
        self.found = Found("", "", convert=False)
        self.fut: asyncio.Future | None = None
        self.choose = ft.OutlinedButton(tr("imp.choose"), on_click=self.pick,
                                        icon=ic.icon("file-text", ic.SMALL + 2, ft.Colors.PRIMARY))
        self.file_name = ft.Text("", size=13, expand=True, max_lines=1, overflow=ft.TextOverflow.ELLIPSIS)
        self.file_clear = ic.button("x", tr("import.clear"), self.clear_file, size=ic.SMALL + 2, visible=False)
        self.link = ft.TextField(label=tr("import.link"), hint_text="irealb://…  ·  https://…",
                                 multiline=True, min_lines=2, max_lines=5, autocorrect=False, enable_suggestions=False,
                                 on_change=lambda e: self.refresh())
        self.link_clear = ic.button("x", tr("import.clear"), self.clear_link, size=ic.SMALL + 2, visible=False)
        self.status = ft.Text("", size=13)
        self.external = ft.Checkbox(label=tr("imp.external"), value=False, disabled=True,
                                    on_change=lambda e: self.refresh())
        self.external_help = ft.Text(tr("imp.external_help"), size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.ok = ft.FilledButton(tr("import.ok"), disabled=True, on_click=lambda e: self.done(True))
        self.content = ft.Container(width=500, content=ft.Column(tight=True, spacing=12, controls=[
            ft.Text(tr("imp.help"), size=13, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Row([self.choose, self.file_name, self.file_clear]),
            ft.Row([ft.Container(ft.Divider(), expand=True),
                    ft.Text(tr("import.or"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
                    ft.Container(ft.Divider(), expand=True)]),
            ft.Row([ft.Container(self.link, expand=True), self.link_clear]),
            self.status,
            ft.Column(tight=True, spacing=0, controls=[self.external, self.external_help])]))

    @property
    def picked(self) -> Picked:
        if self.file is not None:
            name, data, src = self.file
            if self.found.kind == "pdf_chs" and not self.external.value:     # the song in it, tagged "pdf"
                chs = pdf_source.tagged(pdf_source.attached(data) or "")
                return Picked("chs", pdf_source.song_name(chs, Path(name).stem), chs.encode("utf-8"))
            return Picked(self.found.kind, name, data, src, external=bool(self.external.value))
        return Picked(self.found.kind, None, (self.link.value or "").strip().encode(), importer=self.found.importer)

    def refresh(self):
        by_file, by_link = self.file is not None, bool((self.link.value or "").strip())
        self.link.disabled = by_file
        self.choose.disabled = by_link
        self.choose.icon.color = ft.Colors.PRIMARY if not by_link else ft.Colors.OUTLINE
        self.file_clear.visible, self.link_clear.visible = by_file, by_link
        if by_file:
            self.found = what_is(self.file[0], self.file[1])
        elif by_link:
            self.found = what_is(None, self.link.value or "", self.link_importers)
        else:
            self.found = Found("", "", convert=False)
        f = self.found
        # External file: a choice for a text that can also be converted; forced for one that cannot (a PDF)
        if not f.external:
            self.external.value = False
        elif not f.convert:
            self.external.value = True
        self.external.disabled = not (f.external and f.convert)
        self.status.value = f.says
        good = f.convert or bool(self.external.value)
        self.status.color = pal.GREEN if good else pal.RED
        self.ok.disabled = not (f.kind and good)
        self.page.update()

    async def pick(self, e=None):
        files = await self.picker.pick_files(dialog_title=tr("imp.choose"), with_data=True,
                                             allowed_extensions=list(FILE_TYPES))
        if files:
            f = files[0]
            src = Path(f.path) if f.path and Path(f.path).exists() else None
            try:
                data = src.read_bytes() if src else f.bytes or b""
            except OSError:
                data = b""                       # nothing found: the status says so
            self.set_file(f.name, data, src)

    def set_file(self, name: str, data: bytes | str, src: Path | None = None):
        self.file = (name, data.encode() if isinstance(data, str) else data, src)
        self.file_name.value = name
        self.external.value = False                  # each file starts unticked (a PDF ticks it again, refresh)
        self.refresh()

    def clear_file(self, e=None):
        self.file_name.value, self.file = "", None
        self.refresh()

    def clear_link(self, e=None):
        self.link.value = ""
        self.refresh()

    def done(self, ok: bool):
        if ok and self.found.kind == "pdf_chs" and self.external.value:
            self.page.run_task(self.ask_editable)
            return
        self.page.pop_dialog()
        if self.fut and not self.fut.done():
            self.fut.set_result(self.picked if ok else None)

    async def ask_editable(self):
        """A Modern Sheet PDF to import as an external file: one more window says it is a song and asks whether to
        import it as one, the suggested answer (SPEC §9); no, the PDF as it is."""
        self.page.pop_dialog()
        answer = asyncio.get_running_loop().create_future()

        def say(yes: bool):
            self.page.pop_dialog()
            if not answer.done():
                answer.set_result(yes)
        self.page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(tr("imp.ms_title")), content=ft.Text(tr("imp.ms_ask")),
            actions=[ft.TextButton(tr("imp.ms_no"), on_click=lambda e: say(False)),
                     ft.FilledButton(tr("imp.ms_yes"), autofocus=True, on_click=lambda e: say(True))]))
        if await answer:
            self.external.value = False
        if self.fut and not self.fut.done():
            self.fut.set_result(self.picked)

    async def run(self) -> Picked | None:
        self.fut = asyncio.get_running_loop().create_future()
        self.page.show_dialog(ft.AlertDialog(
            modal=True, title=ft.Text(tr("imp.title")), content=self.content,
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
            ft.Text(said, size=13, color=pal.GREEN if chords else pal.AMBER),
            ft.Row(wrap=True, spacing=12, run_spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                self.notes,
                ft.Row(tight=True, spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ft.Text(tr("mxl.bars"), size=14), self.first, ft.Text("–"), self.last,
                    ft.Text(tr("mxl.of_bars", n=self.total), size=12, color=ft.Colors.ON_SURFACE_VARIANT)])]),
            *([self.mode] if insert else []),
            ft.Text(tr("mxl.help"), size=12, color=ft.Colors.ON_SURFACE_VARIANT),
            ft.Container(self.preview, height=self.PREVIEW_H, bgcolor=ft.Colors.OUTLINE_VARIANT, border_radius=8,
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
        self.status.color = pal.RED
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
                self.preview.controls = [ft.Text(tr("mxl.preview_failed", err=err), size=12, color=pal.RED)]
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
