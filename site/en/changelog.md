---
title: Changelog
slug: changelog
nav: 6
other: changelog
description: The history of the released versions of Modern Sheet.
---

# Changelog

The released versions of Modern Sheet, newest first. The apps are on the
[Download](/en/download/) page; every version with built apps has its own
[release on GitHub]({{repo}}/releases).

## 0.124.3 — December 18, 2026 {#v0.124.3}

[GitHub release]({{repo}}/releases/tag/v0.124.3) · apps for macOS, Windows, Linux and Android

- **The app never stops for an error**: if something goes wrong a red message shows at the bottom, with **Report**, and
  everything else keeps responding, even during a gig. Before, an error could freeze the window until a restart.
- **Key changes in setlists**: every − / + says so for a few seconds at the bottom, with **Undo** and **OK**; a click
  delivered twice no longer moves the key twice. The "key of the gig" is now called the **key you play in**.
- **Setlists in conflict**: if the sync finds the same setlist changed on two devices, the copy has the red
  **Conflict** label with the device and the time, and every card says when it was last changed.
- **Enter confirms** the windows with a text field (new folder, new setlist, rename…).
- **Fixes**: in the running order PDF a song's small lines no longer overlap; messages with a button go away by
  themselves.

## 0.123.3 — December 17, 2026 {#v0.123.3}

[GitHub release]({{repo}}/releases/tag/v0.123.3) · apps for macOS, Windows, Linux and Android

- **Key of the gig and sheet**: in setlists the key you play a song in is apart from the key you read it in. − and +
  choose the key of the gig and the sheet follows it; with *Unlock transposition* (the row's ⋮ menu) a bar over the
  preview moves the sheet alone, and a badge over the key says the transposition to set on the instrument (key F read in
  E: +1). The keys of existing setlists stay the key of the gig, and the song never changes. Live, the strip at the top
  shows the key and the instrument.
- **What to print in the running order**: before the running order PDF or the full one, a window lets you choose the
  details (artist, key of the gig, of the song and of the sheet, instrument, tempo, time signature, note for the
  evening) and remembers the choice.
- **Setlist folders**: inside *Setlists* you can make folders, even one inside another; a setlist's ⋮ menu moves it to
  another folder or duplicates it in the same one, named "Copy of…".

## 0.121.3 — December 16, 2026 {#v0.121.3}

[GitHub release]({{repo}}/releases/tag/v0.121.3) · apps for macOS, Windows, Linux and Android

- **Import plugins**: *Settings › Plugins* installs, turns on, turns off and removes plugins, small files with the rules
  to read songs from a site's pages (no code). *Import*, when you paste a link, tries the installed plugins, besides
  iReal Pro and chordsheet.com. The format is in the guide; `tools/make_plugin.py` makes the `.zip` from its JSON.
- **A Modern Sheet PDF as an external file**: − and + transpose it, and in place of the fixed pages you see the song
  the PDF carries, in the new key. Back at 0 the pages come back.
- **Notes on the PDF**: shown or hidden in *Appearance › Page* (`{pdf_notes}`); with the PDF transposed they are hidden
  by default, but can be shown. The *Notes* palette is more compact and fits one row on an iPad.
- **Lyrics view**: Clean style in the Legible font by default, if the song does not ask for others.
- **Library**: the cards always show artist, key, time and BPM, with a dimmed placeholder when missing.
- **Opening songs**: every song opens with the sheet alone, editor, *Notes* and *Appearance* closed.
- **Fixes**: in the editor ↑/↓ in the suggestions no longer move the cursor; a song imported from a PDF is named after
  its title; the *External file* box starts unticked for every file.

## 0.117.2 — December 15, 2026 {#v0.117.2}

[GitHub release]({{repo}}/releases/tag/v0.117.2) · apps for macOS, Windows, Linux and Android

- **Notes over an external PDF**: the **Notes** button over the sheet opens a palette to mark up the PDF's pages.
  Every mark becomes a line of the song, and can be undone and redone.
  - **Scroll** (the hand, chosen when it opens): the page scrolls. With the other tools the page stays still, so the
    stylus or your finger does not move it.
  - **Highlighter** (`{highlight}`): colours and tip 1 to 4; going over the same words again adds up the ink.
  - **Text** (`{pen}`): the **pen** writes the note right on the page, in handwriting, in blue, black, red or pencil
    grey, its size in points; **Move** drags a note, a double click opens it again.
  - **By hand** (`{ink}`): write and draw with a stylus, a finger or the mouse, in three line widths.
  - **Erase**: the **eraser** takes away strokes, lines and notes; the **whiteout** (`{whiteout}`) is a white marker
    that also covers the sheet under it.
  - Colours in a drop-down, sizes with − and +.
- **The song inside the PDF**: a song's PDF carries its `.chs`, attached. Importing it, Modern Sheet opens it again as
  a song to edit, tagged `pdf`; as an external file the song gets its title, artist, key and tags, with the rest of
  the source commented out. Not for songs with external files or MusicXML, nor for setlists and books.
- **Import**: one window for files and links, with the **External file** box that copies the file as it is instead of
  converting it.
- **External file**: the `{draft}` directive is now `{ext}` (the old one still reads); in the library a label says the
  file's kind (PDF, ChordPro, ChordSheet, TXT); the *Draft* ribbon only on the sections written afterwards; in
  *Appearance* the options that do nothing are greyed out.
- **Setlists**: *Share › Full PDF*, the running order and all the songs in the night's keys; transposition in
  semitones; *Open* takes the song to the night's key.
- **Search**: each result shows its folder, which a click opens.
- **Desktop**: the window reopens with last time's size and position.
- **Editor**: completion writes only the opening or closing tag; the visual editors' palette is centred under the
  sheet.
- **Fixes**: clearing a search with no results left the library empty; the cards' lines always in the same place; in
  full screen the buttons are easier to see.

## 0.104.4 — December 13, 2026 {#v0.104.4}

[GitHub release]({{repo}}/releases/tag/v0.104.4) · apps for macOS, Windows, Linux and Android

- **Setlists**:
  - **Share**: the **running order PDF** (a table of the songs with artist and the key of the evening, in two columns
    when there are many) and the **setlist with all its songs in a `.zip`** to pass on to another musician.
  - **Add break**: planned breaks between songs, with a note; live they are skipped but the strip at the top reminds
    you of them, and in the running order PDF the set after a break starts in the next column.
  - A song's **note for the evening** shows over the title of its sheet, highlighted like an annotation.
  - The selected row is easy to see (inverted colours); with none selected, added songs go at the end.
  - The key's − and + go on like the song's transposition, from −5 to −6 and not to +6.
- **Highlighted words**: `==words==` highlights parts of the lyrics and of `{text}` lines.
- **Layout**: a long chord followed by a short one (`[F#m7] [_] [_] [G#m7]`) no longer makes the bar take two slots,
  so the row keeps its bars.
- **Key detection**: in a blues the I7 is the tonic (a blues in E is no longer found in A).
- **Search**: starts from the open folder and goes down into its subfolders; in the Setlists folder it looks through
  the setlists.
- **Drafts**: *Import as a song* uses the key you are viewing the draft in.
- **Export .chs source** in the Export and share menu, desktop too.
- **Appearance**: *Save in the song* turns red when there are changes on trial, so it is not missed.

## 0.100.3 — December 11, 2026 {#v0.100.3}

[Release on GitHub]({{repo}}/releases/tag/v0.100.3) · apps for macOS, Windows, Linux and Android

- **Light or dark theme**: in *Settings › General › App appearance* choose light, dark or as the system (the default).
  On the first start a welcome window asks you, showing the effect on the whole app at once. Sheets stay on white paper.
- **New, consistent colours** across the app: dark teal as the main colour, teal for setlists, blue for the Examples,
  pink for errors, reports and drafts, orange for folders; backgrounds always grey and greys easier to read.
- **Colours by kind of section** lighter and more elegant, with text always readable.
- **Setlists**: a column with each song's **actual key** in the setlist's transposition (found from the chords when
  the song does not say it); the semitones between − and +.
- **Library**: folder, Examples and Setlists cards open wherever you click them.

## 0.95.1 — December 10, 2026 {#v0.95.1}

[Release on GitHub]({{repo}}/releases/tag/v0.95.1) · apps for macOS, Windows, Linux and Android

- **Draft imported as a song**: when a draft's text is a chordsheet.com source or has the chords above the lyrics,
  **Import as a song** over the sheet turns it into a new song in the same folder; the draft stays.
- **Editor**: **Ctrl+Space** opens the directive suggestions by hand, also on an empty line or after the first
  letters of a name; suggestions on the last line are no longer cut off.
- ***Insert* windows** look like the visual editors' palette: titled boxes, buttons for short choices, menus for long
  ones, switches as buttons.
- **Sync**: deleting, renaming or moving during a sync pauses it and starts it again right after, instead of waiting
  long and giving up; a deleted folder goes to Google Drive's trash at once in one operation, not file by file.

## 0.91.4 — December 9, 2026 {#v0.91.4}

[Release on GitHub]({{repo}}/releases/tag/v0.91.4) · apps for macOS, Windows, Linux and Android

- **Grid style** (`{theme: grid}`, *Appearance › Style › Grid*): bars as cells of chords, without staff, as in a chord
  chart. Title in capitals and centred, a compact header with key, time and tempo on one line, sections coloured as in
  the other styles (one colour or by type), large chords and close rows; the sizes and spacing in *Appearance* start from
  there.
- **Drafts from chordsheet.com**: a draft with the text of a chordsheet.com song (its *Chords* field) is drawn as a
  grid, with the site's layout and our fonts, and follows the *Appearance* options that make sense there (the others are
  disabled). The song's properties written as comments at the top of the text (`# Key: E Major`, `# Tags: …`) give
  title, artist, key, time and tags, when importing too.
- **Transposition**: up, chords take sharps (C → C#), down, flats (D → Db), so you choose the spelling; drafts with
  the chords above the lyrics now transpose with the song as well.
- **Annotations over large chords**: with enlarged chords or annotations, annotations move above the chord instead of
  covering it.
- **Import › From file…** first in the menu, with the accepted formats below it.
- Fixes: *Rename folder* during a sync stops it and renames at once; on desktop **Esc** in full screen takes window
  and app out together; chordsheet.com's key «E Minor (1 #)» is read; PDF drafts show in the Android app. *Settings* open again: the font choice stopped them with an error.

## 0.84.0 — December 9, 2026 {#v0.84.0}

[Release on GitHub]({{repo}}/releases/tag/v0.84.0) · apps for macOS, Windows, Linux and Android

- **Drafts**: a song to use before there is time to write it. `{draft}` puts the «Draft» ribbon on its card;
  `{draft: $tmp=file.txt}` shows the text file as it is (for instance lyrics with the chords above), under the song's
  header and with the ribbon on its pages, and a **PDF** too (`$tmp=file.pdf`), its pages drawn by the system's own PDF
  reader. The `.chs` sections, if any, come after. *Import › Draft (.txt, .pdf)* in the library and *Insert › Draft* in
  the editor make them; the file is copied next to the song ([format](/en/format/#draft)). New lesson *026 · Bozza* in
  the examples.
- **MusicXML import with a preview**: in the window you also choose the **bars** to import (from – to) and see below how
  they will look, drawn. The same from **Insert › From MusicXML**, which puts the bars into the open song: converted into
  notes of the song or keeping the file with a `{musicxml}` line.

## 0.80.0 — December 9, 2026 {#v0.80.0}

[Release on GitHub]({{repo}}/releases/tag/v0.80.0) · apps for macOS, Windows, Linux and Android

- **Piano voicings**: `[C7 $left=3,7 $right=9,b5]` says which degrees of the chord each hand plays. In the preview, with
  the mouse on the chord or tapping it, a small keyboard shows with the left hand in orange and the right in green; a
  chord without a voicing shows its own notes from the root. In *Appearance › Chords and notes › Voicings* the
  keyboards go on the sheet and in the PDF too: *Show* the written ones, *All* every chord the first time it comes
  ([format](/en/format/#piano-voicings)).
- **One MIDI mapping for notes and chords**: the shared buttons answer the same pad in both palettes, and the chords'
  own can be mapped too (♯/♭, Bass, durations, symbols, marks).
- **Full screen, Whole page**: the page is shown down to its last section, without the empty space at the bottom, so a
  short song shows bigger.

## 0.75.1 — December 9, 2026 {#v0.75.1}

[Release on GitHub]({{repo}}/releases/tag/v0.75.1) · apps for macOS, Windows, Linux and Android

- **Piano keyboard in the visual editor**: notes and chords are written with an octave of a piano, in the palette or
  from the computer's keyboard (Z X C V B N M the white keys, S D G H J the black ones). Notes come with their
  accidentals (a natural against the key signature appears by itself) and ↑ ↓ move them a semitone. On chords a key
  gives the root or, with *Bass* on, the bass; ♯/♭ writes the root by its other name and ↑ ↓ transpose the chord.
- **Palettes rearranged**: notes and chords share one layout, a grid with no gaps with the Keyboard on the left, the
  same *Edit* group in both (‹ Bar, ← → ⌫, Bar ›, Duplicate, `|:` `:|` `||`, now on notes too) and the fields always
  in the same place. New: the double dot and the *Rest* group with rest, whole-bar rest and placeholder.
- **Placeholder `_`** in notes: it keeps time and prints nothing; a new bar is full of them (one per beat) and the
  notes you write take their place; it can carry a syllable, a chord and an annotation ([format](/en/format/)).
- **A more direct editor**: the syllable, chord and annotation fields apply as you type (only the X to clear them
  is left); ↑ ↓ move between syllable, note and chord; an irregular group written in a new bar keeps the bar's length.
- **Editor text size**: − and + buttons on the right of the bar above the source.
- **Appearance panel**: the buttons' text is centred.

## 0.72.4 — December 9, 2026 {#v0.72.4}

[GitHub release]({{repo}}/releases/tag/v0.72.4) · apps for macOS, Windows, Linux and Android

- **A more compact Appearance panel**: every option is a box with buttons like the visual editor's palette, and the boxes
  sit side by side: on a tablet in landscape each tab fits one row.
- **Bars per line beyond the page**: if you ask for more bars than fit (16 on an upright sheet, say), Modern Sheet uses
  the highest number that fits, the same in every row, with a warning; before, rows came out uneven and the columns out
  of line ([format](/en/format/#layout)).
- **Full screen on phones and tablets**: the top bar and the report button stay inside the system bars instead of under
  them, and on a narrow screen the bar wraps. The button to leave is now an icon alone, so the bar takes less room.

## 0.72.0 — December 7, 2026 {#v0.72.0}

[GitHub release]({{repo}}/releases/tag/v0.72.0) · apps for macOS, Windows, Linux and Android

- **Export to MusicXML**: *Export to MusicXML* in the song's *Export and share* menu writes the song, transposed as you see
  it, to a file you can open in MuseScore, Dorico, Sibelius or Finale: chords over rhythm slashes, notes where you wrote
  them, lyrics, repeats, endings and signs ([guide](/en/guide/#the-editor)).
- **Import from MusicXML**: *Import › From MusicXML* turns a lead sheet into a new song. The chords are taken by themselves
  from the part that has them; in a menu you choose which part the notes come from, or *None* for the chords alone.
  Sections, repeats, endings, signs, key and tempo come from the file ([guide](/en/guide/#importing-songs)).
- **Chords view**: in *Appearance › Page › View*, next to *Lead sheet* and *Lyrics*, the song as a grid of chords, with no
  notes and no words; `{view: chords}` makes it open that way ([guide](/en/guide/#reading-a-song)).
- The visual note editor also reads a row that begins with its ending (`{volta: 2} [D]R* | …`).

## 0.69.0 — December 7, 2026 {#v0.69.0}

[GitHub release]({{repo}}/releases/tag/v0.69.0) · apps for macOS, Windows, Linux and Android

- **Page turns from MIDI**: a MIDI pedal, pad or button turns the pages like the arrow keys, in the full screen mode
  chosen and live in setlists too. Set it under *Settings › MIDI › Page turns*: choose the device, tap *Learn* and press
  the pedal ([guide](/en/guide/#midi-commands)).
- **Keyboard mappings** in step with the visual editor: the groups in the palette's order, and on rows of chords mapped
  arrows and undo still work.
- The guide has new screenshots: the visual editor on chords and notes, the full screen.

## 0.68.1 — December 7, 2026 {#v0.68.1}

[GitHub release]({{repo}}/releases/tag/v0.68.1) · apps for macOS, Windows, Linux and Android

**Full screen** ([guide](/en/guide/#reading-a-song))
- Two modes: **By page**, turned with the arrows, the pedal, ‹ › or a tap (upper half back, lower half on), with no
  scrolling nor zoom; **Continuous**, to scroll, with the − % + zoom.
- Each with **Whole page** or **Width**; by page at width it goes on by portions, always cut between one row of bars
  and the next. Chosen in the bar at the top, now semi-transparent, and in the Settings.
- The same choices work **live in setlists**, from the strip at the top ([guide](/en/guide/#setlists-playing-live)).

**Appearance**
- *Page* has two options for lead sheet and lyrics: **Columns** (one or two) and **Page** portrait or landscape
  (`{orientation: landscape}`). *One page* is gone.

**Editing on the sheet** ([guide](/en/guide/#editing-on-the-sheet))
- No longer experimental. A **/ Bass** switch, the chord quality from a menu, palette and fields all alike, a window as
  wide as the screen.
- The arrows walk all the section's bars, across chords and notes and from one page to the next.
- **Syllables one after another**: tap a syllable and type, Space or → for the next; a frame shows where you are.

**Notes and MusicXML**
- The **sixty-fourth note** (`64`); a lone thirty-second now has its flags.
- MusicXML with **several parts**: `| part=2` or `part="Voice"`, chord symbols taken from another part if missing
  ([format](/en/format/#notes-from-musicxml)).

**Examples**
- They are a **path of 25 lessons**, from *001 · Primi accordi* to *025 · Tutto insieme*, shown in order.

**Library**
- Cards in orders without groups no longer have empty strips.

## 0.68.0 — December 7, 2026 {#v0.68.0}

[GitHub release]({{repo}}/releases/tag/v0.68.0) · apps for macOS, Windows, Linux and Android

**Editing on the sheet**
- One **visual editor for the section**: tap a chord to edit the chords, a note for the notes, a chord over a note for
  that chord; shared undo and *Apply* ([guide](/en/guide/#editing-on-the-sheet)).
- One **chord palette**, the same on chord rows and over notes, with *Edit* first as in the note palette: the buttons
  that make no sense there are off.
- A root changes the chosen chord (keeping quality and bass); **Space** adds an empty slot to turn into a chord, and on
  notes moves to the next note with an empty chord to fill.
- The arrow keys move only the selection on the sheet; with a note chosen you can turn the page.
- *Syllable* and *Annotation* fields with a ✓ button besides Enter; annotations on the chords over notes too.
- If an action fails the window stays usable: *Cancel* always closes it and the song is left untouched.

**Format** ([format](/en/format/#format-versions))
- **Format v2**: in place of a chord the symbols `[_]` (space), `[/]` (rhythm slash) and `[%]`, with their duration
  like a chord; the stop is written `[N.C.]`. v1 songs read as before and *Upgrade the format* converts them keeping the
  rhythm.
- `{link: URL}`: a reference link for the song, a button in the app and clickable in the PDF
  ([header](/en/format/#header)).
- New example *Accordi e note*: chord symbols and melody in the same section.

**Library**
- Card view with a **full grid**: a letter can start mid-row and every row shows its letter.
- **A–Z index** on the right, in cards and list: tap a letter to jump to where its songs start
  ([guide](/en/guide/#the-library)).
- The ⋮ menu of the last card is no longer against the edge.

## 0.67.1 — December 5, 2026 {#v0.67.1}

[GitHub release]({{repo}}/releases/tag/v0.67.1) · apps for macOS, Windows, Linux and Android

- **Export as .zip** from the ⋮ menu of a library folder: its songs, with their subfolders and the MusicXML files they
  cite, to send to someone or import elsewhere ([guide](/en/guide/#importing-songs)).
- Unsaved changes show as an **icon** (a page with a pen, green like *Save*) beside the title and in the tab, instead of
  the dot.
- A key added to a lyrics-view song after its first lines of words now shows on its **library card** too.

## 0.67.0 — December 5, 2026 {#v0.67.0}

[GitHub release]({{repo}}/releases/tag/v0.67.0) · apps for macOS, Windows, Linux and Android

**Key**

- When the editor opens, Modern Sheet **finds the key from the chords**, with the **key changes**, and shows it above
  the source. If it disagrees with the `{key}` written it says so, and a tap takes you to the line; the ✕ ignores it
  (`{key_check: off}`) ([guide](/en/guide/#the-editor)).
- In songs **with no key**, **Accept** writes it in the right place. Without `{key}` a song has a warning, and the header
  no longer prints a made-up *Key C*; imports without a key write the one found.
- In the editor, **chords out of the key** are red (only potentially: a secondary dominant is).

**Appearance**

- **A choice of fonts** for each style: for Fake Book *Handwritten* or *Jazz* (marker pen), for Clean *Modern*, *Classic*
  (engraved) or *Legible* (high legibility), in *Appearance*, in Settings or with `{font}`.
- A section that goes on to the next page repeats its box there, **← Chorus**, so you know where you are.

**Editor**

- The suggestions for `{start_of_…}` write the same block as the *Insert* menu, with an example; completion no longer
  moves the caret to the wrong place.
- `["---"]`, an annotation with no chord, no longer gives a warning.
- The lyrics view has no visual note and chord editors, which work on bars.

## 0.66.0 — 3 December 2026 {#v0.66.0}

[Release on GitHub]({{repo}}/releases/tag/v0.66.0) · apps for macOS, Windows, Linux and Android

**Words and chords**

- **Import** also takes **`.txt` files with the chords over the words**, as chord sites have them: every chord lands on its
  syllable, *Intro:*, *Verse 1*, *Chorus* become sections, and chords in Do Re Mi (`DO7+`, `SI7/4`) become letters
  ([guide](/en/guide/#importing-songs)).
- The Lyrics view can be **in two columns** (`{columns: 2}`): a long song on one sheet.
- **Hide chords**, for singers: the words, the annotations and the section boxes remain (`{chords: hide}`).

**Appearance**

- Every option works the same way: each change is a **trial**, changed tabs have a dot, and **one *Save in the song***
  writes every change into the song. Style, chord symbols, note names and pages can be saved too.

**Editor**

- **Line numbers** beside the source; tapping a warning really takes the editor to its line.

## 0.65.2 — 3 December 2026 {#v0.65.2}

[Release on GitHub]({{repo}}/releases/tag/v0.65.2) · apps for macOS, Windows, Linux and Android

**Appearance**

- The **Appearance** panel is tidier: three tabs (*Page*, *Chords and notes*, *Sizes*), with the name of every option on the
  left and the controls lined up ([guide](/en/guide/)).
- On a phone the controls no longer run off the screen.
- *2 pages landscape* is now **2 side by side**, and *Back to the song's sizes* is **Drop trial**.

## 0.65.1 — 3 December 2026 {#v0.65.1}

[Release on GitHub]({{repo}}/releases/tag/v0.65.1) · apps for macOS, Windows, Linux and Android

**Full screen**

- At 100% the sheet is **always whole**, with *Continuous* (pages one under the other) and with *Single page*.
- **Dragging** moves the sheet; to enlarge it there are the **− 100% +** buttons, instead of the two-finger zoom. It moves
  sideways only when it is wider than the screen.
- While enlarged it always **scrolls**, and a tap does not turn the page.
- **‹ ›** buttons to go back and forward, like the pedal: they are dimmed when there is nothing more that way.

**Setlists**

- A **date** picked from the calendar (dd/mm/yyyy, today by default) and a free **note**.

**Library**

- During a sync the songs **appear as they arrive**, and a badge on the icon says how far it is (234/500).
- A song of the *Examples* has a bar that says **read-only**, with *Save to the library*.

## 0.65.0 — 3 December 2026 {#v0.65.0}

[Release on GitHub]({{repo}}/releases/tag/v0.65.0) · apps for macOS, Windows, Linux and Android

**Setlists, for playing live**

- The magenta **Setlists** folder holds the songs of a gig, in order: the list on the left, the sheet on the right. Reorder
  by **dragging** ([guide](/en/guide/#setlists-playing-live)).
- Every song has the **key of the gig**, with a badge that says how many semitones away it is. The song in the library does
  not change, and can be in several setlists.
- **Start** goes full screen, one page at a time, with the screen always on: the **next song** is always at the top, and
  after the last page you go straight to it.
- If a song's file is gone its row is red and struck through, and can be relinked.
- Setlists are synced with the library: every device needs 0.65 to see them.

**Library**

- A **⋮** menu on songs: *Add to a setlist*, *Rename*, *Move*, *Delete*. Before deleting, the app says which setlists use
  the song.
- **Delete folder**, with the list of what it holds.

## 0.64.0 — 3 December 2026 {#v0.64.0}

[Release on GitHub]({{repo}}/releases/tag/v0.64.0) · apps for macOS, Windows, Linux and Android

**Lyrics view and ChordPro**

- **Lyrics view**, in *Appearance*: the words with the chords above their syllable, without a staff, for any song and in the
  PDF too. A song with `{view: lyrics}` opens like this and has a green band in the library.
- **Import of ChordPro files** (`.cho`, `.crd`, `.chopro`, `.chordpro`, `.pro`) from the import button
  ([guide](/en/guide/#importing-songs)).

**Report a problem**

- A round button at the bottom right of every screen: write what happened and press *Send*. Nothing leaves by itself, and
  the technical data are shown before sending ([privacy](/en/privacy/#error-reports-optional)).

**Library**

- The **Examples** are part of the app: a purple folder, always up to date and read only, with *Save a copy in the library*.
  The `examples` folder of earlier versions stays where it is.
- Folders with many songs open **at once** (1460 songs in a tenth of a second), and coming back from a song the library is
  where you left it.
- If something takes time, "One moment…" appears.
- The app's version is written in the top bar.

**Sheet**

- The **annotations** on chords are highlighted in yellow, as with a highlighter pen.
- Fixed: a line without bar lines that started with text (`La [G]luna`) was lost.

## 0.63.0 — 2 December 2026 {#v0.63.0}

[Release on GitHub]({{repo}}/releases/tag/v0.63.0) · apps for macOS, Windows, Linux and Android

**Import from iReal Pro and chordsheet.com**

- From the library's import button, with no other program: from **iReal Pro** the exported HTML page or a link (songs
  and playlists), from **chordsheet.com** a `.txt` file or the public link of a song, with no login
  ([guide](/en/guide/#importing-songs)).
- Repeats, endings, signs, durations and references are rebuilt. Songs to check get the `#import_warn` tag.
- The command-line tools are still there, to import many songs or a whole chordsheet.com account.

**Reading and playing**

- **Pages**, in *Appearance*: *One page* shrinks everything so that the song is on a single page; *2 pages landscape*
  puts two pages side by side on landscape sheets. They apply to the PDF too and are never saved.
- **Single-page full screen**, chosen in the Settings: a tap on the upper half of the screen goes to the previous page,
  on the lower half to the next.
- Arrows, keys and pedals reach pages further away too.

**Sheet**

- Sections without bars and `$short` references in a row stand **side by side**; `{br}` between two of them starts a
  new line.
- References are recognised by **[R]** before the name, instead of "reprise" beside it.
- Section titles wider than the page wrap.

**Sync**

- The icon is coloured: orange and turning while it works, green when done, red if there is a problem. The tooltip and
  the Settings say how many songs out of the total.
- Closing the app stops the sync, which goes on at the next start; before, the program stayed active with no window.

## 0.61.0 — 1 December 2026 {#v0.61.0}

[Release on GitHub]({{repo}}/releases/tag/v0.61.0) · apps for macOS, Windows, Linux and Android

**Zoom in full screen**

- On phones and tablets the full-screen sheet zooms in with two fingers (up to 4 times) and moves sideways with
  one; up and down still scrolls the pages ([guide](/en/guide/#reading-a-song)).

**Website**

- New design and new home page, with an example drawn by the app; updated screenshots, in Italian and English;
  reorganised guide.

## 0.60.0 — 1 December 2026 {#v0.60.0}

[Release on GitHub]({{repo}}/releases/tag/v0.60.0) · apps for macOS, Windows, Linux and Android

**MIDI commands when a song opens**

- A `{start_of_midi}` … `{end_of_midi}` block in the song holds the messages to send to keyboards, sound modules
  and multi-effects when you open it: `program`, `bank`, `cc`, `channel`, `sysex`, `raw`, `wait`. It is not
  printed on the sheet ([format](/en/format/#midi-commands)).
- The device is chosen under *Settings › MIDI*; the **MIDI** button above the sheet sends the messages again.
- Several instruments on different ports: give each port a **name** in the settings and write `port Name` in the
  song; on each computer or tablet the same name can point to a different port.
- Works with no extra software on Mac, Windows, Linux and iPad (Windows, Linux and iPad still to be tested);
  not on Android yet.

**Note editor (experimental)**

- **Chord** (key `K`): the notes you type stack on one stem, starting from the chosen note; *Group* now starts
  from the chosen note too.
- **MIDI keyboard**: choose the keyboard in the window and play, the notes go in with the chosen duration and
  spelt in the key (in F `Bb`, in G `F#`).
- **Mappings**: pads, buttons and knobs can choose durations, switch *Chord* or *Group* on, move the cursor,
  undo… They are made under *Settings › MIDI* with **MIDI learn** and a **MIDI monitor**; in the notes window
  the buttons they press have an orange border.
- Palette ordered Insert, Pitch, Edit, Duration; *Ungroup* is an X always in its place.

## 0.59.0 — 30 November 2026 {#v0.59.0}

[GitHub release]({{repo}}/releases/tag/v0.59.0) · apps for macOS, Windows, Linux and Android

**Sizes to taste**

- The sizes of the **staff** (and notes, tablature included), **chords**, **lyrics**, **annotations** and the **row
  spacing** are set with − and +, from 60% to 180%; rows grow with what they hold, so they never touch.
- For **every song** in the Settings; for **one song** with the new header directives (`{staff_size: 120%}`,
  `{chord_size: …}`, `{lyric_size: …}`, `{note_size: …}`), which win over the settings.
- In the **Appearance** panel the sizes are tried on the open song; **Save in the song** writes them into its
  header, so the song always opens like that, on other devices too.
- The same options on the command line: `--staff-size`, `--chord-size`, `--lyric-size`, `--note-size`.

## 0.58.0 — 30 November 2026 {#v0.58.0}

[GitHub release]({{repo}}/releases/tag/v0.58.0) · apps for macOS, Windows, Linux and Android

**Where you are writing, in the preview**

- The block the caret is in is **framed** in the preview, with a see-through box coloured by kind: purple a notes
  block, teal a MusicXML, blue the chords of the section, orange the bars of a `{ref}`. If it is further down the
  song, the preview scrolls to show it.

**Chord and note editors (experimental)**

- **New palette**: buttons in groups (Insert, Duration, Pitch, Edit; Chord, Quality, Marks, Bars) with icons and
  real music symbols (note values, rests, accidentals, fermata…).
- **Irregular groups** in the note editor: the *Group* button (key `T`) works like caps lock: switch it on, insert
  the notes, switch it off and they become a triplet, quintuplet, sextuplet…
- The sheet comes in **pages of 8 bars** (‹ › or Page Up/Down), always the same height: the palette never moves.
- The **X** in the fields clears chord, annotation, lyrics or syllable; *Cancel* asks first if you changed
  something.
- In the guide, the new section *Editing on the sheet* with screenshots.

## 0.57.1 — 30 November 2026 {#v0.57.1}

[GitHub release]({{repo}}/releases/tag/v0.57.1) · apps for macOS, Windows, Linux and Android

- Chord and note editors: **Undo** and **Redo** at the top right (also ⌘Z and ⌘⇧Z / Ctrl+Y); no more text above the
  sheet, which uses the room gained and fits the height of the window, so everything shows without scrolling. They
  are still experimental.
- Library: on folder cards the ⋮ menu sits in the corner, so the number of songs no longer touches the bottom edge
  on phones.

## 0.57.0 — 30 November 2026 {#v0.57.0}

[GitHub release]({{repo}}/releases/tag/v0.57.0) · apps for macOS, Windows, Linux and Android

**Chord editor (experimental)**

- With the caret inside a section (outside notes blocks) the **Chords** button appears (or ⌘⇧A / Ctrl+Shift+A):
  it opens the section **on the sheet**, in large, labelled *experimental*.
- Click a chord or a bar and use the keyboard or the buttons: `A`–`G` new chord (then the rest of the name, e.g.
  `m7` or `/E`, and Enter), `1`–`9` duration in beats (`0` automatic), common qualities that keep root and bass,
  ♯/♭, stop `/` and `%`, marks (optional, push, tie, slashes, fermata, diamond), bars added, duplicated and
  removed, `|:` `:|` `||`, and fields for name, annotation and lyrics.
- **Only the rows of bars you change are rewritten**: comments, directives, notes blocks and untouched rows stay
  exactly as they were. Deleting a chord keeps its lyrics in the bar. *Apply* is undone in one step.
- Bars of notes, MusicXML and special rows are grey and edited as text; a row without bar lines, if you change it,
  is written again with bar lines.
- It is a new feature: if something looks wrong, check the text of the section after applying and let us know.

## 0.56.0 — 29 November 2026 {#v0.56.0}

[GitHub release]({{repo}}/releases/tag/v0.56.0) · apps for macOS, Windows, Linux and Android

**Note editor (experimental)**

- With the caret inside a notes block (`{start_of_notes}`) the **Notes** button appears (or ⌘⇧N / Ctrl+Shift+N):
  it opens the block **on the staff**, in large, labelled *experimental*.
- Click a note and change it with the buttons or the keyboard, as in notation software: `A`–`G` note (with the key
  signature's accidental), `1 2 4 8 6 3` duration, `.` dot, `L` tie, `R` rest, `+ - 0` accidentals, `↑ ↓` one step
  (⇧ an octave), `⌫` delete, Enter adds a bar; chord and syllable in the two fields at the bottom.
- Bars that are short or too long turn orange; notes never move to the next bar by themselves.
- *Apply* writes the block back into the text, as one undo step. Blocks with comments or directives inside them are
  still edited as text: the app tells you so.
- It is a new feature: if something looks wrong, check the text of the block after applying and let us know.

## 0.55.1 — 29 November 2026 {#v0.55.1}

[GitHub release]({{repo}}/releases/tag/v0.55.1) · apps for macOS, Windows, Linux and Android

Only changes to how the apps are built and distributed: nothing new in the app.

## 0.55.0 — 29 November 2026 {#v0.55.0}

[GitHub release]({{repo}}/releases/tag/v0.55.0) · apps for macOS, Windows, Linux and Android

Gathers versions 0.54 and 0.55: a revised interface and the guided editor.

**Guided editor**

- The **+ Insert** button above the text (or ⌘I / Ctrl+I) opens the list of blocks, grouped as *Structure*
  (section, reference, header), *Bars* (chord, repeat, notes, text) and *Directions* (key and time, signs,
  layout, guitar). Those that cannot go where the caret is are greyed, with the reason.
- Each block opens a dialog with its options and shows the **source that will be written**: you learn the syntax
  while using it. *Insert* puts it in the right place (a new section after the one you are in, the header updated
  in place) and one undo takes it back.
- Where it makes sense there is **example content** (chords, notes, lyrics in the song's key and time
  signature), between two comment lines reminding you to replace it with the real content.

**Interface**

- New **icons** throughout the app, in one style, and a tooltip on every icon-only button.
- Editor: *Save as* and *Delete* in the **⋮** menu; PDF, sharing and .zip in the **Export and share** menu;
  above the sheet, transposition and the **Appearance** button with the other options.
- Library: sorting in a single button (field and direction), a shorter search hint, more readable cards.
- Settings: buttons named after their action (*Choose…*, *Connect…*, *Disconnect*…), only those possible.

**Fixes**

- A section closed on the same line as its chords (`[C] {end_of_verse}`) no longer stops the song from being read.

## 0.53.0 — 27 November 2026 {#v0.53.0}

[Release on GitHub]({{repo}}/releases/tag/v0.53.0) · apps for macOS, Windows, Linux and Android

Gathers versions 0.47 to 0.53, getting ready for 1.0 and the stores.

**.chs format, final for 1.0**

- `{comment}` and `{c}` are **printed**, as in ChordPro (like `{text}`); notes you don't want printed are
  written with `#`.
- `{bar_width}`, `{notation}` and `{bars_per_line}` written **between sections** hold from there on; inside a
  section, for that section only. Song directives (title, key…) after the first section give a warning.
- `:n` durations count notes of the time signature's **denominator**: quarters in 4/4, eighths in 6/8, halves in 2/2.
- An ending closes only with a sign (`:|`, the next ending, `{volta_end}`, the end of the section), never
  because a line of the file ends.
- Special characters are written as text with a **backslash**: `\|`, `\[spoken\]`, `{c: Chorus \{x2\}}`, `\#1`.
- Keywords in English, as in ChordPro (`{volta_end: hook}`; `chiusa` gives a warning).
- **Equivalent chord spellings** all look the same: `CMaj7` like `Cmaj7`, `F#-` like `F#m`, `Dø` like `Dm7b5`.
- The `.chs` extension is final.

**Sheet**

- **Do Re Mi**: chords and keys with Italian note names (a switch above the sheet and a default setting); the
  song is still written with letters.
- The handwritten theme is now called **Fake Book**.

**App**

- **Share**: on iPad, iPhone and Android the PDF or the source go to Mail, Files, AirDrop, WhatsApp…
- **.zip archives**: a song with its MusicXML files (*Song with MusicXML (.zip)*) and the **whole library**
  (*Settings › Export the library*), as a backup or to change device; *Import* also takes `.zip` files.
- On **iPad, iPhone and Android** the library lives inside the app (on iPad and iPhone visible in the **Files**
  app), syncs with Google Drive, and files come in and go out with Import and Share.
- Importing from chordsheet.com is no longer in the app: it is a separate tool, on GitHub.
- The **macOS** app is now signed and notarized by Apple: it opens without warnings.

**Website**

- Privacy policy completed, with the contact **privacy@modernsheet.app**.
- The website is for people who use the app; developer details are on GitHub.

## 0.46.1 — 25 November 2026 {#v0.46.1}

[Release on GitHub]({{repo}}/releases/tag/v0.46.1) · apps for macOS, Windows, Linux and Android

- Reference options are written with **`$`**: `{ref: Chorus $volta 2}`, `{ref: Verse $once}`,
  `{ref: Chorus x2 $short}`. Without `$` they are words of the section's name, so "First time 2" can be
  referenced by name; a reference written the old way gives a warning with the right line.
- A reference whose text is a section's name finds it even if the name holds `x2`, `=` or `|`.
- `:|` glued to a word (`I say:|`) is lyrics plus a bar line, no longer the end of a repeat.
- A line of text only, with no chords and no bar lines, now gives a warning instead of disappearing.

## 0.46.0 — 25 November 2026 {#v0.46.0}

[Release on GitHub]({{repo}}/releases/tag/v0.46.0) · apps for macOS, Windows, Linux and Android

- **References without repeats**: `{ref: Verse once}` plays the section once, dropping `|: :|` and the
  endings (the last one stays, or the one chosen with `volta N`).
- **Short references**: `{ref: Chorus x2 short}` prints just the section's box, without printing again the
  bars written further up; if the key has changed, the box says so.
- The words after the section's name (`x2`, `volta 2`, `once`, `short`) go in any order and combine with
  `= name` and `| note`. See [The .chs format](/en/format/#references).

## 0.45.1 — 25 November 2026 {#v0.45.1}

[Release on GitHub]({{repo}}/releases/tag/v0.45.1) · apps for macOS, Windows, Linux and Android

- Fixed: a reference to a section with its own `{key}` at the start (for example a chorus with `{key: A}`
  right after `{start_of_chorus}`) was transposed by the wrong interval: referenced in B it came out in D♭.
  It is now transposed from the key of its bars.
- Download: if the build for one platform fails, the others are published anyway and the
  [Download](/en/download/) page offers the previous version for that platform, saying so.

## 0.45.0 — 25 November 2026 {#v0.45.0}

[Release on GitHub]({{repo}}/releases/tag/v0.45.0) · apps for macOS, Windows, Linux and Android

- **References under another name**: `{ref: Verse 1 = Last verse}` shows the referenced section with the
  chosen name, in the original's colour.
- **References straight to an ending**: `{ref: Chorus volta 2}` plays the chorus once, going straight to the
  2nd ending (no repeat, no 1st ending). They combine: `{ref: Chorus volta 2 = Last chorus}`.
- Website: the [.chs format](/en/format/) page is now complete (section colours, tablature, layout,
  diagnostics) and every example has its drawn sheet next to it.

## 0.44.1 — 25 November 2026 {#v0.44.1}

[Release on GitHub]({{repo}}/releases/tag/v0.44.1) · apps for macOS, Windows, Linux and Android

- Fixed: in a song without key or time in its header, a `{key}` or `{time}` written after the first bars
  became the key (or time) of the whole song and the change was not shown. It is now always a **change**,
  with a double bar line, new key signature and new time; library cards read key and time from the header only.
- Website: next to the examples of the [.chs format](/en/format/) is the **sheet drawn** by Modern Sheet;
  code blocks have an icon to **copy** the text.

## 0.44.0 — 24 November 2026 {#v0.44.0}

[Release on GitHub]({{repo}}/releases/tag/v0.44.0) · apps for macOS, Windows, Linux and Android

Gathers versions 0.43 and 0.44.

**Editor**

- What you changed since the last save has a **green background** (brighter on the text you wrote), which
  goes away when you save.
- Step-by-step **Undo** and **Redo**, a word at a time: ↶ ↷ buttons at the top and
  ⌘Z / Ctrl+Z, ⌘⇧Z / Ctrl+Y.

**MusicXML**

- The tabs of the MusicXML files a song cites are now **read only**: the file is shown indented and
  coloured. The **Convert to notes in the song** button writes its bars into the `.chs` as notes
  (`{start_of_notes}`), in place of the reference, which stays as a comment; the file is not touched.
  Notes written in the song are much easier to edit.
- Accordingly removed: editing MusicXML, *Indent*, *Collapse/Expand* and *Create the MusicXML file*.
  Songs that cite a MusicXML file keep working as before.

**Website**

- This changelog page.

## 0.42.0 — 24 November 2026 {#v0.42.0}

[Release on GitHub]({{repo}}/releases/tag/v0.42.0) · apps for macOS, Windows, Linux and Android

Gathers versions 0.37 to 0.42.

**Notes written in the song**

- Bars with notes (intros, riffs, heads) can be written **right in the `.chs`**, in a
  `{start_of_notes}` … `{end_of_notes}` block, as an alternative to MusicXML: note names like chords
  (`G`, `Bb`, `F#`), durations as figures (`8`, `4.`), relative octave with `'` and `,` or absolute with `@N`,
  rests, ties, tuplets, stacked notes, chord symbols over the note, lyrics on a `w:` line.
  See [The .chs format](/en/format/).
- Automatic beams, accidentals recomputed against the key signature, transposition as for MusicXML.

**Guitar tablature**

- Notated bars can be shown as **staff**, **staff + tablature** or **tablature only** with the rhythm under
  the numbers: `{notation: staff | both | tab}` for the song or a section, and a switch over the sheet in the app.
- String and fret worked out for the whole passage, to stay in a comfortable hand position; capo.
- Manual corrections: `{tab_position: N}` (hand around fret N), `~N` after a note to choose its string,
  `{tuning}` (drop D, DADGAD, open G, half step down, 4- and 5-string bass, ukulele, or the strings' notes),
  string and fret read from MusicXML.

**Layout**

- `{bar_width: uniform | fit}` also **for a single section**, over the song's and the app's setting.
- *Fit* wraps only when the bars really do not fit, and rows closed for lack of room reach the margin.
- Adjustable **space between rows**, in the settings and per song with `{row_spacing}` (compact, normal,
  wide, extra or a percentage).

**App and website**

- In the MusicXML editor: indenting the file and collapsible lines.
- **Android app** (experimental APK) built and signed automatically along with the desktop apps.
- Download page with the version and date of each app, read from GitHub.

## 0.36.1 — 23 November 2026 {#v0.36.1}

[Release on GitHub]({{repo}}/releases/tag/v0.36.1) · apps for macOS, Windows and Linux

- Fixed the build of the Linux app, which had failed in 0.36.0.

## 0.36.0 — 23 November 2026 {#v0.36.0}

- **Desktop apps** for macOS, Windows and Linux built automatically on GitHub and downloadable from the
  Download page. This version produced no apps (the Linux build stopped): replaced by 0.36.1.

## 0.35.0 — 23 November 2026 {#v0.35.0}

First release: code on GitHub under the GPL-3.0 license, the modernsheet.app website in Italian and English,
automated tests. It includes all the work done until then:

- **Versioned `.chs` format**: sections, chords with durations, explicit or automatic bars, repeats and
  endings, time and key changes, segno, coda, D.C., D.S., Fine, text lines, rhythm marks (pushes, ties,
  slashes, fermata), optional chords and chord annotations.
- **Real Book style lead sheets**, identical in PDF and on screen: a grid of aligned bars, optional jazz
  symbols, section colours, transposition.
- **Notated parts from MusicXML**, with tuplets, repeats and lyrics.
- **App** for computers and tablets: song library as cards with search and sorting, editor with
  highlighting, suggestions and live preview, full-screen view mode, PDF export, Italian and English interface.
- **Library sync** with a folder or Google Drive, losing nothing on conflicts.
- **Import** from chordsheet.com, from text or straight from your own account.
