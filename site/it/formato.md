---
title: Il formato .chs
slug: formato
nav: 4
other: format
description: Riferimento completo del formato .chs di Modern Sheet: intestazione, sezioni e colori, accordi e durate, battute, ritornelli, volte, segni, testo, note scritte nel brano, tablatura per chitarra, MusicXML.
---

# Il formato .chs

Un brano è un file di testo UTF-8 con estensione `.chs`. Contiene **direttive** tra parentesi graffe (`{title: …}`), **accordi** tra parentesi quadre (`[Am7]`), **stanghette** (`|`) e il **testo** cantato. Accanto agli esempi c'è lo spartito che Modern Sheet disegna per quel codice.

[TOC]

## Regole generali

- Le righe che iniziano con `#` sono **commenti** (anche se volevano essere testo: "#1 in classifica" si scrive `\#1 in classifica`, o dopo l'accordo); le righe vuote non contano.
- I caratteri che hanno un significato (`|` `[` `]` `{` `}` `"`, e `#` a inizio riga) si scrivono come testo con una barra rovesciata davanti: `| [C]lei \| lui |`, `[G]\[parlato\]`, `{c: Ritornello \{x2\}}`, `[A "\"forte\""]`, `\\` per la barra stessa.
- Il testo cantato sta nelle battute, dopo un accordo o una stanghetta: una riga di solo testo, senza accordi né stanghette, non ha una battuta a cui appartenere e dà un avviso. Per una riga di testo nello spartito c'è `{text: …}`.
- Nomi delle direttive e valori sono in **inglese**, come in ChordPro (`{title}`, `{key}`, `{bar_width: fit}`), più i termini musicali d'uso internazionale (`volta`, `fermata`, `segno`, `coda`, `fine`). I **tipi** e i **nomi** delle sezioni sono liberi, anche in italiano.
- Una direttiva è `{nome}` oppure `{nome: valore}`: può stare su una riga propria o **dentro** una riga di musica. I nomi delle direttive non distinguono maiuscole e minuscole, quelli degli accordi sì.
- La musica sta **dentro una sezione** (`{start_of_…}` … `{end_of_…}`); fuori, l'app ne apre una senza titolo e lo segnala.
- Il file non si "rompe" mai: ciò che non si capisce diventa un **avviso** (warning) con il numero di riga, mostrato sotto l'editor, e il resto si disegna comunque (vedi [Diagnostica](#diagnostica)).

## Un esempio

```{ .chs .render }
{format: v2}
{title: Il mio brano}
{artist: Io}
{key: G}
{time: 4/4}
{tempo: 96}

{start_of_verse: Strofa}
| [G]Prima riga | [Em7]del testo | [C]e degli [D7]accordi | [G] |
{end_of_verse}

{start_of_chorus: Ritornello}
|: [C] | [D] | [Bm7] | [Em7] :|
{end_of_chorus}

{ref: Strofa}
```

## Intestazione

Le direttive in cima al file, prima della prima sezione, descrivono il brano e valgono per tutto il brano. Quelle che regolano l'impaginazione (`bar_width`, `notation`, `bars_per_line`) si possono scrivere anche più avanti: **fra due sezioni** valgono da lì in avanti, **dentro una sezione** solo per quella. Le altre (titolo, tempo, colori, accordatura…) vanno nell'intestazione: scritte più in basso danno un avviso.

| Direttiva | Esempio | Note |
|---|---|---|
| `format` | `{format: v2}` | Versione del formato, come prima direttiva (oggi v2). Se manca vale v1. |
| `title`, `subtitle` | `{title: Amazing Grace}` | Titolo (in alto a sinistra) e sottotitolo. |
| `artist`, `composer` | `{artist: Traditional}` | Mostrati sotto il titolo. |
| `key` | `{key: F#m}` | Tonalità: `C D E F G A B`, con `#` o `b`, e `m` per il minore (`Bb`, `Ebm`). Prima della musica è la tonalità del brano (senza, il brano si legge in Do e ha un warning; le importazioni scrivono quella rilevata dagli accordi); dopo le prime battute è un **cambio di tonalità**. |
| `time` | `{time: 3/4}` | Metro. Prima della musica è quello del brano (senza: 4/4); dopo le prime battute è un **cambio di metro**. |
| `tempo` | `{tempo: 96}` | BPM, mostrato come ♩ = 96. |
| `capo` | `{capo: 2}` | Capotasto: mostrato in intestazione; nella [tablatura](#tablatura-per-chitarra) i tasti si contano dal capotasto. |
| `tags` | `{tags: jazz, ballad}` | Etichette per la libreria (ricerca con `#jazz`); più righe si sommano. Non stampate. |
| `theme`, `font`, `chord_symbols`, `note_names`, `page_fit` | `{theme: clean}` | Come si mostra il brano: stile (`realbook`, `clean`, `grid`), font dello stile (`hand` o `brush` per il Fake Book, `sans`, `engraved` o `legible` per il Clean), sigle (`text`, `jazz`), nomi delle note (`letters`, `italian`); `page_fit` (`one`, `two`) delle versioni fino alla 0.68.0 si legge ancora. Nell'app li scrive *Aspetto › Salva nel brano*. |
| `bar_width` | `{bar_width: fit}` | `uniform` (battute uguali, la *Griglia* dell'app) o `fit` (*Riempi*). Vedi [Impaginazione](#impaginazione). |
| `bars_per_line` | `{bars_per_line: 6}` | Battute per riga. Vedi [Impaginazione](#impaginazione). |
| `row_spacing` | `{row_spacing: wide}` | Spazio fra le righe: `compact`, `normal`, `wide`, `extra` o una percentuale fra 50% e 300% (`120%`). |
| `view` | `{view: lyrics}` | Come si apre il brano: `lyrics`, testo con gli accordi sopra (ammette righe di sole parole), `chords`, solo la griglia degli accordi (senza note né testo), o `lead`, lo spartito. In vista Testo lo stile di base è Clean con il font Legible, se il brano non dice il suo `{theme}` o `{font}` |
| `chords` | `{chords: hide}` | Vista Testo senza accordi, con le parole e le annotazioni: per chi canta |
| `columns` | `{columns: 2}` | Due colonne: nella vista Testo il testo scorre nella colonna sinistra e poi nella destra, nello spartito due pagine affiancate sul foglio |
| `orientation` | `{orientation: landscape}` | La pagina orizzontale (`landscape`) o verticale (`portrait`, predefinita), in entrambe le viste |
| `pdf_notes` | `{pdf_notes: hide}` | Le note scritte sopra un PDF esterno (evidenziatore, testo, a mano, cancellino) si vedono (`show`, predefinito) o restano nascoste (`hide`); nell'app *Aspetto › Pagina › Note sul PDF* |
| `key_check` | `{key_check: off}` | Niente controllo della tonalità nell'editor: nell'intestazione per tutto il brano, prima di una riga per la discordanza che comincia lì (la scrive la ✕ della discordanza) |
| `link` | `{link: https://youtu.be/… \| Versione live $pdf}` | Un link di riferimento del brano (un video, una registrazione): nell'app è un pulsante sopra lo spartito che lo apre nel browser; con un nome dopo `\|` mostra quello al posto dell'indirizzo; con `$pdf` compare anche nel PDF, sotto il titolo, cliccabile. Se ne possono mettere più d'uno |
| `staff_size` `chord_size` `lyric_size` `note_size` | `{chord_size: 120%}` | Dimensioni di questo brano, in percentuale (50%–200%): pentagramma e note, sigle, testo, annotazioni e righe `{text}`. Valgono sopra le impostazioni dell'app; nell'app le scrive *Aspetto › Salva nel brano*. |
| `label_colors`, `section_colors` | `{label_colors: by_type}` | Colori dei box delle sezioni. Vedi [Colori delle sezioni](#colori-delle-sezioni). |
| `notation`, `tuning`, `tab_position` | `{notation: both}` | Pentagramma e/o tablatura per le battute con le note. Vedi [Tablatura](#tablatura-per-chitarra). |
| `created`, `modified` | | Date di creazione e di ultimo salvataggio: le scrive l'app, non serve toccarle. |
| `ext` | `{ext: Idea.draft.txt}` | Il **file esterno** (`.txt` o `.pdf`) in cui il brano è scritto per ora, accanto al brano: si vede prima delle sezioni, nell'anteprima, a schermo intero e nel PDF, sotto l'intestazione; le sezioni del `.chs`, se ci sono, cominciano dalla pagina dopo, con il nastro «Bozza». Nella libreria un riquadro dice il tipo del file (PDF, ChordPro, ChordSheet, TXT). La creano *Importa* (con la casella *File esterno*) e *Inserisci › File esterno*; `{draft: …}`, il nome di prima, funziona ancora (anche con il `$tmp=` che aveva). Vedi [File esterno](#file-esterno). |
| `comment` (o `c`) | `{c: Solo chitarra}` | Riga di testo **stampata**, come `{text}` (e come in ChordPro). Per una nota che non va stampata: una riga che inizia con `#`. |

## File esterno

Capita di dover usare un brano prima di avere il tempo di scriverlo nel `.chs`: per esempio un testo con gli accordi sopra scritto al volo, un file ChordPro, il sorgente di un brano di chordsheet.com o un PDF. `{ext: file.txt}` nell'intestazione (*ext* sta per *external*, esterno) lo mostra così com'è, in carattere a spaziatura fissa (le colonne restano allineate), sotto l'intestazione del brano (titolo, tonalità, tempo… quelli scritti nel `.chs`). Nella libreria un'etichetta rossa dice il tipo del file (nella scheda è la prima accanto ai tag, nell'elenco sta prima del titolo): **PDF**, **ChordPro**, **ChordSheet** o **TXT**.

Quando cominci a riscrivere il brano nel `.chs`, le sezioni vengono dopo il file, dalla pagina seguente, con il nastro **Bozza** in alto a destra: è la parte che stai riscrivendo. Quando il brano è scritto, togli la riga `{ext}`. I brani con la riga `{draft: …}`, il nome usato fino alla versione 0.106, funzionano allo stesso modo.

- **Importa** nella libreria, con la casella **File esterno** spuntata, crea un brano nuovo che è solo il file: il titolo viene dal file e il brano si apre nell'editor, per aggiungere il resto dell'intestazione.
- **Inserisci › File esterno** nell'editor aggiunge il file al brano aperto (o lo cambia).

In tutti e due i casi il file viene copiato accanto al brano come `nome.draft.txt` (o `nome.draft.pdf`), così si sincronizza e va nello `.zip` insieme al brano.

Quando trasponi il brano si spostano anche gli accordi del testo: quelli delle righe di soli accordi (anche dopo un'etichetta come `Intro:`), ciascuno sopra la sua sillaba e nella notazione in cui è scritto (`DO7+` diventa `RE7+`); le parole restano come sono.

Se il file è il **testo di un brano di chordsheet.com** (quello del campo *Chords*, lo stesso che accetta *Importa*), Modern Sheet lo riconosce da solo e lo disegna come una griglia di accordi nello stile **Griglia**, simile a come lo mostra chordsheet.com; si traspone con il brano. Anche il tuo brano può usare questo stile con `{theme: grid}`. In **Aspetto** valgono anche per la griglia le dimensioni di accordi e annotazioni, lo spazio fra le righe, le battute, le sigle e il font; le opzioni che sulla griglia non fanno nulla (pentagramma, testo, notazione); le sezioni si colorano come negli altri stili, con un colore o per tipo restano grigie.

Anche un **PDF** può essere il file esterno (`{ext: file.pdf}`, per esempio la foto di uno spartito salvata in PDF): ogni sua pagina occupa una pagina intera e le sezioni del `.chs` vengono dopo; un PDF resta com'è, anche quando trasponi. Le pagine le disegna il lettore PDF del sistema, su ogni piattaforma; su Linux serve Poppler, che i desktop GNOME e KDE hanno già (senza, al suo posto c'è una pagina che lo dice).

Sopra le pagine di un PDF puoi **evidenziare** come con un evidenziatore sulla carta: nell'app tocca **Note** sopra lo spartito, scegli colore e punta e trascina sul testo con il mouse o il dito. Ogni pennellata diventa una riga del brano, `{highlight: pagina colore punta x,y x,y …}` (punta e punti in millesimi della larghezza della pagina, dall'angolo in alto a sinistra; colori `yellow` `green` `blue` `cyan` `orange` `pink` `purple` o `#rrggbb`); ripassando sulle stesse parole l'inchiostro si somma, come sulla carta; per toglierla usa *Annulla* (e *Ripristina* per rimetterla) o cancella la riga. Nella sotto-palette **A mano** puoi **scrivere a mano** sulla pagina, con il pennino, il dito o il mouse: scegli l'inchiostro (blu, nero, rosso o grigio matita) e il tratto (da 1 a 3, con − e +); ogni tratto è una riga `{ink: pagina colore tratto x,y x,y …}`. Mentre usi uno strumento (evidenziatore, penna, scrittura a mano, gomma) la pagina non scorre, così il pennino o il dito non la spostano: per scorrere tocca la **mano** (*Scorri*), che è anche lo strumento scelto ogni volta che apri *Note*. Con la **gomma** (grandezza da 1 a 3) passi sopra pennellate, tratti scritti a mano e note della penna e li cancelli; dal suo menu puoi scegliere invece il **cancellino**, un pennarello bianco che copre anche lo spartito sotto (per esempio un accordo da riscrivere a penna): ogni suo tratto è una riga `{whiteout: pagina tratto x,y x,y …}`, e quello che scrivi dopo resta sopra. Nella sotto-palette **Testo** c'è la **penna**: scegli l'inchiostro (blu, nero, rosso o grigio matita) e la grandezza in punti (con − e +), tocca un punto della pagina e scrivi la nota direttamente lì, in scrittura a mano (tocca accanto per finire, e lo strumento diventa *Sposta*; tocca una nota per correggerla, svuotala per toglierla; mentre scrivi, inchiostro e grandezza cambiano quella nota; una cornice mostra la nota sotto il puntatore); con **Sposta** trascini una nota dove vuoi, e con un doppio clic la correggi: `{pen: pagina colore dimensione x,y "testo"}` (`\n` per andare a capo). Vedi la lezione `028_evidenziatore.chs`.

## Sezioni

```
{start_of_verse: Strofa 1}
| [C] | [F] |
{end_of_verse}
```

- Il tipo dopo `start_of_` è **libero** (`verse`, `chorus`, `bridge`, `intro`, `solo`, `outro`, `coda`…, anche in italiano: `strofa`, `ritornello`, `inciso`…); conta per i [colori per tipo](#colori-delle-sezioni).
- L'etichetta dopo i due punti è quella mostrata nel box; senza etichetta si mostra il tipo (`Verse`).
- Ogni sezione comincia su una nuova riga; le sezioni non si annidano (aprirne una prima di chiudere la precedente dà un avviso).

### Richiami

| Scrivi | Significato |
|---|---|
| `{ref: Strofa}` | ripete qui una sezione **già scritta più sopra** |
| `{ref: Ritornello x2}` | la ripete due volte (nel box: `x2`) |
| `{ref: chorus \| tutti insieme}` | con una nota accanto al box ("tutti insieme"); il nome di un richiamo comincia con **[R]** |
| `{ref: Strofa 1 = Strofa finale}` | mostrata con un **altro nome** (si combina: `{ref: Ritornello x2 = Finale \| tutti}`) |
| `{ref: Ritornello $volta 2}` | **un giro solo, dritto alla 2ª volta**: battute comuni e 2ª volta, senza ritornello né 1ª volta |
| `{ref: Strofa $once}` | **senza ritornelli**: ogni parte ripetuta una volta sola; dove ci sono volte, l'ultima (o quella scelta con `$volta N`) |
| `{ref: Ritornello x2 $short}` | **solo il box**, senza ristampare le battute (se la tonalità è cambiata, il box la indica) |

Le parole dopo l'etichetta (`x2`, `$volta 2`, `$once`, `$short`) vanno in qualsiasi ordine e si combinano con `= nome` e `| nota`; il `$` le distingue dalle parole del nome di una sezione: `{ref: Prima volta 2}` richiama la sezione "Prima volta 2". Se tutto il testo è il nome di una sezione, è quella, anche se il nome contiene `x2`, `=` o `|`. La sezione si cerca prima per etichetta (senza badare alle maiuscole), poi per tipo. Il richiamo conserva ritornelli, volte e cambi di metro della sezione e il suo colore (anche con un altro nome); i segni di navigazione e le righe `{text}` restano solo nell'originale. Se nel frattempo la tonalità è cambiata, il richiamo viene **trasposto automaticamente** nella nuova tonalità.

```{ .chs .render }
{key: G}
{start_of_chorus: Ritornello}
| [G] | [Em] | [C] | [D] |
{end_of_chorus}

{key: A}
{ref: Ritornello = Ritornello finale | un tono sopra}
```

```{ .chs .render }
{start_of_chorus: Ritornello}
|: [C] | [Am] |
{volta: 1} [F] | [G] :|
{volta: 2} [F] | [G7] [C] ||
{end_of_chorus}

{ref: Ritornello $volta 2 = Ultimo ritornello}
```

## Colori delle sezioni

Il nome di ogni sezione sta in un **box colorato**, per riconoscere la forma del brano a colpo d'occhio sul leggio. Se una sezione continua nella pagina seguente (o nella seconda colonna della vista Testo), lì il suo box si ripete come **← Ritornello**, per sapere dove si è. Il colore si sceglie così:

| Direttiva | Effetto |
|---|---|
| `{label_colors: theme}` | il blu di Modern Sheet per tutti i box (predefinito) |
| `{label_colors: #8B1E3F}` | un colore a scelta per tutti i box |
| `{label_colors: by_type}` | un colore per tipo di sezione (tabella sotto) |
| `{section_colors: intro=#7A5BC7, chorus=#C8463F}` | colori a scelta per singole sezioni; le altre seguono `label_colors` |

Con `by_type`:

| Tipi di sezione | Colore |
|---|---|
| `verse`, `strofa` | blu |
| `chorus`, `ritornello`, `refrain` | rosso |
| `bridge`, `inciso`, `prechorus` | verde acqua |
| `instrumental`, `solo`, `assolo`, `interlude`, `interludio` | ambra |
| `intro`, `outro`, `coda`, `ending`, `finale` e gli altri | ardesia |

In `section_colors` la chiave può essere l'**etichetta** di una sezione (`Ritornello`), il suo **tipo** (`chorus`) o uno dei gruppi della tabella (`verse`, `chorus`, `bridge`, `instrumental`, `frame`); vale la prima che corrisponde, in quest'ordine. I colori si scrivono come `#RRGGBB`; uno scritto male viene ignorato. Il testo del box è bianco, o quasi nero sui colori chiari, per restare leggibile. Se il brano non ha `label_colors`, l'interruttore *Colori per sezione* dell'app equivale a `by_type`.

```{ .chs .render }
{label_colors: by_type}
{section_colors: Assolo di sax=#ff9900}

{start_of_verse: Strofa}
| [C] | [Am] | [F] | [G7] |
{end_of_verse}

{start_of_chorus: Ritornello}
| [F] | [G] | [C] | [C] |
{end_of_chorus}

{start_of_solo: Assolo di sax}
| [Dm7] | [G7] | [C] | [C] |
{end_of_solo}
```

## Accordi e durate

- `[Am7]` un accordo: radice (`A`–`G` con `#` o `b`), qualità libera (`m`, `maj7`, `m7b5`, `7#9`, `sus4`, `dim7`, `6/9`…) e basso facoltativo dopo `/` (`[C/E]`). Nello spartito `b` e `#` diventano ♭ e ♯, e le scritture equivalenti si vedono tutte allo stesso modo: `Maj7`, `M7`, `Δ` come `maj7`; `-`, `min` come `m`; `ø` come `m7b5`; `°` come `dim`; `+` come `aug` (o tutte nei simboli jazz Δ – ø ° +, con l'opzione *Simboli jazz*).
- `[C:2]` dura 2 note del **denominatore del metro**: 2 quarti in 4/4 e 3/4, 2 ottavi in 6/8 e 7/8, 2 minime in 2/2 (`[C:3] [G:3]` divide a metà una battuta di 6/8). La durata minima è mezza unità (`[G:1.5]`, `[D:0.5]`).
- In una battuta, gli accordi senza durata si dividono il tempo che resta in parti uguali, arrotondate a mezza unità; l'ultimo prende il resto. In 4/4: `| [C] [G] |` = 2 + 2; `| [C] [G] [D] |` = 1,5 + 1,5 + 1; `| [C:3] [G] [D] |` = 3 + 0,5 + 0,5.
- Al posto di un accordo si possono scrivere tre **simboli**, con la loro durata come un accordo: `[/]` stampa una **barra**, `[%]` un **segno di ripetizione**, `[_]` **niente** (un movimento vuoto, che nell'editor visuale si sceglie e si sostituisce con un accordo). In tutti e tre l'accordo di prima continua: `| [C] [/] [/] [G] |` è *C / / G*, con il G sul quarto movimento; `[C:1] [_:1]` si stampa come `[C:2]`. Una battuta vuota o fatta di un solo `[%]` mostra il grande segno di ripetizione. **`[N.C.]`** è lo stop: nessun accordo, silenzio fino al seguente (anche con durata: `[N.C.:2]`).
- Una battuta **senza accordi** (`| |` o solo testo) continua l'accordo precedente e si vede come **%**.
- Il **testo** dopo un accordo è quello cantato su quell'accordo; il testo prima del primo accordo di una battuta va con il primo accordo.

### Battute

- **Con le stanghette**: `| [C] [G] | [Am] |`. Le battute vuote contano (`| [G] | |` sono due battute). Se le durate scritte superano la battuta c'è un avviso; se sono tutte scritte e non la riempiono, l'ultimo accordo si allunga.
- **Senza stanghette**: `[Gm7:2] [C7:2] [Am7:2] [D7:2] [F]` – ogni accordo dura la sua durata, o una battuta intera se non ce l'ha; le battute si riempiono in ordine e un accordo che supera la stanghetta prosegue nella battuta dopo (**%**).

### Segni dentro l'accordo

| Scrivi | Significato |
|---|---|
| `[(C)]` o `[C?]` | accordo **opzionale**, tra parentesi |
| `[<C]` / `[<<C]` | **anticipo** di un ottavo / di un sedicesimo |
| `[C~]` | **legatura** all'accordo seguente (anche sulla riga dopo) |
| `[C] [/] [/] [/]` | **barre**: un movimento ciascuna, come un accordo (nel formato v1 si scriveva `[C,,,]`) |
| `[C fermata]` | **corona** |
| `[C diamond]` o `[C <>]` | **rombo**: accordo tenuto, lasciar suonare |
| `[C7 $left=3,7 $right=9,b5]` | **voicing** per pianoforte: i gradi di ciascuna mano, [qui sotto](#voicing-per-pianoforte) |
| `[A "1°"]` | **annotazione** sopra l'accordo, evidenziata in giallo; `[% "ripeti"]` su una battuta ripetuta, `["---"]` un'annotazione da sola (anche nel testo cantato) |
| `==parole==` | **parole evidenziate** in giallo, come le annotazioni: nel testo cantato (anche su più sillabe e battute della stessa riga) e nelle righe `{text}` |

Si combinano tra loro e con la durata, in quest'ordine: anticipo, nome (eventualmente tra parentesi), `:durata`, `~` e virgole, poi le parole: `[<(G7):2~ fermata]`. Sono solo notazione: non spostano l'accordo nel tempo.

```{ .chs .render }
| [C,,,] | [<F~] [F] | [(G7)] [A "1°"] | [C diamond] [/] |
| [Dm7:3] [G7:1 fermata] | [C] | [% "ripeti"] | [C] |
```

### Voicing per pianoforte

`[C7 $left=3,7 $right=9,b5]` dice quali **gradi dell'accordo** suona ogni mano, separati da virgole: qui la sinistra
la terza e la settima, la destra la nona e la quinta bemolle. Nell'anteprima dell'app, passando con il mouse
sull'accordo (o toccandolo, su iPad e telefoni), compare sopra una piccola tastiera con i tasti della mano sinistra in
**arancione** e quelli della destra in **verde**. Sul foglio (e nel PDF) le tastiere ci sono con `{voicings: show}`
(quelle dei voicing scritti) o `{voicings: all}` (ogni accordo, la prima volta che compare), anche da *Aspetto ›
Accordi e note › Voicing*: stanno in una fascia sopra la riga; con `{voicings: hide}`, il predefinito, no. Un accordo **senza voicing** mostra le sue note
dalla tonica, con la sola mano destra (C7: C E G B♭).

- Un grado scritto senza alterazioni è quello **dell'accordo**: il 7 di C7 è B♭, quello di Cmaj7 è B, il 3 di Cm è E♭,
  il 9 di C7b9 è D♭; un grado che l'accordo non dice è quello della scala maggiore. `b` e `#` lo alterano: `b5`, `#11`, `b13`.
- Ogni mano **sale** nell'ordine scritto: la sinistra parte dall'ottava sotto il Do centrale, la destra sopra l'ultima
  nota della sinistra. Quindi `$left=7,3` mette la settima sotto la terza.
- La tastiera ha le ottave intere, da Do a Si, che servono; un puntino segna il Do centrale.
- Un tocco mostra la tastiera, un altro tocco sullo stesso accordo la nasconde. A schermo intero per pagine il tocco
  gira pagina, quindi lì la tastiera compare solo con il mouse.
- Il voicing segue la trasposizione, perché sono gradi e non note.

## Stanghette, ritornelli e volte

| Scrivi | Significato |
|---|---|
| `\|\|` | doppia stanghetta |
| `\|: … :\|` | ritornello (2 volte, senza scritte) |
| `:\| x3` | ritornello ripetuto 3 volte (`x3` sopra la fine) |
| `{volta: 1}` … `{volta: 2}` | case di volta (anche `{volta: 1, 2}`) |
| `{volta_end}` / `{volta_end: hook}` | chiusura della volta, aperta o con gancio |

`:|` chiude il ritornello quando è staccato dal testo (dopo uno spazio, un accordo o a inizio riga): in `| [C]Dico:| …` i due punti fanno parte del testo.

```{ .chs .render }
|: [Gm7] [C7] | [Am7] [D7] |
{volta: 1} [Gm7] [C7] | [F7] [D7] :|
{volta: 2} [Gm7] [C7] | [F7] ||
```

Una volta si chiude da sola al `:|` (con il gancio), all'apertura della volta seguente, con `{volta_end}` o a fine sezione; gli a capo del file non la chiudono, quindi una volta lunga può stare su più righe. La 2ª volta va a capo, allineata a destra sotto la 1ª, e l'ultima volta riceve la doppia stanghetta.

## Cambi di tonalità e di metro

`{key: …}` e `{time: …}` possono stare su una riga propria o subito dopo una stanghetta, e valgono dalla battuta seguente:

```{ .chs .render bar_width=fit }
| [G7]ultimo giro || {key: Db} [Db]modulazione | [Gb] |
| [Gm7] | {time: 2/4} [C7] | {time: 4/4} [F7] |
```

Al cambio di tonalità compaiono la doppia stanghetta, la nuova armatura (con i bequadri di cortesia) e, sotto il pentagramma, il nome della nuova tonalità; al cambio di metro, il nuovo metro. Dopo le prime battute sono sempre cambi, anche se il brano non ha tonalità e metro nell'intestazione.

## Impaginazione

Gli a capo del file **non** decidono gli a capo dello spartito: contano le battute per riga.

| Scrivi | Effetto |
|---|---|
| `{bars_per_line: 6}` dentro una sezione | 6 battute per riga in quella sezione |
| `{bars_per_line: 6}` fra due sezioni | 6 battute per riga da lì in avanti (lo stesso per `{bar_width}` e `{notation}`) |
| `{bars_per_line}` (senza valore) | torna al valore delle impostazioni (4) |

Se chiedi più battute di quante ne stanno nella pagina (per esempio 16 su un foglio verticale), Modern Sheet usa il numero più alto che ci sta, uguale in tutte le righe, e te lo dice con un avviso. In orizzontale o su due colonne ne stanno di più.
| `{br}` in una riga di battute | la battuta in cui compare comincia una nuova riga |
| `{br}` fra due sezioni senza battute (o `{ref: … $short}`) | il box che segue comincia una nuova riga, invece di stare accanto al precedente |
| `{bar_width: uniform}` | **Griglia**: battute tutte larghe uguali e allineate in colonna anche fra sezioni diverse; una battuta affollata occupa due posti invece di rimpicciolire le sigle |
| `{bar_width: fit}` | **Riempi**: ogni battuta larga quanto le serve (in proporzione ai movimenti); si va a capo solo quando le battute non ci stanno |
| `{row_spacing: wide}` | più spazio fra le righe (`compact`, `normal`, `wide`, `extra`, o `50%`–`300%`) |

`bar_width` e `bars_per_line` nell'intestazione valgono per il brano, fra due sezioni da lì in avanti, dentro una sezione solo per quella; nell'app le impostazioni e la barra sopra lo spartito danno il valore predefinito.

## Segni di navigazione

| Direttiva | Dove va | Resa |
|---|---|---|
| `{segno}` | inizio della battuta seguente | 𝄋 |
| `{coda}` | inizio della battuta seguente | ⊕ |
| `{to_coda}` | fine della battuta in cui è scritta | To Coda ⊕ |
| `{fine}` | fine della battuta | Fine, con doppia stanghetta |
| `{dc: al Fine}` | fine della battuta | D.C. al Fine |
| `{ds: al Coda}` | fine della battuta | D.S. al Coda |

```{ .chs .render }
{segno}
| [Am7] | [D7] {to_coda} | [G] | [G7] |
| [C] | [D7] {ds: al Coda} ||
```

Scritti su una riga propria, `{to_coda}`, `{fine}`, `{dc}` e `{ds}` vanno alla fine dell'ultima battuta scritta.

## Righe di testo

`{text: Prima volta solo chitarra}` su una riga propria, dentro una sezione, stampa una riga di testo nello spartito in quel punto: prima della musica, fra due righe (la riga seguente va a capo) o in fondo alla sezione.

```{ .chs .render }
{start_of_verse: Strofa}
{text: Prima volta solo chitarra}
| [Em] | [C] | [G] | [D] |
{text: Seconda volta tutti}
| [Em] | [C] | [D] | [D] |
{end_of_verse}
```

## Note scritte nel .chs

Le parti con le note (intro, riff, temi) si scrivono **direttamente nel brano**, in un blocco dentro una sezione:

```{ .chs .render bar_width=fit }
{start_of_intro: Intro}
{start_of_notes}
| [Gm7] G8 Bb D F [C7] A G E C | [Am7] C E G B [D7] F# E D16 C Bb A |
| [Gm7] G4. Bb8 [C7] E Db C Bb | [F7] A2- A4 R |
{end_of_notes}
{end_of_intro}
```

| Scrivi | Significa |
|---|---|
| `G` `Bb` `F#` `C##` `Ebb` | le note, come negli accordi (anche minuscole); **l'alterazione si scrive sempre**, anche se è in armatura (in Fa il si bemolle è `Bb`); `Bn` = bequadro voluto |
| `1` `2` `4` `8` `16` `32` `64` | la figura: semibreve, minima, semiminima, croma, semicroma, biscroma, semibiscroma; `.` o `..` per il punto. **Vale finché non cambia**: `G8 Bb D F` sono quattro crome (all'inizio del blocco: `4`) |
| ottava | ogni nota va alla più vicina alla precedente (entro una quarta); `'` la alza di un'ottava, `,` la abbassa (`''` due). La prima nota del blocco va vicino al si centrale del rigo |
| `C@5` | ottava fissa: do centrale = `C4`; le note dopo tornano relative da lì. Dopo `@N` la durata va dopo una barra: `C@5/2` |
| `R4` `R8.` `R*` | pausa; `R*` = pausa di battuta intera, in qualunque metro |
| `_4` `_2.` `_` | segnaposto: tiene il tempo come una pausa ma sullo spartito non si vede; può avere sopra un accordo o un'annotazione e sotto una sillaba |
| `F2- F4` | legatura di valore (anche alla battuta dopo e oltre l'a capo) |
| `3(F8 E D)` | terzina; in generale `N:M( … )` = N note nel tempo di M (`5:4(C16 D E F G)`) |
| `<C E G>2` | più note sullo stesso gambo, la durata dopo `>` |
| `A4~3` | solo per la tablatura: la nota sulla 3ª corda (1 = la più acuta); in `< >` dopo ogni nota |
| `[Gm7]` | l'accordo, subito prima della nota su cui cade (senza durata). Per cambiare accordo su una nota tenuta: `G2- [C7] G2` |

Ordine dentro una nota: nome, alterazione, ottava, durata, punto, legatura, corda (`F#'8.-~2`). Le note si separano con spazi.

- Le righe del blocco cominciano con una stanghetta e accettano tutto quello delle battute normali: `||`, `|: … :|`, `:| x3`, `{volta: 1}`, i segni di navigazione; `{key}` e `{time}` su riga propria cambiano tonalità e metro. Una battuta con soli accordi è una battuta normale.
- **Testo cantato**: una riga `w:` sotto la riga di note, una sillaba per nota (`w: Blues, blues del lu- ne- dì`). Una sillaba che finisce con `-` continua nella seguente; le pause e le note legate si saltano da sole; `_` salta una nota (la sillaba prima si prolunga); `|` passa alla battuta dopo.
- Le travature si fanno da sole (per movimento; in 4/4 quattro crome sulla stessa metà di battuta stanno sotto una sola travatura). Le alterazioni nello spartito sono ricalcolate rispetto all'armatura: `Bb` in Fa non disegna nessun bemolle.
- Avvisi utili quando si copia da uno spartito: battuta più lunga o più corta del metro, nota senza alterazione che l'armatura altererebbe (in Fa: `B` invece di `Bb`), legatura fra note diverse, gruppo irregolare non chiuso, sillabe in più.

Nell'app un riferimento `{musicxml: …}` si può convertire in note scritte così con un pulsante (vedi [Note da MusicXML](#note-da-musicxml)), e un blocco di note si può modificare **sul pentagramma** con l'editor delle note (pulsante *Note*, vedi la [guida all'app](/it/guida/)): l'app riscrive il blocco in questa sintassi.

## Tablatura per chitarra

Le battute con le note (scritte nel `.chs` o da MusicXML) si possono mostrare in tre modi, con la direttiva `notation`:

| Scrivi | Resa |
|---|---|
| `{notation: staff}` | solo pentagramma (predefinito) |
| `{notation: both}` | pentagramma e, sotto, la **tablatura**: il numero del tasto sulla corda, nella stessa colonna della nota |
| `{notation: tab}` | solo tablatura, al posto del pentagramma, con il **ritmo** disegnato sotto i numeri (gambi, travature, punti, pause) |

Nell'intestazione vale per il brano, dentro una sezione solo per quella; nell'app c'è anche un selettore sopra lo spartito (*Pentagramma / Entrambi / Tablatura*), che vince su tutto. Il ritmo non si scrive a parte: viene dalle note.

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
{start_of_outro: Finale}
{notation: tab}
{start_of_notes}
| [C] C@4/8 E G E [D] D F# A F# | [G] <G@3 B D G>1 ||
{end_of_notes}
{end_of_outro}
```

- **Corda e tasto** li sceglie l'app, per tutto il passaggio insieme: resta in una posizione comoda della mano, preferisce le corde a vuoto e i tasti bassi, evita i salti; le note sullo stesso gambo vanno su corde diverse a portata di mano. Una nota legata ripete il tasto tra parentesi: `(3)`.
- **Ottava**: le note sono lette come si scrivono per chitarra, che suona un'ottava sotto lo scritto: le corde a vuoto sono Mi3 La3 Re4 Sol4 Si4 Mi5 scritti (il Mi grave è `E@3`). Una nota fuori portata si sposta di ottava, con un avviso.
- **Capotasto**: con `{capo: 2}` i tasti si contano dal capotasto (0 = capotasto).
- **Correzioni a mano**, dove la scelta automatica non è quella voluta:
  - `{tab_position: 5}` tiene la mano attorno al 5° tasto (dal 4° al 9°) per le note che seguono, fino a fine sezione o al prossimo `{tab_position}`; `{tab_position: auto}` torna alla scelta automatica;
  - `~N` dopo una nota la mette sulla corda N (`A4~3`; 1 = la più acuta); se la nota non sta su quella corda, avviso e scelta automatica.
- **Accordature** con `{tuning: …}`: `standard`, `drop D`, `double drop D`, `DADGAD`, `open G`, `open D`, `open E`, `half step down`, `bass` (4 corde), `bass 5`, `ukulele`; oppure le corde a vuoto dalla più grave, `{tuning: D A D G B E}` (anche `DADGBE`). La tablatura ha tante linee quante corde e, con un'accordatura diversa dalla standard, mostra a inizio riga i nomi delle corde al posto di "TAB".
- Dai **MusicXML** delle parti per chitarra (per esempio esportati da MuseScore) si usano corda e tasto scritti nel file.

## Note da MusicXML

In alternativa alle note scritte nel brano, una parte preparata in un editor di partiture (MuseScore, Dorico, Sibelius…) ed esportata in **MusicXML** si richiama così:

```
{start_of_intro: Intro}
{musicxml: intro.musicxml}
{end_of_intro}
```

- `{musicxml: tema.musicxml | 3-6}` usa solo le misure dalla 3 alla 6 (`| 5`: solo la 5).
- Un file con **più parti** (strumenti): `{musicxml: brano.musicxml | part=2}` legge la seconda, `part="Voce"` quella che si chiama così; anche insieme alle misure: `| 3-6 part=2`. Senza `part=` si legge la prima e il brano avvisa che ce ne sono altre. Se la parte scelta non ha sigle, vengono da un'altra parte che le ha (vedi l'esempio *Due parti*). Il percorso è relativo alla cartella del brano; vanno bene `.musicxml`, `.xml` e `.mxl` (compresso).
- Si legge la **parte scelta** (o la prima), voce 1: note, pause, accordi, punti, legature, travature, terzine e gruppi irregolari, ritornelli, case di volta, sigle (tradotte negli accordi del `.chs`) e testo. Si ignorano le altre voci, abbellimenti, dinamiche, articolazioni e chiavi diverse da quella di violino.
- Ogni misura diventa una battuta del brano, trasposta e impaginata come le altre. Se il metro del file è diverso diventa un cambio di metro; la tonalità resta quella del brano (un'armatura diversa dà un avviso).
- Nell'app i MusicXML citati si vedono in una scheda accanto al brano, in sola lettura. Il pulsante **Converti in note nel brano** li trasforma in un blocco `{start_of_notes}`, molto più comodo da modificare, e lascia il riferimento come commento.

## Comandi MIDI

Un blocco `{start_of_midi}` … `{end_of_midi}` contiene i messaggi MIDI che l'app invia quando **apri il brano**, per preparare tastiere, expander e multieffetti: suono, banco, volume, effetti. Non si stampa sullo spartito; di solito sta nell'intestazione.

```
{start_of_midi}
channel 1          # canale dei comandi che seguono (1-16)
bank 0 3           # banco: MSB e, se serve, LSB (0-127)
program 12         # suono, numerato 1-128 come sugli strumenti
cc 7 100           # controller e valore: 7 volume, 91 riverbero…
program 49 ch 2    # canale solo per questa riga
wait 200           # pausa in millisecondi, per gli strumenti lenti
sysex F0 43 10 4C 00 00 7E 00 F7    # system exclusive, in esadecimale
raw B0 07 64       # qualsiasi messaggio, in esadecimale
port Expander      # da qui in poi alla porta chiamata "Expander"
program 49
port               # di nuovo il dispositivo predefinito
{end_of_midi}
```

- Un comando per riga, `#` per i commenti. Una riga sbagliata dà un avviso con il suo numero e si salta.
- Il dispositivo si sceglie nell'app in *Impostazioni › MIDI*; senza dispositivo non si invia nulla. Con più strumenti su porte diverse, nelle impostazioni dai un **nome** a ogni porta («Expander») e nel brano scrivi `port Expander`: su ogni computer o tablet lo stesso nome può indicare una porta diversa, così il brano funziona ovunque. Il pulsante **MIDI** sopra lo spartito invia di nuovo i messaggi.
- L'esempio *023 · Comandi MIDI* nella cartella degli esempi mostra un piano elettrico sulla tastiera e degli archi su un expander.

## Diagnostica

L'app non si ferma mai su un errore: mostra lo spartito con quello che riesce a leggere e, sotto l'editor, gli **avvisi** con il numero di riga (toccandoli si va alla riga). I casi segnalati:

- battuta più lunga del metro; durata non valida o non multipla di mezzo movimento;
- accordo non riconosciuto; direttiva sconosciuta o con un valore non valido (tonalità, metro, accordatura, `bar_width`, `notation`, `row_spacing`…);
- sezione non chiusa, `end_of_` senza `start_of_`, musica fuori da una sezione, battuta incompleta senza stanghette, riga di solo testo senza accordi né stanghette;
- `{ref}` a una sezione che non esiste o che viene dopo;
- nelle note scritte e nei MusicXML: i casi elencati nelle loro sezioni.

## Versioni del formato

`{format: v2}` dichiara la versione. Le aggiunte arrivano nella versione corrente senza cambiare il significato dei file esistenti; quando la sintassi cambia in modo incompatibile, l'app legge ancora i file vecchi e offre di aggiornarli. È successo con la **v2**: nella v1 `[/]` era lo stop (ora `[N.C.]`) e `[C,,,]` disegnava tre colpi nell'accordo (ora `[C] [/] [/] [/]`). I brani v1 si leggono come prima; *Aggiorna il formato*, sopra l'editor, li converte mantenendo il ritmo.

