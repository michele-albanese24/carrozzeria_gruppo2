# Riconoscimento dei danni con Gemini e sua valutazione

## 1. Il modello e come lo usiamo

Non addestriamo un modello nostro: usiamo Gemini tramite API, con la libreria `google-genai`. Il modello è
`gemini-3.8-flash`, a pagamento. Nel documento di progetto avevamo indicato `gemini-3.5-flash`, che abbiamo
sostituito.

A ogni chiamata mandiamo una sola foto, già coperta e ridotta a 1600 pixel sul lato lungo (JPEG, qualità 90), insieme
a un prompt. Il prompt chiede per ogni danno la parte, il tipo, la gravità, un riquadro e la confidenza da 0 a 100.
Le parti (17), i tipi (6) e i criteri di gravità (3 livelli) non sono ricopiati a mano: il prompt li prende da
`modelli.py`, lo stesso file che usa il resto dell'app.

Chiediamo la risposta in JSON con uno schema fisso (output strutturato) e la ricontrolliamo con Pydantic. Se il formato
è sbagliato la richiesta si ripete una sola volta. I riquadri arrivano come `[ymin, xmin, ymax, xmax]` su una scala
da 0 a 1000. La temperatura è quella predefinita.

## 2. Le foto

Le foto vengono da **VehiDE** (versione 2, scaricata da Kaggle, licenza CC BY-NC 4.0), che contiene 13.622 immagini.
Citazione: Huynh N. T., Tran N. N. D., Huynh A. T., Hoang V.-D., Nguyen H. D. (2023). VehiDE Dataset: New dataset for
Automatic vehicle damage detection in Car insurance. 15th International Conference on Knowledge and Systems
Engineering (KSE), pp. 1-6. DOI: 10.1109/KSE59128.2023.10299490.

Abbiamo sorteggiato le foto con un seme fisso (2026), così l'elenco si può rifare uguale. Le foto sono state esaminate
nell'ordine di sorteggio, prima di interrogare Gemini, fino ad averne 70 utilizzabili. Per arrivare a 70 ne sono
state scartate 311:

| Motivo dello scarto | Foto |
|---|---|
| Segni o scritte fatte a mano sull'auto (suggeriscono dov'è il danno) | 229 |
| Parte non riconoscibile | 42 |
| Auto smontata | 18 |
| Camion | 10 |
| Stessa auto di un'altra foto | 5 |
| Nessun danno visibile | 4 |
| Persona riconoscibile | 2 |
| Danno su una parte che non è nel nostro elenco | 1 |

Prima di inviare le foto copriamo le targhe (20 foto) e le scritte gialle stampate sulle immagini (60 foto), che
possono contenere targa o email. Le posizioni sono in `coperture.csv`; la copertura usa la classe `Foto` dell'app.
Le foto coperte restano solo in memoria.

**CarDD.** Avevamo previsto anche 100 foto del dataset CarDD (Wang et al., 2023). Abbiamo ottenuto l'accesso al
dataset, ma non l'autorizzazione a inviare le immagini a un servizio esterno, richiesta dalla licenza. La
valutazione usa quindi solo le 70 foto di VehiDE.

Citazione: Wang X., Li W., Wu Z. (2023). CarDD: A New Dataset for Vision-Based Car Damage Detection. IEEE
Transactions on Intelligent Transportation Systems, 24(7), pp. 7202-7214. DOI: 10.1109/TITS.2023.3258480.

## 3. Le annotazioni

Due persone del gruppo annotano le 70 foto separatamente, senza vedere il lavoro dell'altra né le risposte di Gemini.
Chi ha scritto il prompt non annota. I due annotatori hanno risolto i disaccordi insieme, con una pagina che mostra
i due riquadri sulla stessa foto (`risolvi.py`); ogni decisione è salvata in `decisioni.csv`. Il risultato,
`finali.csv`, è il riferimento per le metriche.

In un secondo controllo, fatto dopo il primo calcolo dei risultati, abbiamo tolto 9 danni contati due volte: il
riferimento è passato da 102 a 93 danni. Con la soglia 0,5 la precisione è rimasta 0,23 e il richiamo è passato da
0,27 a 0,29.

L'accordo tra i due si misura con il **kappa di Cohen**, per la gravità nella versione pesata. Si calcola sui danni
segnati da entrambi, cioè con riquadri che hanno un IoU di almeno 0,3.

<!-- inizio kappa -->
| Misura | Valore |
|---|---|
| Danni segnati da entrambi | 55 |
| Danni segnati solo da alessandro | 23 |
| Danni segnati solo da michele | 29 |
| Kappa sulla parte | 0,51 |
| Kappa sul tipo | 0,46 |
| Kappa pesato sulla gravità | 0,43 |
<!-- fine kappa -->

Un kappa tra 0,41 e 0,60 si considera di solito un accordo moderato (scala di Landis e Koch, 1977): anche due persone,
sulle stesse foto, spesso non danno la stessa risposta.

## 4. Come abbiamo fatto le prove

Ogni foto è stata analizzata 3 volte con le stesse impostazioni, per un totale di 210 chiamate. Per ognuna abbiamo
salvato in un file JSON nome della foto, prompt, modello, data e ora, impostazioni, risposta grezza e token usati.

## 5. Le metriche

- **IoU**: superficie in comune tra il riquadro di Gemini e quello annotato, divisa per la superficie che coprono insieme.
- Un danno di Gemini è **giusto** se il tipo coincide e l'IoU è almeno 0,5. Riportiamo anche la soglia 0,3, scelta prima
  di vedere i risultati, perché per i danni sottili (graffi, crepe) basta poco per scendere sotto 0,5.
- **Precisione**: tra i danni segnalati, quanti sono giusti. **Richiamo**: tra i danni annotati, quanti ne trova.
  **F1** riassume le due.
- **Allucinazione**: danno segnalato dove non c'è nessun danno annotato. Un tipo sbagliato nel punto giusto è contato
  a parte.
- Le 3 ripetizioni si sommano.

## 6. Risultati

### 6.1 Formato, costo e tempi

- Tutte le 210 risposte erano nel formato richiesto: il secondo tentativo non è mai servito.
- Costo totale: 0,755 dollari, circa 0,0036 per foto analizzata (prezzi validi fino al 31/12/2026, poi raddoppiano).
  Nel documento di progetto avevamo stimato circa 0,03 dollari per analisi.
- Token medi per chiamata: 1407 in ingresso, 124 di risposta e 554 di ragionamento. Il ragionamento è la parte che
  varia di più (da 114 a 2850).
- Tempo tra una risposta e la successiva: mediana 6,6 secondi, 9,5 nel 90% dei casi, massimo 26,5. È dentro il
  limite di 30 secondi del requisito RNF-01, misurato però sulla nostra connessione e senza controllare la velocità.

### 6.2 Cosa ha segnalato Gemini

In 210 risposte ha segnalato 354 danni, in media 1,7 per foto e al massimo 4. Non ha mai risposto "nessun danno".

| Tipo | Danni | % | | Gravità | Danni | % |
|---|---|---|---|---|---|---|
| crepa | 82 | 23 | | moderato | 155 | 44 |
| ammaccatura | 82 | 23 | | grave | 128 | 36 |
| faro rotto | 76 | 21 | | lieve | 71 | 20 |
| graffio | 64 | 18 | | | | |
| vetro rotto | 50 | 14 | | | | |
| pneumatico a terra | 0 | 0 | | | | |

Le parti più segnalate sono il paraurti anteriore (81), il parabrezza e il faro anteriore (39 ciascuno) e lo
specchietto retrovisore (37).

### 6.3 Variabilità

Rifacendo l'analisi le risposte non sono sempre le stesse:

- stesse parti, tipi e gravità in tutte e 3 le prove: 43 foto su 70;
- stesse parti e tipi (gravità esclusa): 52 foto su 70;
- concordanza media tra due prove della stessa foto: 0,86 su 1 (conta i danni con lo stesso tipo e IoU almeno 0,5).

### 6.4 Precisione, richiamo e allucinazioni

<!-- inizio precisione -->
Foto confrontate: 70 su 70.

Per tipo di danno, con soglia 0,5:

| Tipo | Precisione | Richiamo | F1 |
|---|---|---|---|
| ammaccatura | 0,23 | 0,21 | 0,22 |
| graffio | 0,02 | 0,02 | 0,02 |
| crepa | 0,05 | 0,13 | 0,07 |
| vetro rotto | 0,60 | 0,56 | 0,58 |
| faro rotto | 0,35 | 0,53 | 0,42 |
| pneumatico a terra | - | - | - |
| tutti | 0,23 | 0,29 | 0,26 |

Confronto tra le due soglie (parte e gravità giuste sono contate sui danni giusti):

| Soglia IoU | Precisione | Richiamo | F1 | Allucinazioni | Tipo sbagliato | Parte giusta | Gravità giusta |
|---|---|---|---|---|---|---|---|
| 0,50 | 0,23 | 0,29 | 0,26 | 234 (66%) | 39 | 80% | 80% |
| 0,30 | 0,38 | 0,49 | 0,43 | 155 (44%) | 63 | 73% | 77% |
<!-- fine precisione -->

Gemini va meglio su vetri e fari rotti e molto peggio su graffi e crepe. Con la soglia 0,3 i risultati migliorano
molto: spesso indica la zona giusta, ma con un riquadro impreciso. Contando anche i danni a cui dà il tipo sbagliato,
con questa soglia trova il punto di circa 7 danni annotati su 10, e lì il tipo è giusto circa due volte su tre. Anche
i due annotatori, tra loro, si sono trovati sullo stesso punto in circa 7 casi su 10; il confronto è solo indicativo,
perché il riferimento non è lo stesso.

### 6.5 Confidenza

La confidenza dichiarata è sempre alta: va da 75 a 100, con mediana 95, e il 74% dei danni ha almeno 90. L'avviso
dell'app per i danni sotto il 50% (RS-18) non sarebbe mai comparso su queste foto.

<!-- inizio confidenza -->
| Confidenza dichiarata | Danni | Media | Giusti (soglia 0,5) |
|---|---|---|---|
| 70-79 | 9 | 75 | 0% |
| 80-89 | 82 | 85 | 8% |
| 90-100 | 263 | 95 | 28% |
<!-- fine confidenza -->

Gemini è troppo sicuro di sé: la quota di danni giusti cresce con la confidenza, ma resta molto più bassa del valore
dichiarato. La confidenza quindi non va letta come una probabilità.

## 7. Limiti

- Il campione è più facile del dataset: abbiamo scartato la maggior parte delle foto sorteggiate, soprattutto per i
  segni a mano.
- Non ci sono foto di auto integre, quindi non sappiamo se Gemini inventa danni su un'auto sana.
- Le foto vengono da un solo dataset e 70 sono poche, soprattutto per i singoli tipi di danno.
- Chi annota non è un perito e l'accordo tra i due è solo moderato: il riferimento può contenere errori.
- Le prove sono state fatte in un solo giorno, con un solo modello e un solo prompt. Il modello del fornitore può
  cambiare nel tempo.

## Come rifare le prove

Dalla cartella principale, con le foto preparate (`scegli_foto.py` e `seleziona_foto.py`):

```
python -m valutazione.esegui 70
python -m valutazione.accordo alessandro michele
streamlit run valutazione/risolvi.py     (risolvere i disaccordi, crea finali.csv)
python -m valutazione.completa_relazione
```

`esegui` salta le prove già salvate in `risultati/`: per rifarle davvero la cartella va svuotata, e le chiamate si pagano.
