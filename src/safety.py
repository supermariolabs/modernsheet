"""The app never stops for an error (SPEC §8.2h): made for playing live, whatever goes wrong in one action must not
take the whole app down.

Flet, when an event handler raises, sends the client "session crashed": the window shows the error and the app is
dead until it is restarted. Here every error of an event handler (busy._trigger_event), of a task started with
page.run_task and of any other task of the loop is caught instead: it goes to the log (devlog, report), the user sees
a short message with "Report", and the app goes on as it was."""
from __future__ import annotations

import asyncio
import functools
import logging
import time

LOG = logging.getLogger("modernsheet")
ON_ERROR = None                  # set by install(): shows the message (App.error_caught)
_last: tuple[str, float] = ("", 0.0)


def caught(err: BaseException, where: str = "") -> None:
    """An error the app goes on after: logged, then shown (the same one again within 3 s only once). Never raises."""
    global _last
    try:
        LOG.error("Error caught%s", f" in {where}" if where else "", exc_info=(type(err), err, err.__traceback__))
    except Exception:                                            # noqa: BLE001 — the log itself must not fail us
        pass
    text, now = f"{type(err).__name__}: {err}", time.monotonic()
    if text == _last[0] and now - _last[1] < 3:
        return
    _last = (text, now)
    if ON_ERROR is not None:
        try:
            ON_ERROR(err)
        except Exception:                                        # noqa: BLE001
            pass


def install(page, on_error) -> None:
    """Show caught errors with `on_error`; guard the page's tasks and the loop's."""
    global ON_ERROR
    ON_ERROR = on_error
    run_task = page.run_task

    def guarded_run_task(handler, *args, **kwargs):
        @functools.wraps(handler)
        async def safe(*a, **k):
            try:
                return await handler(*a, **k)
            except Exception as err:                             # noqa: BLE001
                caught(err, getattr(handler, "__qualname__", "task"))
        return run_task(safe, *args, **kwargs)
    page.run_task = guarded_run_task
    try:
        loop = asyncio.get_running_loop()
    except RuntimeError:
        return

    def on_loop_error(loop, context):
        err = context.get("exception")
        if isinstance(err, Exception):
            caught(err, "task")
        else:
            loop.default_exception_handler(context)
    loop.set_exception_handler(on_loop_error)
