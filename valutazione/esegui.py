# manda le foto della valutazione a Gemini e salva un file JSON per ogni prova.
# Si lancia dalla cartella principale del progetto:
#   python -m valutazione.esegui 3     le prime 3 foto, per provare
#   python -m valutazione.esegui 70    tutte le foto

import csv
import json
import sys

from modulo_gemini.prompt import costruisciPrompt
from modulo_gemini.servizio_gemini import ServizioGemini
from valutazione.prepara_foto import CARTELLA, leggiCoperture, preparaFoto

RIPETIZIONI = 3
# prezzi in dollari per milione di token, validi fino al 31/12/2026
PREZZO_INGRESSO = 0.75
PREZZO_USCITA = 3.75

# le scrivo in ogni risultato, per poter ripetere le prove
IMPOSTAZIONI = {
    "lato_massimo_pixel": 1600,
    "qualita_jpeg": 90,
    "formato_risposta": "application/json con schema RispostaGemini",
    "temperatura": "predefinita",
}


def leggiFotoScelte():
    with open(CARTELLA / "foto_scelte.csv", encoding="utf-8") as f:
        return [riga["foto"] for riga in csv.DictReader(f, delimiter=";")]


def calcolaCosto(chiamata):
    ingresso = chiamata["token_ingresso"] or 0
    # anche il ragionamento del modello si paga come uscita
    uscita = (chiamata["token_uscita"] or 0) + (chiamata["token_ragionamento"] or 0)
    return (ingresso * PREZZO_INGRESSO + uscita * PREZZO_USCITA) / 1_000_000


def provaFoto(servizio, foto, prompt):
    # come l'app: se il formato è sbagliato riprova una volta sola (RS-10)
    chiamate = []
    for tentativo in range(2):
        risposta = servizio.analizza(foto, prompt)
        chiamata = dict(servizio.ultimaChiamata)
        chiamata["formato_valido"] = servizio.controllaFormato(risposta)
        chiamate.append(chiamata)
        if chiamata["formato_valido"]:
            break
    return chiamate


def main():
    if len(sys.argv) != 2 or not sys.argv[1].isdigit():
        sys.exit("Scrivi quante foto analizzare, per esempio: python -m valutazione.esegui 3")

    nomi = leggiFotoScelte()[:int(sys.argv[1])]
    risultati = CARTELLA / "risultati"

    # faccio solo le prove che mancano: quelle già salvate non si pagano di nuovo
    daFare = []
    for nome in nomi:
        for numero in range(1, RIPETIZIONI + 1):
            file = risultati / f"{nome[:-4]}_{numero}.json"
            if not file.exists():
                daFare.append((nome, numero, file))

    if not daFare:
        print("Queste foto sono già state analizzate.")
        return

    risposta = input(f"Sto per fare {len(daFare)} chiamate a pagamento. Continuo? (s/n) ")
    if risposta.strip().lower() != "s":
        print("Non ho fatto nessuna chiamata.")
        return

    servizio = ServizioGemini()
    prompt = costruisciPrompt()
    coperture = leggiCoperture()
    spesa = 0

    for i, (nome, numero, file) in enumerate(daFare, start=1):
        foto = preparaFoto(nome, coperture)
        try:
            chiamate = provaFoto(servizio, foto, prompt)
        except Exception as e:
            print(f"Errore sulla foto {nome}: {e}")
            print("Mi fermo. Rilanciando lo stesso comando riparto da qui.")
            break

        dati = {
            "foto": nome,
            "ripetizione": numero,
            "impostazioni": IMPOSTAZIONI,
            "chiamate": chiamate,
        }
        file.write_text(json.dumps(dati, ensure_ascii=False, indent=2), encoding="utf-8")

        spesa += sum(calcolaCosto(c) for c in chiamate)
        print(f"{i}/{len(daFare)}  {nome}  prova {numero}  spesa finora: {spesa:.4f} dollari")


if __name__ == "__main__":
    main()
