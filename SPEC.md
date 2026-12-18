# SPEC — Modern Sheet: formato `.chs` e motore di rendering

> Versione 0.124.3 — 18 dicembre 2026 (0.124.3: nel PDF della scaletta le due righe piccole di un brano, a sinistra artista e nota e a destra «−2 · da C · spartito in C», non si sovrappongono più: quella di destra occupa al massimo metà colonna e quella di sinistra si ferma prima, con «…»; 0.124.2: «tonalità della serata» diventa «tonalità in cui suoni», non è una tonalità di tutta la serata ma quella di ogni brano; 0.124.1: gli avvisi con un pulsante spariscono da soli e hanno Ok; 0.124.0: un errore non ferma mai l'app, si vede in un messaggio con Segnala, §8.2h; 0.123.7: nelle setlist ogni cambio di tonalità lo dice con Annulla, e un clic arrivato due volte non sposta né fa chiudere l'app; 0.123.6: Invio conferma le finestre con un campo di testo; 0.123.5: le copie di conflitto delle setlist in rosso, con l'etichetta Conflitto; 0.123.4: le card delle setlist dicono quando sono state modificate; 0.123.3: la trasposizione sbloccata dello spartito si sposta in una barra sopra l'anteprima, la riga della setlist torna come prima; 0.123.2: bloccare o sbloccare la trasposizione non sposta più gli elementi della riga; 0.123.1: nelle setlist − / + spostano la tonalità in cui suoni e lo spartito con lei; *Sblocca trasposizione* nel menu della riga sposta lo spartito da solo (§8.2d); 0.123.0: nelle setlist la tonalità in cui suoni separata dalla trasposizione dello spartito, con il badge dello strumento, e la scelta di cosa stampare nella scaletta (§8.2d); 0.122.0: cartelle di setlist, *Sposta* e *Duplica* con «Copia di…» (§8.2d); 0.121.3: ogni brano si apre chiuso, senza editor e con *Note* e *Aspetto* chiusi, anche i nuovi e gli importati (§8.2); 0.121.2: *Aspetto* mostra lo stile e il font in cui un PDF di Modern Sheet trasposto è ridisegnato, e lo stile provato lì vale (§2.2c); 0.121.1: un PDF di Modern Sheet trasposto ha le note sul PDF nascoste di base, non tolte: *Mostra* le disegna sopra il brano ridisegnato (§2.2c); 0.121.0: `{pdf_notes: show|hide}` e *Aspetto › Pagina › Note sul PDF*, per vedere il PDF senza le note scritte sopra (§2.2d); 0.120.0: un PDF di Modern Sheet come file esterno si traspone: trasposto si vede il brano allegato, ridisegnato nella nuova tonalità (§2.2c); 0.119.1: nelle schede della libreria artista, tonalità, metro e BPM sempre presenti, con un segnaposto attenuato se il brano non li dice (§8.2); 0.119.0: in vista Testo lo stile di base è Clean con il font Legible, se il brano non dice il suo `{theme}` o `{font}` (§4.9); 0.118.1: `tools/make_plugin.py`, il `.zip` di un plugin dal suo JSON (§9h); 0.118.0: importazione da link con un elenco comune di importatori e i **plugin**, regole senza codice per leggere le pagine di un sito, in *Impostazioni › Plugin* (§9h); 0.117.6: ↑/↓ nell'elenco dei suggerimenti: il cursore rimesso a posto a ogni tasto, non a tasti alterni (§8.2); il log di sviluppo registra gli spostamenti del cursore (§8.2f); 0.117.5: con l'elenco dei suggerimenti aperto ↑/↓ non spostano più il cursore dell'editor, anche quando il tasto arriva all'app prima che il campo sposti il cursore (§8.2); 0.117.4: PDF di Modern Sheet: il brano importato prende il nome dal titolo, *File esterno* riparte non spuntato a ogni file, un brano vuoto non si allega (§7, §8.2g); 0.117.3: la palette *Note* più compatta, su una riga anche su iPad (§2.2d); 0.117.2: come file esterno, sotto i dati c'è anche il resto del sorgente, commentato (§8.2g); 0.117.1: un PDF di Modern Sheet importato come file esterno dà al brano i dati del suo `.chs` (§8.2g); 0.117: il PDF di un brano porta con sé il suo `.chs`, allegato; importandolo l'app lo riapre come brano, con il tag `pdf` (§7, §8.2g); 0.116.6: con evidenziatore, cancella, penna e *Sposta* la pagina non scorre, come con *A mano*; si scorre con la mano (§2.2d); 0.116.5: la mano senza sfondo, come gli altri pulsanti; scelta la dice il bordo di *Scorri* (§2.2d); 0.116.4: *Scorri*, la mano che toglie lo strumento e fa scorrere la pagina, scelta all'apertura di *Note* (§2.2d); 0.116.3: con *A mano* la pagina non scorre, il pennino scrive e basta; i tratti brevissimi non si perdono (§2.2d); 0.116.2: la sotto-palette *Gomma* si chiama *Cancella*, con le scelte *Gomma* e *Cancellino* (§2.2d); 0.116.1: il menu della *Gomma* chiuso mostra solo l'icona (§2.2d); 0.116: nella *Gomma* un menu tra gomma e cancellino, `{whiteout}` (§2.2d); 0.115.1: i colori in un menu a tendina; il grigio matita per penna e a mano (§2.2d); 0.115: la grandezza di evidenziatore, penna, a mano e gomma è un numero tra − e + (§2.2d); 0.114.3: *Penna*, *Sposta* e *Scrivi* solo icone (§2.2d); 0.114.2: la *Gomma* cancella anche le note della penna (§2.2d); 0.114.1: la sotto-palette *Gomma*, tre grandezze, toglie pennellate e tratti scritti a mano; *A mano* dopo *Testo*, blu e sottile di base (§2.2d); 0.114: la sotto-palette *A mano* per scrivere a mano sopra un PDF esterno con il pennino, negli inchiostri della penna e tre tratti, `{ink}` (§2.2d); 0.113.4: con *Sposta* un doppio clic su una nota la apre per correggerla (§2.2d); 0.113.3: la penna parte blu e piccola, e correggere una nota non cambia più l'inchiostro e la grandezza della penna (§2.2d); 0.113.2: una nota a penna conclusa con un tocco accanto passa allo strumento *Sposta* (§2.2d); 0.113.1: una cornice attorno alla nota sotto il puntatore con la penna e con *Sposta*; mentre si scrive una nota, inchiostro e grandezza la cambiano (§2.2d); 0.113: le note a penna si scrivono e si correggono direttamente sul PDF e si spostano con lo strumento *Sposta*; tolto *Fine* (§2.2d); 0.112: le note sopra un PDF esterno hanno due sotto-palette, *Evidenziatore* e *Testo*, con la penna che scrive a mano in blu, nero o rosso, `{pen}` (§2.2d); 0.111.2: il pulsante dell'evidenziatore si chiama *Note* e ha la freccina apri/chiudi come *Aspetto* (§2.2d); 0.111.1: evidenziatore, ripassando sulle stesse parole l'inchiostro si somma invece di lasciare buchi; *Ripristina* accanto ad *Annulla* (§2.2d); 0.111: l'evidenziatore sopra le pagine di un PDF esterno, `{highlight}` e il pulsante *Evidenziatore* nell'app (§2.2d); 0.110.2: la palette dell'editor visuale centrata davvero, nella finestra (§8.2); 0.110.1: nell'editor visuale la palette è centrata (§8.2); 0.110: sul desktop la finestra si riapre con la dimensione e la posizione dell'ultima volta (§8.2); 0.109.1: le righe delle schede della libreria allineate anche senza tag, tonalità o date (§8.2); 0.109: nei risultati di una ricerca la cartella di ogni brano, che un clic apre (§8.2); 0.108.5: cancellata una ricerca senza risultati, la libreria a volte restava vuota (§8.2); 0.108.4: `{ext: file}` senza `$tmp=`, che resta accettato (§2.2c); 0.108.3: nella scheda di un brano l'etichetta del file esterno passa dal titolo ai tag, come prima etichetta (§2.2c); 0.108.2: nel pannello *Aspetto* di un brano che è solo un file esterno, disattivate le opzioni che non fanno nulla (§2.2c); 0.108.1: corretto *Importa*, che si fermava per un errore del log di sviluppo, solo avviando da progetto; 0.108: *Importa* apre una sola finestra per file e link, con la casella *File esterno* che copia il file così com'è e crea un brano `{ext}` invece di convertirlo (§8.2g); 0.107: la direttiva `{draft}` diventa `{ext}` (file esterno; `{draft}` si legge ancora); nella libreria un riquadro col tipo del file (PDF, ChordPro, ChordSheet, TXT) al posto del nastro; il nastro «Bozza» passa dalle pagine del file a quelle delle sezioni scritte dopo nel `.chs` (§2.2c); 0.106.2: il completamento scrive solo il tag di apertura o di chiusura, mai blocchi interi; l'elenco aperto segue il cursore se si sposta (§8.2); 0.106.1: i pulsanti dello schermo intero meno trasparenti, opacità 40% invece di 25%; 0.106: la setlist tiene la trasposizione in semitoni, non la tonalità di arrivo; *Apri il brano* lo apre nella tonalità in cui suoni e − e + lì cambiano la setlist; ogni cambio nel log di sviluppo (§8.2d); 0.105: nella setlist *Condividi › PDF completo*, la scaletta e tutti i brani nelle tonalità in cui suoni (§8.2d); 0.104.4: nel PDF della scaletta a due colonne il set dopo un break riparte dalla colonna successiva, se c'è spazio (§8.2d); 0.104.3: nella setlist − e + vanno avanti come la trasposizione del brano, da −5 a −6 e non a +6 (§8.2d); 0.104.2: la nota per la serata di un brano della setlist sopra il titolo del suo spartito, come un'annotazione (§8.2d); 0.104: un accordo lungo seguito da uno corto si avvicina al precedente invece di far prendere alla battuta due slot (§4.2); 0.103.3: *Aspetto › Salva nel brano* è rosso quando ci sono modifiche in prova; 0.103.2: la tonalità rilevata di un blues che inizia o finisce sul I7 è quella del I7, non una quarta sopra (§8.2e); 0.103.1: nella setlist la riga selezionata è a colori invertiti; all'apertura nessuna è selezionata e i brani aggiunti vanno in fondo, dopo la selezionata se ce n'è una; 0.103: nella setlist *Aggiungi break*, pause programmate fra i brani, anche nel PDF della scaletta (§8.2d); 0.102.1: PDF della scaletta in stile Clean con il font Leggibile, artista sotto il titolo, tonalità come nell'app, due colonne oltre 15 brani; 0.102: nella setlist *Condividi*, PDF della scaletta e setlist con i brani in un `.zip` per un altro utente (§8.2d); 0.101.3: *Esporta sorgente .chs* nel menu Esporta e condividi, anche su desktop; 0.101.2: una bozza si importa come brano nella tonalità mostrata; 0.101.1: la ricerca parte dalla cartella aperta; nella cartella Setlist filtra le setlist invece di mostrare i brani; 0.101: `==parole==` evidenzia il testo cantato e le righe `{text}` come le annotazioni (§2.4d); 0.100.3: le card di cartelle, Esempi e Setlist si aprono cliccando in qualunque punto, il ⋮ resta a parte; 0.100.2: ambra dell'app `#F49F0A` per cartelle e avvisi; 0.100.1: nella finestra di benvenuto il tema scelto si vede subito su tutta l'app e si conferma con un pulsante; 0.100: al primo avvio si sceglie il tema chiaro o scuro, con un'immagine di ciascuno (§8.2); 0.99.2: grigi di bordi e testi attenuati più contrastati; 0.99.1: sfondi sempre grigi; 0.99: schema di colori dell'app Dark Teal, Teal, Frosted Mint, Baltic Blue, Bubblegum Pink (§8.2); 0.98.1: il nastro delle bozze nel rosso del pulsante delle segnalazioni; 0.98: tema chiaro, scuro o come il sistema (predefinito) per tutta l'app (§8.2); 0.97: una sola palette di colori per tutta l'app, `src/palette.py` (§8.2), e colori per tipo di sezione più chiari (§4); 0.96: nella setlist una colonna con la tonalità effettiva di ogni brano, anche senza `{key}` (§8.2d); 0.95.1: le finestre di *Inserisci* hanno l'aspetto della palette degli editor visuali (§8.2); 0.95: una cartella cancellata si cancella subito anche su Drive in una sola chiamata, non file per file dalla sincronizzazione (§8.3b); 0.94.1: cancellare, rinominare o spostare durante una sincronizzazione la mette in pausa e la fa ripartire subito dopo (§8.3b); 0.94: Ctrl+Spazio apre a mano i suggerimenti delle direttive (§8.2); 0.93.1: i suggerimenti del completamento sull'ultima riga si vedono interi e si possono cliccare, prima erano tagliati dove finiva il testo; 0.93: log di sviluppo in `out/devlog/` quando l'app gira dal progetto (§8.2f); 0.92.1: con `flet run --ios` la libreria resta nella cartella dati del computer invece di cercare i Documenti dell'iPad, `/var/mobile/…`, che lì non esistono (`main.home_on_this_machine`); 0.92: una bozza il cui testo può diventare un brano, sorgente di chordsheet.com o accordi sopra le parole, ha il pulsante *Importa come brano* (§2.2c); 0.91.5: una bozza di testo con le righe che finiscono alla Windows (\r\n) si traspone tenendole così (`transpose_text`); 0.91.4: le *Impostazioni* si aprono di nuovo, la scelta del font le bloccava con un errore; 0.91.3: su desktop Esc in schermo intero non lascia più l'app a metà, finestra e app escono insieme (§8.2); 0.91.2: nello stile Griglia due box di sezione affiancati hanno uno spazio fra loro invece di toccarsi (§4.0, `header_width`); 0.91.1: nello stile Griglia la prima riga di una sezione è più vicina all'etichetta, se sopra non ha annotazioni o altro (§4.0); 0.91: nello stile Griglia l'intestazione è più compatta, i dati del brano su una riga e il titolo un po' più piccolo (§4.0); 0.90: lo stile Griglia ha di base accordi più grandi e righe più vicine, quelli che prima erano 150 % e 80 % (§4.0); 0.89: nello stile Griglia le sezioni sono colorate come negli altri stili, un colore o per tipo, anche nelle bozze da chordsheet.com, e *Sezioni* in *Aspetto* è attivo; «Ponte» di chordsheet.com è un bridge (§4.0); 0.88.2: con accordi o annotazioni ingranditi le annotazioni salgono sopra gli accordi invece di coprirli (§2.4b); 0.88.1: *Rinomina cartella* durante una sincronizzazione lunga la ferma dopo il file in corso e rinomina subito, invece di aspettare e rinunciare (§8.2); 0.88: la griglia di una bozza da chordsheet.com segue le opzioni di *Aspetto* che hanno senso su di essa (dimensioni di accordi e annotazioni, righe, battute, sigle, font); quelle senza effetto sulla griglia restano disattivate nel pannello (§2.2c); 0.87: trasponendo in su gli accordi prendono i diesis (`C` +1 → `C#`), in giù i bemolli (`D` −1 → `Db`), anche la tonalità quando esiste scritta così (§5); 0.86.3: la tonalità di chordsheet.com anche con le alterazioni fra parentesi, `# Key: E Minor (1 #)` (§9); 0.86.2: *Importa › Bozza* di un sorgente di chordsheet.com prende l'intestazione dalle proprietà scritte come commenti (§2.2c); 0.86.1: nel sorgente di chordsheet.com le proprietà del brano anche come commenti in cima, `# Key: E Major`, `# Tags: …`, per l'importazione e le bozze (§9); 0.86: stile **Griglia**, `{theme: grid}`: righe di celle di accordi senza pentagramma, chiave e armatura, etichette in un riquadro col bordo, titolo in maiuscolo, sempre la vista Accordi (§4.0); una bozza `.txt` che è il testo di un brano di chordsheet.com si converte come nell'importazione e si disegna come griglia in questo stile, col nastro (§2.2c); 0.85.1: nel menu *Importa* la prima voce è *Da file…*, con i formati su una seconda riga: prima usciva dal menu; 0.85: la bozza in testo si traspone con il brano, accordi riconosciuti nelle righe di soli accordi (§2.2c); 0.84.1: pyjnius nella build Android, per le bozze in PDF; 0.84: bozza in PDF su ogni piattaforma, ciascuna con il suo lettore PDF di sistema: Windows.Data.Pdf, Poppler su Linux, PdfRenderer su Android (§2.2c); 0.83: bozza in PDF, le pagine disegnate dal renderer della piattaforma, `pdf_pages.py`: Quartz su macOS e iPad, altrove una pagina che dice che non è ancora implementato (§2.2c); 0.82: bozza, `{draft}` e `{draft: $tmp=file.txt}`, con nastro sulla scheda e sulle pagine del file, *Importa › Bozza (.txt)* e *Inserisci › Bozza* (§2.2c); 0.81: import da MusicXML con battute da – a e anteprima disegnata, e *Inserisci › Da MusicXML* nel brano aperto, convertite in note o lasciate nel file con una riga `{musicxml}` (§9g); 0.80: `{voicings: hide|show|all}` e *Aspetto › Accordi e note › Voicing*: le tastiere dei voicing sul foglio, quelle scritte o tutti gli accordi la prima volta che compaiono (§2.4c); 0.79: a schermo intero per pagine con *Pagina intera* la pagina si mostra fino all'ultima sezione, senza lo spazio vuoto prima del piè di pagina (§8.2); 0.78: la tastiera del voicing compare anche toccando l'accordo (tablet) e, senza voicing scritto, mostra le note dell'accordo dalla tonica con la mano destra (§2.4c); 0.77: voicing per pianoforte, `[C7 $left=3,7 $right=9,b5]`: i gradi di ciascuna mano, mostrati su una piccola tastiera sopra l'accordo passando con il mouse nell'anteprima, non nel PDF (§2.4c); 0.76: un solo mapping MIDI per note e accordi (§2.12c): le azioni in comune valgono nelle due palette con lo stesso evento, quelle solo degli accordi (♯/♭, Basso, durate in movimenti, simboli, segni) si possono mappare, e la finestra del mapping le divide in tre parti; 0.75.1: nella palette degli accordi *Qualità* prima di *Durata* (§8.2); 0.75: la palette degli accordi come quella delle note (§8.2): Tastiera di pianoforte per radice e basso (tasti neri secondo la tonalità, ♯/♭ per l'altro nome), ↑ ↓ e ⇧↑ ⇧↓ trasportano l'accordo di un semitono, *Modifica* comune alle due palette (‹ Battuta ← → ⌫ Battuta › Duplica `|:` `:|` `||`, anche sulle note), Simboli e Segni in basso, griglia senza buchi; 0.74.11: il suggerimento di *Legatura* dice che è una legatura di valore, nota scelta legata alla seguente della stessa altezza (§2.12c); 0.74.10: con *Gruppo* acceso le note prendono il posto dei segnaposto come le altre; fatto il gruppo, il tempo che risparmia torna segnaposto, e sciogliendolo lo riprende: la battuta resta della sua durata (§2.12c); 0.74.9: la palette delle note è una griglia senza buchi: Tastiera e Altro a sinistra, Modifica \| Pausa, Durata e i campi a destra, bordi allineati (§2.12c); 0.74.8: nell'editor delle note ↑ ↓ e ⇧↑ ⇧↓ spostano la nota di un semitono, cromaticamente (§2.12c); 0.74.7: nell'editor delle note niente più ♯ ♭ ♮, né pulsanti né tasti: la Tastiera scrive le alterazioni, il bequadro contro l'armatura viene da sé (§2.12c); 0.74.6: nella palette delle note ↑ ↓ accanto a 8va ↑ ↓ nella Tastiera, ♯ ♭ ♮ in *Altro*, tolto il gruppo *Altezza* (§2.12c); 0.74.5: nella palette delle note il gruppo *Inserisci* non c'è più: pause e segnaposto nel nuovo gruppo *Pausa*, *Accordo* in *Altro*, i pulsanti C D E F G A B tolti (§2.12c); 0.74.4: nella palette delle note *Durata* ha le figure, `·` e il nuovo `··` (doppio punto); legatura e gruppo vanno nel gruppo provvisorio *Altro* (§2.12c); 0.74.3: nella palette delle note *Durata* sta sotto *Modifica*, accanto alla Tastiera, alta quanto i due gruppi (§2.12c); 0.74.2: il gruppo *Modifica* delle note è ‹ Battuta (prima, anche ⇧Invio), ← → ⌫, Battuta › (dopo, Invio); ⌫ toglie anche una battuta di soli segnaposto (§2.12c); 0.74.1: la Tastiera è il primo gruppo della palette delle note e i tasti mostrano la loro lettera sulla tastiera del computer (§2.12c); 0.74: nell'editor visuale delle note la **Tastiera**, un'ottava di pianoforte (bianchi sotto, neri grigi sopra) che si suona anche con i tasti Z X C V B N M / S D G H J, con le note scritte secondo la tonalità; le lettere A–G non scrivono più note dalla tastiera del computer (§2.12c); 0.73.2: nei campi degli editor visuali (accordo, sillaba, annotazione) quello che si scrive vale subito, senza il pulsante ✓; resta la X per cancellare (§2.12c); 0.73.1: nell'editor visuale **↑ ↓ scelgono l'elemento sopra o sotto** (sillaba, nota, accordo), la nota si sposta con ⇧↑ ⇧↓ e di un'ottava con ⇧⌥↑ ⇧⌥↓ (§2.12c); 0.73: **segnaposto `_`** nelle note scritte, con la durata come una pausa: tiene il tempo e non si stampa, può avere accordo, annotazione e sillaba; nell'editor visuale le battute nuove nascono piene di segnaposto, uno per movimento, e le note scritte ne prendono il posto (§2.12b, §2.12c); 0.72.6: **dimensione del testo dell'editor** con − T + nella barra sopra il sorgente, ricordata dall'app (§8.2); 0.72.5: nel pannello *Aspetto* il testo dei pulsanti è centrato in altezza; 0.72.4: in schermo intero l'uscita è solo un'icona, la barra occupa meno spazio (§8.2); 0.72.3: il pannello *Aspetto* con i riquadri e i pulsanti della palette dell'editor visuale, affiancati invece di righe larghe (§8.2); 0.72.2: più battute per riga di quante ne stanno nella pagina diventano meno, **uguali in ogni riga**, con un avviso, invece di righe irregolari (§2.10); 0.72.1: su telefoni e tablet la barra dello schermo intero e il pulsante delle segnalazioni stanno dentro le barre di sistema, e su uno schermo stretto la barra va a capo invece di uscire a sinistra (§8.2); 0.72: **vista Accordi**, il brano come griglia di accordi senza note né testo, `{view: chords}`, *Aspetto › Pagina › Vista › Accordi*, `--view chords` (§4.9b); 0.71: **importazione da MusicXML** di un lead sheet come brano nuovo, con la parte degli accordi trovata da sola e la parte delle note scelta in una tendina, o nessuna (§9g); 0.70: **esportazione in MusicXML** dal menu *Esporta e condividi* del brano e con `--musicxml` (§9f); 0.69.1: l'editor visuale delle note legge anche una riga che comincia con la sua volta, `{volta: 2} [D]R* | …` (§2.12c); 0.69: **cambio pagina da MIDI** con pedaliera, pad o pulsante imparati in *Impostazioni › MIDI* (§8.2b); il mapping della tastiera segue l'ordine della palette e sugli accordi valgono frecce e annulla (§2.12c); 0.68.1: schermo intero con le modalità *Pagina* e *Continua*, ognuna con *Pagina intera* e *Larghezza*, porzioni fra le righe, zoom solo nella continua (§8.2); *Aspetto › Pagina* con Colonne (1 o 2) e Pagina (verticale o orizzontale) per entrambe le viste, `{orientation}`, tolta *Una pagina* (§4.2); MusicXML con più parti, `part=…` e sigle da un'altra parte (§2.12); editor visuale non più sperimentale, largo quanto lo schermo, sillabe una dopo l'altra (tocco sulla sillaba, Spazio/→/←), le frecce ← → scorrono tutte le battute della sezione, accordi e note, anche cambiando pagina; interruttore **/ Basso** e tendina della **qualità** nella palette degli accordi (§8.2); figura `64` (semibiscroma, §2.12b); 0.68: libreria a card con la **griglia piena**, le lettere A–Z anche a metà riga (§8.2); **formato v2** (§2.14): i simboli `[_]` `[/]` `[%]` al posto di un accordo, con la loro durata come un accordo, lo stop `[N.C.]`, niente più colpi `[C,,]`; i file v1 si leggono come prima e si convertono con *Aggiorna il formato* (§2.4); **link di riferimento** `{link: URL | nome $pdf}`, pulsanti nell'app e, con `$pdf`, cliccabili nel PDF (§2.2); **un solo editor visuale** per la sezione (con l'accordo sopra una nota e la sua annotazione, e un pulsante ✓ nei campi): toccando una nota la palette delle note, toccando un accordo quella degli accordi, con annulla e *Applica* comuni (§8.2, `src/visual_editor.py`); le **annotazioni sugli accordi delle note** si vedono (§2.12b); 0.67.1: le modifiche non salvate si segnano con un'icona (foglio con la penna, verde) invece del `●`; **esporta una cartella** in `.zip` dal suo menu ⋮ (§8.6); le schede della libreria leggono la tonalità come il parser (§2.8); 0.67: nella **vista Testo** niente editor visuali di note e accordi (§8.2); senza `{key}` l'intestazione non scrive più *Key C* (§4.1) e il brano ha un **warning**; le importazioni senza tonalità scrivono quella rilevata dagli accordi (§2.8); **tonalità rilevata dagli accordi** in automatico quando si apre l'editor, con i cambi di tonalità, mostrata nella barra sopra il sorgente con le **discordanze** dai `{key}` scritti, che si possono **ignorare** (`{key_check: off}`, §2.2); gli accordi fuori dalla tonalità dell'ultimo `{key}` sono rossi nell'editor (§8.2e, `keyfind.py`); l'**autocompletamento** dei blocchi (sezioni, note, MIDI) scrive lo stesso blocco del menu *Inserisci*, con il contenuto d'esempio, e non perde più il cursore (§8.2); una sezione **spezzata fra due pagine** ripete in cima alla nuova il suo box come `← Etichetta` (§4.6); un'annotazione da sola `["testo"]` non dà più warning (§2.4b); **font a scelta** per ogni stile, *Jazz* (da MuseJazz) per il Fake Book e *Classico* (da Leland ed Edwin) e *Leggibile* (Hyperlegible Sans) per il Clean, con `{font}`, *Font* in *Aspetto* e nelle Impostazioni (§4); i font convertiti hanno **nomi nostri**, come chiede la licenza OFL (MS Hand al posto di Petaluma, `FONTLOG.txt`); 0.66: in **Aspetto** tutte le opzioni sono una prova, con **un solo *Salva nel brano*** per tutte (nuove direttive `{theme}` `{chord_symbols}` `{note_names}` `{page_fit}`, §2.2, §8.2); **numeri di riga** nell'editor, e un warning toccato porta alla sua riga; importazione di **testo con gli accordi sopra** (`.txt`), attraverso ChordPro, e strumento `chordpro_cli.py` (§9e); vista Testo **in due colonne** e **senza accordi** per chi canta (`{chords: hide}`); (`{columns: 2}`, *Colonne* in *Aspetto*, `--columns`, §4.9); 0.65.2: il pannello **Aspetto** è in tre schede, con i comandi allineati; 0.65.1: a schermo intero si **sposta trascinando** e si ingrandisce con i **bottoni**; le setlist hanno una **data** vera, gg/mm/aaaa, e una **nota** libera; 0.65: **Setlist** (§8.2d); *Rinomina*, *Sposta* ed *Elimina* dal menu ⋮ dei brani, *Elimina cartella*. 0.64: **segnalazioni di errore** (§8.2c); **Esempi** in sola lettura, parte dell'app (§8.2); **vista Testo**, parole con gli accordi sopra (`{view: lyrics}`, §4.9), e **importazione di ChordPro** standard (§9d); le **annotazioni** sugli accordi sono **evidenziate in giallo**, come con un evidenziatore passato a mano (§2.4b); 0.63: i richiami si riconoscono da **`[R]`** davanti al nome, non più da "reprise" (§2.9); **riquadri affiancati** delle sezioni senza battute e dei richiami `$short` (§4.6); **importazione da iReal Pro** (§9c) **e da chordsheet.com** (testo o link pubblico, senza login, §9) **nell'app**; **pagine**: `page_fit` riduce tutto il brano in **una pagina**, o lo mette su **fogli orizzontali con due pagine affiancate**, nel pannello *Aspetto* e con `--page-fit`, senza mai salvare la scelta (§4.2); **cambio pagina nello schermo intero**: continuo o a pagina singola con un tocco, dalle Impostazioni (§8.2); 0.62.1: le **etichette di sezione** più larghe della pagina vanno a capo nel loro box e una sezione senza battute occupa solo il box (§4.6); 0.62: importazione da **iReal Pro**: lo strumento a riga di comando `ireal_cli.py` converte i link `irealb://` (brani e playlist) in `.chs`, ricostruendo ritornelli e richiami delle parti scritte per esteso (`--literal` per la struttura originale) (§9c); 0.61: nello **schermo intero** su telefoni e tablet lo spartito si **ingrandisce con due dita** (§8.2, `fullscreen_pages`); 0.60: nell'editor visuale delle note **inserimento da tastiera MIDI** (ingresso scelto nella finestra, note scritte secondo la tonalità, modulo `midi_in.py`) con i **mapping** che assegnano pad, pulsanti e manopole alle azioni della palette, creati in Impostazioni con il MIDI learn (`midi_map.py`, `src/midi_mapping.py`) e il pulsante **Accordo** (tasto `K`) scrive note suonate insieme sulla stessa asta (§2.12c); **comandi MIDI** all'apertura del brano: blocco `{start_of_midi}` … `{end_of_midi}` con comandi leggibili (`channel`, `bank`, `program`, `cc`, `sysex`, `raw`, `wait`, `port`, §2.12d, modulo `midi.py`), inviati al dispositivo predefinito scelto nelle Impostazioni o, con `port Nome`, alla porta a cui il dispositivo ha dato quel nome con le API MIDI del sistema senza dipendenze (CoreMIDI su macOS e iPad, WinMM su Windows, ALSA su Linux; §8.2b, modulo `midi_out.py`) e reinviabili con un pulsante; evidenziazione e completamento nell'editor; esempio `comandi_midi`; 0.59: **dimensioni** di pentagramma e note (tablatura compresa), accordi, testo e annotazioni, e spazio fra le righe: globali nelle Impostazioni, per brano con `{staff_size}` `{chord_size}` `{lyric_size}` `{note_size}` (§2.2), in prova nel pannello *Aspetto* con *Salva nel brano*, e dalla riga di comando (§4.2); job iOS con l'Xcode stabile più recente; 0.58: nell'anteprima il **blocco del cursore è incorniciato** (note viola, MusicXML verde acqua, accordi blu, `{ref}` arancio) e l'anteprima scorre fino a mostrarlo (§8.2); editor visuali con palette a gruppi e simboli musicali, spartito a pagine di 8 battute di altezza costante, X nei campi, conferma prima di scartare le modifiche, **gruppi irregolari** (pulsante *Gruppo*, §2.12c); `Section.ref_line`; 0.57.1: editor di note e accordi con *Annulla / Ripristina* in alto e lo spartito adattato all'altezza, senza testi sopra; schede delle cartelle con il menu ⋮ nell'angolo; invio al Microsoft Store solo quando lo Store è libero, con il workflow di recupero `msstore-retry.yml`; 0.57: **editor visuale degli accordi** (sperimentale): gli accordi della sezione del cursore si modificano sullo spartito, con palette e tastiera; si riscrivono solo le righe di battute toccate (§8.2 *Editor visuale degli accordi*, modulo `chords_edit.py`, finestra `src/chord_editor.py`); le battute del modello ricordano la riga del sorgente (`Bar.line`); 0.56: **editor visuale delle note**: i blocchi `{start_of_notes}` si modificano sul pentagramma, in una finestra con tastiera da editor di partiture e palette di pulsanti; *Applica* riscrive il blocco nel `.chs` (§2.12c, modulo `notes_edit.py`, finestra `src/note_editor.py`); il layout registra dove disegna battute e note (`DisplayList.hits`); 0.55.1: solo la compilazione delle app, nessun cambiamento nell'app; 0.55: **editor guidato**: un menu **Inserisci** sopra l'editor (anche ⌘I / Ctrl+I) con i tipi di blocco raggruppati (intestazione, sezione, accordo, ripetizione, tonalità e tempo, segni, testo, richiamo, note, impaginazione, chitarra), ciascuno con una finestra di opzioni che scrive il blocco al cursore, con l'anteprima del codice e, dove ha senso, un contenuto d'esempio fra due commenti (§8.2 *Editor guidato*, modulo `blocks.py`); il parser non si ferma più con una direttiva di sezione scritta dopo degli accordi sulla stessa riga (`[C] {end_of_verse}`, §2.3); 0.54: revisione dell'interfaccia: icone **Lucide** in tutta l'app al posto delle Material di Flet, un solo stile e un suggerimento su ogni pulsante a sola icona (§8.2 *Icone e comandi*); nell'editor *Salva con nome* ed *Elimina* nel menu ⋮, PDF, condivisione e .zip nel menu *Esporta e condividi*, opzioni di visualizzazione nel pannello *Aspetto*; ordinamento della libreria in un solo pulsante; impostazioni con pulsanti a testo per le sole azioni possibili; suggerimento della ricerca più corto; 0.53: "Real Book" (marchio di terzi) diventa "Fake Book" in app, guida, sito e README; pagina privacy completa per gli store; build per gli store nel workflow (Mac firmato e notarizzato, .aab per Google Play, .ipa su TestFlight), attive con i segreti di GitHub; 0.52: con Google Drive su iPad/iPhone la copia locale della libreria sta nella cartella Documenti, visibile nell'app File; 0.51: archivi .zip: un brano con i suoi MusicXML (Condividi › Brano con MusicXML), la libreria intera (Impostazioni › Esporta la libreria), importazione di .zip con un brano o con più brani in una nuova cartella; 0.50: modalità store su iPad/iPhone, Android e Mac App Store: libreria dentro l'app (su iOS nella cartella Documenti, visibile in File), niente cartelle nelle impostazioni né sincronizzazione su cartella, pulsante Condividi per PDF e sorgente; 0.49: l'importazione da chordsheet.com esce dall'app e diventa lo strumento a riga di comando `chordsheet_cli.py` (`convert`, `account`), per le regole degli store; 0.48: opzione di visualizzazione `note_names = italian`, accordi e tonalità con i nomi Do Re Mi, il sorgente resta con le lettere; 0.47: consolidamento del formato prima della 1.0 (§9b): `{comment}` e `{c}` sono stampati come in ChordPro, sinonimi di `{text}`; `{bar_width}`, `{notation}` e `{bars_per_line}` fra le sezioni valgono da lì in avanti; le direttive del brano dopo la prima sezione danno un warning; le durate `:n` contano in note del denominatore del metro (ottavi in 6/8); una volta non si chiude più a fine riga; la barra rovesciata scrive i caratteri speciali come testo (`\[parlato\]`); parole chiave solo in inglese (`{volta_end: hook}`, non più `chiusa`); sigle equivalenti disegnate in un solo modo (`CMaj7` = `Cmaj7`, `F#-` = `F#m`); `.chs` estensione definitiva; 0.46.1: le opzioni dei richiami si scrivono `$volta N`, `$once`, `$short` (senza `$` sono parole del nome della sezione); un richiamo il cui testo è il nome di una sezione la richiama anche se contiene `x2`, `=` o `|`; warning per le righe di solo testo, che andavano perse; `:|` attaccato a una parola è testo più stanghetta; 0.46: `{ref: Sezione $once}` richiama una sezione senza i suoi ritornelli e `{ref: Sezione $short}` ne stampa solo il box, senza battute (§2.9); 0.45.1: un `{ref}` di una sezione con il suo `{key}` all'inizio si traspone dalla tonalità giusta; la Release si pubblica con le build riuscite e la pagina Download tiene la versione precedente per le piattaforme fallite; 0.45: un richiamo si può mostrare con un altro nome, `{ref: Strofa 1 = Strofa finale}`, e andare dritto a una volta, `{ref: Ritornello $volta 2}` (§2.9); esempi `amazing_grace` e `ripetizioni_e_volte`; 0.44.1: `{key}` e `{time}` dopo la prima battuta sono sempre cambi, anche in un brano senza intestazione (§2.8); sul sito gli esempi del formato hanno accanto lo spartito disegnato dal motore; 0.44: nell'editor le **parti modificate** dall'ultimo salvataggio hanno lo sfondo verde (riga cambiata più chiara, testo scritto più acceso), che sparisce salvando; **Annulla / Ripristina** passo per passo (pulsanti e ⌘Z / ⌘⇧Z / Ctrl+Y), modulo `edits.py`; 0.43: nell'app i **MusicXML sono in sola lettura** (indentati e colorati) con il pulsante **Converti in note nel brano**, che scrive le battute nel `.chs` come `{start_of_notes}` e lascia il riferimento come commento; tolti modifica, completamento, *Indenta*, *Comprimi/Espandi* e *Crea il file MusicXML*; 0.42: tablatura, seconda fase: `{tab_position}`, corda di una nota `~N`, accordature `{tuning}` (anche basso e ukulele) con i nomi delle corde, corda e tasto dal MusicXML; esempio `riff_drop_d`; 0.41: **tablatura per chitarra** delle battute notate (§4.8b): pentagramma, pentagramma + tablatura o sola tablatura con il ritmo, diteggiatura calcolata, capotasto; globale, per brano e per sezione; esempio `riff_per_chitarra`; 0.40: spazio fra le righe regolabile, globale (impostazioni, `--row-spacing`) e per brano (`{row_spacing}`); 0.39.1: `fit` va a capo solo quando le battute non ci stanno davvero, le righe chiuse per mancanza di spazio arrivano al margine, nessuna battuta più stretta del necessario; 0.39: `{bar_width}` dentro una sezione vale solo per quella sezione, sopra l'impostazione del brano e dell'app; 0.38: **note scritte nel `.chs`** (§2.12b), blocco `{start_of_notes}` … `{end_of_notes}` in alternativa al MusicXML, con evidenziazione e completamento nell'editor ed esempio `note_nel_chs`; 0.37: nell'editor MusicXML barra con *Indenta* (rientra le righe o un elemento per riga) e *Comprimi/Espandi* degli elementi, battute comprese; 0.36.1: build Linux su GitHub Actions corretta (conflitto di libunwind con GStreamer sulle macchine Ubuntu 22.04); 0.36: app desktop per macOS, Windows e Linux compilate da GitHub Actions e scaricabili dalla pagina Download del sito; 0.35: pubblicazione su GitHub (licenza GPL-3.0, README, test automatici), sito modernsheet.app con documentazione in italiano e inglese, identificativo dell'app `app.modernsheet`; 0.34: importazione dal proprio account chordsheet.com con scelta multipla dei brani, email ricordata e password mai salvata; 0.33: "Importa file .chs" copia il brano e i suoi MusicXML nella libreria invece di aprirlo fuori; 0.32: pulsante Salva disattivato senza modifiche, verde quando c'è qualcosa da salvare; 0.31: rinomina delle cartelle della libreria (menu ⋮), con i riferimenti MusicXML aggiornati; la sincronizzazione toglie le cartelle che ha svuotato, anche su Google Drive; 0.30: libreria di una nuova installazione = cartella "Modern Sheet" con dentro solo `examples/`; l'unione con la libreria sincronizzata copia solo i file mancanti, dopo la prima sincronizzazione; 0.29: al cambio di tonalità la nuova tonalità è scritta per esteso sotto il pentagramma ("Key E♭"); 0.28: esempi che coprono tutto il formato (`formato_base`, `ripetizioni_e_volte`, `tempi_e_tonalita`); una volta successiva più lunga della 1ª ha il pentagramma intero; 0.27: ricerca con `A*` (inizia con), `*xyz` (finisce con), `*testo*` (contiene), `&` (e) e `|` (o); 0.26: libreria con i brani raggruppati per lettera (A–Z) ordinando per titolo o artista, cartelle in cima; 0.25: annotazioni sugli accordi `[A "1°"]`; importazione da chordsheet.com provata su 234 brani reali: annotazioni, `*` e `X` dentro `_`, finali attaccati `1.C`, `x4` staccato, rientri e palette ignorati; 0.24: segni ritmici (anticipi, legature, barre ritmiche, corona, rombo) e accordi opzionali dentro le parentesi dell'accordo (§2.4b), anche dall'importazione da chordsheet.com; 0.23: segni di navigazione `{segno}` `{coda}` `{to_coda}` `{fine}` `{dc}` `{ds}` e righe di testo `{text}` (§2.8b), anche dall'importazione da chordsheet.com; 0.22: i brani si aprono in modalità vista (matita per modificare); schermo intero con pulsante di uscita sempre visibile ed Esc; schede della libreria con il titolo in una fascia blu e altezza fissa (niente tagli su iPad); 0.21: eliminazione di un brano e dei suoi MusicXML dall'editor, con conferma ed elenco dei file; *Salva con nome* chiede il nome e salva accanto al brano, nella libreria; le schede mostrano il nome del file; direttive `{created}`/`{modified}` scritte dall'app al salvataggio, mostrate sempre nelle schede e usate per ordinare; brani con lo stesso titolo: il più recente prima, il dato che li distingue in arancione; `python src/main.py` usa la cartella dati di `flet run`; 0.20.1: nome, descrizione e icona di Modern Sheet nell'app Flet su iPad/Android (`src/assets/manifest.json`); 0.20: icona dell'app per tutte le piattaforme; 0.19: il progetto si chiama **Modern Sheet** (prima Chord Sheet): pacchetto `modernsheet`, `modernsheet_cli.py`, variabili `MODERNSHEET_*`, cartella Drive predefinita "Modern Sheet"; il formato resta `.chs`; 0.18: nome della cartella su Google Drive configurabile; remoto vuoto o ricreato mai trattato come cancellazione di tutto; 0.17: sincronizzazione con Google Drive, fase 2; 0.16: sincronizzazione della libreria local-first, fase 1: motore con conflitti senza perdita di dati e provider "cartella"; 0.15: editor a tab, una per ogni MusicXML citato dal brano, con evidenziazione e completamento; anteprima con il MusicXML non salvato; 0.14: libreria con *Nuova cartella*, percorso con tasto "su", cartelle vuote visibili; 0.13: interfaccia in italiano e inglese, lingua nelle impostazioni; 0.12: direttiva `{tags}`, libreria con vista a card, ricerca per artista e tag, ordinamento, indice dei brani; 0.11: versione del formato `{format: v1}` e parser per versione, conversione al formato corrente; 0.10: esempi come cartella dei brani predefinita, pagina Impostazioni, editor scuro con evidenziazione della sintassi e completamento delle direttive; 0.9: app con libreria di brani da una cartella con sottocartelle, editor del sorgente con anteprima dal vivo; 0.8.1: sigle e testo delle battute notate allineati su un'unica linea per riga; 0.8: colori personalizzati per sezione `{section_colors}`, testo dei box nero o bianco secondo il contrasto, brano demo; 0.7: importazione da Chord Sheet Maker / chordsheet.com; 0.6: motore a tre strati, prototipo app Flet; 0.5: terzine, ritornelli e casse di volta (MusicXML e .chs), 2ª volta allineata a destra sotto la 1ª; 0.2: battute affollate su più slot, dimensione accordi uniforme per battuta; 0.3: tema grafico "Real Book" predefinito, estensioni in apice, simboli jazz opzionali; 0.4: zone notate da MusicXML; 0.3.1: blu #0066CC come colore predefinito dei box di sezione, sigle standard come predefinite, accordi in grassetto, etichette di sezione in box pieni arrotondati, colori per tipo di sezione, titolo a sinistra, intestazione solo in prima pagina)
> Stato: **Fase 1 (motore + generatore PDF) implementata** in `src/modernsheet/`; **Fase 2: app Flet** in `src/main.py` con libreria, editor e impostazioni (§8).
> In caso di dubbio, il motore in `src/modernsheet/` è l'implementazione di riferimento: il comportamento descritto qui e quello dello script devono coincidere.

---

## 1. Visione

Un sistema personale (con possibile evoluzione a prodotto) per scrivere, gestire e suonare **chord sheet** di brani pop / rock / jazz.

- **Un solo file sorgente** per brano, in un formato testuale nuovo (`.chs`) che unisce:
  - il **testo con accordi in linea** di ChordPro;
  - la **struttura a battute** di Chord Sheet Maker (griglia, durate, ripetizioni).
- **Più viste** generate dallo stesso sorgente:
  - **Staff** (lead sheet su pentagramma, slash-notation semplificata) → implementata, output PDF;
  - **Testo** (parole con gli accordi sopra, come un ChordPro classico) → dalla 0.64, §4.9.
- **Roadmap**
  - Fase 1 — motore Python (parser + renderer PDF) usabile da riga di comando e come libreria. ✅
  - Fase 2 — app per iPad, poi Android (e desktop) con lo **stesso motore Python** (Flet). 🚧 prototipo

Il `.chs` **non è un'estensione di ChordPro**: gli somiglia, ma ha le battute, che ChordPro non conosce. Un ChordPro standard non si legge così com'è: si **converte** (§9d). Non è un requisito la compatibilità con i lettori di ChordPro.

---

## 2. Il formato `.chs`

### 2.1 Regole generali

| Regola | Dettaglio |
|---|---|
| Codifica | UTF-8, testo semplice. Estensione **`.chs`** (definitiva, §9b punto 8). |
| Righe vuote | Ignorate. |
| Commenti | Riga che inizia con `#` → ignorata. |
| Direttive | `{nome}` oppure `{nome: valore}`. Possono stare su una riga propria o **dentro** una riga musicale. |
| Righe musicali | Contengono accordi `[...]`, testo, stanghette e direttive in linea. Devono stare dentro una sezione (altrimenti il parser apre una sezione senza titolo e segnala un warning). |
| Case | Nomi di direttive case-insensitive; nomi di accordi case-sensitive. |
| Caratteri speciali | Una **barra rovesciata** davanti a un carattere che ha un significato lo scrive come testo (vedi sotto). |
| Versione del formato | `{format: v1}` come **prima direttiva** del file (§2.14). Senza, il file è in formato v1. |

**Caratteri speciali come testo** (dalla 0.47, §9b punto 5): `\|` `\[` `\]` `\{` `\}` `\"` `\\` e `\#` scrivono il carattere stesso, senza il suo significato, ovunque ci sia testo: nel testo cantato (`| [C]lei \| lui |`, `[G]\[parlato\]`), in `{text}`/`{c}` (`{c: Ritornello \{x2\}}`), nelle annotazioni (`[A "\"forte\""]`), nei nomi delle sezioni e nell'intestazione; `\#` serve per un testo che comincia con `#`. Prima non c'era modo di scriverli. Una barra rovesciata davanti ad altri caratteri resta com'è. L'editor colora queste sequenze come testo e le schede della libreria mostrano il testo senza barre.

### 2.2 Metadati (intestazione)

| Direttiva | Esempio | Note |
|---|---|---|
| `title` | `{title: Amazing Grace}` | Titolo (in grassetto, in alto a sinistra). |
| `subtitle` | `{subtitle: Jazz blues in F}` | Opzionale, in grigio sotto il titolo. |
| `artist` / `composer` | `{artist: Traditional}` | In grigio sotto il titolo, dopo il sottotitolo. |
| `key` | `{key: G}` / `{key: F#m}` | Una `key` **prima della prima battuta** è la tonalità del brano; dopo è sempre un **cambio di tonalità** (§2.8), anche in un brano senza intestazione (che allora parte in Do). |
| `time` | `{time: 3/4}` | Un `time` **prima della prima battuta** è il metro del brano; dopo è sempre un **cambio di tempo** (§2.8), anche senza intestazione (il brano parte in 4/4). Default `4/4`. |
| `tempo` | `{tempo: 80}` | BPM, mostrato come `♩ = 80`. |
| `capo` | `{capo: 2}` | Opzionale, mostrato in intestazione. |
| `bar_width` | `{bar_width: fit}` | Nell'intestazione sovrascrive la configurazione per questo brano; **dentro una sezione vale solo per quella** (come `bars_per_line`; §4.3). |
| `tuning` | `{tuning: drop D}` `{tuning: D A D G B E}` | Accordatura per la tablatura (§4.8b): `standard`, `drop D`, `double drop D`, `DADGAD`, `open G`, `open D`, `open E`, `half step down`, `bass`, `bass 5`, `ukulele`, oppure le corde a vuoto dalla più grave. Valore non valido → warning. |
| `tab_position` | `{tab_position: 5}` | Posizione della mano per la tablatura, per le note che seguono fino a fine sezione o al prossimo `{tab_position}` (`auto` = scelta automatica); anche dentro un blocco di note o una riga di battute. |
| `theme` | `{theme: clean}` | Stile del foglio di questo brano: `realbook` (Fake Book), `clean` o, dalla 0.86 nel formato v2, `grid` (Griglia, §4.0). Vince sulle impostazioni dell'app e sull'opzione `--theme`. Aggiunta al formato v1 (dalla 0.66), come le tre seguenti. |
| `chord_symbols` | `{chord_symbols: jazz}` | Sigle `text` (standard) o `jazz` (Δ – ø °). |
| `note_names` | `{note_names: italian}` | Nomi delle note `letters` (C D E) o `italian` (Do Re Mi), solo nel disegno: il sorgente resta con le lettere. |
| `font` | `{font: brush}` | Font dello stile (§4): `hand` o `brush` per il Fake Book, `sans`, `engraved` o `legible` per il Clean. Aggiunta al formato v1 (dalla 0.67). |
| `chords` | `{chords: hide}` | Vista Testo **senza accordi**: le parole e le annotazioni, per chi canta (§4.9); `show` (predefinito) li mostra. Nello spartito non ha effetto. |
| `orientation` | `{orientation: landscape}` | **Pagina** verticale (`portrait`, predefinito) o orizzontale (`landscape`), in entrambe le viste, §4.2. Aggiunta al formato v2 (dalla 0.68.1).
| `pdf_notes` | `{pdf_notes: hide}` | Le **note sopra il PDF esterno** (`{highlight}`, `{ink}`, `{pen}`, `{whiteout}`) si vedono (`show`, predefinito) o no (`hide`): restano nel brano, §2.2d. Aggiunta al formato v2 (dalla 0.121.0). |
| `page_fit` | `{page_fit: two}` | Fino alla 0.68.0: `one` (tutto il brano in una pagina) o `two` (= `{columns: 2}` + `{orientation: landscape}`). Si legge ancora, ma l'app non la propone più (§4.2). |
| `notation` | `{notation: both}` | Battute notate come pentagramma (`staff`), pentagramma con tablatura per chitarra (`both`) o sola tablatura (`tab`); nell'intestazione per il brano, **dentro una sezione solo per quella** (§4.8b). Valore non valido → warning. |
| `row_spacing` | `{row_spacing: wide}` `{row_spacing: 120%}` | Spazio fra le righe di questo brano: `compact` (75%), `normal`, `wide` (130%), `extra` (160%) o una percentuale fra 50% e 300% (anche `1.2`). Sovrascrive l'impostazione globale (§4.2). Valore non valido → warning. |
| `view` | `{view: lyrics}` | Come si apre il brano: `lyrics` testo con gli accordi sopra (§4.9), `lead` spartito (predefinito). |
| `columns` | `{columns: 2}` | **Due colonne**, `1` (predefinito) una: nella vista Testo colonne vere (§4.9), nello spartito (dalla 0.68.1) due pagine affiancate sul foglio (§4.2). Altri valori → warning. Aggiunta al formato v1 (dalla 0.66); viene anche da ChordPro. |
| `key_check` | `{key_check: off}` | Niente controllo della tonalità nell'editor (§8.2e): nell'intestazione per tutto il brano, prima di una riga di battute per la discordanza che comincia lì (la scrive la ✕ della discordanza). Solo `off`, altri valori → warning. Nello spartito non ha effetto. Aggiunta al formato v1 (dalla 0.67). |
| `link` | `{link: https://youtu.be/… \| Versione live $pdf}` | **Link di riferimento** del brano (un video, una registrazione per le prime prove), anche più d'uno, nell'intestazione (dopo la prima sezione → warning). Dopo l'URL, `\|` e un **nome** mostrato al posto dell'indirizzo; `$pdf` in fondo lo mostra **anche nel PDF**: nell'intestazione, sotto il sottotitolo (o al suo posto), in blu con ↗, **cliccabile** (operazione `link` della `DisplayList`, solo il PDF la usa). **Nell'app sempre**: un pulsante per link sopra lo spartito, accanto ad *Aspetto* (il nome, o il sito e l'indirizzo se corto; l'indirizzo nel suggerimento), che lo apre nel browser del sistema. Solo indirizzi `http://` o `https://`, altrimenti warning. Aggiunta al formato v1 (dalla 0.68); `Song.links` (`Link`: url, label, pdf). |
| `staff_size` `chord_size` `lyric_size` `note_size` | `{chord_size: 120%}` `{staff_size: 90}` | **Dimensioni** di questo brano (§4.2), in percentuale fra 50% e 200% (anche senza `%` o come fattore `1.2`): pentagramma e note, sigle, testo, annotazioni e righe `{text}`. Vincono sulle impostazioni dell'app; il pannello *Aspetto* vince su di loro finché è una prova. Valore non valido → warning. Aggiunta al formato v1 (dalla 0.59). |
| `bars_per_line` | `{bars_per_line: 6}` | Vedi §2.10. |
| `tags` | `{tags: jazz, ballad, bossa nova}` | Etichette per organizzare i brani nella libreria dell'app (§8.2): separate da virgole, convertite in minuscolo, spazi interni ridotti a uno, doppioni e valori vuoti scartati. Più righe `{tags}` si sommano. Non stampate nel PDF. In `Song.tags`. |
| `ext` | `{ext: Idea.draft.txt}` | Il **file esterno** (`.txt` o `.pdf`) in cui il brano è scritto per ora (dalla 0.107, §2.2c), mostrato prima delle sezioni; nella libreria un riquadro col tipo del file. `{draft: …}`, il nome dalla 0.82 alla 0.106, si legge uguale. Solo nell'intestazione. |
| `created`, `modified` | `{created: 2026-11-20 11:47:00}` `{modified: 2026-11-23 10:24:59}` | Data e ora di **creazione** e di **ultimo salvataggio** (`AAAA-MM-GG HH:MM:SS`, ora locale; letti anche senza secondi, solo la data o con `T`). Le **scrive l'app**, non vanno scritte a mano: a ogni salvataggio con modifiche aggiorna `modified` e, se manca, aggiunge `created` (per un file che non l'aveva: la data di creazione del file su disco, se il sistema la conserva, altrimenti quella di modifica, la più vecchia delle due); *Salva con nome* crea un file nuovo, quindi `created` = adesso. Le righe esistenti si aggiornano al loro posto; quelle nuove vanno dopo le direttive d'intestazione in cima al file (mai prima di `{format}`), così la posizione del cursore non cambia. Non compaiono nella pagina; servono alla libreria (schede, ordinamento, §8.2). Un valore non valido dà un warning. Con la sincronizzazione restano giuste anche dopo il trasferimento su un altro dispositivo, a differenza delle date dei file. |

Tonalità ammesse: `C D E F G A B` con `#` o `b` opzionale, seguite da `m` per il minore (`Bb`, `Ebm`, `F#m`).

### 2.2c File esterno (`{ext}`, prima `{draft}`)

Dalla 0.82 come `{draft}`, dalla 0.107 **`{ext}`** (*external*; formato v2, parser `formats/v2.py` `draft`; impaginazione
`Layout.start` e `Layout.ribbon`). Un brano da usare prima di avere il tempo di scriverlo nel `.chs`, scritto per ora in un
altro file. **`{draft: …}` resta** e si legge esattamente come `{ext: …}` (i brani esistenti non cambiano); l'app scrive `{ext}`.

- **Nella libreria** (dalla 0.107, `SongFile.ext`, `library.ext_kind`, `main.App.ext_badge`): un'etichetta rossa con il
  tipo del file; nella **scheda** (dalla 0.108.3) è la **prima delle etichette dei tag**, grande come loro (prima stava nel
  titolo), nella **riga dell'elenco** un piccolo riquadro prima del titolo. I tipi: **PDF**,
  **ChordSheet** (un sorgente di chordsheet.com, vedi sotto), **ChordPro** (`chordpro.looks_like`: una sezione di ChordPro,
  `{soc}`, `{start_of_verse}`, `{chorus}`…, o accordi dentro le parole, `[Am]parola`, su almeno due righe; un `{title: …}` da
  solo non basta) o **TXT** (ogni altro testo, anche se il file manca). Al posto del nastro «Bozza» della 0.82–0.106.
  Un `{ext}` o `{draft}` senza file non mostra nulla.
- **Il nastro «Bozza»** (dalla 0.107): non sta più sulle pagine del file esterno, ma sulle pagine delle **sezioni scritte
  nel `.chs` dopo di esso** (`Layout.native_from`, disegnato a ogni piè di pagina): sono il brano che si sta riscrivendo in
  `.chs`. Senza sezioni nessun nastro.
- **Pannello *Aspetto*** (dalla 0.108.2, `look_panel.EXT_ONLY`, `EXT_KEYS`): per un brano che è **solo** un file esterno
  (nessuna sezione) le opzioni che non cambiano nulla restano visibili ma **disattivate** e sbiadite, come per la griglia
  di un sorgente di chordsheet.com: per un testo restano attivi **stile**, **font** (l'intestazione) e **orientamento**
  (la pagina), per un PDF solo l'**orientamento**. Con delle sezioni scritte dopo, tutto come sempre.
- `{ext: file.txt}` (anche `{ext: nome con spazi.txt}`; il prefisso `$tmp=` e le virgolette del primo `{draft}` si leggono
  ancora, dalla 0.108.4 non servono e l'app non li scrive più per `{ext}`): il file in cui il brano è scritto per ora, con il percorso relativo alla
  cartella del brano (uno assoluto si legge, ma solo su quel computer). **`.txt`** (UTF-8) o, dalla 0.83, **`.pdf`** (sotto); un
  altro tipo o un file che non c'è danno un warning e il brano si mostra senza. Il testo si impagina **prima delle sezioni**, in
  ogni vista (spartito, Testo, due colonne; anteprima, schermo intero, PDF, SVG): sotto l'**intestazione** del brano (titolo, autori,
  tonalità, tempo… quelli scritti nel `.chs`: il titolo c'è sempre), in **DejaVu Sans Mono** (`Mono`) così com'è (tabulazioni a 8
  colonne), a 10,5 pt o più piccolo fino a 7 pt perché la riga più lunga ci stia; una riga ancora più lunga va a capo. Ogni
  pagina delle sezioni che seguono ha il **nastro «Bozza»** (nella lingua dell'app; nella riga di comando l'italiano) sull'angolo
  in alto a destra: una fascia rossa in diagonale con la scritta bianca ruotata (operazione `rtext` della DisplayList, testo
  centrato e ruotato, riprodotta da PDF, Flet e SVG). Se il brano ha **sezioni**, cominciano dalla pagina dopo l'ultima del
  file esterno (senza intestazione, che sta solo nella prima pagina); senza sezioni si vede solo il file.
- **Importa come brano** (dalla 0.92, `library.draft_import_kind`, `main.App.import_this_draft`): nell'app, se il testo della bozza può diventare un brano, sopra lo spartito (accanto ai `{link}`) c'è il pulsante **Importa come brano**. Un **sorgente di chordsheet.com** si converte come *Importa › Da chordsheet.com* (§9), un testo con gli **accordi sopra** le parole come l'importazione dei `.txt` (§9e, in vista Testo), un testo **ChordPro** (dalla 0.107) come l'importazione da ChordPro (§9d, senza trasposizione: i suoi accordi stanno dentro le parole); si parte dal testo così com'è scritto (`Song.draft_source`) e si **importa nella tonalità mostrata** (dalla 0.101.2): la trasposizione dell'anteprima va nel nuovo brano (`chords_over.transpose_text` prima della conversione, `chordsheet_com.transpose_chs` dopo: accordi e `{key}` scritti per la nuova tonalità); titolo e autore del brano se il sorgente non li ha. Il nuovo brano va nella cartella della bozza (per un esempio, nella cartella aperta della libreria), senza sovrascrivere nulla, e si apre; la bozza resta com'è. Testo senza accordi o PDF: nessun pulsante.
- **Trasposizione** (dalla 0.85): con il brano trasposto (`-t`, i pulsanti dell'app) anche gli accordi del testo della bozza
  si spostano (`chords_over.transpose_text`, applicato dal parser v2 al testo letto). Si riconoscono come nell'importazione
  dei testi con gli accordi sopra (§9e): una **riga di soli accordi** (con stanghette, ripetizioni `x2`, `N.C.`), anche dopo
  un'etichetta (`Intro: G D Em C`); le altre righe, parole comprese, restano come sono (un nome italiano in minuscolo, «la»,
  «mi», è una parola). Di ogni accordo si spostano la **fondamentale** e il **basso**, il resto resta com'è scritto, anche la
  notazione (`DO7+` +2 → `RE7+`, `Sol#m/Re#` → `La#m/Fa`), con i nomi della tonalità del brano trasposta o, senza `{key}`,
  di quella del primo accordo trasposta (come per gli accordi del `.chs`, §5: in su i diesis, in giù i bemolli; Fa +1 → Fa♯). Ogni accordo resta nella sua
  colonna, sopra la sua sillaba; uno più lungo sposta i seguenti di quanto serve (uno spazio fra due accordi). Un PDF non si
  traspone, **salvo un PDF di Modern Sheet** (dalla 0.120.0, parser v2 `pdf_song`, `Song.draft_pdf_song`,
  `Layout.draft_song_pages`): se il PDF porta con sé il suo `.chs` (§7, un PDF di un solo brano che non cita altri file),
  con il brano trasposto al posto delle pagine fisse si vede **quel brano, trasposto** e disegnato di nuovo come se stesso
  (la sua vista, il suo stile e font, lo stile di base della vista Testo, §4.9), con le dimensioni, i simboli e i colori in
  vigore; nella tonalità scritta (trasposizione 0) tornano le pagine del PDF. Le note sul PDF (`{highlight}`, `{pen}`,
  `{ink}`, `{whiteout}`, §2.2d) appartengono alle sue pagine: trasposto, *Note sul PDF* è **Nascondi** di base
  (`look_panel.PDF_MOVED`), ma si possono mostrare (*Mostra*, scritto come `{pdf_notes: show}`): si disegnano dove stavano
  sulla pagina del PDF, sopra il brano ridisegnato, a volte ancora utili. Il pulsante *Note* non c'è (si scrive sulle
  pagine del PDF, a trasposizione 0, dove le note tornano visibili). In *Aspetto* restano attivi stile, font,
  orientamento, note sul PDF, simboli, nomi delle note, colori e dimensioni di accordi e annotazioni
  (`EXT_KEYS["pdf_song"]`), e mostrano lo stile e il font in cui il brano è ridisegnato (`modernsheet.pdf_song_look`,
  `look_panel.PDF_SONG_LOOK`; dalla 0.121.2): quelli del brano allegato, sotto quanto dice il brano che contiene il PDF
  (le sue direttive, la prova del pannello), che vince. Un PDF qualunque resta le sue pagine. Esempio:
  `examples-import/esempio_pdf_modernsheet.chs` (`-t 2`).
- **Sorgente di chordsheet.com** (dalla 0.86, parser v2 `parse`, `chordsheet_com.is_source`, `Layout.draft_grid_pages`): un
  `.txt` che è il testo del campo *Chords* di chordsheet.com (lo stesso file che accetta *Importa*, §9) si
  riconosce da solo: dà battute e quasi nessuna delle sue parole non è un accordo (al più una ogni dieci accordi; un testo con
  gli accordi sopra ha le parole). Si converte come nell'importazione (`chordsheet_com.convert`, con titolo, sottotitolo, autore
  e tonalità del brano se il sorgente non ha un suo `Title:`) in un brano a parte (`Song.draft_song`), trasposto con il brano,
  e si disegna nello **stile Griglia** (§4.0), con la sua intestazione e il suo piè di pagina (dalla 0.107 senza nastro), sigle
  e nomi delle note scelti per il brano; le sezioni del `.chs` dalla pagina dopo, nel loro stile. L'aspetto imita
  l'impaginazione di chordsheet.com (celle di battute, una riga del sorgente per riga, riquadri delle sezioni), con font nostri.
  **Opzioni di aspetto** (dalla 0.88, `Layout.draft_grid_pages`): la griglia prende quelle del brano che hanno senso su di
  essa (del brano, delle Impostazioni o del pannello *Aspetto*): dimensione di accordi e annotazioni, spazio fra le righe,
  larghezza delle battute (non nella vista Testo, che la nasconde), sigle, nomi, voicing e font fra quelli della Griglia. Nel
  pannello *Aspetto* (§8.2) le opzioni che sulla griglia non fanno nulla restano visibili ma **disattivate** e sbiadite
  (`look_panel.LookPanel.look_for_view`): pentagramma, testo, notazione (dalla 0.89 i colori delle sezioni valgono anche sulla griglia), con lo stile Griglia
  (nella vista Spartito o Accordi) o per un brano che è solo una bozza da chordsheet.com (`look_panel.CHART_ONLY`); per
  questo anche *Vista* e *Stile*, che mostrano *Accordi* e *Griglia*, come è disegnato.
- **PDF** (dalla 0.83, `{ext: file.pdf}`): ogni sua pagina riempie una delle nostre (ridotta senza deformarla, in alto,
  centrata), senza intestazione né piè di pagina (dalla 0.107 senza nastro); le sezioni dalla pagina dopo. Le pagine si disegnano come
  immagini (operazione `image` della DisplayList: il file e il numero di pagina) dal **renderer della piattaforma**
  (`pdf_pages.py`: un'interfaccia, `PdfRenderer` con `sizes` e `render` in JPEG, e un'implementazione per piattaforma con le
  lettore PDF del sistema, senza librerie PDF nostre; dalla 0.84 su ogni piattaforma, `pdf_pages.renderer_class`):
  - **macOS, iPadOS, iOS**: Quartz (CoreGraphics + ImageIO, ciò su cui disegna PDFKit), via ctypes (`QuartzRenderer`);
  - **Windows 10 e successivi**: `Windows.Data.Pdf` (WinRT) via ctypes: il file aperto come stream con `CreateRandomAccessStreamOnFile`
    di `shcore.dll`, la pagina disegnata in PNG in uno stream in memoria e riletta con `CreateStreamOverRandomAccessStream`; le
    chiamate asincrone attese controllandone lo stato (`WindowsRenderer`);
  - **Linux**: Poppler (`libpoppler-glib` + cairo, la libreria dei lettori PDF di GNOME e KDE) via ctypes (`PopplerRenderer`);
  - **Android**: `android.graphics.pdf.PdfRenderer` via **pyjnius** (il ponte verso Java, compilato per Android su
    pypi.flet.dev; dipendenza solo su Android: `pyjnius; sys_platform == 'android'`, che però pip valuta sulla macchina che compila: dalla 0.84.1 il job Android di `.github/workflows/release.yml` la rende una dipendenza normale prima di `flet build` e fallisce se l'APK non contiene `jnius`) (`AndroidRenderer`).

  Le immagini sono JPEG o PNG (Pillow, già richiesto da reportlab, trasforma i pixel grezzi di Poppler in JPEG), a 2 pixel
  per punto sullo schermo e a circa 180 dpi nel PDF esportato (immagine incorporata). Dove il renderer non si carica (un Linux
  senza Poppler, un sistema troppo vecchio) la bozza è una pagina con l'intestazione e la scritta «Rendering PDF non ancora
  implementato su questa piattaforma»; un PDF che non si legge, una pagina che lo dice. (`MODERNSHEET_NO_PDF_RENDER=1` fa come una
  piattaforma senza renderer, per le prove; i test su GitHub Actions installano Poppler su Ubuntu, provano anche Windows e,
  con `MODERNSHEET_EXPECT_PDF_RENDER=1`, falliscono se il renderer manca.)
- Il file **va con il brano** (`library.cited_files`): copiato, spostato, eliminato, messo nello `.zip` come i MusicXML citati, e il
  riferimento riscritto (`rewrite_musicxml_refs`). Si **sincronizzano** e vanno nello `.zip` della libreria i file `*.draft.txt` e
  `*.draft.pdf` (gli altri `.txt` e `.pdf` di una cartella no, come prima): l'app copia così i file delle bozze.
- **Importa** con la casella **File esterno** (dalla 0.108 nella finestra *Importa*, §8.2g; prima voce *Importa › Bozza*, poi *File esterno*; `library.new_draft`): un `.txt` o un `.pdf` diventa un brano nuovo
  nella cartella aperta (mai sovrascrivendo) con solo `{format}`, `{title}` (dall'intestazione del testo se è un testo con gli
  accordi sopra, §9e, altrimenti dal nome del file; dalla 0.86.2 un sorgente di chordsheet.com dà titolo, sottotitolo,
  autore, tonalità, tempo, metro e tag dalle sue proprietà scritte come commenti, §9), `{ext: nome.draft.txt}` e le date (il nome dei file copiati resta `*.draft.txt`, così si sincronizzano come prima); il file copiato accanto come
  `nome.draft.txt` o `nome.draft.pdf` (`nome-2.draft.txt` se ce n'è già un altro diverso); il brano si apre nell'editor.
- **Inserisci › File esterno** (gruppo *Struttura*, `blocks.DRAFT_BLOCK`; *Bozza* fino alla 0.106): sceglie un `.txt` o un `.pdf`, lo copia accanto al brano come sopra e
  scrive (o sostituisce) la riga `{ext: …}` nell'intestazione, togliendo un `{draft}` di prima; un passo di annulla. Serve un brano salvato in una cartella.

### 2.2d Evidenziatore, scrittura a mano e penna sopra un PDF esterno (`{highlight}`, `{ink}`, `{pen}`)

> Dalla 0.111 (formato v2, aggiunta; moduli `marks.py` e `src/marker_tool.py`, esempio `028_evidenziatore.chs`).

**Vederle o no** (dalla 0.121.0): `{pdf_notes: hide}` nell'intestazione mostra le pagine del PDF **senza** le note (tutte:
evidenziatore, testo, tratti a mano, cancellino), che restano scritte nel brano; `show` (o nessuna direttiva) le mostra. Nell'app
è *Aspetto › Pagina › Note sul PDF: Mostra / Nascondi*, una prova come le altre opzioni del pannello che *Salva nel brano*
scrive (Mostra toglie la direttiva); la riga c'è solo per un brano che ha delle note sul suo PDF
(`look_panel.HAS_PDF_NOTES`). Con le note nascoste il pulsante *Note* non c'è: si torna a scriverle mostrandole. Con un PDF
di Modern Sheet trasposto (§2.2c) il valore di base è *Nascondi* e *Mostra* si scrive (`{pdf_notes: show}`).

Sopra le pagine di un PDF esterno (§2.2c) si possono **evidenziare a mano** parole e passaggi, come con un evidenziatore
sulla carta. Ogni pennellata è una riga dell'intestazione:

```
{ext: Foglio.draft.pdf}
{highlight: 1 yellow 20 80,368 480,369}
```

| Campo | Significato |
|---|---|
| pagina | la pagina del PDF (1 = la prima) |
| colore | `yellow` `green` `blue` `cyan` `orange` `pink` `purple` (gli inchiostri classici), oppure `#rrggbb` |
| punta | la larghezza della pennellata, in millesimi della larghezza della pagina (2–200; l'app offre 12, 20, 30, 45) |
| punti | `x,y` lungo il tratto, in millesimi della larghezza della pagina dall'angolo **in alto a sinistra**: la pennellata resta sulle stesse parole a qualunque dimensione si disegni la pagina |

- **Disegno** (`Layout.draft_marks_on`, `marks.strokes`): una punta a scalpello inclinata trascinata lungo i punti, con i
  bordi leggermente mossi, le estremità arrotondate e una seconda passata più stretta e carica su una parte del tratto,
  come la pennellata delle annotazioni (§2.4b). L'irregolarità dipende dalla riga, quindi è identica a ogni ridisegno,
  sullo schermo e nel PDF. L'inchiostro è **trasparente e moltiplicato** con la pagina (operazione `mark` della
  DisplayList, opacità `marks.ALPHA`): il testo sotto resta leggibile e due pennellate sovrapposte si scuriscono.
  Anche dentro la stessa pennellata (dalla 0.111.1, `marks.passes`): dove il tratto torna indietro (una svolta oltre
  110°) comincia una nuova **passata**, riempita a parte, così ripassando sulle stesse parole l'inchiostro si somma come
  sulla carta, anche nel tratto mostrato mentre si disegna (prima una forma che si incrociava lasciava dei buchi).
- **Penna** (dalla 0.112, `marks.PenNote`): una nota scritta a mano, `{pen: pagina colore dimensione x,y "testo"}`.
  Colore `blue` (l'inchiostro predefinito), `black`, `red`, `grey` (grigio matita, dalla 0.115.1) o `#rrggbb`; dimensione del testo in millesimi della larghezza
  della pagina (l'app la mostra in punti su un A4 dalla 0.115, 11 di base = 18; 24 è circa 14 pt); `x,y` è dove comincia la nota, **a metà della sua
  prima riga**; nel testo `\"` è una virgoletta e `\n` va a capo (righe distanti 1,3 volte la dimensione). Si disegna
  nel carattere scritto a mano dell'app (MS Hand Script, `marks.PEN_FONT`), con qualunque stile, sopra le pennellate.
- **Scrittura a mano** (dalla 0.114, `marks.Ink`): un tratto scritto con il pennino, il dito o il mouse,
  `{ink: pagina colore tratto x,y x,y …}`, come `{highlight}` ma negli inchiostri della penna (`blue`, `black`, `red`, `grey` o
  `#rrggbb`) e coprente; il tratto è la larghezza del pennino in millesimi della larghezza della pagina (l'app offre 2, 3,
  5; 3 è circa 1,8 pt su un A4). Si disegna liscio (curva di Catmull–Rom per i punti, `marks.ink_lines`) a pezzetti con
  le estremità tonde (operazioni `line`, cap 1), sopra l'evidenziatore e sotto le note a penna; un solo punto è un puntino.
- **Cancellino** (dalla 0.116, `marks.Whiteout`): un pennarello bianco, `{whiteout: pagina tratto x,y x,y …}`, che
  copre il PDF sotto di sé; il tratto in millesimi della larghezza della pagina (l'app offre 8, 16, 30 secondo la
  grandezza della gomma, `marks.WHITEOUT_SIZES`). Si disegna bianco e coprente come `{ink}` ma **sotto** tutto il resto:
  sopra la pagina e sotto pennellate, tratti a mano e note, così ciò che si scrive dopo resta visibile.
- **Diagnostica**: warning per valori non validi e per `{highlight}`, `{ink}`, `{whiteout}` o `{pen}` in un brano senza PDF esterno. Le righe di una pagina
  che il PDF non ha non si disegnano.
- **Nell'app** (§8.2): con un PDF esterno sullo spartito compare il pulsante **Note** sopra l'anteprima, accanto ad
  *Aspetto* e come quello con la freccina che dice se è aperto (dalla 0.111.2; prima si chiamava *Evidenziatore*). Aperto,
  sotto la barra ci sono le sotto-palette (due dalla 0.112; dalla 0.114.1 nell'ordine *Evidenziatore*, *Testo*, *A mano*,
  *Cancella*, che fino alla 0.116.1 si chiamava *Gomma*) e poi *Annulla* e *Ripristina* (dalla 0.111.1; *Fine* tolto
  nella 0.113: si chiude con *Note*); la sotto-palette in uso ha il bordo colorato, e toccarne un pulsante la sceglie.
  La palette è compatta (dalla 0.117.3, `marker_tool.mark_group`: riquadri più stretti di quelli degli editor visuali,
  pulsanti da 32, − e + da 22): circa 770 punti, così sta su una riga anche su un iPad in verticale (820).
  Prima di tutte (dalla 0.116.4) c'è **Scorri**, con la **mano**: nessuno strumento, sopra la pagina non c'è nulla e
  l'anteprima scorre come sempre (`MarkerTool.pick_hand`, modo `"scroll"`). È quella scelta ogni volta che si apre
  *Note*, così aprirla non toglie lo scorrimento (con gli altri strumenti la pagina non scorre, vedi *A mano*); per tornare a scorrere dopo uno strumento si tocca la mano. La mano non ha
  sfondo (dalla 0.116.5): che sia scelta lo dice il bordo della sotto-palette.
  La grandezza di ogni strumento (dalla 0.115) è un numero tra *−* e *+*, che si cambia solo con quelli (non si scrive):
  evidenziatore da 1 a 4 (le punte di `marks.SIZES`), penna in punti, a mano e gomma da 1 a 3; agli estremi il pulsante
  si attenua, e toccarli sceglie anche lo strumento (`MarkerTool.step_size`). I colori (dalla 0.115.1) sono un menu a
  tendina che mostra quello in uso e, aperto, li elenca con il nome (`marker_tool.color_menu`).
  - **Evidenziatore**: i colori e quattro punte (1–4); trascinando sulla pagina con il mouse, il dito o la penna si vede il
    tratto mentre lo si disegna e, al rilascio, diventa una riga `{highlight}` dopo le altre (o dopo `{ext}`), un passo
    di annulla.
  - **A mano** (dalla 0.114): il pulsante *Scrivi* (solo l'icona della penna stilografica, dalla 0.114.3), gli stessi inchiostri della penna e tre tratti (1–3: sottile, medio,
    spesso; predefiniti blu e sottile come la penna, dalla 0.114.1). Si scrive sulla pagina con il pennino (pensato per questo), il dito o il mouse: il tratto parte dal punto
    toccato e si vede mentre lo si scrive. I tratti scritti di seguito restano sulla pagina e, dopo 1,2 secondi senza
    scrivere (`INK_PAUSE`), entrano nel brano insieme, una riga `{ink}` ciascuno e un solo passo di annulla (scrivere
    non aspetta il ridisegno della pagina); cambiare strumento, chiudere *Note* o *Annulla* li fanno entrare subito.
    Mentre *A mano* è attiva la pagina **non scorre** con il tocco (dalla 0.116.3; dalla 0.116.6 con ogni strumento:
    evidenziatore, cancella, penna e *Sposta*, `MarkerTool.drawing`): sul livello della pagina un
    trascinamento verticale e uno orizzontale, non un *pan*, prendono il tocco prima dello scorrimento dell'anteprima
    (il pan chiede il doppio della distanza, e con il pennino l'app confondeva scrittura e scorrimento); un tratto
    troppo corto per essere un trascinamento (un punto, un pezzetto di lettera) lo raccoglie il tocco con i suoi
    spostamenti. Per scorrere si tocca la mano di *Scorri* (o si chiude *Note*).
  - **Cancella** (dalla 0.114.1; *Gomma* fino alla 0.116.1): il pulsante con l'icona della gomma e tre grandezze (1–3), dalla più piccola alla più grande
    (raggio di 4, 9 e 18 punti dello schermo, `ERASER_SIZES`). Passata sulla pagina toglie le pennellate
    dell'evidenziatore, i tratti scritti a mano e (dalla 0.114.2) le note della penna che tocca, interi (una nota
    quando la gomma ne tocca il riquadro); mentre la si passa lascia una scia grigia e ciò che prende sparisce, al
    rilascio le sue righe si tolgono dal brano, un passo di annulla (`marks.mark_lines`, `touches`, `near_box`,
    `remove_lines`). Dalla 0.116 il pulsante è un menu a tendina (`marker_tool.kind_menu`, `Settings.eraser_kind`): chiuso
    mostra solo l'icona di quella in uso e la freccina (dalla 0.116.1), aperto le elenca con icona e nome, e sceglierne
    una sceglie lo strumento.
    **Gomma**, predefinita, toglie solo le note come sopra (anche i tratti del cancellino); **Cancellino** (icona del
    pennello) cancella anche il contenuto del PDF, come un pennarello bianco: dove passa la pagina diventa bianca mentre
    lo si passa, le note che tocca si tolgono (non i tratti di cancellino già fatti) e al rilascio il suo tratto diventa
    una riga `{whiteout}`, tutto in un passo di annulla; solo sulle pagine del PDF.
  - **Testo**: i pulsanti *Penna* e *Sposta* (dalla 0.114.3 solo icone, la T e le quattro frecce, con il nome nel
    suggerimento), quattro inchiostri (blu, nero, rosso e, dalla 0.115.1, grigio matita `grey`) e la grandezza della scrittura in punti su un A4 (dalla 0.115:
    da 8 a 30, 11 di base; nella riga `{pen}` resta in millesimi della larghezza, `marks.pen_size_of`, `pen_pt`; prima
    tre grandezze).
    Con la **penna** (dalla 0.113 direttamente sulla pagina, senza finestra; `MarkerTool.edit_note`) un tocco apre lì un
    campo nell'inchiostro e nella scrittura scelti, su fondo bianco, dove si scrive la nota (Invio va a capo); un tocco
    accanto, o un altro strumento, la conclude e diventa una riga `{pen}` in quel punto, un passo di annulla. Conclusa
    con un tocco accanto, lo strumento diventa *Sposta* (dalla 0.113.2), per metterla subito al suo posto. Un tocco su
    una nota esistente la riapre per correggerla; svuotata, la nota si toglie. Mentre è aperta, inchiostro e grandezza
    della palette cambiano **quella nota** (dalla 0.113.1; il campo resta aperto, la nota si riscrive alla fine).
    Correggendo una nota esistente la palette mostra il suo inchiostro e la sua grandezza; alla fine la penna torna ai
    suoi (dalla 0.113.3: la penna nuova resta blu e piccola, salvo scelta).
    Con la penna e con *Sposta*, una cornice compare attorno alla nota sotto il puntatore (dalla 0.113.1): quella che un
    clic prende. Mentre si scrive, frecce, spazio e ⌘Z
    restano al campo (non girano pagina né annullano il brano).
    Con **Sposta** (dalla 0.113, `MarkerTool.move_note`) si prende una nota e la si trascina: mentre si muove si vede
    dove andrà, con una cornice, e al rilascio la sua riga cambia solo nel punto `x,y`, un passo di annulla. Un doppio
    clic su una nota passa alla penna e la apre per correggerla (dalla 0.113.4).
  Le scelte si ricordano (`Settings.marker_color`, `marker_size`, `ink_color`, `ink_size`, `eraser_size`, `eraser_kind`, `pen_color`,
  `pen_pt`). Non c'è nello
  schermo intero. Per togliere una pennellata: *Annulla*, o si cancella la sua riga nell'editor.

### 2.3 Sezioni

```
{start_of_<tipo>: Etichetta opzionale}
...righe musicali...
{end_of_<tipo>}
```

- `<tipo>` è **libero**: `intro`, `verse`, `chorus`, `bridge`, `solo`, `instrumental`, `outro`, `coda`…
- L'etichetta è ciò che viene mostrato (`{start_of_verse: Strofa 2}` → "Strofa 2"). Senza etichetta si mostra il tipo con iniziale maiuscola.
- Le sezioni **non si annidano**: aprire una sezione prima di chiudere la precedente genera un warning.
- Ogni sezione inizia su una nuova riga di pentagramma.
- `{start_of_…}` / `{end_of_…}` si scrivono di solito su una riga propria; scritte **dopo degli accordi sulla stessa riga** (`[C] {end_of_verse}`, `| [C] [D] {end_of_verse}`) chiudono prima le battute lette fin lì, che appartengono alla sezione che si chiude. Fino alla 0.54 il parser si fermava con un errore.

### 2.4 Accordi e durate

```
[Accordo]           durata implicita (§2.5)
[Accordo:durata]    durata esplicita in movimenti
```

- **Unità = la nota del denominatore del metro** (dalla 0.47, §9b punto 3): quarti in 4/4, 3/4, 2/4; ottavi in 6/8, 7/8, 12/8; minime in 2/2. Una battuta vale quindi `num` unità (6/8 → 6, 2/2 → 2) e `[C:3]` in 6/8 è mezza battuta. Prima della 0.47 l'unità era sempre il quarto (6/8 = 3 movimenti). Il motore conta internamente in quarti.
- Risoluzione minima: **mezza unità** (`[C:1.5]`, `[G:0.5]`; in 6/8 mezzo ottavo). Durate non multiple di 0,5 vengono arrotondate con warning.
- Il **testo** che segue un accordo (fino al prossimo accordo o stanghetta) è la sillaba/parola cantata su quell'accordo.
- Il testo prima del primo accordo di una battuta viene agganciato al primo evento della battuta.

**Sintassi del nome accordo**

```
Accordo  := Radice Qualità? ( "/" Basso )?
Radice   := [A-G] ( "#" | "b" )?
Basso    := [A-G] ( "#" | "b" )?
Qualità  := testo libero: m, maj7, m7b5, 7b9, 7#9, sus4, dim7, add9, 6/9* …
```
\* Il parser riconosce radice e basso (necessari per la trasposizione); la qualità è conservata così com'è. Nel disegno le **scritture equivalenti** si mostrano in un solo modo (dalla 0.47, §9b punto 7): `Maj7` `M7` `ma7` `Δ` → `maj7`, `-` `min` `mi` → `m`, `ø` `-7b5` → `m7b5`, `°` `o` → `dim`, `+` → `aug` (e con i simboli jazz Δ, –, ø, °, +); conta solo l'inizio della qualità, il resto (`7`, `9`, `add9`, `sus4`, `#11`…) resta com'è scritto. Nel rendering `b` e `#` diventano `♭` e `♯` sulla radice, sul basso e davanti ai numeri (`Bbm7b5` → `B♭m7♭5`, `F7#9` → `F7♯9`).

**Simboli speciali al posto dell'accordo**

| Token | Significato | Rendering |
|---|---|---|
| `[N.C.]` o `[N.C.:d]` (v1: `[/]`) | **Stop**: nessun accordo; silenzio fino al prossimo accordo. Si comporta come un accordo per le durate. | `N.C.` |
| `[/]` o `[/:d]` (dalla v2) | **Barra**: un simbolo al posto di un accordo, con la sua durata come un accordo (`[C] [/] [/] [G]` = *C / / G*); l'accordo di prima continua. | una `/` dove comincia |
| `[_]` o `[_:d]` (dalla v2) | **Spazio**: un movimento senza accordo, con la sua durata come un accordo; l'accordo di prima continua. `[C:1] [_:1]` si stampa come `[C:2]`, ma nell'editor visuale lo spazio si sceglie e si sostituisce con un accordo. | niente |
| `[%]` o `[%:d]` | **Ripetizione**: un simbolo al posto di un accordo, con la sua durata come un accordo; l'accordo di prima continua. | un `%` piccolo dove comincia, come un accordo; una battuta vuota o fatta di un solo `[%]`: il grande segno di ripetizione al centro |

### 2.4b Segni ritmici e accordi opzionali

Si scrivono **dentro le parentesi quadre** dell'accordo (aggiunte al formato v1): il nome dell'accordo resta separato, quindi trasposizione e durate funzionano come sempre. Si combinano liberamente: `[<(G7):2~ fermata]`.

| Sintassi | Significato | Resa |
|---|---|---|
| `[(C)]` oppure `[C?]` | **accordo opzionale** | l'accordo tra parentesi tonde `(C)` |
| `[<C]` / `[<<C]` | **anticipo** di un ottavo / di un sedicesimo (l'accordo arriva prima del movimento) | `<` / `<<` piccoli davanti all'accordo |
| `[C~]` (o la parola `tie`) | **legatura** all'accordo seguente (tenuto, non ribattuto) | arco sopra le sigle fino all'accordo seguente; se questo è nella riga dopo, l'arco arriva in fondo alla riga e riparte all'inizio della successiva |
| `[C,]`, `[C,,,]` (**solo v1**) | **colpi**: uno per virgola. **Tolti nella v2**: la conversione li riscrive come `[/]` dopo l'accordo, con le durate che avevano (`[C,,,]` → `[C:1] [/:1] [/:1] [/:1]`); un file v2 con le virgole ha un warning | barre oblique sul rigo, distribuite in parti uguali sulla durata dell'accordo |
| `[C fermata]` | **corona** | corona sopra il rigo, centrata sull'accordo (sopra il testo, se la battuta ne ha) |
| `[C diamond]` o `[C <>]` | **rombo**: accordo tenuto, lasciar suonare | rombo vuoto subito dopo l'accordo |
| `[A "1°"]`, `[Dm7 "ad lib."]` | **annotazione**: testo breve sull'accordo (gradi, indicazioni, "1° giro"…) | testo piccolo sopra il rigo all'altezza dell'accordo; se la riga ha testo cantato, in una corsia sopra le parole (+10 pt); troncato con "…" prima dell'annotazione seguente; con la corona, la corona sta sopra |
| `[% "testo"]` | annotazione su una battuta **senza accordo nuovo** (ripetuta) | come sopra, sopra il segno `%` |
| `["testo"]`, `["---"]` | la stessa cosa, **senza il `%`** (dalla 0.67): un'annotazione da sola, anche nel testo cantato | come `[% "testo"]`, nessun warning |

**Evidenziatore** (dalla 0.64, `Layout.annotation` / `highlighter`): sotto ogni annotazione c'è una pennellata gialla dall'aspetto manuale: bordi ondulati, estremità oblique da punta a scalpello, leggera pendenza e una seconda passata più carica su una parte. È opaca e disegnata prima del testo. L'irregolarità è pseudo-casuale ma **stabile**: dipende da testo, battuta e movimento, quindi è uguale a ogni ridisegno, sullo schermo e nel PDF, e diversa da un'annotazione all'altra. Le righe `{text}` e le note dei richiami non sono evidenziate.

**Sopra accordi grandi** (dalla 0.88.2, `Layout.annotation_base`, `annotation_room`): con accordi o annotazioni ingranditi (oltre il 140 % circa, §4.2) l'annotazione sale quanto serve perché la pennellata non copra la cima dell'accordo, e la riga si allarga verso l'alto dello stesso spazio; anche la corona sale sopra l'accordo. Alle dimensioni normali non si sposta nulla.

- Ordine dentro le parentesi: `<`/`<<`, poi il nome (eventualmente tra parentesi tonde), poi `:durata`, poi `~` e virgole (anche prima dei due punti o dentro le parentesi tonde: `[(D7~)]`), infine le parole `fermata`, `diamond`, `<>`, `tie` separate da spazi. L'annotazione tra virgolette può stare ovunque dopo il nome (`[Bm:2 "ad lib." fermata]`); gli spazi multipli al suo interno si riducono a uno; non può contenere `]`.
- I segni sono **notazione**: non cambiano le durate (un anticipo non sposta l'accordo nella griglia della battuta).
- Simboli musicali dal font SMuFL dello stile (MS Hand, o quello scelto, §4) in tutti i temi; lo spazio occupato da parentesi, anticipo e rombo conta nel calcolo della larghezza delle battute.
- Diagnostica: warning per una parola sconosciuta (`[C foo]`) e per più di due `<`.

Esempi: `src/examples/006_segni_ritmici.chs`, `src/examples/007_accordi_opzionali.chs` e `src/examples/008_annotazioni.chs`.

### 2.4c Voicing per pianoforte

Dalla 0.77 (formato v2, aggiunta): dentro le parentesi dell'accordo `$left=` e `$right=` dicono quali **gradi
dell'accordo** suona ciascuna mano, separati da virgole: `[C7 $left=3,7 $right=9,b5]` (sinistra terza e settima,
destra nona e quinta bemolle). Modulo `voicing.py`; nel modello `Event.left` / `Event.right` (i gradi come scritti).

- **Gradi** da 1 a 13, con `b` o `#` davanti (`b9`, `#11`). Un grado scritto senza alterazione è quello
  **dell'accordo** (`voicing.interval`): 3 minore negli accordi minori, diminuiti e semidiminuiti; 5 diminuita con
  `dim`, `ø`, `m7b5`, `b5`, aumentata con `aug`, `+`, `#5`; 7 maggiore con `maj`/`Δ`, diminuita in `dim7`, minore negli
  accordi di settima, nona, undicesima, tredicesima (non in `6/9`); 9, 11, 13 alterati se il nome ne porta una sola
  alterazione (`C7b9`: il 9 è D♭); altrimenti il grado della scala maggiore. Con `b`/`#` si altera il grado della scala
  maggiore (`b5` è G♭ in ogni accordo di C).
- **Ottave** (`voicing.pitches`): ogni mano sale nell'ordine scritto, ogni grado sul primo tasto sopra la nota
  precedente; la sinistra parte dall'ottava sotto il Do centrale (Do3–Si3), la destra dal primo tasto sopra l'ultima
  nota della sinistra (senza sinistra, dall'ottava del Do centrale).
- **Tastiera** (`voicing.keyboard_ops`): le ottave intere che servono, da Do a Si (`voicing.octaves`), in una cornice
  bianca arrotondata; tasti della sinistra **arancioni** (`#E67E22`), della destra **verdi** (`#27AE60`); un puntino sul
  Do centrale. Sta sopra l'accordo, centrata, dentro la pagina (sotto l'accordo se sopra non c'è posto).
- **Senza voicing scritto** (dalla 0.78): le note dell'accordo dalla tonica, solo mano destra, dall'ottava del Do
  centrale (`voicing.chord_degrees`, `voicing.default_pitches`): 1, 3 (4 con `sus`, 2 con `sus2`), 5, 6 se c'è, 7 negli
  accordi di settima e oltre, poi le estensioni (11 e 13 portano il 9; le alterazioni scritte, `b9` `#11` `b13`, al
  posto del grado naturale; `alt` = ♭9 ♯9 ♭13; `add9`); il basso dopo `/` non conta (il `/9` di `6/9` sì).
- **Sul foglio** (dalla 0.80; anche PDF e SVG): `{voicings: hide|show|all}` nell'intestazione (formato v2, aggiunta),
  *Aspetto › Accordi e note › Voicing* (*Nascondi* / *Mostra* / *Tutti*, una prova come le altre) o `--voicings`.
  `hide` (predefinito) nessuna tastiera sul foglio; `show` quelle dei voicing **scritti** (`$left`/`$right`), ogni volta;
  `all` quella di **ogni accordo**, solo **la prima volta** che compare nel brano con quel voicing (un C7 una volta, un C7 con
  un suo `$left`/`$right` diverso un'altra; `Layout.plan_voicings`). Le tastiere stanno in una **fascia in cima alla
  riga** (`Layout.voicing_room`, alta quanto la tastiera ridotta, `PRINT_K` = 0,62, più 4 punti: la riga cresce, nulla si
  sovrappone), dall'accordo in poi verso destra, mai sopra la tastiera prima (si spostano a destra) e dentro il margine.
  Righe di battute e battute notate; **non** nella vista Testo (le righe di parole non hanno la fascia).
- **Al passaggio del mouse**: nell'**anteprima dell'app**, con il mouse sopra l'accordo o **toccandolo** (tablet: un tocco
  la mostra, un altro tocco sullo stesso accordo la nasconde, un tocco su un altro accordo mostra la sua; anche a schermo
  intero continuo; a schermo intero per pagine il tocco gira pagina, quindi lì solo il mouse) (`DisplayList.voicings`,
  la casella dell'accordo e le operazioni della tastiera, per ogni accordo; `flet_view.voicing_layer`). **Non** nel PDF né in SVG: la pagina
  disegnata non cambia. Vale per gli accordi delle righe, della vista Testo e sopra le note.
- Il voicing segue la trasposizione (sono gradi). L'editor visuale degli accordi lo conserva (`chords_edit.Chord.voicing`)
  e lo toglie se l'accordo diventa un simbolo.
- Diagnostica: warning per `$nome` diverso da `left`/`right`, per un grado non valido (`15`, `x`) e per un voicing
  su un simbolo o su N.C.

Esempio: `src/examples/008_annotazioni.chs` (sezione *Voicing*).

### 2.4d Parole evidenziate

`==parole==` (dalla 0.101) evidenzia parole del **testo cantato** e delle **righe `{text}`** con lo stesso evidenziatore giallo delle annotazioni (§2.4b, `Layout.highlighter`): i segni `==` non si stampano e non contano nella larghezza del testo (`Layout.MARK`, `Layout.words`). Un'evidenziazione aperta continua sulle sillabe seguenti, anche in altre battute, fino al `==` che la chiude o alla fine della riga dello spartito (o della riga di testo): ogni sillaba ha la sua pennellata. Vale nella vista Spartito, nella vista Testo (§4.9) e nella griglia; gli accordi, le annotazioni e il resto non leggono i segni. Nell'editor i `==` sono in grigio. Aggiunta al formato v2 (non distruttiva: nel testo `==` non aveva altri significati).

```
| [F]==canta | [G]piano== | [C]e poi |
{text: Attenzione: ==entra il coro== alla seconda volta}
```

### 2.5 Battute: modalità esplicita

Una riga che contiene almeno una stanghetta è in **modalità esplicita**: le battute sono delimitate da `|`.

```
| [C]Prima riga del [Cmaj7]testo | [F]qui |
```

Regole di durata dentro una battuta delimitata:

1. Si sommano le durate esplicite.
2. I movimenti rimanenti si dividono **in parti uguali** tra gli accordi senza durata.
3. La quota è arrotondata per difetto al mezzo movimento; **l'ultimo** accordo senza durata prende il resto.
   - 4/4, `| [C] [G] |` → 2 + 2
   - 4/4, `| [C:3] [G] [D] |` → 3 + 0,5 + 0,5
   - 4/4, `| [C] [G] [D] |` → 1,5 + 1,5 + 1
   - 3/4, `| [G]hour [Em]I |` → 1,5 + 1,5
4. Se la somma delle durate esplicite **supera** la battuta → **errore** (warning, la battuta viene comunque disegnata).
5. Se tutte le durate sono esplicite e la somma è **inferiore**, l'ultimo evento si allunga fino a fine battuta.
6. Una battuta **senza accordi** (es. `| grace, how |` o `| |`) **prosegue l'accordo precedente** → rendering `%`.

Le battute vuote tra due stanghette contano (`| [G]see. | |` = 2 battute).

### 2.6 Battute: modalità implicita

Una riga **senza stanghette** è in modalità implicita:

- ogni accordo dura quanto indicato; **senza durata dura una battuta intera**;
- le battute si riempiono in ordine; un accordo che supera la stanghetta **prosegue** nella battuta successiva (rendering `%` se la battuta non ha altri accordi);
- se la riga termina con una battuta incompleta, l'ultimo evento viene allungato (warning);
- il testo **prima del primo accordo** (`La [G]luna`) va con quell'accordo, come fra le stanghette (dalla 0.64: prima la riga intera andava persa, accordi compresi); una riga senza nessun accordo dà un warning.

```
[Gm7:2] [C7:2] [Am7:2] [D7:2] [F7:1] [/:3]
→ | Gm7 C7 | Am7 D7 | F7 / |
```

### 2.7 Stanghette e ripetizioni

| Token | Significato |
|---|---|
| `\|` | Stanghetta: chiude la battuta corrente. |
| `\|\|` | Doppia stanghetta alla fine della battuta corrente. |
| `\|:` | Inizio ritornello (repeat start) sulla battuta seguente. |
| `:\|` | Fine ritornello: il blocco si suona **2 volte**. Vale a inizio riga o dopo uno spazio, un accordo `]`, una stanghetta o una direttiva `}`; **attaccato a una parola** (`Dico:\|`) i due punti sono testo e la `\|` una stanghetta semplice (dalla 0.46.1; prima diventava una fine di ritornello senza avviso). |
| `:\| xN` | Fine ritornello: il blocco si suona **N volte** (es. `:\| x3`). |

```
|: [G] | [C] | [G] | [D7] :|            → ripetuto 2 volte
|: [Ab]A-men | [Db] :| x3               → ripetuto 3 volte
```

- Per N = 2 non si mostra alcuna indicazione (convenzione da spartito). Per N ≥ 3 si mostra **`xN` in grassetto** sopra la fine del ritornello.

**Casse di volta (1. / 2.)**

```
|: [Gm7] [C7] | [Am7] [D7] |
{volta: 1} [Gm7] [C7] | [F7] [D7] :|
{volta: 2} [Gm7] [C7] | [F7] ||
```

| Regola | Dettaglio |
|---|---|
| Apertura | `{volta: N}` (o `{volta: 1, 2}` → "1., 2.") prima della prima battuta della volta, in linea o su riga propria. |
| Chiusura | La volta termina: alla battuta con `:\|` (parentesi **chiusa**, con gancio verso il basso); all'apertura di un'altra volta; con `{volta_end}` (aperta) o `{volta_end: hook}` (chiusa); a fine sezione (aperta). **Gli a capo del file non la chiudono** (dalla 0.47, §9b punto 4): una volta lunga può occupare più righe. |
| Fine della 2ª volta | L'ultima volta (2ª, 3ª…) che non torna indietro chiude la struttura ripetuta: riceve **automaticamente la doppia stanghetta**. Dal MusicXML viene letto anche lo stile della stanghetta (`bar-style` light-light / light-heavy → doppia). |
| Allineamento | La 2ª volta (e le successive) **inizia sempre una riga nuova, allineata a destra**: finisce dove finisce la riga della 1ª volta, così le due volte stanno una sotto l'altra. A sinistra resta **spazio bianco** (nessun rigo al posto delle battute "mancanti"): la riga contiene **solo le battute** della volta, senza chiave né armatura, aperte da una stanghetta; dopo la volta si va a capo. Se è **più lunga** della 1ª, comincia sotto l'inizio della 1ª volta e prosegue oltre, con il pentagramma intero. |
| Resa | Linea orizzontale sopra il rigo con gancio iniziale e numero in grassetto; gancio finale solo se chiusa. Se la volta attraversa l'a capo continua sulla riga successiva senza ripetere il numero. Le righe con una volta ricevono 15 pt di spazio in più in alto. |
- Il testo mostrato è quello scritto (primo giro). Strofe multiple sotto lo stesso ritornello: vedi §8.

### 2.8 Cambi di tonalità e di tempo

`{key: …}` e `{time: …}` possono comparire **ovunque**: su riga propria (tra sezioni o dentro una sezione) o **in linea** subito dopo una stanghetta. Valgono dalla battuta successiva in poi. Dopo la prima battuta sono **sempre cambi**, anche se il brano non ha `{key}`/`{time}` nell'intestazione: le battute precedenti sono in Do e 4/4, che diventano tonalità e metro del brano (fino alla 0.44.0 il primo `{key}`/`{time}` diventava quello del brano anche se arrivava dopo la musica, e il cambio non si vedeva). Lo stesso per il metro di un MusicXML citato dopo le prime battute. Anche le schede della libreria leggono tonalità e metro solo prima della musica, contata come il parser: battute, accordi, note o MusicXML; le righe di sole parole (vista Testo) non sono musica, quindi un `{key}` dopo di esse è la tonalità del brano anche nella scheda (dalla 0.67.1; `library.read_info`, indice della libreria riletto con `INDEX_VERSION` 6).

**Brano senza tonalità** (dalla 0.67): un brano con accordi e senza `{key}` prima della musica dà il warning `no {key} before the music: the song is read in C (write {key: …} in the header)`, sulla riga della prima battuta con un accordo (toccandolo l'editor ci va). Il brano si legge comunque in Do (armatura vuota, trasposizione da Do), ma l'intestazione non scrive la tonalità (§4.1), e nell'editor si vede quella rilevata dagli accordi (§8.2e). Un brano senza accordi (solo parole) non ha il warning. Le **importazioni** (ChordPro e testo con gli accordi sopra, §9d e §9e; chordsheet.com, §9) di un brano senza tonalità scrivono nell'intestazione **la tonalità rilevata dagli accordi** (`keyfind.add_key`), così il brano importato non ha il warning; iReal Pro dà sempre la sua. Gli esempi e i frammenti del sito disegnati dal motore (in Do) non lo hanno.

```
| [G7]ultimo giro || {key: Db} [Db]modulazione | [Gb] |
| [Gm7]come | {time: 2/4} [C7]per | {time: 4/4} [F7]magia |
```

- **Cambio di tonalità**: doppia stanghetta automatica prima della battuta che cambia; nuova armatura con **bequadri di cortesia** quando si perdono alterazioni (es. G → Ab: ♮ sul Fa, poi 4 bemolle). Da quel punto ogni riga riparte con la nuova armatura. Sotto il pentagramma, all'altezza della nuova armatura, compare anche la **nuova tonalità per esteso** ("Key E♭", "Key F♯m", nello stesso stile dell'intestazione: font delle note del tema, 9 pt, grigio), sia quando il cambio è a metà riga sia quando apre una riga (anche nei richiami trasposti); nelle righe successive c'è solo l'armatura.
- **Cambio di tempo**: il nuovo metro compare nella battuta in cui cambia; tutte le regole di durata usano il nuovo numero di movimenti.

### 2.8b Segni di navigazione (Segno, Coda, D.C./D.S., Fine) e righe di testo

Aggiunte al formato v1 (compatibili: i file v1 esistenti non cambiano significato).

| Direttiva | Dove va | Resa |
|---|---|---|
| `{segno}` | all'**inizio** della battuta **seguente** | segno 𝄋 (SMuFL, il font musicale dello stile) sopra il rigo, a sinistra |
| `{coda}` | all'**inizio** della battuta **seguente** (dove si salta) | segno di coda ⊕ sopra il rigo, a sinistra |
| `{to_coda}` | alla **fine** della battuta in cui è scritta | "To Coda ⊕" sopra il rigo, allineato a destra; il testo si può cambiare: `{to_coda: al ⊕}` |
| `{fine}` | alla **fine** della battuta | "Fine" a destra; la battuta riceve la **doppia stanghetta** |
| `{dc}`, `{dc: al Fine}`, `{dc: al Coda}` | alla **fine** della battuta | "D.C." seguito dal valore così come è scritto |
| `{ds}`, `{ds: al Coda}`, `{ds: al Fine}` | alla **fine** della battuta | "D.S." seguito dal valore |

- **Quale battuta**: i segni d'inizio (`segno`, `coda`) valgono per la battuta che segue, come `{volta}`. Quelli di fine valgono per la battuta **in cui sono scritti** (`| [D7] {to_coda} |`); scritti subito dopo una stanghetta, su riga propria o in fondo alla riga, per la **battuta precedente** (`| [D7] | {ds: al Coda}`). Nelle righe senza stanghette contano la posizione fra gli accordi: dopo un accordo → fine della battuta in cui quell'accordo finisce; prima di un accordo → inizio della battuta in cui comincia.
- **Resa**: i segni d'inizio stanno a sinistra della battuta (dopo il segno di ritornello), le indicazioni di fine allineate a destra sulla stanghetta (a sinistra dell'eventuale `x3` del ritornello), in grassetto nel font delle etichette del tema. Più indicazioni sulla stessa battuta si affiancano. **Altezza**: se la riga non ha testo cantato, case di volta né battute notate, i segni stanno **appena sopra il rigo**, nello spazio che altrimenti occuperebbe il testo (la riga cresce di soli 4 pt); altrimenti hanno una **corsia** propria di 21 pt sopra testo e case di volta.
- **Richiami** (`{ref}`): le copie non ripetono segni né righe di testo, che restano nella sezione originale.
- **Diagnostica**: warning per un segno di fine prima di qualsiasi battuta, per un `{segno}`/`{coda}` a fine sezione (nessuna battuta lo segue).
- Il brano **non viene "srotolato"**: i segni sono indicazioni per chi suona, come sulla carta.

**Righe di testo** `{text: …}` (su riga propria, **dentro una sezione**): una riga di testo libero nello spartito, nel punto in cui è scritta (indicazioni d'esecuzione, note per i musicisti). Prima della prima battuta → sotto il titolo della sezione; fra due righe musicali → la riga seguente comincia dopo il testo (a capo forzato); dopo l'ultima battuta → in fondo alla sezione. Testo a tutta larghezza, a capo automatico, nel font delle note del tema (10,5 pt); resta sulla stessa pagina della riga che lo segue. Fuori da una sezione → warning, ignorata. Non si traspone. Diversa da `{comment}` e dalle righe `#`, che non vengono stampate. `{comment: …}` e `{c: …}` sono **sinonimi** di `{text}` (dalla 0.47, come in ChordPro, dove `{comment}` è stampato); le note che non vanno stampate si scrivono nelle righe che iniziano con `#`.

Esempi: `src/examples/011_segno_e_coda.chs` (D.S. al Coda, solo sigle: segni bassi), `src/examples/012_segni_con_testo.chs` (D.S. al Coda con testo cantato: segni sopra il testo) e `src/examples/010_da_capo_al_fine.chs` (D.C. al Fine).

### 2.9 Richiami (`ref`)

```
{ref: Etichetta}
{ref: Etichetta x2}
{ref: Etichetta | nota}
{ref: chorus x2 | tutti insieme}
{ref: Strofa 1 = Strofa finale | un semitono sopra}
{ref: Ritornello $volta 2 = Ultimo ritornello}
{ref: Strofa $once}
{ref: Ritornello x2 $short | tutti insieme}
```

- Ripete una sezione **già definita più sopra** (non si può richiamare una sezione futura → warning).
- Ricerca: prima per **etichetta** (case-insensitive), poi per **tipo** (prima sezione di quel tipo).
- `xN` ripete la sezione N volte di seguito; l'intestazione mostra `×N`.
- Il testo dopo `|` è una **nota** mostrata accanto all'intestazione, in corsivo grigio. Il nome nel box è preceduto da **`[R] `** (dalla 0.63; prima la nota cominciava con "reprise").
- `= Nome` (dopo l'etichetta e l'eventuale `xN`, prima della nota) mostra il richiamo **con un altro nome** (dalla 0.45): `{ref: Ritornello x2 = Ritornello finale | tutti insieme}`. Il colore resta quello della sezione richiamata, anche se `section_colors` lo lega alla sua etichetta (§4.6: si cerca l'etichetta mostrata, poi quella della sezione richiamata, poi tipo e gruppo); senza nome dopo `=` resta quello originale. Una sezione con `=` nell'etichetta non si può richiamare per etichetta (si richiama per tipo).
- `$volta N` (dopo l'etichetta, prima o dopo `xN`) suona la sezione **una volta sola andando dritto alla volta N** (dalla 0.45): restano le battute comuni e quelle della volta N, spariscono le altre volte, il ritornello che le conteneva (inizio e fine) e le parentesi delle volte; i ritornelli fuori dalle volte restano. Tipico per l'ultimo ritornello: `{ref: Ritornello $volta 2}`. Una sezione senza la volta N → warning e copia intera. Si combina con `xN`, `= nome` e la nota.
- `$once` suona la sezione **senza ritornelli** (dalla 0.46): tolti `|:`, `:|`, `:| xN` e le parentesi delle volte, ogni parte ripetuta una volta sola; di ogni gruppo di volte resta **l'ultima** (quella che esce dal ritornello), oppure la volta N se c'è anche `$volta N` (se un gruppo non ha la volta N, la sua ultima, con un warning). - `$short` stampa solo il **box** del richiamo (`[R] nome`, `xN`, nota) **senza le battute**, che sono già scritte più sopra: risparmia spazio sul leggio (dalla 0.46). Se la tonalità è cambiata rispetto all'originale lo dice la nota accanto ("Key A"), perché nessuna battuta lo mostra; un cambio di tonalità o di tempo scritto prima del richiamo si vede sulla prima battuta scritta dopo. Un richiamo `short` non ha battute per il resto del brano (griglia, `{ref}`, conteggi).
Le opzioni dopo l'etichetta (`xN`, `$volta N`, `$once`, `$short`) vanno in qualsiasi ordine; il `$` (dalla 0.46.1) le distingue dalle parole del nome di una sezione: `{ref: Prima volta 2}` richiama la sezione "Prima volta 2" (nella 0.45.0–0.46.0 si scrivevano senza `$`: quella sintassi non è più letta e un richiamo scritto così dà un warning che mostra la riga corretta, es. "`'once'` is an old syntax, now written with $: `{ref: Rit $once}`"). Se **tutto il testo** del richiamo è il nome di una sezione esistente, è quella sezione, anche quando il nome contiene `x2`, `=` o `|` ("Strofa x2", "Do = La"); `{ref: Strofa x2 x2}` la ripete due volte. Esempio: `{ref: Ritornello $once = Ultimo ritornello | piano}`.
- **Trasposizione automatica**: se la tonalità corrente è diversa da quella in cui la sezione è stata scritta, il richiamo viene trasposto (es. ultima strofa un semitono sopra con una sola riga). La tonalità della sezione è quella della sua **prima battuta**, quindi conta anche un `{key}` scritto dentro la sezione prima della musica (`{start_of_chorus}` `{key: A}` …); fino alla 0.45.0 contava la tonalità in vigore all'apertura della sezione e un richiamo di quel ritornello veniva trasposto dell'intervallo sbagliato (in Si usciva in Re♭).
- La sezione richiamata conserva ritornelli, doppie stanghette e cambi di tempo interni; un eventuale cambio di tonalità/tempo pendente si applica alla sua prima battuta.
- Nel PDF il richiamo è sempre **espanso** (tutte le battute). Nell'app sarà commutabile espanso/compatto (§7).

### 2.10 Impaginazione dal sorgente

| Direttiva | Effetto |
|---|---|
| `{bars_per_line: N}` **dentro** una sezione | N battute per riga solo per quella sezione. |
| `{bars_per_line: N}` **fuori** da sezioni | N battute per riga da quel punto in poi (come `{bar_width}` e `{notation}` fra le sezioni, §9b punto 2). |
| `{bars_per_line}` (senza valore) | Torna al valore di configurazione. |

**Più battute di quante ne stanno** (dalla 0.72.2, `Layout.bars_cap`, `Layout.fit_cap`): con *Griglia* (`uniform`) il
numero chiesto vale solo se ogni battuta che sta in un posto con 4 battute per riga sta in un posto anche così; altrimenti
si usa il numero più alto per cui ci sta (mai meno di 4). Le battute affollate già con 4 per riga continuano a occupare
più posti. Con *Riempi* (`fit`) si usa il numero più alto per cui nessuna riga della sezione va a capo per mancanza di
spazio. In entrambi i casi **tutte le righe hanno lo stesso numero di battute** e le colonne restano allineate, e il brano
ha l'avviso *"16 bars per line do not fit the page: 10 per line"*. Dipende dalla pagina: in orizzontale o con due colonne
ne stanno di più. Fino alla 0.72.1 il numero chiesto restava, e oltre le 8 battute circa (A4 verticale) molte battute
prendevano due posti: righe di lunghezza diversa e colonne disallineate.
| `{br}` in linea | La battuta in cui compare **inizia una nuova riga**; il conteggio riparte. |
| `{br}` prima di una sezione senza battute o di un `{ref: … $short}` | Il suo box **inizia una nuova riga** invece di affiancarsi al precedente (§4.6). |

Gli a capo del file sorgente **non** determinano gli a capo del rendering: conta solo il numero di battute per riga (configurazione → direttive → `{br}`).

### 2.11 Diagnostica

Il parser non si ferma mai: produce sempre un risultato e una lista di **warning** con numero di riga. Casi segnalati:

- battuta più lunga del metro;
- durata non valida o non multipla di 0,5;
- accordo non riconosciuto;
- direttiva sconosciuta; `end_of_` senza `start_of_` corrispondente; sezione non chiusa;
- `ref` a sezione inesistente o successiva;
- tonalità o metro non validi;
- musica fuori da una sezione; battuta incompleta in modalità implicita;
- riga di solo testo, senza accordi né stanghette: non ha una battuta a cui appartenere e verrebbe persa (dalla 0.46.1 warning, con il suggerimento di `{text: …}`).

Una riga che comincia con `#` è sempre un commento, anche se voleva essere testo cantato ("#1 in classifica"): in quel caso si scrive dopo l'accordo o la stanghetta (`| [C]#1 in classifica |`).

### 2.12 Zone notate (MusicXML)

In alcuni punti, tipicamente intro, riff, parti strumentali o il tema, il pentagramma può contenere **note vere** invece delle sole sigle. Ci sono due modi, che si possono usare anche nello stesso brano: scriverle in un qualsiasi editor di partiture (MuseScore, Sibelius, Finale, Dorico…), esportarle in **MusicXML** e richiamarle dal sorgente (questa sezione), oppure **scriverle direttamente nel `.chs`** con una notazione testuale (§2.12b).

```
{start_of_intro: Intro}
{musicxml: blues_intro_riff.musicxml}            ← tutte le misure del file
{end_of_intro}

{start_of_outro: Coda}
{musicxml: blues_intro_riff.musicxml | 3-4}      ← solo le misure 3–4
| [F7#9:1] [/] |                                 ← si può proseguire con battute normali
{end_of_outro}
```

| Regola | Dettaglio |
|---|---|
| Sintassi | `{musicxml: percorso}` oppure `{musicxml: percorso \| N-M}` (intervallo di misure, anche una sola: `\| 5`). Su riga propria, dentro una sezione. Dal formato v2 (0.68.1) dopo `\|` anche la **parte**: `part=2` (il suo numero, da 1) o `part="Voce"` / `part=Voce` (il suo nome, senza distinguere maiuscole; o il suo id), anche insieme all'intervallo (`\| 3-6 part=2`); funzioni `musicxml.split_options`, `musicxml_parts`. |
| Percorso | Relativo alla cartella del file `.chs`. Formati: `.musicxml` / `.xml` (non compresso) e `.mxl` (compresso). |
| Cosa viene letto | **La parte scelta** con `part=…` (v2), altrimenti la **prima**; con più parti e nessuna scelta, un **avviso** che le elenca ("2 parts: read the first (Accordi), not 2 Voce"); se la parte letta non ha **sigle**, vengono dalla prima altra parte che ne ha (spesso una parte "Chords"). Nel formato v1 si legge la prima parte e basta, senza avviso (`read_musicxml(…, parts_aware=False)`). Della parte, la **voce 1**: note, pause (anche di misura intera), accordi verticali, punti, legature di valore, travature (`beam` 1 e 2), **gruppi irregolari/terzine** (`time-modification` + `tuplet`), **ritornelli** (`barline/repeat` forward/backward, con `times`), **casse di volta** (`barline/ending` start/stop/discontinue), **sigle** (`harmony`, tradotte nella sintassi `.chs`, es. `dominant` → `7`, `half-diminished` → `m7b5`, gradi alterati → `b9`, `#11`), **testo** (`lyric` 1, con trattino per le sillabe spezzate). |
| Cosa viene ignorato | Altre parti e voci, abbellimenti, dinamiche, articolazioni, segni D.S./Coda, chiavi diverse da quella di violino (vedi §10). |
| Integrazione | Ogni misura del file diventa **una battuta** del brano: partecipa alla griglia, a `bars_per_line`, ai `{ref}` e alla trasposizione come le altre. Le sigle del file diventano gli accordi della battuta. |
| Metro | Se il metro del MusicXML è diverso da quello corrente, diventa un cambio di tempo (§2.8). |
| Tonalità | La tonalità resta quella del `.chs` (`{key}`); se l'armatura del file è diversa viene segnalato un warning. Le alterazioni vengono **ricalcolate** rispetto all'armatura del brano. |
| Trasposizione | Le note vengono trasposte come gli accordi e scritte con l'ortografia della tonalità di arrivo (es. in Mi♭: F♯ → E♮, A♭ → G♭). |
| Diagnostica | File mancante o non valido, misura di durata diversa dal metro, armatura diversa → warning con numero di riga. |

Nell'app i file MusicXML si **vedono** in una tab accanto al brano ma **non si modificano** (dalla 0.43): per cambiare quelle battute si convertono in note scritte nel `.chs` (§2.12b, *Conversione di un brano*) con il pulsante *Converti in note nel brano* (§8.2). Il riferimento `{musicxml: …}` resta comunque valido: i brani esistenti non cambiano.

### 2.12b Note scritte nel `.chs`

> Dalla versione 0.38 (modulo `notes.py`, esempio `examples/017_note_nel_brano.chs`). È un'**alternativa** al MusicXML (§2.12), che resta: si possono usare tutte e due, anche nello stesso brano.

**Perché.** Le zone notate sono di solito poche battute (intro, riff, un tema) dentro un brano fatto soprattutto di griglia di accordi, e si scrivono al computer **copiandole da uno spartito**. Con il MusicXML servono un editor di partiture e un secondo file per ogni zona, e una battuta occupa decine di righe di XML. Qui le note si scrivono **nel `.chs`, come le battute di accordi**, con l'anteprima dal vivo accanto per controllare.

**Esempio** (un riff di sei battute in 4/4; nell'ultima riga `@` fissa l'ottava: il do acuto, poi il si bemolle sotto il rigo, e le note seguenti ripartono da lì):

```
{start_of_intro: Intro}
{start_of_notes}
| [Gm7] G8 Bb D F [C7] A G E C | [Am7] C E G B [D7] C# A 3(F E D) |
| [Gm7] D4. C8 [C7] E Eb D C | [F7] F2- F4 R4 |
| [F7] C@5/4 A F D | [Bb7] Bb@3/8 D F Ab C Bb Ab F |
{end_of_notes}
{end_of_intro}
```

Con il testo cantato (una riga `w:` sotto la riga di note):

```
{start_of_notes}
| [F7] D2 Ab | [Bb7] C4 A F A |
w: Blues, blues del lu- ne- dì
{end_of_notes}
```

#### Blocco

| Regola | Dettaglio |
|---|---|
| Delimitatori | `{start_of_notes}` … `{end_of_notes}`, su righe proprie, **dentro una sezione** (come `{musicxml}`). Stessa convenzione dei blocchi di ChordPro (`start_of_abc`). |
| Righe | Dentro il blocco ogni riga che inizia con una stanghetta è una **riga di battute** con le stesse stanghette e ripetizioni della modalità esplicita (§2.5, §2.7: `|` `||` `|:` `:|` `:| xN`, `{volta: N}`). Le righe `w:` sono il testo (vedi sotto); righe vuote e commenti `#` come altrove; `{time}` e `{key}` su riga propria cambiano metro e tonalità come in §2.8. |
| Battute | Ogni battuta del blocco diventa **una battuta notata** del brano, esattamente come una misura MusicXML (§2.12, *Integrazione*): partecipa alla griglia, a `bars_per_line`, ai `{ref}` e alla trasposizione. Una battuta con soli accordi e nessuna nota è una battuta normale a sigle. |
| Accordi | `[Gm7]` come nel resto del `.chs` (§2.4, anche con segni ritmici e annotazioni, §2.4b), **subito prima della nota** su cui cade: la sigla si mette sopra quella nota. Durate `:n` qui non servono e danno un warning. Per un cambio d'accordo durante una nota tenuta si spezza la nota con una legatura: `G2- [C7] G2`. Le **annotazioni** (`[C "1° giro"]`, anche da sole: `["a tempo"]`) si disegnano sopra l'accordo, evidenziate come nelle battute di accordi, in una corsia in più sopra la riga (dalla 0.68; prima si leggevano ma non si vedevano). |

#### Note

| Elemento | Sintassi | Esempi |
|---|---|---|
| Nome | Lettera `A`–`G` come negli accordi (anche minuscola). | `G` `c` |
| Alterazione | `#` diesis, `b` bemolle, `##` / `bb` doppie, `n` bequadro esplicito. **Si scrive sempre l'altezza reale**, anche quando è nell'armatura: in Fa maggiore il si bemolle è `Bb`. | `Bb` `F#` `Bn` |
| Ottava | **Relativa**: ogni nota va all'ottava più vicina alla nota precedente (entro una quarta, contando i nomi delle note e non le alterazioni). `'` sale di un'ottava rispetto a quella scelta, `,` scende (ripetibili: `''`). La prima nota del blocco, se non ha `@`, è la più vicina al **Si centrale** del rigo (B4): fra il Fa sotto il rigo e il Mi sopra. In un accordo verticale conta la prima nota. | `C'` `G,` |
| Ottava assoluta | **Facoltativa**: `@` e il numero d'ottava, con il do centrale = `C4` (notazione scientifica; l'ottava cambia al do: `B@3` è il si appena sotto `C@4`). Vale su qualsiasi nota, anche la prima del blocco; le note seguenti tornano relative a partire da quella. Non si combina con `'` o `,` sulla stessa nota (warning). Si usa `@` e non un numero attaccato perché il numero dopo la nota è la durata (`G4` = sol da un quarto). | `C@5` `Bb@3` `F#@4` |
| Durata | **Figura**: `1` semibreve, `2` minima, `4` semiminima, `8` croma, `16` semicroma, `32` biscroma, `64` semibiscroma (dalla 0.68.1: 4 codette o 4 travi, tasto `5` nella palette; codette e travi per livello, `Layout.LEVELS`); `.` o `..` per il punto. **Si scrive solo quando cambia**: una nota senza durata ha quella della nota precedente (all'inizio del blocco `4`). | `G8 Bb D F` = quattro crome; `D4.` |
| Pausa | `R` più la durata; `R*` = pausa di battuta intera (in qualunque metro). | `R4` `R8.` `R*` |
| Segnaposto | `_` più la durata, come una pausa (dalla 0.73): **tiene il tempo e non si stampa** (né nota né pausa; nell'editor visuale delle note è un trattino grigio). Come una nota può avere sopra un accordo o un'annotazione (`[D7] _2`, `["rit."] _4`) e sotto una sillaba della riga `w:`. Serve a scrivere una battuta poco alla volta: l'editor visuale riempie così le battute nuove. Nel MusicXML è una pausa con `print-object="no"`, e viceversa. | `_4` `_2.` `_` |
| Legatura di valore | `-` subito dopo la nota la lega alla seguente (stessa altezza, anche nella battuta dopo e oltre l'a capo). | `F2- F4` |
| Corda (tablatura) | `~N` in fondo alla nota la suona sulla corda N (numerazione della chitarra: 1 = la più acuta); nei gruppi `< >` dopo ogni nota. Solo per la tablatura (§4.8b). | `A4~3` `<C~5 E~4 G~3>2` |
| Accordo verticale | Note fra `< >`, durata dopo la parentesi. | `<C E G>2` |
| Gruppo irregolare | `3( … )` terzina (3 nel tempo di 2); in generale `N:M( … )`, N note nel tempo di M. Dentro, le figure sono quelle scritte. | `3(F8 E D)` `5:4(C16 D E F G)` |
| Travature | Automatiche, per movimento (semiminima puntata nei tempi composti, 6/8 9/8 12/8); in 4/4 quattro crome semplici sulla stessa mezza battuta si uniscono, come le scrive un editor di partiture. Pause e note da un quarto in su interrompono la travatura. (È l'unica differenza visibile con gli esempi MusicXML, che uniscono le crome a coppie.) | |

Ordine degli elementi di una nota: nome, alterazione, ottava (`'` `,` oppure `@N`), durata, punto, legatura, corda (`F#'8.-~2`). **Dopo `@N` la durata si separa con `/`**, perché il numero d'ottava e quello della durata non si confondano: `C@5/2-` è il do acuto, minima, legato; senza `@` la durata segue direttamente: `C2-`.

Separatori: spazi fra le note (gli accordi `[…]` possono stare attaccati alla nota: `[C7]A`).

#### Testo cantato (`w:`)

- Una riga `w:` subito dopo una riga di note ne contiene il testo: **una sillaba per nota**, separate da spazi; una sillaba che finisce con `-` continua nella seguente (`lu- ne- dì`, disegnate con il trattino come nel MusicXML).
- Le sillabe vanno alle note (e ai segnaposto `_`) in ordine, **saltando pause e note legate** alla precedente; `_` salta una nota (la sillaba precedente si prolunga, melisma); `|` nella riga `w:` riallinea alla battuta seguente (le note rimaste senza sillaba restano senza).
- Il testo si disegna sotto il pentagramma come quello delle battute MusicXML (§4.8).

#### Resa, tonalità, trasposizione

- Il risultato è lo **stesso modello delle battute MusicXML** (`Notation` con le `Note`, §3): impaginazione, PDF e schermo non cambiano (§4.8). Le alterazioni mostrate sono **ricalcolate per battuta rispetto all'armatura** (`♯ ♭ ♮` solo quando servono): scrivere `Bb` in Fa non disegna nessun bemolle, scrivere `B` (o `Bn`) disegna il bequadro.
- **Trasposizione**: le note si traspongono come quelle MusicXML, con l'ortografia della tonalità di arrivo (§5).

#### Diagnostica (warning con numero di riga)

- Battuta di durata diversa dal metro ("measure 2: 3.5 beats in 4/4").
- **Nota scritta senza alterazione che l'armatura altera** (in Fa: `B` invece di `Bb`): warning, perché copiando da uno spartito è l'errore più facile; se il bequadro è voluto si scrive `Bn` e il warning sparisce.
- Elemento non riconosciuto, legatura fra note di altezza diversa, gruppo irregolare non chiuso, sillabe in più rispetto alle note, blocco non chiuso o fuori da una sezione, durata `:n` su un accordo dentro il blocco.

#### App e strumenti

- **Editor**: evidenziazione di note, durate, pause, legature e righe `w:`; `{start_of_notes}` fra i suggerimenti, con il blocco vuoto da completare.
- **Convertitore**: `notes.to_notes_text(misure, tonalità)` scrive il blocco `{start_of_notes}` di misure MusicXML (note, accordi, pause, legature, terzine, ritornelli, volte, testo, corda `~N`; `@N` solo dove un salto lo richiede); rileggendolo si riottengono le stesse note (test). Così è stato scritto `017_note_nel_brano.chs` da `019_note_da_musicxml.chs`.
- **Conversione di un brano** (`library.convert_musicxml(sorgente, file, cartella, nota)`, pulsante *Converti in note nel brano* nell'app, §8.2): ogni riga `{musicxml: file}` / `{musicxml: file | N-M}` del sorgente diventa un blocco `{start_of_notes}` (della parte che la riga sceglie; se il file ha più parti e una riga non ne sceglie, l'app chiede quale con un menu prima di convertire, `library.refs_without_part`, e il commento che resta la riporta, `with_part`) nella tonalità in vigore in quel punto (ultimo `{key}` prima della riga), preceduto da `{time: n/d}` dove il file cambia tempo (un blocco per tratto con lo stesso tempo). La riga del riferimento **resta sopra il blocco come commento** (`# {musicxml: file}  (convertito in note qui sotto)`), per traccia; le righe già commentate non si toccano e il file MusicXML non viene modificato né cancellato. Dopo la conversione il brano viene riletto e confrontato con l'originale (note, accordi, tempi, ritornelli e volte battuta per battuta): il risultato dice se è identico. Si perdono solo i dati che le note scritte non hanno: il tasto imposto della tablatura (resta la corda) e le travature del file (ricalcolate, §2.12b *Travature*). Da fare: un comando della riga di comando; eventuale esportazione inversa verso MusicXML.
- Esempio `src/examples/017_note_nel_brano.chs`: lo stesso brano di `019_note_da_musicxml.chs` con le zone notate scritte nel `.chs`; i test controllano che le note siano identiche a quelle lette dai MusicXML.

#### Compatibilità

- È un'**aggiunta** al formato `v1` (§2.14): i brani esistenti, con o senza MusicXML, non cambiano significato e non serve convertirli.
- Un brano che usa il blocco, aperto con una versione dell'app precedente alla 0.38 (verificato): gli **accordi e la griglia si leggono**, ma ogni blocco diventa una **sezione in più chiamata "Notes"** (quella che lo contiene resta vuota), le note compaiono come testo cantato sotto le battute e ci sono dei warning (sezione non chiusa). Il file non si rovina; aggiornando l'app si vede giusto. Con la libreria sincronizzata conviene aggiornare tutti i dispositivi prima di usarlo.

#### Scelte

Durate come figure; ottava relativa (prima nota vicina al Si centrale) con l'ottava assoluta `@N` facoltativa e la durata dopo `/`; alterazioni sempre scritte, anche quelle in armatura, con `n` per il bequadro esplicito; blocco `{start_of_notes}` … `{end_of_notes}`; testo su riga `w:`; `R*` per la pausa di battuta intera; travature automatiche; MusicXML che resta come alternativa.

### 2.12c Editor visuale delle note

> Dalla 0.56 (modulo `notes_edit.py`, solo libreria standard; pannello dell'app in `src/note_editor.py`). Dalla 0.68 è la **palette delle note dell'editor visuale della sezione** (§8.2, `src/visual_editor.py`): compare toccando una nota; come finestra a sé resta solo per un blocco di note fuori da ogni sezione. Non cambia il formato: è un modo di scrivere i blocchi di §2.12b. **Palette** a gruppi con un titoletto (*Modifica* per primo dalla 0.68, come nella palette dell'accordo della nota, poi *Inserisci*, *Altezza*, *Durata*: *Sciogli gruppo* è una X sempre presente, rossa su una nota di un gruppo e grigia e disattivata altrove, così la palette non si sposta mai; nell'editor degli accordi *Accordo*, *Durata*, *Qualità*, *Segni*, *Battute*), su tre righe: i pulsanti mostrano icone Lucide o i **simboli musicali del font dell'app** (MS Hand: figure, pause, punto, alterazioni, corona, rombo, `%`, doppia stanghetta), centrati in base al contorno del glifo (`note_editor.music_glyph`); nomi e tasti sono nei suggerimenti. Nella finestra nessun testo sopra lo spartito (i tasti sono nei suggerimenti dei pulsanti): lo spazio va allo spartito, mostrato a **pagine di 8 battute** (2 righe da 4; da 2 su una finestra stretta) con *◀ Pagina n di m ▶* sotto lo spartito (anche Pag↑ / Pag↓), così non scorre mai; l'area dello spartito ha sempre l'altezza della pagina più alta (`FragmentLayout.max_used`), così cambiando pagina la palette sotto non si sposta; la pagina segue il cursore, e cambiando pagina il cursore va all'inizio della sua prima battuta (`layout.FragmentLayout(rows=…)` disegna solo quelle righe: le altre su una superficie di scarto, perché legature, volte e accordi portati restino giusti); in alto a destra **Annulla / Ripristina** (anche ⌘Z, ⌘⇧Z / Ctrl+Y) per le modifiche fatte nella finestra.

**Perché.** Scrivere le note come testo è veloce per chi conosce la sintassi, ma correggere un riff (una nota sbagliata, una durata, un'alterazione) è più naturale sul pentagramma. Il **sorgente resta la fonte di verità**: l'editor legge il blocco in un modello, lo modifica e lo **riscrive come testo** (§2.12b), lo stesso che si scriverebbe a mano.

**Tastiera MIDI** (dalla 0.60). Nel titolo della finestra, prima di *Annulla / Ripristina*, un menu con l'icona della tastiera sceglie l'ingresso MIDI (*Nessuna tastiera* o una delle sorgenti collegate; quella scelta e non collegata appare come «(non collegato)»); la scelta si ricorda nelle impostazioni (`Settings.midi_input`) ed è la stessa per tutti i brani. Ogni **note-on** ricevuto inserisce la nota dopo il cursore con la durata corrente, all'altezza esatta (`Editor.midi_note`), scritta secondo la tonalità del blocco (`notes_edit.spell`: una nota della tonalità se lo è, altrimenti la naturale, altrimenti diesis, o bemolle nelle tonalità con i bemolli; l'ottava è quella della nota scritta, quindi Cb4 = 59 e B#3 = 60); con *Accordo* acceso va sulla stessa asta (una nota già presente non si ripete). Velocità e note-off si ignorano; mentre un campo di testo della finestra ha il fuoco le note non entrano. La lettura (`midi_in.py`, nessuna dipendenza, come l'invio di §8.2b): CoreMIDI su macOS e iPad (una porta d'ingresso collegata alla sorgente), WinMM su Windows (`midiInOpen` con una funzione di callback), su Linux i dispositivi ALSA raw letti in un thread; Android no. Le note arrivano in un altro thread e passano al ciclo dell'app (`call_soon_threadsafe`); chiudendo la finestra l'ingresso si chiude. Da fare: accordi riconosciuti dalle note suonate insieme, velocità.

**Mapping della tastiera** (dalla 0.60, `midi_map.py`, finestra `src/midi_mapping.py`; dalla 0.68.1 i gruppi nell'ordine della palette, *Modifica* per primo, e **sugli accordi** dell'editor visuale, dove le note suonate non entrano, valgono ancora ← → *Annulla* e *Ripristina* mappati, `midi_map.ON_CHORDS`: un pad che ha portato dalle note a una riga di accordi riporta indietro). Un mapping ha un nome e assegna a ogni pulsante della palette, tranne le note (le note suonate entrano da sole), un **evento MIDI**: una nota (note-on, per esempio un pad: `note 36 ch10`), un controller **con il suo valore** (`cc 20=127 ch1`: scatta solo quando quel controller manda quel valore, quindi un pulsante che manda 127 alla pressione e 0 al rilascio scatta una volta, e due pulsanti sullo stesso controller con valori diversi sono eventi diversi) o un cambio di programma (`pc 5 ch1`); un evento vale per una sola azione. Le azioni (`midi_map.ACTIONS`, nei gruppi delle palette). **Un solo mapping per le due palette** dell'editor visuale (dalla 0.76): le azioni **in comune** (`midi_map.BOTH`: un semitono su e giù, tutto *Modifica* con annulla e ripristina, il segnaposto `_`) valgono con lo stesso evento sulle note e sugli accordi; quelle **solo delle note** (ottava su e giù, le sette figure, punto e doppio punto, pausa e pausa di battuta, Accordo, Legatura, Gruppo, Sciogli gruppo) solo sulle note; quelle **solo degli accordi** (`midi_map.CHORDS_ONLY`: ♯/♭, Basso, le durate in movimenti Auto ½ 1 1½ 2 3 4, `/` `%` N.C., i cinque segni) solo sugli accordi, anche sull'accordo sopra una nota. Sugli accordi un evento mappato **preme il pulsante** della palette degli accordi (`ChordDialog.midi_action`), che ha anch'esso bordo arancio e suggerimento; ← → *Annulla* *Ripristina* funzionano anche dove la palette non ha il pulsante (`midi_map.ON_CHORDS`). La finestra del mapping divide i pulsanti in tre parti, *Note e accordi*, *Solo note*, *Solo accordi* (`midi_map.sections`). Nella finestra delle note, accanto alla tastiera, un secondo menu sceglie il mapping (*Nessun mapping* o uno dei mapping; visibile solo se ce n'è almeno uno; si ricorda in `Settings.midi_mapping`): un evento del mapping esegue la sua azione e **non** inserisce note, anche se è una nota; gli altri note-on sono note. Con un mapping scelto, i pulsanti che comanda (palette e *Annulla / Ripristina*) hanno un **bordo arancio** e l'evento nel suggerimento («MIDI: CC 20 = 127 · can. 1»); una **legenda** a destra della riga di stato (un riquadro arancio e «comandati dal mapping «Pad»») lo spiega. *Accordo* e *Gruppo* accesi tengono il loro colore. I mapping si creano in **Impostazioni › MIDI › Mapping della tastiera** (`Settings.midi_mappings`, nome → {azione: evento}; validati da `midi_map.clean`): elenco con nome, numero di comandi, *Modifica* ed *Elimina* (con conferma), più *Nuovo mapping* («Mapping N»). La finestra del mapping ha il nome (non vuoto e diverso dagli altri), la tastiera da cui imparare (la stessa scelta nella finestra delle note) e tutti i pulsanti della palette, ciascuno in una casella con l'evento assegnato («Nota C2» / «can. 10») e una X nell'angolo per toglierlo: toccando un pulsante (**MIDI learn**) la casella diventa arancio («Suona…») e il primo evento che arriva gli viene assegnato (se era di un altro pulsante, passa a questo); toccarlo di nuovo annulla. Accanto ai gruppi in comune un **MIDI monitor** (per il debug, a colori invertiti: testo chiaro su grigio scuro, per distinguerlo dai pulsanti) mostra l'ultimo evento ricevuto: che cosa è con canale e velocità o valore («Nota D2 · can. 10 · velocità 100», «CC 20 = 127 · can. 1»), la sua chiave (`note 38 ch10`, `cc 20=127 ch1`) e, se il mapping lo usa già, l'azione («→ Durata 1/8»); il pulsantino *Pulisci* in alto a destra lo azzera. Con molti eventi in poco tempo (un fader) si tiene solo il più recente e la finestra si ridisegna al massimo ogni 60 ms, ridisegnando solo il monitor; durante il learn conta il primo evento dopo il tocco (un pulsante manda 127 e poi 0: si impara il 127). *Annulla* con modifiche chiede conferma, come gli editor visuali.

**Dove.** Nell'app, quando il cursore è dentro un blocco `{start_of_notes}`, accanto a **+ Inserisci** compare il pulsante **Note** (anche ⌘⇧N / Ctrl+Shift+N). Si apre una **finestra** con solo quel blocco disegnato in grande (stessa impaginazione dello spartito, sempre come pentagramma, `layout.FragmentLayout`), la nota scelta evidenziata in blu, il cursore come una barra verticale e le battute che non riempiono il metro colorate in arancio, con una riga di stato ("Battuta 2 di 5 · 3 di 4 /4 · battuta incompleta"). *Applica* riscrive il blocco nel sorgente come **un passo di annulla**; *Annulla* lo lascia com'era, ma se nella finestra è cambiato qualcosa prima chiede conferma al posto dei pulsanti («Le modifiche fatte qui andranno perse»: *Continua a modificare* / *Scarta le modifiche*; vale anche per l'editor degli accordi). Un blocco nuovo si crea con *Inserisci › Note* (§8.2) e poi si apre qui.

**Cursore.** Come in un testo: un punto **fra** le note di una battuta. La nota su cui agiscono le modifiche è quella **subito prima** del cursore (nessuna a inizio battuta). Un clic su una nota la sceglie; un clic in una battuta fuori dalle note mette il cursore prima della nota alla sua destra.

| Tasto | Pulsante | Effetto |
|---|---|---|
| `Z` `X` `C` `V` `B` `N` `M` / `S` `D` `G` `H` `J` | **Tastiera** (dalla 0.74, primo gruppo della palette dalla 0.74.1): un'ottava di pianoforte, i 7 tasti bianchi in fila e i 5 neri, grigi, sopra fra i loro due bianchi; ogni tasto mostra la **sua lettera sulla tastiera del computer** (Z, S, X…) e il suggerimento il nome della nota. Dalla 0.74.3 accanto alla Tastiera stanno *Modifica* e sotto *Durata*, e i tasti sono alti quanto basta perché la Tastiera occupi esattamente l'altezza dei due gruppi (`PIANO_KEY_H`). Dalla 0.74.9 la palette è una **griglia senza buchi**, con le larghezze dei gruppi fissate perché i bordi coincidano (`GRID_W`, `PIANO_W`, `RIGHT_W` in `src/note_editor.py`): a sinistra Tastiera e sotto *Altro*, larghi uguali; a destra *Modifica* \| *Pausa*, sotto *Durata* (con i pulsanti allargati a riempirla) e sotto ancora i campi (Accordo e Sillaba nella finestra *Note*; Sillaba e Annotazione nell'editor visuale della sezione, spostati lì da `VisualDialog.show_palettes` mentre si vede la palette delle note e allargati a riempire il posto). Più stretta della griglia: le due colonne una sopra l'altra; più stretta di *Durata*: i gruppi vanno a capo. La finestra *Note* da sola è larga fino a 1100 punti | nuova nota dopo il cursore (Z = do, S = do♯/re♭, X = re, D = re♯/mi♭, C = mi, V = fa, G = fa♯/sol♭, B = sol, H = sol♯/la♭, N = la, J = la♯/si♭, M = si; `ne.PIANO_KEYS`, `Editor.piano`), all'altezza esatta del tasto, **scritta secondo la tonalità** come dalla tastiera MIDI (`spell`: i tasti neri sono bemolle nelle tonalità con i bemolle, diesis nelle altre), nell'ottava più vicina alla nota precedente (quella del do centrale se non ce n'è una), con la durata corrente; con ⇧, o con *Accordo* acceso, sullo stesso gambo della nota scelta, la più vicina sopra la sua nota più alta. Accanto, ↑ e ↓ spostano la nota scelta di un semitono e 8va ↑ e 8va ↓ (più stretti) di un'ottava; dalla 0.74.6 il gruppo *Altezza* non c'è più, e nel mapping MIDI i gruppi sono *Tastiera* (↑ ↓ 8va), *Modifica*, *Durata*, *Pausa*, *Altro*. Fino alla 0.73 la tastiera del computer scriveva le note con `A`–`G` |
| — | — | dalla 0.74.5 la palette non ha più i pulsanti C D E F G A B né il gruppo *Inserisci*: le note si scrivono con la Tastiera; le pause e il segnaposto sono nel gruppo **Pausa** (accanto, se c'è spazio), *Accordo* nel gruppo *Altro* (`midi_map.GROUPS`: `rest`, `more`) |
| `⇧A`–`⇧G` | — | aggiunge la nota sullo stesso gambo della nota scelta, sopra la più acuta |
| `1` `2` `4` `8` `6` `3` | 1 · 1/2 · 1/4 · 1/8 · 1/16 · 1/32 | durata della nota scelta e delle prossime (6 = 1/16, 3 = 1/32) |
| `.` | · / ·· | il tasto passa da nessun punto a uno a due; i pulsanti `·` e `··` (dalla 0.74.4, `Editor.set_dots`) mettono uno o due punti, di nuovo li tolgono (la semibiscroma non ne prende). Dalla 0.74.4 il gruppo *Durata* ha solo le figure e i punti; legatura, gruppo irregolare e la sua X sono nel gruppo provvisorio *Altro* (`midi_map.GROUPS`: `more`), in fondo alla palette |
| `L` | Legatura | legatura con la nota seguente (sì/no) |
| `T` | Gruppo / Sciogli gruppo | **gruppo irregolare**, come il blocco delle maiuscole: acceso, la nota scelta (se c'è e non è già in un gruppo) e le note che si inseriscono dopo entrano nel gruppo (sullo spartito tinte di viola, con una parentesi e il loro numero; la riga di stato dice "Gruppo acceso: 3 note (terzina)"); spento, diventano N note nel tempo dell'M solito (2 in 3, 3 in 2, 5 e 6 in 4, 7 in 4: duina, terzina, quintina, sestina, settimina…, `notes.default_normal`), scritte `3( … )`. Servono almeno 2 note nuove, una accanto all'altra nella stessa battuta. *Sciogli gruppo* (la X rossa accanto a *Gruppo*, attiva su una nota di un gruppo) le riporta normali |
| `K` | Accordo | **accordo** (note suonate insieme, `<C E G>`), come *Gruppo*: acceso con una nota scelta, quella nota diventa la prima dell'accordo (altrimenti lo inizia la prima nota scritta) e le note scritte dopo si sovrappongono sulla stessa asta, ciascuna sopra la più acuta (sullo spartito una cornice verde acqua; la riga di stato dice "Accordo acceso: 3 note"); mentre si costruisce, alterazioni e ↑/↓ toccano l'ultima nota aggiunta e ⌫ toglie solo quella. Spento, si torna alle note singole. Spostarsi su un'altra nota chiude l'accordo (la lettera dopo ne inizia un altro). Con *Gruppo* acceso un accordo conta come una nota |
| `R` / `⇧R` | Pausa / Pausa di battuta | pausa con la durata corrente / pausa di battuta intera (`R*`) |
| — | — | dalla 0.74.7 **niente ♯ ♭ ♮** (né pulsanti né tasti `+` `-` `0`, né azioni MIDI): la Tastiera scrive ogni nota con la sua alterazione, e una nota naturale contro l'armatura prende il bequadro da sola (in Sol, `V` scrive `Fn`); per cambiare una nota scelta ci sono ↑ ↓ (un semitono) e 8va |
| `⇧↑` `⇧↓` / `⇧⌥↑` `⇧⌥↓` | ↑ ↓ 8va ↑ 8va ↓ | **un semitono**, cromaticamente, scritto secondo la tonalità come dai tasti della Tastiera (dalla 0.74.8, `Editor.semitone`; in Fa si → si♭ → la, in Sol fa → fa♯ → sol; prima un grado con l'alterazione dell'armatura) / un'ottava, con la stessa alterazione (dalla 0.73.1; prima `↑` `↓` e `⇧↑` `⇧↓`) |
| `↑` `↓` | — | nell'editor visuale della sezione, l'**elemento sopra o sotto** nello stesso punto (dalla 0.73.1, `VisualDialog.go_vertical`): sulle note, dal basso, sillaba → nota → accordo sopra la nota (salendo; scendendo il contrario); su una riga di accordi l'accordo e, sopra, la sua sillaba. La sillaba che si stava scrivendo si salva; in cima e in fondo non succede niente |
| `←` `→` `Home` `End` | ← → | sposta il cursore (anche fra le battute) |
| `⌫` / `Canc` | ⌫ | cancella la nota prima / dopo il cursore; a inizio di una battuta vuota o di soli segnaposto cancella la battuta |
| — | _ (Segnaposto) | segnaposto con la durata corrente: tiene il tempo, sullo spartito non si vede |
| `⇧Invio` / `Invio` | ‹ Battuta / Battuta › (dalla 0.75 il gruppo *Modifica* è lo stesso nelle due palette, note e accordi, `edit_tools`: ‹ Battuta, ←, →, ⌫, Battuta ›, **Duplica** (`Editor.duplicate_bar`), **`|:` `:|` `||`** sulla battuta del cursore (`Editor.repeat_start`, `repeat_end`, `double_bar`)) | battuta nuova **prima** / **dopo** quella del cursore (dalla 0.74.2, `Editor.add_bar_before`, `Editor.add_bar`; il gruppo *Modifica* è ‹ Battuta, ←, →, ⌫, Battuta ›, e non ha più − Battuta), **piena di segnaposto**, uno per movimento (le note scritte, anche con *Gruppo* acceso, ne prendono il posto; un gruppo fatto o sciolto restituisce o riprende la differenza dai segnaposto che seguono, `Editor.refit`) (4/4 → `_4 _4 _4 _4`, 2/2 → `_2 _2`, 6/8 → `_4. _4.`), con il cursore al suo inizio |
| `⌘Z` / `Ctrl+Z`, `⌘⇧Z` / `Ctrl+Y` | ↶ ↷ (in alto) | annulla / ripristina le modifiche della finestra |

Campi **Accordo** e **Sillaba**: l'accordo sopra la nota scelta (il testo fra le parentesi, segni e annotazioni compresi, §2.4b) e la sua sillaba di testo `w:`; quello che si scrive **vale subito**, lettera per lettera, senza conferma (dalla 0.73.2, `note_editor.text_field`, `VisualDialog.live`: le lettere scritte in un campo sullo stesso punto sono un solo passo di annulla; fino alla 0.73.1 c'era il pulsante verde ✓); Invio torna allo spartito; la **X** a destra del campo (come nella ricerca della libreria) li cancella. Mentre si scrive in un campo i tasti vanno al campo.

**Segnaposto** (dalla 0.73, `Editor.insert`, `Editor.respace`). Una nota, una pausa o un segnaposto scritto al cursore davanti a dei segnaposto **ne prende il posto**: se ne tolgono quanti ne copre la sua durata e il resto dell'ultimo torna segnaposto, allineato ai movimenti (dopo una croma sul primo movimento: `_8 _4`); l'accordo o la sillaba del primo passa alla nota. Cambiando durata o punto a una nota seguita da segnaposto, questi si adeguano (una nota più corta ne lascia di nuovi, una più lunga ne consuma). Dentro un gruppo irregolare e senza segnaposto dopo il cursore la nota si inserisce come prima.

**Battute fisse.** Una modifica non sposta mai note da una battuta all'altra: una battuta troppo corta o troppo lunga resta com'è, colorata e segnalata (come il warning del parser, §2.12b *Diagnostica*), finché la si corregge. Le battute si aggiungono e si tolgono con i comandi appositi.

**Riscrittura.** Il blocco riscritto dice le stesse cose (note, accordi, ritornelli, volte, testo, corde `~N`, terzine esistenti) ma nella forma canonica di `notes.to_notes_text`: durate scritte solo quando cambiano, ottave relative con `'` `,` e `@N` solo per i salti grandi, accordi con il loro testo originale. Restano le **righe** del sorgente (stesse battute per riga; quelle aggiunte vanno nella riga della battuta del cursore) e il rientro di `{start_of_notes}`. Test: rileggendo i blocchi di tutti gli esempi e riscrivendoli il brano è identico, battuta per battuta.

**Blocchi che restano testo.** Un blocco con cose che il modello non conserva si apre con un messaggio che dice cosa contiene, e si modifica come testo: commenti `#`, righe `{time}` / `{key}` / `{tab_position}` dentro il blocco, segni di navigazione o altre direttive nelle righe (tranne `{volta}`), due accordi di fila sulla stessa nota, elementi non riconosciuti.

**Posizioni nel disegno.** Per i clic e le evidenziazioni il layout registra dove disegna ogni battuta e ogni gambo (`DisplayList.hits`: pagina, tipo `bar`/`note`, indice della battuta nel brano, indice del gambo nella battuta, riquadro); i backend li ignorano (PDF e schermo non cambiano). `screen.screen_hits` li porta in pixel.

**Da fare** (non in questa versione): inserimento da tastiera MIDI, trascinamento delle note col mouse, gruppi irregolari con un rapporto diverso da quello solito (oggi si scrivono come testo: `3:4( … )`).

### 2.12d Comandi MIDI

Un blocco `{start_of_midi}` … `{end_of_midi}` contiene i messaggi MIDI che l'app invia quando si **apre il brano**:
per preparare tastiere, expander e multieffetti sul palco (suono, banco, volume, effetti). Non si stampa sullo
spartito e non conta come sezione; di solito sta nell'intestazione, ma è valido ovunque (più blocchi si sommano,
nell'ordine). Aggiunta alla versione 1 del formato (§2.14): i file senza blocco non cambiano.

```
{start_of_midi}
channel 1          # canale dei comandi che seguono (1-16, predefinito 1)
bank 0 3           # cambio di banco: CC 0 = MSB e, se c'è, CC 32 = LSB (0-127)
program 12         # cambio di programma, numerato 1-128 come sulla maggior parte degli strumenti
cc 7 100           # control change: controller e valore (0-127)
program 5 ch 10    # canale solo per questa riga (bank, program, cc)
wait 200           # pausa in millisecondi (0-5000), per gli strumenti lenti a cambiare suono
sysex F0 43 10 4C 00 00 7E 00 F7    # system exclusive, byte esadecimali da F0 a F7
raw B0 07 64       # qualsiasi messaggio, byte esadecimali (il primo è uno status byte)
port Expander      # i comandi che seguono vanno alla porta chiamata così nelle impostazioni (§8.2b)
program 49
port               # di nuovo il dispositivo predefinito
{end_of_midi}
```

`port Nome` (il nome può avere spazi) vale per i comandi che seguono, come `channel`, e ogni blocco ricomincia
dal canale 1 e dal dispositivo predefinito. Il nome è di norma un **nome dato a una porta** nelle impostazioni
dell'app: ogni dispositivo lo collega alla sua porta reale, così lo stesso brano funziona su computer e tablet
diversi; in alternativa si può scrivere il nome reale di una porta (§8.2b).

Un comando per riga, `#` apre un commento; parole chiave senza distinzione fra maiuscole e minuscole; i byte
esadecimali anche con `0x`. Una riga sbagliata (comando sconosciuto, numero fuori intervallo, SysEx senza F0/F7)
dà un warning con il suo numero di riga e si salta; le altre restano. Un blocco non chiuso a fine file dà un warning
e vale fin lì. Il parser lascia in `Song.midi` la lista dei passi (`midi.Step`: messaggio in byte o pausa, con la
riga del sorgente); l'invio è dell'app (§8.2b). La trasposizione non tocca i messaggi.

### 2.13 Esempio completo

Vedi `examples/024_stile_clean.chs` (3/4, modulazione G → Ab, ritornello, `ref` trasposto, stop) e `examples/016_blues_completo.chs` (4/4 jazz, modalità implicita, mezzi movimenti, cambio di tempo, `x3`, `{br}`, testo troncato).

### 2.14 Versione del formato e compatibilità

```
# commenti e righe vuote possono precedere la direttiva
{format: v1}
{title: …}
```

| Regola | Dettaglio |
|---|---|
| Sintassi | `{format: vN}` (`N` intero ≥ 1; si accetta anche il solo numero, `{format: 1}`, e la `v` maiuscola). Si scrive `vN`. |
| Posizione | **Prima direttiva** del file: prima possono esserci solo commenti e righe vuote. Più avanti vale comunque, con un warning. |
| Assente | Il file è in formato **v1** (tutti i file scritti prima della versione 0.11). |
| Valore non valido | Warning, il file si legge come v1. |
| Versione corrente | **v2** (dalla 0.68). Esempi, modello di "Nuovo brano" e importazioni scrivono `{format: v2}`. |

**Quando cambia il numero.** Solo con una modifica **distruttiva**: una sintassi esistente cambia significato o viene tolta. Le **aggiunte** (una nuova direttiva, un nuovo simbolo prima non valido) restano nella stessa versione: un programma più vecchio le segnala come direttiva sconosciuta e disegna il resto.

**Un parser per versione.** Ogni formato ha il proprio parser (`formats/v1.py`, `formats/v2.py`, …), congelato quando esce il formato successivo; tutti producono lo stesso modello `Song`, quindi impaginazione e backend non dipendono dal formato. Il registro `formats/__init__.py` (`CURRENT`, `PARSERS`) legge `{format}` e passa il testo al parser giusto; `Song.format` riporta la versione dichiarata.

**File più recenti del programma** (es. `{format: v3}` con un programma che arriva a v2): warning in prima posizione ("format v3 is newer than this version…") e lettura **al meglio** con il parser più recente disponibile. L'app chiede conferma prima di salvarli, perché le parti non capite potrebbero perdersi.

**Formato v2** (dalla 0.68, `formats/v2.py`, sottoclasse del parser v1). Cosa cambia rispetto a v1: `[/]` non è più lo stop ma il **simbolo barra**; lo stop si scrive **`[N.C.]`**; c'è il simbolo **`[_]`** (spazio); i **colpi** `[C,,]` non ci sono più (warning). `[%]` e tutto il resto sono uguali. I file v1 si leggono come sempre (`[/]` stop stampato *N.C.*, colpi disegnati); **`UPGRADES[1]`** (`v2.from_v1`) li riscrive: `[/…]` → `[N.C.…]`, un accordo con i colpi → l'accordo e un `[/]` per colpo con le durate che la v1 gli dava (arrotondate al mezzo movimento se non tornano), le parole restano con il loro accordo; commenti, blocchi di note e MIDI restano com'erano. Nell'app il pulsante *Aggiorna il formato* (che compare per i file v1) fa questa conversione.

**Conversione.** `UPGRADES[n]` riscrive un sorgente dal formato n al formato n+1; `upgrade()` li applica in catena fino a `CURRENT` e aggiorna (o aggiunge) `{format}`. I file più recenti del programma non vengono mai toccati. Riga di comando: `--format-info` (formato di ogni file) e `--upgrade` (riscrive i file nel formato corrente). App: pulsante *Aggiorna al formato vN* sotto l'editor, visibile se il file è in un formato precedente o non dichiara il formato. Con la sola v1 la catena è vuota e la conversione aggiunge soltanto `{format: v1}`; il meccanismo è provato nei test con un finto formato v2.

```
{title: Amazing Grace}
{key: G}
{time: 3/4}
{tempo: 80}

{start_of_intro: Intro}
|: [G] | [C] | [G] | [D7] :|
{end_of_intro}

{start_of_verse: Strofa 1}
| [G]A-ma-zing | grace, how | [C]sweet the | [G]sound, that |
...
{end_of_verse}

{key: Ab}
{ref: Strofa 1 | ultima strofa, un semitono sopra}

{start_of_outro: Finale}
|: [Ab]A-men | [Db] :| x3
| [Ab:1] [/] |
{end_of_outro}
```

---

## 3. Modello dati

```
Song
 ├─ meta: {title, subtitle, artist, key, time, tempo, capo, bar_width}
 ├─ sections: [Section]
 └─ warnings: [str]

Section
 ├─ kind, label, key (tonalità in cui è scritta)
 ├─ bars: [Bar]
 ├─ bars_per_line: int | null
 ├─ is_ref, times, note        (per i richiami)

Bar
 ├─ notation: Notation | null  (zona notata da MusicXML: lista di Note)
 ├─ num, den                   (metro; beats = num*4/den)
 ├─ key                        (tonalità corrente)
 ├─ events: [Event]
 ├─ time_change, key_change, prev_key
 ├─ double_after, break_before
 ├─ repeat_start, repeat_end (0 = nessuno, N = volte)
 └─ volta ("1." | "1., 2." | null), volta_end ("hook" | "open" | null)

Note (solo battute notate)
 ├─ step, alter, octave        (step null = pausa)
 ├─ start, dur, type, dots     (in quarti)
 ├─ chord (nota sovrapposta), tie_start, tie_stop
 ├─ tuplet (actual, normal) | null, tuplet_start, tuplet_stop
 ├─ beams {1: begin|continue|end|…, 2: …}
 └─ lyric

Event
 ├─ chord: str | null | "/"    (null = continuazione)
 ├─ start, dur                 (in movimenti, risolti)
 └─ lyric: str
```

I richiami sono **espansi nel modello** (le battute sono copiate e trasposte); `is_ref`/`times`/`note` servono solo alla presentazione.

---

## 4. Rendering "staff" (PDF) — specifica visiva

Obiettivo: un lead sheet leggibile sul leggio, con **accordi in primo piano** e tutto il resto in secondo piano.

### 4.0 Temi grafici

Il layout (§4.1–4.6) è lo stesso per tutti i temi; cambiano font, colori e alcuni dettagli tipografici.

| | **`realbook`** *(default)* | `clean` |
|---|---|---|
| Ispirazione | Fake Book scritto a mano | Lead sheet tipografico pulito |
| Testo, titolo, accordi, etichette | **MS Hand Script** (scrittura a mano) | DejaVu Sans / Bold |
| Simboli musicali (chiave, alterazioni, metro, `%`, ♩) | **MS Hand** (font SMuFL a mano) | FreeSerif (Unicode) + DejaVu Bold; note e segni SMuFL da MS Hand |
| Titolo | A sinistra, 26 pt in grassetto | A sinistra, bold 20 pt |
| Etichette di sezione | **Box pieno arrotondato** blu `#0066CC`, testo **bianco in grassetto** | Box pieno arrotondato blu `#0066CC`, testo bianco in grassetto |
| Accordi | 17 pt **in grassetto** (contorno del glifo ripassato: MS Hand Script non ha un peso bold); **estensioni in apice** (§4.7) | Bold 13,5 pt, tutto sulla linea |
| `%` | Simbolo di ripetizione battuta SMuFL (`repeat1Bar`) | `%` bold |
| Pentagramma | Linee grigie 0,75 pt, simboli grigio scuro, stanghette 1,2 pt | Linee grigio chiaro 0,6 pt |

**Font dello stile** (dalla 0.67, `fonts.THEME_FONTS`, `fonts.FACES`): ogni stile ha i suoi font, il primo è il suo di sempre. Opzione `font`: `{font: …}` nell'intestazione (§2.2), *Font* in *Aspetto › Pagina* (le scelte dello stile mostrato, una prova come le altre, §8.2), *Impostazioni › Font* (per tutti i brani) e `--font`. Un font dell'altro stile, o sconosciuto all'impostazione, vale come quello dello stile; un valore sconosciuto nel brano dà un warning.

| Stile | `font` | Testo, titolo, accordi, etichette | Simboli musicali (SMuFL) |
|---|---|---|---|
| Fake Book | `hand` *(A mano, predefinito)* | MS Hand Script | MS Hand |
| Fake Book | `brush` *(Jazz)* | MS Brush Text, tratto da pennarello | MS Brush |
| Clean | `sans` *(Moderno, predefinito)* | DejaVu Sans | MS Hand (note, segni), FreeSerif |
| Clean | `engraved` *(Classico)* | MS Serif (normale, grassetto, corsivo) | MS Engraved |
| Griglia | `brush` *(Jazz, predefinito)* / `hand` *(A mano)* | titolo e accordi MS Brush Text / MS Hand Script, il resto DejaVu Sans | MS Hand |
| Clean | `legible` *(Leggibile)* | Hyperlegible Sans (normale, grassetto, corsivo), pensato per l'alta leggibilità | MS Hand (note, segni), FreeSerif (♭ ♯ ♮) |

I font musicali seguono lo standard SMuFL, quindi il layout non cambia; un glifo che un font non ha (MS Brush non ha Δ, ° e ø SMuFL, MS Engraved non ha la barra ritmica) viene da MS Hand, glifo per glifo (`Layout.mf`). Due misure dipendono dal font: le cifre del metro (`time_digits`, quelle di MS Hand sono alte il doppio dello standard) e i simboli SMuFL nel testo (`symbol_scale`, il ♩ del tempo). Tutti gli altri caratteri che un font non ha (virgolette tipografiche, …) vengono dai font di ripiego (§7).

**Nomi e licenze.** I font `MS*` sono **versioni modificate**, secondo la SIL Open Font License 1.1, di Petaluma e Petaluma Script (Steinberg), MuseJazz e MuseJazz Text (Abraham Lee, Torsten Hämmerle), Leland ed Edwin (MuseScore): reportlab incorpora nel PDF solo contorni TrueType, quindi gli originali OpenType CFF sono **convertiti** (`tools/make_fonts.py`, curve cubiche → quadratiche, errore massimo 1 unità), e per la OFL un cambio di formato è una modifica, che non può usare i **nomi riservati** degli originali (OFL-FAQ 2.2, 5.3). Hanno quindi nomi nostri (famiglia, nome completo e PostScript, file), il copyright originale con una riga sulla modifica, le licenze originali in `src/assets/fonts/LICENSE-*-OFL.txt` e i crediti in `src/assets/fonts/FONTLOG.txt`. Nei testi per l'utente i font si chiamano per quello che fanno (*A mano*, *Jazz*, *Moderno*, *Classico*); gli autori sono citati solo nei crediti. MS Hand e MS Hand Script sono la conversione di Petaluma usata fino alla 0.66, solo rinominata: stesse misure, nessuno spartito cambia. **Hyperlegible Sans** (Matthew Stephens, SIL OFL senza nomi riservati) è già TrueType: è incluso **così come lo pubblicano gli autori**, con il suo nome (`HyperlegibleSans-*.ttf`, licenza `LICENSE-HyperlegibleSans-OFL.txt`).

**Stile `grid`** (*Griglia*, dalla 0.86, `{theme: grid}`, *Aspetto › Pagina › Stile*, Impostazioni, `--theme grid`): una
chord chart, il brano come righe di **celle di accordi** senza pentagramma (`Theme.staff = False`): niente chiave, armatura e
metro all'inizio delle righe (il metro è nell'intestazione; un cambio di metro si scrive in cifre all'inizio della battuta, un
cambio di tonalità come «Key …»), ogni riga chiusa da una stanghetta anche a sinistra, righe più vicine (10 pt in meno di
`row_height`). È sempre la **vista Accordi** (§4.9b: le battute notate diventano battute dei loro accordi); la vista Testo resta
com'è. Titolo **in maiuscolo** e centrato (21 pt), intestazione compatta (dalla 0.91, `compact_header`: più vicina al bordo alto, tonalità, tempo, metronomo e capotasto su **una riga** separati da « - »), prima riga di una sezione più vicina all'etichetta (dalla 0.91.1, `label_gap_cut`, `label_gap`: 10 pt in meno, solo se sopra i suoi accordi non c'è altro, annotazioni, volte, segni o una riga `{text}`), etichette di sezione in un **riquadro col bordo** (`outlined_labels`) colorato come i box degli altri stili (dalla 0.89: un colore, il blu `#0066CC` o quello scelto, per tipo, `{section_colors}`; `label_color`), con un fondo appena tinto e il nome nello stesso colore, scurito se è chiaro (`outlined_text_color`), testo nero,
testo e intestazioni in DejaVu Sans, accordi da 28,5 pt con le estensioni in apice e righe più vicine (dalla 0.90 al 100 % la griglia è quella che prima si otteneva con accordi al 150 % e righe all'80 %: `Theme.chord_scale`, `row_scale`; le percentuali di *Aspetto* partono da lì). Font: `brush` (*Jazz*, MS Brush Text,
predefinito) o `hand` (*A mano*, MS Hand Script) per titolo e accordi. Simboli (ripetizioni, `%`, segni) come nel Fake Book.
È lo stile delle bozze da chordsheet.com (§2.2c).

In entrambi i temi accordi e testo sono quasi neri, mentre pentagramma, chiave, armatura e metro restano **in grigio** per far risaltare gli accordi.

### 4.1 Pagina

- Formato A4 (opzione Letter), margini 42 pt, impaginazione automatica su più pagine.
- **Intestazione — solo nella prima pagina.** Le pagine successive contengono solo lo spartito e il piè di pagina.
  - sinistra: **titolo allineato a sinistra** (grassetto, dimensione secondo il tema); sotto, in grigio, `sottotitolo - artista`;
  - destra, riga 1: `Key G` (le alterazioni come ♯/♭), **solo se il brano ha un `{key}` prima della musica** (dalla 0.67, `Song.key_written`): senza, il motore legge in Do (armatura vuota, trasposizione da Do), ma nell'intestazione non scrive una tonalità che il brano non dice; la tonalità rilevata dagli accordi si vede nell'editor (§8.2e), non sullo spartito;
  - destra, riga 2 (la 1 se manca la tonalità): `3/4 · ♩ = 80` (+ `Capo N` se presente);
  - linea sottile grigia sotto l'intestazione.
- **Piè di pagina**: `Titolo — p. N`, centrato, grigio.
- Una sezione non inizia in fondo alla pagina se non c'è spazio per l'intestazione **e** almeno una riga.

### 4.2 Riga (dall'alto in basso)

1. **Testo** — piccolo (8,6 pt, grigio scuro), appena sopra il pentagramma, allineato all'inizio dell'evento.
2. **Pentagramma** — 5 linee **grigio chiaro**, con:
   - **chiave di violino** a inizio riga (grigio);
   - **armatura** della tonalità corrente su **ogni** riga (grigio);
   - **metro** solo sulla prima riga del brano e dove cambia (grigio, bold);
   - stanghette in grigio medio.
3. **Accordi** — **neri, centrati verticalmente sul pentagramma** (dimensione secondo il tema, §4.0), su un fondino bianco che interrompe le linee del rigo; allineati a sinistra all'inizio del loro movimento.

**Spazio fra le righe** (`row_spacing`): l'altezza di una riga è quella del contenuto più lo spazio libero sotto il pentagramma (≈ 19,6 pt al normale); `row_spacing` moltiplica quello spazio libero: `compact` 0,75, `normal` 1, `wide` 1,3, `extra` 1,6, o una percentuale fra 50% e 300%. Lo spazio che serve a note, testo sotto le battute notate, volte e segni si aggiunge sempre per intero, quindi anche al minimo nulla si sovrappone. Globale: impostazione dell'app / `--row-spacing`; per brano: `{row_spacing}` nell'intestazione, che vince. Non cambia lo spazio prima dei titoli di sezione.

**Pagina** (dalla 0.68.1, `layout_sheets`): in *Aspetto › Pagina*, per **entrambe le viste**, due scelte indipendenti: **Colonne** (*Una / Due*, `{columns: 1|2}`, `--columns`) e **Pagina** (*Verticale / Orizzontale*, `{orientation: portrait|landscape}`, `--orientation`). Come le altre opzioni di *Aspetto* sono una prova sul brano aperto e sul suo PDF, che *Salva nel brano* scrive (§8.2); non sono fra le Impostazioni: senza direttive, una colonna in verticale.
- **Orizzontale**: il foglio ruotato (A4 842 × 595); lo spartito si impagina su quella larghezza (battute più larghe, meno righe per pagina), il testo anche.
- **Due colonne, vista Testo**: colonne vere, le parole scorrono dalla sinistra alla destra (§4.9), sul foglio verticale o orizzontale.
- **Due colonne, spartito**: **due pagine affiancate** sul foglio, quante ne servono (con un numero dispari l'ultima metà resta vuota), ridotte di circa 1/√2: in orizzontale ogni metà è una pagina intera della carta ridotta a mezzo foglio (0,71 in A4, come la vecchia *2 affiancate*); in verticale due pagine strette, impaginate larghe √2 × mezzo foglio e alte √2 × il foglio, poi ridotte di 1/√2. `DisplayList.on_sheet` riduce e sposta il disegno, anche i `hits` dell'editor.

**Pagine** (`page_fit`, dalla 0.63 alla 0.68.0, *Normale / Una pagina / 2 affiancate*): non più nel pannello. Il motore la legge ancora (`{page_fit: …}`, `--page-fit`), così i brani che la scrivono si vedono come prima: `two` vale *Due colonne* + *Orizzontale*; `one` riduce tutto in proporzione perché il brano stia in una pagina (`layout_one_page`, ricerca per bisezione fino a `FIT_MIN`; se non basta, pagine normali con un avviso).

**Dimensioni** (dalla 0.59): quattro percentuali delle misure del tema, fra 60% e 180% (il motore accetta 50–200%), `100` di default: `staff_size` pentagramma e note (lo spazio fra le linee del rigo, e con lui teste, gambi, chiavi e simboli; anche la **tablatura** per chitarra, §4.8b: spazio fra le sue linee, numeri dei tasti, ritmo e distanza dal pentagramma), `chord_size` sigle degli accordi (anche le misure minime prima che una battuta affollata prenda più posti della griglia), `lyric_size` testo sotto le battute, `note_size` annotazioni `[A "1°"]` e righe `{text}`. L'altezza di una riga cresce (o cala) con quello che contiene: pentagramma, sigle sopra e testo sotto, così con le misure più grandi le righe non si toccano. Tre livelli, dal più debole: le **impostazioni** dell'app (per tutti i brani, Impostazioni › Visualizzazione), le **direttive del brano** nell'intestazione (`{staff_size: 120%}` …, §2.2, come `{row_spacing}`), e il pannello **Aspetto** (§8.2): − e + (10% alla volta, anche lo spazio fra le righe) fanno una **prova** solo per la vista corrente, come le altre opzioni del pannello; *Salva nel brano* la scrive nell'intestazione (100% e spazio normale tolgono la direttiva), *Annulla prova* la annulla. Il motore ha ancora `view_force` (le opzioni sopra il brano) per chi lo chiama direttamente. Riga di comando: `--staff-size`, `--chord-size`, `--lyric-size`, `--note-size` (percentuali).

Colori di riferimento (tema `clean`): accordi/testo quasi nero `#0F0F0F`, simboli del rigo `#8C8C8C`, linee del rigo `#B8B8B8`, box delle etichette di sezione `#0066CC`. Tema `realbook`: simboli del rigo `#6B6B6B`, linee `#9E9E9E`. Box delle etichette in entrambi i temi: `#0066CC`.

### 4.3 Battute e larghezze

Parametro **`bar_width`**:

| Valore | Comportamento |
|---|---|
| `uniform` *(default)* | **Tutte le battute hanno la stessa larghezza**, calcolata sulla riga con il maggior numero di battute del brano (o sul `bars_per_line` più alto). Le righe con meno battute lasciano spazio vuoto a destra. Anche lo spazio di testata (chiave + armatura + metro) è uniforme → **le stanghette sono allineate in colonna** su tutto il brano. |
| `fit` | Ogni riga **piena** occupa tutta la larghezza: quella con `bars_per_line` battute e quella che va a capo perché la battuta seguente non ci sta. Dentro la riga la larghezza è proporzionale ai movimenti (una battuta in 4/4 è più larga di una in 3/4), ma nessuna battuta scende sotto lo spazio che le serve: le battute affollate tengono il loro, le altre si dividono il resto. Si va a capo solo quando lo spazio **necessario** delle battute non entra nella riga. L'ultima riga di una sezione e quelle interrotte da `{br}` o da una volta tengono la larghezza di una riga piena e lasciano spazio a destra. |

**Tre livelli**, vince il più specifico:

1. **globale**: l'opzione dell'app (*Impostazioni*, o *Griglia*/*Riempi* nella barra sopra lo spartito) o `--bar-width` della riga di comando;
2. **brano**: `{bar_width: …}` nell'intestazione;
3. **sezione**: `{bar_width: …}` dentro una sezione (anche dopo il suo testo `{text}`), solo per quella sezione; un `{ref}` la mantiene. Valore diverso da `uniform`/`fit` → warning.

Le sezioni `uniform` condividono **la stessa griglia** (larghezza di battuta e spazio di testata calcolati solo su di loro), quindi restano allineate in colonna fra loro anche con sezioni `fit` in mezzo.

Regole comuni:

- **Una sola dimensione di carattere per battuta**: tutti gli accordi di una battuta usano la stessa dimensione, la più grande (max 13,5 pt) a cui ognuno entra nel proprio spazio (dal suo movimento al prossimo accordo o alla stanghetta), con un minimo di 9 pt. Mai accordi di dimensioni diverse affiancati.
- **Battuta affollata** (es. 4 accordi, uno per movimento): se gli accordi non entrano a **11 pt** (`chord_fit_size`):
  - `uniform`: la battuta occupa **2 (o più) slot** della griglia, cioè il doppio della larghezza standard. La griglia resta allineata in colonna e la riga va a capo prima se gli slot superano `bars_per_line`.
  - `fit`: la battuta prende lo spazio che le serve togliendolo alle altre della riga; la riga va a capo prima solo se la somma degli spazi necessari supera la pagina (prima della 0.39.1 bastava una battuta affollata per mandare a capo l'ultima, soprattutto nel tema `clean`).
- **Accordi vicini** (dalla 0.104, `Layout.packs`, `pack_chords`): un accordo lungo seguito da uno corto (`[F#m7] [_] [_] [G#m7]`,
  `[Gm7:3] [(C7):1]`) sul proprio movimento non entrerebbe, ma accanto al precedente sì. Allora gli accordi lasciano il loro
  movimento quanto basta (in ordine, mai sopra il precedente, almeno 10 pt fra l'uno e l'altro) e la battuta resta in uno
  slot invece di prenderne due, così la riga tiene le sue battute. Solo se avvicinati occupano al massimo i **tre quarti**
  dello spazio che chiederebbero sui movimenti (`PACK_SAVING`): accordi già distribuiti, uno per movimento, restano sui
  movimenti e, se serve, prendono due slot. Mai in una battuta con altro sui movimenti (simboli `[/]` `[%]`, colpi, testo,
  note): solo `[_]` fra gli accordi.
- Gli accordi **non si sovrappongono mai**: quando lo spazio manca la battuta cresce, non si comprime.
- **Testo troppo lungo** per il proprio spazio (fino al prossimo evento o alla stanghetta): viene **troncato con "…"**.

### 4.4 Simboli dentro la battuta

| Situazione | Rendering |
|---|---|
| Inizio di un accordo | Sigla dell'accordo al suo movimento. |
| Accordo che prosegue nei movimenti successivi | Rigo vuoto (nessuna barra di movimento). |
| Battuta senza accordi (continuazione) | **`%`** grande, centrato nella battuta. |
| Stop `[/]` | **`N.C.`** al movimento in cui inizia lo stop (dalla 0.68). |
| Simboli `[/]` `[%]` `[_]` (v2) | `/` (`Layout.slash`) o `%` piccolo dove comincia il simbolo, come un accordo; `[_]` niente (ma la sua zona da toccare, larga quanto i suoi movimenti scritti). |
| Cambio di tonalità a metà riga | Doppia stanghetta + bequadri di cortesia + nuova armatura all'inizio della battuta. |
| Cambio di tempo a metà riga | Nuovo metro all'inizio della battuta. |

### 4.5 Stanghette

| Caso | Disegno |
|---|---|
| Normale | Linea sottile. |
| `\|\|` o prima di un cambio di tonalità | Doppia linea sottile. |
| Fine brano | Sottile + spessa. |
| `\|:` | Spessa + sottile + due puntini (negli spazi 2 e 3), a inizio battuta. |
| `:\|` | Due puntini + sottile + spessa, a fine battuta; con N ≥ 3 → **`xN`** bold sopra. |
| Casse di volta | Parentesi sopra il rigo (§2.7), valgono sia per il `.chs` sia per il MusicXML. |

### 4.6 Intestazioni di sezione

Etichetta a sinistra in un **box a colore pieno con angoli arrotondati** (raggio 4 pt, margine interno 7 pt) e **testo bianco in grassetto**, per farla risaltare a colpo d'occhio sul leggio. Colore del box: parametro `label_colors` (vedi sotto). Per i richiami: `[R] Etichetta  xN` nel box + la nota in grigio accanto. Anche l'indicazione `xN` dei ritornelli è in grassetto. Un'etichetta più larga della pagina **va a capo** dentro lo stesso box (dalla 0.62.1; la nota va sotto). Una sezione senza battute occupa solo il suo box. **Riquadri affiancati** (dalla 0.63): le sezioni senza battute né righe di testo e i richiami `$short` consecutivi stanno **sulla stessa riga**, uno dopo l'altro con la loro nota accanto, e vanno a capo al margine; un `{br}` **fra due** di loro comincia una nuova riga (`Section.break_before`). Una sezione con battute o `{text}`, o con un'etichetta su più righe, ha sempre la sua.

**Sezione spezzata fra due pagine** (dalla 0.67, `Layout.going_on` / `carry_on`): in cima alla pagina nuova il box della sezione si ripete come **`← Etichetta`** (`<- Etichetta` se il font dell'etichetta non ha la freccia, come MS Hand), senza `[R]`, `xN` né nota, per dire quale sezione continua. Lo stesso nella vista Testo (§4.9), anche quando la sezione passa alla seconda colonna; una strofa senza nome (senza box) non lo ha.

**Colore dei box (`label_colors`)**

| Valore | Effetto |
|---|---|
| `theme` *(default)* | **Blu `#0066CC`** per tutti i box (default di entrambi i temi; contrasto con il bianco 5,6:1). |
| `#RRGGBB` | Un colore fisso per tutti i box (es. `#3B7DD8` blu, `#C8463F` rosso, `#23887C` verde acqua). |
| `by_type` | **Un colore per tipo di sezione**, per riconoscere la forma del brano a colpo d'occhio (tabella seguente). |

| Gruppo | Tipi di sezione (anche in italiano) | Colore |
|---|---|---|
| Strofa | `verse`, `strofa` | Blu `#3B7DD8` |
| Ritornello | `chorus`, `ritornello`, `refrain` | Rosso `#C8463F` |
| Bridge | `bridge`, `inciso`, `prechorus` | Verde acqua `#23887C` |
| Strumentale | `instrumental`, `solo`, `assolo`, `interlude`, `interludio` | Ambra `#B8741A` |
| Cornice | `intro`, `outro`, `coda`, `ending`, `finale` e tipi non riconosciuti | Ardesia `#6B7385` (dalla 0.97 le tinte della palette dell'app, più chiare ed eleganti delle precedenti e sempre con il testo bianco leggibile, almeno 3,5:1) |

**Colori personalizzati**: `{section_colors: intro=#7A5BC7, verse=#2F8F5B, chorus=#C8463F, bridge=#B8741A}` nel file. Le chiavi possono essere l'etichetta di una sezione (`Ritornello`), il suo tipo (`chorus`, `solo`…) o il gruppo della tabella (`verse`, `chorus`, `bridge`, `instrumental`, `frame`); vale la prima che corrisponde, nell'ordine etichetta → (per un richiamo con un altro nome) etichetta della sezione richiamata → tipo → gruppo. Le sezioni non elencate usano `label_colors`.

**Colore del testo nei box**: bianco, salvo sui colori chiari (es. `#ff9900`, `#33cc66`) dove il bianco avrebbe un contrasto inferiore a 3:1: lì il testo diventa quasi nero, per restare leggibile.

I colori della tabella `by_type` garantiscono un contrasto ≥ 4,5:1 con il testo bianco. I richiami (`ref`) usano il colore della sezione richiamata. Impostabile da CLI (`--label-colors`) o nel file (`{label_colors: by_type}`).

### 4.7 Grafica delle sigle (tema `realbook`)

Come nei Fake Book scritti a mano, la sigla ha una gerarchia visiva:

| Parte | Rendering | Esempio |
|---|---|---|
| Lettera della radice | Dimensione piena, sulla linea | **C** |
| Alterazione della radice | 72 %, rialzata | B♭ |
| `m` del minore (o `-` in modalità jazz) | Sulla linea (80 % / 100 %) | Am, A- |
| Resto della qualità (7, maj7, 7♭9, sus4, 13…) | **Apice**: 62 %, rialzato | C + maj7 in apice, D + 7♭9 in apice |
| Basso `/X` | 85 %, sulla linea | Em7/D (7 in apice) |

Le alterazioni dentro la qualità (`b9`, `#11`) diventano ♭ e ♯.

**Sigle standard (default, `chord_symbols = text`)**: la sigla è resa come scritta, con la sola sostituzione tipografica di `b`/`#` con ♭/♯ (es. `C7b5` → C + 7♭5 in apice, `Bbmaj7` → B♭ + maj7 in apice).

**Simboli jazz** (solo su richiesta, opzione `chord_symbols = jazz`):

| Scritto | Reso |
|---|---|
| `maj7`, `ma7`, `M7` | Δ7 |
| `m7`, `min7`, `m` | -7, - |
| `m7b5` | ø7 |
| `dim`, `dim7` | °, °7 |

La sostituzione riguarda solo la grafica: il file sorgente non cambia.

**Nomi delle note in italiano** (dalla 0.48, opzione `note_names = italian`; default `letters`): radice e basso
degli accordi e le tonalità (in intestazione, ai cambi di tonalità, nei richiami corti) si leggono con i nomi
italiani Do Re Mi Fa Sol La Si, con le alterazioni ♯/♭: `F#m7/C#` → Fa♯m⁷/Do♯, `{key: Bb}` → "Key Si♭", `Em` →
"Key Mim". La qualità resta com'è (anche con i simboli jazz: Si♭Δ7); le sigle non riconosciute (`N.C.`) e le note
del pentagramma e della tablatura non cambiano. Il sorgente si scrive sempre con le lettere.

---

### 4.8 Battute notate (zone MusicXML)

Nelle battute notate il pentagramma ospita le note, quindi la disposizione verticale cambia:

| Elemento | Posizione / resa |
|---|---|
| Sigle | **Sopra il pentagramma**, alla posizione orizzontale del loro movimento, nello stesso stile delle altre (grassetto, apici). **Tutte le sigle di una riga stanno sulla stessa linea**: la linea è sopra la nota (o gambo, travatura, cifra di terzina) più alta dell'intera riga, mai più bassa di 10 pt sopra il rigo. |
| Note | Nere, glifi del font musicale dello stile (MS Hand, scritti a mano, per impostazione): teste piene/vuote, gambi (in su sotto la terza linea, in giù sopra), code di croma/semicroma, **travature** dritte con pendenza limitata e gambo minimo di 2,75 spazi, seconda travatura per le semicrome. |
| Alterazioni | Ricalcolate per battuta rispetto all'armatura: si mostra ♯ ♭ ♮ solo quando servono; valgono fino a fine battuta. |
| Terzine e gruppi irregolari | Cifra (glifo SMuFL a mano) centrata sul gruppo, dal lato dei gambi: sopra/sotto la travatura se il gruppo è tutto sotto una sola travatura, altrimenti con **parentesi quadra** interrotta dalla cifra (es. terzina di semiminime). La spaziatura usa le durate reali. |
| Altri segni | Punti di valore, tagli addizionali (in grigio come il rigo), pause, pausa di misura centrata, **legature di valore** (anche tra battute; se attraversano l'a capo, l'arco arriva a fine riga e riparte dalla nota successiva). |
| Testo | **Sotto il pentagramma**, centrato sulla nota (convenzione dei lead sheet con melodia); come le sigle, **una sola linea per riga**, sotto la nota più grave dell'intera riga. |
| Spaziatura | Una colonna per ogni attacco di nota o di sigla, larghezza crescente con la durata (∝ durata^0,6) più spazio per alterazioni e punti. |
| Larghezza battuta | Calcolata dal contenuto: in modalità `uniform` una battuta fitta occupa **più slot** della griglia (come le battute con molti accordi, §4.3). |
| Altezza riga | Le righe con battute notate si allungano solo quanto serve: spazio sopra per le sigle e le note acute, sotto per il testo e le note gravi. |

Le battute notate e quelle a sole sigle possono stare sulla stessa riga.

### 4.8b Tablatura per chitarra

Per chi suona la chitarra e non legge il pentagramma, le battute notate (MusicXML o note scritte nel `.chs`) si possono mostrare in tre modi, opzione **`notation`**:

| Valore | Resa | Ritmo |
|---|---|---|
| `staff` *(default)* | il pentagramma, come sempre | sul pentagramma |
| `both` | il pentagramma e, sotto (dopo il testo cantato), la **tablatura**: sei linee (1ª corda in alto), "TAB" a inizio riga, il numero del tasto sulla corda, **nella stessa colonna della nota** | sul pentagramma; nella tablatura solo i numeri |
| `tab` | la tablatura **al posto del pentagramma** nelle battute notate (le battute di sole sigle della stessa riga restano sul pentagramma); "TAB" e metro al posto di chiave e armatura | **sotto i numeri**: gambi (più corti per le minime, nessuno per le semibrevi), travature piatte (doppie per le semicrome), codette, punti, pause sulle linee, cifra dei gruppi irregolari; il testo cantato sotto il ritmo |

Tre livelli come per `bar_width`: opzione globale (*Impostazioni › Battute notate*, selettore **Pentagramma / Entrambi / Tablatura** sopra lo spartito, `--notation`), `{notation}` nell'intestazione del brano, `{notation}` dentro una sezione (anche con `{ref}`). Il ritmo non si scrive mai a parte: viene dalle note.

**Diteggiatura** (`tab.py`): ogni nota si può suonare in più punti; corda e tasto si scelgono per tutto il passaggio insieme (righe di battute notate consecutive di una sezione), come **cammino di costo minimo** (programmazione dinamica): costano i tasti tastati (una corda a vuoto non impegna un dito), i tasti alti (oltre il 7°), gli spostamenti della mano fra una nota e l'altra (molto oltre 4 tasti), i cambi di corda; le note sullo stesso gambo vanno su corde diverse entro un'apertura di 4 tasti. Una nota legata alla precedente ne ripete corda e tasto, scritta fra parentesi `(3)`. Esempi tarati nei test: la scala di Do dal do centrale in prima posizione, gli accordi aperti di Do e Sol.

- **Ottava**: la nota scritta è letta come notazione per chitarra (la chitarra suona un'ottava sotto): corde a vuoto Mi3 La3 Re4 Sol4 Si4 Mi5 scritti, accordatura standard, fino al 20° tasto. Una nota fuori portata si sposta di ottave, con un warning ("out of the guitar's range"); note sullo stesso gambo impossibili insieme (due sulla stessa corda) → warning.
- **Capotasto**: con `{capo: N}` i tasti si contano dal capotasto (0 = capotasto).
- **Trasposizione**: la tablatura si calcola dopo la trasposizione.
- **Correzioni manuali** (dalla 0.42), dove la scelta automatica non è quella voluta:
  - `{tab_position: N}`: la mano attorno al tasto N (da N−1 a N+4) per le note che seguono, fino a fine sezione o al prossimo `{tab_position}` (`auto` per tornare alla scelta automatica); vale per le note scritte nel `.chs` e per le zone MusicXML che seguono. Fuori dalla finestra si paga molto, una corda a vuoto da una posizione alta un po';
  - `~N` su una nota: quella corda (1 = la più acuta); se la nota non sta su quella corda, warning e scelta automatica.
- **Accordature** (`{tuning}`): con nome (`standard`, `drop D`, `double drop D`, `DADGAD`, `open G`, `open D`, `open E`, `half step down`, `bass` e `bass 5` scritti un'ottava sopra come la chitarra, `ukulele` G C E A rientrante) o con le corde a vuoto dalla più grave (`D A D G B E`, `DADGBE`, con `#`/`b`: ogni corda più acuta della precedente, la prima vicino al Mi grave). La tablatura ha tante linee quante corde; con un'accordatura diversa dalla standard, a inizio riga i **nomi delle corde a vuoto** (in bemolli se l'accordatura ha Mi♭, La♭ o Si♭) al posto di "TAB".
- **MusicXML**: corda e tasto delle parti per chitarra (`notations/technical/string` e `fret`, come li esporta MuseScore) si usano così come sono; un tasto che non corrisponde alla nota viene ignorato (resta la corda). La conversione in note `.chs` li riporta come `~N`.

---

### 4.9b Vista Accordi

Dalla 0.72 il brano si può vedere anche come **griglia di accordi** (`layout.ChordsLayout`, sottoclasse di `Layout`, sulla
copia del brano fatta da `chord_grid`): le battute notate (note scritte o MusicXML) diventano battute di accordi con le
loro sigle (una battuta di note senza sigle continua l'accordo di prima, `%`), e nessuna battuta ha testo. Restano sezioni,
richiami, ritornelli, volte, segni, cambi di tonalità e di tempo, annotazioni e righe `{text}`; valgono tema, font,
Griglia/Riempi, colonne, pagina, dimensioni, simboli e trasposizione come nello spartito. Il sorgente non cambia.

- **`{view: chords}`** nell'intestazione (formato v2; il v1 conosce solo `lead` e `lyrics`): il brano **si apre** così.
- Opzione `view` = `chords`: *Aspetto › Pagina › Vista* ha **Spartito**, **Accordi** e **Testo** (con *Salva nel brano*
  scrive `{view: chords}`), `--view chords` a riga di comando. In *Aspetto* la *Notazione* non si vede in questa vista.
- Come nella vista Testo, gli **editor visuali** di note e accordi non ci sono: lo spartito non mostra le battute come
  sono scritte.

### 4.9 Vista Testo

Dalla 0.64 ogni brano si può leggere anche come **testo con gli accordi sopra**, senza pentagramma né griglia (`lyrics_view.py`, `LyricsLayout`, sottoclasse di `Layout`: stessi backend). Opzione `view`: `auto` (predefinita: quella del brano), `lead`, `lyrics`; `--view` a riga di comando; *Spartito / Testo* in *Aspetto*, una prova come le altre opzioni del pannello, che *Salva nel brano* scrive come `{view: lyrics}` (Spartito toglie la direttiva, §8.2).

- **`{view: lyrics}`** nell'intestazione: il brano **si apre** nella vista Testo, e vale per parole e accordi **senza battute vere**: le righe di sole parole sono ammesse (nello spartito diventano righe di testo), i paragrafi fuori da una sezione non danno warning e non hanno box, `{start_of_tab}` e `{start_of_grid}` tengono le righe come sono scritte. Togliendola il brano torna uno spartito come gli altri. `{view: lead}` è il valore implicito.
- **Da dove viene**: il parser conserva ogni riga come è scritta (`Section.lines`, `TextLine`, `Seg`), quindi l'accordo resta **sulla sua sillaba**, trasposto. Una riga del sorgente è una riga dello spartito; se è più larga della pagina va a capo fra due parole, rientrata. Un accordo più largo della sillaba allarga la parola con un trattino.
- **Cosa si vede**: box delle sezioni (non per una strofa senza nome), accordi in blu scuro, annotazioni evidenziate accanto all'accordo, `[/]` come "N.C.", segni e cambi (Segno, D.S. al Coda, `1.`, `3/4`) in grigio; le stanghette solo nelle righe di soli accordi, i ritornelli sempre. I `{ref}` ripetono le righe nella tonalità in vigore, quelli `$short` solo il box. Delle battute notate si vedono sigle e sillabe.
- **Stile di base** (dalla 0.119.0, `modernsheet.lyrics_look`): in vista Testo il brano è in stile **Clean** con il font
  **Legible**, qualunque sia lo stile predefinito delle impostazioni; un `{theme}` o un `{font}` del brano vince (con
  `{theme: realbook}` il font resta quello del Fake Book). Vale anche per la vista chiesta dall'opzione `view` o da
  *Aspetto*; il pannello mostra Clean e Legible, e scegliere lì un altro font scrive il suo `{font}` (Legible, che è già
  quello di base, nessuna direttiva). Lo spartito (`lead`) segue le impostazioni come prima.
- Valgono tema, dimensioni (accordi, testo, annotazioni, spazio fra le righe), simboli jazz, Do Re Mi, colori e *Pagine* (§4.2). Griglia/Riempi, notazione e dimensione del pentagramma non hanno effetto: in *Aspetto* questi controlli non si vedono finché la vista è Testo. Dei segni ritmici (§2.4b) si vedono anticipi, accordi opzionali e rombo (grande come l'accordo); barre, legature e corona no.
- **Due colonne** (dalla 0.66): `{columns: 2}` nell'intestazione, *Colonne: Una / Due* in *Aspetto › Pagina* (una prova, che *Salva nel brano* scrive, §8.2; dalla 0.68.1 vale anche per lo spartito, §4.2) o `--columns 1|2` a riga di comando. L'intestazione resta larga quanto la pagina; sotto, il brano scorre nella colonna sinistra, poi nella destra, poi nella pagina dopo; una riga sottile grigia divide le colonne nelle pagine in cui la destra è usata. Una colonna è una pagina stretta spostata a destra (`Surface.dx`), quindi righe che vanno a capo, box affiancati e tablature misurano la colonna. Una **sezione che sta in una colonna non si spezza**: se non c'è posto nella sinistra, va tutta nella destra. Si combinano con *Pagina: Orizzontale* (le colonne sul foglio ruotato). In ChordPro `{columns: 2}` resta (§9d), altri valori diventano commento. Esempio `015_testo_in_due_colonne.chs`.
- **Senza accordi** (dalla 0.66, per chi canta): `{chords: hide}`, *Accordi e note › Accordi: Mostra / Nascondi* in *Aspetto* (solo in vista Testo, una prova come le altre, §8.2) o `--chords show|hide`. Restano le parole e, sopra la loro sillaba, le **annotazioni** (`[D "piano"]` → "piano", evidenziata, senza l'accordo; anche le righe di sole annotazioni): via le righe di soli accordi (anche con un `(x2)` da solo), segni, stanghette e tablature; una parola che un accordo aveva spezzato torna intera; una sezione rimasta senza parole tiene il suo box, come riferimento. Valgono colonne, pagine, dimensioni e trasposizione (che qui non cambia nulla).
- **Libreria**: i brani con `{view: lyrics}` hanno la fascia del titolo **verde** e l'etichetta "Testo" (nell'elenco, l'icona verde); senza la direttiva tornano blu.

## 5. Trasposizione

- Si traspone di **N semitoni** l'intero brano: tonalità di intestazione, ogni cambio di tonalità, ogni accordo (radice e basso). Le modulazioni mantengono il loro intervallo.
- **Ortografia secondo la direzione** (dalla 0.87, `theory.direction_names`, `transposed_names`): trasponendo **in su** i
  nomi con i **diesis** (`C` +1 → `C#`), **in giù** con i **bemolli** (`D` −1 → `Db`); le note senza alterazione restano col
  loro nome (`C` −1 → `B`, mai `Cb`). Così si sceglie la grafia: `C` +1 è `C#`, `C` −11 è `Db`. Vale per accordi, bassi,
  tonalità, armature, note delle battute notate e accordi del testo delle bozze (§2.2c).
- **Tonalità**: nominata nella stessa direzione se esiste scritta così (al più 7 alterazioni, `theory.real_key`: `C#`, `G#m`,
  `Abm` sì; `G#` maggiore, `Dbm` no); altrimenti quella con meno alterazioni (a parità i bemolli), e gli accordi seguono la
  sua grafia per restare coerenti (`G` +1 → `Ab`, accordi `Ab Db Eb`; `Dm` −1 → `C#m`). Prima della 0.87 la grafia veniva
  solo dalla tonalità di arrivo (`C` +1 → `Db`).
- La qualità dell'accordo non viene modificata (`m7b5`, `7#9`…).
- Se la trasposizione è 0, gli accordi restano **esattamente** come scritti.

---

## 6. Configurazione

Ordine di precedenza (vince l'ultimo): **default → configurazione (CLI / impostazioni app) → direttive nel file → `{br}` puntuale**.

| Parametro | Default | CLI | Direttiva file |
|---|---|---|---|
| Battute per riga | `4` | `--bars-per-line N` | `{bars_per_line: N}` |
| Larghezza battute | `uniform` | `--bar-width uniform\|fit` | `{bar_width: fit}` (anche per sezione) |
| Spazio fra le righe | `normal` | `--row-spacing compact\|normal\|wide\|extra\|N%` | `{row_spacing: wide}` |
| Pagine | `none` | `--page-fit none\|one\|two` | — |
| Vista | `auto` | `--view auto\|lead\|lyrics` | `{view: lyrics}` |
| Dimensioni (pentagramma, accordi, testo, annotazioni) | `100` | `--staff-size` `--chord-size` `--lyric-size` `--note-size` (%) | — |
| Battute notate | `staff` | `--notation staff\|both\|tab` | `{notation: both}` (anche per sezione) |
| Trasposizione | `0` | `-t / --transpose N` | — |
| Formato carta | `A4` | `--paper A4\|Letter` | — |
| Tema grafico | `realbook` | `--theme realbook\|clean` | — |
| Simboli accordi | `text` | `--chord-symbols text\|jazz` | — |
| Nomi delle note | `letters` | `--note-names letters\|italian` | — |
| Colore box sezioni | `theme` | `--label-colors theme\|by_type\|#RRGGBB` | `{label_colors: by_type}` |

Parametri di stile: spazio del rigo 5,6 pt e altezza riga 62 pt (classe `Style`); dimensioni dei caratteri per tema (classe `Theme`): `realbook` accordi 17 pt, `chord_fit_size` 13, minimo 11, testo 9,5 pt; `clean` accordi 13,5 pt, `chord_fit_size` 11, minimo 9, testo 8,6 pt. `chord_fit_size` è la soglia sotto la quale una battuta occupa più slot invece di rimpicciolire ancora; tra due accordi resta sempre almeno ~7 pt di spazio.

---

## 7. Architettura del motore (tre strati) e strumento a riga di comando

Un **unico motore Python** serve la riga di comando, il PDF e l'app (desktop, iPad, Android). È diviso in tre strati; ogni strato dipende solo da quelli sopra:

| Strato | Moduli (`src/modernsheet/`) | Cosa fa | Dipendenze |
|---|---|---|---|
| **1. Parser e modello** | `theory.py`, `model.py`, `musicxml.py`, `parser.py` (ingresso), `formats/` (registro delle versioni e un parser per versione, §2.14) | `.chs` (+ MusicXML) → `Song` | solo libreria standard |
| **2. Impaginazione** | `layout.py`, `fonts.py`, `display.py` | `Song` → `DisplayList`: pagine di operazioni di disegno (linee, rettangoli, cerchi, tracciati, testi) in punti PDF | `fontTools` (metriche dei font) |
| **3. Backend** | `pdf.py` (reportlab), `flet_view.py` (canvas Flet), `svg.py` (anteprime), `screen.py` (conversione in coordinate schermo, condivisa da Flet e SVG) | riproducono la `DisplayList` senza prendere decisioni di impaginazione | reportlab / flet |

Regole che tengono insieme gli strati:

- L'impaginazione **misura il testo con le stesse metriche** (`fonts.py`, larghezze in 1/1000 em arrotondate come reportlab) usate da tutti i backend: schermo e PDF mostrano esattamente la stessa pagina.
- La `DisplayList` è l'unico contratto tra impaginazione e backend (formato documentato in `display.py`). Un nuovo backend (es. nativo Swift/Kotlin, web) deve solo saper disegnare quelle cinque operazioni.
- Sullo schermo ogni testo è posizionato come riquadro alto 1 em (`height = 1.0`) e la linea di base cade a `ascent / (ascent − descent)` del font (metriche `hhea`, o `OS/2 typo` se il font lo richiede).
- I font stanno in `src/assets/fonts/` e sono gli stessi file per motore, PDF e app.
- `library.py` (solo libreria standard, fuori dai tre strati) serve all'app: scansione di una cartella di brani con sottocartelle, ricerca, nomi dei file per i brani nuovi, numero di riga dei warning (§8.2). Allo stesso modo `settings.py` (impostazioni dell'app, JSON), `i18n.py` (testi dell'interfaccia in italiano e inglese) e `syntax.py` (evidenziazione e completamento nell'editor).

**Requisiti**: Python ≥ 3.10, `reportlab`, `fonttools` (più `flet` per l'app). Font inclusi: **MS Hand** e **MS Hand Script** (derivati da Petaluma di Steinberg) per il tema `realbook`, **MS Brush** (da MuseJazz), **MS Engraved** e **MS Serif** (da Leland ed Edwin di MuseScore), tutti SIL Open Font License, convertiti in TrueType e rinominati, e **Hyperlegible Sans** (SIL OFL, non modificato) (§4); FreeSerif e DejaVu Sans per il tema `clean` e come ripiego per i caratteri mancanti. Il renderer sceglie il font carattere per carattere: se un simbolo non è nel font del tema (es. ♩, Δ, °) usa il glifo SMuFL di MS Hand o, in ultima istanza, DejaVu.

```
python modernsheet_cli.py song.chs                       # → song.pdf   (oppure: cd src && python -m modernsheet …)
python modernsheet_cli.py a.chs b.chs -o out/            # più file in una cartella
python modernsheet_cli.py song.chs -t -2                 # un tono sotto
python modernsheet_cli.py song.chs --bar-width fit --bars-per-line 6
python modernsheet_cli.py song.chs --chord-symbols jazz  # CΔ7, C-7, Cø7, C°7
python modernsheet_cli.py song.chs --note-names italian  # Do, Fa♯m7, Si♭maj7 (sorgente con le lettere)
python modernsheet_cli.py song.chs --theme clean         # stile tipografico pulito
python modernsheet_cli.py song.chs --check               # solo validazione (exit 1 se ci sono warning)
python modernsheet_cli.py *.chs --format-info            # versione del formato di ogni file (§2.14)
python modernsheet_cli.py *.chs --upgrade                # riscrive i file nel formato corrente
```

**Il `.chs` dentro il PDF** (dalla 0.117, `pdf_source.py`): il PDF di **un solo brano** (esportato o condiviso
dall'app, o fatto dalla riga di comando) porta con sé il suo `.chs`, **sempre**, come **file allegato** del PDF (un
*embedded file* dello standard, nel catalogo `/Names /EmbeddedFiles`, compresso), con il nome del brano (`Titolo.chs`)
e il tipo `text/x-modernsheet-chs`: i lettori che mostrano gli allegati (Acrobat, Firefox, Chrome) lo fanno salvare.
È il testo dell'editor così com'è (anche non salvato, non trasposto). Solo per un brano **che sta da solo** e non vuoto:
se cita altri file (`{ext}` o `{draft}`, `{musicxml}`: gli stessi che lo accompagnano quando si copia o si mette in uno
`.zip`, `library.cited_files`, `pdf_source.standalone`) non si allega nulla, perché senza di loro non
si aprirebbe uguale. I PDF di una setlist e delle raccolte non ne hanno. Importando un PDF così l'app ritrova il brano
(§8.2g, `pdf_source.attached`, che lo cerca dal tipo dello stream, anche in un PDF salvato di nuovo da un altro
programma purché lo stream non sia compresso altrimenti).

Uso come libreria:

```python
from modernsheet import parse, layout, render_pdf
song = parse(open("song.chs").read(), transpose=2, base_dir=".")   # base_dir: dove cercare i MusicXML
dl = layout(song, theme="realbook", bar_width="uniform")            # DisplayList
render_pdf(song, "song.pdf", source=(testo, "song.chs"))           # oppure modernsheet.pdf.write_pdf(dl, …, source)
```

**Test di regressione** (`tests/`, `pytest`; un file per area: `test_engine.py` motore e impaginazione, `test_notes.py`, `test_tab.py`, `test_library.py`, `test_editor.py`, `test_importers.py`, `test_formats.py`, `test_sync.py`, con gli aiuti comuni in `helpers.py`): tutti gli esempi si leggono senza warning, si impaginano e producono PDF in tre combinazioni di opzioni, le operazioni a schermo restano nella pagina, le forme Flet si costruiscono, la trasposizione di un'ottava è un'identità, la libreria trova i brani nelle sottocartelle (saltando quelli nascosti, tenendo le cartelle vuote), i nomi delle nuove cartelle sono puliti e senza conflitti, la ricerca ignora maiuscole e accenti, il modello di brano nuovo si legge senza warning; versioni del formato: lettura di `{format}` (posizione, valori non validi), file più recenti letti con warning, conversione, e un finto formato v2 distruttivo registrato nel test per provare che i file v1 mantengono il loro significato e che `upgrade()` li converte; tag normalizzati; indice della libreria (rilegge solo i file cambiati, toglie quelli spariti, si ricostruisce se rovinato); ricerca per artista e `#tag`; ordinamenti con i dati mancanti in fondo; date `{created}`/`{modified}` (lettura, valori non validi, scrittura al loro posto o dopo l'intestazione mai prima di `{format}`, *Salva con nome* = creato adesso, ordinamento con i dati mancanti in fondo, indice); importazione da un account chordsheet.com contro un finto sito (login con token, credenziali sbagliate, elenco delle schede, sorgenti, fogli vuoti, `import_warn`, brani già importati, la password solo nel corpo del POST); importazione di un `.chs` nella libreria (nome libero, MusicXML copiati accanto e riferimenti riscritti, riuso dei file identici, riferimenti mancanti senza cartella); rinomina delle cartelle (nome pulito, nome già usato, cartella principale, sole maiuscole, riferimenti MusicXML riscritti) e cartelle svuotate tolte dalla sincronizzazione su entrambi i lati (cartella e Google Drive; `.DS_Store` ignorato, file non sincronizzati e PDF su Drive le tengono); libreria di una nuova installazione (solo `examples/`, creata una volta) e unione che copia solo i file mancanti senza doppioni; nome della nuova tonalità sotto il pentagramma ai cambi (a metà riga e a inizio riga, nessuno senza cambi); opzioni dei richiami con `$` (nome di sezione che contiene `volta 2`, parola senza `$` nel nome, nomi con `x2`, `=` e `|`); warning per le righe di solo testo; richiami `short` (solo il box, tonalità nel box, cambio di tonalità sulla battuta seguente); richiami `once` (senza ritornelli, ultima volta o volta scelta, combinati con `xN` e un altro nome, volta mancante); richiamo di una sezione con il suo `{key}` all'inizio (trasposto dalla tonalità della prima battuta); richiami con un altro nome (nome mostrato, colore e trasposizione della sezione richiamata) e dritti a una volta (battute scelte, ritornello tolto, altri ritornelli intatti, volta mancante); cambi di tonalità e di metro in un brano senza intestazione (anche dal metro di un MusicXML) e schede della libreria che leggono tonalità e metro solo prima della musica; volta successiva più lunga della 1ª (pentagramma fino all'ultima battuta); ricerca con `A*`, `*xyz`, `*testo*`, `&`, `|` (precedenza, accenti, caratteri iniziali, compatibilità con parole e `#tag`); gruppi A–Z della libreria (iniziale con accenti e caratteri speciali, gruppo "#" in fondo, verso decrescente, per artista); annotazioni sugli accordi (lettura, disegno sopra l'accordo o sopra il testo, `[% "…"]`) e correzioni dell'importatore trovate sui brani reali (annotazioni attaccate e staccate, `*` sui movimenti, rientri, `x4` staccato, finali attaccati, palette); segni ritmici e accordi opzionali (lettura di tutte le forme, trasposizione, warning, disegno in entrambi i temi, legatura che continua sulla riga seguente, importazione da chordsheet.com); segni di navigazione (battuta giusta nelle righe con e senza stanghette, Fine con doppia stanghetta, warning, richiami senza segni) e righe di testo (prima, fra e dopo le righe), disegnati in entrambi i temi, appena sopra il rigo nelle righe senza testo e in una corsia propria altrimenti; importazione da chordsheet.com di `$ o O fine D.C. D.S.` e `- testo`; eliminazione di un brano (`.chs` più i MusicXML citati, tranne quelli condivisi con altri brani, fuori dalla libreria o mancanti; cestino della sincronizzazione senza sovrascritture; propagata agli altri dispositivi). Editor: parti modificate (righe e caratteri, righe cancellate, divisione dei pezzi colorati senza perdite), annulla/ripristina (una parola per passo, a capo, pausa, cancellazioni consecutive, modifica nuova che cancella i ripristini, annulla del campo di testo riconosciuto). Tab dell'editor: citazioni MusicXML di un brano, anteprima con il testo di un MusicXML passato al parser, evidenziazione XML; conversione dei MusicXML in note (tutti gli esempi: note identiche, citazioni commentate e non più lette, nessun warning; intervallo di misure, cambio di tempo, rientro, citazioni già commentate lasciate stare, file mancante); tablatura, seconda fase (posizione della mano, corda imposta e impossibile, accordi con corde imposte, drop D, nomi delle corde, basso a 4 linee, accordature scritte e non valide, corda e tasto dal MusicXML e nella conversione); tablatura (scala in prima posizione, accordi aperti, legature, pause, capotasto, note fuori portata e impossibili insieme con warning, tre modalità disegnate, livelli opzione/brano/sezione, pentagramma invariato, altezza delle righe, esempio senza warning); spazio fra le righe (nomi e percentuali, valori non validi, brano che vince sull'opzione, pagine in più con più spazio, impostazioni); righe `fit` (a capo solo se serve, righe chiuse per mancanza di spazio fino al margine, mai una battuta più stretta del necessario); larghezza delle battute per sezione (sezione che vince su brano e app, griglia condivisa dalle sezioni `uniform`, `{ref}`, valore non valido); note scritte nel `.chs` (altezze, ottave relative e `@N`, figure mantenute, punto, legature, terzine, accordi verticali, pause e `R*`, accordi sulla nota, battute di soli accordi, ritornelli e volte, testo `w:` con `_` e `|`, warning: armatura, durata della battuta, `@N` senza `/`, legature, blocco non chiuso; trasposizione; travature per movimento, mezza battuta in 4/4, tempi composti; conversione dai MusicXML di esempio e ritorno identico; esempio identico a quello MusicXML; evidenziazione e completamento); indentazione XML (contenuto identico, stabile, un elemento per riga, errore con la riga); editor guidato (ogni blocco con ogni opzione senza warning, posizioni, intestazione, etichette); editor visuale degli accordi (tutte le righe di tutti gli esempi riscritte identiche, sezione e righe trovate, righe non toccate lasciate com'erano, nome, durata, segni, annotazione, testo, inserimento, cancellazione con il testo che resta, battute aggiunte, duplicate e tolte, ritornelli e doppie stanghette, righe senza stanghette riscritte, battute bloccate; posizioni degli accordi nel disegno); editor visuale delle note (blocchi di tutti gli esempi riletti e riscritti identici, ritornelli, volte, testo, rientro e righe conservati, accordi con segni, blocchi rifiutati con il motivo, scrittura di note con l'armatura, durate, punto, alterazioni, gradi e ottave, legature, pause, accordi, gambi con più note, battute aggiunte e tolte, annulla, sillabe, blocco intorno a una riga con tonalità e metro; posizioni di battute e note nel disegno); direttiva di sezione dopo degli accordi sulla stessa riga; icone dell'app (solo Lucide, nessuna icona Material in `main.py`, ogni icona citata presente in `src/assets/lucide/` con la licenza). Sincronizzazione con un remoto in memoria e due "dispositivi": file nuovi nei due sensi, modifiche, lavoro offline recuperato senza coda, cancellazioni nel cestino, segnaposto iCloud mai trattati come cancellazioni, conflitti con entrambe le versioni conservate, modifica che vince su cancellazione, file occupati rimandati, provider cartella. Google Drive contro un finto server Drive: device flow (attesa, conferma), token privato e rinnovato dopo un 401, cartella dell'app riusata dal secondo dispositivo, sottocartelle, conflitti, cestino di Drive, offline, accesso revocato, lettura della configurazione OAuth, cartella rinominata sul sito (ricreata, file ricaricati, niente nel cestino), nome di cartella diverso = libreria diversa; remoto svuotato non trattato come cancellazione. Al passaggio a tre strati i PDF sono stati confrontati pixel per pixel con quelli della versione monolitica: identici nel tema `realbook`, differenze di antialiasing trascurabili nel tema `clean`.

---

## 8. Fase 2 — App (Flet: iPad, Android, desktop)

### 8.1 Scelta tecnologica

**Flet** (Python + Flutter, v1.x): un solo codice Python per iPad, Android, macOS, Windows e Linux, che usa direttamente il motore (§7). L'interfaccia è disegnata da Flutter; la pagina è disegnata sul `Canvas` di Flet a partire dalla `DisplayList`. Alternative valutate: BeeWare/Toga (UI nativa, meno ricca), riscrittura del motore in Dart (app più leggera, ma due motori da tenere allineati), motore su server (escluso: sul palco serve funzionare offline).

### 8.2 App (`src/main.py`)

L'app ha tre schermate: libreria, editor e impostazioni.

**Icone e comandi** (dalla 0.54). Tutte le icone sono di **Lucide** (https://lucide.dev, licenza ISC, compatibile con la GPL): un solo stile in tutta l'app, a contorno con tratto di 2 px e estremità arrotondate; le icone Material di Flet non si usano più. Ogni icona è un SVG in `src/assets/lucide/` (solo quelle usate, con la licenza), disegnato con `ft.Image` e colorato dal tema; il modulo `ui_icons.py` le crea (`icon`, `button`) e le attenua nei pulsanti disattivati (`set_enabled`), cosa che Flet fa da solo solo per le icone Material. Dimensioni: 20 px nelle barre, 16–18 px accanto al testo. Regole: **ogni pulsante a sola icona ha un suggerimento** (tooltip, che è anche il suo nome per l'accessibilità); le azioni frequenti stanno in vista, quelle rare o pericolose in un menu; dove una riga ha più azioni (Impostazioni) sono pulsanti **a testo**, e si vedono solo quelle possibili in quel momento. I test controllano che `main.py` non usi icone Material e che ogni icona citata esista.

**Libreria.** Mostra la **cartella dei brani** scelta nelle impostazioni (in sviluppo si può forzare con la variabile d'ambiente `MODERNSHEET_LIBRARY`). **Predefinita** (installazione nuova): una cartella **"Modern Sheet"** nei dati dell'app (`FLET_APP_STORAGE_DATA/Modern Sheet`), creata **vuota** al primo avvio (fino alla 0.63 conteneva una copia degli esempi in `examples/`); gli esempi sono nella cartella **Esempi** dell'app, vedi sotto. Senza cartella dati (casi eccezionali) si usano direttamente gli esempi inclusi. **Unione con una libreria sincronizzata** (*Unisci* quando si attiva la sincronizzazione): prima si sincronizza, così arriva quello che il remoto ha già (per esempio la sua `examples/`); poi si copiano dalla libreria precedente **solo i file che mancano**, allo stesso percorso (`library.merge_into`). Così un secondo dispositivo collegato allo stesso Drive non duplica gli esempi né lascia file sparsi nella radice, e un esempio aggiornato nella nuova versione dell'app non crea copie "in conflitto". Se la cartella scelta non esiste più si torna a quella predefinita. La schermata mostra il contenuto di una cartella alla volta: prima le sottocartelle (con il numero di brani che contengono, sottocartelle comprese), poi i brani, ordinati per nome senza distinguere maiuscole e minuscole. Sotto la ricerca c'è il **percorso** (*breadcrumb*): un tasto **⬆** che apre la cartella superiore (disattivato nella cartella principale), poi 🏠 cartella principale › sottocartella › …; ogni parte tranne l'ultima (in grassetto, la cartella aperta) apre quella cartella. Durante una ricerca al suo posto compare "N risultati in …".

- Sono brani i file `.chs` (estensione senza distinzione di maiuscole). File e cartelle nascosti (che iniziano con `.`) sono ignorati. Le cartelle senza brani si vedono (una cartella appena creata è vuota); aprendone una compare "Cartella vuota: crea un brano o una sottocartella."
- **Due viste**, scelte con un pulsante e ricordate tra un avvio e l'altro:
  - **card** (predefinita): righe di schede larghe al più 300 px (tante colonne quante ne stanno, che si dividono la larghezza; ricalcolate quando la finestra smette di cambiare dimensione) e **alte tutte uguali** (236 px, così su iPad niente viene tagliato in basso). Ogni brano mostra il **titolo** in una **fascia blu** (`#0066CC`, lo stesso blu dei box di sezione) con testo bianco, fino a due righe, poi su una riga ciascuno l'**artista** (`artist`, altrimenti `composer`), **tonalità** (icona della nota), **tempo** e **BPM** (icona del metronomo: "120 BPM"), la tonalità con ♭/♯; dalla 0.119.1 **sempre tutti**: un campo che il brano non dice ha un segnaposto attenuato, *Artista sconosciuto* in corsivo grigio, "–" dopo l'icona della tonalità e del metronomo e "–/–" per il metro (con un suggerimento che nomina la direttiva), così le schede non hanno buchi (nella vista a elenco i campi assenti restano fuori); e i **tag** come etichette `#tag` (quelli che non stanno si scorrono di lato). In fondo, in piccolo (12 px, grigio con contrasto 4,5:1), il **nome del file** (quello su cui agiscono *Salva con nome* ed *Elimina*; distingue le copie con lo stesso titolo; durante una ricerca preceduto dalla cartella: "Google Drive › Jazz › file.chs") e sotto, una per riga, **sempre** le due **date**: "Creato 20 nov 2026" (solo la data) e "Modificato 23 nov 2026 10:24:59" (data e ora); per i brani mai salvati dall'app, senza `{created}`/`{modified}`, vengono dal file su disco (creazione, se il sistema la conserva, e modifica). Nella vista a elenco le stesse informazioni stanno nella riga sotto il titolo. **Brani con lo stesso titolo** fra quelli mostrati: il dato che li distingue è in **arancione** e in grassetto, cioè la data di modifica se è diversa per tutti, altrimenti la data di creazione, altrimenti il nome del file. Le cartelle sono schede color ambra con il numero di brani.
  - **elenco**: una riga per brano con titolo, poi artista · tonalità · tempo · BPM · nome del file, e i primi tag a destra.
- I dati delle schede vengono dalle direttive del file: il primo `title` (altrimenti il nome del file con `_` → spazio), `artist`/`composer`, la prima `key`, il primo `time`, `tempo`, tutti i `tags`.
- **Ricerca**: cerca nella **cartella aperta** e in tutte le sue sottocartelle, mai in quelle sopra (dalla 0.101.1; prima sempre in tutta la libreria): dalla cartella principale vuol dire tutta la libreria, negli Esempi solo gli esempi; nella cartella **Setlist** filtra le setlist (nome, data, nota e brani che contengono) e non elenca mai i brani; senza distinguere maiuscole, minuscole e accenti; un brano corrisponde se soddisfa **tutte** le parole: una parola normale deve comparire nel titolo, nell'artista, nei tag o nel percorso relativo (cartelle comprese); `#parola` deve essere **uno dei tag** (uguale, non contenuto). **Condizioni avanzate** (caratteri jolly): `A*` = il **titolo inizia** con "A"; `*xyz` = il **titolo finisce** con "xyz" (in entrambi i casi si ignorano i caratteri iniziali e finali che non sono lettere o cifre, come per i gruppi A–Z: `o*` trova "(Out here) on my own", `*ancora` trova "Ancora!"); `*testo*` = **contiene** "testo" (titolo, artista, tag o percorso, spazi compresi: `*hey jude*`); `&` = **e** (AND), `|` = **o** (OR), con `&` che lega più di `|`: `A* & #jazz | B*` = (inizia con A e ha il tag jazz) oppure inizia con B. Dentro una condizione normale gli spazi valgono ancora come AND. Il suggerimento nel campo è breve ("Cerca titolo, artista, #tag, file…", deve stare su un iPad in verticale), il tooltip spiega la sintassi per esteso. I risultati si aggiornano dopo una breve pausa nella digitazione (0,12 s) e si ridisegnano **solo i risultati**: barra di ricerca e percorso restano gli stessi controlli, così il campo non perde il focus. Le righe di card si ricostruiscono al ridimensionamento solo se cambiano colonne o larghezza delle card, non per i cambi di sola altezza (la tastiera a schermo di iPad/Android), che altrimenti chiuderebbero la tastiera a ogni tasto. Funzioni `library.parse_query` e `library.search`. Toccando un tag su una scheda si cercano i brani con quel tag. I risultati mostrano la cartella. Con del testo nel campo compare una **×** a destra, dentro il campo: la cancella e toglie il filtro.
  Le righe di una scheda stanno sempre allo stesso posto (dalla 0.109.1): la riga di tonalità, metro e tempo, quella
  dei tag (con l'etichetta del file esterno) e le due delle date ci sono anche vuote, così le schede affiancate, per
  esempio in una ricerca, sono allineate.
  Ogni risultato dice in quale **cartella** sta il brano (dalla 0.109, `main.App.song_folder`: dalla cartella principale,
  «Jazz › Ballads», o il nome della principale per i suoi brani), in azzurro: nella scheda una riga con l'icona della
  cartella sopra il file, nell'elenco all'inizio della seconda riga; un clic chiude la ricerca e apre quella cartella.
  Una ricerca senza risultati lo dice in una riga dell'elenco, che resta sempre sulla pagina (dalla 0.108.5: prima, cancellata
  la ricerca, la libreria poteva restare vuota).
- **Ordinamento** (un pulsante accanto alla ricerca che mostra il campo e il verso, "↑ Titolo"; il suo menu ha i campi e poi *Crescente* / *Decrescente*, con il segno di spunta su quelli scelti; ricordati): titolo, artista, tonalità (Do, Do♯/Re♭ … Si; maggiore prima del minore), BPM, **ultima modifica** (`{modified}`, altrimenti la data del file), **data di creazione** (`{created}`, altrimenti la data di creazione del file). I brani senza quel dato vanno sempre in fondo; a parità, ordine per titolo e, fra brani con lo **stesso titolo**, prima il più recente (creato o salvato più di recente), in qualunque ordinamento e verso. Le cartelle restano in ordine alfabetico, prima dei brani.
- **Gruppi A–Z**: ordinando per **titolo** o per **artista**, i brani sono divisi per iniziale di quel campo, con un'intestazione a tutta larghezza ("A ────") prima di ogni gruppo, in card e in elenco. L'iniziale è la prima lettera A–Z del testo, senza distinguere maiuscole e accenti ("(Out here) on my own" → O, "È la luna" → E, "50 special" → S); senza lettere (o senza artista) → gruppo "#", sempre in fondo. In verso decrescente i gruppi vanno da Z ad A. Con gli altri ordinamenti (tonalità, BPM, date) niente gruppi. Le **cartelle** stanno sempre in cima, prima dei gruppi, in schede più basse (112 px). Funzioni `library.index_letter` e `library.group_by_letter`. **Nella vista a card la griglia è piena** (dalla 0.68, `App.letter_grid`): le card di tutte le lettere scorrono una dopo l'altra, una lettera comincia dove c'è la sua prima card, anche a metà riga; sopra ogni riga una striscia con la lettera e la sua linea sopra le sue card, interrotta dove comincia la lettera seguente; una riga comincia sempre con una lettera, di un colore più tenue (grigio) se continua dalla riga prima. A destra dei risultati, in card **e in elenco**, in una colonna sua accanto ai soli risultati (non sopra la barra degli strumenti) e centrato in verticale, l'**indice A–Z** (`App.draw_letter_index`): tutte le lettere (più "#" se c'è il gruppo), tenui quelle senza brani; un clic porta alla riga dove comincia quella lettera o, se non ha brani, la prima lettera successiva che ne ha nell'ordine mostrato (`library.index_target`; oltre l'ultima, l'ultima). Le posizioni si calcolano dalle altezze fisse delle righe (in elenco ogni riga è alta 72 px, 88 su schermo stretto, con il testo tagliato), la larghezza delle card da quella reale dell'area dei risultati; nella vista elenco restano le intestazioni a tutta larghezza.
- **Indice**: per non rileggere tutti i file a ogni apertura, i dati delle schede sono salvati in un file JSON nella cartella dati dell'app (`FLET_APP_STORAGE_DATA/index/<hash del percorso della libreria>.json`, uno per cartella dei brani; non nella cartella dei brani, così non nascono conflitti se è sincronizzata tra dispositivi e funziona anche in sola lettura). Per ogni `.chs` (percorso relativo) contiene data di modifica e dimensione del file e i dati letti. A ogni lettura della libreria si controllano solo data e dimensione: si rileggono i file nuovi o cambiati, si tolgono quelli spariti, e l'indice si riscrive solo se è cambiato (scrittura atomica). Un indice mancante, rovinato o di una versione precedente (`INDEX_VERSION`) si ricostruisce; è solo una cache. La libreria si rilegge tornando dall'editor (quindi dopo un salvataggio) e con *Aggiorna*.
- **Nuovo brano**: chiede il titolo e crea `Titolo.chs` nella cartella aperta (nella cartella dei brani durante una ricerca) con un modello minimo (titolo, tonalità, tempo, una strofa di 4 battute); dal titolo si tolgono i caratteri non ammessi nei nomi dei file e, se il file esiste già, si aggiunge ` 2`, ` 3`, … Il brano si apre subito nell'editor.
- **Nuova cartella**: chiede il nome e crea una sottocartella della cartella aperta (della cartella principale durante una ricerca), poi la apre. Dal nome si tolgono i caratteri non ammessi e il punto iniziale (le cartelle nascoste non si vedrebbero); se esiste già un file o una cartella con quel nome si aggiunge ` 2`, ` 3`, … Nome vuoto: "Nuova cartella".
- **Importa file .chs** (icona del file con la freccia, nella barra in alto della libreria): sceglie un `.chs` e lo **copia nella libreria**, nella cartella aperta (nella principale durante una ricerca), poi lo apre dalla copia; l'originale non viene più toccato. Non sovrascrive mai: il brano prende un nome libero ("Nome 2.chs"…). I **MusicXML citati** vengono copiati **accanto al brano** e i riferimenti riscritti con il nome della copia (così `../comuni/riff.musicxml` diventa `riff.musicxml` e nulla finisce fuori dalla libreria); un MusicXML già presente con lo stesso nome e contenuto viene riusato, con contenuto diverso la copia prende un nome libero ("riff 2.musicxml"). Su iPad, Android e web il file arriva **senza la sua cartella**: i MusicXML citati non si possono copiare, i riferimenti restano come scritti e il messaggio li elenca. Con la libreria sincronizzata l'importazione parte subito verso il remoto. Funzione `library.import_song`. (Prima della 0.33 il pulsante *apriva* il file dov'era, fuori dalla libreria.)
- **Rinomina cartella**: menu **⋮** sulla scheda o sulla riga di ogni cartella → *Rinomina*. Il nome si pulisce come per *Nuova cartella*; sono rifiutati un nome vuoto e un nome già usato da un'altra cartella accanto (un cambio di sole maiuscole, `jazz` → `Jazz`, passa da un nome temporaneo, per i dischi che non distinguono le maiuscole). La cartella principale della libreria non si rinomina (il nome della cartella su Drive è un'impostazione). Il dialogo dice quanti brani contiene, avvisa se brani di **altre** cartelle citano MusicXML di questa (i loro riferimenti `{musicxml: …}` vengono **riscritti** con il nuovo percorso; quelli dei brani interni, relativi, restano validi) e, con la libreria sincronizzata, che la rinomina arriverà anche sul remoto e sugli altri dispositivi. Una sincronizzazione in corso si **ferma** dopo il file che sta trattando (dalla 0.88.1: prima la rinomina ne aspettava la fine, fino a un minuto, e con una libreria grande rinunciava; i progressi della sincronizzazione sono salvati), la cartella si rinomina e una nuova sincronizzazione riparte subito da lì; nessuna ne parte finché la rinomina non è finita. Funzioni `library.rename_folder` e `library.outside_refs`.
- **Menu ⋮ dei brani** (dalla 0.65; sulla scheda, sulla riga e nel brano aperto; non negli Esempi): *Aggiungi a una setlist…*, *Rinomina* (titolo e nome del file nella stessa finestra: il secondo segue il primo finché non lo si cambia), *Sposta* (in una cartella della libreria, anche nuova), *Elimina brano*. Non si sovrascrive mai. **I MusicXML citati non si spostano**: si riscrive solo il riferimento (`../Jazz/riff.musicxml`). Le setlist seguono il brano (§8.2d); prima di eliminarlo si elencano quelle che lo usano.
- **Esporta in .zip** (menu ⋮ della cartella, dalla 0.67.1): i brani della cartella in un `.zip`, §8.6.
- **Elimina cartella** (menu ⋮ della cartella): dice quanti brani e altri file contiene, quali setlist usano i brani e quanti brani di altre cartelle citano i suoi MusicXML; con la sincronizzazione tutto passa dal cestino.
- **Esempi** (dalla 0.64): una cartella **dell'app**, non della libreria (dalla 0.68.1 un **percorso di 26 lezioni**, dalla più semplice alla più completa: file `001_primi_accordi.chs` … `026_file_esterno.chs`, titoli "001 · Primi accordi" …, ognuno con un commento iniziale che dice cosa aggiunge; nella cartella si vedono **sempre in ordine di numero**, senza gruppi A–Z né indice, qualunque sia l'ordinamento scelto, tranne nei risultati di una ricerca), prima delle altre nella cartella principale: viola, icona `book-open`, "sola lettura", senza menu ⋮. Mostra direttamente `src/examples/`, quindi gli esempi sono sempre quelli della versione in uso e non si sincronizzano né finiscono nello `.zip` della libreria. Si aprono e si **modificano con l'anteprima dal vivo**, ma non si scrivono: *Salva* e *Salva con nome* diventano **Salva una copia nella libreria** (nella cartella principale, con i MusicXML citati, `library.import_song`: non sovrascrive mai) e la copia diventa il brano aperto; *Elimina* non c'è. Una **striscia viola** sopra lo spartito (non a schermo intero) dice "Esempio in sola lettura", spiega che si può salvare come nuovo brano e ha il pulsante *Salva nella libreria*. Nuovi brani, cartelle e importazioni fatti da lì vanno nella cartella principale. La ricerca li comprende solo se la cartella Esempi è aperta. Si nasconde con *Mostra gli esempi* nelle impostazioni (`show_examples`). La cartella `examples` copiata dalle versioni fino alla 0.63 **non si tocca**: diventa una cartella come le altre, e un avviso lo dice finché non si preme *Ho capito* (`examples_told`). Se la libreria è proprio `src/examples/` (sviluppo) gli esempi sono brani normali, modificabili.
- **Versione**: nella barra in alto della libreria, subito a sinistra delle icone, "ver. 0.67.0" (`__version__`). Solo in sviluppo (app lanciata dal repository git) segue il commit del codice in esecuzione, letto all'avvio: "ver. 0.65.1 · 19e45a1", con un "+" se `src/` ha modifiche non ancora nel commit (`running_commit`).
- **Invio nelle finestre** (dalla 0.123.6): nelle finestre con campi di testo (nuova cartella, nuova setlist, nuovo brano, rinomina, sposta, nota della serata…) **Invio** in un campo di una riga conferma come il pulsante principale (`App.ask` con `submit_on_enter`); i campi su più righe e le conferme in rosso (eliminazioni) no.
- **Attese** (dalla 0.64): un clic deve mostrare di aver avuto effetto. **Nessun punto dell'app chiede il loader**: `src/busy.py` si aggancia allo smistamento degli eventi di Flet (`BaseControl._trigger_event`, interfaccia interna: da ricontrollare a ogni aggiornamento di Flet, un test verifica l'aggancio) e a `App.run`. Ogni clic, scelta o conferma **arma** un velo ("Un momento…") prima del suo gestore e lo disarma alla fine, compresi i compiti avviati con `App.run`. Armato è invisibile: l'opacità cresce **in Flutter** (0,7 s, *ease-in-expo*), quindi un'azione veloce non lo mostra mai e un'azione che blocca Python lo mostra lo stesso. Si **sospende** mentre si aspetta l'utente (finestre di dialogo, file, condivisione) e durante la sincronizzazione, che ha la sua icona; digitazione, scorrimento e tastiera non lo armano. **Non prende mai i clic** e un'azione dimenticata lo tiene al massimo 2 minuti. Sta sotto le finestre di dialogo: per un'azione dentro una di esse non si vede bene. Compiti di servizio lunghi: `run(..., background=True)`. Aprendo un brano non resta in vista lo spartito del precedente. Le **liste lunghe** (più di 60 brani) non aspettano: le righe nascono vuote ma già della loro altezza (la barra di scorrimento è giusta da subito) e si riempiono quando arrivano entro una schermata da quella visibile (`lazy_rows`, `fill_visible`), una volta sola per la posizione più recente e non per tutte quelle attraversate trascinando la barra (`fill_soon`). Dopo una sincronizzazione la libreria si rilegge in background (`rescan_in_background`); **durante**, ogni 5 secondi (`SYNC_SHOW`), così in una prima sincronizzazione lunga i brani compaiono man mano: si ridisegna solo se qualcosa è cambiato, e mai sotto un menu aperto (⋮ o ordinamento): si aspetta che si chiuda (`menu_closed`). Nell'elenco, oltre i 60 brani, la riga sotto il titolo si taglia per avere un'altezza fissa. Tornando da un brano la libreria resta al punto in cui era; un'altra cartella, ricerca o ordinamento parte dall'inizio.
- I pulsanti **Nuova cartella** e **Nuovo brano** stanno in basso a destra, uno accanto all'altro.
- La libreria si rilegge tornando dall'editor e con il pulsante *Aggiorna*.
- Resta disponibile l'apertura di un singolo `.chs` fuori dalla libreria; l'importazione da iReal Pro e da chordsheet.com è nello stesso menu (§9, §9c). Non c'è più un menu degli esempi: sono la libreria predefinita.

**Impostazioni** (icona ingranaggio nella libreria; salvate nelle preferenze dell'app, modulo `settings.py`):

| Voce | Valori | Default |
|---|---|---|
| Lingua | Italiano / English (`language` `it` / `en`): lingua dell'interfaccia | Italiano |
| Cartella dei brani | una cartella scelta con il selettore; pulsante per tornare agli esempi inclusi | esempi inclusi |
| Cartella per i PDF | cartella da cui parte il dialogo *Esporta PDF*; si può togliere | nessuna (decide il dialogo) |
| Formato | Fake Book / Clean (`theme` `realbook` / `clean`) | Fake Book |
| Larghezza delle battute | Griglia / Riempi (`bar_width` `uniform` / `fit`) | Griglia |
| Spazio fra le righe | Compatta / Normale / Ampia / Molto ampia (`row_spacing` `compact` / `normal` / `wide` / `extra`); un brano con `{row_spacing}` usa il suo | Normale |
| Battute notate | Pentagramma / Entrambi / Tablatura (`notation` `staff` / `both` / `tab`, §4.8b); anche nella barra sopra lo spartito, per il brano aperto | Pentagramma |
| Sigle degli accordi | Standard / Jazz (`chord_symbols` `text` / `jazz`) | Standard |
| Nomi delle note | C D E / Do Re Mi (`note_names` `letters` / `italian`); anche con l'interruttore *Do Re Mi* sopra lo spartito, per il brano aperto | C D E |
| Schermo intero: cambio pagina | Continua / Singola pagina (`page_turn` `scroll` / `single`, §8.2) | Continua |
| Colori per sezione | sì / no (`label_colors` `by_type` / `theme`) | no |

**Lingua.** L'interfaccia è in **italiano** (predefinito) o **inglese**, scelta in *Impostazioni › Generale › Lingua* e salvata nelle preferenze (`language`); un valore sconosciuto torna all'italiano. Tutti i testi dell'app (menu, pulsanti, suggerimenti, dialoghi, messaggi, descrizioni del completamento) stanno nel catalogo `i18n.py`, una voce per testo con tutte le lingue (`tr(chiave, **valori)`, `tr_count` per singolare/plurale); i test controllano che ogni voce abbia tutte le lingue con gli stessi segnaposto e che ogni chiave usata dall'app esista. Cambiando lingua le schermate vengono ricostruite (dalle Impostazioni, quindi senza documenti aperti) e la lingua passa anche ai controlli di Flutter (`locale_configuration`). Seguono la lingua anche le etichette proposte per le sezioni nel completamento (`{start_of_verse: Strofa}` / `Verse`) e nel modello di "Nuovo brano". **Restano in inglese** i warning del parser (come nella riga di comando); restano in italiano le note di conversione dell'importazione da chordsheet.com e il contenuto degli esempi.

**Aspetto chiaro o scuro** (dalla 0.98, `settings.appearance`, `main.App.apply_appearance`): *Impostazioni › Generale › Aspetto dell'app*: **Sistema** (predefinito: segue il dispositivo, anche quando cambia), **Chiaro**, **Scuro**. I due temi Material nascono dallo stesso blu della palette (`src/palette.py`), con primario ed errore più chiari nel tema scuro; gli sfondi colorati sono i toni della palette in trasparenza (chiari sul tema chiaro, scuri sullo scuro) e i grigi sono i ruoli del tema (`ON_SURFACE_VARIANT`, `OUTLINE`…), mai fissi. Al **primo avvio in assoluto** (nessuna impostazione salvata, `App.choose_appearance`) una finestra di benvenuto chiede *Chiaro o scuro?* con un'immagine dell'app in ciascun tema (`App.theme_sample`, disegnata con i controlli e colori fissi): toccare un tema (o *Come il sistema*) lo **applica subito a tutta l'app**, dietro la finestra, e lo segna con un bordo; si salva solo con **Conferma** (dalla 0.100.1); chi aveva già l'app non la vede (per provarla: `MODERNSHEET_FIRST_RUN=1 flet run`, le impostazioni restano; la scelta fatta si salva). Gli **spartiti restano su carta bianca** (anteprima, schermo intero, editor visuali, setlist), come il PDF; l'editor del sorgente è già scuro.

Le quattro opzioni di visualizzazione sono i **valori iniziali** di ogni brano aperto; nell'editor si cambiano per il singolo brano (senza salvarle). Le direttive nel file restano prioritarie (§6). Valori sconosciuti nelle preferenze tornano al default.

**Editor.** Aprendo un brano, a sinistra c'è il **sorgente** e a destra l'**anteprima** con le opzioni di visualizzazione.

- **Tab**: sopra l'editor una tab per il `.chs` (la prima, sempre presente) e **una per ogni file MusicXML citato** dal brano (`{musicxml: file}` su riga propria, in ordine di prima citazione, senza doppioni; percorsi relativi alla cartella del `.chs`, quindi solo per brani salvati su file; una citazione commentata con `#` non conta). Ogni tab mostra il nome del file; cambiando tab si ritrova la posizione di scorrimento.
  - Le tab si aggiornano **all'apertura, a ogni salvataggio e dopo una conversione**: un `{musicxml: …}` aggiunto al sorgente fa comparire la sua tab al salvataggio successivo (se è il primo MusicXML del brano la tab si apre subito); una citazione tolta fa sparire la tab.
  - **I MusicXML sono in sola lettura** (dalla 0.43). Scriverli a mano era scomodo e le zone notate si scrivono meglio nel `.chs` (§2.12b): la tab serve a **vedere** il file e a **convertirlo**. Il testo è mostrato **già indentato**, un elemento per riga con gli elementi di solo testo su una riga (`<step>C</step>`; `xml_syntax.format_xml`, che cambia solo lo spazio fra gli elementi; un file non ben formato si mostra com'è), con l'evidenziazione della sintassi; il file su disco non viene mai riscritto. Si può selezionare e copiare.
  - Sopra il testo una barra con *Sola lettura* e il pulsante **Converti in note nel brano**: dopo una conferma (che spiega cosa succede) scrive le battute del file nel `.chs` come blocchi `{start_of_notes}` al posto di ogni sua citazione, lasciando la citazione come commento per traccia (`library.convert_musicxml`, §2.12b); poi torna alla tab del `.chs` con il cursore sul commento, la tab del MusicXML sparisce (non è più citato) e un messaggio dice quante citazioni sono state convertite e se le note sono **identiche** a prima o se qualcosa è cambiato (da controllare nell'anteprima). Il brano risulta modificato: si salva, oppure si esce senza salvare per annullare. Il file MusicXML resta dov'era.
  - **File citato che non esiste**: tab "nome (mancante)" con un avviso (le sue battute non si vedono; scriverle come note nel brano). Non si crea più un MusicXML dall'app.
  - File compresso `.mxl`: non si mostra come testo, ma si può convertire; file illeggibile: la tab spiega il motivo.
  - **Salva** (⌘S / Ctrl+S) salva il `.chs`. (Fino alla 0.42 le tab MusicXML erano modificabili, con completamento, *Indenta*, *Comprimi/Espandi*, *Crea il file MusicXML* e anteprima dal testo non salvato: tutto tolto. Il motore accetta ancora `parse(…, files={percorso: testo})`.)
  - Toccando un warning si torna alla tab del `.chs` (i numeri di riga sono del sorgente); così anche *Aggiorna al formato*.
- Nelle tab MusicXML **evidenziazione** (modulo `xml_syntax.py`, stessi colori dell'editor): dichiarazioni `<?xml …?>`/`<!DOCTYPE …>` e commenti in grigio, nomi degli elementi in azzurro, attributi in viola, valori in arancio, entità (`&amp;`) in blu, `<` `>` `/` in grigio.

- Il sorgente è su **sfondo scuro con testo chiaro**, a spaziatura fissa (DejaVu Sans Mono incluso nell'app, così le metriche sono uguali su tutti i dispositivi), senza correzione automatica né virgolette tipografiche.
- **Evidenziazione della sintassi** (modulo `syntax.py`, solo libreria standard): commenti `#` in grigio corsivo; graffe in grigio; nomi delle direttive in viola, quelli di sezione (`start_of_…`, `end_of_…`) in azzurro, valori in arancio; accordi `[…]` in giallo con la durata `:n` in verde; stanghette e ripetizioni (`|`, `||`, `|:`, `:| xN`) in blu; il testo cantato in chiaro. Una `{` o `[` non ancora chiusa si colora fino a fine riga. Tecnica: un campo di testo con il testo trasparente sopra una copia colorata con lo stesso font e le stesse metriche; i due scorrono insieme. **Dimensione del testo** (dalla 0.72.6): all'estremità destra della barra sopra il sorgente, staccato dal resto da una linea sottile e sempre in vista (pulsanti e tonalità rilevata, prima, scorrono se l'editor è stretto), **− T 13 +** la cambia di un punto alla volta, da 10 a 24 (13 predefinito, `Settings.editor_size`, `App.set_code_size`); cambiano insieme campo, copia colorata, numeri di riga, cursore e suggerimenti, e l'app la ricorda. Dentro `{start_of_notes}` … `{end_of_notes}` (§2.12b) le note in verde acqua, durate in verde, pause in grigio, legature, terzine e stanghette in blu, `w:` in viola con il testo in chiaro; fra i suggerimenti `start_of_notes` (anche dentro una sezione) e, nel blocco aperto, prima `end_of_notes`.
- **Editor guidato** (dalla 0.55, modulo `blocks.py`, solo libreria standard): sopra il sorgente (solo nella tab del `.chs`) un solo pulsante **+ Inserisci** apre un menu con i **tipi di blocco** raggruppati: *Struttura* (sezione, richiamo, intestazione), *Battute* (accordo, ripetizione, note, testo), *Indicazioni* (tonalità e tempo, segni, impaginazione, chitarra), ognuno con icona, nome e una riga che dice cosa fa (`blocks.GROUPS`). I blocchi che non si possono usare dove sta il cursore sono **grigi**, con il motivo al posto della descrizione (`blocks.unavailable`: fuori da una sezione per accordo e segni, dentro un blocco di note per i segni, nessuna sezione prima del cursore per il richiamo); il menu si ricalcola quando il cursore si sposta o il testo cambia, così è già giusto quando si apre. **⌘I / Ctrl+I** apre lo stesso elenco in una finestra (un menu non si apre da tastiera). (Nella prima versione c'era una barra con un pulsante per blocco, che scorreva di lato: poco intuitiva.) Ogni voce apre una **finestra modale** con le opzioni del blocco, una frase che dice **dove** verrà scritto e il **codice che verrà scritto**, aggiornato a ogni scelta (così si impara la sintassi). **Aspetto delle opzioni** (dalla 0.95.1, `main.App.guided_block`): come la palette degli editor visuali, ogni opzione in un riquadro grigio con il titolo in maiuscoletto (`note_editor.tool_group`), una scelta breve (fino a 9 voci corte) come pulsanti della palette con quello scelto acceso (`look_panel.Choice`), una lunga (tonalità, tipo di accordo, basso, capotasto…) come il menu *Qualità* degli accordi, gli interruttori come pulsanti che si accendono, riuniti nel riquadro *Opzioni*, il testo in campi bianchi alti come i pulsanti; due riquadri per riga dove c'è posto; *Inserisci* lo scrive nel sorgente come **un passo di annulla**, con il cursore dopo il blocco, e l'anteprima si ridisegna. Il sorgente resta testo `.chs`: la finestra scrive solo sintassi già esistente.
- **Il blocco del cursore nell'anteprima**: mentre si scrive, le battute del blocco in cui sta il cursore sono incorniciate nell'anteprima da un riquadro arrotondato e trasparente (si vede il contenuto), uno per riga di battute, colorato secondo il tipo di blocco: **viola** un blocco di note (`{start_of_notes}`), **verde acqua** le battute di un `{musicxml}` (cursore sulla sua riga), **blu** le battute di accordi della sezione (le battute notate della sezione no), **arancio** le battute ripetute da un `{ref}` (cursore sulla sua riga: `Section.ref_line`). Le battute si riconoscono dalla riga del sorgente (`Bar.line`; per le copie di un `{ref}` la riga del richiamo) e dalle loro posizioni nel disegno (`DisplayList.hits`); la cornice si aggiorna quando il cursore cambia blocco, senza ridisegnare lo spartito, e se è fuori dalla parte visibile l'anteprima **scorre fino a mostrarla** (un blocco più in basso nel brano: prima la cornice c'era ma non si vedeva).
- **Editor visuale delle note** (dalla 0.56, §2.12c, `src/note_editor.py` sul modello di `notes_edit.py`): con il cursore dentro un blocco `{start_of_notes}` la barra dell'editor mostra il pulsante **Note** (⌘⇧N / Ctrl+Shift+N), che apre la finestra con il blocco sul pentagramma, la tastiera da editor di partiture e la palette; *Applica* riscrive il blocco come un passo di annulla. Mentre la finestra è aperta i tasti vanno a lei e non al sorgente dietro.
- **Editor visuale di una sezione** (dalla 0.68, sperimentale fino alla 0.68.0, `src/visual_editor.py`, `VisualDialog`): con il cursore in una sezione (non nella vista Testo) la barra dell'editor ha **un solo** pulsante, **Modifica visuale** (⌘⇧A / Ctrl+Shift+A; anche ⌘⇧N dentro un blocco di note di una sezione), che apre una finestra con **la sezione intera** disegnata in grande (`paged_layout`). **Ciò che si tocca sceglie la palette** sotto lo spartito: una nota (una battuta di un blocco `{start_of_notes}`) mostra la **palette delle note** e modifica quel blocco (§2.12c); un accordo o una battuta di accordi la **palette degli accordi** (sotto); un **accordo sopra una nota** (gli accordi scritti dentro un blocco di note, `[C]E4`: il layout li registra come `notechord` in `DisplayList.hits`, con il gambo su cui stanno) **la stessa palette degli accordi** (una sola, dalla 0.68: *Modifica*, *Accordo*, *Qualità*, *Durata*, *Segni*; dalla 0.68.1 la *Qualità* è una **tendina** (`chord_editor.QUALITIES`): maggiore, minore, diminuito, aumentato, 7, m7, maj7, dim7, m7(♭5), sus4, sus2, 7sus4, 6, m6, 9, m9, maj9, 11, m11, maj11, 13, m13, maj13, add9, 6/9, 5, 7(♭5), 7(♭9), 7(♯9), scritte nel `.chs` come `m7b5`, `6/9`, `7#9`…; mostra la qualità dell'accordo scelto, vuota con la qualità scritta come suggerimento se non è fra queste), che lì agisce sull'accordo della nota: ← → passano da una nota all'altra, ⌫ toglie l'accordo, + / − Battuta agiscono sul blocco di note, radici, ♯ ♭ e qualità cambiano il nome (tengono qualità e basso); l'interruttore **/ Basso** (acceso/spento, accanto a ♭, dalla 0.68.1), su righe e note: da acceso una radice diventa il basso dell'accordo scelto (`C` + E → `C/E`), ♯ ♭ alterano il basso, ⌫ lo toglie (`chord_editor.with_bass`, `bass_accidental`), parentesi, corona e rombo i suoi segni; ciò che sopra una nota non ha senso (Duplica, ritornelli, simboli, N.C., durate, anticipo, legatura) è **disattivato** (`ChordDialog.row_only`); su un simbolo scelto ♯ ♭ e qualità sono disattivati (`name_only`). Il campo dell'**annotazione** scrive `[C "1°"]` (senza nome resta l'annotazione da sola). Radice, qualità e ♯ ♭ cambiano solo il nome: anticipi, parentesi, legatura, parole e annotazione restano (`visual_editor.chord_parts`); tasti `A`–`G`, ⌫, ← →, Esc torna alla palette delle note. **Spazio** sulle note (il tasto; nella palette dell'accordo della nota il primo gruppo è *Modifica*, con gli stessi pulsanti della palette delle note: ← → ⌫ (qui toglie l'accordo) + Battuta − Battuta) va alla **nota seguente** con il suo accordo da scegliere, come Spazio fa posto a un accordo fra gli accordi: se non ne ha, una cornice vuota sulla linea degli accordi, e nulla si scrive finché una radice non lo riempie (`VisualDialog.next_note_chord`). Durate, segni e battute qui non ci sono: l'accordo sta sulla sua nota. Nella palette degli accordi i **simboli** (accanto alle radici: spazio `_`, `/` e `%` in un brano v2, solo `%` in un v1) e **N.C.** inseriscono un elemento come un accordo, con la durata scelta; con un simbolo o uno stop scelti, una radice (pulsante o `A`–`G`) lo **sostituisce** con l'accordo, mantenendone la durata. Il pulsante dei colpi c'è solo nei brani v1. **Sotto le tre palette gli stessi due campi**, **Sillaba** e **Annotazione**, per ciò che è scelto: un accordo di una riga (testo dopo di lui, annotazione) o una nota (la sua sillaba `w:`, l'annotazione del suo accordo); gli accordi si scelgono con la palette (fino al campo *Accordo*, tolto). **Una nota scelta senza accordo** ha sopra un **riquadro vuoto** (anche nella palette delle note, più tenue: `VisualDialog.empty_frame`): toccandolo si passa alla palette del suo accordo, come toccando un accordo che c'è; vale anche per una nota con la sola annotazione. La X dentro i campi è un'icona piccola al centro del campo (`suffix_icon`, `field_action`), sulla linea del testo. La finestra si apre sulle note se il cursore era dentro un blocco di note, altrimenti sugli accordi, alla battuta del cursore. Le due palette sono i pannelli di `NoteDialog` e `ChordDialog`, ospitati: la finestra tiene lo spartito, la riga di stato, le pagine, **Annulla / Ripristina** e *Applica*. La finestra è **larga quanto lo schermo** (dalla 0.68.1, margini di 16 px, `DIALOG_INSET`): su desktop e tablet in orizzontale i gruppi della palette e i campi *Sillaba* e *Annotazione* scorrono in **un'unica fila che va a capo** (`VisualDialog.bottom`, `show_palettes`), accanto l'uno all'altro, e la riga dello stato mostra il **suggerimento** (*Tocca un accordo per modificare gli accordi…*) e solo ciò che c'è da dire al suo posto (battuta incompleta o troppo piena, accordo della nota, modalità Accordo o Gruppo, un errore), non più la battuta del cursore (*Battuta 1 di 12*); l'aiuto dei campi è il suggerimento di un'icona ⓘ: così la finestra non deve scorrere in verticale. Lo stato è **il testo della sezione**: passando dagli accordi alle note (o il contrario) il pannello lasciato si scrive nel testo e quello nuovo si rilegge da lì; ogni modifica è un passo di annulla sul testo, quindi *Annulla* torna indietro attraverso accordi e note (e rilegge il modello attivo). Un blocco di note toccato e lasciato senza cambiarlo resta scritto com'era. *Applica* riscrive la sezione nel `.chs` in un passo di annulla; i menu MIDI del titolo si vedono solo sulle note. Un blocco di note **fuori da ogni sezione** ha ancora il pulsante **Note** e la sua finestra (`NoteDialog` da solo). Fino alla 0.67 c'erano due finestre separate, *Accordi* e *Note*. **Le frecce muovono sempre la selezione dello spartito** (non il fuoco fra i pulsanti, la directional focus di Flutter): i pulsanti delle palette e la × dei campi non prendono il fuoco (niente *ink*), la finestra è avvolta in un `KeyboardListener` che ha il fuoco (all'apertura, toccando lo spartito, dopo Invio in un campo) e lo riprende se una freccia lo ha spostato (`VisualDialog.hold_keys`); un campo riceve le frecce solo mentre ci si scrive. Cambiando pagina (*‹ ›*, Pag↑/Pag↓) la scelta va alla prima battuta della nuova pagina, con la sua palette: lo spartito segue il cursore, quindi resta lì. **Sillabe una dopo l'altra** (dalla 0.68.1, come gli accordi): un tocco su una sillaba dello spartito (zona `lyric` di `DisplayList.hits`, sotto le note o sotto gli accordi di una riga) sceglie la sua nota o il suo accordo e porta il cursore nel campo *Sillaba*, con il testo selezionato; lì **Spazio** e **→** scrivono la sillaba e scelgono la nota seguente (le pause si saltano; si prosegue dalle note agli accordi, ai blocchi seguenti e sulla pagina dopo), **←** la precedente, **Esc** torna allo spartito; uno Spazio da solo lascia la sillaba com'è (`VisualDialog.next_syllable`, `type_syllable`). Anche cliccare nel campo *Sillaba* lo accende. Come per l'accordo sopra una nota, la sillaba della scelta si vede sullo spartito (`draw_lyric_frame`): mentre la si scrive il suo posto è **pieno** (azzurro); una nota (o un accordo di una riga) senza sillaba ha un **riquadro vuoto** dove andrebbe (sulla linea delle sillabe: sotto il rigo per le note, sopra per gli accordi), grigio e blu mentre la si scrive, che toccato fa scrivere la sillaba. Le frecce **← →** (tastiera, pulsanti ← → delle due palette e comandi MIDI *sinistra/destra*; dalla 0.68.1, `VisualDialog.go_left` / `go_right`) scorrono **tutte le battute della sezione in ordine**: dalla fine di una battuta all'inizio della seguente (e dall'inizio alla fine della precedente), anche passando da una riga di accordi a un blocco di note e viceversa (la palette cambia da sola, `enter_bar`) e quindi sulla pagina dopo o prima; si fermano alla prima e all'ultima battuta della sezione. Esempio: `accordi_e_note` (righe di sigle e un blocco di note con accordi, sillabe e annotazioni nella stessa sezione).
  La palette (accordi o note, con i campi) è **centrata** sotto lo spartito (dalla 0.110.2; prima allineata a sinistra).
- **Palette degli accordi** dell'editor visuale (dalla 0.57, modulo `chords_edit.py` (solo libreria standard), pannello `src/chord_editor.py`): fino alla 0.67 una finestra a sé, il pulsante **Accordi**. **Mai nella vista Testo** (dalla 0.67: `{view: lyrics}` o la vista provata in *Aspetto*; `App.show_visual_editors`, ricalcolato a ogni ridisegno): né *Accordi* né *Note*, e le scorciatoie danno un messaggio che invita a tornare alla vista Spartito. La finestra disegna **la sezione** in grande (`layout.FragmentLayout`, griglia del brano) con, in alto a destra, **Annulla / Ripristina** (anche ⌘Z, ⌘⇧Z / Ctrl+Y); nessun testo sopra lo spartito, a pagine di 8 battute come nell'editor delle note.
  - **Modello**: ogni riga di battute della sezione è una sequenza di elementi nell'ordine del sorgente: accordi (con il testo cantato che li segue), testo prima del primo accordo, direttive in linea (`{volta}`, `{segno}`, `{fine}`, `{key}`…), più le stanghette fra le battute, divise esattamente come fa il parser. Gli accordi conservano nome, durata scritta, segni e annotazione (§2.4b). Le altre righe della sezione (commenti, direttive su riga propria, blocchi di note, `{musicxml}`, `{text}`) **restano com'erano**, e così le righe non toccate: si riscrivono **solo le righe modificate**. Test: tutte le righe di tutti gli esempi, rilette e riscritte, danno lo stesso brano (battute, accordi, durate, segni, testo, ritornelli, volte, avvisi).
  - **Righe senza stanghette** (§2.6): si mostrano come sono; alla prima modifica la riga si riscrive con le stanghette, con le battute che ne dà il parser (un accordo che attraversa la stanghetta diventa `[%:n]` nella battuta dopo). Una riga con direttive in linea senza stanghette, o con una direttiva di sezione, resta **bloccata**: si vede ma si modifica come testo. Le battute di note e MusicXML sono grigie e non si modificano qui (per le note c'è l'editor delle note, §2.12c).
  - **Corrispondenza** fra disegno e modello: il parser segna su ogni battuta la riga del sorgente che l'ha creata (`Bar.line`); il layout registra il riquadro di ogni accordo (`DisplayList.hits`, tipo `chord`, indice dell'evento nella battuta). Una riga il cui numero di battute non torna con quello del parser viene bloccata invece di essere riscritta da un modello sbagliato.
  - **Comandi**: clic su un accordo (o su una battuta: cursore prima dell'accordo alla destra del clic); i tasti della **Tastiera** (dalla 0.75: `Z` `X` `C` `V` `B` `N` `M` / `S` `D` `G` `H` `J` e i pulsanti disposti come un'ottava di pianoforte, come nelle note §2.12c; prima `A`–`G` e i pulsanti C–B con ♯ ♭) **agiscono sull'elemento scelto** (dalla 0.68, brani v2): un accordo prende la nuova radice e tiene qualità, basso e durata, uno spazio, un simbolo o uno stop diventa un accordo; per un **accordo nuovo** prima **Spazio** (pulsante `_` o barra spaziatrice: un `[_]` dopo il cursore, già scelto), poi la radice; senza nulla di scelto, o in un brano v1, la radice aggiunge un accordo dopo il cursore e porta al campo del nome (`m7`, `/E`, Invio); `1`–`9` durata in movimenti dell'unità del metro, `0` automatica (parti uguali, §2.5); `←` `→` `Home` `End`, `⌫` / `Canc` cancellano l'accordo (il suo testo resta nella battuta), Invio battuta nuova (vuota: continuazione), ⌘Z annulla. Palette: radici, ♯/♭ sulla radice, `/` (stop) e `%`, qualità comuni (radice e basso restano), durate Auto · ½ · 1 · 1½ · 2 · 3 · 4, segni (opzionale, anticipo, legatura, barre ritmiche, corona, rombo), + Battuta, Duplica, − Battuta, `|:` `:|` `||` sulla battuta del cursore. Campi per nome, annotazione e testo dell'accordo scelto, con la **X** che li cancella (quella del nome cancella l'accordo). Le battute con durate scritte che superano la battuta sono arancio; *Applica* riscrive le righe come **un passo di annulla**. Dalla 0.75 la **palette degli accordi** è come quella delle note (§2.12c): griglia senza buchi (`palette_grid`) con a sinistra la **Tastiera** (i tasti danno la radice, o il basso con **Basso** acceso, scritta secondo la tonalità come le note, `piano_root`: in Do A♯, in Fa B♭; accanto **↑ ↓**, anche ⇧↑ ⇧↓, trasportano l'accordo scelto di un semitono, radice e basso, `transpose_name`, e **♯/♭** scrive la radice, o il basso con Basso acceso, con l'altro nome, `enharmonic`), sotto **Simboli** (`_` `/` `%` N.C.) e **Segni**; a destra *Modifica* (comune alle due palette), *Qualità* e *Durata* (in quest'ordine dalla 0.75.1), sotto i campi. ⌫ all'inizio di una battuta senza accordi la toglie e ⇧Invio aggiunge una battuta prima (`Editor.add_bar_before`; un `|:` sulla battuta del cursore resta prima della battuta nuova, che entra nel ritornello: una battuta vuota non può stare subito prima di un `|:`).
  - **Da fare**: provarla su iPad/Android (touch, tastiera esterna), volte e segni dalla palette, spostare accordi fra battute, più sezioni insieme.
  - **Blocchi**: *Intestazione* (titolo, sottotitolo, artista, compositore, tonalità, tempo, BPM, capotasto, tag; riempita con i valori del brano), *Sezione* (tipo, anche personalizzato, nome mostrato, battute, contenuto: battute vuote, accordi d'esempio, accordi e testo d'esempio), *Accordo* (nota, alterazione, tipo, basso, durata, opzionale, anticipo, legatura, barre ritmiche, corona, rombo, annotazione; §2.4, §2.4b), *Ripetizione* (battute, nessuna volta o 1ª e 2ª / 1ª, 2ª e 3ª con le battute per volta, ripetizioni `xN`; §2.7), *Tonalità e tempo* (§2.8), *Segni* (Segno, Coda, To Coda, Fine, D.C./D.S. al Fine/al Coda; §2.8b), *Testo* (`{text}`), *Richiamo* (sezione fra quelle scritte prima del cursore, quante volte, intera / senza ritornelli / solo il box, dritto a una volta fra quelle che la sezione ha, altro nome, nota; §2.9), *Note* (blocco `{start_of_notes}` con battute di pause intere o una melodia d'esempio, con il testo `w:` facoltativo; §2.12b), *Impaginazione* (a capo `{br}`, battute per riga, larghezza delle battute, notazione, posizione della mano; spazio fra le righe nell'intestazione), *Chitarra* (accordatura, capotasto, notazione del brano, nell'intestazione).
  - **Dove va** ogni blocco: *nel punto del cursore* (accordo, segni, a capo; con uno spazio dove tocca altro testo; su una riga di sole direttive va su una riga propria); *su una riga nuova* al cursore (dopo la riga del cursore se è a metà); *dentro una sezione* (ripetizione, testo, note: fuori da una sezione il blocco viene avvolto in una nuova Strofa; dentro un blocco di note va dopo la sua fine); *fra le sezioni* (sezione, richiamo: con il cursore dentro una sezione va dopo la sua chiusura, con una riga vuota prima e dopo); *nell'intestazione* (intestazione, chitarra, spazio fra le righe: le righe che ci sono si aggiornano al loro posto, un campo vuoto toglie la sua riga, quelle nuove vanno dopo le ultime direttive d'intestazione; un `{key}` dopo la musica è un cambio e non si tocca). Un cursore nell'intestazione vale come se fosse all'inizio della prima sezione.
  - **Quando non si può**: i blocchi nel punto del cursore vogliono il cursore dentro una sezione (i segni e l'a capo non dentro un blocco di note); Segno e Coda vogliono una battuta dopo il cursore, gli altri segni una battuta prima; il richiamo vuole almeno una sezione prima del cursore. La finestra lo dice in arancione e *Inserisci* è disattivato.
  - **Contenuto d'esempio** (dove ha senso: sezione, ripetizione, note): resta **attivo**, così l'anteprima lo mostra, ma è racchiuso fra due commenti, `# ▼ ESEMPIO: sostituisci con il contenuto reale` e `# ▲ fine dell'esempio`, nella lingua dell'app. Gli accordi sono nella **tonalità in vigore al cursore** (I vi ii7 V7 in maggiore, i VI iv V7 in minore, con i nomi giusti: in Si♭ `Bb Gm Cm7 F7`); le note d'esempio sono gli arpeggi di quegli accordi con le alterazioni sempre scritte (§2.12b), una nota per movimento del metro in vigore (in 6/8 sei crome); il testo d'esempio dice dove va il testo.
  - I testi scritti nei campi (titolo, nome, annotazione, testo…) sono protetti come in §2.1 (`\|`, `\{`…) e riletti senza le barre quando la finestra si riempie con i valori del brano. Le scelte che dipendono da altre si aggiornano (le volte di un richiamo seguono la sezione scelta). Finestra larga fino a 484 px, campi su due colonne, una sul telefono.
  - Test: ogni blocco, con ogni valore di ogni scelta e ogni interruttore, in cinque tonalità e metri e in sette posizioni del cursore, dà un brano **senza warning** (tranne le durate scelte per un accordo, che possono non stare nella battuta: lo dice il parser); posizioni d'inserimento, intestazione aggiornata al suo posto, sintassi di accordo e richiamo, scale e accordi d'esempio, etichette in tutte le lingue.
- **Completamento delle direttive**: digitando `{` compare un elenco delle direttive vicino al cursore, filtrato dalle lettere scritte dopo la graffa (prima quelle che iniziano con le lettere, poi quelle che le contengono), con una breve descrizione. Dentro una sezione aperta il primo suggerimento è il suo `end_of_…`. **Invio** o **Tab** inseriscono il suggerimento evidenziato, **↑/↓** lo cambiano, **Esc** chiude, un tocco ne sceglie uno. Il testo inserito chiude la graffa e seleziona il valore da scrivere (`{time: 4/4}` con `4/4` selezionato). **Solo il tag** (dalla 0.106.2; dalla 0.67 alla 0.106.1 i `start_of_…` scrivevano il blocco intero del menu *Inserisci*): ogni suggerimento scrive solo quel tag, di apertura (`{start_of_chorus: Ritornello}` con l'etichetta selezionata, `{start_of_notes}`, `{start_of_midi}`) o di chiusura, nel punto in cui lo si scrive; i blocchi interi vengono dal menu *Inserisci*. **L'elenco segue il cursore**: se il cursore si sposta mentre è aperto (un tocco, ← →) e resta nel nome di una direttiva, l'elenco si ricalcola lì, così la scelta scrive sempre dove sta il cursore; fuori da un nome si chiude. Se il nome è già seguito da `:` o `}` si completa solo il nome. Il cursore si mette **dopo** aver ridato il fuoco al campo (prenderlo lo porta in fondo), e il Tab o l'Invio che ha scelto il suggerimento, se arriva al campo dopo, non lo annulla. **A mano** (dalla 0.94, `syntax.manual_context`, `main.App.complete_by_hand`): **Ctrl+Spazio** (su ogni sistema, come negli editor di codice; anche ⌘+Spazio se macOS non lo usa per Spotlight) apre l'elenco quando non è comparso da solo o è stato chiuso: nel nome di una direttiva così com'è, su una riga vuota o dopo l'inizio di un nome a inizio riga (`tem`) scrive prima la `{`; altrove (accordi, testo, valore di una direttiva) un avviso dice dove funziona. Lo spazio che il campo scriverebbe con il tasto viene tolto.

- **Parti modificate** (modulo `edits.py`, `changes` e `mark`): quello che è diverso dal testo **all'apertura o all'ultimo salvataggio** ha uno sfondo verde: verde scuro sulla parte non toccata di una riga cambiata, verde più acceso sui caratteri scritti o sostituiti (righe nuove comprese). Il confronto è per righe (`difflib`) e, dentro le righe cambiate, per caratteri; le righe solo cancellate non si possono mostrare (si recuperano con *Annulla*). Lo sfondo **sparisce al salvataggio** (anche *Salva con nome*), compresi i `{created}`/`{modified}` scritti dall'app; un brano nuovo o importato parte senza sfondo dal testo con cui si apre. Vale anche per le modifiche fatte dall'app (completamento, *Converti in note*, *Aggiorna al formato*). Tecnica: lo sfondo è sugli stessi pezzi colorati dell'evidenziazione, sotto il campo di testo trasparente.
- **Annulla / Ripristina** passo per passo (`edits.History`), con i pulsanti ↶ ↷ nella barra in alto (visibili con l'editor aperto, disattivati quando non c'è nulla da annullare o ripristinare) e da tastiera **⌘Z / Ctrl+Z** e **⌘⇧Z / Ctrl+⇧Z / Ctrl+Y**. Un passo è **una parola** scritta (lo spazio che segue una parola ne apre un altro), una serie di cancellazioni consecutive, un a capo, oppure una modifica dell'app (completamento, conversione, aggiornamento del formato); una pausa di più di 1 s o uno spostamento del cursore cominciano un passo nuovo. Annullare riporta il testo e il cursore dove la modifica era cominciata; una modifica nuova dopo un annullamento cancella i passi da ripristinare. Fino a 500 passi per brano, finché resta aperto; dopo il salvataggio si può ancora annullare (il testo torna diverso dal salvato e riprende lo sfondo). Il campo di testo ha anche un suo annulla interno (nella versione web ⌘Z arriva solo a lui): una modifica che riporta esattamente il testo di prima dell'ultimo passo è riconosciuta come quell'annullamento (`History.observe`), così le due cronologie non si contraddicono; quando il tasto arriva all'app, vale il suo annulla e quello del campo viene scartato. Una nuova versione arrivata dalla sincronizzazione azzera la cronologia.
- L'anteprima si ridisegna **dal vivo**, 0,35 s dopo l'ultima modifica; parser e impaginazione girano fuori dal thread dell'interfaccia. Se il motore va in errore su un sorgente a metà, resta l'ultima anteprima valida con il messaggio d'errore sopra.
- **Numeri di riga** (dalla 0.66) in una colonna a sinistra del sorgente, che scorre con lui: ogni numero sta sulla prima riga visiva della sua riga (una riga lunga va a capo, `syntax.rows_per_line`, lo stesso calcolo di `caret_row_col`), quello della riga del cursore più chiaro; la colonna si allarga con le cifre.
- I **warning** del parser compaiono sotto l'editor; toccandone uno si seleziona la riga corrispondente e il sorgente **scorre fino a mostrarla**, a un terzo dall'alto (`reveal_line`).
- Il titolo in alto è quello del brano, preceduto, se ci sono **modifiche non salvate**, dall'icona Lucide *square-pen* (un foglio con la penna) nel verde del pulsante *Salva*, ripetuta dopo il nome nella tab del file (dalla 0.67.1; prima un `●`); sotto l'editor: percorso del file, numero di righe, stato.
- **Salva** (anche ⌘S / Ctrl+S) riscrive il file. Il pulsante è **disattivato** finché non c'è nulla da salvare e si **attiva diventando verde** (icona piena) appena si modifica il brano (lo stesso stato del "●" davanti al titolo); senza modifiche anche ⌘S non fa nulla. Un brano senza file (importato, nuovo) ha già qualcosa da salvare; **Salva con nome** ne crea uno nuovo. Per un brano della libreria (o un brano nuovo) chiede solo il **nome del file** in un dialogo dell'app e salva nella **stessa cartella** del brano (o nella cartella aperta, indicata sotto il nome come nel percorso della libreria: "In: Google Drive › Jazz"; lo stesso in *Nuovo brano* e *Nuova cartella*, mai il nome tecnico della copia locale, `library`), senza mai sovrascrivere (`library.new_song_path`: "Nome 2.chs"…): il nuovo file è subito nella libreria e i MusicXML citati con percorsi relativi restano validi. Il pulsante *Altra posizione…* apre il dialogo di sistema per salvare altrove; è l'unica via per i brani aperti da fuori la libreria. Motivo: con la libreria sincronizzata la cartella dei brani è la copia locale nei dati dell'app, che il dialogo di sistema (macOS) non apre in modo affidabile: il file finiva in un'altra cartella e non compariva nella libreria. Esempi e brani importati non hanno un file: *Salva* chiede dove salvarli.
- **Elimina brano** (ultima voce del menu **⋮** della barra in alto, in **rosso** e separata dalle altre; solo per i brani che hanno un file) elimina il `.chs` **e i MusicXML che cita** (letti dal brano salvato). Prima chiede conferma con un dialogo che mostra l'**elenco** dei file che verranno eliminati (percorsi relativi alla cartella del brano) e, sotto *Restano:*, i MusicXML citati che non vengono toccati, con il motivo: usati anche da un altro brano della libreria (elencato), fuori dalla libreria, non trovati. Seguono cosa succede dopo (vedi sotto) e l'avviso se ci sono modifiche non salvate; il pulsante *Elimina* è rosso. Con la libreria **sincronizzata** i file vanno nel cestino della sincronizzazione (`…/trash/AAAA-MM-GG/<percorso>`, come i file cancellati dalla sincronizzazione, senza sovrascrivere) e la sincronizzazione che parte subito dopo porta la cancellazione al remoto (cestino di Drive o cancellazione nella cartella) e da lì agli altri dispositivi (nei loro cestini); altrimenti i file sono cancellati definitivamente. Poi si torna alla libreria. Eccezione: eliminare gli **ultimi** file sincronizzati lascia il remoto vuoto, che per sicurezza non è una cancellazione (vedi *Remoto vuoto o ricreato*, §8.3b): gli altri dispositivi li ricaricano. Funzioni `library.delete_plan` (cosa si elimina e cosa resta) e `library.delete_song`.
- Tornando alla libreria, aprendo un altro brano o chiudendo la finestra (desktop) con modifiche non salvate, l'app chiede *Salva / Non salvare / Annulla*.
- **La finestra si ricorda** (desktop, dalla 0.110, `Settings.window`, `main.App.restore_window` / `remember_window`):
  dimensione, posizione e finestra ingrandita si salvano quando cambiano (dopo un attimo di pausa) e si ritrovano
  all'avvio. Lo schermo intero e la finestra ridotta a icona non si salvano; una finestra salvata più piccola di
  480×360 non si ripristina.
- **Barra in alto dell'editor** (dalla 0.54): ← libreria, titolo, poi ↶ ↷ (solo in modifica), **matita / libro aperto**, **schermo intero**, **Salva**, il menu **Esporta e condividi** (icona della condivisione: *Esporta PDF*, *Esporta in MusicXML* (§9f), *Esporta sorgente .chs* (dalla 0.101.3, `main.App.export_chs`: il testo dell'editor così com'è, non trasposto; salvato su desktop, condiviso su iPad, iPhone e Android); su iPad, iPhone e Android anche *Condividi PDF*; *Brano con MusicXML (.zip)*) e il menu **⋮** *Altre azioni* (*Salva con nome*, poi *Elimina brano*). In modalità vista sono 5 icone, così la barra sta anche su un telefono.
- **Barra sopra lo spartito**: sempre in vista la **trasposizione** (− 0 +) e a destra il pulsante **Aspetto**, che apre e chiude sotto di essa le altre opzioni del brano (`src/look_panel.py`), in **tre schede**: *Pagina* (vista, stile, font, battute, colonne, pagine), *Accordi e note* (accordi mostrati o nascosti, sigle, nomi, sezioni, notazione, voicing), *Dimensioni* (i cinque − 100% +). **Tutte le opzioni si comportano allo stesso modo** (dalla 0.66, `look_panel.py`): ognuna è una direttiva dell'intestazione con lo stesso nome (`view`, `theme`, `font`, `bar_width`, `columns`, `page_fit`, `chords`, `chord_symbols`, `note_names`, `label_colors`, `notation`, `voicings`, `staff_size`… `row_spacing`, §2.2), e lo spartito mostra le **impostazioni** dell'app, sopra di loro le **direttive del brano**, sopra queste la **prova** del pannello (`App.trial`, che `App.build` mette sopra `song.meta`; la notazione anche sopra quella delle sezioni, `notation_force`). Cambiare un'opzione è sempre una prova solo per la vista corrente; sceglierne di nuovo il valore del brano la toglie dalla prova. Sotto le schede c'è **un solo** *Salva nel brano* (attivo solo con qualcosa in prova, e allora **rosso** con testo bianco, dalla 0.103.3, perché non sfugga), che scrive **tutte** le modifiche nell'intestazione come un passo di annulla (i valori predefiniti — Spartito, una colonna, pagine Normali, accordi mostrati, 100%, spazio normale — tolgono la direttiva), con *Annulla prova* e la frase che dice quante modifiche sono in prova; le schede con modifiche hanno un punto (*Pagina •*), le dimensioni cambiate sono in blu. Aprendo un altro brano la prova si perde. Ogni opzione è un **riquadro come i gruppi della palette dell'editor visuale** (dalla 0.72.3, `note_editor.tool_group` e `tool`): il nome in piccolo maiuscolo sopra, sotto i suoi pulsanti (quello in uso evidenziato in blu, come la durata scelta nella palette) o il − 100% +; ogni riquadro è largo quanto il suo contenuto e i riquadri si affiancano finché c'è spazio (in orizzontale su iPad una scheda sta in una riga), andando a capo sul telefono. Il pannello parte chiuso (su iPad le opzioni occupavano due o tre righe) e resta come lo si lascia finché l'app è aperta.
- **Vista e modifica.** Un brano si apre in modalità **vista**: solo lo spartito a tutta larghezza, con la barra sopra. Nella barra in alto la **matita** apre l'editor accanto all'anteprima (modalità **modifica**); al suo posto compare il **libro aperto**, che lo richiude. Dalla 0.121.3 **ogni** brano si apre **chiuso**: niente editor e linguette *Note* e *Aspetto* chiuse, anche se erano aperte sul brano di prima e anche per *Nuovo brano* e i brani importati (prima aprivano in modifica); si aprono a mano (`main.App.open_text`). Una nota a penna o dei tratti a mano in sospeso nella palette *Note* si salvano nel brano di prima. Un clic su un warning apre l'editor alla riga giusta.
- **Schermo intero** (icona con i quattro angoli nella barra in alto; uso sul palco): restano solo le pagine, senza barra in alto, opzioni ed editor; su desktop anche la finestra va a schermo intero. Per uscire c'è sempre il pulsante **"Esci da schermo intero"** in alto a destra, e il tasto **Esc**; tornare alla libreria o aprire l'editor da un warning esce comunque. Frecce, Pagina su/giù, spazio e pedaliera continuano a girare le pagine. **Modalità e adattamento** (dalla 0.68.1, `src/full_view.py`; *Impostazioni* `page_turn` e `full_fit`, scelti anche dalla barra in alto a destra dello schermo intero, che li salva): due modalità, ognuna con due adattamenti, **Pagina intera** (`page`: una pagina in una schermata, aree di sistema escluse) e **Larghezza** (`width`: la pagina larga quanto lo schermo). Finestra e app restano allineate (dalla 0.91.3, `on_window_event`): se il sistema fa uscire la finestra dallo schermo intero da solo (Esc su macOS, il pulsante verde, ⌃⌘F) l'app esce anche lei e tornano barre ed editor; se subito dopo che l'app ne è uscita il sistema la rimette a schermo intero (Esc gestito da entrambi), la finestra torna normale.
  - **Pagina** (`single`): si gira con frecce, Pagina su/giù, spazio, pedaliera, i bottoni **‹ ›** e un tocco o clic (**metà alta** dello schermo indietro, **metà bassa** avanti); **niente scorrimento** (il visualizzatore non si trascina) **né zoom**. *Pagina intera*: una pagina alla volta, ferma; dalla 0.79 la pagina si mostra **fino al contenuto più basso** (l'ultima sezione), senza lo spazio vuoto sopra il piè di pagina né il piè di pagina (`DisplayList.bottoms`, il punto più basso di ogni pagina prima del suo piè di pagina, e `DisplayList.used_height`, 14 punti sotto il più basso di tutte le pagine: la stessa scala per tutte), quindi un brano corto si vede più grande; una pagina senza piè di pagina (vista Accordi) resta intera. *Larghezza*: avanti e indietro vanno di **porzione** in porzione (`full_portions`): una porzione è alta una schermata e finisce subito dopo l'ultima riga di battute che ci sta intera (una riga è l'insieme delle zone di `DisplayList.hits` delle sue battute: rigo, sigle, sillabe, note; il taglio cade 9 punti sotto, per la coda della chiave e il testo), pagina dopo pagina; una riga più alta dello schermo, o una pagina senza righe (vista Testo), si taglia dove serve. Passando da *Pagina intera* a *Larghezza* si parte dall'inizio della pagina che si guardava. 
  - **Continua** (`scroll`, predefinita): le pagine una sotto l'altra, da **scorrere** trascinando con il dito o il mouse, o con rotellina e trackpad; il tocco non gira la pagina. *Pagina intera* e *Larghezza* sono il punto di partenza dello **zoom − % +** (dal 100%, la pagina intera, al 300%; le pagine si ridisegnano alla nuova misura, quindi restano nitide, attorno a ciò che era al centro): finché la pagina non è più larga dello schermo si scorre **solo in verticale**, poi **in tutte le direzioni**. Tasti e pedaliera vanno alla pagina dopo con la pagina intera, altrimenti avanzano di quasi una schermata (così non si salta nessuna riga). Toccando la percentuale si torna alla pagina intera. Ogni ingresso riparte dall'adattamento scelto; una pagina più alta dello schermo si mostra dal suo inizio (non dal centro).
  - **Dal vivo** nelle setlist (dalla 0.68.1) valgono **le stesse modalità, gli stessi adattamenti e lo stesso zoom**, scelti nella striscia in alto (che sta sopra lo spartito, non sopra la musica, quindi non è semitrasparente): per pagina, oltre l'ultima pagina o porzione si passa al brano dopo; continua, tasti e pedaliera finiscono il brano (pagina dopo pagina o schermata dopo schermata) e poi passano al brano dopo; lo zoom resta da un brano all'altro. Fino alla 0.68.0 dal vivo era sempre per pagina intera.
  - L'area è quella misurata da Flet (`on_size_change`), non la finestra. La posizione la dice il client (`get_transform`); un client che non conosce quella chiamata la fa tenere all'app. I bottoni **‹ ›** sono **disattivati quando da quella parte non c'è altro**. La barra in alto a destra (‹ ›, modalità, adattamento, zoom e, dalla 0.72.4, l'uscita come **sola icona** tonda, con il suggerimento *Esci da schermo intero (Esc)*) è **semitrasparente** sopra la musica (opacità 40% dalla 0.106.1, prima 25%) e torna piena con il mouse sopra; al tocco funziona come sempre. Lo stesso vale per il bottone delle segnalazioni, in schermo intero. Barra e bottone delle segnalazioni stanno **dentro le barre di sistema** (dalla 0.72.1, `App.place_overlays` con i margini di `page.media.padding`, aggiornati a ogni rotazione: barra di stato sopra, barra di navigazione sotto, rientranze ai lati); su uno schermo più stretto di circa 660 punti (un telefono in verticale) la barra occupa tutta la larghezza e **va a capo**, allineata a destra, invece di uscire a sinistra. Entrando e uscendo si resta sulla stessa pagina. Due dita non ingrandiscono mai (fino alla 0.65.0 sì: difficile da avviare e confuso con lo scorrimento). Fino alla 0.68.0 *Singola pagina* valeva solo al 100% e lo zoom c'era in entrambe le modalità.
- Con il cursore nell'editor frecce e spazio servono al testo; il cambio pagina da tastiera e pedaliera funziona quando l'editor non ha il fuoco.

| Funzione | Stato |
|---|---|
| Libreria da una cartella con sottocartelle: navigazione, ricerca, nuovo brano | ✅ |
| Vista a card (titolo, artista, tonalità, tempo, BPM, tag), ricerca per artista e `#tag`, ordinamento, indice dei brani | ✅ |
| Editor del sorgente con anteprima dal vivo, salvataggio, avviso per modifiche non salvate | ✅ |
| Visualizzazione delle pagine a tutta larghezza, scorrimento verticale | ✅ |
| Esempi inclusi come cartella dei brani predefinita, apertura di un `.chs` dal dispositivo | ✅ |
| Impostazioni: cartella dei brani, cartella dei PDF, formato, griglia/riempi, sigle, colori per sezione | ✅ |
| Editor scuro con evidenziazione della sintassi e completamento delle direttive dopo `{` | ✅ |
| Trasposizione −/+ dal vivo | ✅ |
| Tema Fake Book / Clean, griglia `uniform` / `fit`, simboli jazz, colori per sezione | ✅ |
| Avvisi del parser mostrati sopra lo spartito | ✅ |
| Cambio pagina da tastiera e **pedaliera Bluetooth** (Pagina giù/su, frecce, spazio) | ✅ (da provare con la pedaliera reale) |
| Esportazione PDF identica allo schermo | ✅ |
| Vista classica, richiami compatti, mappa del brano, setlist, autoscroll, nell'editor: completamento dei valori (tonalità, sezioni per `ref`), annulla/ripeti oltre a quello del campo di testo, rinomina/sposta/elimina brani | ⏳ prossimi passi |

### 8.2b Comandi MIDI (invio)

- **Cambio pagina da MIDI** (dalla 0.69, `src/midi_turn.py`, mixin `MidiTurn` di `main.App`): in *Impostazioni › MIDI ›
  Cambio pagina* si sceglie un **dispositivo d'ingresso** (`Settings.turn_input`; *Nessun dispositivo* predefinito; quello
  scelto e non collegato appare come «(non collegato)») e, con **Impara**, l'evento MIDI di **Indietro** e di **Avanti**
  (`Settings.turn_events`, `"back"` / `"on"` → chiave di `midi_in.Event`): si tocca *Impara* e si preme il pedale, il pad o il
  pulsante; il primo evento che arriva è suo (un controller vale con il suo valore, quindi il rilascio a 0 non conta), e lo
  stesso evento non fa due cose (`assign_turn`); la ✕ lo toglie. Un evento imparato fa **quello che fanno le frecce**
  (`turn_page`): in vista, nello schermo intero secondo la sua modalità (pagina o porzione per *Pagina*, pagina o schermata
  per *Continua*) e dal vivo nelle setlist (oltre la fine, il brano dopo); agisce solo con un brano sullo schermo e nessuna
  finestra di editor aperta. L'ascolto (`midi_in.listen`) si apre all'avvio e quando cambia il dispositivo, e si chiude
  mentre sono aperti l'editor visuale, quello delle note o la finestra di un mapping, che ascoltano la loro tastiera
  (alcuni sistemi danno un dispositivo a un solo ascolto). Gli eventi arrivano in un altro thread e passano all'app con
  `page.run_task`.

- **Impostazioni › MIDI**: *Dispositivo di output predefinito* elenca le uscite MIDI collegate adesso (più quella scelta, se
  non è collegata: «(non collegato)»), con *Nessuno (non inviare)* come predefinito e un pulsante per aggiornare
  l'elenco; riceve i messaggi dei brani fuori da `port`. Si ricorda il nome della porta (`Settings.midi_port`), così
  la scelta vale anche dopo aver ricollegato lo strumento.
- **Nomi delle porte** (`Settings.midi_aliases`, nome → porta reale, propri di ogni dispositivo come tutte le
  impostazioni): righe con *Nome*, *Porta* (anche *Nessuna porta*) e un pulsante per toglierle, più *Aggiungi un
  nome* («Porta N», sulla prima porta collegata). Un nome si rinomina con Invio o uscendo dal campo; vuoto o già
  usato (senza distinguere maiuscole e minuscole) torna com'era. Un `port Nome` del brano va alla porta collegata a
  quel nome su questo dispositivo; se il nome non c'è, alla porta reale con quel nome o il cui nome comincia così
  (senza distinguere maiuscole e minuscole) (`midi_out.resolve`).
- **All'apertura** di un brano con un blocco MIDI (§2.12d), in vista o nell'editor, l'app invia i messaggi al
  dispositivo predefinito e alle porte dei `port`, in ordine, in un thread (le pause `wait` non bloccano
  l'interfaccia; `midi_out.send_song`), e lo dice in un breve messaggio («MIDI: 7 messaggi inviati a Porta A, Porta
  B»). I messaggi per una porta non collegata o un nome senza porta si saltano, gli altri partono: il messaggio dice
  quali mancano («…; non collegati: Expander»). Senza dispositivo predefinito né nomi non invia nulla e non dice
  nulla. Mentre si scrive nell'editor non si reinvia.
- **Reinvia**: nella barra dell'anteprima, accanto ad *Aspetto*, un pulsante **MIDI** con l'icona della tastiera (solo per i
  brani con un blocco MIDI) invia di nuovo i messaggi, con le modifiche non ancora salvate; senza dispositivo scelto
  ricorda di sceglierlo nelle impostazioni.
- **Invio** (`midi_out.py`, nessuna dipendenza: le API del sistema con `ctypes`, così funziona anche nelle app
  compilate): **CoreMIDI** su macOS e iPadOS/iOS (stesso codice; client e porta d'uscita creati una volta), **WinMM**
  su Windows (`midiOutShortMsg`, `midiOutLongMsg` per SysEx e messaggi lunghi), su Linux i dispositivi **ALSA raw MIDI**
  (`/dev/snd/midiC*D*`, cioè le porte hardware; il nome viene da `/proc/asound`). Android non è ancora supportato
  (servono le API Java): l'impostazione appare disattivata con una spiegazione. Porte con lo stesso nome: «Nome #2».

### 8.2c Segnalazioni di errore

Dalla 0.64. Un **pulsante rotondo** (icona `bug`) in basso a destra, sopra ogni schermata (`page.overlay`; sotto le finestre di dialogo), quasi trasparente a schermo intero. In libreria sta **nella riga dei pulsanti**, ultimo a destra, tutti alti uguali (44 punti); sotto i 440 punti di larghezza *Nuova cartella* diventa la sola icona. Apre *Segnala un errore* (`src/report_dialog.py`): descrizione, e-mail facoltativa, casella spenta per allegare il brano aperto e **tutti i dati tecnici visibili** prima dell'invio: versione, sistema, lingua, misura della finestra, schermata, formato, tipo di sincronizzazione, ultimi 5 errori interni.

- **Niente parte da solo**: si invia solo con *Invia*. Niente titoli, percorsi o account: gli errori interni si ripuliscono (`report.clean`: e-mail, percorsi, testi fra virgolette). Se l'invio non riesce il testo resta; *Copia* funziona sempre.
- **Dove va**: `report.URL` (in sviluppo anche `MODERNSHEET_REPORT_URL`), un Cloudflare Worker (`tools/report_worker/`) che controlla la segnalazione, applica un **tetto giornaliero** (D1) e un freno alle raffiche, e apre una Issue in un repository **privato**. Il token di GitHub è un segreto del Worker, mai nell'app. Il Worker non legge né conserva indirizzi IP e tiene spenti i log; ogni testo finisce in un blocco di codice.
- **Attivo dalla 0.64**. Se `report.URL` è vuoto le app pubblicate non mostrano il pulsante; in sviluppo c'è, ma solo con *Copia*.
- Le segnalazioni si conservano **12 mesi**, poi si eliminano con `tools/report_worker/purge.py` (elenca, chiede conferma, usa `gh`). L'informativa del sito dice che cosa si invia e dove va: se cambiano i dati della segnalazione, va aggiornata insieme.

### 8.2d Setlist

Dalla 0.65. Una setlist è la sequenza dei brani di una serata, ciascuno nella tonalità di quella serata. Si chiama *Setlist* anche in italiano.

- **File**: `Setlist/<nome>.setlist` nella libreria (stesso nome di cartella in ogni lingua), oppure in una **cartella di setlist** dentro di essa (dalla 0.122, `Setlist/Jazz/2026/<nome>.setlist`: cartelle vere, a ogni profondità; quelle che iniziano con un punto non contano), testo UTF-8, sincronizzato e nello `.zip` della libreria. `{setlist: nome}`, `{date: 2026-12-13}` facoltativa (sullo schermo e nella finestra sempre gg/mm/aaaa, `13/12/2026`; una data impossibile si chiede di nuovo; si sceglie anche dal **calendario**, e una nuova setlist parte dalla data di oggi), `{note: …}` facoltativa, testo libero (un `{date}` che non è una data, possibile con la 0.65.0, si legge come nota), poi un brano per riga: percorso nella libreria, `| key: +2` (la tonalità in cui suoni), `| transpose: -1` (lo spartito come si legge, dalla 0.123), `| note: …`. Fra i brani, al loro posto, i **break** (dalla 0.103): `{break}` o `{break: 20 minuti}` (la nota). Elenco unico, senza divisione in set (i break segnano le pause, non dividono la setlist). Le direttive sconosciute si conservano. Importando uno `.zip` della libreria le setlist puntano ai brani nella nuova cartella. Le versioni fino alla 0.64 ignorano questi file e non li cancellano.
- **Tonalità in cui suoni e spartito** (dalla 0.123): la tonalità è un'indicazione di **come si suona** il brano, separata da **come si legge**. Si può leggere lo spartito trasposto oppure leggerlo in un'altra tonalità e trasporre lo strumento (il *transpose* della tastiera, un capotasto…). Ogni voce tiene quindi due valori: `key`, la **tonalità in cui suoni** (quella che si suona, il "target"; le tonalità delle setlist esistenti sono questa), e `transpose`, la **trasposizione dello spartito** in semitoni rispetto al brano scritto (`0` come scritto). Senza `transpose` lo spartito si legge nella tonalità in cui suoni, come prima della 0.123: le setlist esistenti non cambiano aspetto. La differenza è la **trasposizione sullo strumento** (`setlist.instrument`, da −5 a +6): tonalità F letta in E dà `+1`. La riga è come prima della 0.123: − / + con fra loro i semitoni della tonalità in cui suoni rispetto al brano, poi la colonna della tonalità; sopra la tonalità, come un **badge** rosa, la trasposizione sullo strumento quando non è zero. **Trasposizione bloccata** (dalla 0.123.1, com'è ogni riga all'apertura della setlist): − / + spostano la tonalità in cui suoni e anche lo spartito, con la stessa trasposizione sullo strumento. **Sblocca trasposizione** nel menu ⋮ della riga (`toggle_free`) seleziona la riga e apre, **sopra l'anteprima** e fuori dall'elenco (dalla 0.123.3, `draw_sheet_bar`), una barra con *Spartito*, − / + con fra loro i semitoni dello spartito e la tonalità in cui si legge (`−1 · E`), la trasposizione sullo strumento e il lucchetto per bloccare: lo spartito si sposta da solo, la tonalità in cui suoni resta ferma (i − / + della riga restano al loro posto, invisibili, così la riga non si muove). **Blocca trasposizione** (menu ⋮ o lucchetto) torna come prima. Lo sblocco vale finché la setlist resta aperta (non è nel file). Tonalità in cui suoni e trasposizione dello spartito sono **solo della setlist**: il `.chs` del brano non cambia mai. Uno spartito che torna nella tonalità in cui suoni la segue di nuovo (`transpose` tolto, `setlist.transpose_for`). *Apri il brano*, l'anteprima e *Avvia* mostrano lo spartito come si legge, e − / + sopra il brano aperto dalla setlist cambiano lo spartito, mai la tonalità in cui suoni. Il vecchio funzionamento, sotto, resta per `key`:
- **Tonalità**: lo **spostamento in semitoni** col segno (`-2`, `+7`; dalla 0.106, `setlist.key_for`), così un `{key}` cambiato poi nel brano non sposta la trasposizione; assente = come scritto; a ±12 si torna come scritto. La colonna mostra comunque la tonalità che si suona. Le setlist di prima tenevano la tonalità di **arrivo** (`Bb`): si leggono ancora e all'apertura diventano semitoni rispetto al `{key}` del brano in quel momento (`setlist.as_semitones`), senza `{key}` restano come sono. − e + vanno avanti come la trasposizione del brano (`setlist.step`): da −5 un altro − dà −6, mai +6. **Apri il brano** dalla setlist (dalla 0.106) lo apre già nella tonalità in cui suoni, e − e + sopra lo spartito cambiano la tonalità della setlist (`entry_transposed`). Ogni cambio finisce nel log di sviluppo (§8.2f, evento `setlist_key`: brano, prima, dopo e da dove). Sta nella setlist: **il `.chs` non cambia mai**, e lo stesso brano può stare in più setlist in tonalità diverse.
- **Colori dell'app** (dalla 0.97, schema dalla 0.99, `src/palette.py`): cinque colori — **Dark Teal** `#114B5F` (colore dell'app: tema Material, selezione, intestazioni delle card dei brani), **Teal** `#028090` (setlist), **Baltic Blue** `#456990` (cartella Esempi), **Bubblegum Pink** `#F45B69` (errori, cancellazioni, brani non trovati, pulsante delle segnalazioni, nastro delle bozze anche nel PDF) — più ambra `#F49F0A` (dalla 0.100.2: cartelle, avvisi, modifiche non salvate) e verde `#2F8F5B` (da salvare, brani di testo e accordi), che lo schema non ha. Gli **sfondi sono sempre grigi** (dalla 0.99.1: card di Esempi e Setlist, riga scelta, pulsanti secondari, pagina): i colori restano per icone, testi, pulsanti principali e intestazioni delle card. I **grigi che non sono sfondo** (bordi, separatori, testo e icone attenuati, lettere dell'indice, bordi della palette) sono più contrastati dei grigi Material (dalla 0.99.2, `palette.LINE_*`), più scuri nel tema chiaro e più chiari nello scuro; nella palette degli editor la scelta accesa usa il primario del tema, leggibile anche al buio. Mai colori Material o esadecimali sparsi nel codice dell'app (l'editor scuro del sorgente ha i suoi); gli spartiti hanno i loro colori (box delle sezioni, §4).
- **Libreria**: card **Setlist** (verde acqua, icona `list-music`) nella cartella principale, dopo Esempi; dentro, una card per setlist, dalla data più recente e poi per nome, con data, numero di brani e nota, e sotto, piccolo, quando è stata modificata l'ultima volta (dalla 0.123.4, «Modificata 17 dic 2026 16:39:38», dal file: due copie della stessa setlist, per esempio una copia di conflitto della sincronizzazione, dicono qual è la più recente; nella vista a elenco in fondo al sottotitolo). Dalla 0.123.7 ogni − / + sulla tonalità in cui suoni o sullo spartito lo dice per 6 secondi in basso («A Natural Woman: tonalità in cui suoni La (era Si♭)», o «spartito in …») con **Ok** (chiude subito; dalla 0.124.1, quando l'avviso non spariva da solo: un messaggio con un pulsante, in Flutter, resta finché non si chiude, e ora `App.notice` lo chiude comunque allo scadere) e **Annulla**, che rimette tonalità e spartito com'erano: un clic involontario si vede subito; lo stesso − / + ripetuto entro 0,15 s è un clic arrivato due volte (visto nel log di sviluppo, a 7 ms) e non sposta di nuovo, e un evento per un pulsante già tolto da un ridisegno viene ignorato (`busy._trigger_event`; prima chiudeva l'app con un errore). Dalla 0.123.5 una copia di conflitto della sincronizzazione (nome del file «Nome (conflitto Dispositivo AAAA-MM-GG HH-MM)», `setlist.is_conflict`) ha icona rossa ed etichetta rossa **Conflitto** (tooltip: confrontarla con l'altra e tenerne una), e due setlist con lo stesso nome dicono nel sottotitolo dispositivo e ora del conflitto (o il nome del file); *Nome, data e note*, *Duplica*, *Sposta*, *Elimina* nel menu ⋮. **Cartelle** (dalla 0.122, `setlist.folders`, `new_folder`, `move`, `rename_folder`): in *Setlist* e nelle sue cartelle ci sono anche *Nuova cartella* (accanto a *Nuova setlist*, che crea nella cartella aperta) e prima delle setlist le card delle cartelle (ambra, numero di setlist anche delle cartelle interne; ⋮ *Rinomina*, *Elimina cartella* solo se vuota: altrimenti un avviso chiede di spostare o eliminare prima le setlist). Il percorso in alto è *Libreria › Setlist › Jazz › 2026*, ⬆ risale di una cartella, e uscendo da una setlist si torna nella sua cartella. *Sposta* sceglie fra tutte le cartelle di setlist o ne crea una nuova lì dentro, con lo stesso nome (un numero dopo se è già preso). *Duplica* crea la copia **nella stessa cartella**, senza data, col nome proposto «Copia di <nome>» (dalla 0.122; prima «<nome> (copia)»). La ricerca guarda nella cartella aperta e in quelle che contiene, e per una setlist più in basso dice in quale cartella sta; *Aggiungi a una setlist…* le elenca tutte come *Jazz › 2026 › Nome*. Rinomina e copia restano nella cartella della setlist. Una cartella vuota non si sincronizza (la sincronizzazione porta i file): compare sull'altro dispositivo con la sua prima setlist. *Nuova setlist* chiede il nome e apre *Aggiungi brani* (ricerca con caselle): i brani entrano **subito dopo quello selezionato**, nell'ordine in cui si spuntano, e resta selezionato l'ultimo aggiunto. Da *Aggiungi a una setlist…* del brano, invece, in fondo. La cartella vera `Setlist/` non si mostra, a meno che contenga brani. Le setlist non entrano nella ricerca.
- **Schermata** (`src/setlist_view.py`): elenco a sinistra, anteprima del brano selezionato a destra, nella tonalità della setlist. **Selezione** (dalla 0.103.1): all'apertura nessuna riga è selezionata (a destra un invito a sceglierne una); un clic seleziona una riga, un altro clic sulla stessa la deseleziona; la riga selezionata è a colori invertiti, testo e icone chiari sul verde acqua delle setlist (come *Avvia*). *Aggiungi brani* e *Aggiungi break* inseriscono **subito dopo la riga selezionata**, senza selezione **in fondo**; l'ultima riga aggiunta resta selezionata, così le successive la seguono. Togliere la riga selezionata lascia senza selezione. Su ogni riga: maniglia per trascinare, numero, titolo, nota, semitoni di trasposizione fra − e + (`0`, oppure `+2` o `−3` in magenta), poi una **colonna con la tonalità effettiva** (dalla 0.96, `key_column`, `setlist.effective_key`): quella in cui si suona il brano con la trasposizione della setlist, in grassetto, in magenta e con sotto, piccola, quella del brano (*da G*) se è diversa; per un brano senza `{key}` la tonalità rilevata dagli accordi (`keyfind.find`, §8.2e) spostata dei semitoni, con `≈` davanti, menu ⋮ (*Apri il brano*, *Nota per la serata*, *Togli dalla setlist*). Ogni modifica si salva subito; la sincronizzazione parte dopo 3 s di pausa.
- **Brani mancanti**, per qualsiasi motivo: riga **rossa e barrata** con "file non trovato", *Ricollega…* (tonalità e nota restano) e *Togli dalla setlist*. Nessuna riga si toglie da sola; se il file torna, la riga torna normale. Brani e cartelle rinominati o spostati nell'app si aggiornano da soli (`setlist.retarget`).
- **Break** (dalla 0.103, `Entry.brk`): *Aggiungi break*, accanto ad *Aggiungi brani*, mette una pausa programmata dopo la
  riga selezionata. Riga su fondo grigio, icona `coffee`, "Break" e la nota sotto; si trascina come un brano; menu ⋮
  *Nota* e *Togli dalla setlist*; selezionata, a destra la nota (o una spiegazione). Non è un brano: niente numero (i
  brani si numerano saltando i break), niente tonalità, mai "mancante", non conta nel numero dei brani della card. Dal
  vivo si salta; la striscia dice `Prossimo: Break · <brano>` se c'è un break prima del brano successivo. Nel PDF della
  scaletta è una fascia grigia `Break · nota`, senza numero; nello `.zip` condiviso resta com'è.
- **Condividi** (dalla 0.102, icona della condivisione accanto ad *Avvia*; salvato su desktop, condiviso su iPad, iPhone e Android):
  - **Cosa stampare** (dalla 0.123, `print_fields`): *PDF della scaletta* e *PDF completo* aprono prima una finestra con una casella per ogni dato (`setlist.PRINT_FIELDS`): artista, tonalità in cui suoni, tonalità del brano se diversa, tonalità dello spartito se diversa, trasposizione sullo strumento, tempo (BPM), metro, nota per la serata. Le scelte restano nelle impostazioni (`setlist_print`; di base artista, tonalità in cui suoni e del brano, strumento). Sotto il titolo, piccoli, artista, nota, tempo e metro; a destra la tonalità in cui suoni con il badge dello strumento e sotto `+2 · da G` e `spartito in E`; senza la tonalità, lo strumento si scrive `strumento +1`.
  - *PDF della scaletta* (`setlist.running_order`, dalla 0.102.1 nello stile Clean con il font Leggibile): nome, data e
    nota della setlist, poi i brani in tabella, numerati: titolo e sotto, più piccolo e in grigio scuro, l'artista; a
    destra la tonalità in cui suoni come nella colonna dell'app (verde acqua se trasposta, sotto `+2 · da G`; `≈` se
    rilevata dagli accordi); i mancanti in rosso con "file non trovato". Fino a 15 brani una colonna, oltre **due
    colonne**, 30 brani per pagina; con due colonne, dopo un **break** il set successivo riparte in cima alla colonna dopo
    (dalla 0.104.4, `setlist.column_split`), se così le pagine non aumentano.
  - *PDF completo (scaletta e brani)* (dalla 0.105, `share_setlist_full`, `pdf.pdf_bytes_joined`): il PDF della scaletta
    e poi ogni brano presente, nell'ordine della setlist, come lo mostra la setlist (tonalità in cui suoni, nota sopra il
    titolo, impostazioni dell'app), ognuno con il suo formato di pagina; break e brani mancanti solo nella scaletta. Un
    brano che non si riesce a disegnare resta fuori e lo si dice. Nome del file `<setlist> - completo.pdf`.
  - *Setlist con i brani (.zip)* (`setlist.share_zip`), per un altro utente di Modern Sheet: l'archivio è già disposto come
    una libreria, così importarlo vuol dire scompattarlo nella cartella dei brani. `Setlist/<nome>.setlist` con le righe
    che puntano a `<nome>/<brano>.chs`; in `<nome>/` tutti i brani trovati, uno accanto all'altro (due con lo stesso nome
    di file: `<brano> 2.chs`; lo stesso brano due volte, un file solo) e i file che citano (MusicXML, file della bozza),
    con i riferimenti riscritti. Tonalità e note restano; un brano mancante resta com'era (mancante anche per l'altro).
    L'importazione nell'app verrà dopo.
- **Nota per la serata** (`Entry.note`, menu ⋮ *Nota per la serata*): nell'elenco sotto il titolo, in corsivo; sullo
  **spartito del brano** aperto dalla setlist (anteprima a destra e dal vivo, dalla 0.104.2, opzione `evening_note` di
  `Layout`) sopra il titolo, in blu su una passata di evidenziatore giallo come le annotazioni, tagliata con "…" se non
  sta nella riga. Il `.chs` non cambia: aperto dalla libreria il brano non la mostra. Non va nel PDF della scaletta.
- **Dal vivo** (*Avvia*): schermo intero, **sempre una pagina alla volta** qualunque sia l'impostazione, dal brano selezionato; schermo acceso (`Wakelock`). Una striscia in alto, sopra lo spartito e mai su di esso: `2/4 · F, strumento +1 · Prossimo: Amazing Grace (A)`: la tonalità in cui suoni del brano che si suona e del prossimo, con la trasposizione sullo strumento quando lo spartito si legge in un'altra tonalità (dalla 0.123; prima i semitoni di trasposizione); toccandola si sceglie un altro brano. Dopo l'ultima pagina si passa al brano successivo, già impaginato in anticipo; "indietro" dalla prima pagina porta all'ultima del precedente. I mancanti si saltano, con un avviso prima di iniziare. I comandi MIDI partono quando il brano diventa quello corrente. Il pulsante delle segnalazioni è nascosto. Esc o ✕ riportano alla setlist, sul brano che si suonava.

### 8.2e Tonalità rilevata dagli accordi

Quando l'editor si apre (un brano aperto in modifica, o la matita), la tonalità del brano si **rileva dagli accordi in automatico**, senza pulsanti, e si confronta con i `{key}` scritti (dalla 0.67, modulo `keyfind.py`, solo libreria standard; `App.check_key`, in un thread, e di nuovo dopo ogni modifica, quando si ridisegna l'anteprima).

- **Dove si vede**: a destra nella barra sopra il sorgente (quella di *Inserisci*): icona chiave e **Tonalità rilevata: C → D**; il suggerimento dice da quale riga vale ognuna. Se c'è un `{key}` scritto e tutto coincide, una spunta verde. Se il brano **non dichiara la tonalità** (nessun `{key}` scritto), accanto c'è il pulsante verde **Accetta** (il suggerimento dice cosa scriverà): scrive la prima tonalità nell'intestazione (`blocks.update_header`) e ogni cambio su una riga sua prima della riga di battute dove comincia (`keyfind.accept`); si annulla con *Annulla*. Dopo, il brano non ha più il warning della tonalità (§2.8). Ogni **discordanza** è un riquadro arancione, *Riga 2: G ≠ C* (nel suggerimento: *scritta G, rilevata C*), che toccato porta a quella riga (come i warning); al massimo due, poi *+N* con le altre nel suggerimento. Le discordanze **non** sono warning del brano: gli accordi fanno solo *pensare* a un'altra tonalità. **Ignorare** una discordanza: la ✕ nel suo riquadro scrive `{key_check: off}` su una riga sua prima della riga di battute dove comincia il tratto (`keyfind.ignore`, si annulla con *Annulla*); da lì quella discordanza non si mostra più, le altre sì. `{key_check: off}` nell'intestazione spegne il controllo per tutto il brano (la tonalità rilevata si vede ancora, il suggerimento dice che il controllo è spento). La direttiva non cambia lo spartito.
- **Come si rileva**: gli accordi diventano note (fondamentale, terza, quinta, sesta o settima e basso; estensioni e alterazioni a parte) pesate per durata; una battuta `%` tiene l'accordo di prima. Per ognuna delle 24 tonalità il punteggio somma due cose: la **funzione** degli accordi in quella tonalità (I, ii, V7, IV… con un peso per grado e tipo: `MAJOR_FUNCTIONS` / `MINOR_FUNCTIONS`; un accordo che non ha posto conta in negativo) e, per il 30%, la correlazione delle note con i **profili di Krumhansl e Kessler**. Un blues (settime di dominante su I, IV e V) ha la tonalità del I7. Primo accordo sulla tonica e ultimo sulla tonica (o sulla sua dominante, un turnaround) aggiungono poco; in un blues vero (dalla 0.103.2: I7, IV7 e V7 per almeno metà della durata degli accordi, `BLUES_SHARE`) il I7 **è** la tonica, quindi un E7 iniziale o finale vale per E e non come dominante di A (prima *Sweet Home Chicago*, blues in E, risultava in A); le dominanti secondarie di un brano jazz non bastano a farne un blues. Sui 1460 standard jazz di iReal Pro la tonalità scritta è trovata nel 78% dei casi; gli errori sono soprattutto la tonalità una quarta sopra o la relativa.
- **Cambi di tonalità**: ogni battuta ha il punteggio delle 24 tonalità su cinque battute attorno a sé; un percorso (Viterbi) sceglie una tonalità per battuta pagando ogni cambio (`CHANGE_COST`); una tonalità che dura meno di **8 battute** (`MIN_BARS`) non è un cambio (un accordo preso in prestito o un II-V di passaggio). Ogni tratto prende poi la tonalità di tutti i suoi accordi; un cambio si mette all'inizio della riga di battute più vicina. I richiami (`{ref}`) non contano: ripetono battute già lette.
- **Discordanze** (`keyfind.check`): il brano si divide nei tratti con lo stesso `{key}` scritto, e ognuno nei pezzi fra i cambi rilevati; ogni pezzo di almeno 4 battute (o il tratto intero, se più corto) prende la tonalità che i suoi accordi preferiscono. È una discordanza se questa batte la tonalità scritta di più di `ISSUE_MARGIN` (0,15): una seconda scelta vicina, come la relativa con accordi ambigui, non lo è. La riga è quella del `{key}` scritto, o quella dove comincia un cambio non scritto. Un tratto senza nessun `{key}` scritto prima non si confronta; un `{key}` commentato (`# {key: G}`) non è scritto. Sugli standard jazz circa uno su cinque ha una discordanza, spesso vera (bridge in un'altra tonalità, brani modali).
- **Accordi fuori tonalità nell'editor**: dopo un `{key}` scritto, gli accordi che hanno una nota fuori dalla sua scala sono **rossi** nel sorgente (`syntax.tokens`, tipo `chord_out`; `keyfind.outside`): la scala maggiore, o per una tonalità minore le scale minore naturale, armonica e melodica insieme. La tonalità di riferimento è quella **dell'ultimo `{key}` prima dell'accordo**; senza nessun `{key}` scritto nulla è rosso. Sono "potenzialmente" fuori: una dominante secondaria (D7 in Do) o un accordo preso in prestito lo sono, e va bene così.

### 8.2f Log di sviluppo

Dalla 0.93 (`src/devlog.py`). Quando l'app gira **dal progetto** (`flet run`, `python src/main.py`, il debugger: accanto
a `src/` c'è `pyproject.toml`) ogni avvio scrive un file `out/devlog/AAAAMMGG-HHMMSS.log` (ne restano gli ultimi 30; `out/`
non va in git), una riga JSON per operazione con i secondi dall'avvio: gli **eventi** dei controlli (clic, cambi, tasti,
tocchi sul foglio, con tipo, etichetta o suggerimento del controllo e i dati dell'evento; esclusi quelli frequenti come
passaggio del mouse, scorrimento, trascinamento, dimensioni), il **brano aperto**, negli editor visuali di note e accordi
ogni **azione** con il cursore dopo e il messaggio, il **testo della sezione** dopo ogni modifica, quello all'apertura e
quello restituito alla chiusura, e ogni **errore** ricordato con il suo traceback. Serve a ricostruire passo per passo un
bug o un comportamento strano. Mai nelle app compilate (lì non c'è `pyproject.toml`); `MODERNSHEET_DEVLOG=0` lo spegne.

### 8.2g La finestra Importa

Dalla 0.108 (`src/import_dialog.py` `ImportDialog` e `what_is`, `main.App.open_import`): il pulsante **Importa** della
libreria (icona `file-input`) apre **una sola finestra** per ogni importazione, al posto del menu di prima (*Da file…*, *Da
MusicXML*, *Da iReal Pro*, *Da chordsheet.com*, *File esterno*). Si sceglie **un file** (`.chs`, `.zip`, ChordPro, `.txt`,
MusicXML, la pagina `.html` di iReal Pro, `.pdf`) **oppure** si incolla **un link** (iReal Pro `irealb://…`, link pubblico di
chordsheet.com): riempire uno disattiva l'altro, la × lo svuota. Una riga dice che cosa ha trovato (verde se si può importare,
rossa se no) e *Importa* si attiva solo allora. Il tipo di un `.txt` si riconosce dal contenuto come per i file esterni
(`library.text_kind`: sorgente di chordsheet.com, ChordPro, poi testo con gli accordi sopra, §9e). Poi ogni tipo segue la
sua importazione: `.chs` (§8.2, MusicXML citati copiati), `.zip` (§8.5), MusicXML (§9g, con la finestra di parti e battute),
iReal Pro (§9c), chordsheet.com (§9), ChordPro (§9d), testo con gli accordi sopra (§9e).

La casella **File esterno** (sotto, con una riga che la spiega): invece di convertire il file in `.chs`, lo **copia così
com'è** nella libreria e crea un brano che lo cita con `{ext}` (§2.2c, `library.new_draft`, `main.App.import_external`), che
si apre nell'editor. Si può scegliere per un **file di testo** (`.txt` di ogni tipo, ChordPro: copiato come `nome.draft.txt`);
per un **PDF** o un testo senza accordi riconosciuti è **spuntata e fissa** (si importano solo così); per `.chs`, `.zip`,
MusicXML, la pagina di iReal Pro e i link è **disattivata**.

Un **PDF di Modern Sheet** (dalla 0.117: con il suo `.chs` allegato, §7) si riconosce: la riga dice che contiene il brano e
lo importa **come brano modificabile**, cioè quel `.chs` (dalla 0.117.4 con il nome dal suo titolo, come l'app nomina i
brani: il nome del PDF può portare la trasposizione, «Titolo_+2»; `pdf_source.song_name`; poi come un `.chs` qualunque), con il tag
**`pdf`** aggiunto ai suoi `{tags}` (`pdf_source.tagged`). *File esterno* qui è una scelta, non spuntata (ogni file scelto riparte senza la spunta, anche dopo un PDF qualunque
che la mette fissa); se la si spunta,
al clic su *Importa* una seconda finestra, *Brano Modern Sheet*, dice che quel PDF è un brano Modern Sheet e chiede «Vuoi
importarlo come brano modificabile? (Suggerito)»: **Sì** (il pulsante predefinito) lo importa come brano, **No, come file
esterno** copia il PDF come file esterno (`ImportDialog.ask_editable`). Anche importato come file esterno, il brano nuovo
che lo cita prende dal `.chs` allegato i suoi **dati** (dalla 0.117.1, `pdf_source.header`, `library.new_draft`): titolo,
sottotitolo, artista, compositore, tonalità, metro, tempo, capotasto, tag e link, il primo di ciascuno (un `{key}` o
`{time}` più avanti è un cambio nel brano), così come sono scritti; non le opzioni di aspetto. Sotto, dopo una riga vuota
e un commento che dice che cos'è, c'è **tutto il resto del sorgente commentato** (dalla 0.117.2, `pdf_source.commented_rest`:
ogni riga con `# ` davanti, tolte quelle già prese, `{format}`, `{created}` e `{modified}`): togliendo i `#` il brano torna
quello scritto, al posto del PDF.

### 8.2h Errori: l'app non si ferma mai

Dalla 0.124.0 (`src/safety.py`). L'app si usa dal vivo: un errore in un'azione non deve mai fermarla tutta. Senza
questo, quando un gestore di eventi solleva un'eccezione Flet manda al client «session crashed» e la finestra resta
sull'errore finché non si riavvia l'app.

- **Cosa viene intercettato**: ogni errore di un gestore di eventi (clic, scelte, modifiche, tasti: `busy._trigger_event`,
  lo stesso punto per tutta l'app), dei task avviati con `page.run_task` (compreso `App.run`) e degli altri task del loop.
  Un evento per un controllo già tolto da un ridisegno (un clic arrivato due volte) è ignorato senza errore.
- **Cosa vede l'utente**: un messaggio rosso in basso per 8 secondi, «Qualcosa non ha funzionato (…). L'app continua:
  riprova, o segnalalo», con **Ok** e **Segnala** (la finestra delle segnalazioni, §8.2c, che ha già l'errore nei dati tecnici)
  quando le segnalazioni sono attive. Lo stesso errore ripetuto entro 3 secondi si mostra una volta sola. Niente
  finestre da chiudere: la musica resta visibile e l'app risponde.
- **Dove finisce**: nel log di Python (`modernsheet`), quindi nei dati tecnici delle segnalazioni (`report.remember`) e
  nel log di sviluppo (`out/devlog`, §8.2f).
- Lo stato resta quello lasciato dall'azione interrotta: l'azione si può riprovare. Nessun `try/except` generico
  altrove per «salvare» l'app: il punto è uno solo.

### 8.3 Avvio e compilazione

```
pip install "flet[all]" reportlab fonttools       # oppure: uv sync
flet run                                          # app desktop, dalla cartella del progetto
python src/main.py                                # idem (es. debugger di VS Code): stessa cartella dati di flet run
flet run --ios | --android                        # anteprima sul dispositivo con l'app "Flet" dagli store
flet build ipa                                    # iPad/iPhone: serve un Mac con Xcode e un account Apple Developer
flet build apk | aab                              # Android: Flet scarica Flutter e l'Android SDK al primo build
flet build macos | windows | linux                # desktop
```

**Cartella dati in sviluppo.** `flet run` passa all'app la cartella dei dati (`FLET_APP_STORAGE_DATA` = `.flet/storage/data` nel progetto, fuori da git), dove stanno indice, copia locale sincronizzata e stato della sincronizzazione. Avviando `src/main.py` direttamente con Python la variabile mancherebbe: la sincronizzazione resterebbe spenta senza avvisi e la libreria sarebbe `src/examples`. Per questo, se manca ed è avviata dai sorgenti, l'app usa la stessa cartella di `flet run`.

`flet build macos` (provato) richiede Xcode completo e CocoaPods (`brew install cocoapods`); il `flutter` scaricato da Flet non serve nel PATH.

Configurazione in `pyproject.toml` (`[tool.flet]`): identificativo dell'app **`app.modernsheet`** (`org` e `bundle_id`, dal dominio modernsheet.app; fino alla 0.34 era il segnaposto `com.example.modernsheet`, quindi un'app compilata con la versione precedente usa una nuova cartella dati: impostazioni e copia locale della libreria si ricreano, i brani tornano dalla sincronizzazione). Gli asset (`src/assets/fonts`, `src/examples`) vengono inclusi nel pacchetto.

**Icona dell'app.** Disegno originale: `MS icon.jpeg` (1024×1024, chiave di violino e libro aperto con la griglia di un accordo, su un riquadro crema arrotondato). `python tools/make_icons.py` ne ricava in `src/assets/`:

| File | Uso (`flet build`) |
|---|---|
| `icon.png` | il logo su fondo **trasparente**: Flet lo adatta a ogni piattaforma; con `icon_background = "#F6F1E6"` (crema, `[tool.flet]`) diventa l'icona adattiva **Android** (logo nella zona sicura su fondo crema) e quella **macOS** (riquadro arrotondato Apple crema con ombra) |
| `icon_ios.png` | **iOS**: quadrato crema a tutto campo, opaco (l'App Store non accetta trasparenza), logo nelle proporzioni del disegno; gli angoli li arrotonda iOS |
| `icon_windows.png`, `icon_linux.png`, `icon_web.png` | **Windows, Linux, web**: il riquadro crema arrotondato del disegno (senza l'ombra), angoli trasparenti, usato così com'è |
| `icons/*.png` | anteprima con `flet run --ios \| --android`: icona nell'app *Flet* del dispositivo (vedi sotto) |
| `favicon.png`, `icon.ico` | scheda del browser (`flet run --web`); icona della finestra con `flet run` su **Windows** (su macOS, in sviluppo, il Dock mostra l'icona del client Flet: l'icona vera compare nell'app compilata) |

Cambiando il disegno: sostituire `MS icon.jpeg` e rilanciare lo script (se il logo si sposta, aggiornare `ART_BOX` e `CREAM` nello script e `icon_background`).

**Nome nell'anteprima su dispositivo.** Con `flet run --ios | --android` l'app è servita come pagina web e l'app *Flet* dello store mostra nome, descrizione e icona presi dal `manifest.json` della pagina. Flet usa `src/assets/manifest.json` al posto del suo (che direbbe "Flet"): nome *Modern Sheet*, descrizione, colori crema/blu. Le icone sono in `src/assets/icons/` con gli stessi nomi di quelle di Flet (`apple-touch-icon-192.png`, `icon-192/512.png`, `icon-maskable-192/512.png`), così le sostituiscono anche dove la pagina le cita direttamente: sono il quadrato crema **opaco** di `icon_ios.png` (gli angoli trasparenti sul dispositivo apparirebbero scuri), generate da `make_icons.py`. Il `<title>` della pagina resta "Flet": `flet run` non permette di cambiarlo, e copiare l'`index.html` di Flet negli asset si romperebbe al primo aggiornamento di Flet. Il manifest è scritto a mano.

### 8.3b Sincronizzazione della libreria (local-first)

Obiettivo: la stessa libreria su tutti i dispositivi, **funzionante anche senza rete**. L'app legge e scrive **sempre una cartella locale** (la "cache"); un motore di sincronizzazione la allinea a una copia remota quando questa è raggiungibile. Modulo `sync.py` (solo libreria standard).

**Nome precedente.** Fino alla 0.18 il progetto si chiamava *Chord Sheet*. Per compatibilità: le impostazioni salvate sotto la vecchia chiave (`chordsheet.settings`) vengono lette se manca quella nuova; le variabili `CHORDSHEET_LIBRARY`, `CHORDSHEET_GOOGLE_CLIENT_ID/SECRET` valgono ancora se mancano le `MODERNSHEET_*`; la cartella Drive "Chord Sheet" (predefinita fino alla 0.18) resta una scelta valida e mantiene la sua copia locale (`gdrive:<e-mail>`), mentre la nuova predefinita è "Modern Sheet".

**Fasi.** 1 (fatta): motore + provider **cartella** (una cartella esterna, tipicamente dentro iCloud Drive, Google Drive per desktop o Dropbox, il cui client porta i file sugli altri computer). 2 (fatta): provider **Google Drive** via API (funziona anche su iPad e Android), modulo `gdrive.py`. 3, se serve: **iCloud** nativo su iPad/iPhone (estensione Flutter, `flet build`).

**Google Drive** (`gdrive.py`, solo libreria standard: `urllib`):
- **Accesso** con il *device flow* OAuth 2.0 (client "TV e dispositivi con input limitato" del progetto Google Cloud dell'utente, `src/google_client.json` fuori da git): *Impostazioni › Sincronizzazione › Google Drive › Collega* mostra un codice (con *Apri la pagina* e *Copia il codice*); su qualsiasi dispositivo si apre google.com/device e lo si inserisce; l'app attende la conferma (interrogazioni ogni 5 s, più rade se Google lo chiede) e poi chiede l'account (e-mail) per chiamare la libreria. Funziona uguale su macOS, Windows, Linux, iPad e Android, senza redirect né SDK nativi. *Scollega* cancella il token e ferma la sincronizzazione.
- **Ambito `drive.file`**: l'app vede solo i file creati da lei. Non richiede la verifica di sicurezza di Google; i file aggiunti a mano dal sito di Drive non sono visibili all'app.
- **Credenziali dell'app**: variabili `MODERNSHEET_GOOGLE_CLIENT_ID` / `MODERNSHEET_GOOGLE_CLIENT_SECRET`, oppure `src/google_client.json` (fuori da git, incluso nei pacchetti) o `google_client.json` nella cartella dati dell'app; formato `{"client_id", "client_secret"}` o quello scaricato da Google (`{"installed": {…}}`). Senza configurazione la voce Google Drive lo dice e non si può collegare.
- **Il client secret non è un segreto** (scelta consapevole): il device flow di Google lo richiede, quindi viaggia **dentro ogni app compilata** (desktop, APK) e chi la scarica può estrarlo; per le app installate Google stessa lo considera non riservato. Tenerlo fuori da git serve solo a non legarlo al codice sorgente. Chi lo estrae può presentarsi a Google come "Modern Sheet" e consumare la quota del progetto, ma **non può accedere ai dati di nessuno**: ogni utente deve accedere e dare il consenso, il permesso `drive.file` vede solo i file creati dall'app e il token resta sul dispositivo. Se ne vedi un abuso (Google Cloud Console › API e servizi › metriche), si rigenera il secret e si pubblica una nuova versione. Alternative valutate e scartate: accesso nativo Android/iOS senza secret (codice nativo, non disponibile in Flet, e solo per mobile), server che custodisce il secret (servizio da mantenere, utilizzabile da chiunque al posto del secret), client Google di ogni utente (troppo complicato).
- **Token**: il refresh token sta in `FLET_APP_STORAGE_DATA/google/token.json`, leggibile solo dall'utente (permessi 600); l'access token si rinnova da solo (anche su una risposta 401). Se l'accesso è revocato o scaduto la sincronizzazione si ferma con "Accesso a Google Drive scaduto o revocato: ricollega l'account" (non viene scambiato per assenza di rete).
- **Cartella su Drive**: *Impostazioni › Sincronizzazione › Google Drive › Cartella su Drive* (predefinita **Modern Sheet**; si conferma con Invio o uscendo dal campo; spazi in eccesso e `/` tolti, vuoto = predefinita). È una cartella della radice del Drive; **un nome diverso è un'altra libreria**, con la sua copia locale (`gdrive:<e-mail>:<cartella>`; con il nome predefinito la chiave resta `gdrive:<e-mail>` delle versioni precedenti). Cambiandola mentre l'account è collegato l'app chiede conferma e poi, come al collegamento, se aggiungere i brani della libreria attuale; la vecchia cartella resta com'è, su Drive e in locale. Gli altri dispositivi devono usare lo stesso nome per condividere la libreria.
- **Nel Drive**: la cartella scelta nella radice (creata se manca, ritrovata dagli altri dispositivi), con le sottocartelle della libreria (create quando serve). Revisione di un file = il suo **MD5** su Drive. Prima di sovrascrivere o cancellare si controlla che l'MD5 sia ancora quello atteso (altrimenti si rimanda). Le **cancellazioni** spostano il file nel **cestino di Drive**. Due file con lo stesso percorso: vale il più recente.
- La copia locale è per account (`sync/<hash di "gdrive:e-mail">/library`); nel percorso della libreria la cartella principale si chiama "Google Drive" Su iPad/iPhone la copia sta invece nella cartella Documenti, visibile in *File* (§8.6, dalla 0.52).
- **Verificato** con un vero account Google (progetto Google Cloud pubblicato, senza logo) nell'app macOS compilata con `flet build macos`; i test usano un finto server Drive.

**Impostazioni › Sincronizzazione › Cartella sincronizzata.** Scegliendo una cartella:
- la libreria diventa la **copia locale** nella cartella dati dell'app (`FLET_APP_STORAGE_DATA/sync/<hash del remoto>/library`, una per cartella remota, così cambiare remoto non mescola i file); nel percorso della libreria la cartella principale ha il nome della cartella sincronizzata; *Cartella dei brani* non si può cambiare finché la sincronizzazione è attiva;
- se la libreria attuale contiene brani l'app chiede se **aggiungerli** alla libreria sincronizzata (i file già presenti non vengono sovrascritti) o usare solo la cartella;
- *Interrompi la sincronizzazione* torna alla cartella dei brani precedente; la copia locale resta e viene riusata se si riseleziona la stessa cartella.
- Serve la cartella dati dell'app (`flet run` o app compilata); `MODERNSHEET_LIBRARY` disattiva la sincronizzazione.

**Cosa si sincronizza.** I file `.chs`, `.musicxml`, `.xml`, `.mxl` della libreria, sottocartelle comprese; non i file e le cartelle nascosti né altri tipi di file. Le cartelle vuote compaiono sugli altri dispositivi solo quando contengono un brano.

**Chiusura dell'app** (dalla 0.63): chiudendo la finestra la sincronizzazione in corso si ferma dopo il file che sta trattando (`Syncer.stop`, anche se l'app si chiude in un altro modo) e la successiva riprende da lì. Prima il processo restava vivo, senza finestra, fino all'ultimo file. Il manifesto si salva anche ogni 25 file, così una sincronizzazione lunga interrotta di colpo non ricomincia da capo.

**Algoritmo** (per file, confronto a tre vie): contenuto locale attuale (hash SHA-1, ricalcolato solo se data o dimensione cambiano), revisione remota attuale, e stato dell'**ultima sincronizzazione riuscita** (manifesto JSON accanto alla copia locale: hash e revisione remota per file, ora dell'ultima sincronizzazione).

| Locale | Remoto | Azione |
|---|---|---|
| cambiato | invariato | carica (o cancella sul remoto se cancellato in locale) |
| invariato | cambiato | scarica (o sposta nel **cestino** locale se cancellato sul remoto) |
| cambiato | cambiato, contenuto diverso | **conflitto**: la versione remota prende il nome, quella locale diventa `Titolo (conflitto <dispositivo> AAAA-MM-GG HH-MM).chs` e viene caricata come file nuovo: nessuna modifica si perde |
| cambiato | cambiato, stesso contenuto | nessuna copia, si aggiorna solo il manifesto |
| modificato | cancellato (o viceversa) | **vince la modifica**: il file torna |
| nuovo | nuovo | come un conflitto (o nulla se identici) |

- **Remoto vuoto o ricreato**: se il remoto risulta vuoto, o la sua cartella è stata appena creata (es. rinominata o cancellata dal sito di Drive, e quindi ricreata dall'app), mentre l'ultima sincronizzazione conosceva dei file, **non** è una cancellazione di tutto: si riparte come con un remoto nuovo e i file locali vengono caricati di nuovo (messaggio "La cartella remota era vuota o nuova…"). Conseguenza voluta: cancellare **tutti** i brani su un dispositivo non si propaga agli altri (al primo giro li ricaricano).
- Se si chiede una sincronizzazione mentre ne è in corso un'altra (es. salvataggio durante la sincronizzazione automatica) viene eseguita subito dopo, non persa.
- **Operazioni sui file durante una sincronizzazione** (dalla 0.94.1, `FileOps.files_moving`): cancellare, rinominare o spostare brani e cartelle **mette in pausa** la sincronizzazione: quella in corso si ferma dopo il file che sta trattando (il suo avanzamento è salvato), nessuna parte finché l'operazione non è finita, e subito dopo ne riparte una che prosegue da lì. Prima la cancellazione di una cartella aspettava la fine della sincronizzazione, che su una libreria grande poteva durare minuti, e poi rinunciava.
- **Cartella cancellata, subito anche sul remoto** (dalla 0.95, `Syncer.delete_folder`, `DriveProvider.delete_folder`): cancellando una cartella della libreria sincronizzata, mentre la sincronizzazione è in pausa l'app la cancella anche sul remoto **in un'operazione sola** (su Drive una chiamata che la mette nel cestino con tutto il contenuto, 30 giorni per recuperarla) invece di lasciare alla sincronizzazione una cancellazione per file; il manifest dimentica quei file. Solo se è sicuro: ogni file del remoto in quella cartella è la revisione dell'ultima sincronizzazione (nessun altro dispositivo l'ha cambiato o ci ha aggiunto qualcosa); altrimenti, o senza rete, se ne occupa la sincronizzazione normale file per file, dove una modifica vince sulla cancellazione. Sugli altri dispositivi la cancellazione arriva come sempre (i file vanno nel loro cestino).
- **Offline**: se il remoto non è raggiungibile (per il provider cartella: la cartella non esiste, es. disco scollegato) non cambia nulla e l'indicatore lo segnala; il lavoro fatto nel frattempo non ha bisogno di una coda: alla sincronizzazione successiva risulta semplicemente "cambiato rispetto all'ultima volta".
- Le cancellazioni arrivate dal remoto spostano i file nel **cestino** (`…/trash/AAAA-MM-GG/…`), mai cancellati del tutto.
- **Cartelle svuotate**: la sincronizzazione lavora file per file, quindi una cartella rinominata (o svuotata) su un dispositivo arriva come "file cancellati + file nuovi". A fine giro le cartelle **rimaste vuote per colpa delle cancellazioni di questo giro** vengono tolte, dalla più profonda: in locale quelle svuotate da cancellazioni remote, sul remoto quelle svuotate da cancellazioni locali (cartella: `rmdir`; Google Drive: nel cestino di Drive, solo se Drive conferma che non contiene **nulla**, nemmeno file che l'app non sincronizza, come un PDF messo a mano). "Vuota" = nessun file a parte un `.DS_Store` del Finder; un segnaposto iCloud o un altro file la tiene. Le cartelle vuote create apposta (*Nuova cartella*) non vengono toccate. Se un altro dispositivo modifica offline un brano della cartella rinominata, al ritorno vince la modifica: il brano ricompare nella vecchia cartella (nessuna perdita). Rinominare una cartella grande costa una cancellazione e un caricamento per file (lo spostamento nativo di Drive è un'ottimizzazione possibile).
- Un caricamento che trova il remoto cambiato nel frattempo (revisione diversa da quella attesa) si rimanda alla sincronizzazione successiva, che lo tratta come conflitto se serve.
- Il provider cartella usa come revisione data di modifica e dimensione del file remoto.
- **File iCloud tolti dal disco**: su macOS meno recenti iCloud sostituisce un file "ottimizzato" con un segnaposto nascosto `.Titolo.chs.icloud`. Il provider cartella lo elenca come file **presente ma non disponibile** (mai come cancellato) e ne chiede il download (`brctl download`); finché non è leggibile il file resta com'è: se in locale non è cambiato si considera invariato, altrimenti si rimanda (nessuna copia scaricata, nessun caricamento sopra una versione che non si può leggere).

**Quando si sincronizza.** All'avvio, tornando alla libreria, dopo ogni salvataggio, ogni 5 minuti mentre l'app è aperta, e con **Sincronizza ora** (Impostazioni, o l'icona della nuvola nella barra della libreria). Si sincronizza in background. I file aperti nell'editor **con modifiche non salvate** non vengono toccati (li tratta la sincronizzazione dopo il salvataggio, eventualmente come conflitto); quelli aperti senza modifiche si ricaricano se ne arriva una versione nuova.

**Stato.** Icona nella barra della libreria, con un colore per stato (`sync_look`): **arancio e girevole** = in corso, **verde** (nuvola con la spunta) = completa, **rosso** (avviso) = conflitti, errori o accesso scaduto, **grigio** = non raggiungibile (nuvola sbarrata) o non ancora sincronizzata (nuvola). Il suggerimento dice lo stato e i **brani** (`Syncer.progress`, solo `.chs`): in corso quelli esaminati sul totale, aggiornati ogni secondo; alla fine l'ora e quanti sono allineati sul totale. Lo stesso testo è nelle Impostazioni. I conflitti vengono anche annunciati con un messaggio; le copie di conflitto si vedono e si cercano nella libreria come gli altri brani. Dalla 0.65.1, mentre lavora da più di un paio di secondi, sull'icona c'è un **bollino con l'avanzamento** (`234/500` brani), aggiornato ogni secondo: serve soprattutto su tablet e telefono, dove il tooltip non si vede.

**Usare una cartella cloud senza sincronizzazione dell'app** (solo desktop): si può anche scegliere direttamente come *Cartella dei brani* una cartella di iCloud Drive / Google Drive per desktop. Funziona, ma offline dipende dal client del cloud: iCloud con "Ottimizza spazio Mac" può togliere i file dal disco, Google Drive in modalità "streaming" li scarica solo all'apertura (va scelto "rendi disponibile offline" / "mirroring"). Con la sincronizzazione dell'app la copia locale c'è sempre.

### 8.3c Sito, documentazione e pubblicazione

- **Repository GitHub**: licenza **GPL-3.0-or-later** (`LICENSE`, `pyproject.toml`); il `README.md` (in inglese) è la home del repository (funzioni, immagini, avvio rapido, struttura, sviluppo), con il link alla versione italiana `README.it.md` e ritorno; si aggiornano insieme. Fuori da git: `src/google_client.json`, `.flet/` (dati dell'app in sviluppo, compresa la copia della libreria sincronizzata), `out/`, `build/`.
- **Pubblicazione**: la cronologia di sviluppo (ramo locale `main`) non viene pubblicata. `tools/publish_github.sh [messaggio]` crea sul ramo locale `github` **un solo commit** con i file attuali di `main` (padre: la pubblicazione precedente; niente se non è cambiato nulla; rifiuta se ci sono modifiche non committate); poi `git push origin github:main`. Su GitHub si vede quindi una cronologia di versioni pubblicate.
- **App desktop scaricabili**: un'etichetta `v<versione>` (creata da `tools/publish_github.sh` sul commit pubblicato) fa partire `.github/workflows/release.yml`, che su macchine GitHub esegue `flet build` per **macOS** (universale arm64 + x86_64), **Windows** e **Linux** e allega a una *Release* `ModernSheet-macos.zip`, `ModernSheet-windows.zip`, `ModernSheet-linux.tar.gz` (nomi fissi: il sito usa i link `releases/latest/download/…`). **Build fallite**: le build sono indipendenti (`fail-fast: false`, Android in un job a parte) e la Release si crea con i file delle build riuscite, anche se altre falliscono; le sue note elencano solo i file presenti e dicono quali piattaforme mancano (nessun file: nessuna Release). La pagina Download mostra **versione e data** dell'ultima Release e, in ogni scheda, il file preso dalla **Release più recente che lo contiene**, con versione, data di caricamento e dimensione: così una piattaforma la cui build è fallita resta alla versione precedente e la scheda lo dice ("la build della 0.45.0 per questa piattaforma non è riuscita"). I dati si leggono all'apertura da `api.github.com/repos/…/releases` (`docs/assets/releases.js`, testo inserito come testo, mai come HTML) e ogni pulsante riceve il link diretto a quel file; se GitHub non risponde le righe non compaiono e i pulsanti restano sui link `releases/latest/download/…` (Android: il link di riserva). **Solo la piattaforma del visitatore**: `docs/assets/download.js` riconosce il sistema (iPad e iPhone, anche quando iPadOS si presenta come Mac; Android; Windows; macOS; Linux; i Chromebook no) e mostra solo la sua scheda, con la riga "Download per …" e il link *tutte le piattaforme* (`#all` nell'indirizzo, condivisibile; da lì *solo …* torna alla scheda). Senza JavaScript, con un sistema non riconosciuto o con `#all` si vedono tutte le schede; le istruzioni di installazione restano per tutte. Le app **non sono firmate**: la pagina Download spiega come aprirle (macOS: *clic destro › Apri*; Windows: SmartScreen *Esegui comunque*). Il client OAuth di Google arriva dal secret `GOOGLE_CLIENT_JSON`; senza, le app funzionano ma senza Google Drive. Il secret di GitHub tiene il file fuori dal repository, ma il client finisce comunque dentro le app pubblicate (vedi §8.3b: non è un segreto vero). Si può avviare anche a mano dalla scheda *Actions* (solo artefatti, senza Release).
- **APK Android** (sperimentale): compilato da `release.yml` in un job separato (`flet build apk --split-per-abi`, si pubblica la versione arm64 come `ModernSheet-android.apk`) e firmato con la **chiave di rilascio** del progetto, così ogni versione si installa sopra la precedente. La chiave (`.jks`, PKCS12, alias `modernsheet`) la crea e la conserva l'autore, fuori dal repository; arriva alla pipeline dai secret `ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_ALIAS` (le password passano per variabili d'ambiente, mai sulla riga di comando). Senza secret il job viene saltato; un suo errore non blocca la Release delle app desktop. Fino alla 0.42 l'APK era compilato a mano con la chiave di debug di un Mac e caricato su Google Drive: chi l'ha installato deve disinstallarlo una volta (firma diversa). **Google Play**: lo stesso job compila anche l'`.aab`
  (artefatto del workflow, mai un file della release); con il secret `GOOGLE_PLAY_SERVICE_ACCOUNT_JSON` (chiave di un
  service account di Google Cloud con la *Google Play Android Developer API* attiva, invitato in Play Console con i
  permessi di rilascio per l'app) un'etichetta `v<versione>` lo carica su Google Play nel canale della variabile
  `PLAY_TRACK` (predefinito `alpha`, il test chiuso), con la versione come nome della release. Mai con l'avvio a mano;
  un errore non blocca la release.
- **Pacchetto MSIX** (Windows, per il Microsoft Store): `tools/make_msix.py` impacchetta la cartella di `flet build windows`
  con un `AppxManifest.xml` (app desktop *full trust*, accesso a Internet, associazione dei file `.chs`) e le icone
  ricavate da `src/assets/icon.png`; l'identità del pacchetto viene dalle variabili di GitHub `MSIX_IDENTITY_NAME`,
  `MSIX_PUBLISHER`, `MSIX_PUBLISHER_DISPLAY_NAME`. Il `.msix` non è firmato (lo firma lo Store) ed è un artefatto del
  workflow, non un file della release; la versione è quella dell'app con `.0` in fondo. **Invio automatico allo Store**:
  con le variabili `MSSTORE_APP_ID` (Store ID), `MSSTORE_TENANT_ID`, `MSSTORE_SELLER_ID`, `MSSTORE_CLIENT_ID` e il secret
  `MSSTORE_CLIENT_SECRET` (applicazione Microsoft Entra con ruolo *Manager* nel Partner Center), un'etichetta `v<versione>`
  carica il `.msix` come nuovo invio e lo manda alla certificazione (`msstore publish`, Microsoft Store Developer CLI, che vuole un progetto che riconosce: gli si passa il progetto Flutter
  lasciato da `flet build` in `build/flutter`, con il `.msix` da `--inputDirectory`);
  va online secondo le opzioni dell'invio (subito dopo la certificazione o con *Publish now*). Mai con l'avvio a mano;
  un errore non blocca la release (il `.msix` resta l'artefatto da caricare a mano). Chi ha l'app la riceve aggiornata dallo Store. **Una submission alla volta**: lo Store rifiuta un invio ("Conflict") mentre la submission precedente è ancora in certificazione, e non accetta una versione che ha già; `tools/msstore_submit.sh` (usato dal workflow di release e da quello di recupero) controlla prima lo stato (`msstore submission status` / `get`) e in quei casi non invia nulla. Il workflow **`msstore-retry.yml`** (ogni 4 ore e a mano) prende l'ultima release, l'artefatto `microsoft-store` del suo run (il `.msix` e il `pubspec.yaml` del progetto Flutter, che la CLI vuole riconoscere) e lo invia appena lo Store è libero; di solito finisce in pochi secondi senza fare nulla. Con l'opzione dello Store *pubblica appena certificata* una versione va online da sola.
- **Test automatici**: `.github/workflows/tests.yml` esegue `--check` sugli esempi e `pytest` a ogni push e pull request, con Python 3.10 (il minimo) e 3.13.
- **Sito** `https://modernsheet.app` su **GitHub Pages** (sorgente: ramo `main`, cartella `docs/`; dominio in `docs/CNAME`). È HTML statico generato da `python tools/build_site.py` a partire da `site/`: un modello comune (`site/template.html`) e pagine Markdown in **italiano** (`site/it/`) e **inglese** (`site/en/`), con intestazione `title`, `slug`, `nav`, `other` (la pagina corrispondente nell'altra lingua) e `description`. Pagine: home, download, guida all'app, il formato `.chs`, importazione da chordsheet.com, **changelog** (le versioni pubblicate, dalla più recente, con il link alla Release di GitHub e un'ancora `#v<versione>` per ognuna; le versioni solo locali non compaiono: una pubblicazione che ne raccoglie più d'una le riassume insieme), privacy. La radice `/` porta a `/it/` o `/en/` secondo la lingua del browser; il generatore scrive anche `404.html`, `sitemap.xml`, `robots.txt` e `.nojekyll` (niente Jekyll). Stile in `docs/assets/style.css`, nel linguaggio dello spartito: titoli in **MS Hand Script** (la grafia dei titoli dei brani), testo in **Atkinson Hyperlegible Next** (SIL OFL, in `docs/assets/fonts/` come `.woff` con la sua licenza), il blu dei box delle sezioni per link e pulsante principale, bordeaux solo per l'etichetta *Beta* accanto al nome e la pagina corrente; nella home le funzioni sono una riga di battute (stanghette fra le voci, doppia stanghetta finale; una sotto l'altra sul telefono) e l'esempio in apertura è uno spartito disegnato dal motore, che compare da sinistra a destra (fermo con *riduci movimento*) (tema chiaro e scuro automatico, gli spartiti sempre su carta bianca, menu a scomparsa sotto i 960 px, voci mai a capo, nessuna risorsa esterna, tranne Google Analytics dopo il consenso, vedi sotto); accanto agli esempi di `.chs` della pagina del formato (blocchi marcati `{ .chs .render }` nel Markdown) lo **spartito disegnato dal motore stesso** durante la costruzione del sito (`tools/build_site.py`: parse → impaginazione → SVG ritagliato, su una pagina larga 440 pt perché resti leggibile accanto al codice; i frammenti ricevono una sezione senza etichetta e l'intestazione `{key: C}` `{time: 4/4}`; un esempio con warning ferma la costruzione), con i font dell'app copiati in `docs/assets/fonts/`; sotto il codice sul telefono; nei blocchi di codice un'**icona di copia** in basso a destra, dentro il riquadro (`docs/assets/copy.js`: copia il testo esatto negli appunti, con ripiego per i browser senza Clipboard API; per un istante diventa una spunta verde; etichetta "Copia"/"Copy" come suggerimento e per i lettori di schermo; sempre visibile sugli schermi touch); immagini in `docs/assets/img/` (spartiti dagli esempi, schermate dell'app con i soli brani di esempio).
- **Home** (dal 16 dicembre 2026): l'app per tutto il percorso di un brano, dal primo accordo al palco. Sotto il titolo lo
  spartito disegnato dal motore (`.chs .render`), poi quattro parti aperte da un riquadro come i box delle sezioni
  dell'app (`.part`, `.box` in `docs/assets/style.css`), con testo e immagine alternati: **Scrivi** (l'editor),
  **Raccogli** (la libreria, i formati che accoglie come etichette rosse `.badges`: PDF, ChordPro, testo e accordi,
  iReal Pro, chordsheet.com, MusicXML), **Annota** (le note sopra un PDF), **Suona** (la setlist); poi lo spartito dal
  vivo. Le immagini dell'app (`docs/assets/img/app-*-{it,en}.jpg`) si rifanno con l'app vera a misura di iPad, su una
  libreria di prova con gli esempi rinominati, artisti inventati, file esterni e una setlist.
- **Pubblico del sito**: il sito è per chi **usa** l'app (installazione, guida, formato `.chs`, privacy, novità).
  I dettagli per sviluppatori stanno solo su GitHub: avvio dai sorgenti, `flet build`, riga di comando, lo strumento
  di importazione da chordsheet.com (`tools/chordsheet_import/README.md`), la specifica (la configurazione delle API
  Google e la procedura di pubblicazione non sono più nel README, dal 30 novembre 2026). Il sito può solo rimandare a GitHub. Eccezione: la pagina privacy dichiara l'uso delle API
  di Google (permesso `drive.file`, *Limited Use*), come richiede Google per la schermata di consenso.
- **Statistiche del sito** (dal 30 novembre 2026): Google Analytics 4, solo con il **consenso**. Con l'ID di misurazione in `GA_ID` (`tools/build_site.py`; vuoto = niente statistiche e niente banner) ogni pagina carica `docs/assets/consent.js`: alla prima visita un riquadro in basso con *Rifiuta* e *Accetta*, dello stesso peso; prima della scelta non si carica niente da Google e non si scrive nessun cookie; con *Accetta* si carica `gtag.js` (IP anonimo, segnali pubblicitari e personalizzazione disattivati); la scelta resta nel browser (`localStorage`), e il link **Cookie** nel piè di pagina riapre il riquadro (ritirare il consenso cancella i cookie `_ga` e ricarica la pagina). Solo il sito: l'app non ha statistiche. La pagina privacy (it/en, *Statistiche del sito*) lo descrive.
- La pagina **privacy** descrive i dati trattati (tutto sul dispositivo; Google Drive con `drive.file`; l'app non si collega ad altri servizi) ed è quella da indicare nel *Branding* della schermata di consenso Google insieme alla home.
- Repository: `https://github.com/supermariolabs/modernsheet` (`REPO` in `tools/build_site.py`, link nel README); autore dei commit pubblicati con l'indirizzo *noreply* di GitHub.

### 8.4 Limiti noti e cose da verificare sul dispositivo

- **Provato su desktop (macOS), non ancora su iPad/Android**: libreria, editor e anteprima sono stati verificati in una finestra reale (schermate catturate dall'app); su tablet e telefono vanno controllati il comportamento grafico di Flutter e la tastiera a schermo nell'editor.
- **Editor con evidenziazione**: il testo colorato sta sotto un campo trasparente; i due devono avere font, interlinea e spaziatura identici (`letter_spacing` 0, perché il tema Material ne aggiunge 0,5 ai campi di testo) e il campo disegna le righe 4 px più in alto (`HIGHLIGHT_SHIFT`, misurato su macOS): da ricontrollare su iPad/Android. La posizione del popup di completamento è calcolata simulando l'a capo tra le parole con il font a spaziatura fissa (`syntax.caret_row_col`), con una colonna di margine: al più il popup finisce una riga più in basso, mai sopra la riga del cursore. Con la tastiera a schermo Tab e frecce possono mancare: resta il tocco sul suggerimento.
- **Posizione verticale dei testi**: calcolata dalle metriche del font (§7); se su un dispositivo un font risultasse spostato di qualche pixel, si corregge in `screen.py` con un fattore per font.
- **Cartella dei brani su mobile**: su desktop la cartella scelta si legge e si scrive direttamente. Su iPad il percorso restituito dal selettore è valido solo finché l'app ha l'accesso alla cartella (*security-scoped*), su Android servono i permessi di archiviazione: per questo su mobile la libreria sta dentro l'app (**modalità store**, §8.6, dalla 0.50).
- **MusicXML su mobile**: un `.chs` aperto dal selettore di file del telefono/tablet arriva da solo, senza la sua cartella, quindi i `{musicxml: …}` non si trovano. Soluzione (0.51): il brano viaggia come **`.zip`** con i suoi MusicXML (§8.6, *Archivi .zip*).
- **Dimensione dell'app**: il runtime di Flutter + Python aggiunge decine di MB rispetto a un'app nativa.
- **Prestazioni**: impaginazione e disegno di un brano di 3 pagine in ~0,2 s su desktop; da misurare sui dispositivi.
- **MIDI** (§8.2b): provato su macOS (porta virtuale e tastiera USB); su iPad (CoreMIDI, stesso codice) e su Windows/Linux non ancora: da verificare con TestFlight e con le build desktop. Android non supportato.

### 8.5 Requisiti dell'app (da dettagliare)

- **Formato**: `.chs` come unico formato di salvataggio.
- **Viste**: *staff* (questa spec) e *classica* (testo con accordi sopra, durate ignorate, testo mai troncato), commutabili con un tocco.
- **Richiami**: modalità **espansa** (come nel PDF) o **compatta** (solo intestazione "▶ Ritornello ×2" + nota).
- **Mappa del brano** generata da sezioni e richiami (es. `Intro – Strofa 1 – Ritornello ×2 – …`) mostrata in alto e usata per saltare tra le sezioni.
- **Validazione nell'editor**: i warning di §2.11 mostrati accanto alla riga.
- Da definire: libreria/setlist, sincronizzazione, autoscroll, modalità palco/tema scuro, import (ChordPro, testo, PDF).

### 8.6 Modalità store (iPad, iPhone, Android, Mac App Store)

**Problema principale, comune a iOS e Android: l'accesso alle cartelle.** Negli store l'app è isolata
(*sandbox*): una cartella scelta dall'utente resta accessibile solo finché l'app è aperta, a meno di salvarne il
permesso (*security-scoped bookmark* su Apple, URI persistente del selettore su Android), mentre l'app salva solo
il percorso (`settings.library_root`). Su Android il permesso "accesso a tutti i file" (`MANAGE_EXTERNAL_STORAGE`)
è concesso solo a gestori di file, backup e simili: per un'app di spartiti sarebbe rifiutato. Soluzione per le
versioni mobili: **libreria dentro l'app** (cartella documenti dell'app, visibile in *File* su iPad), **import ed
export** dei brani (anche `.zip` con i MusicXML, §8.4), sincronizzazione con **Google Drive** (già funzionante).
Su desktop la libreria su cartella resta com'è.

**Modalità store** (dalla 0.50; `library.store_mode`): attiva su iPad/iPhone, Android e in una build del Mac App
Store (processo in sandbox: macOS imposta `APP_SANDBOX_CONTAINER_ID`); desktop normale e Mac con Developer ID restano
come prima. La stessa app, senza versioni separate:

- **Libreria**: sempre quella dell'app; un `library_root` salvato da una versione precedente è ignorato
  (dopo un riavvio non sarebbe leggibile). Su **iPad/iPhone** la libreria "Modern Sheet" sta nella cartella
  **Documenti** dell'app (`StoragePaths.get_application_documents_directory`), che con `UIFileSharingEnabled` e
  `LSSupportsOpeningDocumentsInPlace` (`[tool.flet.ios.info]` in `pyproject.toml`) l'app **File** mostra in
  *Sul mio iPad › Modern Sheet*: i brani si possono trascinare dentro e fuori. Una libreria creata prima nei dati
  nascosti dell'app viene spostata lì una volta (`library.move_library`). Su **Android** resta nei dati dell'app
  (Android non mostra le cartelle delle app): i brani entrano con *Importa* ed escono con *Condividi* o Google Drive.
- **Impostazioni**: la riga *Cartella dei brani* dice dove sta la libreria, senza pulsanti; *Cartella per i PDF* e
  la sincronizzazione su cartella non compaiono (resta **Google Drive**; un `sync_mode = folder` salvato è ignorato).
- **File in uscita**: *Esporta PDF* e *Salva con nome › Altra posizione* passano sempre dal dialogo di sistema con il
  contenuto (nessuna cartella ricordata); su iPad/iPhone e Android il pulsante **Condividi** dell'editor manda il PDF
  (come mostrato: trasposizione e opzioni comprese) o il sorgente `.chs` al foglio di condivisione (Mail, File,
  AirDrop, WhatsApp…). Su iPad il foglio parte dal pulsante (`share_position_origin`, obbligatorio nei popover).
- **File in entrata**: *Importa file .chs o .zip* (un `.chs` da solo arriva come contenuto, senza i MusicXML
  citati; con uno `.zip` arrivano anche quelli).
- `ITSAppUsesNonExemptEncryption = false` (solo HTTPS) evita la domanda sulla crittografia a ogni invio.

**Archivi .zip** (dalla 0.51, su tutte le piattaforme; `library.song_zip`, `library_zip`, `import_zip`):

- **Un brano**: nel menu *Condividi* dell'editor, *Brano con MusicXML (.zip)*: il sorgente (com'è nell'editor) e i
  MusicXML che cita, uno accanto all'altro in cima all'archivio; un riferimento esterno (`../shared/x.musicxml`) è
  salvato come `x.musicxml` e riscritto, così l'archivio si apre ovunque; i file mancanti si saltano. Su
  iPad/iPhone e Android va al foglio di condivisione, su desktop al dialogo di salvataggio.
- **La libreria**: *Impostazioni › Cartelle › Esporta la libreria (.zip)* (`Modern Sheet AAAA-MM-GG.zip`): tutti i
  `.chs` e i MusicXML (`.musicxml`, `.xml`, `.mxl`, le stesse estensioni della sincronizzazione) con le cartelle,
  senza file nascosti né cestino. Serve da backup o per passare a un altro dispositivo senza Google Drive.
- **Una cartella** (dalla 0.67.1, menu ⋮ della cartella nella libreria › *Esporta in .zip*, `library.folder_zip`,
  `<cartella>.zip`): i suoi `.chs` con le sottocartelle e i MusicXML che contiene, senza file nascosti; un MusicXML citato
  da fuori della cartella (`../shared/x.musicxml`) va accanto al brano e il riferimento è riscritto, come per un brano,
  così l'archivio si apre ovunque (i file nella libreria non cambiano). Una cartella senza brani: un messaggio, nessun
  file. Reimportato, è una cartella nuova con gli stessi brani. Le cartelle degli esempi non hanno il menu.
- **Importazione** (*Importa* nella barra della libreria, nella cartella aperta, mai sovrascrivendo): con **un solo
  brano** come *Importa file .chs* (nome libero, MusicXML dall'archivio copiati accanto, poi il brano si apre); con
  **più brani** (per esempio una libreria esportata) in una **nuova cartella** con il nome dell'archivio ("Modern
  Sheet 2" se esiste già), cartelle comprese. Una sola cartella che contiene tutto (come la crea il Finder) si
  toglie.
- **Sicurezza**: si estraggono solo `.chs` e MusicXML con percorsi relativi; nomi assoluti, `..`, lettere di unità,
  file nascosti e `__MACOSX` si scartano; oltre 5000 file o 200 MB non compressi l'archivio è rifiutato prima di
  scrivere qualcosa (`BadZip`, come un file che non è uno zip o uno zip senza brani: messaggio con il motivo).

**Google Drive su iPad/iPhone** (dalla 0.52; `App.local_copy`): la copia locale della libreria sincronizzata sta
anch'essa nella cartella Documenti, visibile in *File* come *Sul mio iPad › Modern Sheet › Modern Sheet (Google Drive
· account)*: una per cartella su Drive e account, come le cartelle di stato (manifesto e cestino restano nei dati
nascosti). Una copia creata prima in `sync/<hash>/library` viene spostata lì una volta. Altrove (desktop, Android)
resta in `sync/<hash>/library`; la sincronizzazione su cartella non cambia. Le impostazioni dicono dove trovarla
(*Sul mio iPad › Modern Sheet › nome della cartella*: l'app File mostra la cartella Documenti con il nome dell'app).

Resta da fare: prove su iPad e Android veri.


## 9. Importazione da Chord Sheet Maker (chordsheet.com)

Il convertitore è `src/modernsheet/chordsheet_com.py`, usato dall'app e dallo strumento a riga di comando.

**Nell'app** (dalla 0.63; dalla 0.108 nella finestra *Importa*, §8.2g): un file **`.txt`** con il sorgente **oppure** il **link pubblico** di un brano
(`https://www.chordsheet.com/public/CODICE`), uno disattiva l'altro. **Nessun login.** Dal link si prende solo il codice
(`public_code`) e, premendo *Importa*, si fa **una sola richiesta** alla pagina che il sito indica come SOURCE
(`/public/source/CODICE`, `fetch_public`): sorgente, titolo e artista. Tonalità, BPM e metro non ci sono, né lì né nel
testo. Nessun elenco, nessuna ricerca, nessuno scaricamento in serie. Il brano va nella cartella aperta, senza sovrascrivere,
con il link come commento e `import_warn` se c'è qualcosa da controllare. Il `robots.txt` del sito esclude `/public`
per i crawler: qui la richiesta è una, e la fa l'utente. Il login (`account.py`) resta **fuori dall'app**, per le regole degli
store sui servizi di terzi (§8.6); un test lo controlla.

**Riga di comando** (`chordsheet_cli.py`, pacchetto `tools/chordsheet_import/`, che `flet build` non include): lo strumento ha **due modalità**, scelte da solo in base all'argomento di `convert`:

**Testo sorgente** (`chordsheet_com.convert`): il testo del campo **"Chords"** salvato in un file. Contiene solo la musica:
tonalità, BPM, metro, caption e tag stanno in campi separati del sito e **restano vuoti** (metro 4/4). Si possono
aggiungere a mano come **righe d'intestazione** in cima al file (`Title:`, `Artist:`, `Key:`, `BPM:`, `Time:` — anche in
italiano: `Titolo`, `Artista`, `Tonalità`, `Tempo`, `Metro`) o come opzioni. Dalla 0.86.1 le righe d'intestazione si
possono scrivere anche **come commenti** (`# Key: E Major`), con i nomi delle proprietà del sito: `Time signature` (`4:4`),
`Small caption` e `Annotation` (insieme diventano il sottotitolo), `Tags` (→ `{tags}`); la tonalità anche come sul sito
(`C# Minor` → `C#m`, anche con le alterazioni fra parentesi: `E Minor (1 #)` → `Em`), un valore `-` è un campo vuoto. Gli altri commenti di questo tipo in cima (`# Progress: draft`,
`# Remark: …`) restano come commenti del brano. Vale per l'importazione e per le bozze (§2.2c): è il formato dei file del
backup di un account (uno strumento privato, fuori dal repository).

**URL** di un brano (`https://www.chordsheet.com/song/…`, anche anteprima PNG/PDF, sorgente o modifica): serve l'accesso
(`--email`, password chiesta come per `account`); si leggono il sorgente e le **proprietà**.

```
python chordsheet_cli.py convert brano.txt                   # → brano.chs
python chordsheet_cli.py convert --pdf brano.txt             # → brano.chs + brano.pdf
python chordsheet_cli.py convert *.txt -o convertiti/ --key G --time 3/4
python chordsheet_cli.py convert https://www.chordsheet.com/song/12345/titolo --email me@example.com -o convertiti/
```

**Proprietà** (modalità URL e `account`, `parse_properties`): dalla pagina `/song/advanced-edit/<id>`, che viene solo
letta, mai inviata: Key → `{key}`, BPM → `{tempo}`, Time Signature → `{time}`, Small Caption e Annotation → `{subtitle}`,
Tags → `{tags}`; i campi vuoti non si scrivono. Un brano **trasposto** sul sito, un BPM riferito a una figura diversa
dalla semiminima o una pagina illeggibile lasciano una nota e il tag `import_warn`: gli accordi restano quelli del sorgente.

**Dal proprio account** (`account`, modulo `account.py`, solo libreria standard):

```
python chordsheet_cli.py account me@example.com -o ~/Brani/chordsheet --list     # elenco (* = già nella cartella)
python chordsheet_cli.py account me@example.com -o ~/Brani/chordsheet            # scarica i brani nuovi
python chordsheet_cli.py account me@example.com -o ~/Brani/chordsheet --match blues
```

1. **Accesso**: la password si chiede nel terminale (senza mostrarla) e **non viene mai salvata**; i cookie della
   sessione restano in memoria. Il login è quello del sito (modulo Symfony: `_username`, `_password`, `_csrf_token`
   letto dalla pagina `/login`); credenziali sbagliate o sito irraggiungibile → messaggio ed exit 1.
2. **Scelta**: tutti i brani dell'account (dalla pagina "My Chord Sheets"), filtrabili con `--match` (titolo o
   artista). I brani **già importati** nella cartella `-o` (riconosciuti dal commento `# chordsheet.com: /song/<id>/…`)
   sono segnati con `*` in `--list` e saltati, salvo `--again`.
3. **Importazione**: i sorgenti si leggono **uno alla volta** dalla pagina "view source" (`/song/source/<id>`), con
   una pausa di 0,25 s tra una pagina e l'altra per non pesare sul sito, e le proprietà come sopra; ognuno è convertito come qui sotto e scritto
   senza sovrascrivere ("Titolo 2.chs"…), con il commento `# chordsheet.com: /song/<id>/<slug>` e il tag
   **`import_warn`** se la conversione lascia note o warning (o il foglio è vuoto). Alla fine un riepilogo
   (importati, da controllare, non letti; exit 1 se qualcuno non è stato letto). Con la cartella dentro la
   libreria dell'app, i brani compaiono al prossimo aggiornamento e si sincronizzano come gli altri.

chordsheet.com **non ha un'API**: l'importazione legge le stesse pagine di un browser e va adattata se il sito cambia. Provata (lettura e conversione) su 241 brani di un account reale: 230 puliti, 11 con `import_warn` (7 fogli vuoti, 2 scritti in ChordPro, 2 con errori nel sorgente originale).

**Da file** (pulsante **"Da file .txt…"** nella stessa finestra): il testo del campo "Chords" in un file `.txt`, convertito e aperto nell'editor; **"Salva"** per tenere il sorgente convertito. Le note di conversione compaiono sopra lo spartito e in testa al file `.chs` come commenti.

| chordsheet.com | `.chs` |
|---|---|
| `A B C D` (una battuta per accordo) | `\| [A] \| [B] \| [C] \| [D] \|` |
| `Dm7_G7` (più accordi nella battuta) | `\| [Dm7] [G7] \|` (divisione in parti uguali, §2.5) |
| `\|\|` | `\|\|` |
| `(A B)`, `\|:A B:\|`, `(A B)x3`, `(A B)3x` | `\|: … :\|`, `:\| x3` |
| `(A B 1. C D 2. E F)`, `1.-3.+5.` | casse di volta `{volta: 1}` … `:\|` `{volta: 2}` … (§2.7); una volta può stare su più righe |
| `(A B 1. C) D` (la sola 1ª volta) | `{volta: 1} [C] :\|` e la musica prosegue; se l'unica volta scritta è un'altra (`4.`) manca il punto di ritorno: segnalato |
| `%` | battuta vuota (= `%`); se la battuta precedente aveva più accordi, viene **copiata** (senza le annotazioni) |
| `%%`, `%N` | copia delle 2 / N battute precedenti |
| `*` (accordo da decidere) | battuta vuota (segnalato) |
| `r1`, `r2`, `r4` | stop `[N.C.]`, `[N.C.:2]`, `[N.C.:1]` (frazione della battuta; v1: `[/]`) |
| `N.C.` | `[N.C.]` (v1: `[/]`) |
| `3:4` in linea | `{time: 3/4}` |
| `= Titolo` | nuova sezione + doppia stanghetta prima; un titolo senza musica sotto (`= A + Chorus`) resta come sezione vuota, di cui si stampa il solo box: è la forma del brano |
| `: Titolo`, `<= A`, `+ Titolo` | nuova sezione (tipo dedotto dal nome: Intro, Verse/Strofa, Chorus/Ritornello, Bridge/Inciso, Solo, Outro/Coda…; altrimenti `part`) |
| `- testo`, `; testo` | righe di testo `{text: …}` (§2.8b; spazi multipli ridotti a uno) |
| `<- …`, `>- …`, `# commento` | commenti `#` nel `.chs` |
| Righe del sorgente | `{br}` all'inizio di ogni riga: le righe originali restano righe; `{bars_per_line}` = lunghezza di riga più frequente |
| `X` (rientro) | ignorato: le 2ª volte si allineano da sole (§2.7); una riga rientrata e senza numero dopo una volta, nello stesso ritornello, è la volta seguente (segnalato) |
| Numeri Nashville (`1 4 5 6m b7 5/7`) | accordi nella tonalità indicata (serve `Key`) |
| `$` (o `§`), `O` | `{segno}`, `{coda}` sulla battuta seguente (§2.8b) |
| `o`, `fine`, `D.C. …`, `D.S. …` | `{to_coda}`, `{fine}`, `{dc: …}`, `{ds: …}` sulla battuta precedente (`al coda` → `al Coda`) |
| `<C`, `<<C`, `C,,`, `C^` o `^` da solo, `Cfermata`, `Cdiamond`/`C<>` | `[<C]`, `[<<C]`, `[C,,]`, `[C~]` (il `^` da solo lega l'ultimo accordo), `[C fermata]`, `[C diamond]` (§2.4b) |
| `C?`, `[G_D+7]` (parentesi quadre attorno a uno o più accordi) | accordi opzionali `[(C)]` (§2.4b) |
| `A"1°"`, `Dm7 "a II-V-I"`, `%"ripeti"` (testo tra virgolette dopo un accordo o un `%`, anche con spazi) | annotazioni `[A "1°"]`, `[% "ripeti"]` (§2.4b); virgolette non chiuse: l'annotazione è la prima parola, gli accordi dopo restano (segnalato) |
| `*` o `X` **dentro** `_` (`*_B_*_*`: B sul 2° movimento) | `[_]` (v1: `[%]`): movimento libero, l'accordo precedente continua |
| `1.C`, `2.%)` (numero della volta attaccato all'accordo) | come `1. C`, `2. %)` |
| `( … ) x4` (numero di ripetizioni staccato) | `:| x4` |
| `X` (rientro, anche a metà o in fondo alla riga), `P0`…`P9` (palette colori) | ignorati |

Testi (lyrics) di chordsheet.com: stanno in una pagina separata del sito e non vengono importati.

---

## 9b. Decisioni per la versione 1.0 del formato

Prima che l'app esca dalla beta il formato `.chs` viene consolidato: dopo l'uscita ogni modifica incompatibile richiederà un formato v2 con conversione (§2.14). Qui le decisioni prese, una per punto (analisi del 26 novembre 2026).

| # | Questione | Decisione |
|---|---|---|
| 1 | `{comment}` / `{c}`: in ChordPro è stampato, nel `.chs` era nascosto | **Stampato**, sinonimo di `{text}` (0.47). Le note nascoste si scrivono con `#`. |
| 2 | Dove vale una direttiva (intestazione, sezione, "da qui in avanti") | **Una regola per le direttive di impaginazione** (`bar_width`, `notation`, `bars_per_line`): nell'intestazione valgono per tutto il brano, **fra le sezioni da lì in avanti** (le sezioni che seguono, finché non cambiano), **dentro una sezione solo per lei** (0.47; prima `bar_width` e `notation` fra le sezioni valevano per tutto il brano, anche all'indietro). Le direttive che descrivono il brano (`title`, `subtitle`, `artist`, `composer`, `tempo`, `capo`, `row_spacing`, `label_colors`, `section_colors`, `tuning`) vanno nell'intestazione: dopo l'inizio della prima sezione valgono comunque per tutto il brano, con un warning. `{key}` e `{time}` sono eventi musicali: prima della musica tonalità e metro del brano, dopo cambi (§2.8). |
| 3 | Unità delle durate nei tempi composti (oggi quarti anche in 6/8) | **La nota del denominatore** (0.47): quarti in 4/4, ottavi in 6/8 e 7/8, minime in 2/2; una regola per ogni metro, anche irregolare. Mezza unità è il minimo; le divisioni automatiche arrotondano a mezza unità. L'importazione da chordsheet.com scrive le durate in questa unità. |
| 4 | Volte che si chiudono a fine riga del sorgente | **Solo con un segno** (0.47): `:\|`, la volta seguente, `{volta_end}` o la fine della sezione. Gli a capo del file non cambiano mai la musica; una volta può occupare più righe. Nei brani esistenti nessuna volta si chiudeva solo per la fine della riga (verificato su 275 file). |
| 5 | Caratteri che non si possono scrivere nel testo (barra verticale, parentesi, graffe, virgolette nelle annotazioni) | **Barra rovesciata davanti al carattere** (0.47; elenco in §2.1, *Caratteri speciali come testo*). Aggiunta compatibile: prima la barra rovesciata non aveva significato. |
| 6 | Sinonimi italiani delle parole chiave | **Inglese più i termini musicali internazionali** (0.47): direttive e valori in inglese come in ChordPro (`title`, `key`, `start_of_verse`, `bar_width: fit`, `volta_end: hook`); restano i termini musicali italiani d'uso internazionale (`volta`, `fermata`, `segno`, `coda`, `fine`, D.C., D.S.). Nessun sinonimo italiano per direttive e valori: `{volta_end: chiusa}` / `closed` danno un warning (la parentesi si chiude comunque). I **tipi** di sezione restano liberi (anche `strofa`, `ritornello`…), riconosciuti per i colori per tipo; i nomi mostrati sono testo libero. |
| 7 | Forma delle sigle (qualità libera o canonica: `F#-`, `F#m`, `F#min`) | **Scrittura libera, resa uniforme** (0.47): le scritture equivalenti della qualità sono riconosciute e disegnate in un solo modo (`theory.normalize_quality`): `Maj7` `M7` `ma7` `Δ` → maj7; `-` `min` `mi` → m; `ø` `-7b5` → m7b5; `°` `o` → dim; `+` → aug; poi, con i simboli jazz, Δ – ø ° +. Il file resta come scritto; trasposizione e accordi non cambiano. |
| 8 | Estensione dei file (`.chs` provvisoria) | **`.chs`, definitiva.** Verificato il 26 novembre 2026: è usata anche da file di sistema o di vecchi programmi (InstallShield, Corel WordPerfect/Presentations, componenti Adobe, dati di Windows e di giochi), mai da formati di testo che un utente apre; i formati di spartito testuale usano altro (ChordPro: `.cho`, `.crd`, `.chopro`, `.chordpro`, `.pro`). Breve, già in tutti i brani e nella documentazione. |

---

## 9c. Importazione da iReal Pro

Il convertitore (`src/modernsheet/ireal.py`, solo libreria standard più il motore) legge i **link di iReal Pro**
(`irealb://`, anche il vecchio `irealbook://`), che contengono un brano o un'intera playlist, e scrive un `.chs` per
brano (mai sovrascrivendo: `new_song_path`). Dalla 0.63 è **nell'app** e resta nello strumento a riga di comando.

**Nell'app**: nella finestra *Importa* (dalla 0.108 l'unica, §8.2g) la **pagina `.html`** che iReal Pro esporta o il
**link**: una riga dice quali brani ha trovato e *Importa* si attiva solo se ce n'è almeno uno. Il trascinamento di file dal sistema non c'è: Flet non lo offre fra i controlli
di base. `ireal.import_text`: un brano va nella cartella
aperta e si apre; una playlist va in una **nuova cartella** con il suo nome; i brani da controllare hanno il tag
`import_warn`. Si importa **solo** ciò che l'utente incolla o sceglie: nessun catalogo, nessun download, nessun accesso
al forum di iReal Pro, nessun logo. Il modulo è isolato (lo usano solo `import_dialog.py` e, in `main.py`, `import_ireal`),
così si può togliere senza toccare il resto.

**Riga di comando** (`ireal_cli.py`, `tools/ireal_import/`): i link si passano come argomenti o dentro un file.

```
python ireal_cli.py "irealb://…" -o ~/Brani/ireal            # un link (brano o playlist)
python ireal_cli.py playlist.html -o ~/Brani/ireal --list    # elenco dei brani
python ireal_cli.py playlist.html -o ~/Brani/ireal --match blue --pdf
python ireal_cli.py playlist.html -o ~/Brani/ireal --literal      # struttura com'è scritta nel link
```

**Il link** (formato non documentato dagli autori; si segue quanto ricostruito da altri lettori open source): brani
separati da `===`, l'ultima parte senza `=` è il nome della playlist; campi separati da `=`:
`Titolo=Compositore==Stile=Tonalità=Trasposizione=1r34LbKcu7<musica>=Accompagnamento=BPM=Ripetizioni`. In `irealb://`
la musica è offuscata: blocchi di 50 caratteri con alcune posizioni scambiate (lo scambio è l'inverso di sé stesso) e
tre sostituzioni (`XyQ` = tre spazi, `LZ` = ` |`, `Kcl` = `| x`); `scramble` fa l'inverso, per i test.

**La musica**: una sequenza di **celle** (16 per riga dello spartito di iReal Pro); un accordo o uno spazio occupano
una cella, e le celle fra due accordi danno le **durate** (`[C:3] [G:1]`; nessuna durata quando dividono la battuta in
parti uguali, e arrotondate a movimenti interi, almeno uno per accordo, quando non vengono mezzi movimenti esatti).

| iReal Pro | `.chs` |
|---|---|
| `T44`, `T34`, `T68`, `T12` (12/8) | `{time}` nell'intestazione; dopo, cambio di metro nella battuta |
| `*A` `*B` `*C` `*D` / `*i` / `*V` | `{start_of_part: A}` … / `{start_of_intro: Intro}` / `{start_of_verse: Verse}` (anche `*v`) |
| `\|` `[` `]` `{` `}` `Z` | `\|`, `\|\|` (doppia), `\|:` `:\|`, `\|\|` finale |
| `N1` `N2` | `{volta: 1}` `{volta: 2}` |
| `S`, `Q` | `{segno}`; `Q` in una battuta ancora vuota, a inizio riga o sezione, dopo una stanghetta doppia, di ritornello o finale, o dopo un `{to_coda}` già incontrato = `{coda}`, altrove `{to_coda}`; le celle vuote di rientro prima della Coda non sono battute: il segno passa alla prima battuta vera |
| `<D.C. al Coda>`, `<D.S. al Fine>`, `<Fine>`, `<3x>` (anche `x3`, `(3xs)`) | `{dc: al Coda}`, `{ds: al Fine}`, `{fine}`, `:\| x3`; D.C. e D.S. vanno alla prima stanghetta doppia, di ritornello o finale entro 3 battute (iReal Pro scrive il testo dove c'è posto) |
| altri commenti `<…>`, accordo alternativo `(Db7)` | annotazione sull'accordo `[C7 "(Db7)"]`; più d'una sullo stesso accordo sono unite in una sola; scritta prima del primo accordo della battuta, va su quello |
| `f`, `n`, `x` | `fermata` (sull'accordo che segue, o sull'ultimo se è in fondo alla battuta), `[N.C.]` (v1: `[/]`), `[%]` |
| `p` (slash) | l'accordo prima continua; a inizio battuta `[/]` (v1: `[%]`; `ppG-7` → `[/] [Gm7]`). Se accordi e slash sono tanti quanti i movimenti, ognuno dura un movimento (`C, G p` in 3/4 → `[C:1] [G:2]`) |
| `r` (ripeti le due battute precedenti) | le due battute scritte per esteso (`.chs` non ha questo segno); `[%]` `[%]` se sono uguali fra loro |
| `^7` `^` `-7` `h7` `o7` `+` `-^7` | `maj7` `maj7` `m7` `m7b5` `dim7` `aug` `m(maj7)` (le altre qualità restano come sono); qualità scritte a mano fra asterischi, `C*-^*`, lette allo stesso modo |
| `W/E` (radice invisibile) | l'accordo precedente con il nuovo basso |
| tonalità `A-` | `{key: Am}` |
| `Y` `l` `s` `U` (impaginazione) | ignorati |

**La forma del brano** (predefinito; `--literal` la lascia com'è scritta nel link): molti spartiti di iReal Pro
scrivono per esteso parti che si ripetono, perché iReal Pro non ha richiami. Lo strumento le ricostruisce, solo fra
battute **identiche** (stesse sigle, durate e annotazioni, stesso metro) e senza ritornelli, volte o segni:
1. una sezione con un numero pari di battute (almeno 4) la cui seconda metà ripete la prima diventa `|: … :|`; se
   differiscono solo le ultime una o due battute, ritornello con 1ª e 2ª volta;
2. una sezione con la stessa etichetta della **prima** sezione così chiamata (quella che `{ref}` trova, §2.9) diventa
   `{ref: A}` se ha le stesse battute scritte per esteso, `{ref: A $once}` se è uguale a un solo giro del suo ritornello
   (le battute comuni e l'ultima volta), anche quando il ritornello c'è già nel link (`{*A … }` B A: l'ultima A è
   `{ref: A $once}`);
3. le sezioni coperte da un ritornello che ne abbraccia più d'una restano come sono.

Gli spazi da soli fanno una battuta solo fra due stanghette semplici: dopo `}` `]` `Z` sono il riempimento con cui
iReal Pro manda a capo la 2ª volta o la sezione seguente. Intestazione: commento con titolo e playlist, `{title}`,
`{subtitle}` (lo stile), `{composer}` (com'è scritto, di solito "Cognome Nome"), `{key}`, `{time}`, `{tempo}` (se c'è) e
`{tags: ireal}`; un simbolo sconosciuto viene saltato, annotato in un commento `# conversion note` e il brano riceve il
tag `import_warn`. Esempio: `examples-import/esempio_ireal.txt` → `esempio_ireal.chs` / `.pdf` (brano originale).

---

## 9d. Importazione da ChordPro

`src/modernsheet/chordpro.py` converte un **ChordPro standard** (`.cho` `.crd` `.chopro` `.chordpro` `.pro`, UTF-8 o Windows-1252) in `.chs`, dallo stesso comando *Da file…*; `{new_song}` → più brani. ChordPro dice su quale sillaba cade un accordo, non quanto dura: letto come spartito darebbe una battuta per accordo, cioè una struttura inventata. Per questo il brano convertito ha `{view: lyrics}` e il tag `chordpro`.

| ChordPro | `.chs` |
|---|---|
| `{t}` `{st}` `{soc}` `{eov}` `{sot}`…, `{meta: nome valore}` | direttive per esteso; `key` `time` `tempo` `capo` `columns` (1 o 2) solo con valori validi |
| `{start_of_chorus: X}` / `label="X"` | sezione con etichetta; ritornelli con lo stesso nome numerati ("Chorus 2") |
| `{chorus}` | `{ref: …}` dell'ultimo ritornello |
| `{c}` `{ci}` `{cb}` `{highlight}` | `{text}` |
| `[N.C.]`, `[*testo]`, `[(C)]` | `[N.C.]`, annotazione da sola `["testo"]`, accordo opzionale |
| righe di parole; `\|` `{` `[` nel testo | uguali; caratteri speciali con la barra rovesciata |
| tablature, griglie | tenute come scritte |
| font, colori, pagine, copyright, `x_…` | commenti `#`, senza segnalazione |
| `{define}`, `{chord}`, `{image}`, blocchi ABC/LilyPond, parentesi che non sono accordi, direttive sconosciute | commento (o annotazione), con una nota e il tag `import_warn` |

## 9e. Testo con gli accordi sopra

Il modo in cui la maggior parte dei siti e molte persone scrivono un brano: una riga di accordi, spaziata in modo che ogni accordo stia sopra la sua sillaba, e sotto la riga delle parole. `src/modernsheet/chords_over.py` lo converte in **ChordPro standard**, che §9d trasforma in `.chs` (vista Testo, tag `chordpro`). Nell'app: *Da file…*; un `.txt` senza righe di accordi sopra il testo non si importa (avviso). A riga di comando: `python chordpro_cli.py brano.txt [-o cartella] [--chs] [--title …] [--artist …] [--stdout]` scrive il `.cho` (o il `.chs`).

| Testo | ChordPro |
|---|---|
| riga di soli accordi (anche con `\|`, `%`, `N.C.`, `x2`) seguita da una riga di parole | ogni accordo **dentro le parole alla sua colonna** (anche a metà parola); quelli oltre la fine delle parole le seguono, in ordine |
| riga di soli accordi senza parole sotto | riga di accordi `[G] [C] [D]`; `x2` resta testo `(x2)` |
| `Intro:`, `[Chorus]`, `Rit.`, `Strofa 2`, `Ponte`, `Special`, `Finale`… su una riga (anche seguiti da accordi) | `{start_of_intro: Intro}` … fino alla prima riga vuota (verse, chorus, bridge, solo, instrumental, outro, coda; pre-ritornello → `part`) |
| `Rit.` da solo, dopo un ritornello | `{chorus}` (§9d: `{ref}` del ritornello) |
| intestazione in cima (fino a tre righe senza accordi, prima di una riga vuota) | la prima è il titolo (se non è dato), le altre `{comment}`; `Capo 2`, `Capotasto 2° tasto` → `{capo: 2}` |
| accordi in **Do Re Mi** (`Do`, `DO`, `Sol#m`; una nota tutta minuscola è una parola: `la`, `mi`) | con le lettere |
| convenzioni italiane: `7+`, `7/9`, `7+/9`, `7/4`, `4`, `/9`, `+`, `-`, `/5-` | `maj7`, `9`, `maj9`, `7sus4`, `sus4`, `add9`, `aug`, `-` (minore), `b5` |
| `&#39;` e altre entità HTML, tabulazioni, `fa__cile` | carattere vero, colonne da 8, sillabe tenute senza `_` |

Un testo è "con accordi sopra" se ha almeno due righe di accordi, almeno una con parole sotto, e nessuna parentesi quadra con un accordo (che vorrebbe dire ChordPro). Il titolo, senza intestazione, è il nome del file con l'iniziale maiuscola. Esempio: `examples-import/esempio_accordi_sopra.txt` (con il `.chs` e il PDF che ne vengono).

---

## 9f. Esportazione in MusicXML

Dalla 0.70 (`musicxml_out.py`, `to_musicxml`): il brano, **come è mostrato** (trasposto), diventa un MusicXML 4.0
(`.musicxml`, una partitura con una parte e chiave di violino) da aprire in un programma di notazione (MuseScore, Dorico,
Sibelius, Finale…). Nell'app: *Esporta in MusicXML* nel menu *Esporta e condividi* della pagina del brano (salvato con il
dialogo sul desktop, condiviso su iPad, iPhone e Android; il nome del file è il titolo, con la trasposizione come nel PDF);
dalla riga di comando: `--musicxml` (con `-t` e `-o` come per il PDF). Un brano solo testo, senza battute, non si esporta.

- **Righe di accordi**: ogni battuta ha una barra ritmica (testa a barra, senza gambo, sulla linea centrale con
  l'alterazione della tonalità) per movimento, un ottavo nei tempi in x/8; ogni accordo è un `<harmony>` sulla barra in cui
  cade, con `<offset>` se cade fra due movimenti; il testo sotto la barra. La sigla si scrive come tipo MusicXML più gradi
  (`7b9` = `dominant` + 9♭, `7sus4` = `suspended-fourth` + 7, `6/9` = `major-sixth` + 9) e, nel testo del tipo, come è
  scritta; quando non si può (`7alt`) il tipo è `other` con il testo. `[N.C.]` è il tipo `none`; i simboli `[_]` `[/]`
  `[%]` non sono accordi (restano barre).
- **Battute notate** (note scritte o MusicXML): le note con figure, punti, legature di valore, gruppi irregolari, travature,
  note sulla stessa asta e sillabe (con `begin`/`middle`/`end`); gli accordi della riga prima della nota su cui cadono.
- **Forma**: ritornelli (con `times` oltre le due volte), volte (`<ending>`, chiusa o aperta), doppia stanghetta e
  stanghetta finale, Segno e Coda, *To Coda*, *Fine*, *D.C.*, *D.S.* (come parole), i nomi delle sezioni come segni di
  chiamata (`<rehearsal>`), le righe `{text}` e le annotazioni come parole, corone, cambi di tonalità e di tempo,
  `{tempo}` come metronomo, titolo, sottotitolo, compositore e artista.
- Un `{ref}` è scritto per esteso, come è disegnato (le sue battute ripetute). Non si esportano aspetto, colori,
  tablatura, segni ritmici diversi dalla corona, accordi opzionali (senza parentesi) né comandi MIDI.
- Il MusicXML esportato, riletto da `musicxml.py`, ha in ogni battuta gli stessi accordi, le stesse note e gli stessi
  ritornelli del brano (test su tutti gli esempi).

## 9g. Importazione da MusicXML

Dalla 0.71 (`musicxml_in.py`, finestra `XmlImportDialog` in `src/import_dialog.py`): un **lead sheet** in MusicXML (`.musicxml`,
`.xml`, `.mxl` compresso; solo partiture *partwise*) diventa un **brano nuovo** nel formato corrente, nella cartella aperta
(mai sovrascrivendo), che poi si apre. Si importa dalla finestra *Importa* (§8.2g) scegliendo un MusicXML.

- **Parti**: la parte degli **accordi** si trova da sola, quella con più sigle (`<harmony>`); le **note** vengono dalla
  parte scelta in una tendina fra quelle che hanno note vere (le barre ritmiche, testa `slash`, non contano), con il numero
  di note e «con testo» se ne hanno. Proposta: la parte degli accordi se ha anche la melodia, altrimenti la prima con note.
  **Nessuna (solo accordi)** importa solo gli accordi. Senza sigle in nessuna parte si importano solo le note (la finestra
  lo dice); senza sigle e senza note non c'è niente da importare.
- **Battute**: dove la parte delle note ha note vere (e una battuta di sole pause fra due di queste) le battute diventano
  un blocco `{start_of_notes}` con le sigle della parte degli accordi sopra le note su cui cadono e il testo (`w:`); un blocco
  si interrompe ai cambi di tonalità e di tempo (con le righe `{key}` e `{time}`), e una legatura che ne uscirebbe si
  toglie. Le altre battute sono **righe di accordi**, quattro per riga: le sigle al loro movimento (durate `:n` solo se non
  dividono la battuta in parti uguali, `[_]` se la battuta comincia con l'accordo di prima), il testo della parte degli
  accordi, o di quella delle note se la prima non ne ha, dopo l'accordo su cui cade; battuta senza sigle = continuazione.
- **Forma**: ritornelli (`times` oltre due → `x3`), volte (`{volta: N}`, chiuse da `:|` o, come le chiude il file, da
  `{volta_end}` all'inizio della battuta dopo), doppie stanghette, Segno e Coda, *To Coda*, *Fine*, *D.C.*, *D.S.* (dalle
  parole), cambi di tonalità (con il modo maggiore o minore) e di tempo; le altre parole sopra il rigo diventano
  **annotazioni** dell'accordo su cui cadono. Segni sopra le battute di note non si importano (nota di conversione).
- **Sezioni** dai segni di chiamata (`<rehearsal>`; il tipo dal nome, come per chordsheet.com, altrimenti `part`; le
  battute prima del primo segno sono «Intro»); se il file non ne ha, una sezione nuova dopo ogni doppia stanghetta, con le
  lettere A, B, C… e la stessa lettera per una sezione con gli stessi accordi di una precedente.
- **Intestazione**: titolo (`work-title`, `movement-title` o il credito del titolo; altrimenti il nome del file),
  sottotitolo, compositore e artista, tonalità e tempo della prima battuta, metronomo; tag `musicxml` (più `import_warn`
  con le note di conversione, scritte come commenti).
- **Battute da – a e anteprima** (dalla 0.81): nella finestra due campi *Battute* (dalla 1 all'ultima del file, «di N»;
  un intervallo fuori dal file o rovesciato disabilita *Importa* e lo dice) e un'**anteprima**: le battute come verranno
  importate, disegnate dal motore (il `.chs` di `to_chs` impaginato, le pagine fino al contenuto), ridisegnata a ogni
  cambio di parte o di battute. Si importano solo quelle battute (`to_chs(…, bars)`, `musicxml_in.bar_range`); la prima sta
  nella sezione del segno di chiamata in cui cadeva.
- **Inserisci › Da MusicXML** (dalla 0.81, gruppo *Battute* del menu Inserisci, `blocks.MUSICXML_BLOCK`): la stessa finestra
  (*Inserisci da MusicXML*) per mettere battute di un file **nel brano aperto**, al cursore, come un blocco di note (dentro
  una sezione; fuori da ogni sezione con le sezioni del file). Due modi: **Converti in note del brano** (predefinito,
  `musicxml_in.insertion`: le righe di accordi e i blocchi `{start_of_notes}`, senza le sezioni del file dentro una sezione,
  con `{key}` e `{time}` del file dove sono diversi da quelli del brano in quel punto e, se dopo il cursore la sezione ha
  altre battute, di nuovo quelli del brano dopo) o **Mantieni il file MusicXML** (`musicxml_in.reference`: una riga
  `{musicxml: file | 2-5 part=2}`, il file copiato accanto al brano se non c'è già, `library.place_file`, mai
  sovrascrivendo: con un altro file con lo stesso nome `nome-2`; serve una parte con le note e un brano salvato in una
  cartella). Un passo di annulla.
- Un MusicXML esportato da Modern Sheet (§9f) e reimportato ha gli stessi accordi, ritornelli, volte, tonalità e note
  in ogni battuta (test su tutti gli esempi).

## 9h. Importazione da link con i plugin

Dalla 0.118.0 un link incollato in *Importa* passa da **un solo elenco di importatori** (`link_import.py`), tutti con le
stesse funzioni: un nome, `says(link)` (che cosa dice la finestra di un link che prende, o niente) e `fetch(link)`, che dà
un tipo d'importazione che l'app conosce già (`ireal`, `chordsheet`, `chordpro`, `chords` = accordi sopra le parole, `chs`)
con testo, titolo, artista e il link. Il primo che prende il link lo importa (`for_link`); poi l'importazione è la stessa
di un file di quel tipo (`App.import_link`). Prima gli importatori **interni**, iReal Pro (§9c) e chordsheet.com (§9),
che hanno bisogno di codice vero; poi i **plugin** installati e attivi, in ordine di nome. Nessun importatore lo prende:
«Nessun importatore conosce questo link» e *Importa* resta spento.

**Un plugin** (`plugins.py`) insegna a leggere le pagine di un sito, ed è fatto **solo di dati, mai di codice**: l'app
esegue sempre e solo il proprio codice, quindi un plugin scritto da altri non può fare nulla oltre a «prendi questa parte
di questa pagina e leggila come X». Per questo è sicuro installarlo e l'app lo può caricare anche nelle versioni degli
store. È un `.zip` con un `plugin.json` in cima (o nella sua unica cartella), oppure il `plugin.json` da solo, al massimo
1 MB; dell'archivio si legge solo il `plugin.json`:

```json
{
  "id": "app.modernsheet.esempio",
  "name": "Esempio di plugin",
  "author": "Modern Sheet",
  "version": "1.0.0",
  "created": "2026-12-16",
  "description": "…",
  "plugin_format": 1,
  "match": ["https://example.com/brani/*", "https://*.example.com/brani/*"],
  "extract": {"inside": "pre", "tag": "div", "class": "chiave"},
  "as": "chords_over",
  "title": {"tag": "h1", "class": "titolo"},
  "artist": {"tag": "span", "class": "autore"}
}
```

- `plugin_format`: **1** (un'app più vecchia rifiuta un formato che non conosce, con un messaggio); obbligatori anche `id`
  (minuscole, cifre, `.` `_` `-`, 3–64 caratteri: è anche il nome della sua cartella), `name`, `version`, `match`,
  `extract`, `as`; facoltativi `author`, `created`, `description`, `homepage`, `title`, `artist`.
- `match`: i link che prende, schemi con `*` (`fnmatch`, senza distinzione di maiuscole), solo `http`/`https`; ogni schema
  nomina un sito (un host con un punto, al più `*.` davanti): `*` da solo o `https://*/…` sono rifiutati.
- `extract`: la parte della pagina con il brano, una **regola**: gli elementi `tag`, con `class` fra le loro classi e `id`
  se dati, dentro un elemento `inside` se dato (a qualunque profondità). Il loro testo senza i tag interni (gli `<span>`
  degli accordi), `<br>` come a capo, le entità come caratteri, spazi e a capo **così come sono** (in un `<pre>` mettono
  gli accordi sulle loro sillabe), le righe senza spazi in fondo; più elementi uniti da `join` (di base una riga vuota);
  `pattern`, un'espressione regolare, tiene il suo primo gruppo (o tutto il riscontro) del risultato.
- `as`: che cos'è quel testo: `chords_over` (accordi sopra le parole, §9e: il brano si apre nella vista Testo), `chordpro`
  (§9d), `chordsheet` (un sorgente di chordsheet.com, §9) o `chs`.
- `title` e `artist`: una regola come `extract` (il testo su una riga), oppure `"from_url"` (l'ultima parte del link,
  `…/la-strada-del-mare.html` → «La strada del mare»: di base per il titolo) o `""`.
- La pagina si legge una volta, quando si preme **Importa** (`fetch_page`: 30 s al massimo, 5 MB, la codifica dichiarata
  dal server o dalla pagina). Una pagina senza la parte cercata: «la pagina non ha la parte che il plugin cerca», nessun
  brano.

**Installazione**: *Impostazioni › Plugin › Installa plugin…* sceglie il `.zip` o il `plugin.json`, lo verifica (un
errore dice quale campo manca o non va) e lo copia in `<dati dell'app>/plugins/<id>/plugin.json`: sul dispositivo, fuori
dalla libreria, **non sincronizzato**. Un plugin con lo stesso `id` viene **aggiornato** («dalla 1.0.0 alla 1.1.0») e
resta attivo o spento com'era. Ogni plugin ha una riga con nome, versione, autore e siti, un interruttore (spento: resta
installato ma *Importa* non lo usa; un file `disabled` nella sua cartella) e **Rimuovi** (con conferma; i brani già
importati restano). Esempio: `examples-import/esempio_plugin.zip` (e la cartella `esempio_plugin/` con `plugin.json` e
una pagina `pagina.html` da leggere), con il brano che ne esce, `esempio_plugin.chs`. Il `.zip` si fa dal JSON con
`python tools/make_plugin.py mio_plugin.json [-o cartella/]` (dalla 0.118.1): lo verifica come l'app e scrive
`<id>-<versione>.zip` con dentro `plugin.json`; `--check` verifica soltanto.

Un sito i cui brani richiedono codice vero (come i link di iReal Pro) diventa un importatore interno in
`link_import.py`. Un plugin che legge un sito con testi protetti non va negli esempi né nei file pubblicati.

## 10. Questioni aperte

1. **Strofe multiple dentro un ritornello** (`|: … :|` con testo diverso a ogni giro): righe di testo sovrapposte come negli spartiti? Oggi si mostra solo il testo scritto.
2. **Rilevamento automatico delle ripetizioni** (battute identiche senza testo → `|: :|`): da valutare come opzione.
3. **Bequadri di cortesia a fine riga precedente** (convenzione tipografica) invece che a inizio riga: ridurrebbe lo spazio di testata in modalità `uniform`.
4. **Metri composti** (6/8, 12/8): oggi l'unità è il quarto (6/8 = 3 movimenti); valutare il conteggio in ottavi o in movimenti puntati.
5. **D.S. / Coda / Fine**: disponibili da v0.23 come indicazioni (§2.8b); da valutare uno "srotolamento" del brano (lista delle battute nell'ordine in cui si suonano) per la riproduzione o la pedaliera.
6. **Anacrusi** (battuta in levare): non ancora prevista.
7. **MusicXML avanzato**: più voci, chiave di basso/altre chiavi, abbellimenti, dinamiche e articolazioni (oggi ignorati); testo **sopra** le note invece che sotto, per uniformità con le battute a sole sigle.
8. ~~**Nome definitivo** del formato e dell'estensione~~: deciso, `.chs` (§9b punto 8).
9. **Lingua delle etichette** generate (oggi inglese: "Key", "p."): fissa o localizzabile.
10. **Token di Google Drive nel portachiavi di sistema** (valutato il 24 novembre 2026). Oggi il token di accesso (refresh token) è in `<dati dell'app>/google/token.json`, leggibile solo dall'utente (§8.3b). Il pacchetto ufficiale **`flet-secure-storage`** (classe `SecureStorage`, metodi asincroni `set`/`get`/`remove`, basato su `flutter_secure_storage`) lo terrebbe nel portachiavi: Keystore su Android, Keychain su iOS e macOS, Gestione credenziali su Windows, libsecret su Linux. Guadagno reale **solo su desktop** (oggi un programma dello stesso utente può leggere il file); su Android e iPad la cartella dell'app è già isolata. Da fare, se si fa: portachiavi dove funziona e **ripiego sul file** dove no (Linux senza portachiavi attivo, web), migrazione del token esistente, accesso al token in `gdrive.py` reso iniettabile (oggi sincrono e senza Flet, il portachiavi è asincrono e passa dall'app). **Rischio principale da provare prima**: su macOS `flutter_secure_storage` potrebbe richiedere l'entitlement *keychain-sharing*, legato alla firma, e le app scaricabili non sono firmate (§8.3c). Non riguarda il *client secret*, che resta nell'app per scelta (§8.3b): cifrarlo, per esempio con `flet.security.encrypt`, richiederebbe di mettere anche la chiave nell'app, quindi non lo proteggerebbe.
11. **Modifica dei brani con un agente AI** (valutato il 24 novembre 2026). Un server MCP **dentro l'app** non conviene: i brani sono già file di testo che un agente sul computer (Claude Code, Claude Desktop con accesso ai file) legge e modifica direttamente; funzionerebbe solo ad app aperta, su iPad/Android richiederebbe una porta di rete aperta da proteggere, e andrebbe in conflitto con le modifiche non salvate nell'editor. (Il server MCP di Flet, `flet mcp` / `flet-mcp`, non c'entra: serve agli assistenti di programmazione per consultare le API di Flet, non a pilotare un'app.) Quello che manca a un agente è la **verifica del risultato**. Da fare, se si fa:
    - **server MCP separato** `modernsheet-mcp` (stdio, avviato da Claude Desktop/Claude Code sul computer) che usa lo stesso motore: elenco e ricerca dei brani della libreria (`library.py`), lettura e scrittura di un `.chs`, **validazione** (warning come `--check`), **anteprima di una pagina in PNG** perché l'agente veda lo spartito, trasposizione, conversione dei MusicXML in note (`library.convert_musicxml`);
    - nell'app, **ricaricare un brano cambiato da fuori** (oggi solo per le modifiche arrivate dalla sincronizzazione): controllo del file su disco quando l'app torna in primo piano; brano senza modifiche non salvate → ricaricato, altrimenti un avviso. Utile anche a chi modifica i `.chs` con altri editor.

---

## 11. File di riferimento

| File | Contenuto |
|---|---|
| `ARCHITECTURE.md` | Mappa del codice per chi ci lavora: flusso dei dati, moduli e loro simboli, struttura dell'app, persistenza, test, ricette (un test controlla che citi ogni modulo). |
| `src/modernsheet/` | Motore di riferimento a tre strati (§7). |
| `modernsheet_cli.py` | Riga di comando. |
| `src/main.py` | App Flet (§8). |
| `src/modernsheet/library.py` | Libreria di brani per l'app: scansione delle cartelle con indice, ricerca, ordinamento, brani nuovi (§8.2). |
| `src/modernsheet/gdrive.py` | Provider Google Drive per la sincronizzazione: accesso con device flow, API Drive v3 (§8.3b). |
| `MS icon.jpeg`, `tools/make_icons.py`, `src/assets/icon*.png` | Icona dell'app: disegno originale e script che genera le icone per `flet build` (§8.3). |
| `src/modernsheet/lyrics_view.py` | Vista Testo: parole con gli accordi sopra (§4.9). |
| `src/modernsheet/setlist.py` | Setlist: file `.setlist`, tonalità, riferimenti ai brani (§8.2d). |
| `src/setlist_view.py` | Setlist nell'app: cartella, schermata, modalità dal vivo (§8.2d). |
| `src/full_view.py` | Schermo intero: spostamento trascinando, zoom con i bottoni (§8.2). |
| `src/file_ops.py` | Menu ⋮ di brani e cartelle: rinomina, sposta, elimina, aggiungi a una setlist (§8.2). |
| `src/modernsheet/chordpro.py` | Importazione da ChordPro standard (§9d). |
| `src/modernsheet/chords_over.py`, `chordpro_cli.py` | Testo con gli accordi sopra → ChordPro (§9e). |
| `src/modernsheet/sync.py` | Sincronizzazione local-first della libreria: motore, manifesto, provider cartella (§8.3b). |
| `src/modernsheet/tab.py` | Tablatura per chitarra (§4.8b): scelta di corda e tasto (programmazione dinamica), capotasto, ottave. |
| `src/examples/021_tablatura_per_chitarra.chs` | Riff originale per chitarra: `{notation: both}`, una sezione in quinta posizione (`{tab_position: 5}`, `~3`), una in sola tablatura. |
| `src/examples/022_accordatura_drop_d.chs` | Riff originale in Drop D (`{tuning: drop D}`), con i nomi delle corde nella tablatura. |
| `src/modernsheet/notes.py` | Note scritte nel `.chs` (§2.12b): lettura dei blocchi `{start_of_notes}`, testo `w:`, travature, conversione da MusicXML. |
| `src/examples/017_note_nel_brano.chs` | Il blues con melodia con le zone notate scritte nel `.chs` invece che in MusicXML. |
| `src/modernsheet/edits.py` | Parti modificate dall'ultimo salvataggio e annulla/ripristina dell'editor (§8.2). |
| `src/modernsheet/xml_syntax.py` | Evidenziazione e indentazione dei MusicXML nelle tab dell'editor, in sola lettura (§8.2). |
| `src/modernsheet/i18n.py` | Testi dell'interfaccia in italiano e inglese (§8.2, *Lingua*). |
| `src/modernsheet/settings.py`, `src/modernsheet/syntax.py` | Impostazioni dell'app; evidenziazione della sintassi e completamento delle direttive nell'editor (§8.2). |
| `src/examples/` | Brani di esempio: la cartella Esempi dell'app, in sola lettura (§8.2). |
| `pyproject.toml` | Dipendenze e configurazione `flet build`. |
| `tests/test_*.py`, `tests/helpers.py` | Test di regressione, un file per area (§7). |
| `src/examples/025_tutto_insieme.chs` + `demo_intro.musicxml` | **Brano demo** del tool (PDF: `examples-pdf/025_tutto_insieme.pdf`): intro in notazione da MusicXML (terzina, punto, taglio addizionale), ritornelli con volte 1./2., `x3`, cambio di tonalità e di tempo, `%`, stop, ripresa con `{ref}`, colori personalizzati, 4 battute per riga. |
| `src/examples/026_file_esterno.chs` + `026_file_esterno.draft.txt` | Lezione sul **file esterno** (§2.2c): il testo del file prima della sezione del `.chs`, che ha il nastro «Bozza». |
| `examples-pdf/` | PDF generati dagli esempi. |
| `tools/doctor.sh` | Verifica della macchina di sviluppo (macOS, Linux): sistema, Python e pacchetti, librerie, strumenti per compilare le app, repository; report a riga di comando, sola lettura, exit 1 se manca qualcosa di necessario; `--tests` esegue anche i test. |
| `chordsheet_cli.py`, `tools/chordsheet_import/` | Strumento a riga di comando per importare da chordsheet.com (§9); il login al sito resta fuori dall'app. |
| `examples-import/` | Esempio di testo chordsheet.com con il `.chs` e il PDF risultanti. |
| `src/examples/024_stile_clean.chs` / `.pdf` | 3/4, ritornello, `%`, divisione in parti uguali, modulazione G → Ab con `ref` trasposto, 4/4 a metà, stop, `x3`. |
| `src/examples/016_blues_completo.chs` / `.pdf` | Jazz blues in F: modalità implicita, mezzi movimenti, accordi jazz (`m7b5`, `7b9`, `7#9`, `dim7`), cambio di tempo 2/4, `\|\|`, `{br}`, testo troncato. |
| `src/examples/001_primi_accordi.chs`, `002_accordi_e_parole.chs` | Le prime due lezioni: intestazione minima, una sezione, un accordo per battuta; poi il testo sotto gli accordi e una seconda sezione. |
| `src/examples/003_piu_accordi_per_battuta.chs` | Da due a quattro accordi per battuta, durate `:N` (triadi, settime, sigle jazz lunghe, con testo, misto). |
| `src/examples/019_note_da_musicxml.chs` / `.pdf` | Il blues con **zone notate**: intro (riff con crome, semicrome, alterazioni, punto, legatura di valore, pausa), tema del ritornello con testo, *shout chorus* con terzine e casse di volta da MusicXML, *vamp* con casse di volta scritte nel `.chs`, coda con un estratto di misure (`\| 3-4`). |
| `src/examples/blues_intro_riff.musicxml`, `blues_tema.musicxml`, `blues_shout.musicxml` | I file MusicXML richiamati dall'esempio (lo *shout chorus* contiene terzine di crome e di semiminime, ritornello e casse di volta 1./2.). |
| `src/examples/013_intestazione_e_opzioni.chs` | Guida alle basi: intestazione completa (`subtitle`, `composer`, `capo`, `tags`), `bar_width: fit` (e `uniform` solo per il ritornello), `row_spacing: wide`, `label_colors: by_type`, `bars_per_line`, `{c: …}` (riga stampata), modalità implicita ed esplicita, durate (anche mezzi movimenti), testo prima del primo accordo, `[%]`, stop, battuta vuota, accordi con basso, tonalità minore. |
| `src/examples/014_vista_testo.chs` | `{view: lyrics}`: parole e accordi senza battute, righe di sole parole, tablatura, richiamo (§4.9). |
| `src/examples/004_sezioni_e_richiami.chs` | Sezioni senza battute e richiami `$short` affiancati sulla stessa riga, `{br}` fra i box (§4.6). |
| `src/examples/009_ripetizioni_e_volte.chs` | Ritornelli `\|: :\|` e `:\| x3`, volte `{volta: 1, 2}` / 3ª volta più lunga della 1ª, `{volta_end}` e `{volta_end: hook}`, `{bars_per_line}` in una sezione, `{br}`, `{ref: … \| nota}`, `{ref: … x2 \| nota}`, `{ref: … $volta 2 = nome}` (un giro dritto alla 2ª volta) e `{ref: … $once = nome}` (senza ritornelli). |
| `src/examples/005_tempi_e_tonalita.chs` | 3/4, 6/8 e 2/4, cambi di metro in linea, modulazioni con bequadri di cortesia, tonalità con diesis e bemolle, richiamo trasposto automaticamente, richiamo corto (`short`) con la tonalità nel box. |
| `src/examples/011_segno_e_coda.chs`, `012_segni_con_testo.chs`, `010_da_capo_al_fine.chs` | Segni di navigazione e righe `{text}` (§2.8b). |
| `src/examples/006_segni_ritmici.chs`, `007_accordi_opzionali.chs`, `008_annotazioni.chs` | Segni ritmici, accordi opzionali e annotazioni (§2.4b). |
| `examples-pdf/016_blues_completo_jazz.pdf` | Lo stesso blues con `--chord-symbols jazz`. |
| `examples-pdf/005_tempi_e_tonalita_do_re_mi.pdf` | `005_tempi_e_tonalita.chs` con `--note-names italian`. |
| `src/assets/fonts/` | MS Hand, MS Hand Script, MS Brush, MS Brush Text, MS Engraved, MS Serif (versioni rinominate di font OFL, `FONTLOG.txt`), Hyperlegible Sans, FreeSerif, DejaVu Sans (+ licenze). |
