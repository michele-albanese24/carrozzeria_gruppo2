from typing import get_args
from modelli import Parte, Tipo, CRITERI_GRAVITA

def costruisciPrompt() -> str:
    # le parole ammesse le prendo da modelli.py, così non le ricopio a mano
    parti = ", ".join(get_args(Parte))
    tipi = ", ".join(get_args(Tipo))

    # i criteri sono in un dizionario: scrivo una riga per ogni gravità
    criteri = ""
    for nome, descrizione in CRITERI_GRAVITA.items():
        criteri = criteri + "- " + nome + ": " + descrizione + "\n"

    # il testo che mando a Gemini insieme alla foto
        
    testo = f"""Sei un perito di carrozzeria. Osserva la foto di un'auto e cerca i danni visibili.
Per ogni danno indica:
- parte: scegli solo tra queste: {parti}
- tipo: scegli solo tra questi: {tipi}
- gravita: scegli tra lieve, moderato e grave, secondo questi criteri:
{criteri}
- riquadro: la zona del danno nel formato [ymin, xmin, ymax, xmax], con numeri interi da 0 a 1000
- confidenza: quanto sei sicuro, con un numero intero da 0 a 100
Indica un riquadro per ogni danno, anche se i danni si sovrappongono.
Se nella foto non ci sono danni, restituisci una lista di danni vuota."""
    return testo