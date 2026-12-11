"""The "Report a problem" window: what went wrong, in the user's words, and the technical data, shown before they leave
(report.py). If sending fails the text stays, and can be copied."""
from __future__ import annotations

import asyncio

import flet as ft

import palette as pal

from modernsheet import report
from modernsheet import ui_icons as ic
from modernsheet.i18n import tr


class ReportDialog:
    def __init__(self, page: ft.Page, clipboard: ft.Clipboard, info: str, song: str | None):
        self.page, self.clipboard, self.info, self.source = page, clipboard, info, song
        self.sending = False
        self.text = ft.TextField(label=tr("rep.text"), hint_text=tr("rep.hint"), multiline=True, min_lines=4, max_lines=8,
                                 max_length=report.MAX_TEXT, autofocus=True, on_change=lambda e: self.refresh())
        self.contact = ft.TextField(label=tr("rep.contact"), max_length=report.MAX_CONTACT, dense=True, counter="",
                                    keyboard_type=ft.KeyboardType.EMAIL, helper=tr("rep.contact_help"))
        self.song = ft.Checkbox(label=tr("rep.song"), value=False, visible=bool(song))
        self.status = ft.Text("" if report.service_url() else tr("rep.inactive"), size=13, color=pal.AMBER)
        self.ok = ft.FilledButton(tr("rep.send"), disabled=True, on_click=self.send)
        self.cancel = ft.TextButton(tr("cancel"), on_click=lambda e: self.page.pop_dialog())
        self.copy = ft.TextButton(tr("rep.copy"), icon=ic.icon("copy", ic.SMALL + 2, ft.Colors.PRIMARY), on_click=self.copy_all)
        self.content = ft.Container(width=480, content=ft.Column(
            tight=True, spacing=12, scroll=ft.ScrollMode.AUTO,
            horizontal_alignment=ft.CrossAxisAlignment.STRETCH, controls=[
                self.text, self.contact, self.song,
                ft.Text(tr("rep.data"), size=13, color=ft.Colors.ON_SURFACE_VARIANT),
                ft.Container(ft.Text(info, size=12, selectable=True), bgcolor=ft.Colors.OUTLINE_VARIANT, border_radius=6,
                             padding=ft.Padding.all(10), width=float("inf")),
                self.status]))

    def payload(self) -> dict:
        return report.payload(self.text.value or "", self.info, self.contact.value or "",
                              self.source if self.song.value else None)

    def refresh(self):
        self.ok.disabled = self.sending or not report.service_url() or not (self.text.value or "").strip()
        self.cancel.disabled = self.sending
        self.page.update()

    def say(self, text: str, color=pal.RED):
        self.status.value, self.status.color = text, color

    async def copy_all(self, e=None):
        await self.clipboard.set(report.as_text(self.payload()))
        self.say(tr("rep.copied"), pal.GREEN)
        self.page.update()

    async def send(self, e=None):
        if self.sending:
            return
        self.sending = True
        self.say(tr("rep.sending"), ft.Colors.ON_SURFACE_VARIANT)
        self.refresh()
        try:
            number = await asyncio.to_thread(report.send, self.payload())
        except report.SendError as err:
            self.sending = False
            self.say(tr(f"rep.failed_{err.kind}"))
            self.refresh()
            return
        self.page.pop_dialog()
        self.page.show_dialog(ft.SnackBar(ft.Text(tr("rep.sent", n=number))))

    def open(self):
        self.page.show_dialog(ft.AlertDialog(modal=True, title=ft.Text(tr("rep.title")), content=self.content,
                                             actions=[self.copy, self.cancel, self.ok]))
