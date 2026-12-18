---
title: Guida all'app
slug: guida
nav: 3
other: guide
description: Come installare e usare Modern Sheet: libreria, editor, PDF, sincronizzazione con Google Drive, importazione.
---

# Guida all'app

[TOC]

## Installare Modern Sheet

Scarica l'app per macOS, Windows (anche dal Microsoft Store), Linux o Android dalla pagina [Download](/it/download/), che spiega anche come aprirla la prima volta. Per iPad e iPhone c'è la beta su TestFlight, in attesa dell'App Store.

## La libreria

La cartella viola **Esempi** contiene i brani di esempio dell'app, sempre aggiornati: sono un **percorso in 28 lezioni**, in ordine dalla più semplice (*001 · Primi accordi*) alla più completa (*025 · Tutto insieme*), più *026 · Bozza*, e ognuna spiega in un commento all'inizio cosa aggiunge. Puoi aprirli e modificarli guardando l'anteprima; sono in sola lettura, quindi *Salva* ne fa **una copia nella libreria**. Se non ti servono, nascondili dalle impostazioni. I tuoi brani vanno accanto, in cartelle a piacere.

- **Card** con titolo, artista, tonalità, metro, BPM, tag, nome del file e date di creazione e modifica. Con l'icona a destra si passa alla vista a **elenco**.
- **Ordinamento** per titolo, artista, tonalità, BPM, ultima modifica o data di creazione, crescente o decrescente, dal pulsante accanto alla ricerca. Per titolo e artista i brani sono **raggruppati per lettera** (A, B, C…); a destra c'è l'**indice A–Z**: tocca una lettera per andare dove cominciano i suoi brani (se non ce ne sono, alla lettera successiva).
- **Cartelle**: *Nuova cartella* in basso a destra; il menu **⋮** di una cartella permette di **rinominarla** (i riferimenti ai MusicXML vengono aggiornati) o di **eliminarla**.
- **Menu ⋮ dei brani**: *Aggiungi a una setlist*, *Rinomina* (titolo e nome del file), *Sposta* in un'altra cartella, *Elimina*. Le setlist si aggiornano da sole.
- **Brani con lo stesso titolo**: il dato che li distingue (data di modifica, di creazione o nome del file) è in arancione, e il più recente viene prima.

### La ricerca

Sul computer la finestra si riapre con la dimensione e la posizione dell'ultima volta.

La ricerca guarda nella cartella aperta e nelle sue sottocartelle (dalla cartella principale, tutta la libreria), senza distinguere maiuscole e accenti. Ogni risultato mostra in azzurro la cartella in cui sta il brano: un clic la apre. Nella cartella Setlist cerca fra le setlist.

| Scrivi | Trova |
|---|---|
| `blues lunedì` | brani che contengono tutte le parole (titolo, artista, tag, nome del file) |
| `#jazz` | brani con il tag *jazz* |
| `A*` | titoli che **iniziano** con A |
| `*amore` | titoli che **finiscono** con "amore" |
| `*hey jude*` | brani che **contengono** "hey jude", spazi compresi |
| `A* & #jazz` | entrambe le condizioni (**e**) |
| `A* \| B*` | almeno una delle due (**o**); `&` lega più di `\|` |

## Leggere un brano

Toccando una card il brano si apre in **modalità vista**: solo lo spartito, con la trasposizione in alto e il pulsante **Aspetto**, che apre le altre opzioni.

- **Trasposizione** – / +: cambia sigle e armature. Salendo gli accordi prendono i diesis (Do +1 → Do♯), scendendo i bemolli (Re −1 → Re♭): per avere Re♭ da Do scendi di 11 (−11), per Do♯ sali di 1.
- Se il brano ha dei **link di riferimento** (`{link: …}`, per esempio il video da cui l'hai imparato), in alto accanto ad *Aspetto* c'è un pulsante per ciascuno: toccandolo si apre nel browser. Con `$pdf` il link compare anche nel PDF, cliccabile ([formato](/it/formato/)).
- **Aspetto** ha tre schede.
    - **Pagina**. *Vista*: **Spartito**, **Accordi** (solo la griglia degli accordi: le battute con le note diventano battute di accordi e il testo non si vede; un brano con `{view: chords}` si apre così) o **Testo** (le parole con gli accordi sopra, senza pentagramma; vale per il brano aperto. Un brano con `{view: lyrics}` si apre così e nella libreria ha la fascia **verde**). *Stile*: **Fake Book**, **Clean** o **Griglia** (una griglia di accordi senza pentagramma, come una chord chart). *Font*: per il Fake Book **A mano** o **Jazz** (tratto da pennarello), per la Griglia **Jazz** o **A mano**, per il Clean **Moderno**, **Classico** (da partitura stampata) o **Leggibile** (il più facile da leggere, anche da lontano); quello per tutti i brani si sceglie nelle Impostazioni. *Battute*: **Griglia** (tutte uguali) o **Riempi** (un brano o una sezione possono fissarne una nel sorgente con `{bar_width}`). *Colonne*: **Una** o **Due**: nella vista Testo le parole scorrono nella colonna sinistra e poi nella destra, nello spartito due pagine stanno affiancate sul foglio (`{columns: 2}`). *Pagina*: **Verticale** o **Orizzontale**, il foglio ruotato (`{orientation: landscape}`); con *Due* colonne in orizzontale si hanno due pagine per foglio, comode su un tablet in orizzontale. Valgono in entrambe le viste e anche per il PDF.
    - **Accordi e note**. *Accordi* (solo nella vista Testo): **Mostra** o **Nascondi**, per chi canta: restano le parole, le annotazioni (come *piano*) e i box delle sezioni. *Sigle*: **Standard** o **Jazz**. *Nomi*: **C D E** o **Do Re Mi** (accordi e tonalità; il sorgente resta con le lettere). *Sezioni*: **Un colore** o **Per tipo**. *Notazione*: **Pentagramma**, **Tablatura** o **Entrambi**. *Voicing*: **Nascondi** (le tastiere compaiono solo con il mouse o toccando l'accordo), **Mostra** (sul foglio, sopra la riga, le tastiere dei voicing scritti nel brano) o **Tutti** (la tastiera di ogni accordo, solo la prima volta che compare); vedi [Voicing per pianoforte](/it/formato/#voicing-per-pianoforte).
    - **Dimensioni**, con − e +: **pentagramma** (e note), **accordi**, **testo**, **annotazioni** e **spazio fra le righe**.
    - Ogni cambio è una **prova** che vale solo mentre guardi il brano: le schede con modifiche hanno un punto e sotto c'è scritto quante sono. **Salva nel brano** le scrive **tutte** nell'intestazione (`{theme: clean}`, `{columns: 2}`, `{chord_size: 120%}`…), così il brano si apre sempre così, anche sugli altri dispositivi; **Annulla prova** torna a come il brano si mostra da solo. Le scelte per **tutti** i brani (stile, sigle, dimensioni…) sono nelle Impostazioni.
- **Pentagramma / Entrambi / Tablatura**: per chi suona la chitarra, le parti in notazione anche in **tablatura**, sotto il pentagramma o al suo posto (con il ritmo sotto i numeri). Corda e tasto li sceglie l'app, per restare in una posizione comoda; con `{capo}` i tasti partono dal capotasto. Dove serve si corregge nel brano: `{tab_position: 5}` (la mano attorno al 5° tasto), `~3` dopo una nota (quella corda), `{tuning: drop D}` (accordatura, anche basso e ukulele).
- **Schermo intero** (l'icona con i quattro angoli): restano solo le pagine. In alto a destra scegli la **modalità** e l'**adattamento** (l'app li ricorda, e si scelgono anche nelle Impostazioni):
    - **Pagina**: si gira come un libro, con le frecce, la pedaliera, i bottoni **‹ ›** o un tocco (**metà alta** dello schermo indietro, **metà bassa** avanti); niente scorrimento né zoom. Con **Pagina intera** ogni schermata è una pagina, fino all'ultima sezione: lo spazio vuoto in fondo e il piè di pagina restano fuori, così un brano corto si vede più grande; con **Larghezza** la pagina è larga quanto lo schermo e si va avanti a **porzioni**, tagliate sempre fra una riga di battute e l'altra.
    - **Continua**: le pagine una sotto l'altra, da **scorrere** con il dito, il mouse o la rotellina. **Pagina intera** e **Larghezza** sono i punti di partenza, poi lo **zoom − % +** ingrandisce o riduce; finché la pagina sta nello schermo si scorre solo in verticale, quando è più larga ci si muove in tutte le direzioni.
  I bottoni **‹ ›** si spengono quando da quella parte non c'è altro. Per uscire c'è il pulsante in alto a destra, oppure il tasto **Esc**.
- Le frecce, Pagina su/giù, lo spazio e le **pedaliere Bluetooth** girano le pagine.

![Lo schermo intero in modalità Pagina con la Larghezza: il blues a tutta larghezza e la barra in alto a destra con ‹ ›, Pagina | Continua, Pagina intera | Larghezza ed Esci](/assets/img/app-fullscreen-it.jpg){ .shot }


## Setlist: suonare dal vivo

La cartella verde acqua **Setlist** raccoglie le sequenze di brani delle tue serate. Con **Nuova setlist** dai un nome e scegli i brani; con *Aggiungi brani* quelli nuovi entrano subito dopo la riga selezionata (in verde acqua; un altro clic la deseleziona), o in fondo se non ne hai selezionata nessuna; dalla libreria puoi anche usare *Aggiungi a una setlist* nel menu ⋮ di un brano. Una setlist può avere una **data**, scelta dal calendario, e delle **note**.

Le setlist si ordinano in **cartelle**: dentro *Setlist*, **Nuova cartella** ne crea una (anche una dentro l'altra, per esempio *Jazz › 2026*), e il menu ⋮ di una setlist la **sposta** in un'altra cartella o la **duplica** nella stessa, con il nome «Copia di…» da cambiare a piacere. Una cartella si rinomina dal suo menu ⋮ e si elimina quando è vuota. La ricerca, dalla cartella aperta, guarda anche in quelle che contiene. Ogni cambio di tonalità con − e + lo dice per qualche secondo in basso, con **Annulla** per tornare com'era e **Ok** per chiudere subito l'avviso. Ogni card dice quando la setlist è stata modificata l'ultima volta; se la sincronizzazione trova la stessa setlist cambiata su due dispositivi, tiene le due versioni e la copia ha l'etichetta rossa **Conflitto**, con il dispositivo e l'ora: confrontale, tieni quella giusta ed elimina l'altra.

- A sinistra c'è l'elenco, a destra lo spartito del brano selezionato. **Trascina** la maniglia per cambiare l'ordine. La tonalità in cui **suoni** un brano e quella in cui lo **leggi** possono essere diverse: puoi leggere lo spartito trasposto, oppure leggerlo com'è e trasporre lo strumento (il *transpose* della tastiera, un capotasto…).
  - **− / +** scelgono la **tonalità in cui suoni**: fra i due pulsanti i semitoni, a destra la tonalità (≈ se il brano non la dice ed è rilevata dagli accordi) e sotto, piccola, quella del brano se è diversa. Lo spartito si sposta insieme.
  - Per leggerlo in un'altra tonalità, scegli **Sblocca trasposizione** dal menu ⋮ della riga: sopra l'anteprima compare la barra **Spartito**, con − / + che spostano lo spartito da solo mentre la tonalità in cui suoni resta ferma. Sopra la tonalità compare un **badge** con la trasposizione da impostare sullo strumento: tonalità F letta in E dà **+1**. Il lucchetto della barra, o **Blocca trasposizione**, torna come prima, e da lì tonalità e spartito si muovono di nuovo insieme.
  - Tonalità in cui suoni e trasposizione dello spartito stanno solo nella setlist: il brano non cambia.

  Il brano nella libreria non cambia, e può stare in più setlist in tonalità diverse. La setlist ricorda gli spostamenti in semitoni: se poi correggi la tonalità scritta nel brano, quelli della serata restano. *Apri il brano* dal menu ⋮ lo apre come lo leggi, e − / + sopra lo spartito cambiano lo spartito della setlist, non la tonalità in cui suoni. Dal menu ⋮ della riga scrivi una **nota per la serata** (per esempio «attacca la voce»): compare sopra il titolo dello spartito, in blu evidenziato, a destra e dal vivo.
- Se il file di un brano non c'è più, la riga è **rossa e barrata**: dal menu ⋮ lo ricolleghi o lo togli.
- **Aggiungi break**, accanto ad Aggiungi brani, inserisce una **pausa programmata** dopo la riga selezionata: dal menu ⋮ le scrivi una nota (per esempio «20 minuti»), la trascini come un brano. Dal vivo si salta, ma la striscia in alto te la ricorda prima del brano successivo; nel PDF della scaletta compare al suo posto.
- **Condividi** (l'icona accanto ad Avvia): prima dei due PDF una finestra ti fa scegliere **cosa stampare** nella scaletta (artista, tonalità in cui suoni, del brano e dello spartito, trasposizione sullo strumento, tempo, metro, nota per la serata) e ricorda le scelte. **PDF della scaletta** crea un PDF con la tabella dei brani (artista sotto il titolo, a destra la tonalità in cui suoni, evidenziata se trasposta; oltre 15 brani su due colonne); **PDF completo** aggiunge dopo la scaletta tutti i brani, nelle tonalità in cui suoni e con le loro note, pronto da stampare; **Setlist con i brani (.zip)** mette in un unico file la setlist e tutti i suoi brani, da passare a un altro musicista che usa Modern Sheet.
- **Avvia** va a schermo intero, con lo schermo sempre acceso, nella **modalità** e con l'**adattamento** dello schermo intero (Pagina o Continua, Pagina intera o Larghezza, zoom nella continua), che si cambiano anche dalla striscia in alto. In alto vedi sempre il **prossimo brano**: toccando la striscia passi a un altro. Dopo l'ultima pagina, tocco, tasti e pedaliera portano al brano successivo. ✕ o Esc riportano alla setlist.

## L'editor

La **matita** apre l'editor accanto allo spartito:

- l'**editor guidato**: il pulsante **+ Inserisci** sopra il testo (o ⌘I / Ctrl+I) apre l'elenco dei blocchi, divisi in *Struttura* (sezione, richiamo, intestazione, file esterno), *Battute* (accordo, ripetizione, note, da MusicXML, testo) e *Indicazioni* (tonalità e tempo, segni, impaginazione, chitarra); quelli che non si possono mettere dove sta il cursore sono grigi, con il motivo. Ogni blocco apre una finestra con le opzioni e mostra il codice che verrà scritto; *Inserisci* lo mette nel punto giusto, al cursore. Dove ha senso puoi chiedere un **contenuto di esempio** (accordi, note, testo nella tonalità del brano): è racchiuso fra due righe di commento, `# ▼ ESEMPIO…` e `# ▲ fine dell'esempio`, che ricordano di sostituirlo con il contenuto vero;
- la **tonalità rilevata** dagli accordi, con i suoi **cambi di tonalità**, a destra nella barra sopra il testo (*Tonalità rilevata: C → D*; tieni il puntatore sopra per sapere da quale riga): si calcola da sola quando apri l'editor e mentre scrivi. Se il brano non dichiara la tonalità, il pulsante **Accetta** accanto la scrive al posto giusto (nell'intestazione, e i cambi prima della riga dove cominciano). Se non coincide con un `{key}` che hai scritto, compare un riquadro arancione (*Riga 2: G ≠ C*: scritta G, rilevata C) che ti porta a quella riga: gli accordi fanno pensare a un'altra tonalità, ma a volte è giusto così. Se lo è, la ✕ del riquadro la **ignora**: scrive `{key_check: off}` prima della riga dove comincia, e quella discordanza non torna più (in cima al brano, `{key_check: off}` spegne il controllo per tutto il brano). Dopo un `{key}` scritto, gli accordi con una nota fuori da quella tonalità sono **rossi**: sono solo *potenzialmente* fuori (una dominante secondaria, come Re7 in Do, è rossa ma va benissimo);
- l'**editor visuale**, per modificare accordi, note e sillabe direttamente sullo spartito: vedi [Modificare sullo spartito](#modificare-sullo-spartito);
- **evidenziazione** della sintassi e **suggerimenti** delle direttive quando scrivi `{` (Invio o Tab per scegliere), oppure a mano con **Ctrl+Spazio**, anche a inizio di una riga vuota o dopo le prime lettere di un nome; il suggerimento scrive solo quel tag, di apertura o di chiusura (i blocchi interi si aggiungono dal menu *Inserisci*);
- quello che hai cambiato dall'ultimo salvataggio ha lo **sfondo verde** (più acceso sul testo scritto), che sparisce quando salvi;
- **Annulla** e **Ripristina** passo per passo (una parola alla volta) con i pulsanti ↶ ↷ in alto o con ⌘Z / Ctrl+Z e ⌘⇧Z / Ctrl+Y;
- la **dimensione del testo** dell'editor si cambia con **− T +** a destra nella barra sopra il testo, e l'app la ricorda;
- l'anteprima si aggiorna mentre scrivi; a sinistra del sorgente ci sono i **numeri di riga**; i **warning** sono elencati sotto l'editor, con il numero della riga, e toccandoli l'editor va a quella riga e la seleziona;
- una **scheda per ogni MusicXML** citato dal brano, in **sola lettura**: il file si vede già indentato e colorato, e il pulsante **Converti in note nel brano** scrive le sue battute nel `.chs` come note (`{start_of_notes}`), al posto del riferimento, che resta come commento per traccia (il file MusicXML non viene toccato); se il file ha **più parti** (strumenti) l'app chiede quale scrivere; controlla l'anteprima e salva;
- **Salva** (⌘S / Ctrl+S) diventa verde quando c'è qualcosa da salvare;
- il menu **Esporta e condividi** (l'icona della condivisione): **Esporta PDF** (il PDF porta con sé anche il brano: il suo `.chs` è allegato, e chi lo importa in Modern Sheet ritrova il brano da modificare; non se il brano usa file esterni o MusicXML); **Esporta in MusicXML** scrive il brano (trasposto come lo vedi) in un file da aprire in MuseScore, Dorico, Sibelius o Finale: accordi sopra barre ritmiche, note dove le hai scritte, testo, ritornelli, volte e segni; **Esporta sorgente .chs** salva il file del brano così come l'hai scritto (su iPad, iPhone e Android lo condivide); su iPad, iPhone e Android **Condividi PDF** manda il PDF a Mail, File, AirDrop, WhatsApp…; *Brano con MusicXML (.zip)* esporta il brano insieme ai suoi MusicXML;
- il menu **⋮** (altre azioni): **Salva con nome** e, in fondo, in rosso, **Elimina brano**, che elimina il brano e i suoi MusicXML dopo una conferma con l'elenco dei file.

Il **libro aperto**, al posto della matita, chiude l'editor e torna allo spartito. Ogni brano si apre con lo spartito da solo, l'editor e le linguette *Note* e *Aspetto* chiusi, anche un brano nuovo o appena importato: li apri tu quando servono.

L'app scrive da sola nel file le date `{created}` e `{modified}`.

## Modificare sullo spartito

Accordi e note si possono modificare anche **direttamente sullo spartito**, con il mouse, il touch e la tastiera, senza scrivere la sintassi. Non ci sono nelle viste **Testo** e **Accordi** (`{view: lyrics}`, `{view: chords}`, o scelte in *Aspetto*), che non mostrano le battute come sono scritte: torna alla vista *Spartito* per usarle. Quello che fai nella finestra diventa testo nel brano solo quando premi **Applica**, e si annulla con un passo (⌘Z / Ctrl+Z); **Annulla** chiude senza toccare niente e, se avevi cambiato qualcosa, prima chiede conferma.

Con il cursore dentro una sezione compare il pulsante **Modifica visuale** sopra il testo (o ⌘⇧A / Ctrl+Shift+A): si apre **una sola finestra**, larga quanto lo schermo, con la sezione intera. **Tocca un accordo** (o una battuta di accordi) e sotto compare la palette degli accordi; **tocca una nota** di un blocco `{start_of_notes}` e la palette diventa quella delle note; **tocca un accordo scritto sopra le note** e la stessa palette degli accordi agisce sull'accordo di quella nota (i pulsanti che lì non servono, come le durate e i simboli, sono spenti; Esc torna alle note). Sopra una nota senza accordo c'è un **riquadro vuoto**: toccandolo scegli il suo accordo; sulle note **Spazio** va alla nota seguente con il suo accordo da scegliere. Se il cursore era dentro un blocco di note, la finestra si apre già sulle note. *Annulla*, *Ripristina* e *Applica* valgono per tutta la sezione, accordi e note insieme. Accanto alla palette ci sono sempre gli stessi due campi, **Sillaba** e **Annotazione**, per l'accordo o la nota scelti (l'icona ⓘ ne spiega l'uso). Un blocco di note fuori da ogni sezione ha ancora il suo pulsante **Note** (⌘⇧N / Ctrl+Shift+N).

In tutta la finestra:

- lo spartito è in grande, a **pagine di 8 battute** (2 righe da 4), con *‹ Pagina 1 di 3 ›* sotto (o Pag↑ / Pag↓); la pagina segue il cursore;
- le frecce **← →** (e i pulsanti ← → della palette) scorrono le battute della sezione in ordine: dalla fine di una battuta alla seguente, anche dagli accordi alle note e viceversa (la palette cambia da sola) e sulla pagina dopo o prima;
- in alto a destra **Annulla** e **Ripristina** ↶ ↷ (anche ⌘Z e ⌘⇧Z / Ctrl+Y) per le modifiche fatte nella finestra;
- il cursore è una barra blu fra un elemento e l'altro; l'elemento scelto (quello subito prima del cursore) è evidenziato. Tocca un accordo o una nota per sceglierlo, o una battuta per metterci il cursore;
- **le sillabe**: tocca una sillaba sullo spartito (sotto le note o sotto gli accordi) e il cursore va nel campo *Sillaba*, con la sillaba già scelta: scrivi quella nuova e premi **Spazio** o **→** per passare alla nota seguente (le pause si saltano, e si prosegue anche dalle note agli accordi e sulla pagina dopo), **←** per tornare alla precedente, **Esc** per tornare allo spartito. Uno Spazio senza scrivere nulla lascia la sillaba com'è. La sillaba che stai scrivendo è evidenziata sullo spartito; una nota senza sillaba ha un **riquadro vuoto** dove andrebbe: toccalo per scriverla;
- nei campi in basso quello che scrivi **vale subito**, senza conferma, e la **X** cancella, come la ricerca della libreria; i tasti di ogni pulsante sono nel suo suggerimento.

### Accordi

Toccando un accordo, o una battuta di accordi, sotto c'è la palette degli accordi.

![L'editor visuale sugli accordi: la strofa della lezione 018, con un accordo scelto e la palette degli accordi sotto](/assets/img/app-chords-editor-it.jpg){ .shot }

- la **Tastiera**, come nelle note, è un'ottava di pianoforte (Z X C V B N M i tasti bianchi, S D G H J i neri): un tasto **cambia l'accordo scelto**: prende la nuova radice e tiene qualità e basso (con D7 scelto, G dà G7); uno spazio o un simbolo scelto diventa un accordo. Per **aggiungere** un accordo premi prima **Spazio** (il pulsante `_` o la barra spaziatrice): compare un movimento vuoto già scelto, e la radice lo trasforma in accordo. Nei brani nel vecchio formato v1 la radice aggiunge ancora un accordo dopo il cursore;
- **Basso**, accanto ai tasti, si accende e si spegne: da acceso il tasto toccato diventa il basso dell'accordo scelto (C → C/E) e ⌫ lo toglie. I tasti neri si scrivono secondo la tonalità (in Fa B♭, in Do A♯); **♯/♭** scrive la radice scelta (o il basso, con Basso acceso) con l'altro nome, A♯ ↔ B♭; **↑ ↓** (o ⇧↑ ⇧↓) spostano l'accordo di un semitono, radice e basso;
- la tendina della **qualità** (maggiore, minore, 7, maj7, m7(♭5), sus4, 6/9, 7(♯9)…) cambia l'accordo scelto lasciando radice e basso; i **simboli** prendono il posto di un accordo con la durata scelta: `/` una barra, `%` una ripetizione, `_` uno spazio non stampato (C, barra, barra, G è *C / / G*); con un simbolo scelto una radice lo sostituisce con l'accordo; **N.C.** è lo stop;
- **durata** in movimenti: *Auto* (la battuta si divide in parti uguali), ½, 1, 1½, 2, 3, 4, o i tasti `1`–`9` (`0` = auto);
- i **segni**: opzionale, anticipo, legatura, corona, rombo; nei campi la **sillaba** e l'**annotazione**;
- **Modifica** è uguale a quella delle note: **‹ Battuta** (⇧Invio) e **Battuta ›** (Invio) aggiungono una battuta prima o dopo, ← → ⌫ (all'inizio di una battuta vuota la toglie), **Duplica**, `|:` `:|` `||` sulla battuta del cursore;
- cancellando un accordo il suo testo resta nella battuta. Si riscrivono solo le righe che modifichi: commenti, direttive e il resto della sezione restano com'erano. Le battute grigie (note, MusicXML, righe speciali) si modificano come testo.

### Note

Toccando una nota di un blocco `{start_of_notes}`, sotto c'è la palette delle note.

![L'editor visuale sulle note: la melodia della lezione 018 con il testo sotto, una sillaba in scrittura e la palette delle note](/assets/img/app-notes-editor-it.jpg){ .shot }

- la **Tastiera**, il primo gruppo della palette, è un'ottava di pianoforte: tasti bianchi sotto e neri, grigi, sopra, ognuno con la sua lettera sulla tastiera del computer (il nome della nota è nel suggerimento). Si suona anche dalla tastiera del computer, come nei programmi musicali: **Z X C V B N M** sono i bianchi (do re mi fa sol la si), **S D G H J** i neri. La nota va nell'ottava più vicina alla precedente (all'inizio quella del do centrale) e i tasti neri sono diesis o bemolle secondo la tonalità (in Fa, re♭ mi♭ sol♭ la♭ si♭); accanto ai tasti, ↑ ↓ spostano la nota scelta di un semitono e 8va ↑ ↓ di un'ottava. Con ⇧ la nota si aggiunge sopra la nota scelta, sullo stesso gambo;
- nel gruppo **Pausa** ci sono la pausa, la pausa di battuta intera e il segnaposto `_`; *Accordo* (note sullo stesso gambo) è nel gruppo *Altro*;
- **durata** `1 2 4 8 6 3 5` (6 = 1/16, 3 = 1/32, 5 = 1/64), `.` il punto (di nuovo: due punti, poi nessuno; nella palette `·` e `··`), `L` la legatura (nel gruppo *Altro*, con *Gruppo*), `R` la pausa (⇧R di battuta intera);
- non servono diesis, bemolle e bequadro: ogni tasto della Tastiera scrive la sua nota e, se è naturale contro l'armatura (fa in Sol), il bequadro compare da solo; `⇧↑ ⇧↓` sposta la nota di un semitono (con ⇧⌥, Alt su Windows, di un'ottava); `↑ ↓` da soli passano all'elemento sopra o sotto: sillaba → nota → accordo salendo, il contrario scendendo (sulle righe di accordi, accordo ↔ sillaba); `←` `→` sposta, `⌫` cancella (all'inizio di una battuta senza note la toglie); **‹ Battuta** (⇧Invio) e **Battuta ›** (Invio) aggiungono una battuta prima o dopo quella del cursore; **Duplica**, `|:` `:|` `||` come sugli accordi;
- **Accordo** (tasto `K`) per le **note suonate insieme**, sempre come il blocco delle maiuscole: scrivi la nota più bassa, accendi *Accordo* e scrivi le altre (E, G), che si sovrappongono sulla stessa asta; lo spegni e torni alle note singole. Acceso senza una nota scelta, l'accordo lo inizia la prima nota che scrivi. Mentre lo costruisci, alterazioni e frecce toccano l'ultima nota aggiunta e ⌫ toglie solo quella;
- **Gruppo** (tasto `T`) per i **gruppi irregolari**, come il blocco delle maiuscole: lo accendi (la nota scelta, se c'è, ne fa già parte), inserisci le note (sullo spartito diventano viola, con il loro numero sopra), lo spegni e diventano una terzina, quintina, sestina… secondo quante sono. La **X rossa** accanto (*Sciogli gruppo*) le riporta normali;
- **tastiera MIDI**: scegli la tastiera nel menu in alto nella finestra (con l'icona della tastiera; l'app la ricorda) e suona: le note entrano dopo il cursore, con la durata scelta e scritte secondo la tonalità (in Fa il si bemolle è `Bb`, in Sol il fa diesis `F#`); con **Accordo** acceso si sovrappongono sulla stessa asta. Accanto c'è il menu del **mapping**: pad, pulsanti e manopole della tastiera possono scegliere le durate, accendere *Accordo* o *Gruppo*, muovere il cursore, annullare… I pulsanti comandati dal mapping scelto hanno il bordo arancio. I mapping si creano in *Impostazioni › MIDI › Mapping della tastiera*: tocchi un pulsante (*MIDI learn*) e premi il pad o il tasto da assegnargli. Funziona su Mac, Windows, Linux e iPad (in prova);
- nei campi l'**accordo** sopra la nota e la **sillaba** del testo;
- una **battuta nuova** nasce piena di **segnaposto** `_`, uno per movimento, che nell'editor sono trattini grigi e sullo spartito non si vedono: le note che scrivi ne prendono il posto, e se cambi la durata di una nota i segnaposto dopo si adeguano. Il pulsante **_** ne inserisce uno; un segnaposto può avere sopra un accordo e sotto una sillaba;
- le battute incomplete o troppo lunghe si colorano di arancio e la riga di stato dice quanti movimenti contengono; le note non passano mai da sole alla battuta dopo.

Un blocco con commenti o direttive al suo interno si modifica come testo: l'app te lo dice.

## Segnalare un errore

Il **pulsante rotondo** con l'insetto, in basso a destra in ogni schermata, apre *Segnala un errore*: scrivi che cosa è successo e premi **Invia**. La finestra mostra i dati tecnici che partono con il testo. L'e-mail serve solo se vuoi una risposta, e il brano aperto si allega solo spuntando la casella. Se l'invio non riesce il testo resta lì, e *Copia* lo mette negli appunti. Che cosa riceviamo e per quanto tempo lo conserviamo è nell'[informativa](/it/privacy/#segnalazioni-di-errore-facoltative).

Se qualcosa non funziona, l'app **non si blocca**: compare per qualche secondo un messaggio rosso in basso, «Qualcosa non ha funzionato…», e tutto il resto continua a rispondere, anche durante una serata. Puoi riprovare l'azione, oppure premere **Segnala** nel messaggio: l'errore è già nei dati tecnici della segnalazione.

## Sincronizzazione

Al primo avvio l'app ti chiede se la vuoi **chiara** o **scura**; poi in *Impostazioni › Generale › Aspetto dell'app* scegli il tema **chiaro**, **scuro** o **come il sistema** (predefinito); gli spartiti restano su carta bianca.

La libreria è sempre **locale**: l'app funziona anche senza rete. In *Impostazioni › Sincronizzazione* puoi tenerla allineata con:

- **Google Drive**: *Collega*, poi inserisci il codice mostrato su google.com/device. L'app vede solo i file che crea lei, in una cartella "Modern Sheet" del tuo Drive (il nome si può cambiare).
- **una cartella**: per esempio dentro iCloud Drive, Dropbox o Google Drive per desktop, il cui programma la porta sugli altri computer.

Mentre lavora, sull'icona in alto un bollino dice a che punto è (`234/500` brani) e i brani nuovi compaiono man mano. La sincronizzazione parte all'avvio, dopo ogni salvataggio, ogni 5 minuti e con *Sincronizza ora*. Non si perde nulla: se lo stesso brano cambia su due dispositivi restano **entrambe le versioni**, e i file cancellati finiscono nel **cestino** (dell'app o di Drive). Collegando un secondo dispositivo, l'app scarica prima quello che c'è già e poi aggiunge solo i brani mancanti. L'icona nella barra della libreria è **arancio e gira** mentre lavora, **verde** quando ha finito, **rossa** se c'è un problema e grigia se la copia remota non è raggiungibile; il suggerimento dice quanti brani sul totale.

## Importare brani

Il pulsante **Importa** nella barra della libreria apre una finestra: **scegli un file** (`.chs`, `.zip`, ChordPro, `.txt`, MusicXML, la pagina HTML di iReal Pro, PDF) **oppure incolla un link** (iReal Pro, chordsheet.com o il sito di un plugin installato). La finestra dice che cosa ha trovato e il brano va nella cartella aperta. Con la casella **File esterno** il file non viene convertito: è copiato così com'è nella libreria, con un brano che lo mostra (vedi sotto); per un PDF è l'unico modo, salvo un **PDF di Modern Sheet**: contiene il brano, che si importa da modificare con il tag `pdf` (se spunti *File esterno*, l'app chiede se vuoi comunque importarlo come brano modificabile; se rispondi di no, il PDF resta com'è ma il brano prende comunque titolo, artista, tonalità, tempo e tag che c'erano, e sotto ha tutto il resto del brano commentato con `#`: togli i `#` e torna il brano scritto).

- **Da ChordPro**: scegli un file `.cho`, `.crd`, `.chopro`, `.chordpro` o `.pro`. Parole, accordi, sezioni e tablature restano, e il brano si apre nella vista **Testo**: ChordPro non ha le battute. Se vuoi farne uno spartito, aggiungi le stanghette e togli `{view: lyrics}`.
- **Da testo con gli accordi sopra**: scegli un file `.txt` scritto come sui siti di accordi: una riga di accordi sopra ogni riga di parole. Ogni accordo finisce sulla sua sillaba; le righe come *Intro:*, *Strofa 1*, *Rit.* diventano sezioni, e gli accordi in **Do Re Mi** (anche `DO7+`, `SI7/4`) diventano lettere. Il brano si apre nella vista **Testo**, come un ChordPro.
- **File .chs o .zip**: un `.chs` va nella cartella aperta con i MusicXML che cita, senza sovrascrivere nulla. Uno **`.zip`** con un brano porta con sé anche i suoi MusicXML (utile su iPad e Android); uno `.zip` con più brani, per esempio una libreria esportata, finisce in una nuova cartella con il nome dell'archivio.
- **Esporta la libreria** (*Impostazioni › Cartelle*): tutti i brani e i MusicXML in un `.zip`, con le cartelle: un backup, o il modo per passare a un altro dispositivo.
- **Esporta una cartella**: dal menu ⋮ della cartella, *Esporta in .zip*: i suoi brani, con le sottocartelle e i MusicXML che citano, in un `.zip` da mandare a qualcuno o da importare altrove.
- **Da chordsheet.com**: il file `.txt` con il sorgente del brano oppure il suo **link pubblico** (`https://www.chordsheet.com/public/…`). Non serve il login. Tonalità, BPM e metro non sono nel sorgente: aggiungili nell'intestazione, oppure scrivili in cima al file `.txt` come commenti con i nomi del sito (`# Key: E Major`, `# BPM: 120`, `# Time signature: 3:4`, `# Tags: …`): l'importazione e la bozza li leggono. Per importare tutto il tuo account c'è lo [strumento a riga di comando](https://github.com/supermariolabs/modernsheet/tree/main/tools/chordsheet_import) (richiede Python).
- **Da MusicXML**: un lead sheet esportato da MuseScore, Dorico, Sibelius, Finale o un altro programma di notazione (`.musicxml`, `.xml` o `.mxl`). Scegli il file nella finestra *Importa*: gli accordi si prendono da soli dalla parte che li contiene; nella finestra scegli da quale parte prendere le **note** (di solito la melodia), oppure **Nessuna** per importare solo gli accordi, e le **battute** da importare (dalla – alla); l'**anteprima** sotto mostra le battute come verranno importate. Dove la parte scelta ha delle note, le battute diventano note con gli accordi sopra e il testo; le altre restano righe di accordi. Sezioni, ritornelli, volte, segni, tonalità, tempo, titolo e autori vengono dal file; senza nomi di sezione, le sezioni si dividono alle doppie stanghette (A, B, …).
- **Battute da un MusicXML nel brano aperto**: nell'editor, *Inserisci › Da MusicXML* apre la stessa finestra e mette le battute scelte al cursore. Puoi **convertirle in note del brano** (il file non serve più) o **mantenere il file MusicXML**: il brano lo cita con una riga `{musicxml}` e il file viene copiato accanto al brano.
- **File esterno**: un brano che non hai ancora il tempo di scrivere, in un file di testo (per esempio il testo con gli accordi sopra, un file ChordPro o un sorgente di chordsheet.com) o in un PDF. Nella finestra *Importa* scegli il file e spunta **File esterno**: il file viene copiato così com'è e diventa un brano con la riga `{ext}`, che mostra il file così com'è; nella libreria un piccolo riquadro dice il tipo del file (PDF, ChordPro, ChordSheet, TXT). Quando hai tempo scrivi le sezioni: compaiono dopo il file, con il nastro «Bozza»; a brano finito togli la riga `{ext}`. Se il file è un sorgente di chordsheet.com, un file ChordPro o un testo con gli accordi sopra, sopra lo spartito c'è il pulsante **Importa come brano**: lo converte in un nuovo brano nella stessa cartella, nella tonalità in cui lo stai vedendo (con la trasposizione), e lo apre; il brano col file esterno resta. Un PDF non cambia tonalità, salvo un **PDF di Modern Sheet**: trasponendo con − e + al posto delle pagine compare il brano che il PDF porta con sé, nella nuova tonalità; le note scritte sul PDF intanto sono nascoste (in *Aspetto › Pagina › Note sul PDF* puoi mostrarle lo stesso) e tornano visibili quando riporti la trasposizione a 0. Vedi [File esterno](../formato/#file-esterno).
- **Da iReal Pro**: condividi un brano o una playlist da iReal Pro. Nella finestra *Importa* scegli la pagina `.html` esportata oppure incolla il link (`irealb://…`), poi **Importa**. Ogni brano diventa un `.chs` con sezioni, ritornelli, volte e segni; una playlist finisce in una nuova cartella. I brani da controllare hanno il tag `#import_warn`. Modern Sheet non è affiliato a iReal Pro né a Technimo LLC, e neppure a chordsheet.com.
- **Da un sito, con un plugin**: un **plugin** insegna a *Importa* a leggere i link di un sito, cioè quale parte della pagina contiene il brano e in che forma (accordi sopra le parole, ChordPro…). Installalo in *Impostazioni › Plugin › Installa plugin…* scegliendo il suo file `.zip` (o `plugin.json`); poi incolla in *Importa* il link di una pagina di quel sito e premi **Importa**. Un plugin è fatto solo di regole, senza codice, quindi non può fare altro che leggere quella parte della pagina; sta su questo dispositivo e non si sincronizza. Con lo stesso `id` un plugin nuovo aggiorna quello installato; l'interruttore lo spegne senza toglierlo. Il formato, per chi vuole scriverne uno, è descritto nel [repository](https://github.com/supermariolabs/modernsheet/blob/main/SPEC.md#9h-importazione-da-link-con-i-plugin), con un esempio in `examples-import/esempio_plugin.zip`.

## Comandi MIDI

Se suoni con tastiere o expander, un brano può portare con sé i suoi **suoni**: in un blocco `{start_of_midi}` scrivi i messaggi (cambio di programma, banco, volume, effetti, SysEx; la sintassi è nel [formato .chs](/it/formato/#comandi-midi)) e l'app li invia **quando apri il brano**. Collega lo strumento (USB o interfaccia MIDI) e sceglilo in *Impostazioni › MIDI* come dispositivo di output predefinito; se ne hai più d'uno, dai un **nome** a ogni porta (*Nomi delle porte*) e usalo nel brano con `port Nome`; un breve messaggio conferma l'invio o dice cosa non va. Il pulsante **MIDI**, sopra lo spartito, li invia di nuovo, per esempio dopo aver acceso lo strumento. Funziona su Mac, Windows, Linux e iPad (in prova); su Android non ancora.

Una **pedaliera MIDI** (o un pad, un pulsante) può **girare le pagine**: in *Impostazioni › MIDI › Cambio pagina* scegli il dispositivo, tocca **Impara** accanto a *Indietro* o *Avanti* e premi il pedale. Da lì fa quello che fanno le frecce, nella modalità dello schermo intero che hai scelto, anche dal vivo nelle setlist.

La tastiera MIDI serve anche a **scrivere le note** nell'editor visuale, con i **mapping** che assegnano pad e pulsanti a durate, *Accordo*, frecce e annulla: vedi [Note](#note) qui sopra. Il mapping è **uno solo** per note e accordi: i pulsanti in comune (Modifica, ↑ ↓, `_`) rispondono allo stesso pad nelle due palette, e si possono mappare anche quelli solo degli accordi (♯/♭, Basso, le durate in movimenti, i simboli e i segni); la finestra del mapping li divide in *Note e accordi*, *Solo note* e *Solo accordi*. Sulle righe di accordi le note suonate non entrano. I mapping si creano in *Impostazioni › MIDI › Mapping della tastiera*.

## Su iPad, iPhone e Android

Su iPad, iPhone e Android la libreria sta dentro l'app: le cartelle dei brani e dei PDF non si scelgono, e per avere i brani anche altrove si sincronizza con Google Drive.

- Su **iPad e iPhone** la libreria si vede anche nell'app **File**, in *Sul mio iPad › Modern Sheet*: puoi trascinarci dentro i brani. Con Google Drive è la cartella *Modern Sheet (Google Drive · account)*.
- I PDF e i sorgenti si mandano ad altre app con **Condividi** (vedi [L'editor](#leditor)).

## Impostazioni

Lingua (italiano o inglese), cartella dei brani, cartella per i PDF, opzioni di visualizzazione predefinite (tema, griglia, spazio fra le righe, dimensioni di pentagramma, accordi, testo e annotazioni, sigle, nomi delle note, colori), sincronizzazione, dispositivo MIDI di output, nomi delle porte e mapping della tastiera. Un brano può fissare il suo spazio fra le righe e le sue dimensioni (`{row_spacing}`, `{staff_size}`…), che valgono sopra le impostazioni. Le impostazioni restano salvate sul dispositivo.
