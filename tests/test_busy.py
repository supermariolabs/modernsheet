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
