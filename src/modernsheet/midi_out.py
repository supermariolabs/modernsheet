"""Sending MIDI messages to a device (SPEC §8.2b): the system's own MIDI API through ctypes, no dependencies,
so it also works in the built apps.

- macOS and iPadOS/iOS: CoreMIDI (the same code);
- Windows: WinMM (midiOut…);
- Linux: the ALSA raw MIDI devices (/dev/snd/midiC*D*), i.e. the hardware ports;
- Android: not supported yet (`supported()` is False).

Ports are named by their display name; `send()` blocks for the pauses of the steps, so the app calls it in a
thread.
"""
from __future__ import annotations

import ctypes
import glob
import os
import sys
import time
from pathlib import Path

from .midi import Step


class MidiError(Exception):
    pass


def _android() -> bool:
    return sys.platform == "android" or "ANDROID_ROOT" in os.environ or hasattr(sys, "getandroidapilevel")


# ---------------------------------------------------------------- CoreMIDI (macOS, iOS)
class _CoreMidi:
    UTF8 = 0x08000100

    def __init__(self):
        c = ctypes
        self.cm = cm = c.cdll.LoadLibrary("/System/Library/Frameworks/CoreMIDI.framework/CoreMIDI")
        self.cf = cf = c.cdll.LoadLibrary("/System/Library/Frameworks/CoreFoundation.framework/CoreFoundation")
        cf.CFStringCreateWithCString.argtypes = [c.c_void_p, c.c_char_p, c.c_uint32]
        cf.CFStringCreateWithCString.restype = c.c_void_p
        cf.CFStringGetCString.argtypes = [c.c_void_p, c.c_char_p, c.c_long, c.c_uint32]
        cf.CFStringGetCString.restype = c.c_bool
        cf.CFRelease.argtypes = [c.c_void_p]
        cm.MIDIGetNumberOfDestinations.restype = c.c_ulong
        cm.MIDIGetDestination.argtypes = [c.c_ulong]
        cm.MIDIGetDestination.restype = c.c_uint32
        cm.MIDIObjectGetStringProperty.argtypes = [c.c_uint32, c.c_void_p, c.POINTER(c.c_void_p)]
        cm.MIDIObjectGetStringProperty.restype = c.c_int32
        cm.MIDIClientCreate.argtypes = [c.c_void_p, c.c_void_p, c.c_void_p, c.POINTER(c.c_uint32)]
        cm.MIDIClientCreate.restype = c.c_int32
        cm.MIDIOutputPortCreate.argtypes = [c.c_uint32, c.c_void_p, c.POINTER(c.c_uint32)]
        cm.MIDIOutputPortCreate.restype = c.c_int32
        cm.MIDIPacketListInit.argtypes = [c.c_void_p]
        cm.MIDIPacketListInit.restype = c.c_void_p
        cm.MIDIPacketListAdd.argtypes = [c.c_void_p, c.c_ulong, c.c_void_p, c.c_uint64, c.c_ulong, c.c_char_p]
        cm.MIDIPacketListAdd.restype = c.c_void_p
        cm.MIDISend.argtypes = [c.c_uint32, c.c_uint32, c.c_void_p]
        cm.MIDISend.restype = c.c_int32
        self.port = None

    def cfstr(self, s: str):
        return self.cf.CFStringCreateWithCString(None, s.encode(), self.UTF8)

    def name(self, obj: int) -> str:
        # the property constants are set when CoreMIDI starts (after the first call), so read them here
        key = ctypes.c_void_p.in_dll(self.cm, "kMIDIPropertyDisplayName").value
        ref = ctypes.c_void_p()
        if not key or self.cm.MIDIObjectGetStringProperty(obj, key, ctypes.byref(ref)) or not ref.value:
            return f"MIDI {obj}"
        buf = ctypes.create_string_buffer(512)
        ok = self.cf.CFStringGetCString(ref, buf, len(buf), self.UTF8)
        self.cf.CFRelease(ref)
        return buf.value.decode() if ok else f"MIDI {obj}"

    def destinations(self) -> list[tuple[str, int]]:
        n = self.cm.MIDIGetNumberOfDestinations()
        out = []
        for i in range(n):
            d = self.cm.MIDIGetDestination(i)
            if d:
                out.append((self.name(d), d))
        return out

    def client(self) -> int:
        """The app's CoreMIDI client, created once (outputs and inputs share it)."""
        if getattr(self, "_client", None) is None:
            client = ctypes.c_uint32()
            name = self.cfstr("Modern Sheet")
            err = self.cm.MIDIClientCreate(name, None, None, ctypes.byref(client))
            self.cf.CFRelease(name)
            if err:
                raise MidiError(f"CoreMIDI error {err}")
            self._client = client.value
        return self._client

    def output(self) -> int:
        if self.port is None:
            port = ctypes.c_uint32()
            name = self.cfstr("Modern Sheet out")
            err = self.cm.MIDIOutputPortCreate(self.client(), name, ctypes.byref(port))
            self.cf.CFRelease(name)
            if err:
                raise MidiError(f"CoreMIDI error {err}")
            self.port = port.value
        return self.port

    def send(self, dest: int, data: bytes) -> None:
        size = len(data) + 64
        buf = ctypes.create_string_buffer(size)
        pkt = self.cm.MIDIPacketListInit(buf)
        if not self.cm.MIDIPacketListAdd(buf, size, pkt, 0, len(data), data):
            raise MidiError("message too long")
        err = self.cm.MIDISend(self.output(), dest, buf)
        if err:
            raise MidiError(f"CoreMIDI error {err}")


# ---------------------------------------------------------------- WinMM (Windows)
class _WinMM:
    class Caps(ctypes.Structure):
        _fields_ = [("wMid", ctypes.c_ushort), ("wPid", ctypes.c_ushort), ("vDriverVersion", ctypes.c_uint),
                    ("szPname", ctypes.c_wchar * 32), ("wTechnology", ctypes.c_ushort),
                    ("wVoices", ctypes.c_ushort), ("wNotes", ctypes.c_ushort),
                    ("wChannelMask", ctypes.c_ushort), ("dwSupport", ctypes.c_uint)]

    class Header(ctypes.Structure):
        pass

    Header._fields_ = [("lpData", ctypes.c_char_p), ("dwBufferLength", ctypes.c_uint32),
                       ("dwBytesRecorded", ctypes.c_uint32), ("dwUser", ctypes.c_size_t),
                       ("dwFlags", ctypes.c_uint32), ("lpNext", ctypes.c_void_p),
                       ("reserved", ctypes.c_size_t), ("dwOffset", ctypes.c_uint32),
                       ("dwReserved", ctypes.c_size_t * 8)]

    def __init__(self):
        c = ctypes
        self.w = w = c.WinDLL("winmm")
        w.midiOutGetNumDevs.restype = c.c_uint
        w.midiOutGetCapsW.argtypes = [c.c_size_t, c.c_void_p, c.c_uint]
        w.midiOutOpen.argtypes = [c.POINTER(c.c_void_p), c.c_uint, c.c_size_t, c.c_size_t, c.c_uint32]
        w.midiOutShortMsg.argtypes = [c.c_void_p, c.c_uint32]
        for f in (w.midiOutPrepareHeader, w.midiOutLongMsg, w.midiOutUnprepareHeader):
            f.argtypes = [c.c_void_p, c.c_void_p, c.c_uint]
        w.midiOutClose.argtypes = [c.c_void_p]

    def destinations(self) -> list[tuple[str, int]]:
        out = []
        for i in range(self.w.midiOutGetNumDevs()):
            caps = self.Caps()
            if not self.w.midiOutGetCapsW(i, ctypes.byref(caps), ctypes.sizeof(caps)):
                out.append((caps.szPname, i))
        return out

    def send_all(self, dest: int, messages: list[Step]) -> None:
        h = ctypes.c_void_p()
        if self.w.midiOutOpen(ctypes.byref(h), dest, 0, 0, 0):
            raise MidiError("the MIDI port cannot be opened (is another app using it?)")
        try:
            for st in messages:
                if st.wait:
                    time.sleep(st.wait / 1000)
                elif len(st.data) <= 3 and st.data[0] != 0xF0:
                    word = sum(b << (8 * i) for i, b in enumerate(st.data))
                    if self.w.midiOutShortMsg(h, word):
                        raise MidiError("MIDI send failed")
                else:
                    buf = ctypes.create_string_buffer(st.data, len(st.data))
                    hdr = self.Header(lpData=ctypes.cast(buf, ctypes.c_char_p), dwBufferLength=len(st.data))
                    size = ctypes.sizeof(hdr)
                    if self.w.midiOutPrepareHeader(h, ctypes.byref(hdr), size):
                        raise MidiError("MIDI send failed")
                    try:
                        if self.w.midiOutLongMsg(h, ctypes.byref(hdr), size):
                            raise MidiError("MIDI send failed")
                        end = time.monotonic() + 2
                        while not hdr.dwFlags & 1 and time.monotonic() < end:     # MHDR_DONE
                            time.sleep(0.005)
                    finally:
                        self.w.midiOutUnprepareHeader(h, ctypes.byref(hdr), size)
        finally:
            self.w.midiOutClose(h)


# ---------------------------------------------------------------- ALSA raw MIDI (Linux)
class _AlsaRaw:
    def destinations(self) -> list[tuple[str, str]]:
        out = []
        for dev in sorted(glob.glob("/dev/snd/midiC*D*")):
            card, _, num = Path(dev).name[len("midiC"):].partition("D")
            name = ""
            info = Path(f"/proc/asound/card{card}/midi{num}")
            try:
                name = info.read_text().splitlines()[0].strip()
            except (OSError, IndexError):
                try:
                    name = Path(f"/proc/asound/card{card}/id").read_text().strip()
                except OSError:
                    pass
            out.append((f"{name or 'MIDI'} (hw:{card},{num})", dev))
        return out

    def send_all(self, dest: str, messages: list[Step]) -> None:
        try:
            with open(dest, "wb", buffering=0) as f:
                for st in messages:
                    if st.wait:
                        time.sleep(st.wait / 1000)
                    else:
                        f.write(st.data)
        except OSError as e:
            raise MidiError(str(e)) from e


# ---------------------------------------------------------------- public API
_backend = None


def _get():
    global _backend
    if _backend is None:
        if _android():
            raise MidiError("MIDI is not supported on Android yet")
        try:
            if sys.platform in ("darwin", "ios"):
                _backend = _CoreMidi()
            elif sys.platform == "win32":
                _backend = _WinMM()
            elif sys.platform.startswith("linux"):
                _backend = _AlsaRaw()
            else:
                raise MidiError(f"MIDI is not supported on {sys.platform}")
        except (OSError, AttributeError, ValueError) as e:
            raise MidiError(f"MIDI is not available: {e}") from e
    return _backend


def supported() -> bool:
    try:
        _get()
        return True
    except MidiError:
        return False


def _unique(dests):
    seen: dict[str, int] = {}
    out = []
    for name, ref in dests:
        seen[name] = seen.get(name, 0) + 1
        out.append((name if seen[name] == 1 else f"{name} #{seen[name]}", ref))
    return out


def ports() -> list[str]:
    """Names of the MIDI outputs (destinations) available now; [] where MIDI is not supported."""
    try:
        return [n for n, _ in _unique(_get().destinations())]
    except MidiError:
        return []


def send(port: str, steps: list[Step]) -> int:
    """Send the steps to the port named `port`, pausing at the waits; returns the number of messages sent.
    MidiError if MIDI is not available, the port is not connected or sending fails."""
    b = _get()
    dests = dict(_unique(b.destinations()))
    if port not in dests:
        raise MidiError(f"MIDI port not found: {port}")
    messages = [s for s in steps if s.data or s.wait]
    if isinstance(b, _CoreMidi):
        for st in messages:
            if st.wait:
                time.sleep(st.wait / 1000)
            else:
                b.send(dests[port], st.data)
    else:
        b.send_all(dests[port], messages)
    return sum(1 for s in messages if s.data)


def resolve(name: str | None, default: str | None, aliases: dict[str, str], available: list[str]) -> str | None:
    """The real port for a `port` name of a song: None → the default port; a name given in the settings
    (any case) → its port; otherwise a real port with that name, or whose name starts with it (any case).
    None if that port is not connected now (or nothing is set)."""
    if name is None:
        real = default
    else:
        key = name.casefold()
        real = next((p for a, p in aliases.items() if a.casefold() == key), None)
        if real is None:
            real = next((p for p in available if p.casefold() == key), None) or \
                   next((p for p in available if p.casefold().startswith(key)), None)
    return real if real in available else None


def send_song(steps: list[Step], default: str | None, aliases: dict[str, str]) -> tuple[int, list[str], list]:
    """Send a song's MIDI steps, each to the port its `port` name resolves to (see resolve), in order and
    with the pauses. Returns (messages sent, real ports used, names not resolved: None = the default port).
    Messages for a port that is not available are skipped; MidiError if MIDI is missing or a send fails."""
    _get()                                          # MidiError where MIDI is not available
    available = ports()
    sent, used, missing = 0, [], []
    run: list[Step] = []
    run_port: str | None = None

    def flush():
        nonlocal sent
        if run and run_port is not None:
            sent += send(run_port, run)
        run.clear()

    for st in steps:
        if st.wait and not st.data:
            if run_port is None:
                time.sleep(st.wait / 1000)
            else:
                run.append(st)
            continue
        real = resolve(st.port, default, aliases, available)
        if real is None:
            if st.port not in missing:
                missing.append(st.port)
            continue
        if real != run_port:
            flush()
            run_port = real
        if real not in used:
            used.append(real)
        run.append(st)
    flush()
    return sent, used, missing
