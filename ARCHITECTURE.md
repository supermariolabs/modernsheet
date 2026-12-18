# ARCHITECTURE.md — mappa del codice di Modern Sheet

Guida per chi deve **orientarsi nel codice senza contesto** (agenti compresi): dove sta cosa, come scorrono i dati, quali
regole non si rompono, e quali file toccare per i lavori più comuni. È una mappa, non una specifica: il comportamento
voluto è in `SPEC.md` (la fonte di verità), le regole di lavoro in `CLAUDE.md`.

I riferimenti sono a **nomi** (moduli, classi, funzioni), non a numeri di riga: si trovano con `grep -n "def nome"`.
**Si aggiorna con il codice** (regola di `CLAUDE.md`, *Una modifica completa*): modulo nuovo, spostato o tolto; simbolo o
metodo citato rinominato o tolto; nuova sezione `# ----` di `main.py`; nuovo meccanismo, file di dati, variabile
d'ambiente o file di test. `tests/test_docs.py` fallisce se manca un modulo o un file di test, se un simbolo o un metodo
citato non esiste più, o se la mappa di `main.py` (§5.2) non corrisponde alle sue sezioni. Quello che un test non vede
(una responsabilità che cambia, un meccanismo nuovo) resta da scrivere a mano.

---

## 0. Da dove partire (indice per compito)

| Devo… | Guarda prima |
|---|---|
| capire o cambiare la **sintassi** del `.chs` | `SPEC.md` §2, `src/modernsheet/formats/v1.py` (`Parser`) e `formats/v2.py` (la versione corrente, che lo estende) |
| aggiungere una **direttiva** | ricetta §8.1 qui sotto |
| cambiare come si **disegna** lo spartito | `layout.py` (`Layout`), SPEC §4; vista Testo: `lyrics_view.py`, SPEC §4.9 |
| cambiare **font** o temi | `fonts.py` (`FONT_FILES`, `THEME_FONTS`, `FACES`), `layout.py` (`Theme`, `theme_with_font`), `tools/make_fonts.py` |
| cambiare il **PDF** o il disegno a schermo | `pdf.py`, `flet_view.py`, `screen.py` (riproducono la `DisplayList`, non decidono nulla) |
| lavorare sull'**app** | `src/main.py` (`App`, mappa in §5.2) e i moduli-parte dell'app (§5.3) |
| editor del sorgente (colori, completamento) | `syntax.py`, `main.App` sezione *source editor* |
| menu **Inserisci** (editor guidato) | `blocks.py`, `main.App` sezione *guided editor* |
| **tonalità** rilevata, accordi fuori tonalità | `keyfind.py`, SPEC §8.2e |
| editor visuale (**note** e **accordi** di una sezione) | `src/visual_editor.py` (la finestra), con i pannelli `src/note_editor.py` e `src/chord_editor.py`; i modelli `notes_edit.py`, `chords_edit.py` |
| pannello **Aspetto** | `src/look_panel.py`, `formats/v1.py` (`LOOK_CHOICES`), `settings.py` |
| **libreria**, file, cartelle, ricerca | `library.py`, `src/file_ops.py`, `main.App` sezioni libreria |
| **sincronizzazione** | `sync.py`, `gdrive.py`, SPEC §8.3b |
| **setlist** e modalità dal vivo | `setlist.py`, `src/setlist_view.py`, SPEC §8.2d |
| **evidenziatore** sulle pagine di un PDF esterno | `marks.py`, `src/marker_tool.py`, SPEC §2.2d |
| **importazioni** | `chordpro.py`, `chords_over.py`, `chordsheet_com.py`, `ireal.py`, `musicxml_in.py`, `src/import_dialog.py` (`ImportDialog`, `XmlImportDialog`), SPEC §9–9e, §9g |
| **import da link, plugin** | `link_import.py` (l'elenco degli importatori dei link), `plugins.py` (plugin dichiarativi: formato, installazione, estrazione dalla pagina), `main.App` *link import plugins*, SPEC §9h |
| **esportazione in MusicXML** | `musicxml_out.py` (`to_musicxml`), `App.export_musicxml` in `main.py`, `--musicxml` in `cli.py`, SPEC §9f |
| **MIDI** | `midi.py` (blocco nel brano), `midi_out.py`, `midi_in.py`, `midi_map.py`, `src/midi_mapping.py`, `src/midi_turn.py` (cambio pagina) |
| testi dell'**interfaccia** | `i18n.py` (sempre it + en, usati con `tr()`) |
| **icone** | `ui_icons.py`, `src/assets/lucide/` (solo Lucide) |
| sito e documentazione utente | `site/it`, `site/en` → `python tools/build_site.py` → `docs/` |
| pubblicazione, CI | `tools/publish_github.sh`, `.github/workflows/`, SPEC §8.3c |

---

## 1. La cartella del progetto

```
SPEC.md                specifica (italiano): formato, rendering, app. Fonte di verità
CLAUDE.md              regole di lavoro e decisioni prese
ARCHITECTURE.md        questo file
pyproject.toml         versione, dipendenze, configurazione di `flet build`
requirements.txt       dipendenze di sviluppo
modernsheet_cli.py     CLI del motore (PDF, --check, formati) → modernsheet.cli.main
chordpro_cli.py        testo con accordi sopra / ChordPro → .chs (fuori dall'app)
chordsheet_cli.py      import da chordsheet.com, anche dall'account (fuori dall'app) → tools/chordsheet_import
ireal_cli.py           link irealb:// → .chs (fuori dall'app) → tools/ireal_import
src/
  main.py              app Flet (classe App)
  *.py                 parti dell'app (§5.3)
  modernsheet/         il motore e tutto ciò che non dipende da Flet (§3–4)
  assets/              font, icone dell'app, icone Lucide, manifest
  examples/            brani d'esempio (cartella "Esempi" dell'app, in sola lettura)
tests/                 pytest, un file per area (§7)
tools/                 strumenti di sviluppo, build, pubblicazione (§9)
site/it, site/en       sorgenti markdown del sito modernsheet.app
docs/                  sito generato (GitHub Pages): non modificare a mano
examples-pdf/          PDF degli esempi, rigenerati dopo ogni modifica grafica
examples-import/       esempi di file da importare e il loro risultato
private/               mai su GitHub (escluso da publish_github.sh)
out/, build/           prove locali e compilazioni: non fanno parte del progetto
```

---

## 2. Flusso dei dati

```
 .chs (testo)                                                     
     │  formats.detect() legge {format: vN}                       
     ▼                                                            
 formats.parse(text, transpose, base_dir) ──► formats/v1.Parser ──► model.Song
     │   (musicxml.py per {musicxml}, notes.py per {start_of_notes},          (sections → bars → events;
     │    midi.py per {start_of_midi}, theory.py per trasposizione)            meta, warnings, lines per la vista Testo)
     ▼                                                            
 modernsheet.layout(song, **opts)  ──► layout_class(view) ──► Layout / LyricsLayout (.run())
     │   fonts.py misura il testo (fontTools, larghezze arrotondate come reportlab)
     │   tab.py sceglie corda e tasto (tablatura)                  
     ▼                                                            
 display.DisplayList   (pagine di operazioni line/rect/circle/path/text in punti PDF, origine in basso a sinistra;
     │                  + hits: dove sono battute, note, accordi; + warnings; + fonts usati)
     ├──► pdf.py          reportlab → PDF
     ├──► flet_view.py    canvas Flet (via screen.screen_ops: coordinate schermo)
     └──► svg.py          SVG (via screen.screen_ops; usato dal sito)
```

- **Trasposizione**: si fa nel parser (`parse(..., transpose=n)`), non nel layout. Gli accordi arrivano al layout già
  trasposti, con la grafia della nuova tonalità (`theory.transpose_chord`, `spelling_for`).
- **Opzioni di vista** (tema, font, larghezze, dimensioni…): arrivano a `layout()` come keyword; le direttive del brano
  (`{theme}`, `{font}`…) vincono sulle opzioni (`modernsheet.layout`, SPEC §2.2). Nell'app c'è un terzo livello, la
  *prova* del pannello Aspetto (§5.4).
- **Pagina** (`columns`, `orientation`, dalla 0.68.1): `layout_sheets` (foglio verticale o orizzontale; due colonne: nella vista Testo colonne vere, nello spartito due pagine per foglio con `DisplayList.on_sheet`). La vecchia **`page_fit`** (`one`, `two`) si legge ancora: `layout_fitted` → `layout_one_page` (riduce tutto in una pagina) o `layout_two_up`
  (fogli orizzontali con due pagine), entrambi sopra la `DisplayList` normale (`DisplayList.on_sheet`).
- Nella `DisplayList` le operazioni sono tuple (formato in testa a `display.py`); `Surface` imita il canvas di reportlab,
  così il layout si scrive come codice di disegno normale. `Surface.dx` sposta tutto a destra (colonne della vista Testo).

---

## 3. Il motore: `src/modernsheet/`

Tre strati (SPEC §7). Regola dura: **il layout non importa reportlab né flet**; i backend non decidono nulla di
impaginazione. Gli strati 1–2 e i moduli di supporto sono **solo libreria standard** (più fontTools per i font), così
girano anche nelle app compilate e nei test senza interfaccia.

### 3.1 Strato 1 — formato e modello

| Modulo | Cosa fa | Simboli chiave |
|---|---|---|
| `theory.py` | tonalità, armature, trasposizione, grafia degli accordi | `parse_key`, `key_signature`, `transpose_key`, `transpose_chord`, `direction_names` e `transposed_names` (in su i diesis, in giù i bemolli, SPEC §5), `real_key`, `spelling_for`, `normalize_quality`, `CHORD_RE`, `KEY_RE`, `pretty_chord` |
| `model.py` | il modello dati | `Song` (meta, sections, warnings, tags, midi, `key_written`, `links` di `Link`, `bars`), `Section` (kind, label, bars, `lines` per la vista Testo, `is_ref`, `untitled`…), `Bar` (key, events, `line` = riga del sorgente, notation…), `Event` (chord: `None` continuazione, `"/"` stop; `symbol`: `_` `/` `%` scritti al posto di un accordo; dur, `written`, segni, `note` = annotazione), `TextLine`/`Seg` |
| `formats/__init__.py` | versioni del formato e registro dei parser | `detect`, `parse`, `CURRENT`, `UPGRADES`, `upgrade`, `needs_upgrade`, `set_format` |
| `formats/v1.py` | **il parser** del formato v1 | `Parser` (`parse` legge una riga alla volta: `directive`, `explicit_line` / `implicit_line` per le battute, `event` per l'interno di `[…]`, `chord`, `reference` per `{ref}`, `musicxml`, `notes_line`; `push_bar`, `resolve`), costanti `META_KEYS`, `LOOK_CHOICES`, `SONG_ONLY`, `START_MARKS`, `END_MARKS`; `parse_stamp`, `split_tags`, `escape_line` |
| `formats/v2.py` | **il formato v2** (corrente): sottoclasse di `v1.Parser` con i simboli `[_]` `[/]` `[%]`, lo stop `[N.C.]` e senza colpi; `from_v1` è la conversione v1 → v2 | `Parser` (`SYMBOLS`, `STOP`, `STROKES`), `from_v1` |
| `parser.py` | punto d'ingresso storico: delega a `formats` | — |
| `musicxml.py` | lettura MusicXML (`.musicxml`, `.xml`, `.mxl`) per le battute notate | `read_musicxml` (una parte: `part=…`, sigle da un'altra parte), `split_options`, `musicxml_parts`, `measure_range`, `Note`, `Notation`, `transpose_notes` |
| `musicxml_out.py` | esportazione in MusicXML (SPEC §9f): il brano letto (trasposto) → partitura con una parte; righe di accordi come `<harmony>` su barre ritmiche, battute notate con le loro note, ritornelli, volte, segni, sezioni | `to_musicxml`, `harmony_xml`, `kind_and_degrees` |
| `musicxml_in.py` | importazione di un lead sheet MusicXML come brano nuovo o di sue battute nel brano aperto (SPEC §9g; `bar_range`, `insertion`, `reference`; il file citato messo accanto al brano da `library.place_file`): parte degli accordi trovata da sola, note da una parte scelta (o nessuna); battute con note → `{start_of_notes}`, le altre righe di accordi; sezioni dai segni di chiamata o dalle doppie stanghette | `read_root`, `parts`, `chord_part`, `default_notes`, `to_chs`, `import_file`, `PartInfo` |
| `notes.py` | note scritte nel `.chs` (`{start_of_notes}`) | `NoteReader`, `assign_lyrics`, `beam_bar`, `to_notes_text` (MusicXML → testo) |
| `midi.py` | blocco `{start_of_midi}`: comandi leggibili → messaggi | `read`, `Step` |

Note sul parser:
- I **warning** sono stringhe `"line N: messaggio"` in `song.warnings` (inglese); l'app ne ricava la riga con
  `library.warning_line`. Gli esempi devono leggersi senza warning (test).
- Un cambio **distruttivo** della sintassi = nuovo `formats/vN.py` + `UPGRADES[N-1]` + `CURRENT = N`; un parser
  superato non si tocca più (SPEC §2.14). Le aggiunte restano in v1.
- Caratteri speciali con la barra rovesciata: `escape_line` li sostituisce con segnaposto all'inizio, `restore_escapes`
  li rimette alla fine.

### 3.2 Strato 2 — impaginazione

| Modulo | Cosa fa | Simboli chiave |
|---|---|---|
| `layout.py` | tutto lo spartito: temi, righe, battute, sigle, notazione, tablatura, volte, segni, intestazioni, pagine del file esterno `{ext}` (`Layout.start`, `Layout.draft_pdf_pages`, `Layout.draft_grid_pages` per i sorgenti di chordsheet.com, `Layout.draft_song_pages` per un PDF di Modern Sheet trasposto: il suo `.chs` ridisegnato, `Song.draft_pdf_song`, con lo stile di `modernsheet.pdf_song_look`) e nastro «Bozza» sulle sezioni scritte dopo (`Layout.go_native`, `Layout.ribbon`, SPEC §2.2c); stile Griglia senza pentagramma (`THEMES["grid"]`, `Theme.staff`, SPEC §4.0) | `Theme`, `THEMES`, `theme_with_font`, `Style`, `Layout` (`plan`, `build_rows`, `run`, `draw_row`, `draw_bar`, `section_header`, `header`, `footer`, `ensure`, `carry_on`, `draw_notation`, `draw_tab`…), `FragmentLayout` (pezzo di brano per gli editor visuali), `layout_class`, `layout_fitted`, `layout_one_page`, `layout_two_up`, `ChordsLayout(Layout)` e `chord_grid` (vista Accordi, SPEC §4.9b) |
| `lyrics_view.py` | vista Testo: parole con gli accordi sopra, una o due colonne, senza accordi | `LyricsLayout(Layout)`, `atoms`, `Atom` |
| `fonts.py` | font e misure del testo | `FONT_FILES`, `THEME_FONTS`, `FACES`, `font_choice`, `fonts_for_theme`, `registry`, `FontRegistry.stringWidth` |
| `display.py` | il formato di uscita (operazioni `rtext`, testo centrato e ruotato, per il nastro della bozza, e `image`, una pagina del PDF della bozza; con `DisplayList.bottoms` / `used_height`: fin dove arriva il contenuto, per la *Pagina intera* dello schermo intero) | `DisplayList`, `Surface`, `moved`, `ops_bottom` |
| `tab.py` | diteggiatura per la tablatura (programmazione dinamica) | `parse_tuning`, `fingering`, `assign`, `string_names` |

Note sul layout:
- `Layout.run()`: `plan()` costruisce le righe di ogni sezione (`self.layout` = [(sezione, righe, battute per riga)]),
  poi disegna intestazione, sezioni e righe pagina per pagina; `ensure(h)` va a pagina nuova se non c'è posto e, se
  una sezione continua, ripete il suo box come `← Nome` (`going_on`, `carry_on`).
- Il testo si disegna con `Layout.text`, che divide in *run* per font (`runs`: fallback per i caratteri che il font
  non ha, simboli SMuFL dal font musicale `mf`). Le larghezze vengono da `fonts.py`, arrotondate come reportlab:
  PDF e schermo coincidono.
- `self.c` è la `Surface`; le coordinate sono punti PDF con l'origine in basso a sinistra (y cresce verso l'alto).
- `DisplayList.hits` registra dove sono battute, note, accordi e accordi sopra le note (`Layout.hit`; tipi `bar`,
  `note`, `chord`, `notechord`): servono all'editor visuale e alla cornice del blocco al cursore nell'anteprima.

### 3.3 Strato 3 — backend

| Modulo | Cosa fa |
|---|---|
| `pdf.py` | `write_pdf`, `pdf_bytes`: la DisplayList su un canvas reportlab, font incorporati; con `source` il `.chs` allegato (`pdf_source`) |
| `pdf_source.py` | il `.chs` dentro il PDF di un solo brano (SPEC §7): `standalone` (non cita altri file, `library.cited_files`), `song_name` (nome dal titolo), `attach` (file allegato del PDF), `attached` (ritrovato all'importazione), `tagged` (tag `pdf`), `header` e `commented_rest` (i dati e il resto commentato per il brano che cita il PDF come file esterno) |
| `pdf_pages.py` | pagine di un PDF come immagini (la bozza in PDF, SPEC §2.2c): un'interfaccia (`PdfRenderer`: `sizes`, `render` in JPEG) e un'implementazione per piattaforma con il lettore PDF del sistema (`renderer_class`): `QuartzRenderer` (CoreGraphics + ImageIO via ctypes: macOS, iPadOS, iOS), `WindowsRenderer` (Windows.Data.Pdf via ctypes e shcore.dll), `PopplerRenderer` (poppler-glib + cairo via ctypes: Linux), `AndroidRenderer` (PdfRenderer via pyjnius); dove non si carica `renderer()` è None e l'impaginazione mostra una pagina che lo dice; i backend disegnano l'operazione `image` con `render` (cache) |
| `screen.py` | `screen_ops`: operazioni in coordinate schermo (y verso il basso, scala); `screen_hits` |
| `flet_view.py` | `page_shapes`: forme `flet.canvas` di una pagina (usato dall'app) |
| `svg.py` | `page_svg`: una pagina in SVG (sito, controlli) |

### 3.4 Supporto all'editor e all'app (senza Flet)

| Modulo | Cosa fa | Simboli chiave |
|---|---|---|
| `syntax.py` | colori del sorgente e completamento delle direttive | `tokens` (tipi: text, comment, brace, directive, section, value, chord, `chord_out`, duration, bar, note, rest), `directives`, `suggestions`, `apply`, `context`, `rows_per_line`, `caret_row_col`, `_PLAIN` (le direttive del completamento) |
| `xml_syntax.py` | colori e indentazione dei MusicXML (sola lettura) | `tokens`, `format_xml`, `xml_error` |
| `edits.py` | parti modificate e annulla/ripristina | `changes`, `mark`, `History` |
| `blocks.py` | editor guidato (menu *Inserisci*) e intestazione | `Block`, `Field`, `BLOCKS`, `BY_ID`, `GROUPS`, `context`, `insert`, `preview`, `unavailable`, `target`, `update_header`, `header_values`, `HEADER`, `DRAFT_BLOCK`, `MUSICXML_BLOCK` |
| `keyfind.py` | tonalità e cambi di tonalità dagli accordi; discordanze con i `{key}` scritti; accordi fuori tonalità | `chord_tones`, `outside`, `find`, `check` (`Check`: keys, written, issues, off), `accept`, `ignore`, `add_key`, `best_key`, `fit`; costanti `MIN_BARS`, `CHANGE_COST`, `ISSUE_MARGIN` |
| `marks.py` | pennellate dell'evidenziatore, scrittura a mano, cancellino e note a penna sopra un PDF esterno (`{highlight}`, `{ink}`, `{whiteout}`, `{pen}`): lettura e scrittura delle righe, forma a mano | `Mark`, `Ink`, `PenNote`, `parse`, `parse_pen`, `directive`, `pen_directive`, `ink_points`, `ink_lines`, `mark_lines`, `touches`, `near_box`, `remove_lines`, `insert`, `pen_lines`, `replace_line`, `passes`, `stroke_points`, `strokes`, `band`, `COLORS`, `SIZES` |
| `notes_edit.py` | modello e operazioni dell'editor visuale delle note | `Block`, `Editor`, `find_block`, `Unsupported` |
| `chords_edit.py` | modello e operazioni dell'editor visuale degli accordi | `Section`, `Editor`, `find_section`, `read_row`, `Locked` |
| `library.py` | la libreria: scansione, indice, ricerca, ordinamento, file e cartelle, zip, date | `scan`, `Index`, `read_info`, `search`, `sort_songs`, `group_by_letter`, `index_target`, `new_song_text`, `new_song_path`, `rename_song`, `move_song`, `delete_plan`/`delete_song`, `import_song`, `import_zip`, `song_zip`, `folder_zip`, `library_zip`, `stamp`, `warning_line`, `line_offset`, `musicxml_refs`, `cited_files` (MusicXML e file esterno, che vanno con il brano), `place_file`, `new_draft`, `draft_name`, `draft_suffix`, `ext_kind`/`text_kind`/`EXT_KINDS` (il tipo del file esterno, per il riquadro nella libreria), `convert_musicxml`, `refs_without_part`/`with_part`, `store_mode` |
| `settings.py` | impostazioni dell'app (JSON) | `Settings`, `CHOICES`, `LAYOUT_KEYS`, `SIZE_KEYS`, `env`, `window_box` (la finestra ricordata) |
| `i18n.py` | testi dell'interfaccia it/en | `CATALOG`, `tr`, `tr_count`, `tr_date`, `set_language` |
| `setlist.py` | file `.setlist` | `Setlist`, `Entry`, `parse`, `to_text`, `load_all`, `files`, cartelle di setlist (`folders`, `all_folders`, `folder_of`, `new_folder`, `move`, `rename_folder`, `label`), `semitones`, `played_key`, `key_for`, tonalità della serata e spartito (`sheet_semis`, `instrument`, `step_sheet`, `transpose_for`, `PRINT_FIELDS`), copie di conflitto della sincronizzazione (`is_conflict`), `as_semitones`, `share_zip`, `running_order`, `PrintRow`, `column_split` (Condividi; il PDF completo unisce i disegni con `pdf.pdf_bytes_joined`); `Entry.brk` per i break |
| `sync.py` | sincronizzazione local-first | `Syncer`, `Provider`, `FolderProvider`, `Manifest`, `Report`, `conflict_name`, `state_dir` |
| `gdrive.py` | provider Google Drive (device flow, `drive.file`) | `GoogleAuth`, `DriveProvider`, `client_config` |
| `report.py` | segnalazioni di errore (dati tecnici ripuliti) | `ErrorLog`, `remember`, `details`, `payload`, `send` |
| `midi_out.py` | invio MIDI con le API di sistema via ctypes (CoreMIDI, WinMM, ALSA) | `ports`, `send`, `send_song`, `resolve` |
| `midi_in.py` | ricezione MIDI (tastiera per l'editor delle note), stesse API | `inputs`, `listen`, `Decoder` |
| `voicing.py` | voicing per pianoforte (`$left` `$right`, SPEC §2.4c): gradi → note di ciascuna mano, tastiera come operazioni della DisplayList (`DisplayList.voicings`, mostrata dall'app al passaggio del mouse con `flet_view.voicing_layer`) | `read_degrees`, `interval`, `pitches`, `chord_degrees`, `default_pitches`, `octaves`, `keyboard_ops` |
| `midi_map.py` | mapping evento MIDI → azione dell'editor visuale, uno solo per note e accordi (`ChordDialog.midi_action` preme i pulsanti degli accordi) | `ACTIONS`, `BOTH`, `CHORDS_ONLY`, `mode`, `sections`, `clean`, `assign`, `action_for`, `describe` |
| `ui_icons.py` | icone Lucide come immagini Flet (importa flet: usato solo dall'app) | `icon`, `button`, `set_icon`, `set_enabled` |
| `cli.py` | la CLI del motore | `main` |

### 3.5 Importazioni

| Modulo | Da | Note |
|---|---|---|
| `chordpro.py` | ChordPro standard | `convert` → `Conversion` (vista Testo); `import_text`; `looks_like` (un file esterno ChordPro); senza tonalità scrive quella rilevata (`keyfind.add_key`) |
| `chords_over.py` | testo con gli accordi sopra le parole (.txt) | `to_chordpro` (poi `chordpro`), `looks_like`, nomi italiani (Do Re Mi) e convenzioni (7+, 7/9…); `transpose_text` (il testo di una bozza trasposto, chiamato dal parser v2, SPEC §2.2c) |
| `chordsheet_com.py` | Chord Sheet Maker / chordsheet.com (testo o link pubblico) | `convert`, `fetch_public`, `import_text`, `is_source` (una bozza `.txt` che è un sorgente, SPEC §2.2c); il login all'account è solo in `tools/chordsheet_import` (mai nell'app) |
| `ireal.py` | link `irealb://` e playlist | `read`, `to_chs` (ricostruisce ritornelli e richiami; `literal`), `import_text` |
| `link_import.py` | un link incollato in *Importa* (SPEC §9h) | un solo elenco di importatori con le stesse funzioni (`LinkImporter`: `says`, `fetch` → `plugins.Fetched`): `IrealImporter`, `ChordsheetImporter` (interni), `PluginImporter`; `link_importers` (interni, poi i plugin attivi), `for_link` (il primo che prende il link) |
| `plugins.py` | pagine web di un sito, con un plugin installato (SPEC §9h) | plugin **dichiarativi**, mai codice: `parse_manifest` (verifica `plugin.json`, `site_pattern`), `read_package` (`.zip` o `plugin.json`), `install` / `installed` / `set_enabled` / `remove` (cartella `plugins/` nei dati dell'app), `extract` (la parte della pagina di una `Rule`), `fetch_page`, `run` → `Fetched` (tipo d'importazione, testo, titolo, artista) |

---

## 4. Asset

- `src/assets/fonts/`: font di motore, PDF e app (MS Hand = Petaluma convertito e **rinominato**, come chiede la OFL;
  MS Brush, MS Engraved, MS Serif idem; DejaVu, FreeSerif, Hyperlegible Sans non modificati). Licenze `LICENSE-*.txt`
  e `FONTLOG.txt`. Rigenerare i convertiti: `python tools/make_fonts.py CARTELLA_ORIGINALI`. Mai usare i nomi
  originali come nomi dei font.
- `src/assets/lucide/`: le icone (SVG Lucide, licenza ISC). Un'icona nuova = il suo SVG qui; un test controlla che
  ogni icona citata esista.
- `src/assets/icon*.png`, `src/assets/icons/`: generate da `MS icon.jpeg` con `python tools/make_icons.py`; non a mano.
- `src/examples/*.chs` (+ i MusicXML che citano): solo brani originali o di pubblico dominio.

---

## 5. L'app: `src/`

### 5.1 Struttura

Una sola classe `App` (in `main.py`) su una pagina Flet, con **tre schermate**: libreria (`show_library`),
impostazioni (`show_settings`), editor con anteprima (`show_editor_screen`). `App` eredita da quattro *mixin*, ognuno in
un file suo: `FileOps` (`file_ops.py`), `FullView` (`full_view.py`), `LookPanel` (`look_panel.py`), `Setlists`
(`setlist_view.py`), `MidiTurn` (`midi_turn.py`). Le finestre di dialogo complesse sono classi a parte (§5.3).

Avvio: `main(page)` → `App(page)` → `start()` (`load()` legge le impostazioni dalle `SharedPreferences`, chiave
`PREF_SETTINGS`) → libreria. L'app si avvia anche con `python src/main.py` (stessa cartella dati di `flet run`).

### 5.2 Mappa di `main.py`

Le sezioni sono marcate da commenti `# ---- …`; le funzioni a livello di modulo in testa sono aiuti puri (testabili):
`sync_look`, `single_page_scale`, `tap_turn`, `visible_page`, `running_commit`, `default_library`, `Doc`,
`song_dates`, `tell_apart`, `edit_caret`, i selettori.

| Sezione | Metodi principali |
|---|---|
| (stato e impostazioni) | `__init__`, proprietà `text` / `saved_text` / `doc`, `start`, `load`, `library_root`, `save_settings`, `apply_language` |
| *Google Drive* / sincronizzazione | `syncer`, `sync_now`, `sync_loop`, `connect_google`, `activate_sync`, `stop_sync`, `reload_after_sync` |
| libreria | `build_library`, `set_root`, `rescan`, `show_tree`, `draw_library`, `letter_grid` (griglia piena A–Z), `draw_letter_index` (indice A–Z a destra, card ed elenco; larghezza reale da `on_results_size`), `song_card`, `folder_card`, `song_tile`, ricerca (`on_search`, `set_query`), ordinamento, `new_song`, `new_folder` |
| *the examples* | `examples`, `is_example` (gli esempi sono dell'app, mai copiati nella libreria) |
| *long lists* | `lazy_rows`, `fill_visible` (liste lunghe riempite quando si avvicinano allo schermo) |
| impostazioni | `build_settings`, `show_settings`, `draw_settings`, MIDI (`draw_midi_ports`, mapping), `set_default` |
| *link import plugins* | `draw_plugins` (la sezione *Plugin* delle impostazioni), `install_plugin`, `switch_plugin`, `remove_plugin` |
| apertura | `build_editor` (costruisce una volta tutti i controlli dell'editor), `open_song`, `open_text`, `show_editor_screen`, `dirty` |
| *tabs* | `load_musicxml_docs`, `draw_tabs`, `show_doc`, `switch_tab`, `convert_xml`, `update_chrome`, `toggle_editor`, `back`, schermo intero a pagina singola (`single_mode`, `turn_page`) |
| *source editor* | `paint_source` (colori + sfondo delle modifiche), `paint_numbers`, `on_edit` (ogni modifica del testo), `on_caret`, completamento (`show_completions`, `accept_completion`) |
| *guided editor* | `insert_choices`, `refresh_insert_menu`, `insert_palette`, `guided_block` |
| *the key of the song* | `check_key`, `show_key_check`, `accept_key`, `ignore_key` |
| *visual note and chord editors* | `lyrics_view`, `show_visual_editors`, `notes_block`, `chord_section`, `edit_visual` (la sezione al cursore), `edit_notes`, `edit_chords` |
| *undo / redo of the song source* | `undo_redo`, `caret_row_col`, `completion_key` |
| *live preview* | `render` (async: `build` in un thread, poi `draw`), `build` (statico: parse + layout), `draw`, `on_preview_scroll` |
| *the block at the caret* | `caret_block`, `update_frames` (cornice nell'anteprima), `draw_warnings`, `goto_line`, `reveal_line` |
| *options* | `set_transpose` (il resto è in `look_panel.py`) |
| *saving* | `save`, `save_as`, `stamp`, `upgrade_format`, `delete_song`, `confirm_discard`, `on_window_event` |
| *opening and importing single files* | `open_import` (la finestra unica *Importa*, poi l'import del tipo trovato), `import_chs_file`, `import_external` (File esterno, `{ext}`), `import_chordpro`, `import_ireal`, `import_chordsheet`, `import_link` (un link incollato: il suo importatore, poi l'import del tipo che dà), `plugins_dir`, `import_zip_file`, `export_song_zip`, `export_folder_zip` (⋮ della cartella), `export_library_zip` |
| *keyboard* | `on_key` (scorciatoie, pedaliera, ⌘S…) |
| *PDF export* | `export_pdf`, `share_pdf`, `share_chs` |
| *error reports* | `open_report` (finestra in `report_dialog.py`) |
| *helpers* | `run` (avvia una coroutine), `toast`, `send_midi`, `ask` |

### 5.3 Le altre parti dell'app

| File | Cosa contiene |
|---|---|
| `look_panel.py` | pannello **Aspetto** (mixin `LookPanel`): tre schede (Pagina, Accordi, Dimensioni), la *prova* e *Salva nel brano* |
| `marker_tool.py` | pulsante **Note** sopra le pagine di un PDF esterno (mixin `MarkerTool`): sotto-palette Evidenziatore (trascinamento → `{highlight}`), Testo (penna sulla pagina → `{pen}`, Sposta), A mano (pennino → `{ink}`, raccolti e scritti insieme) e Gomma | `build_marker`, `toggle_marker`, `marker_layer`, `add_stroke`, `pick_ink`, `ink_written`, `commit_ink`, `pick_eraser`, `pick_hand`, `drawing`, `step_size`, `color_menu`, `kind_menu`, `erasable`, `edit_note`, `style_note_field`, `finish_note`, `note_done`, `note_at`, `move_note`, `change_source` |
| `full_view.py` | schermo intero (mixin `FullView`): modalità *Pagina* / *Continua* e adattamento *Pagina intera* / *Larghezza* (`set_full_mode`, `choose_fit`), porzioni fra le righe (`full_portions`, `full_portion`), zoom a pulsanti solo nella continua (`step_zoom`, `follow_fit`), pagine ridisegnate alla nuova scala; `page_mode` / `single_mode` / `fit_scale` stanno in `main.App` |
| `setlist_view.py` | setlist e modalità dal vivo (mixin `Setlists`); `open_entry` apre il brano nella tonalità della serata, `entry_transposed` riporta nella setlist il − / + dell'editor |
| `file_ops.py` | menu ⋮ di brani e cartelle (mixin `FileOps`): rinomina, sposta, elimina, aggiungi a una setlist |
| `import_dialog.py` | finestre degli import: la finestra unica *Importa*, file o link con la casella *File esterno* (`ImportDialog`, `what_is` dice che cos'è un file o un link; un PDF di Modern Sheet torna brano, `ask_editable`), un MusicXML da importare in un brano nuovo o nel brano aperto, con parti, battute e anteprima (`XmlImportDialog`) |
| `visual_editor.py` | **editor visuale di una sezione** (`VisualDialog`): lo spartito della sezione, e sotto la palette degli accordi o delle note secondo cosa si tocca; tiene il testo della sezione, annulla/ripristina comuni e *Applica* |
| `note_editor.py` | pannello delle note (`NoteDialog`: palette, MIDI, disegno del cursore; da solo, editor di un blocco fuori da una sezione) e pezzi condivisi (`Live`, palette, `Pager`, `paged_layout`; le palette come griglie: `piano_stack` la Tastiera, `edit_tools` il gruppo Modifica comune, `palette_grid`, `fields_slot`) |
| `chord_editor.py` | pannello degli accordi (`ChordDialog`), ospitato da `VisualDialog`; la sua palette è anche quella dell'accordo sopra una nota; `with_bass`/`bass_accidental` per l'interruttore Basso; `piano_root`, `transpose_name`, `enharmonic` per la Tastiera, ↑ ↓ e ♯/♭ |
| `midi_mapping.py` | finestra di un mapping MIDI (MIDI learn, monitor) |
| `midi_turn.py` | cambio pagina da MIDI (mixin `MidiTurn`): un ascolto sul dispositivo scelto (`Settings.turn_input`), eventi *Indietro* / *Avanti* imparati in *Impostazioni › MIDI* (`turn_events`, `learn_turn`, `assign_turn`, `turn_action`) che chiamano `turn_page` come le frecce; chiuso mentre è aperto un editor con la sua tastiera (`close_turn_input` / `open_turn_input`) |
| `report_dialog.py` | finestra *Segnala un problema* |
| `busy.py` | velo "Un momento…" automatico su ogni azione (`Busy`): **mai chiamarlo a mano** |
| `safety.py` | l'app non si ferma mai per un errore (SPEC §8.2h): `caught` (log + messaggio rosso con *Segnala*, `App.error_caught`, che usa `App.notice`: avviso in basso che sparisce da solo, con Ok e un'azione), `install` (task di `page.run_task` e del loop); gli errori dei gestori di eventi li prende `busy._trigger_event`. **Mai** `try/except` generici altrove per "salvare" l'app: ci pensa questo |
| `palette.py` | **i colori dell'app** (una tinta per tono: blu, rosso, ambra, verde, verde acqua, viola, più gli sfondi chiari): mai colori Material o esadecimali sparsi, grigi dai ruoli del tema; temi chiaro e scuro dal blu in `main.main`, scelta in `App.apply_appearance` (`settings.appearance`) |
| `devlog.py` | log di sviluppo (solo da progetto, `flet run` o debugger; `MODERNSHEET_DEVLOG=0` lo spegne): `start` aggancia eventi dei controlli, azioni e testo degli editor visuali (`NoteDialog.do`, `ChordDialog.do`, `VisualDialog.record`/`run`) ed errori (`report.remember`), più i cambi di tonalità delle setlist (`setlist_key`); un file JSON per riga in `out/devlog/` per ogni avvio. **Per un bug dell'editor: leggi l'ultimo file** |

### 5.4 Meccanismi che attraversano l'app

- **Documenti aperti**: `self.docs` = lista di `Doc` (la prima è sempre il `.chs`, le altre i MusicXML citati, in sola
  lettura); `self.doc` è quella della tab attiva. `self.text` legge/scrive il testo del brano (`docs[0]`).
- **Modifiche programmatiche al sorgente** (inserimenti, Accetta, ignora…), sempre nello stesso schema:
  `self.docs[0].history.record(old, new, time.monotonic(), group=False)` → `self.text = new` → `self.show_doc()` →
  `self.update_chrome()` → `self.page.update()` → (eventuale `await self.editor.focus()` e **poi** la selezione: prendere
  il fuoco porta il cursore in fondo) → `await self.render()`. Così *Annulla* le toglie in un passo.
- **Anteprima**: `on_edit` → `schedule_render` (pausa breve) → `render` → `build` in un thread → `draw`. Alla fine di
  `render` partono i calcoli che dipendono dal testo: `show_visual_editors`, `check_key` (anche lui in un thread,
  scartato se il testo è cambiato nel frattempo).
- **La prova di Aspetto**: precedenza preferenze < direttive del brano < `self.trial`. `LookPanel.look_value(k)` dà il
  valore mostrato; `set_look` cambia la prova e ridisegna; *Salva nel brano* scrive le direttive (`blocks.update_header`).
- **Asincronia**: i gestori di eventi possono essere coroutine; da codice sincrono si usa `self.run(coroutine)`. Il velo
  di `busy.py` si attiva da solo sulle azioni lunghe.
- **Testi**: mai stringhe fisse in `main.py`: `tr("chiave", **valori)`. Attenzione: `tr` formatta con `str.format`
  solo se riceve valori, quindi le graffe letterali vanno raddoppiate (`{{key: …}}`) solo nei testi con segnaposto; e il
  primo parametro di `tr` si chiama `key`, quindi un segnaposto non può chiamarsi `{key}`.
- **Icone**: `ic.icon(nome, …)` / `ic.button(nome, tooltip, …)`; ogni pulsante a sola icona ha un tooltip.
- **Modalità store** (`library.store_mode`): iPad/iPhone, Android e Mac App Store, con la libreria dentro l'app e
  senza sincronizzazione su cartella (SPEC §8.6).

---

## 6. Dati e persistenza

| Cosa | Dove |
|---|---|
| brani | la **libreria**: una cartella di `.chs` (con sottocartelle) e MusicXML; quella predefinita è "Modern Sheet" nei dati dell'app (`default_library`), o una scelta nelle impostazioni, o `MODERNSHEET_LIBRARY` |
| indice della libreria | `<dati dell'app>/index/<hash>.json` (`library.index_path`, `Index`) |
| impostazioni | `SharedPreferences` di Flet, JSON di `Settings.to_json()` |
| stato della sincronizzazione | `<dati dell'app>/sync/<id del remoto>/` con `library/` (copia locale), manifest e cestino (`sync.state_dir`) |
| setlist | `Setlist/<nome>.setlist` dentro la libreria, anche in cartelle (`Setlist/Jazz/<nome>.setlist`; sincronizzate come i brani) |
| esempi | `src/examples/`, letti dall'app così come sono (mai copiati) |
| plugin d'importazione | `<dati dell'app>/plugins/<id>/plugin.json` (più `disabled` se spento): fuori dalla libreria, non sincronizzati (`App.plugins_dir`, SPEC §9h) |
| dati dell'app | `FLET_APP_STORAGE_DATA` (impostata da Flet) |

Variabili d'ambiente: `MODERNSHEET_FIRST_RUN=1` (mostra di nuovo la finestra di benvenuto del primo avvio, `App.choose_appearance`, senza toccare le impostazioni), `MODERNSHEET_LIBRARY`, `MODERNSHEET_GOOGLE_CLIENT_ID`, `MODERNSHEET_GOOGLE_CLIENT_SECRET` (il
client OAuth; in alternativa `src/google_client.json`, fuori da git), `MODERNSHEET_REPORT_URL` (servizio delle
segnalazioni). I vecchi nomi `CHORDSHEET_*` valgono ancora (`settings.env`).

---

## 7. Test (`tests/`)

`pytest` dalla cartella del progetto; devono passare sempre (CI: Python 3.10 e 3.13 su Linux, **file system sensibile
alle maiuscole**).

| File | Area |
|---|---|
| `test_engine.py` | esempi, layout, PDF e schermo, trasposizione, segni, larghezze, vista Testo, intestazione |
| `test_notes.py` | note nel `.chs`, editor visuale delle note (modello) |
| `test_tab.py` | tablatura |
| `test_library.py` | libreria, indice, ricerca, file, zip, date |
| `test_editor.py` | colori, completamento, editor guidato, editor degli accordi (modello), i18n, icone, Aspetto |
| `test_importers.py` | chordsheet.com, ChordPro, testo con accordi sopra, iReal Pro |
| `test_formats.py` | versioni del formato, `upgrade` |
| `test_sync.py` | sincronizzazione (remoto in memoria, finto Google Drive) |
| `test_midi.py` | blocco MIDI, mapping |
| `test_setlist.py` | setlist |
| `test_busy.py` | velo "Un momento…", errori intercettati (`safety.py`) |
| `test_report.py` | segnalazioni |
| `test_keyfind.py` | tonalità rilevata, discordanze, `{key_check}`, *Accetta*, accordi fuori tonalità |
| `test_docs.py` | questo file resta allineato al codice: moduli e file di test citati, simboli e metodi esistenti, sezioni di `main.py` |

Aiuti comuni in `helpers.py`: `EX` (cartella esempi), `SONGS`, `OPTIONS` (combinazioni di opzioni per i PDF), `load`,
`V1_SONG`, `csm_song`, `notes_song`, `nokey` (warning senza quello del brano senza `{key}`, per i brani di prova minimi).

Cosa i test **non** vedono: la grafica (si guardano i PDF: `pdftoppm -r 80 -png …`) e l'interfaccia Flet (si prova
l'app vera: `flet run`).

---

## 8. Ricette

### 8.1 Aggiungere una direttiva
1. `formats/v1.py`: il ramo in `Parser.directive` (valori non validi → `self.warn`); se descrive il brano, in
   `META_KEYS` / `SONG_ONLY`; se è un'opzione di vista, in `LOOK_CHOICES`.
2. `syntax.py`: la voce in `_PLAIN` (completamento) e `i18n.py`: `hint.<nome>` it+en (un test lo pretende).
3. Se va nell'intestazione: `blocks.HEADER`; se è un'opzione dell'app: `settings.py` (`CHOICES`, `LAYOUT_KEYS`), `cli.py`,
   `look_panel.py`.
4. SPEC §2.2 (tabella) e la sezione giusta; `site/it/formato.md` e `site/en/format.md`; un esempio se mostra qualcosa;
   test.

### 8.2 Cambiare il disegno
`layout.py` (o `lyrics_view.py`). Poi `python modernsheet_cli.py src/examples/*.chs -o examples-pdf/`, **guardare** le
PNG, e le varianti `--theme clean`, `--bar-width fit`, `-t 3`. SPEC §4.

### 8.3 Un testo nuovo nell'interfaccia
Chiave in `i18n.py` con `it` e `en`, usata con `tr()`. Mai stringhe fisse nell'app.

### 8.4 Un'importazione nuova
Modulo in `src/modernsheet/` (solo libreria standard) che produce il testo `.chs`; `import_text(dest, …)` che salva senza
sovrascrivere (`library.new_song_path`); se la fonte non dà la tonalità, `keyfind.add_key`; la voce in
`import_dialog.py` e in `main.App` (*opening and importing*); SPEC §9…; test in `test_importers.py`.
Un sito che dà il brano in una sua pagina: di solito basta un **plugin** (`plugins.py`, SPEC §9h), senza toccare l'app;
un link che richiede codice vero: un `LinkImporter` interno in `link_import.py` (aggiunto a `BUILTIN`).

### 8.5 Una nuova versione
`pyproject.toml`, `src/modernsheet/__init__.py` (`__version__`) e la riga *Versione* in testa a `SPEC.md`.

---

## 9. Strumenti, sito, pubblicazione

| Strumento | Cosa fa |
|---|---|
| `tools/build_site.py` | `site/` → `docs/`: markdown in HTML, frammenti `.chs` del formato disegnati dal motore (SVG), font per il web |
| `tools/make_fonts.py` | font OTF/CFF → TTF rinominati (OFL) |
| `tools/make_icons.py` | icone dell'app da `MS icon.jpeg` |
| `tools/make_plugin.py` | un plugin d'importazione (SPEC §9h) dal suo JSON al `.zip` da installare nell'app (`<id>-<versione>.zip`), verificato come lo verifica l'app (`plugins.read_package`); `--check` solo verifica |
| `tools/make_msix.py`, `tools/msstore_submit.sh` | pacchetto e invio al Microsoft Store |
| `tools/doctor.sh` | verifica in sola lettura della macchina di sviluppo |
| `tools/publish_github.sh` | pubblica `main` come **un** commit sul ramo `github` (senza `private/`), con l'etichetta `v<versione>`; `--no-release` per sito e strumenti |
| `tools/report_worker/` | il servizio delle segnalazioni (Cloudflare Worker, `node --test`) |
| `tools/chordsheet_import/`, `tools/ireal_import/` | la parte a riga di comando degli import (account chordsheet.com, playlist iReal) |

CI (`.github/workflows/`): `tests.yml` (pytest a ogni push), `release.yml` (all'etichetta `v*`: app desktop e build per
gli store), `msstore-retry.yml`. La sequenza di pubblicazione è in `CLAUDE.md`; `main` non va mai su GitHub.

---

## 10. Regole e trappole da ricordare

- **SPEC e codice coincidono**: ogni cambio di comportamento aggiorna entrambi, più esempio, test e sito (CLAUDE.md).
- Motore: niente reportlab né flet nel layout; solo libreria standard (+ fontTools) negli strati 1–2 e nel supporto.
- Gli **esempi** si leggono senza warning (`--check`), ed è un test.
- `private/` non va mai su GitHub; niente sullo stato degli store nei file pubblicati.
- File e test devono funzionare su **Linux** (maiuscole/minuscole nei nomi dei file).
- Nell'app: modifiche al sorgente con `history.record` (si annullano), selezione **dopo** il fuoco, `tr()` per i testi,
  icone Lucide, nessun velo manuale.
- I warning del parser sono in inglese e cominciano con `line N:`.
- `docs/`, le PNG delle icone e i PDF di esempio sono **generati**: si rigenerano, non si modificano a mano.
