---
title: Changelog
slug: changelog
nav: 6
other: changelog
description: La storia delle versioni di Modern Sheet pubblicate.
---

# Changelog

Le versioni di Modern Sheet pubblicate, dalla più recente. Le app da scaricare sono nella pagina
[Download](/it/download/); ogni versione con le app compilate ha la sua pagina di
[release su GitHub]({{repo}}/releases).

## 0.124.3 — 18 dicembre 2026 {#v0.124.3}

[Release su GitHub]({{repo}}/releases/tag/v0.124.3) · app per macOS, Windows, Linux e Android

- **L'app non si ferma mai per un errore**: se qualcosa non funziona compare un messaggio rosso in basso, con **Segnala**,
  e tutto il resto continua a rispondere, anche durante una serata. Prima un errore poteva bloccare la finestra fino al
  riavvio.
- **Cambi di tonalità nelle setlist**: ogni − / + lo dice per qualche secondo in basso, con **Annulla** e **Ok**; un clic
  arrivato due volte non sposta più la tonalità due volte. La «tonalità della serata» ora si chiama **tonalità in cui
  suoni**.
- **Setlist in conflitto**: se la sincronizzazione trova la stessa setlist cambiata su due dispositivi, la copia ha
  l'etichetta rossa **Conflitto** con dispositivo e ora, e ogni card dice quando è stata modificata.
- **Invio conferma** le finestre con un campo di testo (nuova cartella, nuova setlist, rinomina…).
- **Correzioni**: nel PDF della scaletta le righe piccole di un brano non si sovrappongono più; gli avvisi con un
  pulsante spariscono da soli.

## 0.123.3 — 17 dicembre 2026 {#v0.123.3}

[Release su GitHub]({{repo}}/releases/tag/v0.123.3) · app per macOS, Windows, Linux e Android

- **Tonalità della serata e spartito**: nelle setlist la tonalità in cui suoni un brano è separata da quella in cui lo
  leggi. − e + scelgono la tonalità della serata e lo spartito la segue; con *Sblocca trasposizione* (menu ⋮ della riga)
  una barra sopra l'anteprima sposta lo spartito da solo, e un badge sopra la tonalità dice la trasposizione da impostare
  sullo strumento (tonalità F letta in E: +1). Le tonalità delle setlist esistenti restano la tonalità della serata, e il
  brano non cambia mai. Dal vivo la striscia in alto mostra la tonalità e lo strumento.
- **Cosa stampare nella scaletta**: prima del PDF della scaletta o di quello completo una finestra fa scegliere i dati
  (artista, tonalità della serata, del brano e dello spartito, strumento, tempo, metro, nota per la serata) e ricorda le
  scelte.
- **Cartelle di setlist**: dentro *Setlist* si creano cartelle, anche una dentro l'altra; il menu ⋮ di una setlist la
  sposta in un'altra cartella o la duplica nella stessa, con il nome «Copia di…».

## 0.121.3 — 16 dicembre 2026 {#v0.121.3}

[Release su GitHub]({{repo}}/releases/tag/v0.121.3) · app per macOS, Windows, Linux e Android

- **Plugin d'importazione**: *Impostazioni › Plugin* installa, accende, spegne e rimuove dei plugin, piccoli file con le
  regole per leggere i brani dalle pagine di un sito (nessun codice). *Importa*, incollando un link, prova i plugin
  installati, oltre a iReal Pro e chordsheet.com. Il formato è nella guida; `tools/make_plugin.py` crea il `.zip` dal
  suo JSON.
- **PDF di Modern Sheet come file esterno**: con − e + si traspone, e al posto delle pagine fisse compare il brano che
  il PDF porta con sé, nella nuova tonalità. Tornando a 0 tornano le pagine.
- **Note sul PDF**: in *Aspetto › Pagina* si mostrano o si nascondono (`{pdf_notes}`); con il PDF trasposto sono
  nascoste di base, ma si possono mostrare. La palette *Note* è più compatta e su iPad sta su una riga.
- **Vista Testo**: di base stile Clean con il font Legible, se il brano non ne indica altri.
- **Libreria**: nelle schede artista, tonalità, metro e BPM ci sono sempre, con un segnaposto attenuato se mancano.
- **Apertura dei brani**: ogni brano si apre con lo spartito da solo, editor, *Note* e *Aspetto* chiusi.
- **Correzioni**: nell'editor ↑/↓ nei suggerimenti non spostano più il cursore; il brano importato da un PDF prende il
  nome dal titolo; la casella *File esterno* riparte non spuntata a ogni file.

## 0.117.2 — 15 dicembre 2026 {#v0.117.2}

[Release su GitHub]({{repo}}/releases/tag/v0.117.2) · app per macOS, Windows, Linux e Android

- **Note sopra un PDF esterno**: il pulsante **Note** sopra lo spartito apre una palette per annotare le pagine del PDF.
  Ogni segno diventa una riga del brano, si annulla e si ripristina.
  - **Scorri** (la mano, scelta all'apertura): la pagina scorre. Con gli altri strumenti la pagina sta ferma, così il
    pennino o il dito non la spostano.
  - **Evidenziatore** (`{highlight}`): colori e punta da 1 a 4; ripassando sulle stesse parole l'inchiostro si somma.
  - **Testo** (`{pen}`): la **penna** scrive la nota direttamente sulla pagina, in scrittura a mano, in blu, nero,
    rosso o grigio matita, con la grandezza in punti; **Sposta** trascina una nota, un doppio clic la riapre.
  - **A mano** (`{ink}`): scrivi e disegni con il pennino, il dito o il mouse, in tre tratti.
  - **Cancella**: la **gomma** toglie pennellate, tratti e note; il **cancellino** (`{whiteout}`) è un pennarello bianco
    che copre anche lo spartito sotto.
  - Colori in un menu a tendina, grandezze con − e +.
- **Il brano dentro il PDF**: il PDF di un brano porta con sé il suo `.chs`, allegato. Importandolo, Modern Sheet lo
  riapre come brano da modificare, con il tag `pdf`; come file esterno il brano prende titolo, artista, tonalità e tag,
  con il resto del sorgente commentato. Non vale per i brani con file esterni o MusicXML né per setlist e raccolte.
- **Importa**: una sola finestra per file e link, con la casella **File esterno** che copia il file così com'è invece
  di convertirlo.
- **File esterno**: la direttiva `{draft}` si chiama `{ext}` (la vecchia si legge ancora); nella libreria un'etichetta
  dice il tipo del file (PDF, ChordPro, ChordSheet, TXT); il nastro *Bozza* solo sulle sezioni scritte dopo; in
  *Aspetto* disattivate le opzioni che non fanno nulla.
- **Setlist**: *Condividi › PDF completo*, la scaletta e tutti i brani nelle tonalità della serata; trasposizione in
  semitoni; *Apri* porta il brano nella tonalità della serata.
- **Ricerca**: ogni risultato mostra la sua cartella, che un clic apre.
- **Desktop**: la finestra si riapre con la dimensione e la posizione dell'ultima volta.
- **Editor**: il completamento scrive solo il tag di apertura o di chiusura; la palette degli editor visuali è
  centrata sotto lo spartito.
- **Correzioni**: cancellata una ricerca senza risultati la libreria restava vuota; le righe delle schede sempre allo
  stesso posto; nello schermo intero pulsanti più visibili.

## 0.104.4 — 13 dicembre 2026 {#v0.104.4}

[Release su GitHub]({{repo}}/releases/tag/v0.104.4) · app per macOS, Windows, Linux e Android

- **Setlist**:
  - **Condividi**: il **PDF della scaletta** (tabella dei brani con artista e tonalità della serata, su due colonne
    quando sono tanti) e la **setlist con tutti i brani in un `.zip`** da passare a un altro musicista.
  - **Aggiungi break**: pause programmate fra i brani, con una nota; dal vivo si saltano ma la striscia in alto le
    ricorda, nel PDF della scaletta il set dopo un break riparte dalla colonna successiva.
  - La **nota per la serata** di un brano compare sopra il titolo del suo spartito, evidenziata come un'annotazione.
  - La riga selezionata si vede bene (colori invertiti); senza selezione i brani aggiunti vanno in fondo.
  - − e + della tonalità vanno avanti come la trasposizione del brano, da −5 a −6 e non a +6.
- **Testo evidenziato**: `==parole==` evidenzia parti del testo cantato e delle righe `{text}`.
- **Impaginazione**: un accordo lungo seguito da uno corto (`[F#m7] [_] [_] [G#m7]`) non fa più prendere alla battuta
  due spazi, così la riga tiene le sue battute.
- **Tonalità rilevata**: in un blues il I7 è la tonica (un blues in E non risulta più in A).
- **Ricerca**: parte dalla cartella aperta e scende nelle sottocartelle; nella cartella Setlist cerca fra le setlist.
- **Bozze**: *Importa come brano* usa la tonalità in cui stai guardando la bozza.
- **Esporta sorgente .chs** nel menu Esporta e condividi, anche su desktop.
- **Aspetto**: *Salva nel brano* diventa rosso quando ci sono modifiche in prova, così non sfugge.

## 0.100.3 — 11 dicembre 2026 {#v0.100.3}

[Release su GitHub]({{repo}}/releases/tag/v0.100.3) · app per macOS, Windows, Linux e Android

- **Tema chiaro o scuro**: in *Impostazioni › Generale › Aspetto dell'app* scegli chiaro, scuro o come il sistema
  (predefinito). Al primo avvio una finestra di benvenuto te lo chiede, mostrando subito l'effetto su tutta l'app.
  Gli spartiti restano su carta bianca.
- **Colori nuovi e coerenti** in tutta l'app: teal scuro come colore principale, teal per le setlist, blu per gli
  Esempi, rosa per errori, segnalazioni e bozze, arancione per le cartelle; sfondi sempre grigi e grigi più leggibili.
- **Colori per tipo di sezione** più chiari ed eleganti, con il testo sempre leggibile.
- **Setlist**: una colonna con la **tonalità effettiva** di ogni brano nella trasposizione della setlist (rilevata
  dagli accordi se il brano non la dice); fra − e + i semitoni.
- **Libreria**: le card di cartelle, Esempi e Setlist si aprono cliccando in qualunque punto.

## 0.95.1 — 10 dicembre 2026 {#v0.95.1}

[Release su GitHub]({{repo}}/releases/tag/v0.95.1) · app per macOS, Windows, Linux e Android

- **Bozza importabile come brano**: se il testo di una bozza è un sorgente di chordsheet.com o ha gli accordi sopra le
  parole, sopra lo spartito c'è **Importa come brano**: diventa un nuovo brano nella stessa cartella, la bozza resta.
- **Editor**: **Ctrl+Spazio** apre a mano i suggerimenti delle direttive, anche su una riga vuota o dopo le prime
  lettere di un nome; i suggerimenti sull'ultima riga non sono più tagliati.
- **Finestre di *Inserisci*** con l'aspetto della palette degli editor visuali: riquadri con titolo, pulsanti per le
  scelte brevi, menu per quelle lunghe, interruttori come pulsanti.
- **Sincronizzazione**: cancellare, rinominare o spostare durante una sincronizzazione la mette in pausa e la fa
  ripartire subito dopo, invece di aspettare a lungo e rinunciare; una cartella cancellata va subito nel cestino di
  Google Drive con una sola operazione, non file per file.

## 0.91.4 — 9 dicembre 2026 {#v0.91.4}

[Release su GitHub]({{repo}}/releases/tag/v0.91.4) · app per macOS, Windows, Linux e Android

- **Stile Griglia** (`{theme: grid}`, *Aspetto › Stile › Griglia*): le battute come celle di accordi, senza pentagramma,
  come in una chord chart. Titolo in maiuscolo e centrato, intestazione compatta con tonalità, tempo e metronomo su una
  riga, sezioni colorate come negli altri stili (un colore o per tipo), accordi grandi e righe vicine; le dimensioni e
  la spaziatura di *Aspetto* partono da lì.
- **Bozze da chordsheet.com**: una bozza con il testo di un brano di chordsheet.com (campo *Chords*) si disegna come
  griglia, con la stessa impaginazione del sito e i nostri font, e segue le opzioni di *Aspetto* che hanno senso (le
  altre sono disattivate). Le proprietà del brano scritte come commenti in cima al testo (`# Key: E Major`,
  `# Tags: …`) danno titolo, autore, tonalità, metro e tag, anche nell'importazione.
- **Trasposizione**: in su gli accordi prendono i diesis (C → C#), in giù i bemolli (D → Db), così si sceglie la
  grafia; anche nelle bozze di testo con gli accordi sopra, che ora si traspongono con il brano.
- **Annotazioni sopra accordi grandi**: con accordi o annotazioni ingranditi le annotazioni salgono sopra l'accordo
  invece di coprirlo.
- **Importa › Da file…** come prima voce del menu, con i formati accettati sotto.
- Correzioni: *Rinomina cartella* durante una sincronizzazione la ferma e rinomina subito; su desktop **Esc** in
  schermo intero fa uscire insieme finestra e app; la tonalità «E Minor (1 #)» di chordsheet.com si legge; nell'app
  Android le bozze in PDF si vedono. Le *Impostazioni* si aprono di nuovo: la scelta del font le bloccava con un errore.

## 0.84.0 — 9 dicembre 2026 {#v0.84.0}

[Release su GitHub]({{repo}}/releases/tag/v0.84.0) · app per macOS, Windows, Linux e Android

- **Bozze**: un brano da usare prima di avere il tempo di scriverlo. `{draft}` mette il nastro «Bozza» sulla sua scheda;
  `{draft: $tmp=file.txt}` mostra il file di testo così com'è (per esempio il testo con gli accordi sopra), sotto
  l'intestazione del brano e con il nastro sulle pagine, e anche un **PDF** (`$tmp=file.pdf`), con le sue pagine disegnate
  dal lettore PDF del sistema. Le sezioni del `.chs`, quando ci sono, vengono dopo. Si creano da *Importa › Bozza (.txt,
  .pdf)* nella libreria o da *Inserisci › Bozza* nell'editor; il file viene copiato accanto al brano
  ([formato](/it/formato/#bozza)). Nuova lezione *026 · Bozza* negli esempi.
- **Import da MusicXML con anteprima**: nella finestra scegli anche le **battute** da importare (dalla – alla) e vedi
  sotto come verranno, disegnate. Lo stesso da **Inserisci › Da MusicXML**, che mette le battute nel brano aperto: convertite
  in note del brano o lasciando il file con una riga `{musicxml}`.

## 0.80.0 — 9 dicembre 2026 {#v0.80.0}

[Release su GitHub]({{repo}}/releases/tag/v0.80.0) · app per macOS, Windows, Linux e Android

- **Voicing per pianoforte**: `[C7 $left=3,7 $right=9,b5]` dice quali gradi dell'accordo suona ogni mano. Nell'anteprima,
  passando con il mouse sull'accordo o toccandolo, compare una piccola tastiera con la sinistra in arancione e la destra
  in verde; un accordo senza voicing mostra le sue note dalla tonica. In *Aspetto › Accordi e note › Voicing* le tastiere
  si mettono anche sul foglio e nel PDF: *Mostra* quelle scritte, *Tutti* ogni accordo la prima volta che compare
  ([formato](/it/formato/#voicing-per-pianoforte)).
- **Un solo mapping MIDI per note e accordi**: i pulsanti in comune rispondono allo stesso pad nelle due palette, e si
  possono mappare anche quelli degli accordi (♯/♭, Basso, durate, simboli, segni).
- **Schermo intero, Pagina intera**: la pagina si mostra fino all'ultima sezione, senza lo spazio vuoto in fondo, così un
  brano corto si vede più grande.

## 0.75.1 — 9 dicembre 2026 {#v0.75.1}

[Release su GitHub]({{repo}}/releases/tag/v0.75.1) · app per macOS, Windows, Linux e Android

- **Tastiera di pianoforte nell'editor visuale**: note e accordi si scrivono con un'ottava di pianoforte, nella palette
  o dalla tastiera del computer (Z X C V B N M i tasti bianchi, S D G H J i neri). Le note hanno già la loro
  alterazione (il bequadro contro l'armatura compare da solo) e ↑ ↓ le spostano di un semitono. Sugli accordi un tasto
  dà la radice o, con *Basso* acceso, il basso; ♯/♭ scrive la radice con l'altro nome e ↑ ↓ trasportano l'accordo.
- **Palette riordinate**: note e accordi hanno la stessa struttura, una griglia senza buchi con la Tastiera a sinistra,
  *Modifica* uguale nelle due (‹ Battuta, ← → ⌫, Battuta ›, Duplica, `|:` `:|` `||`, ora anche sulle note) e i campi
  sempre nello stesso posto. Nuovi il doppio punto e il gruppo *Pausa* con pausa, pausa di battuta e segnaposto.
- **Segnaposto `_`** nelle note: tiene il tempo senza stampare nulla, una battuta nuova ne è piena (uno per movimento)
  e le note scritte ne prendono il posto; può avere sillaba, accordo e annotazione ([formato](/it/formato/)).
- **Editor più immediato**: i campi di sillaba, accordo e annotazione valgono mentre scrivi (resta solo la X per
  cancellarli); ↑ ↓ passano tra sillaba, nota e accordo; un gruppo irregolare scritto in una battuta nuova la lascia
  della sua durata.
- **Dimensione del testo dell'editor**: pulsanti − e + a destra nella barra sopra il sorgente.
- **Pannello Aspetto**: il testo dei pulsanti è centrato.

## 0.72.4 — 9 dicembre 2026 {#v0.72.4}

[Release su GitHub]({{repo}}/releases/tag/v0.72.4) · app per macOS, Windows, Linux e Android

- **Pannello Aspetto più compatto**: ogni opzione è un riquadro con i pulsanti come la palette dell'editor visuale, e i
  riquadri si affiancano: su un tablet in orizzontale ogni scheda sta in una riga.
- **Battute per riga oltre la pagina**: se chiedi più battute di quante ne stanno (per esempio 16 su un foglio verticale),
  Modern Sheet usa il numero più alto che ci sta, uguale in tutte le righe, con un avviso; prima le righe venivano
  irregolari e le colonne disallineate ([formato](/it/formato/#impaginazione)).
- **Schermo intero su telefoni e tablet**: la barra in alto e il pulsante delle segnalazioni stanno dentro le barre di
  sistema invece di finirci sotto, e su uno schermo stretto la barra va a capo. Il pulsante per uscire è ora solo
  un'icona, così la barra occupa meno spazio.

## 0.72.0 — 7 dicembre 2026 {#v0.72.0}

[Release su GitHub]({{repo}}/releases/tag/v0.72.0) · app per macOS, Windows, Linux e Android

- **Esportazione in MusicXML**: *Esporta in MusicXML* nel menu *Esporta e condividi* del brano scrive il brano, trasposto
  come lo vedi, in un file da aprire in MuseScore, Dorico, Sibelius o Finale: accordi sopra barre ritmiche, note dove le
  hai scritte, testo, ritornelli, volte e segni ([guida](/it/guida/#leditor)).
- **Importazione da MusicXML**: *Importa › Da MusicXML* trasforma un lead sheet in un brano nuovo. Gli accordi si prendono
  da soli dalla parte che li contiene; in una tendina scegli da quale parte prendere le note, oppure *Nessuna* per i soli
  accordi. Sezioni, ritornelli, volte, segni, tonalità e tempo vengono dal file ([guida](/it/guida/#importare-brani)).
- **Vista Accordi**: in *Aspetto › Pagina › Vista*, accanto a *Spartito* e *Testo*, il brano come griglia di accordi,
  senza note né testo; `{view: chords}` lo fa aprire così ([guida](/it/guida/#leggere-un-brano)).
- L'editor visuale delle note accetta anche una riga che comincia con la sua volta (`{volta: 2} [D]R* | …`).

## 0.69.0 — 7 dicembre 2026 {#v0.69.0}

[Release su GitHub]({{repo}}/releases/tag/v0.69.0) · app per macOS, Windows, Linux e Android

- **Cambio pagina da MIDI**: una pedaliera, un pad o un pulsante MIDI gira le pagine come le frecce, nella modalità dello
  schermo intero scelta e anche dal vivo nelle setlist. Si imposta in *Impostazioni › MIDI › Cambio pagina*: scegli il
  dispositivo, tocca *Impara* e premi il pedale ([guida](/it/guida/#comandi-midi)).
- **Mapping della tastiera** allineato all'editor visuale: i gruppi nell'ordine della palette, e sulle righe di accordi
  frecce e annulla mappati funzionano ancora.
- Guida con le schermate nuove: editor visuale su accordi e note, schermo intero.

## 0.68.1 — 7 dicembre 2026 {#v0.68.1}

[Release su GitHub]({{repo}}/releases/tag/v0.68.1) · app per macOS, Windows, Linux e Android

**Schermo intero** ([guida](/it/guida/#leggere-un-brano))
- Due modalità: **Pagina**, che si gira con frecce, pedaliera, ‹ › o un tocco (metà alta indietro, metà bassa avanti),
  senza scorrimento né zoom; **Continua**, da scorrere, con lo zoom − % +.
- Ognuna con **Pagina intera** o **Larghezza**; per pagina a larghezza si va avanti a porzioni, tagliate sempre fra una
  riga di battute e l'altra. Si scelgono nella barra in alto, ora semitrasparente, e nelle Impostazioni.
- Le stesse scelte valgono **dal vivo nelle setlist**, dalla striscia in alto ([guida](/it/guida/#setlist-suonare-dal-vivo)).

**Aspetto**
- *Pagina* ha due opzioni per spartito e testo: **Colonne** (una o due) e **Pagina** verticale o orizzontale
  (`{orientation: landscape}`). *Una pagina* non c'è più.

**Modificare sullo spartito** ([guida](/it/guida/#modificare-sullo-spartito))
- Non più sperimentale. Interruttore **/ Basso**, qualità dell'accordo da un menu, palette e campi tutti dello stesso
  aspetto, finestra larga quanto lo schermo.
- Le frecce scorrono tutte le battute della sezione, passando fra accordi e note e da una pagina all'altra.
- **Sillabe una dopo l'altra**: tocca una sillaba e scrivi, Spazio o → per la seguente; il riquadro mostra dove sei.

**Note e MusicXML**
- La **semibiscroma** (`64`); la biscroma da sola ora ha le sue codette.
- MusicXML con **più parti**: `| part=2` o `part="Voce"`, sigle prese da un'altra parte se mancano
  ([formato](/it/formato/#note-da-musicxml)).

**Esempi**
- Sono un **percorso in 25 lezioni**, da *001 · Primi accordi* a *025 · Tutto insieme*, mostrate in ordine.

**Libreria**
- Le card degli ordinamenti senza gruppi non hanno più strisce vuote.

## 0.68.0 — 7 dicembre 2026 {#v0.68.0}

[Release su GitHub]({{repo}}/releases/tag/v0.68.0) · app per macOS, Windows, Linux e Android

**Modificare sullo spartito**
- Un solo **editor visuale per la sezione**: tocca un accordo per modificare gli accordi, una nota per le note, un
  accordo sopra una nota per quell'accordo; annulla e *Applica* comuni ([guida](/it/guida/#modificare-sullo-spartito)).
- Una sola **palette degli accordi**, uguale sulle righe di accordi e sopra le note, con *Modifica* per primo come nella
  palette delle note: i pulsanti che lì non servono sono spenti.
- Una radice cambia l'accordo scelto (tiene qualità e basso); **Spazio** aggiunge un posto vuoto da trasformare in
  accordo, sulle note va alla nota seguente con un accordo vuoto da riempire.
- Le frecce muovono solo la selezione sullo spartito; con una nota scelta si cambia pagina.
- Campi *Sillaba* e *Annotazione* con un pulsante ✓ oltre a Invio; annotazioni anche sugli accordi delle note.
- Se un'azione va in errore la finestra resta usabile: *Annulla* la chiude sempre e il brano non viene toccato.

**Formato** ([formato](/it/formato/#versioni-del-formato))
- **Formato v2**: al posto di un accordo i simboli `[_]` (spazio), `[/]` (barra ritmica) e `[%]`, con la loro durata
  come un accordo; lo stop si scrive `[N.C.]`. I brani v1 si leggono come prima e *Aggiorna il formato* li converte
  mantenendo il ritmo.
- `{link: URL}`: un link di riferimento del brano, pulsante nell'app e cliccabile nel PDF
  ([intestazione](/it/formato/#intestazione)).
- Nuovo esempio *Accordi e note*: sigle e melodia nella stessa sezione.

**Libreria**
- Vista a card con la **griglia piena**: una lettera comincia anche a metà riga e ogni riga riporta la sua lettera.
- **Indice A–Z** a destra, in card e in elenco: tocca una lettera per andare dove cominciano i suoi brani
  ([guida](/it/guida/#la-libreria)).
- Il menu ⋮ dell'ultima card non è più attaccato al bordo.

## 0.67.1 — 5 dicembre 2026 {#v0.67.1}

[Release su GitHub]({{repo}}/releases/tag/v0.67.1) · app per macOS, Windows, Linux e Android

- **Esporta in .zip** dal menu ⋮ di una cartella della libreria: i suoi brani, con le sottocartelle e i MusicXML che
  citano, da mandare a qualcuno o da importare altrove ([guida](/it/guida/#importare-brani)).
- Le modifiche non salvate si riconoscono da un'**icona** (un foglio con la penna, verde come *Salva*) accanto al titolo
  e nella tab, al posto del pallino.
- La tonalità aggiunta a un brano in vista Testo dopo le prime righe di parole ora compare anche nella **scheda della
  libreria**.

## 0.67.0 — 5 dicembre 2026 {#v0.67.0}

[Release su GitHub]({{repo}}/releases/tag/v0.67.0) · app per macOS, Windows, Linux e Android

**Tonalità**

- Aprendo l'editor, Modern Sheet **rileva la tonalità dagli accordi**, con i **cambi di tonalità**, e la mostra sopra il
  sorgente. Se non coincide con il `{key}` scritto lo segnala, e un tocco porta alla riga; la ✕ ignora la segnalazione
  (`{key_check: off}`) ([guida](/it/guida/#leditor)).
- Nei brani che **non dichiarano la tonalità**, **Accetta** la scrive al posto giusto. Senza `{key}` il brano ha un
  warning, e l'intestazione non scrive più un *Key C* inventato; le importazioni senza tonalità scrivono quella rilevata.
- Nell'editor gli **accordi fuori tonalità** sono in rosso (solo potenzialmente: una dominante secondaria lo è).

**Aspetto**

- **Font a scelta** per ogni stile: per il Fake Book *A mano* o *Jazz* (pennarello), per il Clean *Moderno*, *Classico*
  (da partitura) o *Leggibile* (alta leggibilità), in *Aspetto*, nelle Impostazioni o con `{font}`.
- Una sezione che continua nella pagina dopo ripete lì il suo box, **← Ritornello**, per sapere dove si è.

**Editor**

- I suggerimenti di `{start_of_…}` scrivono lo stesso blocco del menu *Inserisci*, con un esempio; il completamento non
  sposta più il cursore nel punto sbagliato.
- `["---"]`, un'annotazione senza accordo, non dà più warning.
- Nella vista Testo non ci sono gli editor visuali di note e accordi, che lavorano sulle battute.

## 0.66.0 — 3 dicembre 2026 {#v0.66.0}

[Release su GitHub]({{repo}}/releases/tag/v0.66.0) · app per macOS, Windows, Linux e Android

**Testo e accordi**

- **Importa** accetta anche i file **`.txt` con gli accordi sopra il testo**, come si trovano sui siti di accordi: ogni
  accordo va sulla sua sillaba, *Intro:*, *Strofa 1*, *Rit.* diventano sezioni, e gli accordi in Do Re Mi (`DO7+`, `SI7/4`)
  diventano lettere ([guida](/it/guida/#importare-brani)).
- La vista Testo può stare **in due colonne** (`{columns: 2}`): un brano lungo in un foglio.
- **Nascondi accordi**, per chi canta: restano le parole, le annotazioni e i box delle sezioni (`{chords: hide}`).

**Aspetto**

- Tutte le opzioni funzionano allo stesso modo: ogni cambio è una **prova**, le schede modificate hanno un punto, e **un
  solo *Salva nel brano*** scrive tutte le modifiche nel brano. Si salvano anche stile, sigle, nomi delle note e pagine.

**Editor**

- **Numeri di riga** accanto al sorgente; toccando un warning l'editor va davvero alla sua riga.

## 0.65.2 — 3 dicembre 2026 {#v0.65.2}

[Release su GitHub]({{repo}}/releases/tag/v0.65.2) · app per macOS, Windows, Linux e Android

**Aspetto**

- Il pannello **Aspetto** è più ordinato: tre schede (*Pagina*, *Accordi e note*, *Dimensioni*), con il nome di ogni opzione
  a sinistra e i comandi allineati ([guida](/it/guida/)).
- Sul telefono i comandi non escono più dallo schermo.
- *2 pagine orizzontale* ora si chiama **2 affiancate**, e *Torna alle dimensioni del brano* **Annulla prova**.

## 0.65.1 — 3 dicembre 2026 {#v0.65.1}

[Release su GitHub]({{repo}}/releases/tag/v0.65.1) · app per macOS, Windows, Linux e Android

**Schermo intero**

- A 100% il foglio si vede **sempre intero**, con *Continua* (pagine una sotto l'altra) e con *Singola pagina*.
- **Trascinando** lo spartito si sposta; per ingrandirlo ci sono i bottoni **− 100% +**, al posto dello zoom con due dita.
  In orizzontale si sposta solo se è più largo dello schermo.
- Ingrandito si **scorre** sempre, e il tocco non gira la pagina.
- Bottoni **‹ ›** per andare indietro e avanti, come la pedaliera: si spengono quando da quella parte non c'è altro.

**Setlist**

- Una **data** scelta dal calendario (gg/mm/aaaa, di base oggi) e una **nota** libera.

**Libreria**

- Durante una sincronizzazione i brani **compaiono man mano**, e un bollino sull'icona dice a che punto è (234/500).
- Un brano degli *Esempi* ha una striscia che dice **sola lettura**, con *Salva nella libreria*.

## 0.65.0 — 3 dicembre 2026 {#v0.65.0}

[Release su GitHub]({{repo}}/releases/tag/v0.65.0) · app per macOS, Windows, Linux e Android

**Setlist, per suonare dal vivo**

- La cartella magenta **Setlist** raccoglie i brani di una serata, in ordine: elenco a sinistra, spartito a destra. Si
  riordina **trascinando** ([guida](/it/guida/#setlist-suonare-dal-vivo)).
- Ogni brano ha la **tonalità della serata**, con un bollino che dice i semitoni di differenza. Il brano nella libreria
  non cambia e può stare in più setlist.
- **Avvia** va a schermo intero, una pagina alla volta, con lo schermo sempre acceso: in alto c'è sempre il **prossimo
  brano**, e dopo l'ultima pagina si passa direttamente a quello.
- Se il file di un brano non c'è più, la riga è rossa e barrata e si può ricollegare.
- Le setlist si sincronizzano con la libreria: per vederle serve la 0.65 su tutti i dispositivi.

**Libreria**

- Menu **⋮** sui brani: *Aggiungi a una setlist*, *Rinomina*, *Sposta*, *Elimina*. Prima di eliminare, l'app dice quali
  setlist usano il brano.
- **Elimina cartella**, con l'elenco di cosa contiene.

## 0.64.0 — 3 dicembre 2026 {#v0.64.0}

[Release su GitHub]({{repo}}/releases/tag/v0.64.0) · app per macOS, Windows, Linux e Android

**Vista Testo e ChordPro**

- **Vista Testo**, in *Aspetto*: le parole con gli accordi sopra la sillaba, senza pentagramma, per qualsiasi brano e anche
  nel PDF. Un brano con `{view: lyrics}` si apre così e nella libreria ha la fascia verde.
- **Importazione dei file ChordPro** (`.cho`, `.crd`, `.chopro`, `.chordpro`, `.pro`) dal pulsante di importazione
  ([guida](/it/guida/#importare-brani)).

**Segnala un errore**

- Un pulsante rotondo in basso a destra, in ogni schermata: scrivi che cosa è successo e premi *Invia*. Non parte nulla da
  solo, e i dati tecnici si vedono prima dell'invio ([privacy](/it/privacy/#segnalazioni-di-errore-facoltative)).

**Libreria**

- Gli **Esempi** fanno parte dell'app: una cartella viola, sempre aggiornata e in sola lettura, con *Salva una copia nella
  libreria*. La cartella `examples` delle versioni precedenti resta dov'è.
- Le cartelle con molti brani si aprono **subito** (1460 brani in un decimo di secondo), e tornando da un brano la libreria
  è al punto in cui era.
- Se un'operazione richiede tempo compare "Un momento…".
- La versione dell'app è scritta nella barra in alto.

**Spartito**

- Le **annotazioni** sugli accordi sono evidenziate in giallo, come con un evidenziatore.
- Corretto: una riga senza stanghette che iniziava con del testo (`La [G]luna`) andava persa.

## 0.63.0 — 2 dicembre 2026 {#v0.63.0}

[Release su GitHub]({{repo}}/releases/tag/v0.63.0) · app per macOS, Windows, Linux e Android

**Importare da iReal Pro e da chordsheet.com**

- Dal pulsante di importazione della libreria, senza altri programmi: da **iReal Pro** la pagina HTML esportata o un
  link (brani e playlist), da **chordsheet.com** un file `.txt` o il link pubblico di un brano, senza login
  ([guida](/it/guida/#importare-brani)).
- Ritornelli, volte, segni, durate e richiami vengono ricostruiti. I brani da controllare hanno il tag
  `#import_warn`.
- Gli strumenti a riga di comando restano, per importare molti brani o un intero account chordsheet.com.

**Leggere e suonare**

- **Pagine**, in *Aspetto*: *Una pagina* riduce tutto per far stare il brano in una pagina sola; *2 pagine
  orizzontale* mette due pagine affiancate su fogli orizzontali. Valgono anche per il PDF e non si salvano.
- **Schermo intero a pagina singola**, da scegliere nelle Impostazioni: un tocco nella metà alta dello schermo va alla
  pagina precedente, nella metà bassa alla successiva.
- Frecce, tasti e pedaliera raggiungono anche le pagine lontane.

**Spartito**

- Le sezioni senza battute e i richiami `$short` consecutivi stanno **uno accanto all'altro**; `{br}` fra due di loro
  manda a capo.
- I richiami si riconoscono da **[R]** davanti al nome, al posto di "reprise" accanto.
- I titoli di sezione più larghi della pagina vanno a capo.

**Sincronizzazione**

- L'icona è colorata: arancio e girevole mentre lavora, verde quando ha finito, rossa se c'è un problema. Il
  suggerimento e le Impostazioni dicono quanti brani sul totale.
- Chiudendo l'app la sincronizzazione si ferma e riprende al prossimo avvio; prima il programma restava attivo senza
  finestra.

## 0.61.0 — 1 dicembre 2026 {#v0.61.0}

[Release su GitHub]({{repo}}/releases/tag/v0.61.0) · app per macOS, Windows, Linux e Android

**Zoom nello schermo intero**

- Su telefono e tablet lo spartito a schermo intero si ingrandisce con due dita (fino a 4 volte) e con un dito si
  sposta di lato; su e giù continua a scorrere le pagine ([guida](/it/guida/#leggere-un-brano)).

**Sito**

- Nuova grafica e nuova home, con un esempio disegnato dall'app; schermate aggiornate, in italiano e in inglese;
  guida riordinata.

## 0.60.0 — 1 dicembre 2026 {#v0.60.0}

[Release su GitHub]({{repo}}/releases/tag/v0.60.0) · app per macOS, Windows, Linux e Android

**Comandi MIDI all'apertura del brano**

- Un blocco `{start_of_midi}` … `{end_of_midi}` nel brano contiene i messaggi da mandare a tastiere, expander e
  multieffetti quando lo apri: `program`, `bank`, `cc`, `channel`, `sysex`, `raw`, `wait`. Non si stampa sullo
  spartito ([formato](/it/formato/#comandi-midi)).
- Il dispositivo si sceglie in *Impostazioni › MIDI*; il pulsante **MIDI** sopra lo spartito reinvia i messaggi.
- Più strumenti su porte diverse: dai un **nome** a ogni porta nelle impostazioni e nel brano scrivi `port Nome`;
  su ogni computer o tablet lo stesso nome può indicare una porta diversa.
- Funziona senza programmi aggiuntivi su Mac, Windows, Linux e iPad (Windows, Linux e iPad ancora da provare);
  Android non ancora.

**Editor delle note (sperimentale)**

- **Accordo** (tasto `K`): le note scritte si sovrappongono sulla stessa asta, a partire dalla nota scelta; anche
  *Gruppo* ora parte dalla nota scelta.
- **Tastiera MIDI**: scegli la tastiera nella finestra e suona, le note entrano con la durata scelta e scritte
  secondo la tonalità (in Fa `Bb`, in Sol `F#`).
- **Mapping**: pad, pulsanti e manopole possono scegliere durate, accendere *Accordo* o *Gruppo*, muovere il
  cursore, annullare… Si creano in *Impostazioni › MIDI* con il **MIDI learn** e un **MIDI monitor**; nella
  finestra delle note i pulsanti comandati hanno il bordo arancio.
- Palette in ordine Inserisci, Altezza, Modifica, Durata; *Sciogli gruppo* è una X sempre al suo posto.

## 0.59.0 — 30 novembre 2026 {#v0.59.0}

[Release su GitHub]({{repo}}/releases/tag/v0.59.0) · app per macOS, Windows, Linux e Android

**Dimensioni a piacere**

- Si regolano con − e + le dimensioni di **pentagramma** (e note, tablatura compresa), **accordi**, **testo**,
  **annotazioni** e lo **spazio fra le righe**, dal 60% al 180%; le righe crescono con quello che contengono, così
  non si toccano.
- Per **tutti i brani** nelle Impostazioni; per **un brano** con le nuove direttive nell'intestazione
  (`{staff_size: 120%}`, `{chord_size: …}`, `{lyric_size: …}`, `{note_size: …}`), che valgono sopra le impostazioni.
- Nel pannello **Aspetto** le dimensioni si provano sul brano aperto; **Salva nel brano** le scrive
  nell'intestazione, così il brano si apre sempre così, anche sugli altri dispositivi.
- Le stesse opzioni dalla riga di comando: `--staff-size`, `--chord-size`, `--lyric-size`, `--note-size`.

## 0.58.0 — 30 novembre 2026 {#v0.58.0}

[Release su GitHub]({{repo}}/releases/tag/v0.58.0) · app per macOS, Windows, Linux e Android

**Dove stai scrivendo, nell'anteprima**

- Il blocco in cui sta il cursore è **incorniciato** nell'anteprima, con un riquadro trasparente colorato secondo
  il tipo: viola un blocco di note, verde acqua un MusicXML, blu gli accordi della sezione, arancio le battute di
  un `{ref}`. Se è più in basso nel brano, l'anteprima scorre fino a mostrarlo.

**Editor degli accordi e delle note (sperimentali)**

- **Palette rinnovata**: pulsanti raggruppati (Inserisci, Durata, Altezza, Modifica; Accordo, Qualità, Segni,
  Battute) con icone e i veri simboli musicali (figure, pause, alterazioni, corona…).
- **Gruppi irregolari** nell'editor delle note: il pulsante *Gruppo* (tasto `T`) funziona come il blocco delle
  maiuscole: lo accendi, inserisci le note, lo spegni e diventano una terzina, quintina, sestina…
- Lo spartito è a **pagine di 8 battute** (‹ › o Pag↑/Pag↓), sempre della stessa altezza: la palette non si sposta.
- La **X** nei campi cancella accordo, annotazione, testo o sillaba; *Annulla* chiede conferma se hai cambiato
  qualcosa.
- Nella guida, la nuova sezione *Modificare sullo spartito* con le schermate.

## 0.57.1 — 30 novembre 2026 {#v0.57.1}

[Release su GitHub]({{repo}}/releases/tag/v0.57.1) · app per macOS, Windows, Linux e Android

- Editor degli accordi e delle note: **Annulla** e **Ripristina** in alto a destra (anche ⌘Z e ⌘⇧Z / Ctrl+Y); niente
  più testi sopra lo spartito, che usa lo spazio guadagnato e si adatta all'altezza della finestra per stare tutto
  senza scorrere. Restano sperimentali.
- Libreria: nelle schede delle cartelle il menu ⋮ sta nell'angolo, così il numero dei brani non tocca più il bordo
  in basso sul telefono.

## 0.57.0 — 30 novembre 2026 {#v0.57.0}

[Release su GitHub]({{repo}}/releases/tag/v0.57.0) · app per macOS, Windows, Linux e Android

**Editor degli accordi (sperimentale)**

- Con il cursore dentro una sezione (fuori dai blocchi di note) compare il pulsante **Accordi** (o ⌘⇧A /
  Ctrl+Shift+A): apre la sezione **sullo spartito**, in grande, con l'etichetta *sperimentale*.
- Clicchi un accordo o una battuta e usi la tastiera o i pulsanti: `A`–`G` nuovo accordo (poi il resto del nome,
  per esempio `m7` o `/E`, e Invio), `1`–`9` durata in movimenti (`0` automatica), qualità comuni che lasciano
  radice e basso, ♯/♭, stop `/` e `%`, segni (opzionale, anticipo, legatura, barre, corona, rombo), battute
  aggiunte, duplicate e tolte, `|:` `:|` `||`, e i campi per nome, annotazione e testo cantato.
- Si riscrivono **solo le righe di battute che modifichi**: commenti, direttive, blocchi di note e righe non toccate
  restano identici. Cancellando un accordo il suo testo resta nella battuta. *Applica* si annulla con un passo.
- Le battute di note, MusicXML e righe speciali sono grigie e si modificano come testo; una riga senza stanghette,
  se la modifichi, viene riscritta con le stanghette.
- È una funzione nuova: se qualcosa non torna, controlla il testo della sezione dopo averlo applicato e segnalacelo.

## 0.56.0 — 29 novembre 2026 {#v0.56.0}

[Release su GitHub]({{repo}}/releases/tag/v0.56.0) · app per macOS, Windows, Linux e Android

**Editor delle note (sperimentale)**

- Con il cursore dentro un blocco di note (`{start_of_notes}`) compare il pulsante **Note** (o ⌘⇧N / Ctrl+Shift+N):
  apre il blocco **sul pentagramma**, in grande, con l'etichetta *sperimentale*.
- Clicchi una nota e la cambi con i pulsanti o con la tastiera, come in un editor di partiture: `A`–`G` nota (con
  l'alterazione dell'armatura), `1 2 4 8 6 3` durata, `.` punto, `L` legatura, `R` pausa, `+ - 0` alterazioni,
  `↑ ↓` un grado (⇧ un'ottava), `⌫` cancella, Invio aggiunge una battuta; accordo e sillaba nei due campi in basso.
- Le battute incomplete o troppo lunghe si colorano di arancio; le note non passano mai da sole alla battuta dopo.
- *Applica* riscrive il blocco nel testo, e si annulla con un passo. I blocchi con commenti o direttive al loro
  interno restano da modificare come testo: l'app lo dice.
- È una funzione nuova: se qualcosa non torna, controlla il testo del blocco dopo averlo applicato e segnalacelo.

## 0.55.1 — 29 novembre 2026 {#v0.55.1}

[Release su GitHub]({{repo}}/releases/tag/v0.55.1) · app per macOS, Windows, Linux e Android

Solo modifiche alla compilazione e alla distribuzione delle app: nessuna novità nell'app.

## 0.55.0 — 29 novembre 2026 {#v0.55.0}

[Release su GitHub]({{repo}}/releases/tag/v0.55.0) · app per macOS, Windows, Linux e Android

Raccoglie le versioni 0.54 e 0.55: interfaccia rivista ed editor guidato.

**Editor guidato**

- Il pulsante **+ Inserisci** sopra il testo (o ⌘I / Ctrl+I) apre l'elenco dei blocchi, divisi in *Struttura*
  (sezione, richiamo, intestazione), *Battute* (accordo, ripetizione, note, testo) e *Indicazioni* (tonalità e
  tempo, segni, impaginazione, chitarra). Quelli che non si possono mettere dove sta il cursore sono grigi, con il
  motivo.
- Ogni blocco apre una finestra con le sue opzioni e mostra il **codice che verrà scritto**: si impara la sintassi
  mentre la si usa. *Inserisci* lo mette nel punto giusto (una sezione nuova dopo quella in cui sei, l'intestazione
  aggiornata al suo posto) e si annulla con un solo passo.
- Dove ha senso c'è un **contenuto di esempio** (accordi, note, testo nella tonalità e nel tempo del brano),
  racchiuso fra due righe di commento che ricordano di sostituirlo con il contenuto vero.

**Interfaccia**

- Nuove **icone** in tutta l'app, con un solo stile, e un suggerimento su ogni pulsante a sola icona.
- Editor: *Salva con nome* ed *Elimina* nel menu **⋮**; PDF, condivisione e .zip nel menu **Esporta e condividi**;
  sopra lo spartito la trasposizione e il pulsante **Aspetto** con le altre opzioni.
- Libreria: ordinamento in un solo pulsante (campo e verso), ricerca con un suggerimento più corto, card più
  leggibili.
- Impostazioni: pulsanti con il nome dell'azione (*Scegli…*, *Collega…*, *Scollega*…), solo quelli possibili.

**Correzioni**

- Una sezione chiusa sulla stessa riga dei suoi accordi (`[C] {end_of_verse}`) non blocca più la lettura del brano.

## 0.53.0 — 27 novembre 2026 {#v0.53.0}

[Release su GitHub]({{repo}}/releases/tag/v0.53.0) · app per macOS, Windows, Linux e Android

Raccoglie le versioni da 0.47 a 0.53, in preparazione della 1.0 e degli store.

**Formato .chs, versione definitiva per la 1.0**

- `{comment}` e `{c}` si **stampano** come in ChordPro (come `{text}`); le note che non vuoi stampate si
  scrivono con `#`.
- `{bar_width}`, `{notation}` e `{bars_per_line}` scritti **fra le sezioni** valgono da lì in avanti; dentro
  una sezione solo per lei. Le direttive del brano (titolo, tonalità…) dopo la prima sezione danno un avviso.
- Le durate `:n` contano le note del **denominatore**: quarti in 4/4, ottavi in 6/8, minime in 2/2.
- Una volta si chiude solo con un segno (`:|`, la volta seguente, `{volta_end}`, fine della sezione), mai
  perché la riga del file va a capo.
- I caratteri speciali si scrivono come testo con la **barra rovesciata**: `\|`, `\[parlato\]`,
  `{c: Ritornello \{x2\}}`, `\#1`.
- Parole chiave in inglese, come in ChordPro (`{volta_end: hook}`; `chiusa` dà un avviso).
- Le **sigle equivalenti** si vedono tutte allo stesso modo: `CMaj7` come `Cmaj7`, `F#-` come `F#m`, `Dø`
  come `Dm7b5`.
- L'estensione `.chs` è definitiva.

**Spartito**

- **Do Re Mi**: accordi e tonalità con i nomi italiani delle note (interruttore sopra lo spartito e
  impostazione predefinita); il brano resta scritto con le lettere.
- Il tema scritto a mano si chiama ora **Fake Book**.

**App**

- **Condividi**: su iPad, iPhone e Android il PDF o il sorgente vanno a Mail, File, AirDrop, WhatsApp…
- **Archivi .zip**: un brano con i suoi MusicXML (*Brano con MusicXML (.zip)*) e la **libreria intera**
  (*Impostazioni › Esporta la libreria*), per backup o per cambiare dispositivo; *Importa* accetta anche i `.zip`.
- Su **iPad, iPhone e Android** la libreria sta dentro l'app (su iPad e iPhone visibile nell'app **File**),
  si sincronizza con Google Drive e i file entrano ed escono con Importa e Condividi.
- L'importazione da chordsheet.com non è più nell'app: è uno strumento a parte, su GitHub.
- L'app per **macOS** è ora firmata e notarizzata da Apple: si apre senza avvisi.

**Sito**

- Informativa sulla privacy completata, con il contatto **privacy@modernsheet.app**.
- Il sito è dedicato a chi usa l'app; i dettagli per sviluppatori sono su GitHub.

## 0.46.1 — 25 novembre 2026 {#v0.46.1}

[Release su GitHub]({{repo}}/releases/tag/v0.46.1) · app per macOS, Windows, Linux e Android

- Le opzioni dei richiami si scrivono con il **`$`**: `{ref: Ritornello $volta 2}`, `{ref: Strofa $once}`,
  `{ref: Ritornello x2 $short}`. Senza `$` sono parole del nome della sezione, così "Prima volta 2" si può
  richiamare per nome; un richiamo scritto nel modo vecchio dà un avviso con la riga corretta.
- Un richiamo il cui testo è il nome di una sezione la trova anche se il nome contiene `x2`, `=` o `|`.
- `:|` attaccato a una parola (`Dico:|`) è testo più una stanghetta, non più una fine di ritornello.
- Una riga di solo testo, senza accordi né stanghette, ora dà un avviso invece di sparire.

## 0.46.0 — 25 novembre 2026 {#v0.46.0}

[Release su GitHub]({{repo}}/releases/tag/v0.46.0) · app per macOS, Windows, Linux e Android

- **Richiami senza ritornelli**: `{ref: Strofa once}` suona la sezione una volta sola, togliendo `|: :|` e
  le volte (resta l'ultima, o quella scelta con `volta N`).
- **Richiami corti**: `{ref: Ritornello x2 short}` stampa solo il box della sezione, senza ripetere le
  battute già scritte più sopra; se la tonalità è cambiata, il box la indica.
- Le parole dopo il nome della sezione (`x2`, `volta 2`, `once`, `short`) vanno in qualsiasi ordine e si
  combinano con `= nome` e `| nota`. Vedi [Il formato .chs](/it/formato/#richiami).

## 0.45.1 — 25 novembre 2026 {#v0.45.1}

[Release su GitHub]({{repo}}/releases/tag/v0.45.1) · app per macOS, Windows, Linux e Android

- Corretto: il richiamo di una sezione con il suo `{key}` all'inizio (per esempio un ritornello con
  `{key: A}` subito dopo `{start_of_chorus}`) veniva trasposto dell'intervallo sbagliato: richiamato in Si
  usciva in Re♭. Ora si traspone dalla tonalità delle sue battute.
- Download: se la build di una piattaforma non riesce, le altre vengono pubblicate comunque e per quella
  piattaforma la pagina [Download](/it/download/) offre la versione precedente, dicendolo.

## 0.45.0 — 25 novembre 2026 {#v0.45.0}

[Release su GitHub]({{repo}}/releases/tag/v0.45.0) · app per macOS, Windows, Linux e Android

- **Richiami con un altro nome**: `{ref: Strofa 1 = Strofa finale}` mostra la sezione richiamata con il nome
  scelto, con lo stesso colore dell'originale.
- **Richiami dritti a una volta**: `{ref: Ritornello volta 2}` suona il ritornello una volta sola, andando
  direttamente alla 2ª volta (senza ritornello né 1ª volta). Si combinano: `{ref: Ritornello volta 2 = Ultimo ritornello}`.
- Sito: la pagina del [formato .chs](/it/formato/) è stata completata (colori delle sezioni, tablatura,
  impaginazione, diagnostica) e ha uno spartito disegnato accanto a ogni esempio.

## 0.44.1 — 25 novembre 2026 {#v0.44.1}

[Release su GitHub]({{repo}}/releases/tag/v0.44.1) · app per macOS, Windows, Linux e Android

- Corretto: in un brano senza tonalità o metro nell'intestazione, un `{key}` o un `{time}` scritto dopo le
  prime battute diventava la tonalità (o il metro) dell'intero brano e il cambio non si vedeva. Ora è sempre
  un **cambio**, con doppia stanghetta, nuova armatura e nuovo metro; le schede della libreria leggono
  tonalità e metro solo dall'intestazione.
- Sito: accanto agli esempi del [formato .chs](/it/formato/) c'è lo **spartito disegnato** da Modern Sheet;
  nei blocchi di codice un'icona per **copiare** il testo.

## 0.44.0 — 24 novembre 2026 {#v0.44.0}

[Release su GitHub]({{repo}}/releases/tag/v0.44.0) · app per macOS, Windows, Linux e Android

Raccoglie le versioni 0.43 e 0.44.

**Editor**

- Quello che hai cambiato dall'ultimo salvataggio ha lo **sfondo verde** (più acceso sul testo scritto), che
  sparisce quando salvi.
- **Annulla** e **Ripristina** passo per passo, una parola alla volta: pulsanti ↶ ↷ in alto e
  ⌘Z / Ctrl+Z, ⌘⇧Z / Ctrl+Y.

**MusicXML**

- Le schede dei MusicXML citati da un brano sono ora **in sola lettura**: il file si vede già indentato e
  colorato. Il pulsante **Converti in note nel brano** scrive le sue battute nel `.chs` come note
  (`{start_of_notes}`), al posto del riferimento, che resta come commento; il file non viene toccato.
  Le note scritte nel brano sono molto più comode da modificare.
- Tolti di conseguenza la modifica dei MusicXML, *Indenta*, *Comprimi/Espandi* e *Crea il file MusicXML*.
  I brani che citano un MusicXML continuano a funzionare come prima.

**Sito**

- Questa pagina di changelog.

## 0.42.0 — 24 novembre 2026 {#v0.42.0}

[Release su GitHub]({{repo}}/releases/tag/v0.42.0) · app per macOS, Windows, Linux e Android

Raccoglie le versioni da 0.37 a 0.42.

**Note scritte nel brano**

- Le battute con le note (intro, riff, temi) si possono scrivere **direttamente nel `.chs`**, in un blocco
  `{start_of_notes}` … `{end_of_notes}`, in alternativa al MusicXML: nomi delle note come gli accordi
  (`G`, `Bb`, `F#`), durate come figure (`8`, `4.`), ottava relativa con `'` e `,` o assoluta con `@N`,
  pause, legature, terzine, accordi verticali, sigle sopra la nota, testo su una riga `w:`.
  Vedi [Il formato .chs](/it/formato/).
- Travature automatiche, alterazioni ricalcolate rispetto all'armatura, trasposizione come per il MusicXML.

**Tablatura per chitarra**

- Le battute notate si possono mostrare come **pentagramma**, **pentagramma + tablatura** o **sola tablatura**
  con il ritmo sotto i numeri: `{notation: staff | both | tab}` per il brano o per una sezione, e un selettore
  sopra lo spartito nell'app.
- Corda e tasto calcolati per l'intero passaggio, per restare in una posizione comoda della mano; capotasto.
- Correzioni a mano: `{tab_position: N}` (mano attorno al tasto N), `~N` dopo una nota per sceglierne la corda,
  accordature `{tuning}` (drop D, DADGAD, open G, mezzo tono sotto, basso a 4 e 5 corde, ukulele, o le note
  delle corde), corda e tasto letti dal MusicXML.

**Impaginazione**

- `{bar_width: uniform | fit}` anche **per singola sezione**, sopra l'impostazione del brano e dell'app.
- *Riempi* (`fit`) va a capo solo quando le battute non ci stanno davvero e porta fino al margine le righe
  chiuse per mancanza di spazio.
- **Spazio fra le righe** regolabile, nelle impostazioni e per brano con `{row_spacing}` (compatto, normale,
  ampio, extra o una percentuale).

**App e sito**

- Nell'editor MusicXML: indentazione del file e righe comprimibili.
- **App Android** (APK sperimentale) compilata e firmata automaticamente insieme alle app desktop.
- Pagina Download con la versione e la data di ogni app, lette da GitHub.

## 0.36.1 — 23 novembre 2026 {#v0.36.1}

[Release su GitHub]({{repo}}/releases/tag/v0.36.1) · app per macOS, Windows e Linux

- Corretta la compilazione dell'app Linux, che nella 0.36.0 non era andata a buon fine.

## 0.36.0 — 23 novembre 2026 {#v0.36.0}

- **App desktop** per macOS, Windows e Linux compilate automaticamente su GitHub e scaricabili dalla
  pagina Download. Questa versione non ha prodotto le app (la build Linux si è fermata): sostituita dalla 0.36.1.

## 0.35.0 — 23 novembre 2026 {#v0.35.0}

Prima pubblicazione: codice su GitHub con licenza GPL-3.0, sito modernsheet.app in italiano e inglese,
test automatici. Comprende tutto il lavoro fatto fino a quel momento:

- **Formato `.chs`** versionato: sezioni, accordi con durata, battute esplicite o automatiche, ritornelli e
  case di volta, cambi di tempo e di tonalità, segno, coda, D.C., D.S., Fine, righe di testo, segni ritmici
  (anticipi, legature, barre, corona), accordi opzionali e annotazioni sugli accordi.
- **Lead sheet in stile Real Book**, in PDF e sullo schermo identici: griglia di battute allineate, sigle
  jazz opzionali, colori delle sezioni, trasposizione.
- **Zone notate da MusicXML**, con terzine, ritornelli e testo.
- **App** per computer e tablet: libreria di brani a card con ricerca e ordinamento, editor con
  evidenziazione, suggerimenti e anteprima dal vivo, modalità vista a schermo intero, esportazione PDF,
  interfaccia in italiano e inglese.
- **Sincronizzazione** della libreria con una cartella o con Google Drive, senza perdere dati nei conflitti.
- **Importazione** da chordsheet.com, da testo o direttamente dal proprio account.
