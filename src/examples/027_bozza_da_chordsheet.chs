# Lezione 27 di 27 — Bozza da chordsheet.com e stile Griglia: se il file della bozza è il testo di un brano di chordsheet.com, si disegna come griglia di accordi, nello stile Griglia ({theme: grid}).
# Brano originale: il giro di un brano abbozzato su chordsheet.com, copiato dal campo "Chords" in un file .txt
#   {draft: $tmp=file.txt}: il testo si riconosce da solo (righe "= Intro", "(A B)x2", "Dm7_G7"…) e si traspone con il brano
#   {theme: grid}: lo stesso stile per le sezioni del .chs, celle di accordi senza pentagramma, chiave e armatura
{format: v2}
{title: 027 · Bozza da chordsheet.com}
{subtitle: Giro della sera}
{composer: Modern Sheet .chs}
{tags: tutorial, demo, bozza}
{key: C}
{time: 4/4}
{theme: grid}
{draft: $tmp=027_bozza_da_chordsheet.draft.txt}

{start_of_verse: Strofa}
| [C] | | [Fmaj7] | |
| [Dm7] | [G7] | [C] [Am7] | [Dm7] [G7] |
{end_of_verse}
