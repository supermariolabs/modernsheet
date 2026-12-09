"""Regression tests — MIDI commands: the {start_of_midi} block (SPEC §2.12d) and sending (§8.2b)."""
import sys
import time

import pytest

from modernsheet import midi, midi_out, parse, syntax
from modernsheet.settings import Settings

from helpers import nokey


def steps(text: str):
    return midi.read([(i, line) for i, line in enumerate(text.splitlines(), 1)])


def hexes(found):
    return [str(s) for s in found]


def test_midi_commands():
    found, problems = steps("""channel 2
bank 1 3
program 12
cc 7 100   # volume
CC 91 40
program 5 ch 10
bank 4 ch 3
wait 150
sysex F0 43 10 4C 00 00 7E 00 F7
raw 0xB0 07 64""")
    assert problems == []
    assert hexes(found) == ["B1 00 01", "B1 20 03", "C1 0B", "B1 07 64", "B1 5B 28", "C9 04", "B2 00 04",
                            "wait 150", "F0 43 10 4C 00 00 7E 00 F7", "B0 07 64"]
    assert [s.line for s in found][:3] == [2, 2, 3]
    assert found[0].data == bytes([0xB1, 0, 1])


def test_midi_defaults_and_comments():
    found, problems = steps("# only a comment\n\nprogram 1\nprogram 128")
    assert problems == [] and hexes(found) == ["C0 00", "C0 7F"]      # channel 1, programs 1-128 → 0-127


@pytest.mark.parametrize("line, message", [
    ("foo 3", "unknown MIDI command 'foo'"),
    ("program 0", "program: 0 out of range (1-128)"),
    ("program 129", "out of range"),
    ("program x", "is not a number"),
    ("channel 17", "channel: 17 out of range"),
    ("cc 7", "controller and value expected"),
    ("cc 128 1", "out of range"),
    ("bank 1 2 3", "MSB and optionally LSB"),
    ("sysex 43 10 F7", "must start with F0 and end with F7"),
    ("sysex F0 80 F7", "between F0 and F7 must be 00-7F"),
    ("raw 07 64", "status byte"),
    ("raw B0 GG", "not a hexadecimal byte"),
    ("wait 6000", "out of range (0-5000)"),
    ("program 3 ch 0", "channel: 0 out of range"),
])
def test_midi_problems(line, message):
    found, problems = steps(f"program 1\n{line}\nprogram 2")
    assert hexes(found) == ["C0 00", "C0 01"]                        # the wrong line is skipped, the others kept
    assert len(problems) == 1 and problems[0][0] == 2 and message in problems[0][1]


def test_midi_block_in_the_song():
    song = parse("""{title: T}
{start_of_midi}
channel 2
program 12
nonsense
{end_of_midi}
{start_of_verse: Strofa}
| [C] | [G] |
{end_of_verse}
{start_of_midi}
cc 7 100
{end_of_midi}
""")
    assert hexes(song.midi) == ["C1 0B", "B0 07 64"]     # every block starts again from channel 1
    assert [s.kind for s in song.sections] == ["verse"] and len(song.bars) == 2   # not a section, not printed
    assert nokey(song) == ["line 5: unknown MIDI command 'nonsense' (expected channel, bank, program, cc, sysex, "
                             "raw, wait, port)"]


def test_midi_block_lines_are_not_music_or_directives():
    # inside the block a line with | or [ ] or a directive-like text is a MIDI line, not music
    song = parse("{start_of_midi}\n{title: X}\nprogram 2\n{end_of_midi}\n{start_of_verse}\n| [C] |\n{end_of_verse}\n")
    assert "title" not in song.meta and hexes(song.midi) == ["C0 01"]
    assert len(nokey(song)) == 1 and nokey(song)[0].startswith("line 2: unknown MIDI command '{title:")


def test_midi_block_warnings():
    assert parse("{end_of_midi}\n").warnings == ["line 1: {end_of_midi} without {start_of_midi}"]
    song = parse("{start_of_midi}\nprogram 3\n")
    assert hexes(song.midi) == ["C0 02"]
    assert song.warnings == ["line 2: {start_of_midi} not closed at end of file"]
    assert parse("{title: T}\n").midi == []


def test_midi_example_reads_cleanly():
    from helpers import EX
    song = parse((EX / "023_comandi_midi.chs").read_text(encoding="utf-8"))
    assert song.warnings == [] and len(song.midi) == 8 and song.midi[-1].wait == 100


def test_midi_syntax_highlighting_and_completion():
    text = "{start_of_midi}\nprogram 12 # piano\n{end_of_midi}\n| [C] |\n"
    toks = syntax.tokens(text)
    assert "".join(s for _, s in toks) == text
    assert ("directive", "program") in toks and ("value", "12") in toks and ("comment", "# piano") in toks
    assert ("chord", "[C]") in toks                      # after the block: music again
    head = "{title: T}\n{start"
    names = [c.name for c in syntax.suggestions(head, len(head))]
    assert "start_of_midi" in names
    inside = "{start_of_midi}\nprogram 1\n{"
    assert [c.name for c in syntax.suggestions(inside, len(inside))] == ["end_of_midi"]
    assert syntax.open_section("{start_of_midi}\n", 16) is None


def test_midi_port_command():
    found, problems = steps("program 1\nport Expander rack  # name with spaces\nprogram 2\nwait 5\nport\nprogram 3")
    assert problems == []
    assert [(str(s), s.port) for s in found] == [("C0 00", None), ("C0 01", "Expander rack"),
                                                 ("wait 5", "Expander rack"), ("C0 02", None)]


def test_resolve_port_names():
    real = ["Oxygen Pro Mini USB MIDI", "USB MIDI Interface Port 2"]
    names = {"Tastiera": "Oxygen Pro Mini USB MIDI", "Expander": "USB MIDI Interface Port 2", "Rack": "Gone"}
    r = midi_out.resolve
    assert r(None, "Oxygen Pro Mini USB MIDI", names, real) == "Oxygen Pro Mini USB MIDI"
    assert r(None, None, names, real) is None                        # no default port
    assert r("expander", None, names, real) == "USB MIDI Interface Port 2"   # any case
    assert r("Rack", None, names, real) is None                      # its port is not connected
    assert r("usb midi interface port 2", None, {}, real) == "USB MIDI Interface Port 2"   # a real name
    assert r("Oxygen", None, {}, real) == "Oxygen Pro Mini USB MIDI"  # the start of a real name
    assert r("Piano", None, names, real) is None


def test_send_song_by_port(monkeypatch):
    sent = []
    monkeypatch.setattr(midi_out, "_get", lambda: object())
    monkeypatch.setattr(midi_out, "ports", lambda: ["Keys", "Rack 2"])
    monkeypatch.setattr(midi_out, "send", lambda port, run: sent.append((port, [str(s) for s in run])) or
                        sum(1 for s in run if s.data))
    found, _ = steps("program 1\nport Expander\nprogram 2\nwait 1\nport Missing\nprogram 3\nport\ncc 7 1")
    n, used, missing = midi_out.send_song(found, "Keys", {"Expander": "Rack 2"})
    assert sent == [("Keys", ["C0 00"]), ("Rack 2", ["C0 01", "wait 1"]), ("Keys", ["B0 07 01"])]
    assert (n, used, missing) == (3, ["Keys", "Rack 2"], ["Missing"])
    sent.clear()
    n, used, missing = midi_out.send_song(found, None, {})
    assert sent == [] and n == 0 and missing == [None, "Expander", "Missing"]


def test_settings_midi_port():
    assert Settings().midi_port is None
    assert Settings.from_json('{"midi_port": "Oxygen Pro Mini USB MIDI"}').midi_port == "Oxygen Pro Mini USB MIDI"
    assert Settings.from_json('{"midi_port": 3}').midi_port is None
    s = Settings(midi_port="Synth", midi_aliases={"Expander": "Port 2", "Rack": ""}, midi_input="Keys")
    back = Settings.from_json(s.to_json())
    assert back.midi_port == "Synth" and back.midi_aliases == {"Expander": "Port 2", "Rack": ""}
    assert back.midi_input == "Keys" and Settings().midi_input is None
    assert Settings().midi_aliases == {} and Settings().midi_aliases is not Settings().midi_aliases
    assert Settings.from_json('{"midi_aliases": {"A": 1, " ": "x", "B": "y"}}').midi_aliases == {"B": "y"}
    assert Settings.from_json('{"midi_aliases": ["A"]}').midi_aliases == {}


def test_send_to_a_missing_port_fails_clearly():
    if not midi_out.supported():
        with pytest.raises(midi_out.MidiError):
            midi_out.send("nothing", [])
        assert midi_out.ports() == []
        return
    with pytest.raises(midi_out.MidiError, match="MIDI port not found"):
        midi_out.send("No such MIDI port 12345", [midi.Step(b"\xc0\x00")])


def test_alsa_raw_writes_the_bytes(tmp_path):
    dev = tmp_path / "midiC1D0"
    dev.write_bytes(b"")
    found, _ = steps("program 2\nwait 10\nsysex F0 7E 7F 09 01 F7")
    midi_out._AlsaRaw().send_all(str(dev), found)
    assert dev.read_bytes() == bytes([0xC0, 0x01, 0xF0, 0x7E, 0x7F, 0x09, 0x01, 0xF7])


def test_unique_port_names():
    assert midi_out._unique([("A", 1), ("B", 2), ("A", 3)]) == [("A", 1), ("B", 2), ("A #2", 3)]


@pytest.mark.skipif(sys.platform != "darwin", reason="CoreMIDI")
def test_coremidi_loopback():
    """Send to a virtual CoreMIDI destination created here and read back what arrives."""
    import ctypes as c
    b = midi_out._get()
    got = []
    Proc = c.CFUNCTYPE(None, c.c_void_p, c.c_void_p, c.c_void_p)

    def on_read(pktlist, ref, src):                # MIDIPacketList, packed to 4 bytes (MIDIServices.h)
        p = pktlist + 4
        for _ in range(c.c_uint32.from_address(pktlist).value):
            n = c.c_uint16.from_address(p + 8).value
            got.append(c.string_at(p + 10, n))
            p = (p + 10 + n + 3) & ~3

    proc = Proc(on_read)
    b.cm.MIDIDestinationCreate.argtypes = [c.c_uint32, c.c_void_p, Proc, c.c_void_p, c.POINTER(c.c_uint32)]
    client, ep = c.c_uint32(), c.c_uint32()
    name = b.cfstr("Modern Sheet test input")
    assert b.cm.MIDIClientCreate(name, None, None, c.byref(client)) == 0
    assert b.cm.MIDIDestinationCreate(client, name, proc, None, c.byref(ep)) == 0
    try:
        time.sleep(0.2)
        assert "Modern Sheet test input" in midi_out.ports()
        found, _ = steps("channel 2\nbank 0 3\nprogram 12\nwait 20\nsysex F0 43 10 4C 00 00 7E 00 F7")
        assert midi_out.send("Modern Sheet test input", found) == 4
        deadline = time.monotonic() + 2
        while b"".join(got).count(b"\xf7") < 1 and time.monotonic() < deadline:
            time.sleep(0.01)
        assert b"".join(got) == bytes.fromhex("B10000 B12003 C10B F043104C00007E00F7")
    finally:
        b.cm.MIDIEndpointDispose.argtypes = [c.c_uint32]
        b.cm.MIDIEndpointDispose(ep.value)


# ---- MIDI input (note editor)
from modernsheet import midi_in, notes_edit as ne  # noqa: E402


def test_decoder_events():
    got = []
    d = midi_in.Decoder(got.append)
    d.feed(bytes([0x90, 60, 100, 64, 90]))          # running status: two note-ons
    d.feed(bytes([0xF8, 0x99, 0xF8, 36, 70]))       # real-time bytes in between are skipped; channel 10
    d.feed(bytes([0x90, 62, 0, 0x80, 60, 0]))       # velocity 0 and note-off: not events
    d.feed(bytes([0xF0, 0x43, 0x90, 0x10, 0xF7]))   # inside SysEx: nothing
    d.feed(bytes([0xC0, 5, 0xB0, 20, 127, 20, 0, 0x90, 67]))
    d.feed(bytes([80]))                             # a message split across packets
    assert [(e.kind, e.channel, e.number, e.value) for e in got] == [
        ("note", 1, 60, 100), ("note", 1, 64, 90), ("note", 10, 36, 70), ("pc", 1, 5, 0),
        ("cc", 1, 20, 127), ("cc", 1, 20, 0), ("note", 1, 67, 80)]
    assert got[2].key == "note 36 ch10" and got[4].key == "cc 20=127 ch1" and got[5].key == "cc 20=0 ch1"
    assert got[3].key == "pc 5 ch1"


def test_midi_mapping_model():
    from modernsheet import midi_map as mm
    assert len(mm.ACTIONS) == len(set(mm.ACTIONS)) == 48 and "dots2" in mm.ACTIONS and "space" in mm.ACTIONS and "chord" in mm.ACTIONS and "fig8" in mm.ACTIONS
    m = mm.assign({}, "fig8", "note 36 ch10")
    m = mm.assign(m, "chord", "cc 20=127 ch1")
    m = mm.assign(m, "fig4", "note 36 ch10")        # an event used again moves to the new action
    m = mm.assign(m, "tie", "cc 20=1 ch1")           # the same controller with another value: another event
    assert m == {"chord": "cc 20=127 ch1", "fig4": "note 36 ch10", "tie": "cc 20=1 ch1"}
    m = mm.assign(m, "tie", None)
    assert mm.assign(m, "chord", None) == {"fig4": "note 36 ch10"}
    assert mm.action_for(m, "cc 20=127 ch1") == "chord" and mm.action_for(m, "cc 20=0 ch1") is None
    assert mm.clean({"chord": "cc 20=127 ch1", "nope": "cc 1=1 ch1", "fig4": "cc 20=127 ch1", "dot": "cc 2=200 ch1",
                     "tie": "note 3 ch17", "rest": 5, "left": "pc 0 ch16", "right": "cc 20 ch1"}) == \
        {"chord": "cc 20=127 ch1", "left": "pc 0 ch16"}           # "cc 20 ch1" (no value, before 0.60): dropped
    assert mm.describe("note 36 ch10") == ("note", 36, 10, 0) and mm.describe("cc 20=127 ch1") == ("cc", 20, 1, 127)
    assert mm.describe("cc 20 ch1") == ("", 0, 0, 0)
    assert mm.note_name(36) == "C2" and mm.note_name(61) == "C#4"


def test_settings_midi_mappings():
    s = Settings(midi_mappings={"Pad": {"fig8": "note 36 ch10", "chord": "cc 20=127 ch1"}}, midi_mapping="Pad")
    back = Settings.from_json(s.to_json())
    assert back.midi_mappings == {"Pad": {"fig8": "note 36 ch10", "chord": "cc 20=127 ch1"}}
    assert back.midi_mapping == "Pad"
    assert Settings.from_json('{"midi_mappings": {"A": {"bogus": "x"}, " ": {}, "B": 3}}').midi_mappings == \
        {"A": {}, "B": {}}
    assert Settings.from_json('{"midi_mappings": []}').midi_mappings == {}


@pytest.mark.parametrize("key, nums, spelt", [
    ("C", [60, 61, 72, 59, 48], [("C", 0, 4), ("C", 1, 4), ("C", 0, 5), ("B", 0, 3), ("C", 0, 3)]),
    ("F", [70, 71, 66], [("B", -1, 4), ("B", 0, 4), ("G", -1, 4)]),
    ("G", [66, 65, 61], [("F", 1, 4), ("F", 0, 4), ("C", 1, 4)]),
    ("Gb", [71, 59], [("C", -1, 5), ("C", -1, 4)]),             # Cb: the octave of the written C
    ("C#", [60, 72], [("B", 1, 3), ("B", 1, 4)]),               # B#: the octave of the written B
])
def test_spell_midi_numbers(key, nums, spelt):
    sig = ne.Block.read("| |", key).sig()
    assert [ne.spell(n, sig) for n in nums] == spelt


def test_editor_midi_notes_and_chords():
    ed = ne.Editor(ne.Block.read("| |", "F"))
    ed.fig = 8
    for n in (65, 67, 69, 70):
        ed.midi_note(n)
    ed.fig = 2
    ed.midi_note(60)                                # C4, chosen…
    ed.toggle_chord()                               # …and the first note of a chord
    for n in (64, 67, 64):                          # E G (the repeated E is not added twice)
        ed.midi_note(n)
    ed.toggle_chord()
    text = ed.block.write()
    assert "F8 G A Bb <C E G>2" in text.replace(",", "").replace("'", "")
    song = parse("{key: F}\n{start_of_verse}\n" + text + "{end_of_verse}\n")
    assert song.warnings == [] and [(n.step, n.alter, n.octave) for n in song.bars[0].notation.notes] == \
        [("F", 0, 4), ("G", 0, 4), ("A", 0, 4), ("B", -1, 4), ("C", 0, 4), ("E", 0, 4), ("G", 0, 4)]


@pytest.mark.skipif(sys.platform != "darwin", reason="CoreMIDI")
def test_coremidi_input_loopback():
    """A virtual CoreMIDI source created here plays notes; the listener receives them."""
    import ctypes as c
    b = midi_out._get()
    b.cm.MIDISourceCreate.argtypes = [c.c_uint32, c.c_void_p, c.POINTER(c.c_uint32)]
    b.cm.MIDIReceived.argtypes = [c.c_uint32, c.c_void_p]
    b.cm.MIDIEndpointDispose.argtypes = [c.c_uint32]
    src = c.c_uint32()
    assert b.cm.MIDISourceCreate(b.client(), b.cfstr("Modern Sheet test keys"), c.byref(src)) == 0

    def play(data):
        buf = c.create_string_buffer(len(data) + 64)
        b.cm.MIDIPacketListAdd(buf, len(buf), b.cm.MIDIPacketListInit(buf), 0, len(data), data)
        b.cm.MIDIReceived(src.value, buf)

    got = []
    try:
        time.sleep(0.2)
        assert "Modern Sheet test keys" in midi_in.inputs()
        listener = midi_in.listen("Modern Sheet test keys", lambda ev: got.append(ev.number))
        play(bytes([0x90, 60, 100, 64, 90]))
        play(bytes([0x80, 60, 0, 0x90, 67, 80]))
        deadline = time.monotonic() + 2
        while len(got) < 3 and time.monotonic() < deadline:
            time.sleep(0.01)
        listener.close()
        play(bytes([0x90, 72, 100]))
        time.sleep(0.2)
        assert got == [60, 64, 67]
    finally:
        b.cm.MIDIEndpointDispose(src.value)
    with pytest.raises(midi_out.MidiError, match="MIDI input not found"):
        midi_in.listen("No such MIDI input 12345", lambda ev: None)


def test_mapped_arrows_and_undo_work_on_the_chords_too():
    """The visual editor on a row of chords: notes played are not written, but the mapped ← → and undo still act, so
    a pad that went on from the notes into the chords can come back (midi_map.ON_CHORDS); the mapping window lists the
    groups in the palette's order, Edit first."""
    import asyncio
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit, midi_map
    from modernsheet.midi_in import Event
    from visual_editor import VisualDialog

    assert [g for g, _ in midi_map.GROUPS] == ["piano", "edit", "duration", "rest", "more",
                                              "c_piano", "c_duration", "c_symbols", "c_marks"]
    # one mapping for both palettes: the shared actions first, then the notes' and the chords' own
    assert [m for m, _ in midi_map.sections()] == ["both", "notes", "chords"]
    assert midi_map.mode("left") == midi_map.mode("up") == midi_map.mode("space") == "both"
    assert midi_map.mode("fig4") == midi_map.mode("oct_up") == "notes" and midi_map.mode("beats_2") == "chords"
    assert sorted(a for _, gs in midi_map.sections() for _, ids in gs for a in ids) == sorted(midi_map.ACTIONS)

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass
    text = ("{format: v2}\n{title: X}\n{key: C}\n{time: 4/4}\n\n{start_of_verse: A}\n"
            "{start_of_notes}\n| C4 D E F |\n{end_of_notes}\n| [F] | [G] |\n{end_of_verse}\n")
    lines = text.splitlines()
    found = chords_edit.find_section(text, 6)
    d = VisualDialog(Page(), lines[:found.start], found, lines[found.start:found.end + 1], {}, caret_line=1,
                     mappings={"Pad": {"left": "note 36 ch10", "right": "note 37 ch10"}}, mapping="Pad")
    d.draw()
    n = d.notes
    n.fut = asyncio.new_event_loop().create_future()
    assert d.to_notes(0, 0)
    n.ed.select(0, 3)                                    # the last note of the block
    n.midi_event(Event("note", 10, 37))                  # →: into the chords
    assert d.mode == "chords"
    before = "\n".join(d.current_lines())
    n.midi_event(Event("note", 1, 60))                   # a note played on the chords: nothing written
    assert "\n".join(d.current_lines()) == before and d.mode == "chords"
    n.midi_event(Event("note", 10, 36))                  # ←: back to the notes
    assert d.mode == "notes"


def test_one_mapping_for_notes_and_chords():
    """The chord palette answers the same mapping (SPEC §2.12c): a shared action (↑) by its event on both, a chords'
    own action (a duration in beats) only on the chords, a notes' own (a figure) only on the notes; the mapped buttons
    of the chord palette get the orange border."""
    import asyncio
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet import chords_edit
    from modernsheet.midi_in import Event
    from note_editor import MAPPED
    from visual_editor import VisualDialog

    class Page:
        width, overlay = 1100, []

        def update(self, *a):
            pass

        def run_task(self, *a):
            pass
    text = ("{format: v2}\n{title: X}\n{key: C}\n{time: 4/4}\n\n{start_of_verse: A}\n"
            "{start_of_notes}\n| C4 D E F |\n{end_of_notes}\n| [F] [G] |\n{end_of_verse}\n")
    lines = text.splitlines()
    found = chords_edit.find_section(text, 6)
    pad = {"up": "note 40 ch10", "beats_2": "note 41 ch10", "fig2": "note 42 ch10", "right": "note 37 ch10"}
    d = VisualDialog(Page(), lines[:found.start], found, lines[found.start:found.end + 1], {}, caret_line=1,
                     mappings={"Pad": pad}, mapping="Pad")
    d.draw()
    n = d.notes
    n.fut = asyncio.new_event_loop().create_future()
    assert d.to_notes(0, 0)
    n.ed.select(0, 3)
    n.midi_event(Event("note", 10, 42))                  # a figure on the notes: F becomes a half
    n.midi_event(Event("note", 10, 41))                  # a chords' action on the notes: nothing
    n.midi_event(Event("note", 10, 37))                  # →: into the chords, on [F]
    assert d.mode == "chords"
    n.midi_event(Event("note", 10, 37))                  # → again, by the chord palette's button: [F] chosen
    assert d.chords.ed.current().chord.name == "F"
    d.chords.refresh()
    assert d.chords.action_buttons["beats_2"].border.top.color == MAPPED
    n.midi_event(Event("note", 10, 40))                  # ↑ on the chords: F → F#/G♭
    n.midi_event(Event("note", 10, 41))                  # 2 beats
    n.midi_event(Event("note", 10, 42))                  # a notes' action on the chords: nothing
    out = "\n".join(d.current_lines())
    assert "F2 |" in out and "| [F#:2] [G] |" in out, out


def test_page_turns_from_midi():
    """Settings › MIDI › Page turns (SPEC §8.2b): a pedal's event learned for Back / On turns the page as the arrows
    do (turn_page), only with a song on the screen and no editor window open; one event does one thing; the
    settings keep only valid events."""
    import asyncio
    import json
    import sys
    from pathlib import Path
    from types import SimpleNamespace as NS
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
    from modernsheet.midi_in import Event
    from modernsheet.settings import Settings
    import main
    from midi_turn import assign_turn, turn_action

    s = Settings.from_json(json.dumps({"turn_input": "Pedal", "turn_events": {
        "back": "cc 64=127 ch1", "on": "cc 64=127 ch1", "x": "note 1 ch1"}}))
    assert s.turn_input == "Pedal" and s.turn_events == {"back": "cc 64=127 ch1"}       # once, known actions only
    assert assign_turn({"back": "note 36 ch10"}, "on", "note 36 ch10") == {"on": "note 36 ch10"}
    assert turn_action({"back": "a", "on": "b"}, "b") == "on" and turn_action({}, "b") is None

    app = object.__new__(main.App)
    app.settings, app.screen, app.dl, app.note_dialog, app.chord_dialog = Settings(), "editor", object(), None, None
    app.build_midi_turn()
    turned, saved = [], []

    async def turn_page(d):
        turned.append(d)

    async def save_settings():
        saved.append(dict(app.settings.turn_events))
    app.turn_page, app.save_settings = turn_page, save_settings
    app.page = NS(update=lambda *a: None)
    pedal = Event("cc", 1, 66, 127)
    app.turn_learning = "on"                                         # Learn tapped, then the pedal
    asyncio.run(app.turn_event(pedal))
    assert app.settings.turn_events == {"on": "cc 66=127 ch1"} and saved and not app.turn_learning and not turned
    asyncio.run(app.turn_event(pedal))
    asyncio.run(app.turn_event(Event("cc", 1, 66, 0)))               # the pedal released: nothing
    assert turned == [1]
    app.chord_dialog = object()                                      # an editor window open: its own keys
    asyncio.run(app.turn_event(pedal))
    app.chord_dialog, app.screen = None, "library"
    asyncio.run(app.turn_event(pedal))
    assert turned == [1]
