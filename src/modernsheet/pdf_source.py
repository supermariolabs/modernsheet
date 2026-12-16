"""The .chs a song's PDF carries (SPEC §7): attached to the PDF of a single song as an embedded file, when the song
stands by itself (it cites no other file); found again when such a PDF is imported, to become the song once more.

Standard library only, besides reportlab's PDF objects when writing. The attachment is a PDF embedded file (the
catalog's /Names /EmbeddedFiles), its stream marked with the subtype `text/x-modernsheet-chs`: viewers list it among
the document's attachments, and it is found again by that mark (a stream's dictionary is never inside an object
stream, so it is found even in a PDF saved again by another program, as long as the stream is plain or Flate).
"""
from __future__ import annotations

import re
import zlib

SUBTYPE = b"/text#2Fx-modernsheet-chs"      # the stream's /Subtype: the MIME type, its slash written #2F
TAG = "pdf"                                  # the tag of a song imported from a PDF (SPEC §9)
_TAGS = re.compile(r"^(\s*\{\s*tags\s*:)(.*)\}\s*$", re.I)


def standalone(text: str) -> bool:
    """Whether the song stands by itself and has something in it: it cites no file ({ext} or {draft}, {musicxml}:
    library.cited_files, the same files that go with it when it is copied or zipped)."""
    from .library import cited_files
    return bool(text.strip()) and not cited_files(text)


def song_name(text: str, fallback: str) -> str:
    """The file name of the song attached to a PDF, when it is imported: its title, as the app names a song's files
    (the PDF's own name may carry a transposition, "Title_+2"), else `fallback`."""
    from .library import safe_filename
    m = re.search(r"^\s*\{\s*(?:title|t)\s*:\s*(.*?)\s*\}\s*$", text, re.M | re.I)
    title = safe_filename(m.group(1)) if m and m.group(1).strip() else ""
    return f"{title or fallback}.chs"


def attach(c, text: str, name: str) -> None:
    """Attach `text` to the PDF being written on the reportlab canvas `c`, as the embedded file `name`."""
    from reportlab.pdfbase import pdfdoc as P

    class Raw(P.PDFObject):                  # a name written as it is (reportlab would escape the #)
        def __init__(self, raw: bytes):
            self.raw = raw

        def format(self, document):
            return self.raw

    data = text.encode("utf-8")
    doc = c._doc
    stream = P.PDFStream(P.PDFDictionary({"Type": P.PDFName("EmbeddedFile"), "Subtype": Raw(SUBTYPE),
                                          "Params": P.PDFDictionary({"Size": len(data)})}),
                         content=data, filters=[P.PDFZCompress])
    spec = P.PDFDictionary({"Type": P.PDFName("Filespec"), "F": P.PDFString(name), "UF": P.PDFString(name),
                            "Desc": P.PDFString("Modern Sheet"), "EF": P.PDFDictionary({"F": doc.Reference(stream)})})
    doc.Catalog.Names = P.PDFDictionary({"EmbeddedFiles": P.PDFDictionary(
        {"Names": P.PDFArray([P.PDFString(name), doc.Reference(spec)])})})


def attached(data: bytes) -> str | None:
    """The .chs attached to a PDF by Modern Sheet (attach), or None: not a Modern Sheet PDF, or unreadable."""
    at = data.find(SUBTYPE)
    if at < 0:
        return None
    head = data.rfind(b"obj", 0, at)
    begin = data.find(b"stream", at)
    if head < 0 or begin < 0:
        return None
    end = data.find(b"endstream", begin)
    if end < 0:
        return None
    body = data[begin + len(b"stream"):end]
    body = body[2:] if body.startswith(b"\r\n") else body[1:] if body[:1] in (b"\n", b"\r") else body
    filters = data[head:begin]
    try:
        if b"/FlateDecode" in filters:
            body = zlib.decompressobj().decompress(body)
        elif b"/Filter" in filters:
            return None                      # another filter: not ours
        return body.decode("utf-8")
    except (zlib.error, UnicodeDecodeError):
        return None


HEADER = ("title", "subtitle", "artist", "composer", "key", "time", "tempo", "capo", "tags", "link")


def header(text: str) -> list[str]:
    """The song's descriptive lines (HEADER: title, artist, key, time, tempo, tags, links…), the first of each (a
    later {key} or {time} is a change in the song), as written: the header of a song that is the PDF as an external
    file (library.new_draft, SPEC §8.2g). The title first, if there is one."""
    out = [ln.strip() for _, ln in _header_lines(text)]
    return sorted(out, key=lambda ln: not re.match(r"\{\s*title\s*:", ln))


def _header_lines(text: str) -> list[tuple[int, str]]:
    out, seen = [], set()
    for i, ln in enumerate(text.split("\n")):
        m = re.match(r"\s*\{\s*([a-z_]+)\s*:.*\}\s*$", ln)
        if m and m.group(1).lower() in HEADER and (m.group(1).lower() not in seen or m.group(1).lower() == "link"):
            seen.add(m.group(1).lower())
            out.append((i, ln))
    return out


def commented_rest(text: str) -> list[str]:
    """The rest of the song (all but the lines header takes and its {format}, {created}, {modified}), every line
    commented out with "# ": kept under the header of a song that is the PDF as an external file, to be taken up
    again by removing the #s (SPEC §8.2g)."""
    taken = {i for i, _ in _header_lines(text)}
    lines = [ln for i, ln in enumerate(text.split("\n")) if i not in taken
             and not re.match(r"\s*\{\s*(format|created|modified)\s*:", ln, re.I)]
    while lines and not lines[-1].strip():
        lines.pop()
    while lines and not lines[0].strip():
        lines.pop(0)
    return [f"# {ln}" if ln.strip() else "#" for ln in lines]


def tagged(text: str, tag: str = TAG) -> str:
    """The song with `tag` among its {tags} (added to its line, or a new line after the title, else at the top)."""
    from .formats.v1 import split_tags
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        m = _TAGS.match(ln)
        if m:
            if tag not in split_tags(m.group(2)):
                lines[i] = f"{m.group(1)} {', '.join(split_tags(m.group(2)) + [tag])}}}"
            return "\n".join(lines)
    at = next((i + 1 for i, ln in enumerate(lines) if re.match(r"\s*\{\s*(title|t)\s*:", ln)), None)
    if at is None:
        at = next((i + 1 for i, ln in enumerate(lines) if re.match(r"\s*\{\s*format\s*:", ln)), 0)
    lines.insert(at, f"{{tags: {tag}}}")
    return "\n".join(lines)
