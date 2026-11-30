---
title: Download
slug: download
nav: 2
other: download
description: Scarica Modern Sheet per macOS, Windows (Microsoft Store), Linux e Android (APK o beta su Google Play); la beta per iPad e iPhone su TestFlight.
---

# Download

Modern Sheet per computer, Android e, in beta, iPad e iPhone, nell'ultima versione pubblicata. Le app sono gratuite e libere (licenza GPL-3.0).

<p class="latest" data-release hidden></p>

<p class="platform-note" data-platform-note hidden></p>

<div class="grid" data-platforms markdown="1">
<div class="card" data-platform="macos" markdown="1"><span class="ico">🍎</span>
### macOS
Mac con chip Apple o Intel.

<p class="build" data-asset="ModernSheet-macos.zip" hidden></p>

<a class="btn primary" data-asset-link="ModernSheet-macos.zip" href="{{repo}}/releases/latest/download/ModernSheet-macos.zip">Scarica per macOS</a>
</div>
<div class="card" data-platform="windows" markdown="1"><span class="ico">💻</span>
### Windows
Windows 10 e 11, 64 bit.

<p class="build" data-asset="ModernSheet-windows.zip" hidden></p>

<a class="btn primary" href="https://apps.microsoft.com/detail/9MV80NLFDJZZ">Scarica dal Microsoft Store</a>
<a class="btn" data-asset-link="ModernSheet-windows.zip" href="{{repo}}/releases/latest/download/ModernSheet-windows.zip">Oppure il file .zip</a>
</div>
<div class="card" data-platform="linux" markdown="1"><span class="ico">🐧</span>
### Linux
x86_64, con GTK 3 (le distribuzioni desktop più diffuse).

<p class="build" data-asset="ModernSheet-linux.tar.gz" hidden></p>

<a class="btn primary" data-asset-link="ModernSheet-linux.tar.gz" href="{{repo}}/releases/latest/download/ModernSheet-linux.tar.gz">Scarica per Linux</a>
</div>
<div class="card" data-platform="android" markdown="1"><span class="ico">🤖</span>
### Android
Telefoni e tablet a 64 bit: scarica l'APK, oppure partecipa alla **beta su Google Play**, che installa e aggiorna l'app dallo store.

<p class="build" data-asset="ModernSheet-android.apk" hidden></p>

<a class="btn primary" data-asset-link="ModernSheet-android.apk" href="https://drive.google.com/file/d/1vwZ0EVc03DHRL17h8emCMKTPHOiS09Ye/view?usp=sharing">Scarica l'APK</a>
<a class="btn" href="#beta-su-google-play">Partecipa alla beta</a>
</div>
<div class="card" data-platform="ios" markdown="1"><span class="ico">📱</span>
### iPad e iPhone
iPadOS e iOS 16 o successivi. **Beta** con TestFlight, l'app di Apple per provare le app prima dell'uscita.

<a class="btn primary" href="https://testflight.apple.com/join/NAgTmmFE">Partecipa alla beta</a>
</div>
</div>

Tutte le versioni, con le novità, sono nella pagina [Releases]({{repo}}/releases) del progetto. Le versioni per iPad e iPhone arriveranno sull'App Store; intanto si provano con la beta su TestFlight.

## Installare e aprire

L'app per **macOS** è firmata e verificata da Apple e quella del **Microsoft Store** è firmata da Microsoft: si aprono come qualunque altra app. Il file `.zip` per **Windows** e le app per **Linux** e **Android** non sono ancora firmati con il certificato di uno store: al primo avvio il sistema chiede una conferma. È normale per il software distribuito così; il codice è tutto pubblico su [GitHub]({{repo}}).

### macOS

1. Apri `ModernSheet-macos.zip`: compare **Modern Sheet.app**. Trascinala in **Applicazioni**.
2. Aprila: al primo avvio macOS chiede solo di confermare che è un'app scaricata da Internet.

In alternativa, dal Terminale: `xattr -dr com.apple.quarantine "/Applications/Modern Sheet.app"`.

### Windows

Dal **Microsoft Store** l'app si installa e si aggiorna da sola, come le altre app dello Store. Con il file `.zip`:

1. Estrai `ModernSheet-windows.zip` in una cartella (per esempio *Documenti\\Modern Sheet*): l'app ha bisogno di tutti i file che contiene.
2. Avvia il file **.exe** della cartella.
3. Se compare *Windows ha protetto il PC*, scegli **Ulteriori informazioni › Esegui comunque**.

### Linux

```
mkdir -p ~/modernsheet && tar -xzf ModernSheet-linux.tar.gz -C ~/modernsheet
~/modernsheet/modernsheet
```

### iPad e iPhone

1. Installa **TestFlight** dall'App Store.
2. Apri il link [Partecipa alla beta](https://testflight.apple.com/join/NAgTmmFE) dal dispositivo, poi **Accetta** e **Installa**.

Le nuove versioni beta arrivano in TestFlight; ognuna resta utilizzabile per 90 giorni.

### Android: beta su Google Play { #beta-su-google-play }

1. Con l'account Google che usi sul telefono, entra nel gruppo dei tester: apri [modernsheet-testers](https://groups.google.com/g/modernsheet-testers) e premi **Partecipa al gruppo**.
2. Dal telefono, con lo stesso account, apri la [pagina della beta](https://play.google.com/apps/testing/app.modernsheet) e premi **Diventa un tester**.
3. Installa Modern Sheet dal [Play Store](https://play.google.com/store/apps/details?id=app.modernsheet): gli aggiornamenti arrivano da soli. Possono servire alcuni minuti dopo l'iscrizione.

L'app in beta non compare nelle ricerche del Play Store: si trova solo con questi link.

### Android: APK

1. Scarica l'APK dal dispositivo: il pulsante apre Google Drive, da lì **Scarica**.
2. Apri il file scaricato. La prima volta Android chiede di consentire *Installa app sconosciute* all'app da cui lo apri (Drive, File, Chrome…): consenti e torna indietro.
3. Se Play Protect avvisa che l'app è sconosciuta, scegli **Installa comunque**.

L'APK è per i dispositivi a 64 bit, cioè quasi tutti quelli degli ultimi anni. Gli aggiornamenti si installano sopra la versione precedente, senza perdere la libreria. **Se avevi installato l'APK di prova da Google Drive** (fino alla 0.42), disinstallalo una volta prima di installare questo: è firmato con una chiave diversa. Con la sincronizzazione su Google Drive i brani tornano al primo avvio.

## Dopo l'installazione

Al primo avvio la libreria contiene la cartella **examples** con i brani di esempio. Per iniziare c'è la [guida all'app](/it/guida/); per scrivere i brani, il [formato .chs](/it/formato/).

<script src="/assets/releases.js" defer></script>
<script src="/assets/download.js" defer></script>
