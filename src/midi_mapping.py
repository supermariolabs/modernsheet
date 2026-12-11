"""The window that makes or changes a MIDI mapping of the note editor (SPEC §2.12c, midi_map.py): a name and,
for every button of the note editor's palette except the notes, the MIDI event that presses it. Tap a button
("MIDI learn") and play the pad, button or knob: it gets that event; the X takes it away."""
from __future__ import annotations

import asyncio
import threading

import flet as ft

import palette as pal

from modernsheet import midi_in, midi_map, midi_out
from modernsheet import ui_icons as ic
from modernsheet.i18n import tr
from note_editor import SELECT, TOOL_BORDER, action_look, double_dot, editor_actions, event_text, tool, tool_group

LEARN = pal.AMBER                 # the button waiting for a MIDI event
MON_BG, MON_FG, MON_DIM, MON_ACCENT = "#2B2F36", "#ECEFF4", "#9AA3B2", "#7FB8FF"   # the MIDI monitor


def action_name(action: str) -> str:
    """A short name of an action, for the monitor: "Durata 1/8", "Accordo", "Sciogli gruppo"…"""
    if action.startswith("fig"):
        f = int(action[3:])
        return tr("map.fig", f="1" if f == 1 else f"1/{f}")
    return action_look(action)[0].split(" (")[0].split(":")[0]


class MappingDialog:
    """`await run()` returns (name, mapping) or None if cancelled."""

    NONE = "∅"

    def __init__(self, page: ft.Page, name: str, mapping: dict[str, str], taken: list[str], input_name: str | None):
        self.page = page
        self.original = (name, dict(mapping))
        self.mapping = dict(mapping)
        self.taken = [t.casefold() for t in taken if t != name]
        self.input = input_name
        self.learning: str | None = None
        self.lock = threading.Lock()
        self.latest = self.learn_ev = None
        self.flush_due = False
        self.listener = None
        self.loop: asyncio.AbstractEventLoop | None = None
        self.fut: asyncio.Future | None = None
        # the name field as tall as the device menu next to it (whose box is taller: the arrow of the menu)
        self.name = ft.TextField(value=name, label=tr("map.name"), dense=True, width=260, text_size=13,
                                 content_padding=ft.Padding.symmetric(horizontal=12, vertical=18),
                                 on_change=lambda e: self.check_name())
        self.input_dd = ft.Dropdown(dense=True, width=260, text_size=13, label=tr("ned.midi_in"),
                                    on_select=lambda e: self.choose_input(e.control.value))
        self.status = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT)
        self.cells: dict[str, tuple[ft.Container, ft.Text, ft.Text, ft.Control]] = {}
        # MIDI monitor: the last event received, to see what a pad, button or knob sends (debug)
        # (inverted colours, like a console: light text on dark grey, apart from the rest of the window)
        self.mon_event = ft.Text(tr("map.mon_none"), size=15, weight=ft.FontWeight.W_600, color=MON_DIM)
        self.mon_detail = ft.Text("", size=11, color=MON_DIM, font_family="ChsMono")
        self.mon_action = ft.Text("", size=11, color=MON_ACCENT)

    # ---- the MIDI input used to learn
    def fill_inputs(self):
        names = midi_in.inputs()
        opts = [ft.DropdownOption(key=self.NONE, text=tr("ned.midi_none"))] + \
            [ft.DropdownOption(key=n, text=n) for n in names]
        if self.input and self.input not in names:
            opts.append(ft.DropdownOption(key=self.input, text=tr("midi.missing", port=self.input)))
        self.input_dd.options = opts
        self.input_dd.value = self.input or self.NONE

    def open_input(self):
        if self.listener:
            self.listener.close()
            self.listener = None
        if self.input and midi_out.supported():
            try:
                self.listener = midi_in.listen(self.input, self.from_thread)
            except midi_out.MidiError as err:
                self.status.value = tr("ned.midi_failed", err=err)

    def choose_input(self, value):
        self.input = None if value in (None, self.NONE) else value
        self.open_input()
        self.refresh()

    # Events come in another thread, sometimes hundreds a second (a fader): only the latest is kept and the
    # window is redrawn at most every FRAME seconds; while learning, the first event after the tap is kept too
    # (a button sends 127 then 0: the 0 would be the latest).
    FRAME = 0.06

    def from_thread(self, ev):
        if self.loop is None:
            return
        with self.lock:
            self.latest = ev
            if self.learning and self.learn_ev is None:
                self.learn_ev = ev
            if self.flush_due:
                return
            self.flush_due = True
        self.loop.call_soon_threadsafe(self.loop.call_later, self.FRAME, self.flush)

    def flush(self):
        with self.lock:
            ev, learned = self.latest, self.learn_ev
            self.latest = self.learn_ev = None
            self.flush_due = False
        if ev is not None:
            self.event(ev, learned)

    def monitor(self, ev):
        what, channel = event_text(ev.key)
        extra = tr("map.mon_velocity", v=ev.value) if ev.kind == "note" else ""   # a cc shows its value already
        self.mon_event.value = " · ".join(x for x in (what, channel, extra) if x)
        self.mon_event.color = MON_FG
        self.mon_detail.value = ev.key
        action = midi_map.action_for(self.mapping, ev.key)
        self.mon_action.value = tr("map.mon_assigned", what=action_name(action)) if action else ""

    def clear_monitor(self, e=None):
        self.mon_event.value, self.mon_event.color = tr("map.mon_none"), MON_DIM
        self.mon_detail.value = self.mon_action.value = ""
        self.page.update()

    def event(self, ev, learned=None):
        """The latest MIDI event (see from_thread): shown in the monitor; `learned`, the first one after
        a button was tapped to learn, becomes that button's event."""
        if self.fut is None or self.fut.done():
            return
        if self.learning and learned is not None:
            self.mapping = midi_map.assign(self.mapping, self.learning, learned.key)
            self.learning = None
            self.monitor(learned)                 # after learning: it shows the new assignment
            self.refresh()
            return
        self.monitor(ev)
        self.monitor_box.update()                 # only the monitor changed: not the whole window

    # ---- buttons
    def learn(self, action: str):
        self.learning = None if self.learning == action else action
        with self.lock:
            self.learn_ev = None                  # only events after the tap count
        self.refresh()

    def clear(self, action: str):
        self.mapping = midi_map.assign(self.mapping, action, None)
        if self.learning == action:
            self.learning = None
        self.refresh()

    def cell(self, action: str) -> ft.Control:
        tip, look = action_look(action)
        button = tool(tr("map.learn_tip", what=tip), lambda e, a=action: self.learn(a), **look)
        if action == "dots2":
            button = double_dot(button)
        elif action == "enharmonic":
            from chord_editor import sharp_flat
            button = sharp_flat(button)
        label = ft.Text("", size=11, text_align=ft.TextAlign.CENTER, no_wrap=True, weight=ft.FontWeight.W_600)
        channel = ft.Text("", size=10, text_align=ft.TextAlign.CENTER, no_wrap=True, color=ft.Colors.ON_SURFACE_VARIANT)
        # every cell is the same size: the event on two lines under the button, the X in the corner
        x = ft.Container(ic.icon("x", 12, ft.Colors.ON_SURFACE_VARIANT), right=2, top=2, padding=ft.Padding.all(4),
                         border_radius=10, tooltip=tr("map.clear"), ink=True,
                         on_click=lambda e, a=action: self.clear(a))
        box = ft.Container(
            width=118, height=96, border_radius=10, border=ft.Border.all(1, TOOL_BORDER),
            content=ft.Stack(controls=[
                ft.Container(left=0, right=0, top=8, content=ft.Column(
                    tight=True, spacing=2, horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                    controls=[button, ft.Container(height=2), label, channel])),
                x]))
        self.cells[action] = (box, label, channel, x)
        return box

    def check_name(self) -> bool:
        v = (self.name.value or "").strip()
        err = tr("map.name_empty") if not v else tr("map.name_taken") if v.casefold() in self.taken else None
        self.name.error = err
        return err is None

    def refresh(self):
        for action, (box, label, channel, x) in self.cells.items():
            key = self.mapping.get(action)
            on = self.learning == action
            label.value, channel.value = (tr("map.play"), "") if on else event_text(key)
            label.color = LEARN if on else (SELECT if key else ft.Colors.OUTLINE)
            x.visible = bool(key) and not on
            box.border = ft.Border.all(2 if on else 1, LEARN if on else TOOL_BORDER)
            box.bgcolor = ft.Colors.with_opacity(0.10, LEARN) if on else None
        if self.learning:
            self.status.value = tr("map.learning")
        elif not self.input:
            self.status.value = tr("map.no_input")
        elif not self.status.value or self.status.value in (tr("map.learning"), tr("map.no_input")):
            self.status.value = tr("map.help")
        self.page.update()

    async def run(self):
        self.loop = asyncio.get_running_loop()
        self.fut = self.loop.create_future()

        def done(ok: bool):
            if ok and not self.check_name():
                self.page.update()
                return
            self.page.pop_dialog()
            if not self.fut.done():
                self.fut.set_result(ok)

        # one mapping for both palettes (SPEC §2.12c): the actions they share, then the notes' and the chords' own,
        # each part titled; its groups as in the palettes
        parts = []
        for m, groups_m in midi_map.sections():
            parts.append(ft.Text(tr(f"map.mode_{m}"), size=13, weight=ft.FontWeight.W_600,
                                 color=ft.Colors.ON_SURFACE_VARIANT))
            parts.append(ft.Row(wrap=True, spacing=10, run_spacing=10, vertical_alignment=ft.CrossAxisAlignment.START,
                                controls=[tool_group(tr(f"ned.g_{g}"), [self.cell(a) for a in ids]) for g, ids in groups_m]))
        groups = parts
        monitor = self.monitor_box = ft.Container(
            width=300, height=146, bgcolor=MON_BG, border_radius=12,
            padding=ft.Padding.only(left=12, right=12, top=6, bottom=10),
            content=ft.Column(tight=True, spacing=6, controls=[
                ft.Row(spacing=6, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                    ic.icon("eye", 12, MON_DIM),
                    ft.Text(tr("map.monitor").upper(), size=10, weight=ft.FontWeight.W_700, color=MON_DIM),
                    ft.Container(expand=True),
                    ft.Container(
                        ft.Row(tight=True, spacing=4, controls=[ic.icon("x", 11, "#FF6B6B"),
                                                                ft.Text(tr("map.mon_clear"), size=10, color=MON_DIM)]),
                        padding=ft.Padding.symmetric(horizontal=7, vertical=3), border_radius=8,
                        border=ft.Border.all(1, ft.Colors.with_opacity(0.35, MON_DIM)), ink=True,
                        tooltip=tr("map.mon_clear_tip"), on_click=self.clear_monitor)]),
                ft.Container(height=4), self.mon_event, self.mon_detail, self.mon_action]))
        groups[1].controls.append(monitor)       # the monitor with the shared groups, where there is room
        self.fill_inputs()
        self.open_input()
        width = max(320, min(980, (self.page.width or 900) - 120))
        dialog = ft.AlertDialog(
            modal=True,
            title=ft.Row(spacing=10, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ic.icon("sliders-horizontal", 22, ft.Colors.PRIMARY), ft.Text(tr("map.title"))]),
            content=ft.Container(width=width, content=ft.Column(tight=True, spacing=12, scroll=ft.ScrollMode.AUTO, controls=[
                ft.Row(wrap=True, spacing=12, controls=[self.name, self.input_dd]),
                self.status,
                ft.Column(tight=True, spacing=10, controls=groups)])),
            actions_alignment=ft.MainAxisAlignment.END)
        editor_actions(dialog, self.page, done,
                       lambda: ((self.name.value or "").strip(), self.mapping) != self.original)
        self.refresh()
        self.page.show_dialog(dialog)
        self.page.update()
        try:
            ok = await self.fut
        finally:
            if self.listener:
                self.listener.close()
                self.listener = None
        return ((self.name.value or "").strip(), self.mapping) if ok else None
