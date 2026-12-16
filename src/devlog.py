"""Development log (SPEC §8.2f): when the app runs from the project (`flet run`, the debugger), every operation goes
to a file in out/devlog/, so that a bug or an odd behaviour can be followed back step by step. Never in a built app
(there is no pyproject.toml next to src/), never with MODERNSHEET_DEVLOG=0.

What is written, one JSON object per line ({"t": seconds since the start, "k": kind, …}):
- "event": every event of a control (clicks, changes, keys of the page, taps on a sheet…), with the control's type, its
  label or tooltip and the event's own data; the frequent ones (hover, scroll, drag updates, sizes) are left out;
- "action": an action of the visual editors (notes, chords; NoteDialog.do / ChordDialog.do) with the cursor after it
  and the editor's message, if any; "text": the section's text after each change (VisualDialog.record), only
  when it changed; "open" / "close": the section as it was opened and the text the dialog gave back;
- "error": every error the app remembers (report.remember), with its traceback.
The file of each run is out/devlog/YYYYMMDD-HHMMSS.log; the last KEEP are kept."""
from __future__ import annotations

import json
import os
import time
import traceback
from pathlib import Path

HERE = Path(__file__).resolve().parent
KEEP = 30
QUIET = {"hover", "enter", "exit", "scroll", "pan_update", "pan_start", "pan_end", "scale_update", "size_change",
         "resize", "resized", "move", "moved", "media_change", "focus", "blur", "animation_end", "page_resize"}
TEXT_MAX = 4000

_file = None
_start = 0.0
path: Path | None = None


def wanted() -> bool:
    """Development only: the project around src/ (a built app has none), unless MODERNSHEET_DEVLOG=0."""
    return os.environ.get("MODERNSHEET_DEVLOG", "1") != "0" and (HERE.parent / "pyproject.toml").is_file()


def log(kind: str, **fields) -> None:
    if _file is None:
        return
    rec = {"t": round(time.monotonic() - _start, 3), "k": kind}
    rec.update({k: _short(v) for k, v in fields.items() if v not in (None, "", [], {})})
    try:
        _file.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        _file.flush()
    except (OSError, ValueError):
        pass


def _short(v):
    if isinstance(v, str) and len(v) > TEXT_MAX:
        return v[:TEXT_MAX] + f"… (+{len(v) - TEXT_MAX})"
    return v


def describe(control) -> dict:
    """A control in a few words: its type and what one sees of it (label, text, tooltip, key)."""
    out = {"c": type(control).__name__}
    for attr in ("key", "tooltip", "label", "text", "value", "data"):
        v = getattr(control, attr, None)
        if isinstance(v, (str, int, float)) and v != "" and not isinstance(v, bool):
            out[attr] = str(v)[:80]
    content = getattr(control, "content", None)
    if "text" not in out and content is not None:
        v = getattr(content, "value", None)
        if isinstance(v, str) and v:
            out["text"] = v[:80]
    return out


def event_data(args) -> dict:
    """What an event says: the keys of a keyboard event, the place of a tap, the data of a change."""
    out = {}
    for a in args:
        for attr in ("key", "shift", "ctrl", "alt", "meta", "data", "type"):
            v = getattr(a, attr, None)
            if v not in (None, False, "") and not callable(v):
                out[attr] = v if isinstance(v, (str, int, float, bool)) else str(v)
        sel = getattr(a, "selection", None)            # a caret move: where to, and why (keyboard, tap… or the app)
        if sel is not None and getattr(sel, "extent_offset", None) is not None:
            out["caret"] = [sel.base_offset, sel.extent_offset]
            cause = getattr(a, "cause", None)
            out["cause"] = str(getattr(cause, "value", cause))
        pos = getattr(a, "local_position", None)
        if pos is not None and getattr(pos, "x", None) is not None:
            out["pos"] = [round(pos.x, 1), round(pos.y, 1)]
        if isinstance(a, (str, int, float)) and a != "":
            out["data"] = a
    return out


def start() -> Path | None:
    """Open this run's file and hook the app's events, the visual editors and the errors. Returns the file."""
    global _file, _start, path
    if _file is not None or not wanted():
        return path
    folder = HERE.parent / "out" / "devlog"
    try:
        folder.mkdir(parents=True, exist_ok=True)
        for old in sorted(folder.glob("*.log"))[:-KEEP + 1]:
            old.unlink()
        path = folder / time.strftime("%Y%m%d-%H%M%S.log")
        _file = path.open("a", encoding="utf-8")
    except OSError:
        return None
    _start = time.monotonic()
    import modernsheet
    log("start", version=modernsheet.__version__, pid=os.getpid())
    _hook_events()
    _hook_errors()
    _hook_editors()
    return path


def _hook_events() -> None:
    from flet.controls.base_control import BaseControl
    inner = BaseControl._trigger_event

    async def traced(self, event_name, *args, **kwargs):
        if event_name not in QUIET:
            log("event", e=event_name, **describe(self), **event_data(args))
        return await inner(self, event_name, *args, **kwargs)
    BaseControl._trigger_event = traced


def _hook_errors() -> None:
    from modernsheet import report
    inner = report.remember

    def remember(err: BaseException) -> None:
        log("error", err=f"{type(err).__name__}: {err}",
            tb="".join(traceback.format_exception(type(err), err, err.__traceback__)))
        inner(err)
    report.remember = remember


def _name(action) -> str:
    n = getattr(action, "__qualname__", None) or getattr(action, "__name__", None) or repr(action)
    return n.replace(".<locals>", "")


def _hook_editors() -> None:
    import chord_editor
    import note_editor
    import visual_editor

    def wrap_do(cls, panel: str, state):
        inner = cls.do

        def do(self, action):
            inner(self, action)
            log("action", panel=panel, a=_name(action), **state(self), msg=getattr(self, "message", ""))
        cls.do = do

    wrap_do(note_editor.NoteDialog, "notes", lambda s: {"cur": [s.ed.cur.bar, s.ed.cur.index]})
    wrap_do(chord_editor.ChordDialog, "chords", lambda s: {"cur": [s.ed.cur.bar, s.ed.cur.index]})

    vd = visual_editor.VisualDialog
    record, run = vd.record, vd.run

    def traced_record(self):
        before = self.snap
        record(self)
        if self.snap != before:
            log("text", mode=self.mode, text=self.snap)
    vd.record = traced_record

    async def traced_run(self):
        log("open", mode=self.mode, text=self.original, line=getattr(self.found, "start", None))
        result = await run(self)
        log("close", ok=result is not None, text=result)
        return result
    vd.run = traced_run
