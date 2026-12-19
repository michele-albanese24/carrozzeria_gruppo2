"""
Modulo foto: qui ci sono le classi AreaCoperta e Foto (come nel diagramma delle classi).
Le foto non vengono mai salvate sul computer, stanno solo in memoria (RNF-14).
"""

import io

from PIL import Image, ImageDraw, ImageOps, UnidentifiedImageError

# limiti presi dai requisiti
FORMATI_AMMESSI = ("JPEG", "PNG")   # RS-01
DIMENSIONE_MAX_MB = 10              # RS-02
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

        disegno = ImageDraw.Draw(self.immagineCoperta)
        for area in self.aree:
            # allargo ogni rettangolo di MARGINE_PIXEL per lato
            sinistra = area.x - MARGINE_PIXEL
            alto = area.y - MARGINE_PIXEL
            destra = area.x + area.larghezza + MARGINE_PIXEL
            basso = area.y + area.altezza + MARGINE_PIXEL
            # Pillow taglia da solo le parti che escono dalla foto
            disegno.rectangle([sinistra, alto, destra, basso], fill="black")
