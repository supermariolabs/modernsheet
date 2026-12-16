"""Parser for the .chs format, version 2 ({format: v2}) → Song model.

Format 2 is format 1 (formats/v1.py) with the beat symbols of SPEC §2.4, written in place of a chord and taking
beats as a chord does: [_] a beat with no chord (not printed, but a place of its own in the visual editor),
[/] a slash, [%] a repeat sign; the stop (no chord) is written [N.C.]. What changes meaning (so a new format):
in format 1 [/] was the stop, and commas in a chord ([C,,,]) were rhythm strokes, which format 2 does not have
(a [/] per beat says the same). UPGRADES[1] (formats/__init__.py) rewrites a format-1 source as format 2."""
from __future__ import annotations

from pathlib import Path

from . import v1
from ..model import Song


class Parser(v1.Parser):
    SYMBOLS = ("_", "/", "%")
    STOP = "N.C."
    STROKES = False

    def directive(self, body: str) -> None:
        """{orientation: portrait|landscape} (0.68.1, SPEC §4.2): the sheet upright or sideways, the song's own.
        {view: chords} (0.72, SPEC §4.9b): the song as a grid of chords; the other views as in format 1."""
        name, value = v1.split_directive(body)
        if name in ("ext", "draft"):            # SPEC §2.2c: the external file the song is in ({ext} from 0.107,
            self.draft(value, name)             # {draft} from 0.82, read the same)
            return
        if name == "highlight":                 # 0.111, SPEC §2.2d: a highlighter stroke over the external PDF
            from .. import marks
            m = marks.parse(value)
            if isinstance(m, str):
                self.warn(f"highlight: {m}")
            else:
                self.song.draft_marks.append(m)
            return
        if name == "ink":                       # 0.114, SPEC §2.2d: a line written by hand over the external PDF
            from .. import marks
            m = marks.parse(value, ink=True)
            if isinstance(m, str):
                self.warn(f"ink: {m}")
            else:
                self.song.draft_marks.append(m)
            return
        if name == "whiteout":                  # 0.116, SPEC §2.2d: a white marker's stroke, covering the PDF's page
            from .. import marks
            m = marks.parse_whiteout(value)
            if isinstance(m, str):
                self.warn(f"whiteout: {m}")
            else:
                self.song.draft_marks.append(m)
            return
        if name == "pen":                       # 0.112, SPEC §2.2d: a note written with a pen over the external PDF
            from .. import marks
            n = marks.parse_pen(value)
            if isinstance(n, str):
                self.warn(f"pen: {n}")
            else:
                self.song.draft_notes.append(n)
            return
        if name == "pdf_notes":                 # 0.121, SPEC §2.2d: the notes over an external PDF shown or hidden
            if self.song.sections:
                self.warn("{pdf_notes} applies to the whole song: write it in the header, before the first section")
            v = value.strip().lower()
            if v in ("show", "hide"):
                self.song.meta["pdf_notes"] = v
            else:
                self.warn(f"pdf_notes '{value}': expected show or hide")
            return
        if name == "voicings":                  # 0.80, SPEC §2.4c: piano keyboards on the sheet
            if self.song.sections:
                self.warn("{voicings} applies to the whole song: write it in the header, before the first section")
            v = value.strip().lower()
            if v in ("hide", "show", "all"):
                self.song.meta["voicings"] = v
            else:
                self.warn(f"voicings '{value}': expected hide, show or all")
            return
        if name == "theme" and value.strip().lower() == "grid":    # 0.86, SPEC §4: the grid of chords
            self.song.meta["theme"] = "grid"
            return
        if name == "view" and value.strip().lower() == "chords":
            self.song.meta["view"] = "chords"
            return
        if name != "orientation":
            return super().directive(body)
        if self.song.sections:
            self.warn("{orientation} applies to the whole song: write it in the header, before the first section")
        v = value.strip().lower()
        if v in ("portrait", "landscape"):
            self.song.meta["orientation"] = v
        else:
            self.warn(f"orientation '{value}': expected portrait or landscape")

    def parse(self) -> Song:
        song = super().parse()
        if song.draft_pdf and self.transpose:         # a Modern Sheet PDF moves too: its song, transposed (SPEC §2.2c)
            song.draft_pdf_song = self.pdf_song(song.draft_pdf)
        if (song.draft_marks or song.draft_notes) and not song.draft_file.lower().endswith(".pdf"):
            self.warn(f"{'highlight' if song.draft_marks else 'pen'}: only over the pages of an external PDF "
                      "({ext: file.pdf})")
        if song.draft_text:                             # a chordsheet.com source: a chart of its own (SPEC §2.2c)
            from .. import chordsheet_com
            from ..theory import transpose_key
            if chordsheet_com.is_source(song.draft_text):
                m = song.meta
                conv = chordsheet_com.convert(song.draft_text)
                if "\n{title: " not in conv.chs:      # the song's header where the source has no title of its own
                    conv = chordsheet_com.convert(song.draft_text, title=m.get("title", ""),
                                                  subtitle=m.get("subtitle", ""),
                                                  artist=m.get("artist") or m.get("composer", ""),
                                                  # as written: the chart is transposed when it is parsed
                                                  key=transpose_key(m["key"], -self.transpose)
                                                  if song.key_written and m.get("key") else "")
                song.draft_song = parse(conv.chs, self.transpose)
                song.draft_text = None
                return song
        if song.draft_text and self.transpose:          # the chords of a draft's text move too (SPEC §2.2c)
            from ..chords_over import transpose_text
            song.draft_text = transpose_text(song.draft_text, self.transpose,
                                             song.meta.get("key", "") if song.key_written else "")
        return song

    def pdf_song(self, path: str) -> Song | None:
        """The song attached to a Modern Sheet PDF (pdf_source), transposed as this one; None for another PDF."""
        from .. import pdf_source
        from ..parser import parse
        try:
            chs = pdf_source.attached(Path(path).read_bytes())
        except OSError:
            return None
        if chs is None or not pdf_source.standalone(chs):
            return None
        sub = parse(chs, self.transpose)
        self.song.warnings.extend(f"ext: {w}" for w in sub.warnings)
        return sub

    DRAFT_RE = v1.re.compile(r'(?:\$tmp\s*=\s*)?(?:"([^"]+)"|(.+))$')   # "$tmp=" of the first {draft}: optional
    DRAFT_TYPES = (".txt", ".pdf")              # .pdf: its pages drawn where the platform can (pdf_pages.py)

    def draft(self, value: str, name: str = "ext") -> None:
        """{ext: file} (or {draft: $tmp=file}, as before; "$tmp=" may be there or not, from 0.108.4): the external file the song is in while the .chs is not written
        yet, relative to the song's folder (an absolute path is read too, on that computer)."""
        if self.song.sections:
            self.warn(f"{{{name}}} applies to the whole song: write it in the header, before the first section")
        self.song.draft = True
        value = value.strip()
        if not value:
            return
        m = self.DRAFT_RE.match(value)
        if not m:
            self.warn(f"{name} '{value}': expected {{{name}: file.txt}}")
            return
        file = (m.group(1) or m.group(2)).strip()
        self.song.draft_file = file
        if Path(file).suffix.lower() not in self.DRAFT_TYPES:
            self.warn(f"{name} '{file}': only .txt and .pdf files are shown")
            return
        path = (self.base_dir / file).resolve()
        if path.suffix.lower() == ".pdf":
            if path.is_file():
                self.song.draft_pdf = str(path)
            else:
                self.warn(f"{name} '{file}': file not found")
            return
        if path in self.files:
            data = self.files[path]
            self.song.draft_text = data.decode("utf-8", errors="replace") if isinstance(data, bytes) else data
            self.song.draft_source = self.song.draft_text
            return
        try:
            self.song.draft_text = path.read_bytes().decode("utf-8", errors="replace")
            self.song.draft_source = self.song.draft_text
        except OSError:
            self.warn(f"{name} '{file}': file not found")

    VOICING_RE = v1.re.compile(r"(?<!\S)\$(\w+)=(\S*)")

    def event(self, raw: str):
        """A chord token as in format 1, plus a piano voicing (0.77, SPEC §2.4c): $left=3,7 $right=9,b5, the
        degrees of the chord each hand plays, separated by commas."""
        hands: dict[str, list[str]] = {}

        def take(m) -> str:
            hand, value = m.group(1).lower(), m.group(2)
            if hand not in ("left", "right"):
                self.warn(f"'${m.group(1)}': a voicing is $left=… or $right=…")
                return " "
            from ..voicing import read_degrees
            good, bad = read_degrees(value)
            for b in bad:
                self.warn(f"${hand}: '{b}' is not a degree (1-13, with b or # before it: 3,7 or 9,b5)")
            hands[hand] = good
            return " "
        if "$" in raw:
            note = v1.re.search(r'"[^"]*"?', raw)
            if note:                                    # a "$" inside an annotation is text
                raw = self.VOICING_RE.sub(take, raw[:note.start()]) + note.group(0) + \
                    self.VOICING_RE.sub(take, raw[note.end():])
            else:
                raw = self.VOICING_RE.sub(take, raw)
        e = super().event(raw)
        if hands:
            if e.chord in (None, "/", self.STOP) or e.symbol:
                self.warn("a voicing ($left, $right) needs a chord")
            else:
                e.left, e.right = tuple(hands.get("left", ())), tuple(hands.get("right", ()))
                self.read_events[-1].left, self.read_events[-1].right = e.left, e.right
        return e

    def musicxml_measures(self, path: Path, file: str, opts: str) -> list[dict]:
        """{musicxml: file | 3-6 part=2} (SPEC §2.12): the part chosen by number or name (part="Voce"), chord
        symbols from another part when it has none, a warning when the file has several parts and none is chosen."""
        from ..musicxml import measure_range, read_musicxml, split_options
        span, part = split_options(opts)
        measures, warnings = read_musicxml(path, self.files.get(path), part=part, parts_aware=True)
        for w in warnings:
            self.warn(f"musicxml '{file}': {w}")
        return measure_range(measures, span)


def parse(text: str, transpose: int = 0, base_dir: Path | str | None = None,
          files: dict[Path, str] | None = None) -> Song:
    """base_dir: folder used to resolve {musicxml: …} paths (usually the .chs file's folder)."""
    return Parser(text, transpose, Path(base_dir) if base_dir else None, files).parse()


TOKEN = v1.re.compile(r"\[([^\]\n]*)\]")
# inside a chord token: anticipations, an optional "(", the name, then ")" "?" ":dur" "~" "," in any order, the rest
INSIDE = v1.re.compile(r'^(?P<pre><{0,2}\(?)(?P<name>[^\s:()~,?"<]*)(?P<post>[)?:\d.~,]*)(?P<rest>.*)$', v1.re.S)


def from_v1(text: str) -> str:
    """A format-1 source rewritten for format 2 (UPGRADES[1]): the stop [/] becomes [N.C.]; a chord with rhythm
    strokes, [C,,], becomes the chord and a [/] for each stroke, sharing the beats format 1 gave the chord
    ([C:1] [/:1] [/:1] in a bar where the C lasted 3), so the bar keeps its rhythm. Comments, notes and MIDI
    blocks are left as they are; so is everything else."""
    song = v1.parse(text)
    by_line: dict[int, list] = {}                 # source line -> the events written there, in order
    for sec in song.sections:
        if sec.is_ref:
            continue
        for b in sec.bars:
            if b.notation is None:
                by_line.setdefault(b.line, []).extend(
                    (e, b.den) for e in b.events if e.chord is not None or e.symbol)
    out, block = [], None
    for n, raw in enumerate(text.split("\n"), 1):
        s = raw.strip().lower().replace(" ", "")
        if block or s.startswith("#"):
            out.append(raw)
            block = None if block and s.startswith(f"{{end_of_{block}") else block
            continue
        if s.startswith("{start_of_notes") or s.startswith("{start_of_midi"):
            block = "notes" if "notes" in s else "midi"
            out.append(raw)
            continue
        events = iter(by_line.get(n, []))
        line = v1.escape_line(raw)

        def rewrite(m) -> str:
            inside = m.group(1)
            ev = next(events, None)
            p = INSIDE.match(inside.strip())
            if not p:
                return m.group(0)
            pre, name, post, rest = p.group("pre"), p.group("name"), p.group("post"), p.group("rest")
            if name == "/":
                return "[" + pre + "N.C." + post + rest + "]"
            strokes = post.count(",")
            if not strokes or ev is None or not ev[0].dur:
                return m.group(0)
            event, den = ev
            unit = 4 / den                             # quarters in a written beat
            beats = event.dur / unit                   # the chord's beats in format 1
            share = max(0.5, int(beats / (strokes + 1) * 2 + 1e-9) / 2)
            first = beats - share * strokes
            post = post.replace(",", "")
            post = v1.re.sub(r":[\d.]+", "", post)
            chord = "[" + pre + name + post + f":{first:g}" + rest + "]"
            return chord + "\x00" + "".join(f" [/:{share:g}]" for _ in range(strokes)) + "\x00"
        line = TOKEN.sub(rewrite, line)

        def after_words(m) -> str:                     # the chord's lyrics stay with it: the slashes go after them
            slashes, words = m.group(1), m.group(2)
            return words.rstrip() + slashes + words[len(words.rstrip()):] if words.strip() else slashes + words
        line = v1.re.sub(r"\x00(.*?)\x00([^\[|\x00]*)", after_words, line)
        out.append("".join("\\" + v1._UNESC[c] if c in v1._UNESC else c for c in line))
    return "\n".join(out)
