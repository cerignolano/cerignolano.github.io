# Guida: correggere, aggiungere e pubblicare

Il sito è **https://cerignolano.github.io/**. Si rifà da solo ogni volta che si caricano su
GitHub delle modifiche ai file della cartella `dati/`.

## In breve

1. Correggi o aggiungi una voce in un file della cartella `dati/`.
2. Controlla di non aver fatto errori di scrittura nei file.
3. Se vuoi, guarda il risultato sul tuo computer.
4. Carica le modifiche su GitHub: dopo 2–3 minuti sono online.

Tutti i comandi qui sotto si scrivono in PowerShell, nella cartella del progetto.

## Dove si trovano le cose

| Cosa | File |
|---|---|
| Voci dialetto → italiano | `dati/voci/a.json`, `b.json`, … (una per lettera iniziale) |
| Voci italiano → dialetto | `dati/italiano/a.json`, … |
| Parole per argomento | `dati/temi.json` |
| Abbreviazioni | `dati/abbreviazioni.json` |
| Testi (come si legge, avvertenze, bibliografia, crediti) | `dati/testi/*.md` |
| Poesia | `dati/poesia.json` |
| Illustrazioni | `dati/immagini.json` e `dati/immagini/` |

La lettera del file è la prima lettera della parola **senza accenti né apostrofi**:
*’ngappè* sta in `n.json`, *àbele-àbele* in `a.json`.

Per modificare i file è meglio un editor come **Visual Studio Code** o **Notepad++** (gratuiti):
colorano il testo e segnalano subito virgolette o virgole sbagliate. Va bene anche il Blocco
note, purché si salvi in **UTF-8**.

## Come si scrive il testo

Dentro i campi di testo si usano tre segni:

| Segno | Significato | Esempio | Sul sito |
|---|---|---|---|
| `_…_` | corsivo | `_lat. adventum_` | *lat. adventum* |
| `{e}` | «e» muta | `abbind{e}` | abbind<small>e</small> |
| `^2` | numero di omografo | `magghi{e}^2` | magghie² |

## Correggere una voce

Apri il file della lettera giusta e cerca la parola (Ctrl+F), per esempio `"id": "abbinde"`.
Una voce è fatta così:

```json
{
  "id": "abbinde",
  "lemma": "abbinde",
  "grafia": "abbind{e}",
  "omografo": null,
  "categoria": "s.m.",
  "etimologia": { "testo": "lat. _adventum_", "da_voci": [] },
  "significati": ["Riposo"],
  "fraseologia": [
    { "tipo": "proverbio", "dialetto": "_L’ucchie vol{e} ’u vind{e} e la gamm{e} vol{e} l’abbind{e}_", "italiano": null }
  ],
  "rimandi": [],
  "pagina": 16,
  "testo_libro": "…"
}
```

- `lemma`: la parola senza segni (serve per la ricerca e l'ordine alfabetico).
- `grafia`: la parola come si vede sul sito, con `{e}` e `^2`.
- `significati`: un elenco; ogni significato tra virgolette, separati da virgole.
- `fraseologia`: modi di dire e proverbi. `tipo` può essere `espressione`, `proverbio`,
  `cantilena`, `filastrocca`, `giaculatoria`, `scioglilingua`, `indovinello`; `italiano` è la
  spiegazione (oppure `null` se non c'è).
- `rimandi`: collegamenti ad altre voci, es. `{ "tipo": "vedi", "voce": "ballatoure", "grafia": "ballatour{e}" }`.
  I tipi: `vedi`, `femminile`, `plurale`, `variante`, `forma_moderna`, `forma_arcaica`, `forma_di`.
- `pagina`: la pagina del libro (il sito ci mette il collegamento al PDF).
- `testo_libro`: la voce com'era stampata. Non compare sul sito: serve come riferimento.

Cambia solo il testo **tra le virgolette**. Attenzione a non togliere virgole, virgolette o
parentesi.

## Aggiungere una voce

Copia questo modello in fondo al file della lettera giusta, prima della `]` finale, e metti
una virgola dopo la `}` della voce precedente:

```json
{
  "id": "nuova-parola",
  "lemma": "nuova parola",
  "grafia": "nuov{e} parol{e}",
  "omografo": null,
  "categoria": "s.f.",
  "etimologia": null,
  "significati": ["Primo significato", "Secondo significato"],
  "fraseologia": [],
  "rimandi": [],
  "pagina": null
}
```

- L'**ordine** non conta: il sito mette le voci in ordine alfabetico da solo.
- L'**id** è l'indirizzo della pagina (`cerignolano.github.io/voce/nuova-parola/`): minuscolo,
  accenti sì, apostrofi no, spazi sostituiti da `-`. Deve essere **diverso da tutti gli altri**.
  Se la parola esiste già con un altro significato, usa `-2`, `-3` (e `omografo`: 2, 3).
- `pagina`: `null`, perché la voce non è nel libro.
- Per un'etimologia: `"etimologia": { "testo": "lat. _parola_", "da_voci": [] }`.

## Controllare e vedere il risultato

Controllo dei file (segnala gli errori e dice in quale file e riga):

```powershell
.venv\Scripts\python controlli\verifica_dati.py
```

Per vedere il sito sul computer prima di pubblicarlo:

```powershell
.venv\Scripts\python sito\genera.py
```

```powershell
.venv\Scripts\python sito\anteprima.py
```

poi apri http://localhost:8000 nel browser (Ctrl+C nella finestra di PowerShell per fermare).

## Pubblicare

Tre comandi, uno dopo l'altro (il testo tra virgolette è una breve descrizione della modifica):

```powershell
git add -A
```

```powershell
git commit -m "Corretta la voce abbinde"
```

```powershell
git push
```

Dopo 2–3 minuti il sito è aggiornato. Per controllare apri
https://github.com/cerignolano/cerignolano.github.io/actions:

- **segno verde**: tutto a posto, le modifiche sono online;
- **croce rossa**: c'è un errore nei dati e il sito online è rimasto com'era. Cliccaci sopra per
  leggere il messaggio (è lo stesso di `verifica_dati.py`), correggi e ripubblica.

## Se qualcosa va storto

- **Annullare le modifiche a un file non ancora pubblicate** (si torna all'ultima versione
  salvata):

  ```powershell
  git restore dati\voci\a.json
  ```

- **Su un altro computer**, la prima volta, bisogna preparare l'ambiente Python:

  ```powershell
  python -m venv .venv
  ```

  ```powershell
  .venv\Scripts\pip install -r requisiti-sito.txt
  ```

- Il file `CLAUDE.md` descrive in dettaglio come è fatto il progetto: è utile se chiedi aiuto
  a Claude o a un programmatore.
