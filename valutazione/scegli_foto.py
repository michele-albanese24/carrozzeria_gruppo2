# sorteggia le foto di VehiDE da annotare, leggendole direttamente dallo zip
# uso: python valutazione/scegli_foto.py "percorso di archive.zip"

import csv
import random
import sys
import zipfile
from pathlib import Path

SEME = 2026     # con lo stesso seme escono sempre le stesse foto
QUANTE = 400    # 70 da annotare, più le riserve per quelle da scartare

cartella = Path(__file__).parent
cartella_foto = cartella / "foto"          # ignorata da Git
elenco = cartella / "elenco_foto.csv"      # questo invece va su GitHub

with zipfile.ZipFile(sys.argv[1]) as archivio:
    # ordino i nomi, altrimenti il sorteggio non sarebbe ripetibile
    nomi = sorted(n for n in archivio.namelist() if n.lower().endswith(".jpg"))
    scelte = random.Random(SEME).sample(nomi, QUANTE)

    # se l'elenco c'è già (l'ho preso da GitHub), controllo di avere lo stesso zip
    if elenco.exists():
        with open(elenco, encoding="utf-8") as f:
            salvate = [riga["file_originale"] for riga in csv.DictReader(f, delimiter=";")]
        # posso aumentare QUANTE, ma le foto già sorteggiate devono restare uguali
        if salvate != scelte[:len(salvate)]:
            sys.exit("Le foto sorteggiate non coincidono con elenco_foto.csv: controlla lo zip.")

    cartella_foto.mkdir(exist_ok=True)
    with open(elenco, "w", newline="", encoding="utf-8") as f:
        scrittore = csv.writer(f, delimiter=";")
        scrittore.writerow(["foto", "file_originale"])

        for numero, nome in enumerate(scelte, start=1):
            foto = f"{numero:03d}.jpg"
            (cartella_foto / foto).write_bytes(archivio.read(nome))
            scrittore.writerow([foto, nome])

print(f"Foto nel dataset: {len(nomi)} - sorteggiate: {len(scelte)}")
