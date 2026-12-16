# CLAUDE.md — Modern Sheet

Progetto personale di Mario: motore Python + app Flet per scrivere chord sheet nel formato `.chs` e
renderli come lead sheet in stile Fake Book (PDF e schermo). Possibile futuro prodotto.

## Fonte di verità

- **`SPEC.md`** descrive formato, regole di rendering, architettura e app. Il codice e la spec devono
  coincidere: ogni cambio di comportamento aggiorna **entrambi** (più esempi e test, vedi sotto).
- **`ARCHITECTURE.md`** è la mappa del codice: **leggilo prima di cercare** (indice per compito, flusso dei dati,
  moduli e simboli chiave, mappa di `main.py`, persistenza, test, ricette). Aggiornalo quando aggiungi un modulo o sposti
  una responsabilità (vedi *Una modifica completa*; `tests/test_docs.py` lo tiene allineato al codice).
- Se una richiesta è in conflitto con la spec, segnalalo prima di procedere.
- Lingua: spec e messaggi all'utente in **italiano**; il README di GitHub è in due lingue, `README.md` in **inglese** (la pagina del repository) e `README.it.md` in italiano, da tenere allineati; nomi nel codice, docstring e commenti in **inglese**.
  L'interfaccia dell'app è in italiano e inglese: ogni testo nuovo va nel catalogo `src/modernsheet/i18n.py` con
  entrambe le lingue e si usa con `tr("chiave")` (mai stringhe fisse in `main.py`).

## Comandi

```
source .venv/bin/activate                                   # ambiente (pip install -r requirements.txt)
pytest                                                      # test di regressione (devono passare sempre)
python modernsheet_cli.py src/examples/025_tutto_insieme.chs -o out/            # PDF di un brano
python modernsheet_cli.py src/examples/*.chs -o examples-pdf/      # rigenera i PDF di esempio
python modernsheet_cli.py --check src/examples/*.chs              # solo validazione
python chordsheet_cli.py convert --pdf examples-import/esempio_chordsheet_com.txt  # import chordsheet.com (fuori dall'app)
python chordsheet_cli.py convert https://www.chordsheet.com/song/ID/titolo --email EMAIL  # da URL: anche tonalità, BPM, metro
python chordsheet_cli.py account EMAIL -o cartella/ [--list]                      # brani di un account chordsheet.com
python chordpro_cli.py examples-import/esempio_accordi_sopra.txt [-o cartella/] [--chs]  # testo con accordi sopra → ChordPro
python ireal_cli.py examples-import/esempio_ireal.txt -o cartella/ [--list]       # link/playlist di iReal Pro
python tools/make_plugin.py mio_plugin.json [-o cartella/] [--check]              # plugin d'importazione: JSON → .zip (SPEC §9h)
flet run                                                    # app desktop (Flet 1.x)
node --test tools/report_worker/*.test.js                    # servizio delle segnalazioni (SPEC §8.2c)
tools/doctor.sh [--tests]                                   # verifica della macchina di sviluppo (sola lettura)
python tools/build_site.py                                  # sito modernsheet.app: site/ → docs/ (GitHub Pages)
```

Controllo visivo di un PDF (i test non vedono la grafica):
`pdftoppm -r 80 -png out/demo.pdf out/demo` e poi guarda le PNG.

## Architettura (tre strati, `src/modernsheet/`)

1. **Parser e modello** — `theory.py`, `model.py`, `musicxml.py`, `parser.py` → `formats/` (un parser per versione
   del formato, `formats/v1.py`, `formats/v2.py` corrente): `.chs` (+ MusicXML) → `Song`. Solo libreria standard.
2. **Impaginazione** — `layout.py`, `fonts.py`, `display.py`: `Song` → `DisplayList` (pagine di operazioni
   `line`, `rect`, `circle`, `path`, `text` in punti PDF, origine in basso a sinistra).
   **Non deve importare reportlab né flet.** Il testo si misura con `fonts.py` (fontTools; larghezze in
   1/1000 em arrotondate come reportlab, così PDF e schermo coincidono).
3. **Backend** — `pdf.py` (reportlab), `flet_view.py` (canvas Flet), `svg.py`, con `screen.py` che converte
   in coordinate schermo per Flet e SVG. I backend **riproducono** la DisplayList, non decidono nulla
   di impaginazione.

Vista Testo (`{view: lyrics}`, SPEC §4.9): `lyrics_view.py`, sottoclasse di `Layout` che disegna `Section.lines`. Testo con gli accordi sopra (`.txt`): `chords_over.py` → ChordPro (SPEC §9e, anche `chordpro_cli.py`). Importazione da ChordPro standard: `chordpro.py` (SPEC §9d; il `.chs` non estende ChordPro, si converte). Importazione da iReal Pro: `src/modernsheet/ireal.py` (link `irealb://` → `.chs`, SPEC §9c), usato dall'app e da `ireal_cli.py` + `tools/ireal_import/`. Importazione da chordsheet.com: `src/modernsheet/chordsheet_com.py` (testo → `.chs` e link pubblico senza login, SPEC §9), usato dall'app; finestra comune `src/import_dialog.py`. Fuori dall'app (non entra in `flet build`): `chordsheet_cli.py` + `tools/chordsheet_import/` (`account.py` login al sito, elenco e sorgenti dei brani; nessuna API, si leggono le pagine; password
mai salvata; login fuori dall'app dalla 0.49 per le regole degli store, SPEC §9).

Altro: `library.py` (cartella di brani per
l'app), `settings.py` (impostazioni dell'app), `syntax.py` (evidenziazione e completamento del `.chs`), `edits.py` (sfondo delle parti modificate e annulla/ripristina dell'editor) / `xml_syntax.py` (evidenziazione e indentazione dei MusicXML, in sola lettura), `sync.py` / `gdrive.py` (sincronizzazione
local-first della libreria, cartella o Google Drive), `blocks.py` (editor guidato: blocchi del `.chs` scritti da finestre di opzioni, SPEC §8.2), `notes_edit.py` (editor visuale delle note: modello e operazioni di un blocco `{start_of_notes}`, SPEC §2.12c; la finestra è `src/note_editor.py`), `chords_edit.py` (editor visuale degli accordi: righe di battute della sezione del cursore, riscritte solo se toccate, SPEC §8.2; la finestra è `src/chord_editor.py`), `midi.py` (blocco `{start_of_midi}`: comandi leggibili → messaggi MIDI, SPEC §2.12d) / `midi_out.py` (invio con le API
di sistema via ctypes, senza dipendenze: CoreMIDI macOS/iPad, WinMM, ALSA raw; SPEC §8.2b) / `midi_in.py` (lettura delle
note da una tastiera MIDI per l'editor delle note, stesse API; SPEC §2.12c) / `midi_map.py` (mapping eventi MIDI → azioni della
palette; la finestra è `src/midi_mapping.py`), `ui_icons.py` (icone Lucide dell'app, SVG in `src/assets/lucide/`:
mai icone Material, ogni pulsante a sola icona con tooltip, SPEC §8.2), `cli.py`,
`report.py` + `src/report_dialog.py` (segnalazioni di errore, SPEC §8.2c; servizio in `tools/report_worker/`, attivazione in `private/SEGNALAZIONI.md`),
`setlist.py` + `src/setlist_view.py` (setlist e modalità dal vivo, SPEC §8.2d), `keyfind.py` (tonalità e cambi di tonalità rilevati dagli accordi e discordanze con i `{key}` scritti, mostrati nell'editor; accordi fuori tonalità in rosso, SPEC §8.2e), `src/file_ops.py` (menu ⋮ di brani e cartelle), `src/full_view.py` (schermo intero: spostamento e zoom), `src/look_panel.py` (pannello *Aspetto*): parti di `main.App`,
`src/devlog.py` (log di sviluppo: con `flet run` o il debugger ogni avvio scrive `out/devlog/*.log`, eventi, azioni e testo degli editor visuali, errori; **per un bug segnalato da Mario leggi l'ultimo file**, SPEC §8.2f), `src/busy.py` (velo "Un momento…" automatico per ogni azione, SPEC §8.2: mai chiamarlo a mano),
`src/main.py` (app Flet: libreria + editor con anteprima + impostazioni),
font in `src/assets/fonts/` (condivisi da motore, PDF e app), esempi in `src/examples/` (nell'app: cartella
"Esempi" in sola lettura, mai copiata nella libreria, SPEC §8.2).

## Regole di lavoro

- **Una modifica completa** = codice + `SPEC.md` (sezione giusta e riga "Versione" in cima) + esempio che la
  mostri + test in `tests/` (un file per area: `test_engine.py` motore e impaginazione, `test_notes.py`, `test_tab.py`,
  `test_library.py`, `test_editor.py`, `test_importers.py`, `test_formats.py`, `test_sync.py`, `test_midi.py`, `test_setlist.py`, `test_busy.py`, `test_report.py`, `test_keyfind.py`, `test_docs.py`; aiuti comuni in `helpers.py`) + PDF di esempio rigenerati in `examples-pdf/` + **`ARCHITECTURE.md`** aggiornato se cambia la struttura
  (modulo nuovo, spostato o tolto; funzione, classe o metodo citato rinominato o tolto; nuova sezione `# ----` di
  `main.py`; nuovo meccanismo trasversale, file di dati o variabile d'ambiente; nuovo file di test). Prima di ogni commit
  rileggi le righe del documento che riguardano i file toccati. `tests/test_docs.py` fallisce se il documento non cita un
  modulo o un file di test, se cita simboli o metodi che non esistono più, o se la mappa di `main.py` non corrisponde
  alle sue sezioni. Se cambia qualcosa che
  l'utente vede, aggiorna anche la documentazione del sito (solo per gli utenti finali: i dettagli per sviluppatori vanno nel README o
  nel repository, SPEC §8.3c) (`site/it/` **e** `site/en/`) e rigenera `docs/` con
  `python tools/build_site.py`.
- Dopo ogni modifica grafica: rigenera i PDF coinvolti, **guardali** (PNG) e controlla anche le varianti
  `--theme clean`, `--bar-width fit` e una trasposizione (`-t 3`).
- Gli esempi devono leggersi **senza warning** (`--check`), è anche un test.
- Versione: aggiorna insieme `pyproject.toml`, `src/modernsheet/__init__.py` (`__version__`) e l'intestazione
  di `SPEC.md`.
- Commit piccoli, uno per funzionalità, messaggio in italiano.
- **`private/` non va mai su GitHub**: piano e stato della pubblicazione negli store, account, ID, materiali delle
  schede (`private/PUBBLICAZIONE.md`, `private/store/`) e il promemoria dei lavori decisi (`private/TODO.md`). Lo esclude `tools/publish_github.sh`; nulla di quanto riguarda
  la pubblicazione negli store va in SPEC, README, sito o altri file pubblicati.
- **Mai pubblicare `main`** (la cronologia di sviluppo resta locale): su GitHub va solo il ramo `github`, creato da
  `tools/publish_github.sh` (un commit per pubblicazione con i file di `main`, più l'etichetta `v<versione>`) e spinto con
  `git push origin github:main v<versione>`: l'etichetta fa compilare le app desktop (`.github/workflows/release.yml`).
  Se cambiano solo sito, documentazione o strumenti esterni (`*_cli.py`, `tools/`), niente release: `tools/publish_github.sh --no-release` e
  `git push origin github:main` (senza etichetta né voce del changelog, che confluiscono nella prossima release dell'app).
- A ogni pubblicazione aggiorna il **changelog** del sito (`site/it/changelog.md` e `site/en/changelog.md`): una voce per la
  versione pubblicata, che riassume tutte le versioni locali dalla pubblicazione precedente.

## Cose da sapere (decisioni già prese)

- Formato versionato: `{format: v1}` prima direttiva (assente = v1). Una modifica **distruttiva** della sintassi
  = nuovo `formats/vN.py` + `UPGRADES[N-1]` + `CURRENT = N`; le aggiunte restano nella versione corrente.
  Un parser già superato da un formato successivo non si modifica più (SPEC §2.14).

- Tema predefinito `realbook`: font MS Hand / MS Hand Script (Petaluma di Steinberg convertito in TTF e **rinominato**: per la OFL un font convertito non può tenere il nome riservato; mai usare i nomi originali come nomi dei font, solo nei crediti). Font a scelta per stile (`{font}`, SPEC §4): `brush` (da MuseJazz), `engraved` (Leland + Edwin), `legible` (Hyperlegible Sans, incluso non modificato); `tools/make_fonts.py`, `src/assets/fonts/FONTLOG.txt`. Accordi in
  grassetto simulato (contorno ripassato), estensioni in apice, pentagramma e simboli in grigio,
  accordi e testo quasi neri.
- Box delle sezioni: colore pieno arrotondato, default `#0066CC`; `{section_colors: …}` per colori
  personalizzati; testo del box bianco o quasi nero in base al contrasto.
- Griglia `uniform` (default): tutte le battute larghe uguali, calcolate sulla riga più lunga; una battuta
  affollata occupa 2+ slot invece di rimpicciolire sotto `chord_fit_size`. Nessuna sovrapposizione.
- Durate in movimenti (quarti), minimo mezzo movimento; divisione in parti uguali per gli accordi senza
  durata; battuta senza accordi = continuazione (`%`). Formato v2 (dalla 0.68): al posto di un accordo i simboli `[_]`
  (non stampato) `[/]` `[%]`, con la loro durata come un accordo; stop = `[N.C.]` (in v1 era `[/]`); niente colpi `[C,,]`.
- `|:` non crea mai una battuta vuota prima di sé; una volta (`{volta: N}`) si chiude a `:|`, a
  `{volta_end}` o a fine riga del sorgente; la 2ª volta va a capo, allineata a destra sotto la 1ª, solo
  battute (niente chiave/armatura); l'ultima volta chiude con doppia stanghetta.
- Battute notate (MusicXML o note scritte nel `.chs`, `{start_of_notes}`, SPEC §2.12b, modulo `notes.py`): sigle sopra il rigo e testo sotto, **una sola linea per riga**. Note scritte: alterazioni sempre esplicite, durate come figure (mantenute), ottava relativa con `@N` facoltativa.
  Nell'app i MusicXML non si modificano più (dalla 0.43): tab in sola lettura e pulsante che li converte in note nel `.chs`
  (`library.convert_musicxml`, riferimento lasciato come commento).
- Tablatura (SPEC §4.8b, `tab.py`): `{notation: staff|both|tab}` (opzione, brano, sezione); diteggiatura per programmazione dinamica,
  nota scritta = notazione per chitarra (corde a vuoto Mi3…Mi5 scritti), capotasto; default `staff` (i brani esistenti non cambiano).
  Correzioni: `{tab_position: N}`, `~N` (corda) sulle note, `{tuning}` (anche basso/ukulele), corda/tasto dal MusicXML.
- Intestazione solo in prima pagina, titolo a sinistra.
- Icona: disegno `MS icon.jpeg` → `python tools/make_icons.py` → `src/assets/icon*.png` e `src/assets/icons/` (+ `icon_background` in
  `pyproject.toml`); non modificare a mano le PNG generate (SPEC §8.3). `src/assets/manifest.json` dà nome e icona
  all'anteprima nell'app Flet del dispositivo (`flet run --ios`).
- Esempi: solo brani originali o di pubblico dominio (niente testi protetti da copyright). Sono un percorso a lezioni (dalla 0.68.1): `NNN_nome.chs` e titolo "NNN · Nome", dal più semplice al più completo, con un commento iniziale "Lezione N di M — …" che dice cosa aggiunge; una funzione nuova va nella lezione giusta (o in una nuova, rinumerando), e la cartella Esempi dell'app li mostra in ordine di numero.

## Stato e prossimi passi

- App Flet (libreria da cartella con vista a card, ricerca/ordinamento e indice dei brani + editor scuro a tab (.chs + MusicXML citati in sola lettura, convertibili in note) con evidenziazione/completamento e anteprima dal vivo + impostazioni)
  funzionante su desktop; **mai provata su
  iPad/Android**: da verificare accesso alla cartella dei brani, posizione verticale dei testi, pedaliera Bluetooth, MusicXML dei file importati sul dispositivo (arrivano senza la loro cartella: non si possono copiare).
- Sincronizzazione (SPEC §8.3b): fase 1 (motore local-first + provider cartella) e fase 2 (Google Drive, `gdrive.py`,
  device flow + `drive.file`) fatte e provate con un vero account Google (credenziali in `src/google_client.json`,
  fuori da git; app Google pubblicata senza logo, il logo richiede la verifica del brand). Poi eventualmente iCloud nativo.
- Pubblicazione negli store (App Store, Google Play, Mac con Developer ID): piano, account, stato e materiali in
  `private/` (vedi le regole di lavoro); la parte tecnica (modalità store, `.zip`) è in SPEC §8.6.
- `flet build macos` provato e funzionante (servono Xcode completo e CocoaPods). Identificativo app `app.modernsheet`.
- Pubblicazione: licenza GPL-3.0, sito https://modernsheet.app (GitHub Pages da `docs/`, sorgenti in `site/`,
  italiano e inglese), test su GitHub Actions. Repository https://github.com/supermariolabs/modernsheet.
- Segni di navigazione (`{segno}` `{coda}` `{to_coda}` `{fine}` `{dc}` `{ds}`) e righe `{text}`: SPEC §2.8b.
- Segni ritmici e accordi opzionali dentro le parentesi dell'accordo (`[<(C)~,, fermata]`): SPEC §2.4b.
- Annotazioni sugli accordi `[A "1°"]` (SPEC §2.4b). Importazione da chordsheet.com provata su 234 brani reali
  dell'utente: 230 puliti (gli altri 4 hanno problemi nel sorgente originale).
- Candidati: salto pagina, pause puntate (`r2.`); 
  richiami compatti e mappa del brano; setlist; anacrusi; casse di volta e repeat più complessi; strofe
  multiple sotto un ritornello. Elenco completo in `SPEC.md` §10.
