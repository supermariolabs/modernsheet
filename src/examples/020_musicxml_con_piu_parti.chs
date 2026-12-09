# Lezione 20 di 27 — MusicXML con più parti: scegliere la parte di un MusicXML (part=…) e prendere le sigle da un'altra parte.
# Esempio originale (SPEC §2.12): un MusicXML con più parti. due_parti.musicxml ha la parte "Accordi" (solo sigle)
#   e la parte "Voce" (melodia e testo): part="Voce" sceglie quale leggere (anche part=2, il suo numero); la Voce
#   non ha sigle e le prende dalla parte che le ha. Senza part=… si legge la prima, con un avviso.
{format: v2}
{title: 020 · MusicXML con più parti}
{subtitle: un MusicXML con più parti}
{composer: Modern Sheet .chs}
{tags: tutorial, demo, musicxml}
{key: C}
{time: 4/4}
{tempo: 92}

{start_of_verse: Strofa}
{musicxml: due_parti.musicxml | part="Voce"}
{end_of_verse}

{start_of_chorus: Ritornello}
| [F] | [G7] | [C] [Am] | [F] [G7] ||
{end_of_chorus}
