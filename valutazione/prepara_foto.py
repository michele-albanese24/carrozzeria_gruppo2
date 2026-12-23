# prepara una foto della valutazione prima di mandarla a Gemini:
# copre targhe e scritte gialle e la riduce a 1600 pixel, come fa l'app.
# La foto coperta resta solo in memoria, non viene salvata.

import csv
from pathlib import Path

from modulo_foto.foto import Foto

# la cartella "valutazione", dove sta questo file
CARTELLA = Path(__file__).parent


def leggiCoperture():
    # per ogni foto, l'elenco dei rettangoli da coprire
    coperture = {}
    with open(CARTELLA / "coperture.csv", encoding="utf-8") as f:
        for riga in csv.DictReader(f, delimiter=";"):
            coperture.setdefault(riga["foto"], []).append(riga)
    return coperture


def preparaFoto(nome, coperture):
    contenuto = (CARTELLA / "foto" / "scelte" / nome).read_bytes()
    foto = Foto(nome, contenuto)
    if not foto.controllaFoto():
        raise ValueError(foto.messaggioErrore)

    larghezza, altezza = foto.immagine.size
    for riga in coperture.get(nome, []):
        # nel file le misure vanno da 0 a 1000, copriArea vuole i pixel
        x = int(riga["xmin"]) * larghezza // 1000
        y = int(riga["ymin"]) * altezza // 1000
        destra = int(riga["xmax"]) * larghezza // 1000
        basso = int(riga["ymax"]) * altezza // 1000
        foto.copriArea(x, y, destra - x, basso - y)

    foto.copriAree()
    foto.ridimensiona()
    return foto
