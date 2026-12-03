"""Error reports (src/modernsheet/report.py): nothing personal by itself, and a failed sending is told apart."""
import io
import json
import logging
import urllib.error

import pytest

from modernsheet import report


@pytest.fixture(autouse=True)
def no_errors():
    report.ERRORS.clear()
    yield
    report.ERRORS.clear()


def test_internal_errors_are_cleaned():
    log = logging.getLogger("test_report")
    log.addHandler(report.ErrorLog(level=logging.ERROR))
    try:
        raise FileNotFoundError(2, "No such file", "/Users/anna/Songs/My secret song.chs")
    except OSError:
        log.exception("x")
        log.exception("x")
    assert len(report.ERRORS) == 1
    text = report.ERRORS[0]
    assert text.startswith("FileNotFoundError") and "test_report.py:" in text
    assert "anna" not in text and "secret" not in text
    for bad in ("/Users/anna/a b.chs", r"C:\Users\anna\x.chs", "~/anna", "write to anna@example.com", "chord 'anna' wrong"):
        assert "anna" not in report.clean(bad), bad


def test_details_and_payload():
    report.remember(ValueError("boom"))
    info = report.details(commit="abc1234", platform="macos", format=None)
    assert info.split("\n")[0].endswith("(abc1234)") and "platform: macos" in info and "format" not in info
    assert "error: ValueError: boom" in info
    p = report.payload("  text ", info, "")
    assert p["text"] == "text" and "song" not in p                    # the song only if the user adds it
    assert report.payload("t", info, song="{title: X}")["song"] == "{title: X}"
    assert report.as_text(p).startswith("text\n\napp: ")


def test_send():
    seen = []

    def ok(req, timeout):
        seen.append(req)
        return io.BytesIO(b'{"number": 42}')
    assert report.send({"text": "x"}, "https://w.test/report", ok) == 42
    assert json.loads(seen[0].data) == {"text": "x"} and seen[0].get_method() == "POST"

    def fail(err):
        def opener(req, timeout):
            raise err
        return opener
    for err, kind in ((urllib.error.HTTPError("u", 429, "", {}, None), "limit"),
                      (urllib.error.HTTPError("u", 502, "", {}, None), "network"), (OSError("offline"), "network")):
        with pytest.raises(report.SendError) as e:
            report.send({"text": "x"}, "https://w.test/report", fail(err))
        assert e.value.kind == kind
    with pytest.raises(report.SendError):
        report.send({"text": "x"}, "https://w.test/report", lambda req, timeout: io.BytesIO(b"<html>"))


def test_library_row_fits_narrow_screens():
    from types import SimpleNamespace as NS
    import main
    app = object.__new__(main.App)
    app.folder_btn, app.folder_icon_btn, app.report_btn = NS(visible=True), NS(visible=False), NS(visible=True)
    app.song_btn, app.setlist_btn, app.root, app.cwd = NS(visible=True), NS(visible=False), None, None
    for width, narrow in ((360, True), (1000, False), (None, False)):
        app.page = NS(width=width)
        app.place_actions()
        assert (app.folder_btn.visible, app.folder_icon_btn.visible) == (not narrow, narrow)
        assert not app.report_btn.visible                     # the library has its own, in the row


def test_purge_picks_only_old_reports():
    import importlib.util
    from datetime import datetime, timezone
    from pathlib import Path
    path = Path(__file__).resolve().parents[1] / "tools" / "report_worker" / "purge.py"
    spec = importlib.util.spec_from_file_location("purge", path)
    purge = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(purge)
    issues = [{"number": 1, "createdAt": "2026-12-03T09:29:41Z"}, {"number": 2, "createdAt": "2027-06-01T00:00:00Z"}]
    assert purge.expired(issues, 365, datetime(2027, 12, 3, 9, 0, tzinfo=timezone.utc)) == []
    assert [i["number"] for i in purge.expired(issues, 365, datetime(2027, 12, 4, tzinfo=timezone.utc))] == [1]
