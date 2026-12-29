# prende le prime 70 foto sorteggiate che non sono in scarti.csv
# uso (dopo scegli_foto.py): python valutazione/seleziona_foto.py

import csv
import shutil
from pathlib import Path

DA_TENERE = 70

cartella = Path(__file__).parent


def leggi(nome):
    with open(cartella / nome, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


scartate = {riga["foto"] for riga in leggi("scarti.csv")}
scelte = [r["foto"] for r in leggi("elenco_foto.csv") if r["foto"] not in scartate][:DA_TENERE]

with open(cartella / "foto_scelte.csv", "w", newline="", encoding="utf-8") as f:
    scrittore = csv.writer(f, delimiter=";")
    scrittore.writerow(["foto"])
    for foto in scelte:
        scrittore.writerow([foto])

# copio le foto scelte in una cartella a parte, comoda per chi annota
destinazione = cartella / "foto" / "scelte"
destinazione.mkdir(exist_ok=True)
for vecchia in destinazione.glob("*.jpg"):   # tolgo le copie di prima
    vecchia.unlink()
for foto in scelte:
    shutil.copy(cartella / "foto" / foto, destinazione / foto)

print(f"Scartate: {len(scartate)} - scelte: {len(scelte)}")
