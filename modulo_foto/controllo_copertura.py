"""
Script di controllo del requisito RNF-08: nella foto che va a Gemini nessun punto
dell'area coperta deve avere ancora il colore originale. Il controllo si fa su 20 foto.

Si lancia dalla cartella principale del progetto con:
    .venv\\Scripts\\python.exe -m modulo_foto.controllo_copertura
così usa 20 foto di prova create in memoria. Per usare invece delle foto vere:
    .venv\\Scripts\\python.exe -m modulo_foto.controllo_copertura valutazione\\foto

Le foto vengono solo lette, mai salvate (RNF-14).
"""

import io
import math
import random
import sys
from pathlib import Path

from PIL import Image

from modulo_foto.foto import Foto

NERO = (0, 0, 0)
NUMERO_FOTO = 20          # RNF-08: verifica su 20 foto
QUALITA_JPEG = 90         # la stessa che usa il modulo Gemini quando invia la foto
SOGLIA_QUASI_NERO = 32    # da 0 (nero) a 255: fino a qui a occhio è ancora nero
ESTENSIONI_FOTO = (".jpg", ".jpeg", ".png")

# 20 misure diverse: orizzontali, verticali, piccole, grandi e con numeri "storti"
MISURE_DI_PROVA = [
    (4000, 3000), (3000, 4000), (4032, 3024), (3024, 4032), (1920, 1080),
    (1080, 1920), (1600, 1200), (1200, 1600), (800, 600), (640, 480),
    (3999, 2999), (1601, 901), (5000, 1000), (1000, 5000), (2048, 1536),
    (1280, 720), (2500, 2500), (1601, 1600), (3264, 2448), (500, 375),
]


def ritagliaAree(foto: Foto, immagine: Image.Image) -> list[Image.Image]:
    """Ritaglia da immagine (la foto finale) i pezzi che dovevano essere coperti di nero."""
    larghezzaOriginale, altezzaOriginale = foto.immagine.size
    larghezzaFinale, altezzaFinale = immagine.size

    # la foto finale può essere rimpicciolita: calcolo la scala dalle misure vere,
    # senza fidarmi dei conti fatti dentro ridimensiona
    scalaX = larghezzaFinale / larghezzaOriginale
    scalaY = altezzaFinale / altezzaOriginale

    ritagli = []
    for area in foto.aree:
        # i bordi dell'area nella foto finale, arrotondati verso fuori;
        # max e min tagliano le parti che escono dalla foto
        sinistra = max(0, math.floor(area.x * scalaX))
        alto = max(0, math.floor(area.y * scalaY))
        destra = min(larghezzaFinale, math.ceil((area.x + area.larghezza) * scalaX))
        basso = min(altezzaFinale, math.ceil((area.y + area.altezza) * scalaY))
        if destra <= sinistra or basso <= alto:
            continue   # l'area è tutta fuori dalla foto: non c'è niente da controllare
        ritagli.append(immagine.crop((sinistra, alto, destra, basso)))
    return ritagli


def contaPixelScoperti(foto: Foto) -> int:
    """Conta i pixel dentro le aree coperte che NON sono neri nella foto finale.
    0 vuol dire che la foto rispetta RNF-08."""
    scoperti = 0
    for ritaglio in ritagliaAree(foto, foto.immagineCoperta):
        for pixel in ritaglio.get_flattened_data():
            if pixel != NERO:
                scoperti += 1
    return scoperti


def chiaroreDopoJpeg(foto: Foto) -> int:
    """Trasforma la foto finale in JPEG, come fa il modulo Gemini prima di inviarla, e
    restituisce il valore più chiaro (0-255) trovato dentro le aree coperte.
    Il JPEG comprime e sporca un po' i bordi: il nero diventa quasi nero, ma sotto
    non torna niente, perché i pixel originali sono già stati cancellati prima."""
    memoria = io.BytesIO()   # sempre in memoria, niente file su disco
    foto.immagineCoperta.save(memoria, format="JPEG", quality=QUALITA_JPEG)
    inviata = Image.open(memoria).convert("RGB")

    massimo = 0
    for ritaglio in ritagliaAree(foto, inviata):
        # getextrema dà (minimo, massimo) per rosso, verde e blu
        for minimoColore, massimoColore in ritaglio.getextrema():
            massimo = max(massimo, massimoColore)
    return massimo


def aggiungiRettangoliCasuali(foto: Foto, casuale: random.Random):
    """Aggiunge da 1 a 3 rettangoli in posizioni a caso, come farebbe un utente."""
    larghezza, altezza = foto.immagine.size

    # il primo è come una targa: sempre tutto dentro la foto
    larghezzaArea = casuale.randint(larghezza // 10, larghezza // 4)
    altezzaArea = casuale.randint(altezza // 20, altezza // 8)
    foto.copriArea(casuale.randint(0, larghezza - larghezzaArea),
                   casuale.randint(0, altezza - altezzaArea),
                   larghezzaArea, altezzaArea)

    # gli altri (da 0 a 2) possono anche uscire dal bordo della foto
    for _ in range(casuale.randint(0, 2)):
        foto.copriArea(casuale.randint(0, larghezza - 1),
                       casuale.randint(0, altezza - 1),
                       casuale.randint(10, larghezza // 3),
                       casuale.randint(10, altezza // 3))


def creaFotoDiProva(numero: int) -> Foto:
    """Crea in memoria la foto di prova numero 0..19, piena di colori ma senza nero,
    così un pixel rimasto scoperto si nota. Stesso numero = stessa foto."""
    casuale = random.Random(numero)
    larghezza, altezza = MISURE_DI_PROVA[numero % len(MISURE_DI_PROVA)]

    # una griglia di quadrati colorati (valori da 30 in su, quindi mai neri), ingrandita
    griglia = Image.new("RGB", (40, 30))
    griglia.putdata([(casuale.randint(30, 255), casuale.randint(30, 255), casuale.randint(30, 255))
                     for _ in range(40 * 30)])
    immagine = griglia.resize((larghezza, altezza), Image.Resampling.NEAREST)

    # la trasformo in byte come se fosse un file caricato: metà JPEG e metà PNG
    formato = "JPEG" if numero % 2 == 0 else "PNG"
    buffer = io.BytesIO()   # un "file" che sta solo in memoria
    immagine.save(buffer, format=formato)

    foto = Foto(f"prova_{numero + 1:02d}.{formato.lower()}", buffer.getvalue())
    foto.controllaFoto()
    aggiungiRettangoliCasuali(foto, casuale)
    return foto


def fotoDaCartella(cartella: str) -> list[Foto]:
    """Legge le foto JPEG e PNG di una cartella e aggiunge a ognuna dei rettangoli a caso.
    Le foto non valide vengono saltate con un messaggio."""
    tutte = []
    file = sorted(f for f in Path(cartella).iterdir() if f.suffix.lower() in ESTENSIONI_FOTO)
    for posizione, percorso in enumerate(file):
        foto = Foto(percorso.name, percorso.read_bytes())
        if not foto.controllaFoto():
            print(f"Salto {percorso.name}: {foto.messaggioErrore}")
            continue
        aggiungiRettangoliCasuali(foto, random.Random(posizione))
        tutte.append(foto)
    return tutte


def controllaTutte(tutte: list[Foto]) -> list[tuple[str, int]]:
    """Passa ogni foto per copriAree e ridimensiona, come nell'app,
    e per ognuna restituisce (nome del file, pixel scoperti)."""
    risultati = []
    for foto in tutte:
        foto.copriAree()
        foto.ridimensiona()
        risultati.append((foto.nomeFile, contaPixelScoperti(foto)))
    return risultati


def main():
    if len(sys.argv) > 1:
        tutte = fotoDaCartella(sys.argv[1])
        print(f"Controllo RNF-08 su {len(tutte)} foto della cartella {sys.argv[1]}")
        if len(tutte) < NUMERO_FOTO:
            print(f"Attenzione: il requisito chiede {NUMERO_FOTO} foto.")
    else:
        tutte = [creaFotoDiProva(numero) for numero in range(NUMERO_FOTO)]
        print(f"Controllo RNF-08 su {NUMERO_FOTO} foto di prova create in memoria")
    print()

    superate = 0
    for foto, (nome, scoperti) in zip(tutte, controllaTutte(tutte)):
        larghezza, altezza = foto.immagine.size
        descrizione = f"{nome} ({larghezza}x{altezza}, {len(foto.aree)} rettangol{'o' if len(foto.aree) == 1 else 'i'})"
        chiarore = chiaroreDopoJpeg(foto)
        if scoperti == 0 and chiarore <= SOGLIA_QUASI_NERO:
            superate += 1
            esito = "OK"
        else:
            esito = "NO"
        print(f"[{esito}] {descrizione}: {scoperti} pixel non neri, dopo il JPEG al massimo {chiarore} su 255")

    print(f"\nRisultato: {superate} foto su {len(tutte)} superano il controllo RNF-08")
    # codice di uscita 1 se qualcosa non va, così si vede anche da un altro programma
    sys.exit(0 if tutte and superate == len(tutte) else 1)


if __name__ == "__main__":
    main()
