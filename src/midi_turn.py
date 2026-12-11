"""Page turns from MIDI (SPEC §8.2b), a part of main.App: a pedal, pad or button of a MIDI device does what the arrow keys
do on a song (turn_page: a page or a portion by page, a step continuous, the next song live), chosen in Settings › MIDI
with "learn": tap Learn, then press the pedal. One listener on the device chosen, opened at start and when the choice
changes; it is closed while an editor window with its own MIDI keyboard is open (some systems give a device to one
listener only). Events are only acted on when a song is on the screen and no editor window is open."""
from __future__ import annotations

import contextlib

import flet as ft

import palette as pal

from modernsheet import midi_in, midi_out
from modernsheet import ui_icons as ic
from modernsheet.i18n import tr

TURNS = ("back", "on")              # the two events: back (as ← ↑) and on (as → ↓)
NONE = "∅"


def assign_turn(events: dict, action: str, key: str) -> dict:
    """The events with `key` for `action`: one event does one thing, so it leaves the other action if it had it."""
    out = {a: k for a, k in events.items() if a in TURNS and k != key}
    out[action] = key
    return out


def turn_action(events: dict, key: str) -> str | None:
    """The action of a MIDI event (its key, midi_in.Event.key): "back", "on" or None."""
    return next((a for a in TURNS if events.get(a) == key), None)


class MidiTurn:
    def build_midi_turn(self):
        self.turn_listener = None
        self.turn_learning: str | None = None      # the action waiting for its event (Learn tapped)
        self.turn_dd = ft.Dropdown(width=340, dense=True, on_select=lambda e: self.set_turn_input(e.control.value))
        self.turn_info = ft.Text("", size=12, color=ft.Colors.ON_SURFACE_VARIANT, visible=False)
        self.turn_rows = ft.Column(spacing=4)

    # ---- the listener
    def open_turn_input(self):
        """Listen to the device chosen for page turns (none: nothing)."""
        self.close_turn_input()
        name = self.settings.turn_input
        if not name or not midi_out.supported():
            return
        try:
            self.turn_listener = midi_in.listen(name, self.turn_from_thread)
        except midi_out.MidiError as err:          # not connected now: said in the Settings, tried again later
            self.turn_info.value, self.turn_info.visible = tr("turn.failed", err=err), True

    def close_turn_input(self):
        if self.turn_listener:
            with contextlib.suppress(Exception):
                self.turn_listener.close()
            self.turn_listener = None

    def turn_from_thread(self, ev):
        """An event from the device, in its own thread: handled in the app's (page.run_task is thread safe)."""
        with contextlib.suppress(Exception):
            self.page.run_task(self.turn_event, ev)

    async def turn_event(self, ev):
        """Learning: the event becomes the action's. Otherwise, if it is a turn and a song is on the screen with no
        editor window open, the page is turned as with the arrow keys."""
        if self.turn_learning:
            self.settings.turn_events = assign_turn(self.settings.turn_events, self.turn_learning, ev.key)
            self.turn_learning = None
            await self.save_settings()
            if self.screen == "settings":
                self.draw_turn_rows()
                self.page.update()
            return
        action = turn_action(self.settings.turn_events, ev.key)
        if not action or self.screen != "editor" or not self.dl or self.note_dialog or self.chord_dialog:
            return
        await self.turn_page(-1 if action == "back" else 1)

    # ---- Settings › MIDI › Page turns
    def draw_midi_turn(self):
        """The device menu (the inputs connected now, plus the chosen one if it is not) and the two events."""
        name = self.settings.turn_input
        names = midi_in.inputs() if midi_out.supported() else []
        opts = [ft.DropdownOption(key=NONE, text=tr("turn.none"))] + [ft.DropdownOption(key=n, text=n) for n in names]
        if name and name not in names:
            opts.append(ft.DropdownOption(key=name, text=tr("midi.missing", port=name)))
        self.turn_dd.options, self.turn_dd.value = opts, name or NONE
        self.turn_dd.disabled = not midi_out.supported()
        if not midi_out.supported():
            self.turn_info.value, self.turn_info.visible = tr("midi.unsupported"), True
        elif not self.turn_listener or not name:
            self.turn_info.visible = bool(name) and self.turn_info.visible
        self.draw_turn_rows()

    def draw_turn_rows(self):
        from note_editor import event_text
        rows = []
        for action in TURNS:
            key = self.settings.turn_events.get(action)
            learning = self.turn_learning == action
            what = tr("turn.learning") if learning else (" · ".join(x for x in event_text(key) if x) if key
                                                          else tr("turn.unset"))
            clear = ic.button("x", tr("turn.clear_tip", what=tr(f"turn.{action}")), lambda e, a=action: self.clear_turn(a))
            ic.set_enabled(clear, bool(key))             # nothing to take away: dimmed
            rows.append(ft.Row(spacing=8, vertical_alignment=ft.CrossAxisAlignment.CENTER, controls=[
                ft.Text(tr(f"turn.{action}"), weight=ft.FontWeight.W_500, width=110),
                ft.Text(what, size=13, width=200, color=pal.AMBER if learning else
                        (None if key else ft.Colors.OUTLINE)),
                ft.TextButton(tr("turn.learn_stop") if learning else tr("turn.learn"),
                              tooltip=tr("turn.learn_tip", what=tr(f"turn.{action}")),
                              disabled=not self.settings.turn_input,
                              on_click=lambda e, a=action: self.learn_turn(a)),
                clear]))
        self.turn_rows.controls = rows

    def set_turn_input(self, value):
        self.settings.turn_input = None if value in (None, NONE) else value
        self.turn_learning = None
        self.turn_info.visible = False
        self.run(self.save_settings())
        self.open_turn_input()
        self.draw_midi_turn()
        self.page.update()

    def learn_turn(self, action: str):
        """Tap Learn, then press the pedal, pad or button: its event turns the page (tap again to stop waiting)."""
        self.turn_learning = None if self.turn_learning == action else action
        if self.turn_learning and not self.turn_listener:
            self.open_turn_input()
        self.draw_turn_rows()
        self.page.update()

    def clear_turn(self, action: str):
        self.settings.turn_events = {a: k for a, k in self.settings.turn_events.items() if a != action}
        if self.turn_learning == action:
            self.turn_learning = None
        self.run(self.save_settings())
        self.draw_turn_rows()
        self.page.update()

