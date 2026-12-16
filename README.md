# CarrozzerIA

Applicazione che, partendo da una o più foto di un'auto danneggiata, riconosce le parti danneggiate, il tipo e la
gravità di ogni danno con un modello di intelligenza artificiale (Google Gemini) e prepara un preventivo indicativo
di riparazione, calcolato con una formula trasparente a partire da listino ricambi, tempario e tariffa oraria.

Progetto di gruppo per i corsi di Ingegneria del Software e di Intelligenza Artificiale,
Politecnico di Bari, A.A. 2026/2027.

**Gruppo 2**: Michele Albanese, Giulio De Michele, Alessandro L'Incesso.

## Come è organizzato

| Parte | Cartella | Responsabile |
|---|---|---|
| Foto e privacy (caricamento, copertura della targa) | `modulo_foto/` | Michele Albanese |
| Analisi con Gemini e risultati | `modulo_gemini/` | Giulio De Michele |
| Preventivo e archivio dei casi | `modulo_preventivo/`, `dati/` | Alessandro L'Incesso |
| Valutazione dell'accuratezza | `valutazione/` | Giulio De Michele, annotazioni di tutto il gruppo |

Documentazione: `docs/` (riferimento completo, istruzioni di avvio, diagrammi UML).

## Avvio

Vedi `docs/ISTRUZIONI_AVVIO.md`. In breve: creare l'ambiente virtuale, `pip install -r requirements.txt`, creare il
file `.env` con la chiave di Gemini e avviare `streamlit run app.py`.

## Avvertenza

Il preventivo è indicativo e non sostituisce la valutazione di un perito o di un'officina.
