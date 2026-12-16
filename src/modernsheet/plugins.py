"""Link import plugins (SPEC §9h): what a web page of some site holds, as a song, described by data and never by code.

A plugin is a .zip (or a bare plugin.json) whose `plugin.json` says which links it takes (`match`), which part of the
page holds the song (`extract`: a tag, its class or id, optionally inside another tag) and what that text is (`as`:
chords over the words, ChordPro, a chordsheet.com source or a .chs); the app reads the page and hands the text to the
importer it already has for that kind. Nothing of a plugin is ever run: it can only say "take this part of this page
and read it as X", so it is safe to install one written by someone else, and the app may load plugins on any store.

    {"id": "it.esempio.accordi", "name": "Accordi da esempio.it", "author": "…", "version": "1.0.0",
     "created": "2026-12-16", "plugin_format": 1, "match": ["https://www.esempio.it/*"],
     "extract": {"inside": "pre", "tag": "div", "class": "chiave"}, "as": "chords_over", "title": "from_url"}

Installed plugins live in a folder of the app's data, outside the library (they are not synced): one folder per plugin,
named by its id, with its plugin.json, and a `disabled` file when it is switched off. Standard library only."""
from __future__ import annotations

import fnmatch
import io
import json
import re
import shutil
import urllib.error
import urllib.parse
import urllib.request
import zipfile
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path

from .i18n import tr

FORMAT = 1                                   # plugin_format this app reads
MANIFEST = "plugin.json"
OFF = "disabled"                             # the marker file of a plugin switched off
KINDS = {"chords_over": "chords", "chordpro": "chordpro", "chordsheet": "chordsheet", "chs": "chs"}   # as → import kind
ID_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{2,63}$")
MAX_ZIP = 1_000_000                          # bytes: a plugin is a small text file
MAX_PAGE = 5_000_000
AGENT = "Mozilla/5.0 (Macintosh; Intel Mac OS X 14_0) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Safari/605.1.15"


class PluginError(ValueError):
    """A plugin that cannot be installed or a page it cannot read: the message is for the user."""


@dataclass(frozen=True)
class Rule:
    """A part of a page: the elements `tag` (with `cls` among their classes, `id` as their id), inside a `inside`
    element if given; their texts joined by `join`; `pattern`, a regular expression, keeps its first group (or the
    match) of the result."""
    tag: str
    cls: str = ""
    id: str = ""
    inside: str = ""
    join: str = "\n\n"
    pattern: str = ""


@dataclass
class Plugin:
    id: str
    name: str
    version: str
    match: list[str]
    extract: Rule
    kind: str                                # an import kind: chords | chordpro | chordsheet | chs
    title: Rule | str = "from_url"           # a Rule, "from_url" or ""
    artist: Rule | str = ""
    author: str = ""
    created: str = ""
    description: str = ""
    homepage: str = ""
    enabled: bool = True
    manifest: dict = field(default_factory=dict, repr=False)

    def matches(self, link: str) -> bool:
        link = link.strip()
        return bool(re.match(r"https?://", link, re.I)) and any(
            fnmatch.fnmatch(link.lower(), p.lower()) for p in self.match)


# ---- the manifest
def _text(data: dict, key: str, required: bool = False, limit: int = 200) -> str:
    v = data.get(key, "")
    if not isinstance(v, str) or len(v) > limit or (required and not v.strip()):
        raise PluginError(tr("plg.bad_field", field=key))
    return v.strip()


def _rule(v, key: str) -> Rule:
    if not isinstance(v, dict) or not isinstance(v.get("tag"), str) or not re.fullmatch(r"[a-zA-Z][a-zA-Z0-9]*",
                                                                                        v["tag"]):
        raise PluginError(tr("plg.bad_field", field=key))
    words = {}
    for name, attr in (("class", "cls"), ("id", "id"), ("inside", "inside"), ("join", "join"), ("pattern", "pattern")):
        if name in v:
            if not isinstance(v[name], str) or len(v[name]) > 300:
                raise PluginError(tr("plg.bad_field", field=f"{key}.{name}"))
            words[attr] = v[name]
    if words.get("pattern"):
        try:
            re.compile(words["pattern"])
        except re.error as err:
            raise PluginError(tr("plg.bad_field", field=f"{key}.pattern")) from err
    return Rule(tag=v["tag"].lower(), **words)


def site_pattern(p: str) -> bool:
    """Whether a `match` pattern names a site: http(s), a host with a dot and no wildcard but a leading "*.", a path."""
    m = re.match(r"https?://([^/]+)/", p, re.I)
    host = m.group(1).removeprefix("*.") if m else ""
    return bool(host) and "*" not in host and "." in host.strip(".")


def parse_manifest(data) -> Plugin:
    """The plugin a plugin.json describes, checked; PluginError says what is wrong."""
    if not isinstance(data, dict):
        raise PluginError(tr("plg.no_manifest"))
    if data.get("plugin_format") != FORMAT:
        raise PluginError(tr("plg.bad_format", n=data.get("plugin_format")))
    pid = _text(data, "id", required=True, limit=64)
    if not ID_RE.match(pid):
        raise PluginError(tr("plg.bad_field", field="id"))
    match = data.get("match")
    if not isinstance(match, list) or not match or not all(isinstance(p, str) and site_pattern(p) for p in match):
        raise PluginError(tr("plg.bad_field", field="match"))       # every pattern names a site: no bare "*"
    kind = KINDS.get(data.get("as"))
    if kind is None:
        raise PluginError(tr("plg.bad_field", field="as"))
    title = data.get("title", "from_url")
    artist = data.get("artist", "")
    return Plugin(
        id=pid, name=_text(data, "name", required=True), version=_text(data, "version", required=True, limit=40),
        match=list(match), extract=_rule(data.get("extract"), "extract"), kind=kind,
        title=title if title in ("from_url", "") else _rule(title, "title"),
        artist="" if artist == "" else _rule(artist, "artist"),
        author=_text(data, "author"), created=_text(data, "created", limit=40),
        description=_text(data, "description", limit=1000), homepage=_text(data, "homepage", limit=500),
        manifest=data)


def read_package(data: bytes) -> Plugin:
    """The plugin in a .zip (its plugin.json at the top, or in its one folder) or in a bare plugin.json."""
    if len(data) > MAX_ZIP:
        raise PluginError(tr("plg.too_big"))
    if data[:2] == b"PK":
        try:
            with zipfile.ZipFile(io.BytesIO(data)) as z:
                names = [n for n in z.namelist() if n.split("/")[-1] == MANIFEST and n.count("/") <= 1
                         and not n.startswith(("/", "__MACOSX"))]
                if len(names) != 1 or z.getinfo(names[0]).file_size > MAX_ZIP:
                    raise PluginError(tr("plg.no_manifest"))
                raw = z.read(names[0])
        except zipfile.BadZipFile as err:
            raise PluginError(tr("plg.no_manifest")) from err
    else:
        raw = data
    try:
        manifest = json.loads(raw.decode("utf-8-sig"))
    except (UnicodeDecodeError, ValueError) as err:
        raise PluginError(tr("plg.no_manifest")) from err
    return parse_manifest(manifest)


# ---- installed plugins
def installed(folder: Path | None) -> list[Plugin]:
    """The plugins installed in `folder`, by name; a broken one is left out."""
    out = []
    if folder is None or not folder.is_dir():
        return out
    for d in sorted(folder.iterdir()):
        try:
            p = parse_manifest(json.loads((d / MANIFEST).read_text(encoding="utf-8")))
        except (OSError, ValueError):
            continue
        if p.id == d.name:
            p.enabled = not (d / OFF).exists()
            out.append(p)
    return sorted(out, key=lambda p: p.name.lower())


def install(folder: Path, data: bytes) -> tuple[Plugin, Plugin | None]:
    """Install the plugin in `data` (read_package) into `folder`: (the plugin, the one of the same id it replaced, or
    None). A replaced plugin keeps being switched on or off as it was."""
    plugin = read_package(data)
    old = next((p for p in installed(folder) if p.id == plugin.id), None)
    d = folder / plugin.id
    d.mkdir(parents=True, exist_ok=True)
    (d / MANIFEST).write_text(json.dumps(plugin.manifest, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    plugin.enabled = old.enabled if old else True
    return plugin, old


def set_enabled(folder: Path, pid: str, on: bool):
    marker = folder / pid / OFF
    if on:
        marker.unlink(missing_ok=True)
    elif marker.parent.is_dir():
        marker.write_text("", encoding="utf-8")


def remove(folder: Path, pid: str):
    if ID_RE.match(pid) and (folder / pid).is_dir():
        shutil.rmtree(folder / pid)


# ---- reading a page
class _Grab(HTMLParser):
    """The text of every element a Rule names (nested ones of the same tag inside it included), <br> as new lines."""

    def __init__(self, rule: Rule):
        super().__init__(convert_charrefs=True)
        self.rule = rule
        self.inside = 0              # how many `inside` elements we are in
        self.depth = 0               # `tag` elements open inside the current match (0: not in one)
        self.parts: list[list[str]] = []

    def handle_starttag(self, tag, attrs):
        r = self.rule
        if r.inside and tag == r.inside:
            self.inside += 1
        if tag == r.tag:
            if self.depth:
                self.depth += 1
            else:
                a = dict(attrs)
                if (not r.inside or self.inside) and (not r.cls or r.cls in (a.get("class") or "").split()) \
                        and (not r.id or a.get("id") == r.id):
                    self.depth = 1
                    self.parts.append([])
        if tag == "br" and self.depth:
            self.parts[-1].append("\n")

    def handle_startendtag(self, tag, attrs):
        if tag == "br" and self.depth:
            self.parts[-1].append("\n")
        elif tag != "br":
            self.handle_starttag(tag, attrs)
            self.handle_endtag(tag)

    def handle_endtag(self, tag):
        if tag == self.rule.tag and self.depth:
            self.depth -= 1
        if self.rule.inside and tag == self.rule.inside:
            self.inside = max(0, self.inside - 1)

    def handle_data(self, data):
        if self.depth:
            self.parts[-1].append(data)


def extract(page: str, rule: Rule) -> str:
    """The text of the part of `page` the rule names: the spaces and new lines kept (in a <pre> they put the chords over
    their syllables), the lines' ends trimmed, several parts joined by the rule's `join`; "" if there is none."""
    g = _Grab(rule)
    g.feed(page)
    g.close()
    texts = []
    for p in g.parts:
        text = "".join(p).replace("\r\n", "\n").replace("\r", "\n").replace("\xa0", " ")
        text = "\n".join(line.rstrip() for line in text.split("\n")).strip("\n")
        if text.strip():
            texts.append(text)
    out = rule.join.join(texts)
    if out and rule.pattern:
        m = re.search(rule.pattern, out, re.S)
        out = (m.group(1) if m and m.groups() else m.group(0) if m else "").strip("\n")
    return out


def title_from_url(link: str) -> str:
    """"…/titolo-del-brano/" → "Titolo del brano"."""
    last = [p for p in urllib.parse.urlparse(link).path.split("/") if p]
    stem = re.sub(r"\.(html?|php|aspx?)$", "", urllib.parse.unquote(last[-1]), flags=re.I) if last else ""
    stem = re.sub(r"\s+", " ", re.sub(r"[_\-]+", " ", stem)).strip()
    return stem[:1].upper() + stem[1:]


def fetch_page(link: str, open_url=urllib.request.urlopen) -> str:
    """The HTML of a page, in its charset."""
    req = urllib.request.Request(link, headers={"User-Agent": AGENT, "Accept-Language": "it,en;q=0.8"})
    try:
        with open_url(req, timeout=30) as resp:
            data = resp.read(MAX_PAGE)
            charset = resp.headers.get_content_charset() if getattr(resp, "headers", None) else None
    except urllib.error.HTTPError as err:
        raise PluginError(f"HTTP {err.code}") from err
    except (urllib.error.URLError, OSError) as err:
        raise PluginError(str(getattr(err, "reason", err))) from err
    if not charset:
        m = re.search(rb'<meta[^>]+charset=["\']?([\w-]+)', data[:4000], re.I)
        charset = m.group(1).decode() if m else "utf-8"
    try:
        return data.decode(charset, "replace")
    except LookupError:
        return data.decode("utf-8", "replace")


@dataclass
class Fetched:
    """What a link gave, for the importer of its kind (import kind, text, title, artist, the link): every link importer
    gives one (link_import.LinkImporter.fetch)."""
    kind: str
    text: str
    title: str = ""
    artist: str = ""
    origin: str = ""


def run(plugin: Plugin, link: str, fetch=fetch_page) -> Fetched:
    """Read the page of `link` with the plugin: its song's text, title and artist."""
    page = fetch(link)
    text = extract(page, plugin.extract)
    if not text.strip():
        raise PluginError(tr("plg.nothing", name=plugin.name))

    def one_line(rule) -> str:
        if rule == "from_url":
            return title_from_url(link)
        if isinstance(rule, Rule):
            return re.sub(r"\s+", " ", extract(page, rule)).strip()
        return ""
    return Fetched(plugin.kind, text + "\n", one_line(plugin.title), one_line(plugin.artist), link.strip())
