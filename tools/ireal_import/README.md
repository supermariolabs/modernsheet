# Importare da iReal Pro (strumento a riga di comando)

Se hai i tuoi brani in [iReal Pro](https://www.irealpro.com), puoi portarli in Modern Sheet: ogni brano diventa un
file `.chs`, con sezioni, ritornelli, case di volta, segni (Segno, Coda, D.C., D.S., Fine), corone e durate degli
accordi.

## Lo strumento

L'app importa già link e pagine HTML (libreria, pulsante di importazione). Questo **programma a riga di comando** fa lo
stesso e in più filtra, elenca e crea i PDF. Serve
[Python](https://www.python.org) 3.10 o successivo e il codice di Modern Sheet:

```
git clone https://github.com/supermariolabs/modernsheet.git
cd modernsheet
pip install -r requirements.txt
```

## Uso

In iReal Pro condividi un brano o una playlist come link (`irealb://…`) o come pagina HTML, poi:

```
python ireal_cli.py "irealb://…" -o ~/Brani/ireal              # un link: un brano o una playlist intera
python ireal_cli.py playlist.html -o ~/Brani/ireal --list      # solo l'elenco dei brani
python ireal_cli.py playlist.html -o ~/Brani/ireal             # converte tutti i brani
python ireal_cli.py playlist.html -o ~/Brani/ireal --match blue --pdf   # solo alcuni, anche in PDF
python ireal_cli.py playlist.html -o ~/Brani/ireal --literal   # struttura esattamente com'è in iReal Pro
```

**Ritornelli e richiami.** Molti brani di iReal Pro scrivono per esteso le parti che si ripetono (iReal Pro non ha
richiami). Lo strumento le ricostruisce, solo dove le battute sono identiche e senza segni:

- una sezione la cui seconda metà ripete la prima diventa un **ritornello** `|: … :|`, con 1ª e 2ª volta se cambiano
  solo le ultime battute;
- una sezione uguale a una già scritta con la stessa lettera diventa un **richiamo** `{ref: A}`, oppure
  `{ref: A $once}` se è uguale a un solo giro del suo ritornello.

Con `--literal` il brano resta esattamente com'è scritto in iReal Pro, per esteso.

- Il link va tra virgolette, perché contiene caratteri speciali per il terminale.
- I file non vengono mai sovrascritti: un brano già presente riceve un nome nuovo.
- Ogni brano ha il tag **`ireal`**; quelli con qualcosa da controllare anche **`import_warn`** (nell'app: `#import_warn`).
- Se la cartella è dentro la libreria dell'app, i brani compaiono dopo un aggiornamento della libreria.

Un esempio con un brano originale: `examples-import/esempio_ireal.txt` (il link) → `esempio_ireal.chs` e `.pdf`.

> Il formato dei link di iReal Pro non è documentato dai suoi autori: lo strumento segue quanto ricostruito da altri
> progetti open source. I dettagli della conversione sono nella SPEC, §9c.
