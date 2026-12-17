"""
foto.py - Modulo Foto e privacy (responsabile: Michele Albanese).

Contiene le classi AreaCoperta e Foto, con i nomi del diagramma delle classi
(docs/uml/classi.puml).

Regola di privacy (RNF-14): le foto restano SOLO in memoria.
In questo file non si salva mai nessun file su disco.
"""

import io

from PIL import Image, ImageOps, UnidentifiedImageError

# Valori presi dai requisiti consegnati
FORMATI_AMMESSI = ("JPEG", "PNG")   # RS-01: solo JPEG e PNG
DIMENSIONE_MAX_MB = 10              # RS-02: file al massimo di 10 MB


class AreaCoperta:
    """Un rettangolo da riempire di nero (per esempio sopra la targa).

    Le misure sono in pixel della foto ORIGINALE:
    x, y = angolo in alto a sinistra; larghezza e altezza = dimensioni.
    """

    def __init__(self, x: int, y: int, larghezza: int, altezza: int):
        self.x = x
        self.y = y
        self.larghezza = larghezza
        self.altezza = altezza


class Foto:
    """Una foto caricata dall'utente, tenuta solo in memoria."""

    def __init__(self, nomeFile: str, contenuto: bytes):
        # Dati ricevuti dal caricamento
        self.nomeFile = nomeFile          # nome del file, solo per i messaggi
        self.contenuto = contenuto        # i byte del file, in memoria

        # Attributi del diagramma delle classi
        self.formato = None               # "JPEG" o "PNG", letto dal contenuto
        self.dimensioneMB = len(contenuto) / (1024 * 1024)

        # Attributi di lavoro
        self.immagine = None              # immagine Pillow, pronta dopo controllaFoto()
        self.aree = []                    # lista di AreaCoperta (rettangoli da annerire)
        self.immagineCoperta = None       # versione da inviare a Gemini (passo successivo)
        self.messaggioErrore = ""         # spiegazione per l'utente se il controllo fallisce

    def controllaFoto(self) -> bool:
        """Controlla dimensione e formato reale del file (RS-01, RS-02).

        Restituisce True se la foto va bene.
        Se non va bene restituisce False e scrive in self.messaggioErrore
        la causa e cosa può fare l'utente (RNF-04).
        """
        # 1. Dimensione: si controlla per prima perché è la più semplice
        if self.dimensioneMB > DIMENSIONE_MAX_MB:
            self.messaggioErrore = (
                f'Il file "{self.nomeFile}" pesa {self.dimensioneMB:.1f} MB: '
                f"la dimensione massima è {DIMENSIONE_MAX_MB} MB. "
                "Scegli una foto più leggera."
            )
            return False

        # 2. Formato reale: Pillow guarda il CONTENUTO del file, non il nome.
        #    Così un file "auto.jpg" che in realtà non è una foto viene rifiutato.
        try:
            img = Image.open(io.BytesIO(self.contenuto))
            img.load()  # legge davvero tutta l'immagine: scopre i file rovinati
        except (UnidentifiedImageError, OSError):
            self.messaggioErrore = (
                f'Il file "{self.nomeFile}" non è un\'immagine leggibile. '
                "Formati accettati: JPEG e PNG."
            )
            return False

        if img.format not in FORMATI_AMMESSI:
            self.messaggioErrore = (
                f'Il file "{self.nomeFile}" è in formato {img.format}. '
                "Formati accettati: JPEG e PNG."
            )
            return False

        self.formato = img.format

        # 3. Le foto del telefono possono essere salvate "girate":
        #    exif_transpose le raddrizza come le vede l'utente.
        img = ImageOps.exif_transpose(img)

        # 4. Convertiamo in RGB (rosso, verde, blu): così JPEG e PNG
        #    (che può avere la trasparenza) diventano tutti dello stesso tipo.
        self.immagine = img.convert("RGB")

        self.messaggioErrore = ""
        return True
