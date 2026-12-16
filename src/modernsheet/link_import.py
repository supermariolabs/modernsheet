"""The importers of a pasted link (SPEC §9h): one list, the same functions for each. Built in: iReal Pro (irealb://
links, SPEC §9c) and chordsheet.com (public links, SPEC §9); then the installed plugins that are switched on (plugins.py),
in the order of their names. The first that takes a link imports it.

Each importer has an `id`, a `name`, `says(link)` (what the import window says about a link it takes, or None) and
`fetch(link)`, which gives a plugins.Fetched: an import kind the app already knows (ireal, chordsheet, chordpro, chords,
chs) with its text, title, artist and the link."""
from __future__ import annotations

from . import chordsheet_com, ireal, plugins
from .i18n import tr
from .plugins import Fetched, Plugin


class LinkImporter:
    id = ""
    name = ""
    builtin = True

    def says(self, link: str) -> str | None:
        raise NotImplementedError

    def fetch(self, link: str) -> Fetched:
        raise NotImplementedError


class IrealImporter(LinkImporter):
    """irealb:// links, one song or a playlist: the links themselves are the text (ireal.import_text)."""
    id, name = "ireal", "iReal Pro"

    def says(self, link):
        tunes = ireal.read(link)
        if not tunes:
            return None
        return tr("ireal.found_one", title=tunes[0].title) if len(tunes) == 1 else \
            tr("ireal.found", n=len(tunes), name=tunes[0].playlist or "iReal Pro")

    def fetch(self, link):
        return Fetched("ireal", link)


class ChordsheetImporter(LinkImporter):
    """A public chordsheet.com link: its source read from the site now, once, without a login."""
    id, name = "chordsheet", "chordsheet.com"

    def says(self, link):
        code = chordsheet_com.public_code(link)
        return tr("csm.link_ok", code=code) if code else None

    def fetch(self, link):
        text, title, artist = chordsheet_com.fetch_public(link)
        if not text.strip():
            raise chordsheet_com.SiteError(tr("csm.empty"))
        return Fetched("chordsheet", text, title, artist, link.strip())


class PluginImporter(LinkImporter):
    """An installed plugin: the part of the page it names, read as its kind (plugins.run)."""
    builtin = False

    def __init__(self, plugin: Plugin, fetch_page=None):
        self.plugin, self.fetch_page = plugin, fetch_page        # None: plugins.fetch_page, looked up when used
        self.id, self.name = plugin.id, plugin.name

    def says(self, link):
        return tr("plg.link_ok", name=self.plugin.name) if self.plugin.matches(link) else None

    def fetch(self, link):
        return plugins.run(self.plugin, link, self.fetch_page or plugins.fetch_page)


BUILTIN = (IrealImporter(), ChordsheetImporter())


def link_importers(installed: list[Plugin] | None = None) -> list[LinkImporter]:
    """The built-in importers, then the plugins switched on."""
    return [*BUILTIN, *(PluginImporter(p) for p in installed or [] if p.enabled)]


def for_link(link: str, importers: list[LinkImporter]) -> tuple[LinkImporter, str] | None:
    """The first importer that takes `link`, and what it says about it; None if none does."""
    for imp in importers:
        said = imp.says(link)
        if said:
            return imp, said
    return None
