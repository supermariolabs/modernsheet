---
title: Privacy
slug: privacy
other: privacy
description: Informativa sulla privacy di Modern Sheet e del sito modernsheet.app.
---

# Informativa sulla privacy

*Ultimo aggiornamento: 3 dicembre 2026*

Modern Sheet è un'applicazione che funziona sul tuo dispositivo. L'app non usa pubblicità, analisi statistiche o tracciamento e **non invia nulla da sola**. Riceviamo dati solo se **tu** ci mandi una [segnalazione di errore](#segnalazioni-di-errore-facoltative). Il sito usa statistiche di visita solo se le accetti (vedi [Statistiche del sito](#statistiche-del-sito)).

## Dati sul tuo dispositivo

I brani, le impostazioni, l'indice della libreria e la copia locale della libreria sincronizzata restano sul tuo dispositivo, nella cartella dei dati dell'app (su iPad e iPhone la libreria sta nella cartella dell'app che vedi nell'app **File**). Nessuno di questi dati viene inviato a noi, salvo quello che scegli di mettere in una segnalazione di errore.

L'app non chiede l'accesso a fotocamera, microfono, posizione, contatti o foto. Usa la rete solo se colleghi Google Drive se importi un brano da un link pubblico di chordsheet.com o se invii una segnalazione di errore.

## File che condividi o esporti

Quando usi *Condividi*, *Esporta PDF*, *Salva con nome* o *Esporta la libreria*, il file va **solo dove scegli tu** (un'altra app, una cartella, un messaggio), attraverso le finestre del sistema operativo. Quando importi un file, l'app legge solo quello che hai scelto. Il PDF di un brano contiene anche il suo sorgente `.chs` come allegato, con i commenti e le note che ci hai scritto: chi riceve il PDF può leggerli.

## Google Drive (facoltativo)

Se colleghi Google Drive per sincronizzare la libreria:

- l'app chiede a Google solo il permesso **`drive.file`**: può vedere e modificare **soltanto i file che crea lei** (la cartella della libreria e i brani al suo interno), non il resto del tuo Drive;
- l'accesso avviene con il codice da inserire su google.com/device; il **token di accesso** è salvato solo sul tuo dispositivo, nella cartella dei dati dell'app, e si cancella con *Scollega*;
- i brani passano direttamente fra il tuo dispositivo e il tuo Google Drive, senza intermediari;
- l'app legge il tuo indirizzo email solo per mostrare quale account è collegato e per tenere separate, sul dispositivo, le librerie di account diversi.

L'uso dei dati ricevuti dalle API di Google rispetta le [Google API Services User Data Policy](https://developers.google.com/terms/api-services-user-data-policy), compresi i requisiti di *Limited Use*. Puoi revocare l'accesso in qualunque momento dalla pagina [Sicurezza del tuo account Google](https://myaccount.google.com/permissions).

## chordsheet.com (facoltativo)

Se importi un brano dal suo **link pubblico**, l'app chiede a chordsheet.com **solo quella pagina**, quando premi *Importa*, senza login e senza inviare altri dati; come in ogni visita a un sito, chordsheet.com vede l'indirizzo IP. Importando un file `.txt` l'app non si collega a niente. Lo [strumento a riga di comando](https://github.com/supermariolabs/modernsheet/tree/main/tools/chordsheet_import) per importare i brani del tuo account gira sul tuo computer: email e password vengono inviate **soltanto a chordsheet.com** per l'accesso e la **password non viene mai salvata**.

## Segnalazioni di errore (facoltative)

Con il pulsante rotondo *Segnala un errore* puoi scriverci che cosa non funziona. **Si invia solo quando premi *Invia***, e la finestra mostra prima i dati tecnici che partono.

- **Che cosa riceviamo**: il testo che scrivi; i dati tecnici (versione dell'app, sistema operativo, lingua, misura della finestra, schermata aperta, formato del brano, tipo di sincronizzazione, ultimi errori interni ripuliti da percorsi, indirizzi e-mail e testi fra virgolette); la tua **e-mail solo se la scrivi**; il **testo del brano aperto solo se spunti la casella**, che è spenta.
- **A che cosa serve**: a correggere gli errori e, se lasci l'e-mail, a risponderti. Base giuridica: il tuo consenso, che dai premendo *Invia*. Non usiamo questi dati per altro e non li vendiamo.
- **Da dove passano**: il nostro servizio ospitato da **Cloudflare** riceve la segnalazione e la registra in un archivio **privato** su **GitHub**. Sono fornitori con sede negli Stati Uniti e possono trattare dati fuori dall'Unione europea. Il servizio non legge né conserva il tuo indirizzo IP, che Cloudflare tratta per far funzionare e proteggere la rete: vedi le informative di [Cloudflare](https://www.cloudflare.com/privacypolicy/) e [GitHub](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement).
- **Per quanto tempo**: **12 mesi**, poi la segnalazione viene eliminata. Puoi chiederne prima una copia o la cancellazione scrivendo a [privacy@modernsheet.app](mailto:privacy@modernsheet.app) con il **numero** che l'app ti ha mostrato. Puoi anche rivolgerti all'autorità per la protezione dei dati del tuo Paese.

## Il sito modernsheet.app

Il sito è ospitato da GitHub Pages. La pagina Download chiede a GitHub (api.github.com) i dati dell'ultima versione pubblicata, per mostrarne numero e data. GitHub può registrare dati tecnici delle visite (per esempio l'indirizzo IP) per far funzionare e proteggere il servizio: vedi l'[informativa di GitHub](https://docs.github.com/site-policy/privacy-policies/github-general-privacy-statement).

### Statistiche del sito

Per sapere quante persone visitano il sito e quali pagine leggono, il sito usa **Google Analytics 4** (Google Ireland Ltd.), **solo se lo accetti** nel riquadro che compare alla prima visita: prima della tua scelta non viene caricato niente da Google e non viene scritto nessun cookie. Se accetti, Google Analytics usa i suoi cookie (`_ga`, `_ga_…`, durata fino a 2 anni) e riceve dati tecnici della visita (pagine viste, provenienza, tipo di dispositivo e browser, paese, indirizzo IP, che Google Analytics 4 non registra); i segnali pubblicitari e la personalizzazione degli annunci sono disattivati. Li usiamo solo in forma aggregata. Base giuridica: il tuo consenso, che puoi cambiare in ogni momento con il link **Cookie** in fondo a ogni pagina (se lo ritiri, i cookie di Google Analytics vengono cancellati). La scelta resta nel tuo browser. Dettagli: [Google e la privacy](https://policies.google.com/privacy), [come Google usa i dati dei siti](https://policies.google.com/technologies/partner-sites). **L'app Modern Sheet non usa Google Analytics** né altri strumenti di analisi.

## Cancellare i dati

Disinstallando l'app si cancellano tutti i suoi dati dal dispositivo. *Scollega* in *Impostazioni › Sincronizzazione* cancella il token di Google; i brani su Google Drive restano tuoi e li gestisci dal tuo Drive. Da noi restano solo le segnalazioni di errore che hai inviato: si cancellano dopo 12 mesi, o prima se lo chiedi ([come](#segnalazioni-di-errore-facoltative)).

## Minori

L'app non è rivolta ai bambini. Se sei minorenne, non lasciare la tua e-mail in una segnalazione di errore senza il consenso di un genitore.

## Modifiche

Se questa informativa cambia, la nuova versione viene pubblicata su questa pagina con la data di aggiornamento.

## Contatti

Per domande su questa informativa o sui tuoi dati scrivi a **[privacy@modernsheet.app](mailto:privacy@modernsheet.app)**, oppure apri una segnalazione nel [repository del progetto]({{repo}}/issues).
