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

The purple **Examples** folder holds the app's example songs, always up to date: a **path of 28 lessons**, in order from the simplest (*001 · Primi accordi*) to the most complete (*025 · Tutto insieme*), plus *026 · Bozza*, each explaining in a comment at its top what it adds. You can open and edit them while watching the preview; they are read only, so *Save* makes **a copy in the library**. If you do not need them, hide them in the settings. Your songs go next to it, in folders of your choice.

- **Cards** with title, artist, key, time, BPM, tags, file name and creation and modification dates. The icon on the right switches to the **list** view.
- **Sorting** by title, artist, key, BPM, last modified or date created, ascending or descending, from the button next to the search. By title and artist the songs are **grouped by letter** (A, B, C…); an **A–Z index** sits on the right: tap a letter to jump to where its songs start (if it has none, to the next letter).
- **The songs' ⋮ menu**: *Add to a setlist*, *Rename* (title and file name), *Move* to another folder, *Delete*. The setlists follow by themselves. A folder's ⋮ menu also **deletes** it.
- **Folders**: *New folder* at the bottom right; the **⋮** menu of a folder **renames** it (references to MusicXML files are updated).
- **Songs with the same title**: the detail that tells them apart (modification date, creation date or file name) is in orange, and the most recent comes first.

### Search

On a computer the window opens again with the size and place it had last time.

Search looks through the open folder and its subfolders (from the main folder, the whole library), ignoring case and accents. Each result shows in blue the folder the song is in: a click opens it. In the Setlists folder it looks through the setlists.

| Type | Finds |
|---|---|
| `blues monday` | songs containing all the words (title, artist, tags, file name) |
| `#jazz` | songs tagged *jazz* |
| `A*` | titles **starting** with A |
| `*love` | titles **ending** with "love" |
| `*hey jude*` | songs **containing** "hey jude", spaces included |
| `A* & #jazz` | both conditions (**and**) |
| `A* \| B*` | at least one of them (**or**); `&` binds tighter than `\|` |

## Reading a song

Tapping a card opens the song in **view mode**: just the sheet, with transposition above it and the **Appearance** button, which opens the other options.

- **Transpose** – / +: changes chords and key signatures. Going up the chords take sharps (C +1 → C#), going down flats (D −1 → Db): for Db from C go down 11 (−11), for C# go up 1.
- If the song has **reference links** (`{link: …}`, say the video you learnt it from), there is a button for each at the top beside *Appearance*: a tap opens it in the browser. With `$pdf` the link is in the PDF too, clickable ([format](/en/format/)).
- **Appearance** has three tabs.
    - **Page**. *View*: **Lead sheet**, **Chords** (only the grid of chords: bars of notes become bars of chords and the words are not shown; a song with `{view: chords}` opens like this) or **Lyrics** (the words with the chords above, without a staff; for the open song. A song with `{view: lyrics}` opens like this and has a **green** band in the library). *Style*: **Fake Book**, **Clean** or **Grid** (a grid of chords without staff, like a chord chart). *Font*: for the Fake Book **Handwritten** or **Jazz** (a marker stroke), for the Grid **Jazz** or **Handwritten**, for the Clean **Modern**, **Classic** (a printed score) or **Legible** (the easiest to read, even from afar); the one for every song is chosen in the Settings. *Bars*: **Grid** (all equal) or **Fill** (a song or a section can set one in the source with `{bar_width}`). *Columns*: **One** or **Two**: in the Lyrics view the words run down the left column and then the right one, on the lead sheet two pages sit side by side on the sheet (`{columns: 2}`). *Page*: **Portrait** or **Landscape**, the sheet turned (`{orientation: landscape}`); with *Two* columns in landscape you get two pages per sheet, handy on a tablet held sideways. They apply to both views and to the PDF too.
    - **Chords and notes**. *Chords* (in the Lyrics view only): **Show** or **Hide**, for singers: the words remain, with the annotations (such as *piano*) and the section boxes. *Symbols*: **Standard** or **Jazz**. *Names*: **C D E** or **Do Re Mi** (chords and keys; the source keeps the letters). *Sections*: **One colour** or **By type**. *Notation*: **Staff**, **Tab** or **Both**. *Voicings*: **Hide** (the keyboards show only with the mouse or by tapping the chord), **Show** (on the sheet, over the row, the keyboards of the voicings written in the song) or **All** (the keyboard of every chord, only the first time it comes); see [Piano voicings](/en/format/#piano-voicings).
    - **Sizes**, with − and +: **staff** (and notes), **chords**, **lyrics**, **annotations** and **row spacing**.
    - Every change is a **trial** that applies only while you look at the song: the tabs with changes have a dot, and below it says how many there are. **Save in the song** writes **all** of them into the header (`{theme: clean}`, `{columns: 2}`, `{chord_size: 120%}`…), so the song always opens like this, on other devices too; **Drop trial** goes back to how the song shows itself. The choices for **every** song (style, chord symbols, sizes…) are in the Settings.
- **Staff / Both / Tab**: for guitar players, the notated parts also as **tablature**, under the staff or in its place (with the rhythm under the numbers). The app chooses string and fret to stay in a comfortable position; with `{capo}` frets start from the capo. Where needed, correct it in the song: `{tab_position: 5}` (the hand around the 5th fret), `~3` after a note (that string), `{tuning: drop D}` (tuning, also bass and ukulele).
- **Full screen** (the icon with four corners): only the pages remain. At the top right choose the **mode** and the **fit** (the app remembers them, and they are in the Settings too):
    - **By page**: turned like a book, with the arrows, the pedal, the **‹ ›** buttons or a tap (**upper half** of the screen back, **lower half** on); no scrolling nor zoom. With **Whole page** every screen is a page, down to the last section: the empty space at the bottom and the footer are left out, so a short song shows bigger; with **Width** the page is as wide as the screen and it goes on by **portions**, always cut between one row of bars and the next.
    - **Continuous**: the pages one under the other, to **scroll** with a finger, the mouse or the wheel. **Whole page** and **Width** are where it starts, then the **− % +** zoom enlarges or reduces; while the page fits the screen it scrolls only up and down, once it is wider it moves in every direction.
  The **‹ ›** buttons are dimmed when there is nothing more that way. To leave, use the button at the top right or the **Esc** key.
- Arrow keys, Page Up/Down, the space bar and **Bluetooth pedals** that send those keys turn the pages.

![Full screen by page at width: the blues as wide as the screen and the bar at the top right with ‹ ›, By page | Continuous, Whole page | Width and Exit](/assets/img/app-fullscreen-en.jpg){ .shot }


## Setlists: playing live

The teal **Setlists** folder holds the running orders of your gigs. With **New setlist** you give a name and choose the songs; with *Add songs* the new ones go right after the selected row (in teal; click it again to unselect it), or at the end if none is selected; from the library you can also use *Add to a setlist* in a song's ⋮ menu. A setlist can have a **date**, picked from the calendar, and **notes**.

Setlists can be sorted into **folders**: inside *Setlists*, **New folder** makes one (even one inside another, such as *Jazz › 2026*), and a setlist's ⋮ menu **moves** it to another folder or **duplicates** it in the same one, named "Copy of…" for you to change. A folder is renamed from its ⋮ menu and deleted when it is empty. Search, from the open folder, also looks in the folders inside it. Every key change with − and + says so for a few seconds at the bottom, with **Undo** to go back and **OK** to close the message at once. Every card says when the setlist was last changed; if the sync finds the same setlist changed on two devices, it keeps both versions and the copy has the red **Conflict** label, with the device and the time: compare them, keep the right one and delete the other.

- The list is on the left, the sheet of the selected song on the right. **Drag** the handle to change the order. The key you **play** a song in and the key you **read** it in can differ: you can read the sheet transposed, or read it as it is and transpose the instrument (a keyboard's *transpose*, a capo…).
  - **− / +** choose the **key you play in**: between the buttons the semitones, on the right the key (≈ when the song does not say it and it is found from its chords) and under it, small, the song's own key when it differs. The sheet moves with it.
  - To read it in another key, choose **Unlock transposition** from the row's ⋮ menu: over the preview the **Sheet** bar appears, whose − / + move the sheet alone while the key you play in stays. A **badge** over the key shows the transposition to set on the instrument: key F read in E gives **+1**. The bar's padlock, or **Lock transposition**, goes back, and from then on key and sheet move together again.
  - The key you play in and the sheet's transposition live only in the setlist: the song does not change.

  The song in the library does not change, and can be in several setlists in different keys. The setlist remembers the shifts in semitones: if you later correct the key written in the song, the evening's stay as they were. *Open the song* from the ⋮ menu opens it as you read it, and − / + over the sheet change the setlist's sheet, not the key you play in. From the row's ⋮ menu you write a **note for the evening** (for instance «vocals start»): it shows over the title of the sheet, in highlighted blue, on the right and live.
- If a song's file is gone its row is **red and struck through**: from the ⋮ menu you relink it or remove it.
- **Add break**, next to Add songs, puts a **planned break** after the selected row: from the ⋮ menu you write it a note (for instance «20 minutes»), and you drag it like a song. Live it is skipped, but the strip at the top reminds you of it before the next song; in the running order PDF it shows up in its place.
- **Share** (the icon next to Start): before the two PDFs a window lets you choose **what to print** in the running order (artist, key you play in, of the song and of the sheet, transposition on the instrument, tempo, time signature, note for the evening) and remembers the choice. **Running order PDF** makes a PDF with a table of the songs (artist under the title, on the right the key you play it in, highlighted when transposed; more than 15 songs in two columns); **Full PDF** adds all the songs after the running order, in the keys of the evening and with their notes, ready to print; **Setlist with its songs (.zip)** puts the setlist and all its songs into one file, to pass on to another musician who uses Modern Sheet.
- **Start** goes full screen, with the screen always on, in the full screen's **mode** and **fit** (By page or Continuous, Whole page or Width, zoom when continuous), which can also be changed from the strip at the top. The **next song** is always at the top: tap the strip to go to another one. After the last page, taps, keys and pedal lead to the next song. ✕ or Esc take you back to the setlist.

## The editor

The **pencil** opens the editor next to the sheet:

- the **guided editor**: the **+ Insert** button above the text (or ⌘I / Ctrl+I) opens the list of blocks, grouped as *Structure* (section, reference, header, external file), *Bars* (chord, repeat, notes, from MusicXML, text) and *Directions* (key and time, signs, layout, guitar); those that cannot go where the caret is are greyed, with the reason. Each block opens a dialog with the options and shows the source that will be written; *Insert* puts it in the right place, at the caret. Where it makes sense you can ask for **example content** (chords, notes, lyrics in the song's key): it sits between two comment lines, `# ▼ EXAMPLE…` and `# ▲ end of the example`, reminding you to replace it with the real content;
- the **key found** from the chords, with its **key changes**, at the right of the bar above the text (*Key found: C → D*; hover over it to see from which line): it works itself out when you open the editor and as you type. If the song has no key, the **Accept** button beside it writes them in the right place (in the header, and the changes before the line where they start). If it disagrees with a `{key}` you wrote, an orange box (*Line 2: G ≠ C*: written G, found C) takes you to that line: the chords suggest another key, but sometimes it is right as it is. If it is, the box's ✕ **ignores** it: it writes `{key_check: off}` before the line where it starts, and that disagreement does not come back (at the top of the song, `{key_check: off}` turns the check off for the whole song). After a `{key}` is written, chords with a note out of that key are **red**: only *potentially* out (a secondary dominant, like D7 in C, is red and perfectly fine);
- the **visual editor**, to change chords, notes and syllables right on the sheet: see [Editing on the sheet](#editing-on-the-sheet);
- **syntax highlighting** and **suggestions** for directives when you type `{` (Enter or Tab to choose), or by hand with **Ctrl+Space**, also on an empty line or after the first letters of a name; a suggestion writes just that tag, opening or closing (whole blocks come from the *Insert* menu);
- what you changed since the last save has a **green background** (brighter on the text you wrote), which goes away when you save;
- **Undo** and **Redo** step by step (a word at a time) with the ↶ ↷ buttons at the top or with ⌘Z / Ctrl+Z and ⌘⇧Z / Ctrl+Y;
- the editor's **text size** changes with **− T +** on the right of the bar above the text, and the app remembers it;
- the preview updates as you type; the **line numbers** are on the left of the source; **warnings** are listed under the editor, with the line number, and tapping one takes the editor to that line and selects it;
- a **tab for every MusicXML file** the song cites, **read only**: the file is shown indented and coloured, and the **Convert to notes in the song** button writes its bars into the `.chs` as notes (`{start_of_notes}`), in place of the reference, which stays as a comment for the record (the MusicXML file is not touched); if the file has **several parts** (instruments) the app asks which one to write; check the preview and save;
- **Save** (⌘S / Ctrl+S) turns green when there is something to save;
- the **Export and share** menu (the share icon): **Export PDF** (the PDF carries the song too: its `.chs` is attached, and whoever imports it into Modern Sheet gets the song back to edit; not if the song uses external files or MusicXML); **Export to MusicXML** writes the song (transposed as you see it) to a file you can open in MuseScore, Dorico, Sibelius or Finale: chords over rhythm slashes, notes where you wrote them, lyrics, repeats, endings and signs; **Export .chs source** saves the song's file as you wrote it (on iPad, iPhone and Android it shares it); on iPad, iPhone and Android **Share PDF** sends the PDF to Mail, Files, AirDrop, WhatsApp…; *Song with MusicXML (.zip)* exports the song together with its MusicXML files;
- the **⋮** menu (more actions): **Save as** and, at the bottom, in red, **Delete song**, which deletes the song and its MusicXML files after a confirmation listing the files.

The **open book**, in place of the pencil, closes the editor and goes back to the sheet. Every song opens with the sheet alone, the editor and the *Notes* and *Appearance* tabs closed, a new or just imported song too: you open them when you need them.

The app writes the `{created}` and `{modified}` dates into the file by itself.

## Editing on the sheet

Chords and notes can also be changed **right on the sheet**, with mouse, touch and keyboard, without writing the syntax. They are not there in the **lyrics** and **chords** views (`{view: lyrics}`, `{view: chords}`, or chosen in *Appearance*), which do not show the bars as written: switch back to the *Lead sheet* view to use them. What you do in the dialog becomes text in the song only when you press **Apply**, and it is undone in one step (⌘Z / Ctrl+Z); **Cancel** closes without touching anything and, if you had changed something, asks first.

With the caret inside a section the **Visual edit** button appears above the text (or ⌘⇧A / Ctrl+Shift+A): it opens **one window**, as wide as the screen, with the whole section. **Tap a chord** (or a bar of chords) and the chord palette is below; **tap a note** of a `{start_of_notes}` block and the palette becomes the note one; **tap a chord written over the notes** and the same chord palette acts on that note's chord (the buttons that make no sense there, like durations and symbols, are off; Esc goes back to the notes). Over a note without a chord there is an **empty frame**: tap it to choose its chord; on the notes **Space** goes to the next note with its chord to choose. If the caret was in a notes block, the window opens on the notes. *Undo*, *Redo* and *Apply* work on the whole section, chords and notes together. Next to the palette there are always the same two fields, **Syllable** and **Annotation**, for the chord or note chosen (the ⓘ icon explains them). A notes block outside any section still has its own **Notes** button (⌘⇧N / Ctrl+Shift+N).

In the whole window:

- the sheet is large, in **pages of 8 bars** (2 rows of 4), with *‹ Page 1 of 3 ›* under it (or Page Up / Page Down); the page follows the cursor;
- the **← →** arrows (and the palette's ← → buttons) walk the section's bars in order: from the end of a bar to the next one, also from chords to notes and back (the palette changes by itself) and onto the next or previous page;
- at the top right **Undo** and **Redo** ↶ ↷ (also ⌘Z and ⌘⇧Z / Ctrl+Y) for the changes made in the dialog;
- the cursor is a blue bar between one item and the next; the chosen item (the one right before the cursor) is highlighted. Tap a chord or a note to pick it, or a bar to put the cursor there;
- **syllables**: tap a syllable on the sheet (under the notes or under the chords) and the typing goes to the *Syllable* field, with the syllable already selected: type the new one and press **Space** or **→** to go to the next note (rests are skipped, and it goes on from notes to chords and onto the next page), **←** to go back, **Esc** to return to the sheet. A Space without typing anything leaves the syllable as it is. The syllable you are typing is highlighted on the sheet; a note without a syllable has an **empty frame** where it would go: tap it to type one;
- in the fields at the bottom what you type **applies at once**, with no confirmation, and the **X** clears them, like the library search; each button's key is in its tooltip.

### Chords

Tap a chord, or a bar of chords, and the chord palette is below.

![The visual editor on the chords: the verse of lesson 018, with a chord picked and the chord palette below](/assets/img/app-chords-editor-en.jpg){ .shot }

- the **Keyboard**, as in the notes, is an octave of a piano (Z X C V B N M the white keys, S D G H J the black ones): a key **changes the chosen chord**: it takes the new root and keeps quality and bass (with D7 chosen, G gives G7); a space or a symbol chosen becomes a chord. To **add** a chord press **Space** first (the `_` button or the space bar): an empty beat appears, already chosen, and the root turns it into a chord. In songs in the old format v1 a root still adds a chord after the cursor;
- **Bass**, beside the keys, switches on and off: while on, the key you tap becomes the chosen chord's bass (C → C/E) and ⌫ removes it. The black keys are spelt as the key wants (B♭ in F, A♯ in C); **♯/♭** writes the chosen root (or the bass, with Bass on) by its other name, A♯ ↔ B♭; **↑ ↓** (or ⇧↑ ⇧↓) move the chord a semitone, root and bass;
- the **quality** menu (major, minor, 7, maj7, m7(♭5), sus4, 6/9, 7(♯9)…) changes the chosen chord keeping root and bass; the **symbols** take the place of a chord with the chosen duration: `/` a slash, `%` a repeat, `_` a space that is not printed (C, slash, slash, G is *C / / G*); with a symbol chosen a root replaces it with the chord; **N.C.** is the stop;
- **duration** in beats: *Auto* (the bar is shared evenly), ½, 1, 1½, 2, 3, 4, or the keys `1`–`9` (`0` = auto);
- the **marks**: optional, push, tie, fermata, diamond; in the fields the **syllable** and the **annotation**;
- **Edit** is the same as the notes': **‹ Bar** (⇧Enter) and **Bar ›** (Enter) add a bar before or after, ← → ⌫ (at the start of an empty bar it removes it), **Duplicate**, `|:` `:|` `||` on the cursor's bar;
- deleting a chord keeps its lyrics in the bar. Only the rows you change are rewritten: comments, directives and the rest of the section stay as they were. Grey bars (notes, MusicXML, special rows) are edited as text.

### Notes

Tap a note of a `{start_of_notes}` block, and the note palette is below.

![The visual editor on the notes: the melody of lesson 018 with the lyrics under it, a syllable being typed and the note palette](/assets/img/app-notes-editor-en.jpg){ .shot }

- the **Keyboard**, the palette's first group, is an octave of a piano: white keys below and black ones, grey, above, each with its letter on the computer's keyboard (the note's name is in the tooltip). You can also play it from the computer's keyboard, as in music programs: **Z X C V B N M** are the white keys (C D E F G A B), **S D G H J** the black ones. The note goes in the octave nearest to the previous one (at first, middle C's) and the black keys are sharps or flats as the key wants (in F, D♭ E♭ G♭ A♭ B♭); beside the keys, ↑ ↓ move the chosen note a semitone and 8va ↑ ↓ an octave. With ⇧ the note is added above the chosen note, on the same stem;
- the **Rest** group has the rest, the whole-bar rest and the `_` placeholder; *Chord* (notes on one stem) is in the *More* group;
- **duration** `1 2 4 8 6 3 5` (6 = 1/16, 3 = 1/32, 5 = 1/64), `.` the dot (again: two dots, then none; in the palette `·` and `··`), `L` the tie (in the *More* group, with *Group*), `R` the rest (⇧R a whole-bar rest);
- there are no sharp, flat and natural buttons: each key of the Keyboard writes its own note and, if it is natural against the key signature (F in G), the natural sign appears by itself; `⇧↑ ⇧↓` move the note a semitone (with ⇧⌥, Alt on Windows, an octave); `↑ ↓` alone go to the element above or below: syllable → note → chord going up, the other way going down (on rows of chords, chord ↔ syllable); `←` `→` move, `⌫` deletes (at the start of a bar with no notes it removes it); **‹ Bar** (⇧Enter) and **Bar ›** (Enter) add a bar before or after the cursor's; **Duplicate**, `|:` `:|` `||` as on the chords;
- **Chord** (key `K`) for **notes played together**, again like caps lock: type the lowest note, switch *Chord* on and type the others (E, G), which stack on one stem; switch it off to go back to single notes. Switched on with no note chosen, the chord starts with the first note you type. While you build it, accidentals and arrows change the last note added and ⌫ removes just that one;
- **Group** (key `T`) for **irregular groups**, like caps lock: switch it on (the chosen note, if any, is already part of it), insert the notes (they turn purple on the sheet, with their count above), switch it off and they become a triplet, quintuplet, sextuplet… depending on how many. The **red X** next to it (*Ungroup*) makes them plain again;
- **MIDI keyboard**: choose the keyboard in the menu at the top of the window (with the keyboard icon; the app remembers it) and play: the notes go in after the cursor, with the chosen duration and spelt in the key (in F the B flat is `Bb`, in G the F sharp `F#`); with **Chord** on they stack on one stem. Next to it is the **mapping** menu: the keyboard's pads, buttons and knobs can choose durations, switch *Chord* or *Group* on, move the cursor, undo… The buttons the chosen mapping presses have an orange border. Mappings are made in *Settings › MIDI › Keyboard mappings*: tap a button (*MIDI learn*) and press the pad or key to assign to it. It works on Mac, Windows, Linux and iPad (being tested);
- in the fields the **chord** over the note and the lyrics **syllable**;
- a **new bar** comes full of **placeholders** `_`, one per beat, grey dashes in the editor and invisible on the sheet: the notes you write take their place, and if you change a note's length the placeholders after it adjust. The **_** button inserts one; a placeholder can have a chord above and a syllable below;
- bars that are short or too long turn orange and the status line says how many beats they hold; notes never move to the next bar by themselves.

A block with comments or directives inside it is edited as text: the app tells you so.

## Reporting a problem

The **round button** with the bug, at the bottom right of every screen, opens *Report a problem*: write what happened and press **Send**. The window shows the technical data sent with the text. The email is only for getting an answer, and the open song is attached only if you tick the box. If sending fails your text stays there, and *Copy* puts it on the clipboard. What we receive and how long we keep it is in the [privacy policy](/en/privacy/#error-reports-optional).

If something goes wrong, the app **does not freeze**: a red message shows at the bottom for a few seconds, "Something went wrong…", and everything else keeps responding, even during a gig. You can try the action again, or press **Report** in the message: the error is already in the report's technical details.

## Sync

On the first start the app asks whether you want it **light** or **dark**; later, in *Settings › General › App appearance* choose a **light**, **dark** or **system** theme (the default); sheets stay on white paper.

The library is always **local**: the app works without a network. In *Settings › Sync* you can keep it in step with:

- **Google Drive**: *Connect*, then enter the code shown at google.com/device. The app only sees the files it creates, in a "Modern Sheet" folder of your Drive (the name can be changed).
- **a folder**: for example inside iCloud Drive, Dropbox or Google Drive for desktop, whose client carries it to your other computers.

While it works, a badge on the icon at the top says how far it is (`234/500` songs), and the new songs appear as they arrive. Sync runs at start, after every save, every 5 minutes and with *Sync now*. Nothing gets lost: if the same song changes on two devices **both versions** are kept, and deleted files go to the **trash** (the app's or Drive's). When a second device connects, the app first downloads what is already there and then adds only the missing songs. The icon in the library's bar is **orange and turns** while it works, **green** when done, **red** if there is a problem and grey if the remote copy is out of reach; its tooltip says how many songs out of the total.

## Importing songs

The **Import** button in the library bar opens a window: **choose a file** (`.chs`, `.zip`, ChordPro, `.txt`, MusicXML, iReal Pro's HTML page, PDF) **or paste a link** (iReal Pro, chordsheet.com or the site of an installed plugin). The window says what it found, and the song goes into the open folder. With the **External file** box the file is not converted: it is copied as it is into the library, with a song that shows it (see below); for a PDF that is the only way, except a **Modern Sheet PDF**: the song is in it, and it is imported to edit, tagged `pdf` (if you tick *External file*, the app asks whether you want to import it as an editable song anyway; if you say no, the PDF stays as it is but the song still gets the title, artist, key, tempo and tags it had, with the whole rest of the song below it commented out with `#`: remove the `#`s and the written song is back).

- **From ChordPro**: choose a `.cho`, `.crd`, `.chopro`, `.chordpro` or `.pro` file. Words, chords, sections and tablatures stay, and the song opens in the **Lyrics** view: ChordPro has no bars. To make a lead sheet of it, add the bar lines and remove `{view: lyrics}`.
- **From text with the chords above**: choose a `.txt` file written as on chord sites: a line of chords over each line of words. Every chord lands on its syllable; lines such as *Intro:*, *Verse 1*, *Chorus* become sections, and chords written in **Do Re Mi** (also `DO7+`, `SI7/4`) become letters. The song opens in the **Lyrics** view, like a ChordPro file.
- **A .chs or .zip file**: a `.chs` goes into the open folder, with the MusicXML files it cites, never overwriting anything. A **`.zip`** with one song brings its MusicXML files too (handy on iPad and Android); a `.zip` with several songs, such as an exported library, goes into a new folder named after the archive.
- **Export the library** (*Settings › Folders*): all songs and MusicXML files in a `.zip`, with their folders: a backup, or the way to move to another device.
- **Export a folder**: from the folder's ⋮ menu, *Export as .zip*: its songs, with their subfolders and the MusicXML files they cite, in a `.zip` to send to someone or import elsewhere.
- **From chordsheet.com**: the `.txt` file with the song's source or its **public link** (`https://www.chordsheet.com/public/…`). No login is needed. Key, BPM and time are not in the source: add them in the header, or write them at the top of the `.txt` file as comments with the site's names (`# Key: E Major`, `# BPM: 120`, `# Time signature: 3:4`, `# Tags: …`): the import and the draft read them. To import your whole account there is the [command-line tool](https://github.com/supermariolabs/modernsheet/tree/main/tools/chordsheet_import) (it needs Python).
- **From MusicXML**: a lead sheet exported from MuseScore, Dorico, Sibelius, Finale or another notation program (`.musicxml`, `.xml` or `.mxl`). Choose the file in the *Import* window: the chords are taken by themselves from the part that has them; in the window choose which part the **notes** come from (usually the melody), or **None** to import only the chords, and the **bars** to import (from – to); the **preview** below shows the bars as they will be imported. Where the chosen part has notes, the bars become notes with the chords and lyrics; the others stay rows of chords. Sections, repeats, endings, signs, key, tempo, title and authors come from the file; without section names, sections split at the double bar lines (A, B, …).
- **Bars from a MusicXML into the open song**: in the editor, *Insert › From MusicXML* opens the same window and puts the chosen bars at the cursor. You can **convert them into notes of the song** (the file is no longer needed) or **keep the MusicXML file**: the song cites it with a `{musicxml}` line and the file is copied next to the song.
- **External file**: a song you have no time to write yet, in a text file (for instance the lyrics with the chords above, a ChordPro file or a chordsheet.com source) or a PDF. In the *Import* window choose the file and tick **External file**: the file is copied as it is and becomes a song with an `{ext}` line, which shows the file as it is; in the library a small box tells the file's kind (PDF, ChordPro, ChordSheet, TXT). When you have time, write the sections: they come after the file, with the «Draft» ribbon; once the song is done, remove the `{ext}` line. If the file is a chordsheet.com source, a ChordPro file or lyrics with the chords above, there is an **Import as a song** button over the sheet: it turns it into a new song in the same folder, in the key you are viewing it in (with the transposition), and opens it; the song with the external file stays. A PDF does not change key, except a **Modern Sheet PDF**: transposing with − and + shows, in place of its pages, the song the PDF carries, in the new key; meanwhile the notes written on the PDF are hidden (you can still show them in *Appearance › Page › Notes on the PDF*) and come back when you set the transposition to 0 again. See [External file](../format/#external-file).
- **From iReal Pro**: share a song or a playlist from iReal Pro. In the *Import* window choose the exported `.html` page or paste the link (`irealb://…`), then **Import**. Every song becomes a `.chs` with sections, repeats, endings and signs; a playlist goes into a new folder. Songs to check get the `#import_warn` tag. Modern Sheet is not affiliated with iReal Pro or Technimo LLC, nor with chordsheet.com.
- **From a website, with a plugin**: a **plugin** teaches *Import* to read a site's links: which part of the page holds the song and in what form (chords over the words, ChordPro…). Install it in *Settings › Plugins › Install plugin…* by choosing its `.zip` file (or `plugin.json`); then paste the link of a page of that site in *Import* and press **Import**. A plugin is made of rules only, with no code, so it can do nothing but read that part of the page; it stays on this device and is not synced. A new plugin with the same `id` updates the installed one; the switch turns it off without removing it. The format, for those who want to write one, is described in the [repository](https://github.com/supermariolabs/modernsheet/blob/main/SPEC.md#9h-importazione-da-link-con-i-plugin), with an example in `examples-import/esempio_plugin.zip`.

## MIDI commands

If you play keyboards or sound modules, a song can carry its own **sounds**: in a `{start_of_midi}` block you write the messages (program change, bank, volume, effects, SysEx; the syntax is in [the .chs format](/en/format/#midi-commands)) and the app sends them **when you open the song**. Connect the instrument (USB or a MIDI interface) and choose it under *Settings › MIDI* as the default output device; if you have more than one, give each port a **name** (*Port names*) and use it in the song with `port Name`; a short message confirms the sending or says what went wrong. The **MIDI** button above the sheet sends them again, for example after switching the instrument on. It works on Mac, Windows, Linux and iPad (being tested); not on Android yet.

A **MIDI pedal** (or a pad, a button) can **turn the pages**: under *Settings › MIDI › Page turns* choose the device, tap **Learn** next to *Back* or *On* and press the pedal. From then on it does what the arrow keys do, in the full screen mode you chose, live in setlists too.

The MIDI keyboard can also **write notes** in the visual editor, with **mappings** that assign pads and buttons to durations, *Chord*, arrows and undo: see [Notes](#notes) above. There is **one** mapping for notes and chords: the shared buttons (Edit, ↑ ↓, `_`) answer the same pad in both palettes, and the chords' own buttons can be mapped too (♯/♭, Bass, the durations in beats, the symbols and the marks); the mapping window splits them into *Notes and chords*, *Notes only* and *Chords only*. On rows of chords played notes are not written. Mappings are made under *Settings › MIDI › Keyboard mappings*.

## On iPad, iPhone and Android

On iPad, iPhone and Android the library lives inside the app: the songs and PDF folders are not chosen, and to have your songs elsewhere too you sync with Google Drive.

- On **iPad and iPhone** the library also shows in the **Files** app, under *On My iPad › Modern Sheet*: you can drag songs into it. With Google Drive it is the *Modern Sheet (Google Drive · account)* folder.
- PDFs and sources go to other apps with **Share** (see [The editor](#the-editor)).

## Settings

Language (Italian or English), songs folder, PDF folder, default display options (theme, grid, row spacing, staff, chord, lyrics and annotation sizes, chord symbols, note names, colours), sync, MIDI output device, port names and keyboard mappings. A song can set its own row spacing and sizes (`{row_spacing}`, `{staff_size}`…), which win over the settings. Settings are kept on the device.
