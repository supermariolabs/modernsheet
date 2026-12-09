"""The "one moment…" veil (src/busy.py): armed by every action, by itself; never for what waits for the user."""
import asyncio
from types import SimpleNamespace as NS

import flet as ft
import pytest

import busy


class FakePage:
    def __init__(self):
        self.overlay, self.open = [], []

    def show_dialog(self, d):
        self.open.append(d)

    def pop_dialog(self):
        return self.open.pop()


@pytest.fixture
def veil():
    return busy.Busy(FakePage())


def test_veil_is_armed_while_working_and_goes_away_on_errors(veil):
    async def scene():
        async with veil.working():
            assert veil.armed and veil.box.opacity == 1 and veil.card.visible
            async with veil.working():
                pass
            assert veil.armed                                 # the outer one goes on
        assert not veil.armed and veil.box.opacity == 0 and not veil.card.visible
        with pytest.raises(ValueError):
            async with veil.working():
                raise ValueError("x")
        assert not veil.armed and not veil.works and busy.CURRENT.get() is None
    asyncio.run(scene())
    assert veil.box.ignore_interactions                       # it can never lock the app


def test_veil_is_paused_while_the_user_decides(veil):
    async def scene():
        async with veil.working():
            dialog = ft.AlertDialog()
            veil.page.show_dialog(dialog)
            assert not veil.armed
            veil.page.show_dialog(ft.SnackBar(ft.Text("x")))          # a message is not a question
            veil.page.pop_dialog()
            assert not veil.armed
            veil.page.pop_dialog()
            assert veil.armed
            seen = []

            class Picker:
                async def _invoke_method(self, name):
                    seen.append(veil.armed)
                    return name
            assert await veil.waits_for_user(Picker())._invoke_method("pick") == "pick"
            assert seen == [False] and veil.armed
    asyncio.run(scene())


def test_only_actions_arm_the_veil(veil):
    def control(**handlers):
        return NS(page=veil.page, **handlers)
    assert busy.veil_for(control(on_click=print), "click") is veil
    assert busy.veil_for(control(on_click=None), "click") is None
    assert busy.veil_for(control(on_scroll=print), "scroll") is None
    assert busy.veil_for(ft.TextField(on_change=print), "change") is None       # typing
    assert busy.BaseControl._trigger_event is busy._trigger_event                # the hook into Flet is in place


def test_overlays_clear_of_system_bars():
    """The full screen's bar and the report button keep clear of the system's bars (page.media.padding); on a narrow
    screen the bar takes the whole width, so that it wraps instead of going off on the left (SPEC §8.2)."""
    import main
    page = NS(width=412, window=NS(width=412),
              media=NS(padding=ft.Padding(left=0, top=40, right=0, bottom=48)))
    fake = NS(page=page, fullscreen=False, exit_fullscreen_btn=NS(left=None, top=None, right=None),
              report_btn=NS(right=None, bottom=None))
    fake.system_insets = lambda: main.App.system_insets(fake)
    main.App.place_overlays(fake)
    assert (fake.exit_fullscreen_btn.left, fake.exit_fullscreen_btn.top, fake.exit_fullscreen_btn.right) == (16, 52, 16)
    assert (fake.report_btn.right, fake.report_btn.bottom) == (20, 64)
    page.width, page.media = 1512, NS(padding=None)                 # desktop: no bars, a wide screen
    main.App.place_overlays(fake)
    assert fake.exit_fullscreen_btn.left is None and fake.exit_fullscreen_btn.top == 12 and fake.report_btn.bottom == 16
