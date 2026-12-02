"""Import from a chordsheet.com account: log in, list the user's chord sheets, read their sources.

chordsheet.com has no API: this reads the same pages a browser does (standard library only). It is part
of the command-line tool, not of the app (store rules on third-party logins, SPEC §8.6). The password is
used for the login and never stored; the session cookies live in memory only. Sources are read one at a
time with a short pause, to be gentle with the site. The conversion itself is convert.convert (SPEC §9).
"""
from __future__ import annotations

import html
import http.cookiejar
import re
import time
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import dataclass, field

from modernsheet.formats import parse

from modernsheet.chordsheet_com import SiteError, convert, parse_source_page

BASE = "https://www.chordsheet.com"
USER_AGENT = "ModernSheet/1.0 (chordsheet.com import)"
PAUSE = 0.25                         # seconds between two song pages


class LoginFailed(Exception):
    """Wrong email or password (the site shows the login form again)."""


@dataclass
class RemoteSong:
    id: str
    slug: str
    title: str
    artist: str = ""

    @property
    def url(self) -> str:
        return f"/song/{self.id}/{self.slug}"


@dataclass
class Fetched:
    song: RemoteSong
    source: str                      # the chord sheet's source text ("" for an empty sheet)
    props: dict[str, str] = field(default_factory=dict)   # what the site keeps outside the text (parse_properties)
    notes: list[str] = field(default_factory=list)


@dataclass
class Converted:
    text: str                        # the .chs file
    problems: list[str]              # conversion notes and parser warnings ("empty" for an empty sheet)


def _text(fragment: str) -> str:
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", fragment)).split())


def parse_song_list(page: str) -> list[RemoteSong]:
    """The user's songs from "My Chord Sheets" (/song/): one card per song, with the title in an <h4>,
    the artist in an <h6> ("-" if none) and links to /song/<id>/<slug>. Without that markup, the
    links alone (title from the link's title attribute or the slug)."""
    songs: dict[str, RemoteSong] = {}
    for card in re.split(r'<div class="card[ "]', page)[1:]:
        m = re.search(r'href="/song/(?:png/)?(\d+)/([^"/.?#]+)"', card)
        if not m:
            continue
        sid, slug = m.groups()
        h4 = re.search(r"<h4[^>]*>(.*?)</h4>", card, re.S)
        h6 = re.search(r"<h6[^>]*>(.*?)</h6>", card, re.S)
        title = _text(h4.group(1)) if h4 else ""
        artist = _text(h6.group(1)) if h6 else ""
        songs.setdefault(sid, RemoteSong(sid, slug, title or slug.replace("-", " "), "" if artist == "-" else artist))
    if not songs:
        for m in re.finditer(r'<a [^>]*href="/song/(\d+)/([^"/.?#]+)"[^>]*>', page):
            sid, slug = m.groups()
            t = re.search(r'title="PDF preview of (.*?)(?: by (.*?))?"', m.group(0))
            title = html.unescape(t.group(1)) if t else slug.replace("-", " ")
            artist = html.unescape(t.group(2) or "") if t else ""
            songs.setdefault(sid, RemoteSong(sid, slug, title, "" if artist == "-" else artist))
    return list(songs.values())


SONG_URL_RE = re.compile(r"https?://(?:www\.)?chordsheet\.com/song/(?:[a-z-]+/)?(\d+)(?:/([^/?#.]+))?", re.I)


def song_from_url(url: str) -> RemoteSong | None:
    """The song an address of the site points to (preview, PNG, source or edit page), or None."""
    m = SONG_URL_RE.match(url.strip())
    return RemoteSong(m.group(1), m.group(2) or "song", "") if m else None


def _field(page: str, name: str) -> str:
    """The value of a field of the song form: an input's value or the text of a select's selected option."""
    n = re.escape(f'name="appbundle_song[{name}]"')
    m = re.search(rf"<input\b[^>]*{n}[^>]*>", page)
    if m:
        v = re.search(r'\bvalue="([^"]*)"', m.group(0))
        return html.unescape(v.group(1)).strip() if v else ""
    m = re.search(rf"<select\b[^>]*{n}[^>]*>(.*?)</select>", page, re.S)
    o = re.search(r"<option\b[^>]*\bselected\b[^>]*>(.*?)</option>", m.group(1), re.S) if m else None
    return _text(o.group(1)) if o else ""


def parse_properties(page: str) -> tuple[dict[str, str], list[str]]:
    """(key, tempo, time, subtitle, tags; notes) from a song's "advanced edit" page, which is only read. Empty
    fields are left out."""
    if 'name="appbundle_song[' not in page:
        raise SiteError("no song properties on the page")
    out, notes = {}, []
    m = re.match(r"([A-G][b#]?) (Major|Minor)", _field(page, "its_key"))
    if m:
        out["key"] = m.group(1) + ("m" if m.group(2) == "Minor" else "")
    bpm = re.match(r"\d+", _field(page, "bpm"))
    if bpm:
        out["tempo"] = bpm.group(0)
        unit = _field(page, "bpm_options")
        if "=" in unit and unit.split("=")[-1].strip() != "quarter note":
            notes.append(f"BPM riferito a un'altra figura ({unit.split('=')[-1].strip()}): da controllare.")
    m = re.fullmatch(r"(\d+):(\d+)", _field(page, "time_signature"))
    if m:
        out["time"] = f"{m.group(1)}/{m.group(2)}"
    sub = " - ".join(x for x in (_field(page, "style"), _field(page, "annotation")) if x)
    if sub:
        out["subtitle"] = sub.replace("{", "(").replace("}", ")")
    tags = _field(page, "tags").replace("{", "(").replace("}", ")")
    if tags:
        out["tags"] = tags
    tr = _field(page, "transpose")
    if tr.startswith(("up ", "down ")):
        notes.append(f"Sul sito il brano è trasposto ({tr}): qui gli accordi sono quelli del sorgente.")
    return out, notes


def to_chs(fetched: Fetched) -> Converted:
    """The .chs file for a song: converted, with a comment pointing to the original, and the tag
    import_warn when the conversion left notes or warnings (or the sheet is empty)."""
    s = fetched.song
    props = dict(fetched.props)
    tags = props.pop("tags", "")
    conv = convert(fetched.source, title=s.title, artist=s.artist, **props)
    problems = list(conv.notes) + fetched.notes + parse(conv.chs).warnings
    lines = conv.chs.split("\n")
    at = next(i for i, line in enumerate(lines) if line.startswith("{time:")) + 1
    extra = [f"# chordsheet.com: {s.url}"]
    if not fetched.source.strip():
        extra.append("# Sorgente vuoto su chordsheet.com: nessun accordo da importare.")
        problems.append("empty")
    extra += [f"#  - {n}" for n in fetched.notes]
    tags = ", ".join(x for x in (tags, "import_warn" if problems else "") if x)
    if tags:
        extra.insert(0, f"{{tags: {tags}}}")
    lines[at:at] = extra
    return Converted("\n".join(lines), problems)


def imported_ids(texts) -> set[str]:
    """chordsheet.com song ids already imported, from the "# chordsheet.com: /song/<id>/…" comments."""
    return {m.group(1) for t in texts for m in re.finditer(r"^# chordsheet\.com: /song/(\d+)/", t, re.M)}


class Client:
    """A logged-in session with chordsheet.com. `opener` (urllib-like, for the tests) defaults to a
    real one with an in-memory cookie jar; `pause` is the wait between two song pages."""

    def __init__(self, base: str = BASE, opener=None, pause: float = PAUSE, sleep=time.sleep):
        self.base = base.rstrip("/")
        self.opener = opener or urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(http.cookiejar.CookieJar()))
        self.pause, self.sleep = pause, sleep

    def _get(self, path: str, data: dict | None = None) -> tuple[str, str]:
        """(final URL, page) of a GET, or of a form POST when `data` is given."""
        body = urllib.parse.urlencode(data).encode() if data is not None else None
        req = urllib.request.Request(self.base + path, data=body, headers={"User-Agent": USER_AGENT})
        try:
            with self.opener.open(req, timeout=20) as r:
                return r.geturl(), r.read().decode("utf-8", "replace")
        except urllib.error.HTTPError as err:
            raise SiteError(f"HTTP {err.code}") from err
        except (urllib.error.URLError, OSError) as err:
            raise SiteError(str(getattr(err, "reason", err))) from err

    def login(self, email: str, password: str) -> None:
        _, page = self._get("/login")
        token = re.search(r'name="_csrf_token"\s+value="([^"]+)"', page)
        if not token:
            raise SiteError("login form not found")
        url, page = self._get("/login", {"_username": email, "_password": password,
                                          "_csrf_token": token.group(1)})
        if urllib.parse.urlparse(url).path.rstrip("/") == "/login" or 'name="_password"' in page:
            raise LoginFailed(email)

    def songs(self) -> list[RemoteSong]:
        url, page = self._get("/song/")
        if urllib.parse.urlparse(url).path.rstrip("/") == "/login":
            raise LoginFailed("")
        return parse_song_list(page)

    def fetch(self, song: RemoteSong) -> Fetched:
        _, page = self._get(f"/song/source/{song.id}?slug={urllib.parse.quote(song.slug)}")
        source, title, artist = parse_source_page(page)
        self.sleep(self.pause)
        try:                             # a GET: the page is read, the form never sent
            props, notes = parse_properties(self._get(f"/song/advanced-edit/{song.id}")[1])
        except SiteError as err:
            props, notes = {}, [f"Proprietà del brano non lette ({err}): tonalità, tempo e metro da controllare."]
        return Fetched(RemoteSong(song.id, song.slug, title or song.title, artist or song.artist), source, props, notes)

    def fetch_all(self, songs: list[RemoteSong], progress=None):
        """Fetch the songs one at a time (a short pause between them); yields (song, Fetched | error)."""
        for i, s in enumerate(songs):
            if i:
                self.sleep(self.pause)
            try:
                yield s, self.fetch(s)
            except SiteError as err:
                yield s, err
            if progress:
                progress(i + 1, len(songs))
