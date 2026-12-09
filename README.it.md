<p align="center">
  <img src="docs/assets/img/logo.png" alt="Modern Sheet" width="96">
</p>

<p align="center"><a href="README.md">English</a> · <b>Italiano</b></p>

<h1 align="center">Modern Sheet</h1>

<p align="center">
  <b>Lead sheet in stile Fake Book, da un semplice file di testo.</b><br>
  Libreria di brani · editor con anteprima dal vivo · PDF · sincronizzazione con Google Drive
</p>

<p align="center">
  <a href="https://modernsheet.app">modernsheet.app</a> ·
  <a href="https://modernsheet.app/it/guida/">Guida</a> ·
  <a href="https://modernsheet.app/it/formato/">Il formato .chs</a>
</p>

<p align="center">
  <a href="https://github.com/supermariolabs/modernsheet/actions/workflows/tests.yml"><img src="https://github.com/supermariolabs/modernsheet/actions/workflows/tests.yml/badge.svg" alt="Test"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licenza-GPL--3.0-blue" alt="Licenza GPL-3.0"></a>
  <img src="https://img.shields.io/badge/python-3.10%2B-blue" alt="Python 3.10+">
</p>

<p align="center">
  <img src="docs/assets/img/app-editor-it.jpg" alt="L'editor di Modern Sheet: sorgente a sinistra, spartito aggiornato dal vivo a destra" width="860">
</p>

Scrivi gli accordi in un formato di testo leggibile (`.chs`) e Modern Sheet li impagina come in un Fake Book: pentagramma, sigle con le estensioni in apice, box colorati per le sezioni, ritornelli, case di volta, segni, testo cantato. Sullo schermo, mentre scrivi, e in PDF.

## Funzionalità

**Il formato `.chs`**
- Testo semplice: accordi tra parentesi quadre, stanghette, sezioni, testo cantato; si scrive con qualunque editor.
- Durate in movimenti, battute con o senza stanghette, continuazioni (`%`), stop.
- Ritornelli (`x3`), case di volta 1/2/3, Segno, Coda, To Coda, D.C./D.S. al Fine, richiami di sezioni già scritte con **trasposizione automatica**.
- Cambi di tonalità (con bequadri di cortesia e nome della nuova tonalità) e di metro, anche a metà riga.
- Segni ritmici (anticipi, legature, barre ritmiche, corona, rombo), accordi opzionali, annotazioni, righe di testo.
- **Tablatura per chitarra** delle parti notate, sotto il pentagramma o al suo posto, con corda e tasto scelti dall'app.
- **Note vere** per intro, riff e temi, nella stessa pagina delle sigle: **scritte direttamente nel `.chs`** (`| [Gm7] G8 Bb D F [C7] A G E C |`) oppure da MusicXML.
- **Comandi MIDI** inviati all'apertura del brano (suoni, banchi, controller, SysEx), per preparare tastiere ed expander sul palco.
- Formato versionato (`{format: v1}`): i file di oggi resteranno leggibili.

**L'impaginazione**
- Tema **Fake Book** (scritto a mano, o pennarello jazz) o **Clean** (moderno, classico da partitura o ad alta leggibilità); griglia uniforme delle battute, senza sovrapposizioni.
- Trasposizione, sigle standard o jazz (Δ, –, ø, °), colori per tipo di sezione.
- Lo stesso motore produce lo schermo dell'app e il PDF: quello che vedi è quello che stampi.

**L'app** (Flet: macOS, Windows, Linux e Android; iPad e iPhone in beta)
- **Link di riferimento** nel brano (`{link: …}`: un video, una registrazione), da aprire con un tocco e, se vuoi, anche nel PDF.
- Libreria con card, gruppi A–Z, ordinamenti, cartelle (con rinomina), ricerca con `A*`, `*testo*`, `#tag`, `&`, `|`.
- **Setlist** per suonare dal vivo: ordine dei brani, tonalità della serata, data e note, e il prossimo brano sempre in vista.
- Modalità vista, schermo intero per pagina (si gira con un tocco, la tastiera o la pedaliera) o continuo (si scorre, con lo zoom), a pagina intera o in larghezza.
- **Vista Testo**: le parole con gli accordi sopra, senza pentagramma, anche in due colonne o senza accordi per chi canta.
- Editor scuro con evidenziazione, parti modificate in verde fino al salvataggio, annulla/ripristina, suggerimenti delle direttive, schede per i MusicXML in sola lettura (con conversione in note nel `.chs`), anteprima dal vivo con il blocco del cursore incorniciato.
- **Tonalità rilevata dagli accordi**, con i cambi di tonalità: nell'editor accanto al sorgente, con le discordanze da quella scritta e gli accordi fuori tonalità in rosso; un tocco la scrive nei brani che non ce l'hanno.
- Editor guidato (menu *Inserisci*) ed editor visuali per modificare **accordi e note direttamente sullo spartito**; le note si possono suonare su una **tastiera MIDI**, con pad e pulsanti assegnati a durate, accordi e comandi di modifica (MIDI learn).
- Dimensioni di pentagramma, accordi, testo e annotazioni regolabili, per tutti i brani o per un singolo brano.
- Sincronizzazione **local-first** con Google Drive o con una cartella (iCloud, Dropbox…): funziona offline, non perde nulla.
- Importazione di file `.chs`, **ChordPro** e **testo con gli accordi sopra** (`.txt`, anche con gli accordi in Do Re Mi; a riga di comando con `chordpro_cli.py`), e di brani e playlist di **iReal Pro** (link `irealb://` o pagina HTML esportata; anche a riga di comando con `ireal_cli.py`); brani di **chordsheet.com** da un file di testo o da un link pubblico (tutto l'account con lo strumento a riga di comando `chordsheet_cli.py`).
- Interfaccia in italiano e inglese.

<p align="center">
  <img src="docs/assets/img/sheet-blues-con-melodia.png" alt="Un blues con l'intro in notazione da MusicXML" width="420">
  <img src="docs/assets/img/app-library-it.jpg" alt="La libreria con le card dei brani" width="420">
</p>

## Un esempio

```
{format: v1}
{title: Il mio brano}
{key: G}
{time: 4/4}

{start_of_verse: Strofa}
| [G]Prima riga | [Em7]del testo | [C]e degli [D7]accordi | [G] |
{end_of_verse}

{start_of_chorus: Ritornello}
|: [C] | [D] | [Bm7] | [Em7] :|
{end_of_chorus}
```

Il riferimento completo è su [modernsheet.app/it/formato](https://modernsheet.app/it/formato/); gli esempi in [`src/examples/`](src/examples/) sono un percorso di 27 lezioni, da `001_primi_accordi.chs` a `027_bozza_da_chordsheet.chs`, che mostrano tutte le funzioni, con i PDF in [`examples-pdf/`](examples-pdf/).

## Avvio rapido

Serve **Python 3.10** o successivo.

```
git clone https://github.com/supermariolabs/modernsheet.git
cd modernsheet
python3 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
tools/doctor.sh        # facoltativo: dice cosa manca sulla macchina
flet run                           # l'app desktop
```

Oppure scarica l'app già pronta per macOS, Windows o Linux dalla pagina **[Download](https://modernsheet.app/it/download/)**.

Dalla riga di comando:

```
python modernsheet_cli.py src/examples/025_tutto_insieme.chs -o out/          # PDF di un brano
python modernsheet_cli.py src/examples/*.chs --theme clean -t 3  # tema Clean, trasposto di 3 semitoni
python modernsheet_cli.py --check src/examples/*.chs             # solo controllo
python chordsheet_cli.py convert --pdf brano.txt                 # da un testo di chordsheet.com
python chordsheet_cli.py account EMAIL -o cartella/              # dal tuo account chordsheet.com
python ireal_cli.py "irealb://…" -o cartella/                    # da un link o una playlist di iReal Pro
python modernsheet_cli.py --help
```

App compilate (`flet build`):

```
flet build macos      # serve Xcode completo e CocoaPods (brew install cocoapods)
flet build windows    # serve Visual Studio con gli strumenti C++
flet build linux
flet build ipa        # iPad/iPhone: Mac con Xcode e account Apple Developer
flet build apk        # Android
flet run --ios        # anteprima su iPad con l'app "Flet" dallo store (stessa rete Wi-Fi)
```

## Documentazione

| | |
|---|---|
| [Guida all'app](https://modernsheet.app/it/guida/) · [App guide](https://modernsheet.app/en/guide/) | installazione, libreria, editor, sincronizzazione |
| [Il formato .chs](https://modernsheet.app/it/formato/) · [The .chs format](https://modernsheet.app/en/format/) | riferimento della sintassi |
| [`tools/chordsheet_import/`](tools/chordsheet_import/README.md) | importare i brani di Chord Sheet Maker (chordsheet.com), strumento a riga di comando |
| [`tools/ireal_import/`](tools/ireal_import/README.md) | importare brani e playlist di iReal Pro (link `irealb://`), strumento a riga di comando |
| [`SPEC.md`](SPEC.md) | specifica completa: formato, regole di impaginazione, architettura, app (in italiano) |

## Struttura del progetto

```
src/modernsheet/      motore: parser → impaginazione (DisplayList) → backend PDF / Flet / SVG
src/main.py           app Flet: libreria, editor con anteprima, impostazioni
src/assets/           font (MS Hand, MS Brush, MS Engraved, MS Serif, Hyperlegible Sans, DejaVu, FreeSerif), icone dell'app, icone dell'interfaccia (lucide/)
src/examples/         brani di esempio (.chs + MusicXML)
examples-pdf/         PDF generati dagli esempi
modernsheet_cli.py    riga di comando
tests/                test di regressione (pytest)
tools/                make_icons.py (icone dell'app), build_site.py (sito)
site/  docs/          sorgenti del sito (Markdown, it/en) e sito generato per GitHub Pages
```

## Sviluppo

```
pytest                                   # test di regressione: devono passare sempre
python tools/build_site.py               # rigenera il sito in docs/ da site/
python tools/make_icons.py               # rigenera le icone da "MS icon.jpeg"
tools/publish_github.sh                  # prepara la pubblicazione sul ramo github
MODERNSHEET_LIBRARY=/una/cartella flet run   # app su una cartella di brani a scelta
```

In VS Code: *Python: Select Interpreter* → `.venv`; le configurazioni di avvio sono in `.vscode/launch.json`, i test nel pannello *Testing*. Le regole del progetto (spec e codice allineati, esempi, test, PDF rigenerati) sono in [`CLAUDE.md`](CLAUDE.md).

## Licenza

Modern Sheet è software libero, distribuito con la licenza **GNU General Public License v3.0 o successiva**: vedi [`LICENSE`](LICENSE).

I font inclusi hanno le loro licenze, in [`src/assets/fonts/`](src/assets/fonts/): MS Hand, MS Hand Script, MS Brush, MS Brush Text, MS Engraved e MS Serif, versioni convertite e rinominate di Petaluma (Steinberg), MuseJazz (Abraham Lee, Torsten Hämmerle), Leland ed Edwin (MuseScore), tutti SIL Open Font License (crediti e modifiche in `FONTLOG.txt`), Hyperlegible Sans (Matthew Stephens, SIL Open Font License), DejaVu (licenza Bitstream Vera/DejaVu), FreeSerif (GNU FreeFont, GPL con eccezione per i font). Le icone dell'interfaccia sono di [Lucide](https://lucide.dev) (licenza ISC, in [`src/assets/lucide/`](src/assets/lucide/)). Gli esempi sono brani originali o di pubblico dominio.
