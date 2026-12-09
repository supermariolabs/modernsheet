"""MIDI mappings of the visual note editor (SPEC §2.12c): a named set of "MIDI event → action", so that pads,
buttons and knobs of a keyboard choose durations, switch Chord on and off, move the cursor…

Standard library only. A mapping is a dict {action id: event key}; the event keys are midi_in.Event.key
("note 36 ch10", "cc 20=127 ch1", "pc 5 ch1"). The notes themselves need no mapping: a note-on that is not
mapped is a note to insert. A controller is mapped with its value ("cc 20=127 ch1"): the action fires only when
that controller sends that value. The app keeps the mappings in its settings (Settings.midi_mappings).
"""
from __future__ import annotations

import re

# the actions of the palettes of the visual editor, notes and chords, in their groups and order, except the piano
# keys: ids used in the mappings. ONE mapping for both palettes (SPEC §2.12c): an action both have (Edit, ↑ ↓, the
# placeholder `_`) works on either, by the same event; the others only in their own mode. MODES: the groups'
GROUPS: list[tuple[str, list[str]]] = [
    ("piano", ["up", "down", "oct_up", "oct_down"]),          # beside the piano keys (those are not mapped)
    ("edit", ["bar_before", "left", "right", "delete", "add_bar", "dup_bar", "repeat_start", "repeat_end", "double_bar",
              "undo", "redo"]),
    ("duration", ["fig1", "fig2", "fig4", "fig8", "fig16", "fig32", "fig64", "dot", "dots2"]),
    ("rest", ["rest", "bar_rest", "space"]),
    ("more", ["chord", "tie", "group", "ungroup"]),   # temporary: its name is still to be chosen
    ("c_piano", ["enharmonic", "bass"]),
    ("c_duration", ["beats_auto", "beats_0.5", "beats_1", "beats_1.5", "beats_2", "beats_3", "beats_4"]),
    ("c_symbols", ["slash", "repeat_chord", "stop"]),
    ("c_marks", ["optional", "push", "tie_mark", "fermata", "diamond"]),
]
ACTIONS = [a for _, ids in GROUPS for a in ids]
BOTH = {"up", "down", "space", "bar_before", "left", "right", "delete", "add_bar", "dup_bar", "repeat_start",
        "repeat_end", "double_bar", "undo", "redo"}       # the actions of both palettes
CHORDS_ONLY = {a for g, ids in GROUPS if g.startswith("c_") for a in ids}


def mode(action: str) -> str:
    """Where an action works: "both", "notes" or "chords"."""
    return "chords" if action in CHORDS_ONLY else "both" if action in BOTH else "notes"


def sections() -> list[tuple[str, list[tuple[str, list[str]]]]]:
    """The mapping window's sections, in common, notes only, chords only: each its groups (in GROUPS' order) with
    their actions of that mode."""
    return [(m, [(g, [a for a in ids if mode(a) == m]) for g, ids in GROUPS if any(mode(a) == m for a in ids)])
            for m in ("both", "notes", "chords")]
# what a mapping still does on the chords when the chord palette has no such button (SPEC §2.12c)
ON_CHORDS = ("left", "right", "undo", "redo")

KEY_RE = re.compile(r"(note|pc) (\d{1,3}) ch(\d{1,2})|(cc) (\d{1,3})=(\d{1,3}) ch(\d{1,2})")
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def valid_key(key: str) -> bool:
    kind, num, ch, value = describe(key or "")
    return bool(kind) and num <= 127 and value <= 127 and 1 <= ch <= 16


def clean(mapping) -> dict[str, str]:
    """A mapping read from the settings: known actions with valid event keys, an event used only once."""
    out: dict[str, str] = {}
    if isinstance(mapping, dict):
        for action, key in mapping.items():
            if action in ACTIONS and isinstance(key, str) and valid_key(key) and key not in out.values():
                out[action] = key
    return out


def assign(mapping: dict[str, str], action: str, key: str | None) -> dict[str, str]:
    """A copy of `mapping` with `action` on `key` (None: no event); another action on that key loses it."""
    out = {a: k for a, k in mapping.items() if a != action and k != key}
    if key:
        out[action] = key
    return {a: out[a] for a in ACTIONS if a in out}


def action_for(mapping: dict[str, str], key: str) -> str | None:
    return next((a for a, k in mapping.items() if k == key), None)


def describe(key: str) -> tuple[str, int, int, int]:
    """(kind, number, channel, value) of an event key, for showing it: ("note", 36, 10, 0), ("cc", 20, 1, 127)…
    ("", 0, 0, 0) if it is not one."""
    m = KEY_RE.fullmatch(key)
    if not m:
        return "", 0, 0, 0
    if m.group(4):
        return "cc", int(m.group(5)), int(m.group(7)), int(m.group(6))
    return m.group(1), int(m.group(2)), int(m.group(3)), 0


def note_name(num: int) -> str:
    """60 → C4 (the octave of MIDI note 60 is 4)."""
    return f"{NAMES[num % 12]}{num // 12 - 1}"
