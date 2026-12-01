"""Receiving notes from a MIDI keyboard (SPEC §2.12c, note input of the visual note editor): the system's
own MIDI API through ctypes, no dependencies, like midi_out.py.

- macOS and iPadOS/iOS: CoreMIDI sources (an input port connected to the chosen source);
- Windows: WinMM (midiIn…, a callback function);
- Linux: the ALSA raw MIDI devices (/dev/snd/midiC*D*), read in a thread;
- Android: not supported yet.

`listen(name, on_event)` calls `on_event(Event)` for every note-on, control change and program change,
**in another thread**: the app hands it over to its own loop. `Decoder` turns the bytes of a MIDI stream into
events (running status kept, real-time bytes and SysEx skipped, note-offs dropped).
"""
from __future__ import annotations

import ctypes
import os
import platform
import threading
from dataclasses import dataclass
from typing import Callable

from . import midi_out
from .midi_out import MidiError


@dataclass(frozen=True)
class Event:
    kind: str          # "note" (a note-on), "cc" (control change) or "pc" (program change)
    channel: int       # 1-16
    number: int        # note, controller or program number (0-127)
    value: int = 0     # velocity (note) or controller value (cc)

    @property
    def key(self) -> str:
        """What identifies the event in a mapping (midi_map.py): "note 36 ch10", "cc 20=127 ch1" (a controller
        with its value: one button may send 1, another 2 on the same controller), "pc 5 ch1"."""
        if self.kind == "cc":
            return f"cc {self.number}={self.value} ch{self.channel}"
        return f"{self.kind} {self.number} ch{self.channel}"


OnEvent = Callable[[Event], None]


class Decoder:
    """Bytes of a MIDI stream → events; a note-on with velocity 0 is a note-off (dropped, like note-offs)."""

    def __init__(self, on_event: OnEvent):
        self.on_event = on_event
        self.status = 0
        self.data: list[int] = []
        self.sysex = False

    def feed(self, data: bytes) -> None:
        for b in data:
            if b >= 0xF8:                         # real-time (clock, active sensing…): anywhere, no state
                continue
            if b == 0xF0:
                self.sysex, self.status, self.data = True, 0, []
                continue
            if b >= 0x80:
                self.sysex = False
                self.status = b if b < 0xF0 else 0    # other system messages cancel the running status
                self.data = []
                continue
            if self.sysex or not self.status:
                continue
            self.data.append(b)
            kind = self.status & 0xF0
            need = 1 if kind in (0xC0, 0xD0) else 2
            if len(self.data) == need:
                ch = (self.status & 0x0F) + 1
                if kind == 0x90 and self.data[1] > 0:
                    self.on_event(Event("note", ch, self.data[0], self.data[1]))
                elif kind == 0xB0:
                    self.on_event(Event("cc", ch, self.data[0], self.data[1]))
                elif kind == 0xC0:
                    self.on_event(Event("pc", ch, self.data[0]))
                self.data = []                    # running status: the next bytes reuse the status


class Listener:
    """An open MIDI input; close() stops it."""

    def __init__(self, close: Callable[[], None]):
        self._close = close
        self.closed = False

    def close(self) -> None:
        if not self.closed:
            self.closed = True
            self._close()


# ---------------------------------------------------------------- CoreMIDI (macOS, iOS)
_ARM = platform.machine().lower().startswith(("arm", "aarch64"))
_KEEP: list = []                                  # ctypes callbacks must outlive their use


def _coremidi_sources(b) -> list[tuple[str, int]]:
    b.cm.MIDIGetNumberOfSources.restype = ctypes.c_ulong
    b.cm.MIDIGetSource.argtypes = [ctypes.c_ulong]
    b.cm.MIDIGetSource.restype = ctypes.c_uint32
    out = []
    for i in range(b.cm.MIDIGetNumberOfSources()):
        s = b.cm.MIDIGetSource(i)
        if s:
            out.append((b.name(s), s))
    return out


def _coremidi_listen(b, source: int, on_event: OnEvent) -> Listener:
    c = ctypes
    Proc = c.CFUNCTYPE(None, c.c_void_p, c.c_void_p, c.c_void_p)
    dec = Decoder(on_event)

    def read(pktlist, ref, src):                  # MIDIPacketList, packed to 4 bytes (MIDIServices.h)
        try:
            p = pktlist + 4
            for _ in range(c.c_uint32.from_address(pktlist).value):
                n = c.c_uint16.from_address(p + 8).value
                dec.feed(c.string_at(p + 10, n))
                p += 10 + n
                if _ARM:                          # MIDIPacketNext: 4-byte aligned on ARM
                    p = (p + 3) & ~3
        except Exception:                         # noqa: BLE001 — never raise into CoreMIDI
            pass

    proc = Proc(read)
    _KEEP.append(proc)
    b.cm.MIDIInputPortCreate.argtypes = [c.c_uint32, c.c_void_p, Proc, c.c_void_p, c.POINTER(c.c_uint32)]
    b.cm.MIDIPortConnectSource.argtypes = [c.c_uint32, c.c_uint32, c.c_void_p]
    b.cm.MIDIPortDisconnectSource.argtypes = [c.c_uint32, c.c_uint32]
    b.cm.MIDIPortDispose.argtypes = [c.c_uint32]
    port = c.c_uint32()
    name = b.cfstr("Modern Sheet in")
    err = b.cm.MIDIInputPortCreate(b.client(), name, proc, None, c.byref(port))
    b.cf.CFRelease(name)
    if not err:
        err = b.cm.MIDIPortConnectSource(port.value, source, None)
    if err:
        raise MidiError(f"CoreMIDI error {err}")

    def close():
        b.cm.MIDIPortDisconnectSource(port.value, source)
        b.cm.MIDIPortDispose(port.value)

    return Listener(close)


# ---------------------------------------------------------------- WinMM (Windows)
class _InCaps(ctypes.Structure):
    _fields_ = [("wMid", ctypes.c_ushort), ("wPid", ctypes.c_ushort), ("vDriverVersion", ctypes.c_uint),
                ("szPname", ctypes.c_wchar * 32), ("dwSupport", ctypes.c_uint)]


def _winmm_sources(w) -> list[tuple[str, int]]:
    w.midiInGetNumDevs.restype = ctypes.c_uint
    w.midiInGetCapsW.argtypes = [ctypes.c_size_t, ctypes.c_void_p, ctypes.c_uint]
    out = []
    for i in range(w.midiInGetNumDevs()):
        caps = _InCaps()
        if not w.midiInGetCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps)):
            out.append((caps.szPname, i))
    return out


def _winmm_listen(w, dev: int, on_event: OnEvent) -> Listener:
    c = ctypes
    Proc = c.WINFUNCTYPE(None, c.c_void_p, c.c_uint, c.c_size_t, c.c_size_t, c.c_size_t)
    dec = Decoder(on_event)
    MIM_DATA = 0x3C3

    def callback(h, msg, inst, p1, p2):
        if msg == MIM_DATA:
            word = p1 & 0xFFFFFF
            dec.feed(bytes([word & 0xFF, (word >> 8) & 0xFF, (word >> 16) & 0xFF]))

    proc = Proc(callback)
    _KEEP.append(proc)
    w.midiInOpen.argtypes = [c.POINTER(c.c_void_p), c.c_uint, Proc, c.c_size_t, c.c_uint32]
    for f in (w.midiInStart, w.midiInStop, w.midiInReset, w.midiInClose):
        f.argtypes = [c.c_void_p]
    h = c.c_void_p()
    if w.midiInOpen(c.byref(h), dev, proc, 0, 0x30000):            # CALLBACK_FUNCTION
        raise MidiError("the MIDI input cannot be opened (is another app using it?)")
    w.midiInStart(h)

    def close():
        w.midiInStop(h)
        w.midiInReset(h)
        w.midiInClose(h)

    return Listener(close)


# ---------------------------------------------------------------- ALSA raw MIDI (Linux)
def _alsa_listen(path: str, on_event: OnEvent) -> Listener:
    try:
        fd = os.open(path, os.O_RDONLY | os.O_NONBLOCK)
    except OSError as e:
        raise MidiError(str(e)) from e
    stop = threading.Event()
    dec = Decoder(on_event)

    def loop():
        import select
        while not stop.is_set():
            ready, _, _ = select.select([fd], [], [], 0.2)
            if ready:
                try:
                    dec.feed(os.read(fd, 256))
                except OSError:
                    break
        os.close(fd)

    threading.Thread(target=loop, daemon=True, name="midi-in").start()
    return Listener(stop.set)


# ---------------------------------------------------------------- public API
def _sources() -> list[tuple[str, object]]:
    b = midi_out._get()                           # MidiError where MIDI is not available
    if isinstance(b, midi_out._CoreMidi):
        return midi_out._unique(_coremidi_sources(b))
    if isinstance(b, midi_out._WinMM):
        return midi_out._unique(_winmm_sources(b.w))
    return midi_out._unique(b.destinations())     # ALSA raw: the same devices read and write


def inputs() -> list[str]:
    """Names of the MIDI inputs (sources: keyboards…) available now; [] where MIDI is not supported."""
    try:
        return [n for n, _ in _sources()]
    except MidiError:
        return []


def listen(name: str, on_event: OnEvent) -> Listener:
    """Start receiving from the input named `name`: `on_event(Event)` for every note-on, control change and
    program change, called in another thread. MidiError if MIDI is missing or the input is not connected."""
    srcs = dict(_sources())
    if name not in srcs:
        raise MidiError(f"MIDI input not found: {name}")
    b = midi_out._get()
    if isinstance(b, midi_out._CoreMidi):
        return _coremidi_listen(b, srcs[name], on_event)
    if isinstance(b, midi_out._WinMM):
        return _winmm_listen(b.w, srcs[name], on_event)
    return _alsa_listen(srcs[name], on_event)
