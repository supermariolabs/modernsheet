"""Error reports (SPEC §8.2c): what a report holds, and its sending to our own small service (tools/report_worker), which
keeps the key of the private archive. Nothing leaves by itself: the user reads the report and presses Send. No song, title,
file path or account is in it, unless the user adds the open song. Standard library only, no Flet."""
from __future__ import annotations

import json
import logging
import os
import re
import traceback
import urllib.error
import urllib.request
from collections import deque
from pathlib import Path

from . import __version__

URL = "https://modernsheet-reports.modernsheet.workers.dev/report"      # the service; if "" the published apps show no button
MAX_TEXT, MAX_CONTACT, MAX_SONG = 4000, 200, 40000           # as in the service
ERRORS: deque[str] = deque(maxlen=5)                         # the last internal errors, cleaned


def service_url() -> str:
    return os.environ.get("MODERNSHEET_REPORT_URL", URL)


def clean(text: str) -> str:
    """Without what could tell who or which song: e-mail addresses, quoted texts, paths."""
    text = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "<email>", text)
    text = re.sub(r"'[^'\n]*'|\"[^\"\n]*\"|«[^»\n]*»|“[^”\n]*”", "<text>", text)
    return re.sub(r"(?:[A-Za-z]:\\|\\\\|~?/)[^\n:]*", "<path>", text)


def describe(err: BaseException) -> str:
    """Type and cleaned message of an error, and where it happened: file names and lines of the code, no folders."""
    frames = traceback.extract_tb(err.__traceback__)[-6:]
    where = " > ".join(f"{Path(f.filename).name}:{f.lineno}" for f in frames)
    return f"{type(err).__name__}: {clean(str(err))[:300]}" + (f" [{where}]" if where else "")


def remember(err: BaseException) -> None:
    text = describe(err)
    if text not in ERRORS:
        ERRORS.append(text)


class ErrorLog(logging.Handler):
    """Remembers the errors that reach Python's log with their exception (Flet logs those of the event handlers)."""
    def emit(self, record: logging.LogRecord) -> None:
        if record.exc_info and record.exc_info[1]:
            remember(record.exc_info[1])


def details(**info) -> str:
    """The technical part, as the user sees it and as it is sent."""
    lines = [f"app: {__version__}" + (f" ({info.pop('commit')})" if info.get("commit") else "")]
    info.pop("commit", None)
    lines += [f"{k}: {v}" for k, v in info.items() if v not in (None, "")]
    return "\n".join(lines + [f"error: {e}" for e in ERRORS])


def payload(text: str, info: str, contact: str = "", song: str | None = None) -> dict:
    out = {"text": text.strip()[:MAX_TEXT], "info": info, "contact": contact.strip()[:MAX_CONTACT]}
    if song:
        out["song"] = song[:MAX_SONG]
    return out


def as_text(p: dict) -> str:
    """The report to copy and send some other way."""
    parts = [p["text"], p["contact"], p["info"], p.get("song", "")]
    return "\n\n".join(x for x in parts if x)


class SendError(Exception):
    """kind: limit (too many reports today) or network (anything else)."""
    def __init__(self, kind: str):
        super().__init__(kind)
        self.kind = kind


def send(p: dict, url: str | None = None, open_url=urllib.request.urlopen) -> int:
    """Send a report; returns its number."""
    req = urllib.request.Request(url or service_url(), data=json.dumps(p).encode("utf-8"), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": f"ModernSheet/{__version__}"})
    try:
        with open_url(req, timeout=20) as r:
            return int(json.loads(r.read())["number"])
    except urllib.error.HTTPError as err:
        raise SendError("limit" if err.code == 429 else "network") from err
    except (OSError, ValueError, KeyError, TypeError) as err:
        raise SendError("network") from err
