# Dizionario dialettale cerignolano — versione digitale

## Obiettivo

Trasformare il *Dizionario dialettale cerignolano etimologico e fraseologico* di Luciano
Antonellis (2ª edizione riveduta e ampliata, Cerignola 2010, 434 pagine) in:

1. **dati strutturati**, una voce per record, puliti e verificati;
2. **un sito web statico** in cui consultare il dizionario in modo comodo (ricerca, navigazione
   per lettera, pagina per ogni voce, proverbi, rimandi cliccabili).

Il proprietario del progetto non è esperto di lessicografia digitale: le scelte tecniche le
propone Claude, spiegandole in modo semplice. In caso di dubbio su contenuti o interpretazione
del testo, **chiedere** invece di inventare.

## Decisioni già prese

- **Diritti**: c'è il permesso di pubblicare l'opera online. Nel sito vanno comunque citati
  autore, edizione e collaboratori (vedi il colophon a pag. 2 del PDF).
- **Hosting**: sito **statico** e gratuito (GitHub Pages o Netlify). Niente server, niente
  database: la ricerca gira nel browser.
- **Contenuti da digitalizzare**:
  - Dialetto → italiano (pagg. 15–259);
  - Italiano → dialetto (pagg. 261–398), compresi i riquadri tematici;
  - Premessa, avvertenze, abbreviazioni, bibliografia, la poesia di Nardiello e le illustrazioni.
  - **Escluso**: il saggio di Nicola Zingarelli (pagg. 399–422), perché è una scansione
    (immagini senza testo).
- **Manutenzione**: dopo l'estrazione il proprietario corregge e aggiunge voci **modificando a
  mano dei file di dati**, poi ripubblica. I dati devono quindi essere leggibili e modificabili
  da una persona, non solo da un programma.

## File sorgente (non modificarli)

| File | Note |
|---|---|
| `Dizionario-dialettale-cerignolano-2010.pdf` | **Fonte principale.** Prodotto con InDesign CS4, testo estraibile (non serve OCR, tranne che per l'appendice Zingarelli, esclusa). Font: Times New Roman (regular, bold, italic, maiuscoletto), Adobe Garamond. |
| `Dizionario-dialettale-cerignolano-2010.html` | Conversione `pdf2htmlEX` (34 MB). Utile solo come riserva: i nomi dei font sono offuscati (`ff3`, `ff4`, …) e il testo è spezzato in righe posizionate in modo assoluto. Preferire il PDF. |

## Struttura del libro (pagine del PDF = pagine stampate)

| Pagine | Contenuto | Note |
|---|---|---|
| 1–4 | Frontespizio, colophon, scheda autore, indice | |
| 7 | Premessa (Nicola Pergola) | testo continuo |
| 9 | Avvertenze | regole di grafia e pronuncia: **da leggere e riportare nel sito** |
| 10 | Abbreviazioni | tabella su due colonne; `pdftotext -layout` mescola sigle e significati: ricostruire l'abbinamento con attenzione |
| 11–12 | Bibliografia generale e particolare | |
| 15–259 | **Dialetto → italiano** | due colonne |
| 261–398 | **Italiano → dialetto** | due colonne, con riquadri tematici |
| 399–422 | Appendice Zingarelli | solo immagini, **esclusa** |
| 423–431 | *U matremonie alla ceregnulaine* (Rocco Nardiello) | poesia in dialetto con traduzione italiana a fronte |
| 432–434 | Colophon di stampa, pagine vuote/immagine di copertina | |

Illustrazioni (immagini nel PDF): pagg. 1, 102, 135, 166, 214, 219, 434 (si estraggono con
`pdfimages`).

## Formato di una voce (Dialetto → italiano)

Esempi reali:

```
abbinde s.m. (lat. adventum) Riposo || prov.: L'ucchie vole 'u vinde e la gamme vole l'abbinde.
abbetumoite agg. (da abbetumè) Asfaltato.
abballatoure vd. ballatoure.
abbraje f. di abbroje.
abbroje s.m. arc. (mod.: ebbroje) Ebreo; Persona che esercita l'usura.
accarugnè/-arse v. (da carogne) Costringere ad arrendersi, soppraffare; Arrendersi.
abbiè v. (lat. ad viam) Avviare, avviarsi (anche: sbiè) || Abbiarse 'nnande: dare o prendere vantaggio di partenza.
```

Schema (le parti tra `[ ]` sono facoltative):

```
LEMMA  CATEGORIA [marca d'uso]  [(ETIMOLOGIA)]  SIGNIFICATO[; Significato…]  [|| FRASEOLOGIA]
```

- **Lemma**: in **grassetto**. Può contenere varianti (`accarugnè/-arse`), trattini
  (`àbele-àbele`), apostrofi (`'ngappè`), punti esclamativi (`abboide!`), più parole
  (`a bacchette`, `accarrè 'u fijne`).
- **Categoria grammaticale**: in *corsivo*, abbreviata: `s.m.`, `s.f.`, `agg.`, `v.`, `avv.`,
  `p.p.`, `loc.`, `loc. avv.`, `escl.`, `prep.`, `agg. e s.`, ecc. L'elenco completo sta a pag. 10.
- **Marca d'uso** facoltativa: `arc.` (arcaico), `desueta`, `onom.`, ecc.
- **Etimologia** tra parentesi tonde: `(lat. adventum)`, `(fr. abandonner)`, `(da abbegnè)`.
  Quando inizia con `da` rimanda a un'altra voce del dizionario: va resa cliccabile.
  Le avvertenze precisano che le etimologie sono «ipotesi di lavoro non definitive».
- **Significati**: il punto e virgola seguito da maiuscola separa significati diversi.
- **Note tra parentesi nel significato**: `(anche: sbiè)` variante, `(mod.: repusè)` forma
  moderna, `(anche nella forma: …)`, `(specie detto di …)`. Le prime due sono rimandi ad altre
  voci.
- **Fraseologia** dopo `||`: modi di dire nella forma `Frase dialettale: spiegazione`, oppure
  proverbi introdotti da `prov.:` (circa 790 proverbi e 1.600 sezioni `||` nella parte
  dialetto → italiano). Nella fraseologia la maiuscola dopo `;` indica una nuova espressione.
- **Voci di solo rimando**: `vd. X` (vedi X), `f. di X` (femminile di X).
- La premessa parla di «dodicimila e passa lemmi»: usare questo numero come controllo
  approssimativo del totale estratto.

### Formato Italiano → dialetto

```
abbassare Avascè, calè.
abitudinario Renzajoule (f.: renzajole).
acciabattare v. abborracciare.
```

`parola italiana` + traduzioni dialettali separate da virgola; `v. X` è un rimando interno.
Contiene anche **riquadri tematici** (es. *abbigliamento* → copricapo, indumenti, tessuti:
elenchi di parole dialettali): vanno estratti come gruppi a parte e mostrati nel sito come
«parole per argomento».

## Insidie dell'estrazione (importante)

- **«e» muta in corpo minore**: secondo le avvertenze, *la e di dimensione minore nei lemmi
  dialettali è muta*. Nel PDF è un carattere con corpo più piccolo (nell'HTML: `class="fs8"`).
  È informazione di pronuncia: **non va persa**. Per rilevarla servono le dimensioni dei
  caratteri, quindi usare **PyMuPDF** (`page.get_text("dict")`, che dà font, dimensione e
  stile di ogni pezzo di testo), non `pdftotext`.
- **Grassetto/corsivo** distinguono lemma, categoria e definizione: anche questo si legge solo
  con PyMuPDF. È il modo più affidabile per capire dove inizia una voce.
- **Due colonne**: leggere prima tutta la colonna sinistra e poi la destra.
- **Testatine** da eliminare: in cima a ogni pagina ci sono la prima voce, il numero di pagina
  e l'ultima voce (es. `abbenge 16 abbuvescioute`) e la lettera iniziale delle sezioni.
- **Sillabazione**: parole spezzate a fine riga (`suona-` / `tori`) e trattini morbidi
  (U+00AD, es. `verg­ogna`). Ricongiungere, ma attenzione ai trattini veri (`àbele-àbele`,
  `accarugnè/-arse`). Il trattino resta se la forma è una reduplicazione, se la forma con
  trattino compare altrove nel libro, o se la coppia è nell'elenco `TRATTINI_VERI` di
  `estrai_grezzo.py` (casi trovati a mano, es. «via XXIV Maggio-vico V»).
- **Voci che continuano** da una colonna o da una pagina all'altra.
- **Codifica**: con `pdftotext` usare sempre `-enc UTF-8` (senza, le vocali accentate
  escono rovinate). Apostrofi tipografici (`'`) e accenti (à è é ì ò ù) vanno conservati tali e
  quali nei dati; si normalizzano solo per la ricerca.
- **Omografi numerati**: le voci omografe hanno un numero in apice in corpo minore
  (`magghie¹`, `magghie²`, `magghie³`), anche nei rimandi (`da maite²`). Circa 780 nella parte
  dialetto → italiano.
- **Spazi «fantasma»**: il PDF contiene spazi a larghezza zero dentro le parole (PyMuPDF
  restituirebbe «c a dute» per «cadute», «Ele na» per «Elena»). Vanno scartati in base alla
  posizione dei caratteri (modalità `rawdict`).
- **Maiuscoletto** (titoli e sottotitoli dei riquadri, es. «tessuti»): le minuscole sono in
  corpo minore ma **non** sono «e» mute.
- **Riquadri tematici**: rettangoli a fondo grigio a tutta larghezza (dalla pagina 262); il
  testo dentro ha corpo 9,5 ed è escluso dal flusso delle colonne.
- **Refusi dell'originale** (es. `darla vinta..`, `Balbutire`, `soppraffare`): **non
  correggerli** in automatico. Segnalarli in un elenco a parte perché decida il proprietario.
- **Voci doppie o fuori ordine** esistono già nel libro (es. `a bezzeffe` compare due volte):
  conservarle e segnalarle, non unirle di nascosto.

## Strumenti disponibili sulla macchina

- Windows 11, Python 3.12, Git, Poppler (`pdftotext`, `pdfinfo`, `pdfimages`, `pdffonts`).
- **Node.js non è installato**: evitare strumenti che lo richiedono, salvo accordo con il
  proprietario.
- Da installare (in un ambiente virtuale `.venv`): `pymupdf`, `jinja2`, `pytest`.

## Architettura proposta

Tutto in Python, senza framework JavaScript da compilare:

```
DizionarioCerignolano/
├── CLAUDE.md
├── *.pdf, *.html              # sorgenti originali, non toccare
├── estrazione/                # script Python di estrazione (si usano una volta sola, poi restano come riferimento)
├── dati/
│   ├── voci/a.json … z.json    # dialetto → italiano, un file per lettera  ← FONTE DI VERITÀ
│   ├── italiano/a.json …       # italiano → dialetto
│   ├── temi.json               # riquadri tematici
│   ├── abbreviazioni.json
│   ├── testi/*.md              # premessa, avvertenze, bibliografia, poesia
│   └── immagini/
├── sito/                      # generatore del sito (Python + modelli Jinja2, CSS, JS)
├── controlli/                 # test e verifiche sui dati
└── pubblico/                  # sito generato (non modificare a mano, si rigenera)
```

### Regola fondamentale sui dati

Una volta che l'estrazione è stata verificata e approvata, i file in `dati/` diventano la
**fonte di verità** e il proprietario li modifica a mano. **Gli script di estrazione non devono
mai più sovrascriverli**: se occorre rifare un'estrazione, si scrive in una cartella separata e
si confrontano le differenze prima di applicarle.

### Modello di una voce (dialetto → italiano, in uso)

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
    { "tipo": "proverbio", "dialetto": "_L’ucchie vol{e} ’u vinde e la gamm{e} vol{e} l’abbind{e}_", "italiano": null }
  ],
  "rimandi": [],
  "pagina": 16,
  "testo_originale": "abbind{e} _s.m._ (lat. _adventum_) Riposo || _prov.: L’ucchie …_",
  "dubbi": []
}
```

- **Markup nei campi di testo**: `_corsivo_`, `{e}` = «e» muta, `^2` = numero in apice.
  `lemma` è la forma semplice (senza markup, per ricerca e ordinamento); `grafia` è la forma
  da mostrare.
- `id`: lemma in minuscolo, **accenti conservati** (in dialetto `a` ≠ `à`), apostrofi e `!?`
  tolti, spazi → `-`. Omografi numerati nel libro: `magghie-1`, `magghie-2`. Altre collisioni
  (es. *Agunije* predica / *agunije* agonia, *angoure* / *angoure!*): si aggiunge la categoria
  (`angoure-escl`). Le maiuscole da sole non distinguono gli id, perché su Windows le cartelle
  `Acquaroule/` e `acquaroule/` coincidono.
- `omografo`: il numero in apice del libro, oppure `null`.
- `etimologia.da_voci`: le voci del dizionario citate in etimologie interne (`da …`,
  `dim. di …`, `accr. di …`, …); diventeranno link.
- `fraseologia[].tipo`: `espressione` (modo di dire, di solito con spiegazione), `proverbio`,
  `cantilena`, `filastrocca`, `giaculatoria`, `scioglilingua`, `indovinello`.
- `rimandi[].tipo`: `vedi` (vd./v.), `femminile`, `plurale`, `forma_moderna`,
  `forma_arcaica`, `variante` (da «anche:», «o:»), `forma_di`.
- `testo_originale`: la voce com'è stampata, per i controlli.
- `dubbi`: casi da rivedere (vedi il rapporto). `rimandi_non_trovati` ed
  `etimologie_non_trovate` compaiono solo quando servono.

Regole di analisi scoperte sui dati:
- Ogni voce inizia a capo con il lemma in grassetto (nessuna eccezione nel libro).
- **«v.» in corsivo = verbo; «v.» in tondo seguito solo da una voce in corsivo = vedi**
  (es. *fàbbreche* v. *fràbbeche*). Se dopo la «v.» in tondo c'è altro, è un verbo con un
  refuso tipografico (es. *cazziè*).
- Il `;` seguito da maiuscola separa i significati; nella fraseologia il `;` seguito da testo
  in corsivo separa le espressioni.
- Il `:` separa espressione e spiegazione solo se dopo viene testo in tondo; nei proverbi
  tutti in corsivo (es. «L’arte gaje giardeine: se non accugghie la sere…») fa parte del
  proverbio.
- `||` separa sempre i blocchi, anche quando una parentesi è rimasta aperta per errore.

### Modello di una voce italiano → dialetto e di un riquadro (in uso)

```json
{
  "id": "abitudinario",
  "lemma": "abitudinario",
  "nota": null,
  "traduzioni": [
    { "grafia": "Renzajoul{e}", "voce": "Renzajoule", "omografo": null,
      "nota": "f.: _renzajol{e}_",
      "forme": [{ "tipo": "femminile", "grafia": "renzajol{e}", "voce": "renzajole" }],
      "id_voci": [] }
  ],
  "fraseologia": [],
  "rimandi": [],
  "pagina": 261,
  "testo_originale": "abitudinario _Renzajoul{e}_ (f.: _renzajol{e}_).",
  "dubbi": []
}
```

- `nota` della voce: precisazione prima della traduzione, es. *aborto* «(di bovini e ovini)».
- `traduzioni[].nota`: es. `inf.`, `arc.`, `fetta`, `f.: …`; `forme` ne estrae le forme
  collegate (femminile, plurale, variante…).
- `traduzioni[].id_voci`: le voci dialetto → italiano corrispondenti (più di una se ci sono
  omografi e il libro non dice quale; vuoto se la parola non è a lemma).
- `fraseologia`: `{italiano, dialetto}`, da «|| In bocca: _’mmocche_».
- `rimandi`: `{tipo: "vedi", voce: <lemma italiano>}` da «v. abborracciare».

Riquadri (`temi.json`): `{id, titolo, pagina, gruppi: [{titolo | null, parole: [...]}]}`, dove
ogni parola ha la stessa forma di una traduzione. 23 riquadri, alcuni con sottogruppi
(es. *abbigliamento*: copricapo, indumenti, tessuti; *mestieri*: barbiere, calzolaio, …).

## Il sito

Funzioni (in ordine di priorità):

1. **Ricerca** istantanea nel browser, in entrambe le direzioni, tollerante: senza distinzione
   di accenti, apostrofi e maiuscole (`abbruscè` = `abbrusce`), con suggerimenti mentre si
   scrive e ricerca anche dentro i significati italiani.
2. **Pagina per ogni voce**, con indirizzo stabile (es. `/voce/abbinde/`), condivisibile e
   indicizzabile dai motori di ricerca.
3. **Navigazione per lettera** (A–Z) in entrambe le sezioni.
4. **Rimandi cliccabili**: `vd.`, `f. di`, `(da …)`, `(anche: …)`, `(mod.: …)`, `v.`.
5. **Abbreviazioni spiegate** al passaggio del mouse o al tocco (`s.m.` → sostantivo maschile).
6. **Proverbi e modi di dire**: sezione dedicata da sfogliare, più un «proverbio del giorno».
7. **Parole per argomento** dai riquadri tematici.
8. Pagine **Avvertenze (guida alla pronuncia), Abbreviazioni, Bibliografia, Poesia,
   Crediti**.
9. «e» muta resa graficamente in modo distinguibile (come nel libro), con spiegazione.

Requisiti: in italiano; ben usabile da **telefono**; leggibile anche da utenti anziani
(caratteri grandi, buon contrasto); accessibile; leggero (indice di ricerca caricato una volta
sola, compresso); funzionante senza connessione dopo la prima visita è un plus, non un obbligo.
Citare sempre autore ed edizione e un link alla pagina dei crediti.

## Piano di lavoro

1. ✅ **Estrazione grezza** — `estrazione/estrai_grezzo.py` scrive in `estrazione/output/`
   (ignorata da Git, si rigenera in circa un minuto):
   - `*.righe.jsonl`: una riga del libro per record, con pezzi di testo marcati per stile
     (`r`, `b`, `i`, `bi`, `sc`) e tipo (`testo`, `e_muta`, `apice`);
   - `*.markup.txt`: la stessa cosa in forma leggibile (`**grassetto**`, `_corsivo_`, `{e}`
     per la «e» muta, `^2` per l'apice, `[sc]…[/sc]` per il maiuscoletto);
   - `italiano_dialetto.riquadri.jsonl`, `*.sillabazione.json` (ogni parola ricomposta),
     `*.testatine.json`, `riepilogo.json`.
   - `estrazione/campione.py [pagine]` crea `campione.html`, con la pagina del PDF accanto al
     testo estratto, per il controllo a occhio.
   - Verifica fatta: in entrambe le sezioni le lettere estratte coincidono una per una con
     quelle di `pdftotext` (testatine escluse), quindi non si perde e non si duplica nulla.
     Le «e» mute risultano solo in grassetto/corsivo, cioè solo nelle parole dialettali (con 2
     eccezioni in tondo, da segnalare: `cart{e}` a pag. 62 e `Masturbazion{e}` a pag. 197).
2. ✅ **Divisione in voci** (dialetto → italiano): **9.855 voci**. Nota: la premessa parla di
   «dodicimila e passa lemmi», probabilmente contando anche la sezione italiano → dialetto o le
   locuzioni; il conteggio qui è quello dei lemmi a capo in grassetto.
3. ✅ **Scomposizione** nei campi — `estrazione/analizza_voci.py` →
   `estrazione/output/voci_dialetto.json`. Test: `.venv/Scripts/python -m pytest controlli`.
   `estrazione/campione_voci.py [pagine]` crea `campione_voci.html` (pagina del PDF accanto
   alle voci scomposte).
4. ✅ **Controlli** — `controlli/rapporto_voci_dialetto.md` (si rigenera; non modificarlo a
   mano). Verifiche automatiche: ogni lettera del testo finisce in una voce e, dentro la voce,
   in un campo (le eccezioni sono segnalate come dubbi); rimandi ed etimologie interne
   confrontati con i lemmi esistenti. Restano da far rivedere al proprietario: 76 voci con
   dubbi (soprattutto particolarità del libro: voci senza categoria, parentesi non chiuse,
   omografi senza numero), 179 rimandi a lemmi non trovati (varianti grafiche o refusi).
   I dati sono stati portati in `dati/` con `estrazione/promuovi_dati.py` (vedi passo 7).
5. ✅ **Italiano → dialetto e riquadri** — `estrazione/analizza_italiano.py` →
   `estrazione/output/voci_italiano.json` (9.422 voci) e `temi.json` (23 riquadri, 3.667
   parole); rapporto in `controlli/rapporto_italiano.md`; campione con
   `estrazione/campione_italiano.py [pagine]`. Tutte le lettere della sezione finiscono in un
   campo. L'86% delle traduzioni e il 90% delle parole dei riquadri sono collegate a una voce
   dialetto → italiano. Particolarità gestite: lemmi italiani su due righe (tutto in
   grassetto), parentesi aperta in grassetto e chiusa in tondo (*acido (di ricotta)*), nota
   staccata dalla traduzione da una virgola (*cumboire, (f.: cummaire)*). L'ultima pagina
   (397–398) contiene il titolo «appendice» e una nota sul saggio di Zingarelli: esclusi dalle
   voci, la nota andrà con i testi.
6. ✅ **Testi e immagini** — `estrazione/estrai_testi.py` → `estrazione/output/testi/`
   (`premessa.md`, `avvertenze.md`, `bibliografia.md`, `crediti.md`, `abbreviazioni.json`
   con 106 sigle, `poesia.json` con 372 versi allineati dialetto/italiano e il traduttore
   Franco Di Francesco, `immagini.json`) e `estrazione/output/immagini/` (copertina, quarta e
   5 illustrazioni di mestieri: *’U firracavadde*, *’U maste carrijre*, *’U panareddoire*,
   *’U seddoire*, *I firre du sfussatoure*). Le descrizioni delle immagini e i loro
   collegamenti alle voci (`VOCI_ILLUSTRATE`) li ho scritti io guardando le immagini: sono
   da confermare. Campione: `estrazione/campione_testi.py`. Verifica: le lettere di ogni testo
   coincidono con `pdftotext`.
   - Nei Markdown: `_corsivo_`, `**grassetto**`, `{e}`, e `<span class="sc">…</span>` per il
     maiuscoletto (autori in bibliografia). Serve la libreria `markdown` (installata).
   - **La tabella delle abbreviazioni del libro è incompleta**: 32 sigle usate nelle voci non
     ci sono (la più frequente: *fr.* = francese, in 426 voci). Spiegazioni proposte in
     `estrazione/abbreviazioni_aggiuntive.json` (scritto a mano, non generato), con
     `da_verificare` per i casi incerti (*apopl.*, *ger.*, *log.*, *met.*, *etn.*, *pr.*).
     Nota: nella tabella *ind.* = «indiano», ma nella voce *tàvele* «ind.:» introduce un
     indovinello (così è trattato).
   - Escluso: la nota a p. 398 sul saggio di Zingarelli (fa parte dell'appendice esclusa).
7. ✅ **Dati definitivi, generatore del sito e ricerca.**
   - `estrazione/promuovi_dati.py` (usato una volta, si rifiuta di ripartire se `dati/` esiste)
     ha creato `dati/`: `voci/a.json…` e `italiano/a.json…` (divisi per lettera iniziale senza
     accenti né apostrofi), `temi.json`, `abbreviazioni.json` (106 del libro con
     `"fonte": "libro"` + 32 aggiunte con `"fonte": "aggiunta"` e `da_verificare`),
     `poesia.json`, `immagini.json`, `immagini/`, `testi/*.md`. Nelle voci il campo
     `testo_originale` è diventato `testo_libro`; `dubbi` e i campi «non trovati» sono stati
     tolti (restano nei rapporti in `controlli/`). **Da qui `dati/` è la fonte di verità.**
   - `sito/dati.py`: carica e verifica `dati/` (errori bloccanti: JSON rovinato, campi
     mancanti, id doppi o non validi; avvisi: rimandi senza destinazione, `_` non bilanciati).
     Riordina le voci alfabeticamente, così una voce aggiunta a mano va al posto giusto.
     `controlli/verifica_dati.py` stampa errori e avvisi.
   - `sito/genera.py` → `pubblico/` (cancellata e rifatta ogni volta; ~9.900 pagine, ~48 MB,
     ~40 secondi). `sito/resa.py`: markup → HTML, abbreviazioni come `<abbr title>`,
     collegamenti. Modelli Jinja2 in `sito/modelli/`, CSS e JS in `sito/statico/`.
     Anteprima: `sito/anteprima.py` (http://localhost:8000, anche in `.claude/launch.json`).
     `controlli/verifica_link.py` controlla tutti i collegamenti interni (272.000, nessuno
     rotto). Test: `controlli/test_sito.py`.
   - Indirizzi **relativi** (`../../voce/x/`), così il sito funziona in qualunque cartella di
     GitHub Pages. Fa eccezione `404.html`: va sistemata quando si conosce l'indirizzo.
   - Pagine: `/` (proverbio del giorno, lettere), `/voce/<id>/` (una per voce: categoria ed
     etimologia con abbreviazioni spiegate, significati, rimandi, fraseologia, illustrazione,
     omografi, voci italiane e argomenti collegati, voce precedente/successiva; il
     testo com'era stampato, `testo_libro`, resta solo nei dati, per scelta del proprietario), `/dialetto/<l>/`, `/italiano/<l>/` (una pagina per lettera, ogni
     voce con ancora `#id`), `/argomenti/`, `/proverbi/` e `/modi-di-dire/` (con filtro),
     `/cerca/?q=`, e i testi (`/come-si-legge/` = avvertenze del libro, `/avvertenze/` =
     avvertenze della versione digitale, `/abbreviazioni/`,
     `/bibliografia/`, `/poesia/`, `/illustrazioni/`, `/crediti/`).
   - Collegamenti nel testo: una parola in corsivo diventa link se è a lemma e se è un rimando
     della voce (`rimandi`, `etimologia.da_voci`) oppure segue «da», «di», «anche:», «mod.:»,
     «arc.:», «vd.», «v.», «cfr.» (le parole latine, francesi… non diventano link). Nelle
     traduzioni italiane con più omografi possibili si mostrano i numeri ¹ ² cliccabili.
   - Ricerca (`sito/statico/sito.js`): `cerca.json` (1,5 MB, compresso dal server) scaricato
     alla prima ricerca; contiene anche la `grafia` (per mostrare la «e» muta nei suggerimenti).
     Senza accenti, apostrofi e maiuscole. **Tollerante con la grafia** (richiesta del
     proprietario: il cerignolano scritto non è standardizzato): una parola scritta senza le
     «e» mute (*pgghiè* → *p{e}gghiè*) conta come esatta; per le parole dialettali c'è anche
     una distanza «pesata» in cui costano poco la «e» muta omessa o sostituita (0,1–0,2),
     e/i e o/u scambiate (0,3, es. *fredde* → *fridde*), consonanti doppie/semplici, c/k e
     i/j (0,3), le altre vocali (0,6); gli altri errori costano 1. Ordine: esatta, inizio,
     simile, contenuta, simile all'inizio (mentre si scrive), nei significati/traduzioni, nei
     modi di dire. Suggerimenti navigabili con le frecce e pagina dei risultati raggruppati.
   - In prima pagina **parola del giorno** e **proverbio del giorno**, scelti nel browser con
     `(giorno * 7919) % quanti` (stessa formula in `genera.py`, che li scrive per chi non ha
     JavaScript), più i pulsanti «Un'altra parola» / «Un altro proverbio» (a caso). Parole
     candidate: con significato proprio e categoria s.m., s.f., v., agg., avv., loc., escl.
   - **Libro e versione digitale sono distinti** (richiesta del proprietario):
     - «Come si legge» (`/come-si-legge/`) mostra le avvertenze del libro sotto il titolo
       «Dal libro», dopo un riquadro sulla resa grafica del sito;
     - «Avvertenze» (`/avvertenze/`, testo in `dati/testi/avvertenze_sito.md`) spiega che il
       testo è fedele al libro, errori e termini desueti compresi, e che l'estrazione
       automatica può aver lasciato errori di trascrizione da verificare sul libro;
     - ogni voce (dialetto e italiano), proverbio, modo di dire, riquadro, illustrazione,
       la poesia, le abbreviazioni e la bibliografia hanno un link alla pagina del PDF del libro
       sul sito del Comune di Cerignola (`PDF_LIBRO` in `genera.py`, `#page=N`; le pagine del
       PDF coincidono con quelle stampate). Si apre in una nuova scheda.
   - Decisioni del proprietario: **la premessa non va nel sito** (riguarda il libro stampato;
     `dati/testi/premessa.md` resta nei dati) e i crediti dicono che sono escluse la premessa
     e l'appendice Zingarelli, senza spiegarne il motivo; niente scritta «pubblicato con
     autorizzazione»; nel piè di pagina solo Avvertenze (quelle del sito), Abbreviazioni, Bibliografia, Crediti
     (poesia e illustrazioni sono raggiungibili dalla prima pagina); niente riquadro «com'è
     scritta nel libro» nelle voci.
   - Grafica: «e» muta più piccola e di colore più chiaro (scelta proposta, da confermare),
     caratteri grandi (18 px di base), contrasto alto, menu che va a capo sul telefono.
     Tema chiaro/scuro: di base segue l'impostazione del dispositivo; il pulsante con
     sole/luna nella testata lo cambia e la scelta resta salvata nel browser
     (`localStorage`, attributo `data-tema` su `<html>`, applicato prima del disegno).
8. ✅ **Pubblicazione** su **https://cerignolano.github.io/** (organizzazione GitHub
   `cerignolano`, repository pubblico `cerignolano/cerignolano.github.io`, ramo `main`).
   - `.github/workflows/pubblica.yml`: a ogni `git push` su `main` GitHub installa
     `requisiti-sito.txt`, esegue `controlli/verifica_dati.py`, `sito/genera.py` e
     `controlli/verifica_link.py`, poi pubblica `pubblico/`. Se un controllo fallisce il sito
     online resta com'era. Settings → Pages → Source: GitHub Actions.
   - La storia è stata ridotta a un unico commit iniziale prima del primo caricamento, su
     richiesta del proprietario. I commit usano l'email anonima di GitHub del proprietario
     (impostata solo in questo repository): non usare la sua email personale.
   - PDF e HTML originali del libro sono esclusi dal repository (`.gitignore`).
   - `GUIDA.md`: istruzioni per il proprietario (correggere e aggiungere voci, controllare,
     vedere in anteprima, pubblicare, leggere l'esito su
     https://github.com/cerignolano/cerignolano.github.io/actions).
   - Le voci aggiunte a mano possono avere `"pagina": null`: il sito non mostra il link al PDF.

Procedere un passo alla volta, mostrando al proprietario un campione dei risultati prima di
passare al successivo.

## Convenzioni

- Codice, commenti, messaggi e documentazione in **italiano** (anche i nomi di file e campi,
  dove ragionevole).
- File di testo e dati in UTF-8, JSON con indentazione di 2 spazi e `ensure_ascii=False`
  (così gli accenti restano leggibili quando il proprietario apre i file).
- Gli script devono poter essere rilanciati senza effetti collaterali e stampare un riepilogo
  chiaro (quante voci, quanti avvisi).
- Testare la scomposizione con `pytest` su esempi reali presi dal libro (come quelli sopra).
- I file grandi generati (`pubblico/`, estrazioni intermedie) non vanno nel repository Git.
- Il progetto non è ancora un repository Git: inizializzarlo prima di scrivere codice.

## Domande aperte (da chiarire con il proprietario quando servono)

- Nome e indirizzo del sito.
- La resa della «e» muta scelta (più piccola e più chiara): da confermare.
- Se in futuro si vorranno contributi da altre persone (oggi no: modifica solo il proprietario).
- Se aggiungere in seguito registrazioni audio della pronuncia.
  Idea del proprietario (futuro): far registrare la pronuncia ai visitatori. GitHub Pages
  serve solo file e non può ricevere le registrazioni: servirà un servizio esterno per
  raccoglierle (es. Supabase, Firebase, Cloudflare R2), la revisione del proprietario prima
  della pubblicazione e il consenso di chi registra (la voce è un dato personale). Le
  registrazioni approvate possono poi essere copiate nel sito come normali file audio.
