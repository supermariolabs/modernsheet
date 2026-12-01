"""MIDI messages written in a .chs ({start_of_midi} … {end_of_midi}, SPEC §2.12d): what the app sends to a
MIDI device when the song is opened (sounds, banks, controllers of keyboards and other gear on stage).

Standard library only. `read()` turns the lines of the block into steps (messages as bytes, or pauses) plus
problems with their line; sending them is `midi_out.py`'s job.

One command per line, `#` starts a comment:

    channel 1          channel of the commands that follow (1-16, default 1)
    bank 0 3           bank select: CC 0 = MSB and, if given, CC 32 = LSB (0-127)
    program 12         program change, numbered 1-128 as on most instruments
    cc 7 100           control change: controller and value (0-127)
    sysex F0 … F7      system exclusive message, hexadecimal bytes
    raw B0 07 64       any message, hexadecimal bytes (the first one a status byte)
    wait 200           pause in milliseconds (0-5000), for devices that need time after a change
    port Expander      the commands that follow go to this port: a name given to a port in the app's
                       settings (each device maps it to its own real port) or a real port name;
                       `port` alone goes back to the default port

`bank`, `program` and `cc` also take the channel at the end of the line, `program 12 ch 2`, for that line only.
"""
from __future__ import annotations

import re
from dataclasses import dataclass

COMMANDS = ("channel", "bank", "program", "cc", "sysex", "raw", "wait", "port")
MAX_WAIT = 5000


@dataclass
class Step:
    data: bytes = b""          # a MIDI message (empty for a pause)
    wait: int = 0              # milliseconds to wait (a pause)
    line: int = 0              # source line (1-based)
    port: str | None = None    # `port` name in force (None: the default port)

    def __str__(self) -> str:
        return f"wait {self.wait}" if not self.data else " ".join(f"{b:02X}" for b in self.data)


def _int(word: str, lo: int, hi: int, what: str) -> int:
    if not re.fullmatch(r"\d+", word):
        raise ValueError(f"{what}: '{word}' is not a number")
    n = int(word)
    if not lo <= n <= hi:
        raise ValueError(f"{what}: {n} out of range ({lo}-{hi})")
    return n


def _hex(words: list[str]) -> bytes:
    out = []
    for w in words:
        w = w.removeprefix("0x").removeprefix("0X")
        if not re.fullmatch(r"[0-9A-Fa-f]{1,2}", w):
            raise ValueError(f"'{w}' is not a hexadecimal byte (00-FF)")
        out.append(int(w, 16))
    return bytes(out)


def read(lines: list[tuple[int, str]]) -> tuple[list[Step], list[tuple[int, str]]]:
    """The steps of a MIDI block from its (line number, text) lines, and the problems found as
    (line number, message). A wrong line is skipped, the others are kept."""
    steps: list[Step] = []
    problems: list[tuple[int, str]] = []
    channel = 1
    port: str | None = None
    for lineno, raw in lines:
        text = raw.split("#", 1)[0].strip()
        if not text:
            continue
        words = text.split()
        cmd, args = words[0].lower(), words[1:]
        first = len(steps)
        try:
            ch = channel
            if cmd in ("bank", "program", "cc") and len(args) >= 2 and args[-2].lower() in ("ch", "channel"):
                ch = _int(args[-1], 1, 16, "channel")
                args = args[:-2]
            if cmd == "port":
                port = " ".join(args) or None
                continue
            if cmd == "channel":
                if len(args) != 1:
                    raise ValueError("channel: one number expected (1-16)")
                channel = _int(args[0], 1, 16, "channel")
            elif cmd == "program":
                if len(args) != 1:
                    raise ValueError("program: one number expected (1-128)")
                steps.append(Step(bytes([0xC0 | ch - 1, _int(args[0], 1, 128, "program") - 1]), line=lineno))
            elif cmd == "bank":
                if len(args) not in (1, 2):
                    raise ValueError("bank: MSB and optionally LSB expected (0-127)")
                msb = _int(args[0], 0, 127, "bank MSB")
                lsb = _int(args[1], 0, 127, "bank LSB") if len(args) == 2 else None
                steps.append(Step(bytes([0xB0 | ch - 1, 0, msb]), line=lineno))
                if lsb is not None:
                    steps.append(Step(bytes([0xB0 | ch - 1, 32, lsb]), line=lineno))
            elif cmd == "cc":
                if len(args) != 2:
                    raise ValueError("cc: controller and value expected (0-127)")
                steps.append(Step(bytes([0xB0 | ch - 1, _int(args[0], 0, 127, "cc controller"),
                                         _int(args[1], 0, 127, "cc value")]), line=lineno))
            elif cmd == "sysex":
                data = _hex(args)
                if len(data) < 2 or data[0] != 0xF0 or data[-1] != 0xF7:
                    raise ValueError("sysex: the bytes must start with F0 and end with F7")
                if any(b > 0x7F for b in data[1:-1]):
                    raise ValueError("sysex: the bytes between F0 and F7 must be 00-7F")
                steps.append(Step(data, line=lineno))
            elif cmd == "raw":
                data = _hex(args)
                if not data or data[0] < 0x80:
                    raise ValueError("raw: the first byte must be a status byte (80-FF)")
                steps.append(Step(data, line=lineno))
            elif cmd == "wait":
                if len(args) != 1:
                    raise ValueError(f"wait: milliseconds expected (0-{MAX_WAIT})")
                steps.append(Step(wait=_int(args[0], 0, MAX_WAIT, "wait"), line=lineno))
            else:
                raise ValueError(f"unknown MIDI command '{words[0]}' (expected {', '.join(COMMANDS)})")
        except ValueError as e:
            problems.append((lineno, str(e)))
            continue
        for st in steps[first:]:
            st.port = port
    return steps, problems
