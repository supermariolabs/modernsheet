# Todo

Promemoria di lavori decisi ma non ancora fatti (le idee per il formato e il motore restano in `SPEC.md` §10;
la pubblicazione negli store in `private/PUBBLICAZIONE.md`, fuori da GitHub).

## Formato .chs e app

- **Comandi MIDI all'apertura del brano** (per suonare dal vivo): un blocco nel `.chs`, non stampato sullo spartito,
  con i messaggi MIDI da inviare quando si apre il brano, per configurare tastiere e altri dispositivi (cambi di
  programma/suono, banchi, controller…). Da definire: sintassi del blocco (aggiunta alla versione corrente del
  formato, SPEC §2.14), scelta della porta/dispositivo MIDI nelle impostazioni, supporto per piattaforma (desktop,
  iPad, Android), se inviarli anche a ogni sezione o solo all'apertura.
- **Rivedere backup e importazione/esportazione**: si deve poter esportare e importare sia **tutta la libreria** sia
  **singole cartelle** (con sottocartelle e MusicXML). Oggi (0.51, SPEC §8.6 *Archivi .zip*) si esportano un brano
  (Condividi › Brano con MusicXML) e la libreria intera (Impostazioni › Esporta la libreria); un `.zip` con più brani
  si importa in una nuova cartella. Da aggiungere: esporta cartella (menu ⋮ della cartella), scelta di dove
  importare (cartella aperta o nuova), ripristino di un backup completo; rivedere nomi e posizione dei comandi.
- **Revisione dell'interfaccia e icone**: passare in rassegna libreria, editor, vista e impostazioni (chiarezza,
  coerenza, spazi, comandi poco scopribili) e sostituire le icone attuali (Material predefinite di Flet) con icone
  graficamente più gradevoli e più intuitive, con lo stesso stile in tutta l'app; suggerimento (tooltip) su ogni
  pulsante a sola icona.

## Macro-funzionalità (importanti e onerose)

- **Editor guidato**: rendere l'editor più facile per chi non conosce la sintassi del `.chs`, con pulsanti e
  procedure guidate (wizard) che inseriscono i blocchi nuovi: sezioni, ritornelli e volte, segni di navigazione,
  cambi di tonalità e di metro, note, accordi con durate e segni ritmici… Il sorgente resta testo `.chs` (il wizard
  scrive la sintassi giusta nel punto del cursore). Da progettare: quali blocchi per primi, barra dei pulsanti
  anche su iPad e telefono, rapporto con il completamento già presente.
- **Editing visuale della notazione**: modificare i blocchi di note (`{start_of_notes}`, SPEC §2.12b) direttamente
  sul pentagramma invece che come testo: inserire, spostare e cancellare note, cambiare durate e alterazioni, con
  il sorgente `.chs` aggiornato di conseguenza. Tutto da capire: approccio (editor dedicato a una battuta o a un
  blocco, o modifica sullo spartito), interazione con mouse, tastiera e touch, riconversione affidabile
  pentagramma ↔ testo, rapporto con i MusicXML (oggi in sola lettura, convertibili in note).
