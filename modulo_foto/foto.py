"""
Modulo foto: qui ci sono le classi AreaCoperta e Foto (come nel diagramma delle classi).
Le foto non vengono mai salvate sul computer, stanno solo in memoria (RNF-14).
"""

import io
import math

from PIL import Image, ImageDraw, ImageOps, UnidentifiedImageError

# limiti presi dai requisiti
FORMATI_AMMESSI = ("JPEG", "PNG")   # RS-01
DIMENSIONE_MAX_MB = 10              # RS-02
LATO_MAX_PIXEL = 1600               # RNF-02
MARGINE_PIXEL = 2                   # nero in più intorno a ogni rettangolo, per sicurezza (RNF-08)


class AreaCoperta:
    """Rettangolo da colorare di nero, ad esempio sopra la targa.
    Le misure sono in pixel della foto originale."""

    def __init__(self, x: int, y: int, larghezza: int, altezza: int):
        # x e y sono l'angolo in alto a sinistra del rettangolo
        self.x = x
        self.y = y
        self.larghezza = larghezza
        self.altezza = altezza


class Foto:
    """Una foto caricata dall'utente."""

    def __init__(self, nomeFile: str, contenuto: bytes):
        self.nomeFile = nomeFile          # serve solo per scriverlo nei messaggi
        self.contenuto = contenuto        # i byte della foto

        self.formato = None               # JPEG o PNG, lo scopriamo in controllaFoto
        self.dimensioneMB = len(contenuto) / (1024 * 1024)   # da byte a MB

        self.immagine = None              # la foto aperta con Pillow
        self.aree = []                    # i rettangoli neri da disegnare
        self.immagineCoperta = None       # la foto con i rettangoli, da mandare a Gemini
        self.messaggioErrore = ""         # cosa è andato storto, da far vedere all'utente

    def controllaFoto(self) -> bool:
        """Controlla che la foto sia JPEG o PNG e non superi 10 MB.
        Ritorna True se va bene, altrimenti False con il motivo in messaggioErrore."""

        # foto troppo pesante
        if self.dimensioneMB > DIMENSIONE_MAX_MB:
            self.messaggioErrore = (
                f'Il file "{self.nomeFile}" pesa {self.dimensioneMB:.1f} MB: '
                f"la dimensione massima è {DIMENSIONE_MAX_MB} MB. Scegli una foto più leggera."
            )
            return False

        # provo ad aprirla: se non è un'immagine, o è rovinata, Pillow dà errore
        try:
            img = Image.open(io.BytesIO(self.contenuto))
            img.load()
        except (UnidentifiedImageError, OSError):
            self.messaggioErrore = (
                f'Il file "{self.nomeFile}" non è un\'immagine leggibile. '
                "Formati accettati: JPEG e PNG."
            )
            return False

        # guardo il formato vero, non l'estensione del nome
        if img.format not in FORMATI_AMMESSI:
            self.messaggioErrore = (
                f'Il file "{self.nomeFile}" è in formato {img.format}. '
                "Formati accettati: JPEG e PNG."
            )
            return False
        self.formato = img.format

        # le foto del telefono a volte sono girate, così le rimetto dritte
        img = ImageOps.exif_transpose(img)

        # porto tutto in RGB così JPEG e PNG sono uguali
        self.immagine = img.convert("RGB")

        self.messaggioErrore = ""
        return True

    def copriArea(self, x: int, y: int, larghezza: int, altezza: int):
        """Aggiunge un rettangolo da coprire (RU-03). Le misure sono in pixel della foto originale."""
        # un rettangolo senza larghezza o senza altezza non copre niente: lo ignoro
        if larghezza <= 0 or altezza <= 0:
            return
        self.aree.append(AreaCoperta(x, y, larghezza, altezza))

    def rimuoviArea(self, posizione: int):
        """Toglie un rettangolo disegnato per sbaglio (RU-04). posizione 0 = il primo."""
        del self.aree[posizione]

    def copriAree(self):
        """Crea immagineCoperta: la foto con tutti i rettangoli neri (RS-04)."""
        # copio solo i pixel in una foto nuova: così i dati nascosti
        # (per esempio la posizione GPS del telefono) non vengono copiati
        self.immagineCoperta = Image.new("RGB", self.immagine.size)
        self.immagineCoperta.paste(self.immagine)
        self.disegnaRettangoliNeri(1)   # scala 1 = misure originali

    def ridimensiona(self, latoMax: int = LATO_MAX_PIXEL):
        """Rimpicciolisce immagineCoperta in modo che il lato più lungo sia al massimo latoMax (RNF-02)."""
        if self.immagineCoperta is None:
            self.copriAree()

        larghezza, altezza = self.immagineCoperta.size
        latoLungo = max(larghezza, altezza)
        if latoLungo <= latoMax:
            return  # è già abbastanza piccola: non la ingrandisco

        scala = latoMax / latoLungo   # es. 1600 / 4000 = 0,4
        nuoveMisure = (round(larghezza * scala), round(altezza * scala))
        self.immagineCoperta = self.immagineCoperta.resize(nuoveMisure)

        # rimpicciolendo, i bordi del nero si mescolano con i colori vicini:
        # ridisegno i rettangoli alla nuova scala così restano neri pieni (RNF-08)
        self.disegnaRettangoliNeri(scala)

    def disegnaRettangoliNeri(self, scala: float):
        """Disegna su immagineCoperta tutti i rettangoli, moltiplicati per scala, con il margine."""
        disegno = ImageDraw.Draw(self.immagineCoperta)
        for area in self.aree:
            # floor arrotonda in giù e ceil in su: così il rettangolo non diventa mai più piccolo
            sinistra = math.floor(area.x * scala) - MARGINE_PIXEL
            alto = math.floor(area.y * scala) - MARGINE_PIXEL
            destra = math.ceil((area.x + area.larghezza) * scala) + MARGINE_PIXEL
            basso = math.ceil((area.y + area.altezza) * scala) + MARGINE_PIXEL
            # Pillow taglia da solo le parti che escono dalla foto
            disegno.rectangle([sinistra, alto, destra, basso], fill="black")
