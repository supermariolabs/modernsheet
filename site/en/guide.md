---
title: App guide
slug: guide
nav: 3
other: guida
description: How to install and use Modern Sheet: library, editor, PDF, Google Drive sync, import.
---

# App guide

[TOC]

## Installing Modern Sheet

Download the app for macOS, Windows (also from the Microsoft Store), Linux or Android from the [Download](/en/download/) page, which also explains how to open it the first time. For iPad and iPhone there is the TestFlight beta, until the App Store release.

## The library

On first start the library holds the **examples** folder with the example songs: a good way to see every feature. Your songs go next to it, in folders of your choice.

- **Cards** with title, artist, key, time, BPM, tags, file name and creation and modification dates. The icon on the right switches to the **list** view.
- **Sorting** by title, artist, key, BPM, last modified or date created, ascending or descending, from the button next to the search. By title and artist the songs are **grouped by letter** (A, B, C…).
- **Folders**: *New folder* at the bottom right; the **⋮** menu of a folder **renames** it (references to MusicXML files are updated).
- **Songs with the same title**: the detail that tells them apart (modification date, creation date or file name) is in orange, and the most recent comes first.

### Search

Search looks through the whole library, subfolders included, ignoring case and accents.

| Type | Finds |
|---|---|
| `blues monday` | songs containing all the words (title, artist, tags, file name) |
| `#jazz` | songs tagged *jazz* |
| `A*` | titles **starting** with A |
| `*love` | titles **ending** with "love" |
| `*hey jude*` | songs **containing** "hey jude", spaces included |
| `A* & #jazz` | both conditions (**and**) |
| `A* \| B*` | at least one of them (**or**); `&` binds tighter than `\|` |

## Reading and editing a song

Tapping a card opens the song in **view mode**: just the sheet, with transposition above it and the **Appearance** button, which opens the other options.

- **Transpose** – / +: changes chords and key signatures.
- **Appearance**: **Fake Book** or **Clean**; **Grid** (all bars equal) or **Fill** (a song or a section can set one in the source with `{bar_width}`); **jazz symbols**; **Do Re Mi** (chords and keys with Italian note names; the source keeps the letters); **colours by section**.
- **Staff / Both / Tab**: for guitar players, the notated parts also as **tablature**, under the staff or in its place (with the rhythm under the numbers). The app chooses string and fret to stay in a comfortable position; with `{capo}` frets start from the capo. Where needed, correct it in the song: `{tab_position: 5}` (the hand around the 5th fret), `~3` after a note (that string), `{tuning: drop D}` (tuning, also bass and ukulele).
- **Full screen** (the icon with four corners): only the pages remain. To leave, use the button at the top right or the **Esc** key.
- Arrow keys, Page Up/Down, the space bar and **Bluetooth pedals** that send those keys turn the pages.

The **pencil** opens the editor next to the sheet:

- the **guided editor**: the **+ Insert** button above the text (or ⌘I / Ctrl+I) opens the list of blocks, grouped as *Structure* (section, reference, header), *Bars* (chord, repeat, notes, text) and *Directions* (key and time, signs, layout, guitar); those that cannot go where the caret is are greyed, with the reason. Each block opens a dialog with the options and shows the source that will be written; *Insert* puts it in the right place, at the caret. Where it makes sense you can ask for **example content** (chords, notes, lyrics in the song's key): it sits between two comment lines, `# ▼ EXAMPLE…` and `# ▲ end of the example`, reminding you to replace it with the real content;
- the **chord editor** (*experimental*: it is new and may have bugs; only the rows you change are rewritten, with *Apply*, and it can be undone with ⌘Z / Ctrl+Z): with the caret inside a section (outside notes blocks) the **Chords** button appears (or ⌘⇧A / Ctrl+Shift+A), which opens the section **on the sheet**, in large. Click a chord (or a bar) and use the buttons or the keyboard: `A`–`G` adds a chord (then type the rest of the name, e.g. `m7` or `/E`, and Enter), `1`–`9` the duration in beats (`0` automatic), the quality buttons change `m`, `7`, `maj7`… keeping root and bass; there are also ♯/♭, stop `/`, `%`, the marks (optional, push, tie, slashes, fermata, diamond), *+ Bar*, *Duplicate*, *− Bar*, `|:` `:|` `||`, and fields for name, annotation and lyrics. Deleting a chord keeps its lyrics in the bar. Grey bars (notes, MusicXML, special rows) are edited as text; a row without bar lines, if you change it, is written again with bar lines;
- the **note editor** (*experimental*: it is new and may have bugs; the block is rewritten only with *Apply* and can be undone with ⌘Z / Ctrl+Z): with the caret inside a notes block (`{start_of_notes}`) the **Notes** button appears (or ⌘⇧N / Ctrl+Shift+N), which opens the block **on the staff**, in large. Click a note to pick it and change it with the buttons or the keyboard, as in notation software: `A`–`G` adds a note (with the key signature's accidental), `1 2 4 8 6 3` the duration (6 = 1/16, 3 = 1/32), `.` the dot, `L` the tie, `R` a rest, `+ - 0` sharp, flat and natural, `↑ ↓` one step (with ⇧ an octave), `← →` moves, `⌫` deletes, Enter adds a bar; the note's chord and syllable go in the two fields at the bottom. Bars that are short or too long turn orange, but notes never move to the next bar by themselves. *Apply* writes the block back into the text (one undo step). A block with comments or directives inside it is edited as text: the app tells you so;
- **syntax highlighting** and **suggestions** for directives when you type `{` (Enter or Tab to choose);
- what you changed since the last save has a **green background** (brighter on the text you wrote), which goes away when you save;
- **Undo** and **Redo** step by step (a word at a time) with the ↶ ↷ buttons at the top or with ⌘Z / Ctrl+Z and ⌘⇧Z / Ctrl+Y;
- the preview updates as you type; **warnings** are listed under the editor, and tapping one jumps to the line;
- a **tab for every MusicXML file** the song cites, **read only**: the file is shown indented and coloured, and the **Convert to notes in the song** button writes its bars into the `.chs` as notes (`{start_of_notes}`), in place of the reference, which stays as a comment for the record (the MusicXML file is not touched); check the preview and save;
- **Save** (⌘S / Ctrl+S) turns green when there is something to save;
- the **Export and share** menu (the share icon): **Export PDF**; on iPad, iPhone and Android **Share PDF** and **Share .chs source** send the file to Mail, Files, AirDrop, WhatsApp…; *Song with MusicXML (.zip)* exports the song together with its MusicXML files;
- the **⋮** menu (more actions): **Save as** and, at the bottom, in red, **Delete song**, which deletes the song and its MusicXML files after a confirmation listing the files.

The **open book**, in place of the pencil, closes the editor and goes back to the sheet.

The app writes the `{created}` and `{modified}` dates into the file by itself.

## Sync

The library is always **local**: the app works without a network. In *Settings › Sync* you can keep it in step with:

- **Google Drive**: *Connect*, then enter the code shown at google.com/device. The app only sees the files it creates, in a "Modern Sheet" folder of your Drive (the name can be changed).
- **a folder**: for example inside iCloud Drive, Dropbox or Google Drive for desktop, whose client carries it to your other computers.

Sync runs at start, after every save, every 5 minutes and with *Sync now*. Nothing gets lost: if the same song changes on two devices **both versions** are kept, and deleted files go to the **trash** (the app's or Drive's). When a second device connects, the app first downloads what is already there and then adds only the missing songs.

## Importing songs

- **Import a .chs or .zip file** (icon in the library bar): copies a `.chs` into the open folder, with the MusicXML files it cites, never overwriting anything. A **`.zip`** with one song brings its MusicXML files too (handy on iPad and Android); a `.zip` with several songs, such as an exported library, goes into a new folder named after the archive.
- **Export the library** (*Settings › Folders*): all songs and MusicXML files in a `.zip`, with their folders: a backup, or the way to move to another device.
- **From chordsheet.com**: if your songs are on Chord Sheet Maker, a [command-line tool](https://github.com/supermariolabs/modernsheet/tree/main/tools/chordsheet_import) (it needs Python) converts them, then you open them in the app like the others.

## Settings

Language (Italian or English), songs folder, PDF folder, default display options (theme, grid, row spacing, chord symbols, note names, colours) and sync. On **iPad, iPhone and Android** the library lives inside the app: on iPad and iPhone you find it in the **Files** app under *On My iPad › Modern Sheet* (you can drag songs into it; with Google Drive it is the *Modern Sheet (Google Drive · account)* folder); folders are not chosen and syncing uses Google Drive. A song can set its own row spacing with `{row_spacing}`. Settings are kept on the device.
