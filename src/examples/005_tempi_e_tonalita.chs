# Lezione 5 di 26 — Tempi e tonalità: 3/4, 6/8, cambi di tempo e di tonalità, richiami trasposti.
# Brano originale: metri e tonalità
#   3/4, 6/8 e 2/4, cambi di metro in linea, modulazioni (doppia stanghetta e bequadri di cortesia),
#   tonalità con diesis e bemolle, richiamo trasposto automaticamente nella nuova tonalità,
#   richiamo corto ({ref: … $short}: solo il box, con la tonalità perché nessuna battuta la mostra)
{format: v2}
{title: 005 · Tempi e tonalità}
{subtitle: valzer, sei ottavi e modulazioni}
{artist: Modern Sheet .chs}
{tags: tutorial, demo, guida}
{key: D}
{time: 3/4}
{tempo: 150}

{start_of_verse: Valzer}
| [D] | [Bm] | [Em7] | [A7] |
| [D] | [F#m] | [G] [A7:1] | [D] |
{end_of_verse}

{start_of_bridge: Sei ottavi}
{time: 6/8}
| [Gmaj7] | [F#m7] | [Em7] | [A7] |
| [Gmaj7] | {time: 2/4} [F#7] | {time: 6/8} [Bm] | [Bm] ||
{end_of_bridge}

{start_of_instrumental: Modulazione}
{time: 4/4}
{key: Eb}
| [Ebmaj7] | [Cm7] | [Fm7] | [Bb7] |
{key: Bb}
| [Ebmaj7] | [Cm7] | [F7sus4] | [F7] ||
{end_of_instrumental}

{key: Eb}
{time: 3/4}
{ref: Valzer | trasposto in Eb}
{ref: Valzer x2 $short | ancora due volte}
