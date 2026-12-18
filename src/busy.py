"""The "one moment…" veil, for every action of the app (SPEC §8.2).

Nothing asks for it: every click, choice or confirmation arms it before its handler runs, and the end of the handler (and
of the tasks it started with App.run) disarms it. Armed it is invisible: its opacity grows in Flutter, with a curve that
stays at zero for the first third of a second, so a quick action never shows it, and a handler that keeps Python busy,
when nothing could be sent any more, shows it all the same.

An action waiting for the user (a dialog, the system's file or share window) or with a sign of its own (sync) is paused.
The veil never takes clicks: whatever goes wrong here, the app stays usable."""
from __future__ import annotations

import asyncio
import contextlib
import contextvars

import flet as ft
from flet.controls.base_control import BaseControl

import safety
from modernsheet.i18n import tr

EVENTS = {"click", "tap", "select", "submit", "change"}      # what a user does on purpose, and may wait for
GROW_MS = 700                    # ease-in-expo: under 5 % until half of it
LONGEST = 120                    # seconds: a forgotten action does not keep the veil forever


class Work:
    """An action in progress: an event handler, or a task it started."""
    def __init__(self):
        self.paused = 0


CURRENT: contextvars.ContextVar[Work | None] = contextvars.ContextVar("work", default=None)
VEILS: dict[int, "Busy"] = {}                                # by page id


class Busy:
    def __init__(self, page: ft.Page):
        self.page = page
        self.works: set[Work] = set()
        self.armed = False
        self.dialogs: list[tuple[object, Work]] = []         # dialog → the action that opened it and waits
        self.label = ft.Text("", size=14, weight=ft.FontWeight.W_500)
        self.card = ft.Container(                            # not there when disarmed: the ring would turn for nothing
            visible=False, bgcolor=ft.Colors.SURFACE, border_radius=12,
            padding=ft.Padding.symmetric(horizontal=22, vertical=16),
            shadow=ft.BoxShadow(blur_radius=16, color=ft.Colors.with_opacity(0.25, ft.Colors.BLACK)),
            content=ft.Row(tight=True, spacing=14, controls=[
                ft.ProgressRing(width=22, height=22, stroke_width=3), self.label]))
        self.box = ft.Container(
            left=0, top=0, right=0, bottom=0, alignment=ft.Alignment.CENTER, ignore_interactions=True, opacity=0,
            animate_opacity=ft.Animation(1), bgcolor=ft.Colors.with_opacity(0.6, ft.Colors.WHITE), content=self.card)
        page.overlay.append(self.box)
        VEILS[id(page)] = self
        self._watch_dialogs()

    # ---- the veil
    def refresh(self):
        """Arm or disarm, if that changed."""
        wanted = any(not w.paused for w in self.works)
        if wanted == self.armed:
            return
        self.armed = wanted
        self.label.value = tr("busy.wait")
        self.card.visible = wanted
        self.box.animate_opacity = ft.Animation(GROW_MS, ft.AnimationCurve.EASE_IN_EXPO) if wanted else ft.Animation(1)
        self.box.opacity = 1 if wanted else 0
        with contextlib.suppress(RuntimeError):              # not on the page yet, or no longer
            self.box.update()

    @contextlib.asynccontextmanager
    async def working(self):
        """The code inside is an action of the user."""
        work = Work()
        token = CURRENT.set(work)
        self.works.add(work)
        self.refresh()
        limit = asyncio.get_running_loop().call_later(LONGEST, self.finish, work)
        for _ in range(3):                                   # let it leave before a handler that takes the loop
            await asyncio.sleep(0)
        try:
            yield
        finally:
            limit.cancel()
            self.finish(work)
            CURRENT.reset(token)

    def finish(self, work: Work):
        self.works.discard(work)
        self.refresh()

    @contextlib.contextmanager
    def paused(self):
        """The code inside waits for the user, or shows its progress in its own way."""
        work = CURRENT.get()
        if work is None:
            yield
            return
        work.paused += 1
        self.refresh()
        try:
            yield
        finally:
            work.paused -= 1
            self.refresh()

    # ---- what waits for the user
    def _watch_dialogs(self):
        """A dialog pauses the action that opened it, until it is closed."""
        show, pop = self.page.show_dialog, self.page.pop_dialog

        def show_dialog(dialog):
            work = CURRENT.get()
            if work is not None and not isinstance(dialog, ft.SnackBar):
                work.paused += 1
                self.dialogs.append((dialog, work))
                self.refresh()
            return show(dialog)

        def pop_dialog():
            closed = pop()
            for i, (dialog, work) in enumerate(self.dialogs):
                if dialog is closed:
                    del self.dialogs[i]
                    work.paused -= 1
                    self.refresh()
                    break
            return closed

        self.page.show_dialog, self.page.pop_dialog = show_dialog, pop_dialog

    def waits_for_user(self, service):
        """A service that opens a window of the system (files, share): its calls pause the action."""
        invoke = getattr(service, "_invoke_method", None)    # Flet's own: without it, only no pause
        if invoke is None:
            return service

        async def paused_invoke(*args, **kwargs):
            with self.paused():
                return await invoke(*args, **kwargs)

        service._invoke_method = paused_invoke
        return service


def veil_for(control, event: str) -> Busy | None:
    """The veil for an event, if it is one the user may wait for."""
    if event not in EVENTS or isinstance(control, ft.TextField) or getattr(control, f"on_{event}", None) is None:
        return None
    try:
        return VEILS.get(id(control.page))
    except RuntimeError:                                     # no longer on the page
        return None


_dispatch = getattr(BaseControl, "_trigger_event", None)     # Flet's own: should it change, only no veil


async def _trigger_event(self, event_name, *args, **kwargs):
    try:
        self.page                    # an event for a control a redraw already took away (a click delivered twice): none
    except RuntimeError:
        return None
    try:
        veil = veil_for(self, event_name)
        if veil is None:
            return await _dispatch(self, event_name, *args, **kwargs)
        async with veil.working():
            return await _dispatch(self, event_name, *args, **kwargs)
    except Exception as err:         # noqa: BLE001 — never "session crashed": shown, and the app goes on (safety.py)
        safety.caught(err, f"on_{event_name}")
        return None


if _dispatch is not None:
    BaseControl._trigger_event = _trigger_event
