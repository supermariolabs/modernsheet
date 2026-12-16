---
title: The .chs format
slug: format
nav: 4
other: formato
description: Complete reference of Modern Sheet's .chs format: header, sections and colours, chords and durations, bars, repeats, endings, signs, lyrics, notes written in the song, guitar tablature, MusicXML.
---

# The .chs format

A song is a UTF-8 text file with the `.chs` extension. It holds **directives** in braces (`{title: …}`), **chords** in square brackets (`[Am7]`), **bar lines** (`|`) and the **lyrics**. Next to the examples is the sheet Modern Sheet draws for that code.

[TOC]

## General rules

- Lines starting with `#` are **comments** (even when meant as lyrics: "#1 in the charts" is written `\#1 in the charts`, or after the chord); blank lines do not count.
- The characters that have a meaning (`|` `[` `]` `{` `}` `"`, and `#` at the start of a line) are written as text with a backslash in front: `| [C]her \| him |`, `[G]\[spoken\]`, `{c: Chorus \{x2\}}`, `[A "\"loud\""]`, `\\` for the backslash itself.
- Lyrics live in bars, after a chord or a bar line: a line of text only, with no chords and no bar lines, has no bar to belong to and gives a warning. For a line of text in the sheet there is `{text: …}`.
- Directive names and values are in **English**, as in ChordPro (`{title}`, `{key}`, `{bar_width: fit}`), plus the musical terms used everywhere (`volta`, `fermata`, `segno`, `coda`, `fine`). Section **kinds** and **names** are free, in any language.
- A directive is `{name}` or `{name: value}`: on a line of its own or **inside** a line of music. Directive names ignore case, chord names do not.
- Music goes **inside a section** (`{start_of_…}` … `{end_of_…}`); outside one, the app opens an untitled section and says so.
- A file never "breaks": what cannot be understood becomes a **warning** with its line number, shown under the editor, and the rest is drawn anyway (see [Diagnostics](#diagnostics)).

## An example

```{ .chs .render }
{format: v2}
{title: My song}
{artist: Me}
{key: G}
{time: 4/4}
{tempo: 96}

{start_of_verse: Verse}
| [G]First line | [Em7]of the lyrics | [C]and the [D7]chords | [G] |
{end_of_verse}

{start_of_chorus: Chorus}
|: [C] | [D] | [Bm7] | [Em7] :|
{end_of_chorus}

{ref: Verse}
```

## Header

The directives at the top of the file, before the first section, describe the song and apply to all of it. Those that drive the layout (`bar_width`, `notation`, `bars_per_line`) can also be written further down: **between two sections** they hold from there on, **inside a section** for that section only. The others (title, tempo, colours, tuning…) belong in the header: written further down they give a warning.

| Directive | Example | Notes |
|---|---|---|
| `format` | `{format: v2}` | Format version, as the first directive (now v2). Without it: v1. |
| `title`, `subtitle` | `{title: Amazing Grace}` | Title (top left) and subtitle. |
| `artist`, `composer` | `{artist: Traditional}` | Shown under the title. |
| `key` | `{key: F#m}` | Key: `C D E F G A B`, with `#` or `b`, and `m` for minor (`Bb`, `Ebm`). Before the music it is the song's key (without one the song is read in C and has a warning; imports write the key found from the chords); after the first bars it is a **key change**. |
| `time` | `{time: 3/4}` | Time signature. Before the music it is the song's (none: 4/4); after the first bars it is a **time change**. |
| `tempo` | `{tempo: 96}` | BPM, shown as ♩ = 96. |
| `capo` | `{capo: 2}` | Capo: shown in the header; in the [tablature](#guitar-tablature) frets count from the capo. |
| `tags` | `{tags: jazz, ballad}` | Labels for the library (search with `#jazz`); several lines add up. Not printed. |
| `theme`, `font`, `chord_symbols`, `note_names`, `page_fit` | `{theme: clean}` | How the song is shown: style (`realbook`, `clean`, `grid`), the style's font (`hand` or `brush` for the Fake Book, `sans`, `engraved` or `legible` for the Clean), chord symbols (`text`, `jazz`), note names (`letters`, `italian`); `page_fit` (`one`, `two`) from versions up to 0.68.0 is still read. In the app *Appearance › Save in the song* writes them. |
| `bar_width` | `{bar_width: fit}` | `uniform` (equal bars, the app's *Grid*) or `fit`. See [Layout](#layout). |
| `bars_per_line` | `{bars_per_line: 6}` | Bars per row. See [Layout](#layout). |
| `row_spacing` | `{row_spacing: wide}` | Space between rows: `compact`, `normal`, `wide`, `extra` or a percentage between 50% and 300% (`120%`). |
| `view` | `{view: lyrics}` | How the song opens: `lyrics`, words with the chords above (lines of words alone are allowed), `chords`, only the grid of chords (no notes, no words), or `lead`, the lead sheet. In the lyrics view the default style is Clean in the Legible font, unless the song sets its own `{theme}` or `{font}` |
| `chords` | `{chords: hide}` | Lyrics view without chords, with the words and the annotations: for singers |
| `columns` | `{columns: 2}` | Two columns: in the lyrics view the words run down the left column, then the right one; on the lead sheet two pages side by side on the sheet |
| `orientation` | `{orientation: landscape}` | The page sideways (`landscape`) or upright (`portrait`, the default), in both views |
| `pdf_notes` | `{pdf_notes: hide}` | The notes written over an external PDF (highlighter, text, handwriting, whiteout) shown (`show`, the default) or hidden (`hide`); in the app *Appearance › Page › Notes on the PDF* |
| `key_check` | `{key_check: off}` | No key check in the editor: in the header for the whole song, before a row for the disagreement starting there (the ✕ of the disagreement writes it) |
| `link` | `{link: https://youtu.be/… \| Live version $pdf}` | A reference link for the song (a video, a recording): in the app a button over the sheet opens it in the browser; with a name after `\|` it shows that instead of the address; with `$pdf` it is in the PDF too, under the title, clickable. More than one is fine |
| `staff_size` `chord_size` `lyric_size` `note_size` | `{chord_size: 120%}` | This song's sizes, as a percentage (50%–200%): staff and notes, chord symbols, lyrics, annotations and `{text}` lines. They win over the app's settings; in the app *Appearance › Save in the song* writes them. |
| `label_colors`, `section_colors` | `{label_colors: by_type}` | Colours of the section boxes. See [Section colours](#section-colours). |
| `notation`, `tuning`, `tab_position` | `{notation: both}` | Staff and/or tablature for bars with notes. See [Tablature](#guitar-tablature). |
| `created`, `modified` | | Creation and last-save dates: written by the app, no need to touch them. |
| `ext` | `{ext: Idea.draft.txt}` | The **external file** (`.txt` or `.pdf`) the song is written in for now, next to the song: it is shown before the sections, in the preview, in full screen and in the PDF, under the header; the `.chs` sections, if any, start on the page after, with the «Draft» ribbon. In the library a small box tells the file's kind (PDF, ChordPro, ChordSheet, TXT). *Import* (with the *External file* box) and *Insert › External file* write it; `{draft: …}`, its former name, still works (also with the `$tmp=` it had). See [External file](#external-file). |
| `comment` (or `c`) | `{c: Guitar only}` | A **printed** line of text, like `{text}` (and as in ChordPro). For a note that is not printed: a line starting with `#`. |

## External file

Sometimes a song is needed before there is time to write it in the `.chs`: for instance lyrics with the chords above written in a hurry, a ChordPro file, the source of a chordsheet.com song or a PDF. `{ext: file.txt}` in the header (*ext* for *external*) shows it as it is, in a fixed-width font (the columns stay aligned), under the song's header (title, key, time… those written in the `.chs`). In the library a red label tells the file's kind (on the card it is the first next to the tags, in the list it comes before the title): **PDF**, **ChordPro**, **ChordSheet** or **TXT**.

When you start writing the song again in the `.chs`, the sections come after the file, from the next page, with the **Draft** ribbon at the top right: they are the part you are rewriting. Once the song is written, remove the `{ext}` line. Songs with a `{draft: …}` line, the name used up to version 0.106, work the same way.

- **Import** in the library, with the **External file** box ticked, makes a new song that is only the file: the title comes from the file and the song opens in the editor, to add the rest of the header.
- **Insert › External file** in the editor adds the file to the open song (or changes it).

Either way the file is copied next to the song as `name.draft.txt` (or `name.draft.pdf`), so it syncs and goes into the `.zip` with the song.

When you transpose the song the chords of the text move too: those on lines of chords only (also after a label like `Intro:`), each over its syllable and in the notation it is written in (`DO7+` becomes `RE7+`); the words stay as they are.

If the file is the **text of a chordsheet.com song** (the one in its *Chords* field, the same that *Import* takes), Modern Sheet recognises it and draws it as a grid of chords in the **Grid** style, close to how chordsheet.com shows it; it is transposed with the song. Your own song can use this style too, with `{theme: grid}`. In **Appearance** the sizes of chords and annotations, the row spacing, the bars, the chord symbols and the font apply to the grid too; the options that do nothing on a grid (staff, lyrics, notation); sections are coloured as in the other styles, one colour or by type are greyed out.

A **PDF** can be the external file too (`{ext: file.pdf}`, for instance a photo of a chart saved as PDF): each of its pages takes a whole page, and the `.chs` sections come after; a PDF stays as it is, also when you transpose. The pages are drawn by the system's own PDF reader, on every platform; on Linux it takes Poppler, which GNOME and KDE desktops already have (without it, a page says so).

Over a PDF's pages you can **highlight** as with a highlighter on paper: in the app tap **Notes** over the sheet, pick an ink and a tip and drag over the text with the mouse or a finger. Each stroke becomes a line of the song, `{highlight: page color tip x,y x,y …}` (tip and points in thousandths of the page's width, from its top left corner; colors `yellow` `green` `blue` `cyan` `orange` `pink` `purple` or `#rrggbb`); going over the same words again adds ink, as on paper; to remove it use *Undo* (and *Redo* to put it back) or delete the line. In the **By hand** sub-palette you can **write by hand** on the page, with a stylus, a finger or the mouse: pick the ink (blue, black, red or pencil grey) and the line (1 to 3, with − and +); each line is an `{ink: page color size x,y x,y …}` line. While you use a tool (highlighter, pen, handwriting, eraser) the page does not scroll, so the stylus or your finger does not move it: to scroll, tap the **hand** (*Scroll*), which is also the tool chosen whenever you open *Notes*. With the **eraser** (size 1 to 3) you go over highlighter strokes, handwritten lines and pen notes to erase them; from its menu you can pick the **whiteout** instead, a white marker that also covers the sheet under it (a chord to rewrite with the pen, say): each of its strokes is a `{whiteout: page size x,y x,y …}` line, and what you write afterwards stays on top. In the **Text** sub-palette there is the **pen**: pick its ink (blue, black, red or pencil grey) and size in points (with − and +), tap a point of the page and write the note right there, in handwriting (tap beside it to finish, and the tool becomes *Move*; tap a note to correct it, empty it to remove it; while you write, ink and size change that note; a frame shows the note under the pointer); with **Move** you drag a note where you want it, and double-click it to correct it: `{pen: page color size x,y "text"}` (`\n` for a new line). See the lesson `028_evidenziatore.chs`.

## Sections

```
{start_of_verse: Verse 1}
| [C] | [F] |
{end_of_verse}
```

- The kind after `start_of_` is **free** (`verse`, `chorus`, `bridge`, `intro`, `solo`, `outro`, `coda`…, Italian names too: `strofa`, `ritornello`, `inciso`…); it matters for the [colours by kind](#section-colours).
- The label after the colon is what the box shows; without a label, the kind (`Verse`).
- Every section starts on a new row; sections do not nest (opening one before closing the previous one gives a warning).

### References

| Write | Meaning |
|---|---|
| `{ref: Verse}` | repeats here a section **written further up** |
| `{ref: Chorus x2}` | repeats it twice (in the box: `x2`) |
| `{ref: chorus \| all together}` | with a note next to the box ("all together"); the name of a reference starts with **[R]** |
| `{ref: Verse 1 = Last verse}` | shown under **another name** (combines: `{ref: Chorus x2 = Ending \| everybody}`) |
| `{ref: Chorus $volta 2}` | **one pass straight to the 2nd ending**: the common bars and the 2nd ending, no repeat, no 1st ending |
| `{ref: Verse $once}` | **without repeats**: each repeated part played once; where there are endings, the last one (or the one chosen with `$volta N`) |
| `{ref: Chorus x2 $short}` | **just the box**, without printing the bars again (if the key has changed, the box says so) |

The words after the label (`x2`, `$volta 2`, `$once`, `$short`) go in any order and combine with `= name` and `| note`; the `$` tells them apart from the words of a section's name: `{ref: First time 2}` references the section "First time 2". If the whole text is a section's name, it is that section, even if the name holds `x2`, `=` or `|`. The section is looked up by label first (ignoring case), then by kind. The reference keeps the section's repeats, endings, time changes and colour (also under another name); navigation signs and `{text}` lines stay with the original only. If the key has changed in the meantime, the reference is **transposed automatically** into the new key.

```{ .chs .render }
{key: G}
{start_of_chorus: Chorus}
| [G] | [Em] | [C] | [D] |
{end_of_chorus}

{key: A}
{ref: Chorus = Last chorus | a tone up}
```

```{ .chs .render }
{start_of_chorus: Chorus}
|: [C] | [Am] |
{volta: 1} [F] | [G] :|
{volta: 2} [F] | [G7] [C] ||
{end_of_chorus}

{ref: Chorus $volta 2 = Last chorus}
```

## Section colours

Each section name sits in a **coloured box**, to see the form of the song at a glance on the music stand. If a section goes on to the next page (or to the second column of the lyrics view), its box is repeated there as **← Chorus**, so you know where you are. The colour is chosen like this:

| Directive | Effect |
|---|---|
| `{label_colors: theme}` | Modern Sheet's blue for every box (default) |
| `{label_colors: #8B1E3F}` | one colour of your choice for every box |
| `{label_colors: by_type}` | one colour per kind of section (table below) |
| `{section_colors: intro=#7A5BC7, chorus=#C8463F}` | colours of your choice for single sections; the others follow `label_colors` |

With `by_type`:

| Kinds of section | Colour |
|---|---|
| `verse`, `strofa` | blue |
| `chorus`, `ritornello`, `refrain` | red |
| `bridge`, `inciso`, `prechorus` | teal |
| `instrumental`, `solo`, `assolo`, `interlude`, `interludio` | amber |
| `intro`, `outro`, `coda`, `ending`, `finale` and the others | slate |

In `section_colors` a key can be a section's **label** (`Chorus`), its **kind** (`chorus`) or one of the table's groups (`verse`, `chorus`, `bridge`, `instrumental`, `frame`); the first that matches wins, in that order. Colours are written as `#RRGGBB`; a wrong one is ignored. The box text is white, or near black on light colours, to stay readable. If the song has no `label_colors`, the app's *Colours by section* switch is the same as `by_type`.

```{ .chs .render }
{label_colors: by_type}
{section_colors: Sax solo=#ff9900}

{start_of_verse: Verse}
| [C] | [Am] | [F] | [G7] |
{end_of_verse}

{start_of_chorus: Chorus}
| [F] | [G] | [C] | [C] |
{end_of_chorus}

{start_of_solo: Sax solo}
| [Dm7] | [G7] | [C] | [C] |
{end_of_solo}
```

## Chords and durations

- `[Am7]` a chord: root (`A`–`G` with `#` or `b`), free quality (`m`, `maj7`, `m7b5`, `7#9`, `sus4`, `dim7`, `6/9`…) and an optional bass after `/` (`[C/E]`). On the sheet `b` and `#` become ♭ and ♯, and equivalent spellings all look the same: `Maj7`, `M7`, `Δ` as `maj7`; `-`, `min` as `m`; `ø` as `m7b5`; `°` as `dim`; `+` as `aug` (or all as the jazz symbols Δ – ø ° +, with the *Jazz symbols* option).
- `[C:2]` lasts 2 notes of the time signature's **denominator**: 2 quarters in 4/4 and 3/4, 2 eighths in 6/8 and 7/8, 2 halves in 2/2 (`[C:3] [G:3]` splits a 6/8 bar in half). The shortest is half a unit (`[G:1.5]`, `[D:0.5]`).
- In a bar, chords without a duration share the remaining time equally, rounded to half a unit; the last one takes the rest. In 4/4: `| [C] [G] |` = 2 + 2; `| [C] [G] [D] |` = 1.5 + 1.5 + 1; `| [C:3] [G] [D] |` = 3 + 0.5 + 0.5.
- In place of a chord you can write three **symbols**, which take their duration as a chord does: `[/]` prints a **slash**, `[%]` a **repeat sign**, `[_]` **nothing** (an empty beat, which the visual editor lets you pick and replace with a chord). With all three the previous chord goes on: `| [C] [/] [/] [G] |` is *C / / G*, with the G on beat 4; `[C:1] [_:1]` prints as `[C:2]`. An empty bar, or one with a single `[%]`, shows the big repeat sign. **`[N.C.]`** is the stop: no chord, silence until the next one (also with a duration: `[N.C.:2]`).
- A bar **without chords** (`| |` or lyrics only) carries the previous chord on and shows as **%**.
- The **lyrics** after a chord are sung on that chord; lyrics before the first chord of a bar go with that first chord.

### Bars

- **With bar lines**: `| [C] [G] | [Am] |`. Empty bars count (`| [G] | |` is two bars). If written durations exceed the bar there is a warning; if they are all written and do not fill it, the last chord is lengthened.
- **Without bar lines**: `[Gm7:2] [C7:2] [Am7:2] [D7:2] [F]` – each chord lasts its duration, or a whole bar without one; bars fill in order, and a chord crossing the bar line carries on into the next bar (**%**).

### Marks inside the chord

| Write | Meaning |
|---|---|
| `[(C)]` or `[C?]` | **optional** chord, in parentheses |
| `[<C]` / `[<<C]` | **push**, an eighth / a sixteenth early |
| `[C~]` | **tie** to the next chord (also onto the next row) |
| `[C] [/] [/] [/]` | **slashes**: a beat each, as a chord (in format v1 this was `[C,,,]`) |
| `[C fermata]` | **fermata** |
| `[C diamond]` or `[C <>]` | **diamond**: held chord, let ring |
| `[C7 $left=3,7 $right=9,b5]` | **piano voicing**: the degrees of each hand, [below](#piano-voicings) |
| `[A "1st"]` | **annotation** above the chord, highlighted in yellow; `[% "repeat"]` on a repeated bar, `["---"]` an annotation on its own (also in sung lyrics) |
| `==words==` | **highlighted words**, in yellow like the annotations: in the sung lyrics (also across syllables and bars of the same row) and in `{text}` lines |

They combine with each other and with the duration, in this order: push, name (optionally in parentheses), `:duration`, `~` and commas, then the words: `[<(G7):2~ fermata]`. They are notation only: they do not move the chord in time.

```{ .chs .render }
| [C,,,] | [<F~] [F] | [(G7)] [A "1st"] | [C diamond] [/] |
| [Dm7:3] [G7:1 fermata] | [C] | [% "repeat"] | [C] |
```

### Piano voicings

`[C7 $left=3,7 $right=9,b5]` says which **degrees of the chord** each hand plays, separated by commas: here the left
hand the third and the seventh, the right hand the ninth and the flat fifth. In the app's preview, with the mouse on
the chord (or tapping it, on iPad and phones), a small keyboard shows over it with the left hand's keys in **orange**
and the right hand's in **green**. On the sheet (and in the PDF) the keyboards are there with `{voicings: show}` (those
of the written voicings) or `{voicings: all}` (every chord, the first time it comes), also from *Appearance › Chords
and notes › Voicings*: they sit in a lane over the row; with `{voicings: hide}`, the default, they are not. A chord **without a voicing** shows its own notes from
the root, right hand only (C7: C E G B♭).

- A degree written plainly is **the chord's**: the 7 of C7 is B♭, that of Cmaj7 is B, the 3 of Cm is E♭, the 9 of
  C7b9 is D♭; a degree the chord does not say is the major scale's. `b` and `#` alter it: `b5`, `#11`, `b13`.
- Each hand **goes up** in the order written: the left starts in the octave below middle C, the right above the
  left's last note. So `$left=7,3` puts the seventh under the third.
- The keyboard has the whole octaves, C to B, that are needed; a dot marks middle C.
- A tap shows the keyboard, another tap on the same chord hides it. In full screen by page a tap turns the page, so
  there the keyboard shows with the mouse only.
- The voicing follows a transposition, as it holds degrees, not notes.

## Bar lines, repeats and endings

| Write | Meaning |
|---|---|
| `\|\|` | double bar line |
| `\|: … :\|` | repeat (twice, nothing written) |
| `:\| x3` | played 3 times (`x3` above the end) |
| `{volta: 1}` … `{volta: 2}` | endings (also `{volta: 1, 2}`) |
| `{volta_end}` / `{volta_end: hook}` | end of the ending, open or with a hook |

`:|` closes the repeat when it is apart from the lyrics (after a space, a chord or at the start of a line): in `| [C]I say:| …` the colon is part of the lyrics.

```{ .chs .render }
|: [Gm7] [C7] | [Am7] [D7] |
{volta: 1} [Gm7] [C7] | [F7] [D7] :|
{volta: 2} [Gm7] [C7] | [F7] ||
```

An ending closes by itself at the `:|` (with the hook), when the next ending opens, with `{volta_end}` or at the end of the section; line breaks in the file do not close it, so a long ending can take several lines. The 2nd ending starts a new row, right-aligned under the 1st, and the last ending gets the double bar line.

## Key and time changes

`{key: …}` and `{time: …}` go on a line of their own or right after a bar line, and apply from the next bar:

```{ .chs .render bar_width=fit }
| [G7]last time round || {key: Db} [Db]modulation | [Gb] |
| [Gm7] | {time: 2/4} [C7] | {time: 4/4} [F7] |
```

A key change brings a double bar line, the new key signature (with courtesy naturals) and, under the staff, the name of the new key; a time change, the new time signature. After the first bars they are always changes, even if the song has no key or time in its header.

## Layout

Line breaks in the file **do not** decide the rows of the sheet: bars per row do.

| Write | Effect |
|---|---|
| `{bars_per_line: 6}` inside a section | 6 bars per row in that section |
| `{bars_per_line: 6}` between two sections | 6 bars per row from there on (the same for `{bar_width}` and `{notation}`) |
| `{bars_per_line}` (no value) | back to the settings' value (4) |

If you ask for more bars than fit the page (16 on an upright sheet, say), Modern Sheet uses the highest number that fits, the same in every row, and tells you with a warning. Landscape or two columns fit more.
| `{br}` in a row of bars | the bar it is in starts a new row |
| `{br}` between two sections without bars (or `{ref: … $short}`) | the next box starts a new line, instead of standing beside the previous one |
| `{bar_width: uniform}` | **Grid**: all bars equally wide and aligned in columns, even across sections; a crowded bar takes two places instead of shrinking the chords |
| `{bar_width: fit}` | **Fit**: each bar as wide as it needs (in proportion to its beats); a row wraps only when the bars do not fit |
| `{row_spacing: wide}` | more space between rows (`compact`, `normal`, `wide`, `extra`, or `50%`–`300%`) |

`bar_width` and `bars_per_line` in the header apply to the song, between two sections from there on, inside a section to that section only; in the app, the settings and the bar above the sheet give the default.

## Navigation signs

| Directive | Where it goes | Shown as |
|---|---|---|
| `{segno}` | start of the next bar | 𝄋 |
| `{coda}` | start of the next bar | ⊕ |
| `{to_coda}` | end of the bar it is written in | To Coda ⊕ |
| `{fine}` | end of the bar | Fine, with a double bar line |
| `{dc: al Fine}` | end of the bar | D.C. al Fine |
| `{ds: al Coda}` | end of the bar | D.S. al Coda |

```{ .chs .render }
{segno}
| [Am7] | [D7] {to_coda} | [G] | [G7] |
| [C] | [D7] {ds: al Coda} ||
```

On a line of their own, `{to_coda}`, `{fine}`, `{dc}` and `{ds}` go at the end of the last bar written.

## Text lines

`{text: First time guitar only}` on a line of its own, inside a section, prints a line of text in the sheet at that point: before the music, between two rows (the next row starts on a new line) or at the end of the section.

```{ .chs .render }
{start_of_verse: Verse}
{text: First time guitar only}
| [Em] | [C] | [G] | [D] |
{text: Second time everybody}
| [Em] | [C] | [D] | [D] |
{end_of_verse}
```

## Notes written in the .chs

Parts with notes (intros, riffs, heads) are written **right in the song**, in a block inside a section:

```{ .chs .render bar_width=fit }
{start_of_intro: Intro}
{start_of_notes}
| [Gm7] G8 Bb D F [C7] A G E C | [Am7] C E G B [D7] F# E D16 C Bb A |
| [Gm7] G4. Bb8 [C7] E Db C Bb | [F7] A2- A4 R |
{end_of_notes}
{end_of_intro}
```

| Write | Meaning |
|---|---|
| `G` `Bb` `F#` `C##` `Ebb` | notes, as in chords (lower case too); **the accidental is always written**, even when it is in the key signature (in F, B flat is `Bb`); `Bn` = intended natural |
| `1` `2` `4` `8` `16` `32` `64` | the note value: whole, half, quarter, eighth, sixteenth, thirty-second, sixty-fourth; `.` or `..` for dots. **It stays until it changes**: `G8 Bb D F` are four eighths (at the start of the block: `4`) |
| octave | each note goes to the one nearest the previous note (within a fourth); `'` raises it an octave, `,` lowers it (`''` two). The block's first note goes near the staff's middle B |
| `C@5` | fixed octave: middle C = `C4`; the following notes are relative again from there. After `@N` the duration goes after a slash: `C@5/2` |
| `R4` `R8.` `R*` | rest; `R*` = whole-bar rest, in any time signature |
| `_4` `_2.` `_` | placeholder: keeps the time like a rest but is not shown on the sheet; it can have a chord or an annotation above and a syllable below |
| `F2- F4` | tie (also into the next bar and across a line break) |
| `3(F8 E D)` | triplet; in general `N:M( … )` = N notes in the time of M (`5:4(C16 D E F G)`) |
| `<C E G>2` | several notes on one stem, the duration after `>` |
| `A4~3` | for the tablature only: the note on the 3rd string (1 = the highest); in `< >` after each note |
| `[Gm7]` | the chord, right before the note it falls on (no duration). To change chord over a held note: `G2- [C7] G2` |

Order inside a note: name, accidental, octave, duration, dot, tie, string (`F#'8.-~2`). Notes are separated by spaces.

- The block's rows start with a bar line and accept everything ordinary bars do: `||`, `|: … :|`, `:| x3`, `{volta: 1}`, navigation signs; `{key}` and `{time}` on a line of their own change key and time. A bar with chords only is an ordinary bar.
- **Lyrics**: a `w:` line under the row of notes, one syllable per note (`w: Blues, blues on Mon- day`). A syllable ending with `-` continues into the next; rests and tied notes are skipped by themselves; `_` skips a note (the previous syllable is held); `|` jumps to the next bar.
- Beams are automatic (per beat; in 4/4 four eighths in the same half bar share one beam). Accidentals on the sheet are recomputed against the key signature: `Bb` in F draws no flat.
- Useful warnings when copying from a score: a bar longer or shorter than the time signature, a note without an accidental that the key signature would alter (in F: `B` instead of `Bb`), a tie between different notes, an unclosed tuplet, extra syllables.

In the app a `{musicxml: …}` reference can be turned into notes written like this with one button (see [Notes from MusicXML](#notes-from-musicxml)), and a notes block can be edited **on the staff** with the note editor (*Notes* button, see the [app guide](/en/guide/)): the app writes the block back in this syntax.

## Guitar tablature

Bars with notes (written in the `.chs` or from MusicXML) can be shown in three ways, with the `notation` directive:

| Write | Result |
|---|---|
| `{notation: staff}` | staff only (default) |
| `{notation: both}` | the staff and, under it, the **tablature**: the fret number on its string, in the same column as the note |
| `{notation: tab}` | tablature only, instead of the staff, with the **rhythm** drawn under the numbers (stems, beams, dots, rests) |

In the header it applies to the song, inside a section to that section only; the app also has a switch above the sheet (*Staff / Both / Tablature*), which wins over everything. The rhythm is never written separately: it comes from the notes.

```{ .chs .render bar_width=fit }
{key: G}
{notation: both}
{start_of_intro: Riff}
{start_of_notes}
| [G] G@3/8 B D G [D] F# D A4 | [Em] E@3/8 G B E [C] E G C4 |
{end_of_notes}
{end_of_intro}
```

```{ .chs .render bar_width=fit }
{key: G}
{start_of_outro: Ending}
{notation: tab}
{start_of_notes}
| [C] C@4/8 E G E [D] D F# A F# | [G] <G@3 B D G>1 ||
{end_of_notes}
{end_of_outro}
```

- **String and fret** are chosen by the app, for the whole passage at once: it stays in a comfortable hand position, prefers open strings and low frets, avoids jumps; notes on one stem go on different strings within reach. A tied note repeats its fret in parentheses: `(3)`.
- **Octave**: notes are read as written for guitar, which sounds an octave below the written note: the open strings are written E3 A3 D4 G4 B4 E5 (the low E is `E@3`). A note out of range moves by octaves, with a warning.
- **Capo**: with `{capo: 2}` frets count from the capo (0 = the capo).
- **Manual corrections**, where the automatic choice is not the one you want:
  - `{tab_position: 5}` keeps the hand around the 5th fret (4th to 9th) for the notes that follow, until the end of the section or the next `{tab_position}`; `{tab_position: auto}` goes back to the automatic choice;
  - `~N` after a note puts it on string N (`A4~3`; 1 = the highest); if the note does not fit on that string, a warning and the automatic choice.
- **Tunings** with `{tuning: …}`: `standard`, `drop D`, `double drop D`, `DADGAD`, `open G`, `open D`, `open E`, `half step down`, `bass` (4 strings), `bass 5`, `ukulele`; or the open strings from the lowest, `{tuning: D A D G B E}` (also `DADGBE`). The tablature has as many lines as strings and, with a tuning other than standard, shows the string names at the start of the row instead of "TAB".
- From **MusicXML** guitar parts (exported by MuseScore, for example) the string and fret written in the file are used.

## Notes from MusicXML

Instead of notes written in the song, a part prepared in a notation editor (MuseScore, Dorico, Sibelius…) and exported as **MusicXML** is referenced like this:

```
{start_of_intro: Intro}
{musicxml: intro.musicxml}
{end_of_intro}
```

- `{musicxml: head.musicxml | 3-6}` uses measures 3 to 6 only (`| 5`: only 5).
- A file with **several parts** (instruments): `{musicxml: song.musicxml | part=2}` reads the second one, `part="Voice"` the one with that name; also with measures: `| 3-6 part=2`. Without `part=` the first is read and the song warns that there are others. If the chosen part has no chord symbols, they come from another part that has them (see the *Due parti* example). The path is relative to the song's folder; `.musicxml`, `.xml` and `.mxl` (compressed) are all fine.
- The **chosen part** (or the first), voice 1, is read: notes, rests, chords, dots, ties, beams, triplets and tuplets, repeats, endings, chord symbols (turned into `.chs` chords) and lyrics. Other voices, grace notes, dynamics, articulations and clefs other than treble are ignored.
- Each measure becomes a bar of the song, transposed and laid out like the others. A different time signature in the file becomes a time change; the key stays the song's (a different key signature gives a warning).
- In the app the MusicXML files a song cites are shown in a tab next to it, read only. The **Convert to notes in the song** button turns them into a `{start_of_notes}` block, much easier to edit, and keeps the reference as a comment.

## MIDI commands

A `{start_of_midi}` … `{end_of_midi}` block holds the MIDI messages the app sends when you **open the song**, to set up keyboards, sound modules and multi-effects: sound, bank, volume, effects. It is not printed on the sheet; it usually goes in the header.

```
{start_of_midi}
channel 1          # channel of the commands that follow (1-16)
bank 0 3           # bank: MSB and, if needed, LSB (0-127)
program 12         # sound, numbered 1-128 as on instruments
cc 7 100           # controller and value: 7 volume, 91 reverb…
program 49 ch 2    # channel for this line only
wait 200           # pause in milliseconds, for slow instruments
sysex F0 43 10 4C 00 00 7E 00 F7    # system exclusive, in hexadecimal
raw B0 07 64       # any message, in hexadecimal
port Expander      # from here on to the port named "Expander"
program 49
port               # back to the default device
{end_of_midi}
```

- One command per line, `#` for comments. A wrong line gives a warning with its number and is skipped.
- The device is chosen in the app under *Settings › MIDI*; with no device nothing is sent. With several instruments on different ports, give each port a **name** in the settings ("Expander") and write `port Expander` in the song: on each computer or tablet the same name can point to a different port, so the song works everywhere. The **MIDI** button above the sheet sends the messages again.
- The *023 · Comandi MIDI* example in the examples folder shows an electric piano on the keyboard and strings on a sound module.

## Diagnostics

The app never stops on an error: it shows the sheet with what it can read and, under the editor, the **warnings** with their line number (tapping one jumps to the line). What is reported:

- a bar longer than its time signature; an invalid duration, or one that is not a multiple of half a beat;
- an unrecognised chord; an unknown directive, or one with an invalid value (key, time, tuning, `bar_width`, `notation`, `row_spacing`…);
- a section not closed, `end_of_` without `start_of_`, music outside a section, an incomplete bar without bar lines, a line of text only, with no chords and no bar lines;
- a `{ref}` to a section that does not exist or comes later;
- in written notes and MusicXML: the cases listed in their sections.

## Format versions

`{format: v2}` declares the version. Additions land in the current version without changing the meaning of existing files; when the syntax changes incompatibly, the app still reads older files and offers to upgrade them. That happened with **v2**: in v1 `[/]` was the stop (now `[N.C.]`) and `[C,,,]` drew three strokes in the chord (now `[C] [/] [/] [/]`). v1 songs read as before; *Upgrade the format*, above the editor, converts them keeping the rhythm.

