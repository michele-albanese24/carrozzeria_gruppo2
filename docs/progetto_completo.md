# CarrozzerIA – documento di riferimento completo

Aggiornato al 16 dicembre 2026. Questo documento raccoglie tutto ciò che il gruppo ha deciso e consegnato.
Le regole operative per lo sviluppo sono in `CLAUDE.md` e in `.claude/rules/`; qui ci sono i dettagli da consultare
quando servono.

## 1. Contesto

- **Università**: Politecnico di Bari, laurea triennale in Ingegneria Informatica e dell'Automazione.
- **Corsi**: Ingegneria del Software (Prof.ssa Marina Mongiello) e Intelligenza Artificiale (docenti Martemucci e
  Tavilla). Il progetto vale per entrambi.
- **Gruppo 2**: Michele Albanese, Giulio De Michele, Alessandro L'Incesso. Nessuno ha esperienza di programmazione.
- **Consegne**: documenti in LaTeX (Overleaf), esportati in PDF e caricati su Teams dal portavoce. I punti bonus
  richiedono puntualità e coerenza tra le consegne. Il repository GitHub va condiviso con la professoressa, che
  vedrà chi ha fatto cosa e quando.
- **Esame**: parte teorica sulle slide e parte pratica su Git e diagrammi UML (simulazione con Mentimeter il
  18 dicembre 2026).

### Consegne

| Consegna | Data | Stato |
|---|---|---|
| Idea del progetto | 18 ottobre 2026 | consegnata |
| Stato dell'arte (14 paper) | 12 novembre 2026 | consegnato |
| Requisiti funzionali e non funzionali | 18 novembre 2026 | consegnati |
| Gantt e analisi dei costi | 29 novembre 2026 | consegnati |
| Diagrammi UML (casi d'uso, sequenza, classi) | 13 dicembre 2026 | consegnati |
| Codice, relazione finale, presentazione | entro il 31 dicembre 2026 | da fare |

## 2. Il progetto

Oggi la valutazione dei danni di un'auto incidentata, per trattative o risarcimenti, la fanno i periti, e serve
tempo. CarrozzerIA, partendo da una o più foto di un'auto danneggiata, riconosce le parti danneggiate, il tipo e la
gravità di ogni danno, indica dove si trova nella foto e prepara un **preventivo indicativo**. È pensata per chi ha
un'auto danneggiata (dopo un incidente o prima di venderla) e vuole una prima valutazione prima di andare da un
perito o da un carrozziere. Il nome iniziale era PerizIA; esiste un prototipo in JavaScript, che per il corso viene
**ricostruito da zero in Python** (senza account, sincronizzazione online e uso offline).

### Le tre scelte di fondo
1. **Nessun modello addestrato da noi**: si usa Gemini via API con istruzioni scritte. Per cambiare categorie o
   criteri basta cambiare il prompt.
2. **Il costo non lo decide l'AI**: lo calcola l'app con una formula trasparente (listino ricambi, tempario delle
   ore, tariffa oraria), e ogni valore indica la sua fonte.
3. **Human-in-the-loop**: un caso entra nell'archivio solo se l'utente lo conferma; i casi confermati servono come
   casi simili per confrontare le stime future. Il sistema migliora con l'uso senza riaddestrare nulla.

### Cosa l'app non fa
Niente login né account (un solo utente sul proprio computer); niente salvataggio delle foto (GDPR); non sostituisce
una perizia; internet solo per l'invio a Gemini; non è pubblicata online: gira in locale su Windows 11 e macOS 14 con
Python 3.10 o successivo.

## 3. Requisiti (testo consegnato il 18 novembre)

RU = cosa deve poter fare l'utente; RS = cosa fa il sistema da solo; RNF = requisiti non funzionali.

### Foto
- **RU-01** L'utente deve poter caricare da 1 a 5 foto per ogni analisi.
- **RU-02** L'utente deve poter rimuovere una foto caricata prima dell'avvio dell'analisi.
- **RS-01** Il sistema deve rifiutare i file in formato diverso da JPEG e PNG, mostrando un messaggio che indica i
  formati accettati.
- **RS-02** Il sistema deve rifiutare i file più grandi di 10 MB, mostrando un messaggio che indica la dimensione
  massima.
- **RS-03** Il sistema deve mostrare un'anteprima di ogni foto caricata.

### Copertura della targa
- **RU-03** L'utente deve poter disegnare uno o più rettangoli su ogni foto, per coprire la targa o altre parti che
  vuole nascondere.
- **RU-04** L'utente deve poter cancellare un rettangolo disegnato.
- **RS-04** Il sistema deve riempire di colore nero l'area di ogni rettangolo disegnato dall'utente.
- **RS-05** Il sistema deve mostrare, prima dell'invio, ogni foto esattamente come verrà inviata a Gemini.
- **RS-06** Il sistema deve inviare a Gemini solo la versione della foto con le aree coperte.
- **RS-07** Prima del primo invio di ogni sessione, il sistema deve mostrare un avviso che informa l'utente che le
  foto verranno inviate a un servizio esterno (Gemini).

### Analisi
- **RU-05** L'utente deve poter avviare l'analisi premendo il pulsante Analizza.
- **RS-08** Il sistema deve mostrare un indicatore di attesa durante l'analisi.
- **RS-09** Il sistema deve controllare che la risposta di Gemini contenga, per ogni danno, parte danneggiata, tipo di
  danno, gravità, riquadro (quattro coordinate) e confidenza (numero da 0 a 100).
- **RS-10** Se la risposta di Gemini non rispetta il formato, il sistema deve ripetere la richiesta una volta.
- **RS-11** Se anche la seconda risposta non rispetta il formato, il sistema deve mostrare un messaggio di errore e
  mantenere caricate le foto.
- **RS-12** Se la connessione a internet non è disponibile o Gemini restituisce un errore, il sistema deve mostrare
  un messaggio che indica la causa e mantenere caricate le foto.

### Risultati
- **RS-13** Per ogni danno, la parte danneggiata scelta tra: paraurti anteriore, paraurti posteriore, cofano,
  portellone posteriore, parafango anteriore, parafango posteriore, portiera anteriore, portiera posteriore,
  specchietto retrovisore, faro anteriore, fanale posteriore, parabrezza, lunotto, finestrino laterale, tetto,
  cerchio e pneumatico.
- **RS-14** Per ogni danno, il tipo scelto tra: ammaccatura, graffio, crepa, vetro rotto, faro rotto e pneumatico a
  terra (le 6 categorie del dataset CarDD).
- **RS-15** Per ogni danno, la gravità: **lieve** (piccoli graffi o ammaccature che non alterano in maniera
  significativa la sicurezza o l'estetica dell'auto), **moderato** (grandi ammaccature o il danneggiamento di più
  componenti), **grave** (danni strutturali o meccanici che compromettono la sicurezza e il valore dell'auto in
  maniera significativa).
- **RS-16** Per ogni danno, un livello di confidenza da 0 a 100.
- **RS-17** Un riquadro su ogni danno, disegnato sulla foto e numerato per collegarlo all'elenco.
- **RS-18** Un avviso accanto a ogni danno con confidenza inferiore al 50%, perché il risultato va controllato.
- **RS-19** Se non viene riconosciuto nessun danno, il messaggio "Nessun danno rilevato".
- **RS-20** L'indicazione che i risultati sono stati prodotti da un modello di intelligenza artificiale.
- **RS-21** Se almeno un danno è grave, un avviso di rivolgersi a un'officina, perché la guida può essere pericolosa.

### Preventivo
- **RS-22** Costo di ogni danno `C = R + H × T`: T tariffa oraria; H ore di manodopera del tempario per la
  combinazione di parte, tipo e gravità; R prezzo del ricambio dal listino se la gravità è grave, 0 se è lieve o
  moderata.
- **RS-23** Per ogni danno: prezzo del ricambio, ore di manodopera, tariffa oraria e costo calcolato.
- **RS-24** Il costo totale, somma dei costi dei singoli danni.
- **RS-25** Se la parte danneggiata non è presente nel listino o nel tempario, il danno è "non stimabile", escluso
  dal totale, con segnalazione dell'esclusione.
- **RS-26** Accanto al totale, l'avviso che il preventivo è indicativo e non sostituisce la valutazione di un perito o
  di un'officina.

### Casi simili
- **RS-27** Per ogni danno, il confronto con i danni dell'archivio con caratteristiche molto simili
  (deciso: stessa parte, stesso tipo e stessa gravità).
- **RS-28** Per ogni danno, il numero di danni simili trovati e la media dei loro costi di riparazione.
- **RS-29** Nella media si usa il costo effettivo quando è presente, altrimenti il costo stimato.
- **RS-30** Per ogni danno, la differenza in euro tra il costo calcolato e la media dei casi simili.
- **RS-31** Se non ci sono danni simili, il messaggio "Nessun caso simile in archivio".

### Conferma del caso
- **RU-06** L'utente deve poter confermare il caso con il pulsante "Conferma".
- **RU-07** L'utente deve poter scartare il caso con il pulsante "Scarta".
- **RU-08** Prima della conferma, l'utente può inserire per ogni danno il costo effettivo della riparazione in euro.
- **RS-32** Il caso si salva nell'archivio solo dopo che l'utente ha premuto "Conferma".
- **RS-33** Come costo effettivo si accetta solo un numero maggiore di zero, con messaggio di errore negli altri casi.
- **RS-34** Per ogni caso confermato si salvano: la data, il danno, la parte danneggiata, il tipo, la gravità, la
  confidenza, il costo stimato e, se inserito, il costo effettivo.
- **RS-35** Se l'utente preme "Scarta", non si salva nessun dato del caso.

### Archivio
- **RU-09** L'utente deve poter consultare l'elenco dei casi confermati.
- **RU-10** L'utente deve poter eliminare un caso confermato.
- **RS-36** I casi confermati sono ordinati dal più recente al meno recente.
- **RS-37** Prima di eliminare un caso, il sistema chiede conferma.

### Requisiti non funzionali
- **RNF-01** Risultato (analisi, preventivo e casi simili) entro 30 secondi nel 90% delle richieste, con almeno
  10 Mbit/s (misura su 20 analisi).
- **RNF-02** Ogni foto mandata a Gemini ha il lato più lungo di 1600 pixel al massimo.
- **RNF-03** Chi usa l'app per la prima volta va dal caricamento al preventivo in meno di 3 minuti, senza aiuto
  (prova con 5 persone esterne al gruppo).
- **RNF-04** Ogni messaggio di errore spiega la causa e cosa può fare l'utente.
- **RNF-05** Interfaccia in italiano.
- **RNF-06** Con un errore di connessione o di Gemini l'app resta aperta e utilizzabile (prova con 10 analisi a
  connessione disattivata).
- **RNF-07** I casi confermati restano nell'archivio dopo aver chiuso e riavviato l'app.
- **RNF-08** Nella foto inviata a Gemini nessun punto dell'area coperta ha ancora il colore originale (controllo su
  20 foto).
- **RNF-09** Prezzi dei ricambi, ore di manodopera e tariffa oraria si aggiornano senza toccare il codice.
- **RNF-10** Ogni prezzo e ogni tempo usato nel preventivo indica da dove è stato preso.
- **RNF-11** Funziona su Windows 11 e macOS 14, con Python 3.10 o successivo.
- **RNF-12** Nessuna autenticazione: la usa una sola persona sul proprio computer.
- **RNF-13** Internet serve solo per l'invio delle foto a Gemini (l'archivio si consulta anche senza connessione).
- **RNF-14** Le foto non vengono salvate su disco; nell'archivio solo data, parte, tipo, gravità, confidenza e costi
  di ogni danno (GDPR).

## 4. Diagrammi UML consegnati (sorgenti in `docs/uml/`)

- **Casi d'uso**: attori Utente e Gemini (servizio esterno), nessun login. L'utente avvia Carica foto, Copri targa,
  Avvia analisi, Conferma caso, Scarta caso, Consulta archivio. *Include* (sempre) da Avvia analisi: Analizza foto
  (collegato a Gemini), Calcola preventivo, Cerca casi simili. *Extend* (solo a certe condizioni): Rimuovi foto,
  Cancella rettangolo, Inserisci costo effettivo, Elimina caso.
- **Sequenza** (`sd Analisi completa di una foto`, 36 messaggi): partecipanti Utente, App, Gemini, Listino e
  tempario, Archivio. Messaggi scritti come operazioni con gli stessi nomi del diagramma delle classi:
  `caricaFoto`, `controllaFoto`, `copriArea`, `copriAree`, `avviaAnalisi`, `ridimensiona`, `analizza`,
  `controllaFormato`, `leggi`, `calcolaCosto`, `cercaCasiSimili`, `confrontaConCasiSimili`, `disegnaRiquadri`,
  `calcolaTotale`, `inserisciCostoEffettivo`, `conferma`, `salvaCaso`, `scarta`.
- **Classi**: Analisi, Foto, AreaCoperta, ServizioGemini, Danno, ListinoTempario, VoceListino, VoceTempario,
  CasoConfermato, Archivio. Vincoli: le foto non si salvano su disco; gravità solo lieve/moderato/grave;
  `costoStimato = R + H × T` con R = 0 se non grave; `costoEffettivo > 0`; confidenza 0–100; casi elencati dal più
  recente. ServizioGemini *crea* i Danno (dipendenza); Analisi *usa* ServizioGemini.

Il codice deve restare coerente con questi diagrammi: se qualcosa deve cambiare, va segnalato al gruppo.

## 5. Stato dell'arte: cosa serve per il codice

- **Hasan et al. 2025** (revisione di 55 studi): i sistemi tradizionali sono addestrati su foto annotate a mano;
  problemi aperti con danni lievi o sovrapposti, riflessi, luce e criteri di gravità; metrica di riferimento IoU.
- **Zhang et al. 2020** (Mask R-CNN): approccio addestrato, AP da 0,75 a 0,83. CarrozzerIA valuta solo riquadri,
  non contorni.
- **van Ruitenbeek e Bhulai 2022**: i riflessi fanno vedere danni inesistenti; un riquadro per ogni danno anche se
  sovrapposti.
- **Lin et al. 2025 (INS-MMBench)**: i modelli visione-linguaggio non addestrati sul compito vanno bene nel
  riconoscere, meno nel ragionamento di settore. Modello di riproducibilità: salvare prompt, versione, data,
  impostazioni e risposte grezze.
- **Hogale et al. 2026** (preprint): allucinazioni dal 78% al 31% con più contesto; sistema ibrido in cui il costo
  lo calcola il sistema, come in CarrozzerIA.
- **Wang et al. 2023 (CarDD)**: 4.000 immagini, oltre 9.000 danni, 6 categorie (le stesse dell'app).
- **Suriyapathiraja et al. 2025**: GPT-4o con prompt lungo, molto sensibile alle variazioni del prompt.
- **Everingham et al. 2010 (PASCAL VOC)**: riquadro corretto con IoU > 0,5.
- **Cohen 1960**: kappa per l'accordo tra annotatori.
- **Atil et al. 2025**: lo stesso modello dà risposte diverse a parità di impostazioni (fino al 15%) → 3 ripetizioni.
- **Chen et al. 2024**: il comportamento di un servizio cambia nel tempo → nome del modello fisso, risposte salvate.
- **Xiong et al. 2024**: i modelli sono troppo sicuri quando dichiarano la confidenza → la confidenza è solo
  un'indicazione, da confrontare con la correttezza reale.

## 6. Decisioni prese e incoerenze note

- **Casi simili**: si cercano nell'archivio *dopo* l'analisi, solo per confrontare i costi (versione dei requisiti e
  degli UML). Lo stato dell'arte diceva che si passano a Gemini come esempi nel prompt: idea scartata perché
  l'archivio non conserva le foto e la valutazione dipenderebbe dal contenuto dell'archivio. Da spiegare se la
  professoressa lo chiede.
- **Scala di gravità**: 3 livelli (lieve, moderato, grave), come nei requisiti. Lo stato dell'arte citava 4 livelli:
  nella relazione finale va allineato.
- **Carrozziere**: lo stato dell'arte diceva che un carrozziere avrebbe controllato un campione di annotazioni, ma il
  gruppo non ne ha uno. Le annotazioni le controllano i membri del gruppo; nella relazione va corretto.
- **"Il modello" nei requisiti RS-16 e RS-27–30**: si intende "il sistema". Il confronto con i casi simili lo fa
  l'app, non Gemini.
- **Valutazione**: solo lo stretto necessario (vedi `.claude/rules/valutazione.md`).
- **Gemini**: livello a pagamento, modello `gemini-3.5-flash`; prezzi consultati il 25/11/2026: 1,50 dollari per
  milione di token in ingresso, 9,00 in uscita; circa 0,03 dollari per analisi.

## 7. Pianificazione (Gantt consegnato) e situazione reale

| Attività | Responsabile | Periodo previsto |
|---|---|---|
| Basi di Python e Streamlit | tutti | 30/11 – 06/12 |
| Raccolta listino e tempario | Alessandro | 30/11 – 06/12 |
| Annotazione delle foto | tutti, separatamente | 30/11 – 13/12 |
| Modulo Foto e privacy | Michele | 07/12 – 15/12 |
| Modulo Analisi con Gemini | Giulio | 07/12 – 15/12 |
| Modulo Preventivo e archivio | Alessandro | 07/12 – 15/12 |
| Unione dei moduli | tutti | 16/12 – 20/12 |
| Valutazione (IoU, allucinazioni) | Giulio | 16/12 – 23/12 |
| Test dei requisiti non funzionali | tutti | 21/12 – 23/12 |
| Relazione finale (sospesa 24–26/12) | tutti | 21/12 – 29/12 |
| Presentazione e consegna del codice | tutti | 28/12 – 31/12 |

Al 16 dicembre il codice non è ancora iniziato: le attività di sviluppo sono in ritardo. Priorità: percorso principale
(foto, copertura, analisi, risultati, preventivo), poi casi simili e archivio, e in parallelo la valutazione.
Annotare le ore lavorate serve per confrontare la stima dei costi con il lavoro reale.

## 8. Analisi dei costi consegnata (in breve)

Due stime: COCOMO II Application Composition (64 application point, produttività molto bassa 4 → 16 mesi-persona,
circa 96.000 euro) e function point (52) con COCOMO II Early Design (circa 19,7 mesi-persona). Costo diretto: solo
l'API di Gemini, circa 31 dollari con margine. Conclusione: lavoro grande rispetto al tempo, quindi con date fisse
si riduce l'ambito partendo dal percorso principale.
