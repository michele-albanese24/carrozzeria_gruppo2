# Il modulo Analisi con Gemini

## Cosa fa

Il modulo riceve una foto già coperta e ridimensionata dal modulo foto, la manda a Gemini, controlla la risposta e
restituisce la lista dei danni (`list[Danno]`). Per ogni danno abbiamo parte, tipo, gravità, riquadro e confidenza
(RS-09). Si occupa anche di mostrare i risultati: i riquadri numerati, l'elenco e gli avvisi. Il costo non lo chiede
al modello: lo calcola il modulo preventivo da listino e tempario.

| File | Contenuto |
|---|---|
| `prompt.py` | `costruisciPrompt()`, il testo che accompagna la foto |
| `servizio_gemini.py` | la classe `ServizioGemini` (`analizza`, `controllaFormato`) e `analizzaConRiprova` |
| `riquadri.py` | la conversione delle coordinate e il disegno dei riquadri |
| `interfaccia_risultati.py` | le funzioni Streamlit che mostrano danni e avvisi |

## Il modello

Non addestriamo un modello nostro, perché servirebbero moltissime foto annotate e molta potenza di calcolo. Usiamo
Gemini tramite API, con la libreria `google-genai`. Nel documento di progetto avevamo indicato `gemini-3.5-flash`,
poi sostituito con `gemini-3.8-flash`. Il nome è fisso nel codice, così le prove si possono ripetere. Usiamo il livello
a pagamento, perché in quello gratuito Google può usare i contenuti inviati.

La chiave sta nel file `.env`, che non va su GitHub. Il collegamento viene creato solo al momento dell'analisi: l'app
si apre anche senza chiave e in quel caso mostra un messaggio.

## Il prompt

Il prompt chiede al modello di comportarsi da perito di carrozzeria e di indicare, per ogni danno, i cinque dati
elencati sopra. Le 17 parti, i 6 tipi e i criteri delle 3 gravità non sono ricopiati a mano: il prompt li legge da
`modelli.py`, il file comune a tutti i moduli. Chiediamo un riquadro per ogni danno, anche se i danni si
sovrappongono, e una lista vuota se non ce ne sono.

I casi simili dell'archivio non vengono inseriti nel prompt. È una scelta del gruppo: servono solo a confrontare i
costi dopo l'analisi.

## La risposta e i controlli

La foto parte come JPEG tenuto in memoria, senza mai essere salvata su disco, ed è sempre la versione coperta
(RS-06). A Gemini chiediamo un output strutturato, cioè una risposta JSON con la forma di `RispostaGemini`. La
ricontrolliamo comunque con Pydantic: la parte, il tipo e la gravità devono essere tra quelli ammessi, il riquadro
deve avere quattro numeri e la confidenza deve stare tra 0 e 100 (RS-13, RS-14, RS-15, RS-16). Ogni voce valida
diventa un oggetto `Danno`.

Per ogni chiamata il servizio conserva data, modello, prompt, risposta e numero di token. Questi dati ci sono serviti
per la valutazione.

## Errori

Se la risposta ha un formato sbagliato la richiesta si ripete una sola volta (RS-10). Se sbaglia di nuovo compare un
errore e le foto restano caricate (RS-11).

Negli altri casi non si ripete. Il programma distingue tra chiave mancante, chiave non autorizzata, troppe richieste,
altri errori di Gemini e mancanza di connessione, e mostra un messaggio in italiano (RS-12). L'app resta aperta
(RNF-06).

## Riquadri e risultati

Gemini restituisce i riquadri come `[ymin, xmin, ymax, xmax]` su una scala da 0 a 1000. Per disegnarli li
convertiamo in pixel (`valore * dimensione / 1000`, le x sulla larghezza e le y sull'altezza) e cambiamo l'ordine,
perché Pillow vuole prima la x. Se gli angoli arrivano scambiati vengono rimessi in ordine. Il disegno si fa su una
copia della foto.

I numeri sui riquadri sono gli stessi dell'elenco e continuano da una foto all'altra (RS-17). L'interfaccia mostra un
avviso per i danni con confidenza sotto il 50% (RS-18), segnala quando non ci sono danni (RS-19), ricorda che i
risultati vengono da un modello di intelligenza artificiale (RS-20) e, se c'è un danno grave, consiglia di rivolgersi
a un'officina (RS-21).

## Come lo abbiamo provato

`prova_gemini.py` è una pagina che prova il modulo da solo. Per il nuovo tentativo abbiamo usato un servizio finto,
che restituisce risposte giuste o sbagliate scelte da noi, senza chiamate a pagamento. Poi abbiamo provato l'app
completa con una foto vera.

Nella valutazione abbiamo fatto 210 chiamate (70 foto, 3 volte ciascuna). Tutte le risposte erano nel formato
richiesto. Il costo medio è stato di circa 0,0036 dollari per foto e il tempo di risposta di circa 6,6 secondi
(mediana), 9,5 nel 90% dei casi, quindi dentro i 30 secondi di RNF-01 sulla nostra connessione.

## Limiti

Il formato corretto non vuol dire risposta corretta. Con soglia IoU 0,5 la precisione è 0,23 e il richiamo 0,29; con
soglia 0,3 sono 0,38 e 0,49. La confidenza dichiarata è sempre alta, almeno 75 nelle nostre prove, quindi l'avviso
sotto il 50% non è mai comparso. I dettagli sono in `valutazione/relazione_valutazione.md`.
