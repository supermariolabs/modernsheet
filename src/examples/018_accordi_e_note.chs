# Lezione 18 di 26 — Accordi e note: righe di accordi e un blocco di note nella stessa sezione (l'editor visuale le modifica insieme).
# Brano originale scritto per gli esempi di Modern Sheet: accordi e note nella stessa sezione.
#   Righe di sole sigle, poi un blocco {start_of_notes} con gli accordi sulle note, le sillabe (w:) e le annotazioni,
#   poi di nuovo sigle; nel Riff una scaletta in biscrome (32) e semibiscrome (64). Nell'app, Modifica visuale
#   apre la sezione intera: toccando un accordo di una riga si modificano gli accordi, toccando una nota le note,
#   toccando un accordo sopra le note l'accordo di quella nota.
#   _ = segnaposto: tiene il tempo come una pausa ma non si vede, e può avere sopra un accordo (qui D7/F#) e sotto
#   una sillaba; l'editor visuale riempie così le battute nuove, un _ per movimento, e le note scritte ne prendono il posto.
{format: v2}
{title: 018 · Accordi e note}
{subtitle: sigle e melodia nella stessa sezione}
{composer: Modern Sheet .chs}
{tags: tutorial, demo, note, editor}
{key: G}
{time: 4/4}
{tempo: 96}

{start_of_verse: Strofa}
| [G] | [Em7] | [Cmaj7] | [D7] |
{start_of_notes}
| [G "tema"]G4 B D B | [Em7]G4 E G B | [Cmaj7]A4 G E G | [D7]F#2 ["rit."]A4 [D7/F#]_4 |
w: so- le sul ma- | re che va e | ri- tor- na sul | ma- re
{end_of_notes}
| [G] | [Em7] | [Am7] [D7] | [G] |
{end_of_verse}

{start_of_chorus: Ritornello}
| [C] | [D] | [Bm7] | [Em7] |
| [Am7] | [D7 "piano"] | [G] | [G] |
{end_of_chorus}

{start_of_instrumental: Riff}
{start_of_notes}
| [G]G8 A B D E D B A | [C]C8 E G E ["cresc."]D8 C32 B A64 G F# E D4 |
{end_of_notes}
| [G] | [G] |
{end_of_instrumental}
