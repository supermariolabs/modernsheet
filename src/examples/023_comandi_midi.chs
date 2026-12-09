# Lezione 23 di 26 — Comandi MIDI: i comandi MIDI che l'app invia all'apertura del brano ({start_of_midi}).
# Esempio di comandi MIDI (SPEC §2.12d): all'apertura del brano l'app invia questi messaggi al dispositivo
# predefinito scelto in Impostazioni › MIDI (nessun dispositivo: non invia nulla); quelli dopo "port Expander"
# vanno alla porta a cui, nelle impostazioni, hai dato il nome "Expander". Il blocco non si stampa sullo
# spartito. Il pulsante MIDI, sopra l'anteprima, li invia di nuovo.
{format: v2}
{title: 023 · Comandi MIDI}
{subtitle: Ballata per piano elettrico — Esempio .chs con comandi MIDI}
{tags: tutorial, demo, midi}
{key: D}
{time: 4/4}
{tempo: 76}

{start_of_midi}
# tastiera principale, canale 1: piano elettrico, volume e un po' di riverbero
channel 1
bank 0 0
program 5
cc 7 100
cc 91 40
# expander (un'altra porta, con il suo nome nelle impostazioni): archi morbidi, più bassi
port Expander
program 49
cc 7 70
wait 100
{end_of_midi}

{start_of_intro: Intro}
| [Dmaj7] | [Gmaj7] | [Dmaj7] | [A7sus4] [A7] |
{end_of_intro}

{start_of_verse: Strofa}
| [D]Luci basse | [Bm7]sul palco | [Gmaj7]note che si | [A7]accendono |
| [D]suona piano | [F#m7]la tastiera | [Em7]e poi gli | [A7]archi |
{end_of_verse}

{start_of_chorus: Ritornello}
|: [G] | [A] | [F#m7] | [Bm7] |
{volta: 1}
| [Em7] | [A7] :|
{volta: 2}
| [Em7] [A7] | [D] |
{end_of_chorus}
