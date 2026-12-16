# Lezione 28 di 28 — Evidenziatore e penna: {highlight: …} sono pennellate di evidenziatore disegnate a mano sopra le pagine di un PDF esterno, {ink: …} tratti scritti a mano, {pen: …} note scritte a penna, {whiteout: …} il cancellino.
# Il PDF è quello della lezione 1, preso come file esterno ({ext: file.pdf}); nell'app il pulsante «Note» sopra lo spartito
#   apre colori e punte e si disegna trascinando con il mouse o il dito. Ogni pennellata è una riga:
#   {highlight: pagina colore punta x,y x,y …}: pagina del PDF (1 = la prima), colore (yellow green blue cyan orange pink
#   purple, o #rrggbb), punta e punti in millesimi della larghezza della pagina, dall'angolo in alto a sinistra.
#   {pen: pagina colore dimensione x,y "testo"}: una nota scritta a mano (blue, black, red o grey, grigio matita), x,y dove comincia
#   (a metà della prima riga), \n per andare a capo. Nell'app: Note › Testo › Penna, poi un tocco sulla pagina e si scrive lì;
#   Sposta trascina una nota altrove.
#   {ink: pagina colore tratto x,y x,y …}: un tratto scritto a mano con il pennino (blue, black, red o grey, tratto 2, 3 o 5):
#   nell'app Note › A mano › Scrivi, e si scrive sulla pagina con il pennino, il dito o il mouse.
#   {whiteout: pagina tratto x,y x,y …}: il cancellino, un pennarello bianco che copre il PDF sotto (le note restano sopra):
#   nell'app Note › Cancella › Cancellino. Qui copre il G della terza battuta, riscritto a penna come G7.
#   {pdf_notes: hide} nell'intestazione (nell'app Aspetto › Pagina › Note sul PDF) mostra il PDF senza tutte queste note,
#   che restano nel brano.
#   Le sezioni scritte dopo vengono dalla pagina seguente, come nella lezione 26.
{format: v2}
{title: 028 · Evidenziatore}
{composer: Modern Sheet .chs}
{tags: tutorial, demo, file esterno, evidenziatore}
{key: C}
{time: 4/4}
{ext: 028_evidenziatore.draft.pdf}
{highlight: 1 yellow 30 72,96 240,94 412,97}
{highlight: 1 blue 22 160,272 380,270}
{highlight: 1 green 22 155,382 350,381 540,383}
{highlight: 1 pink 26 556,380 602,378}
{pen: 1 grey 24 620,300 "più piano\nla seconda volta"}
{pen: 1 red 24 690,382 "rit."}
{whiteout: 1 34 538,262 566,262}
{pen: 1 black 24 538,266 "G7"}
{ink: 1 red 3 754,246 764,247 773,251 781,256 783,260 786,267 785,274 784,278 778,284 770,288 766,289 756,290 747,288 743,286 736,281 733,278 731,271 731,267 733,260 739,254 743,251 752,247 763,246 768,246 778,249}

# la strofa riscritta nel .chs: viene dalla pagina dopo il PDF, con il nastro «Bozza»
{start_of_verse: Strofa}
| [C] | [F] | [G] | [C] |
| [Am] | [Dm] | [G7] | [C] |
{end_of_verse}
