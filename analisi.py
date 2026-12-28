"""
Classe Analisi (come nel diagramma delle classi): unisce i tre moduli.
Tiene insieme le foto, i danni trovati in ogni foto e il totale del preventivo.
"""

from datetime import date, datetime

from modelli import Danno
from modulo_foto.foto import Foto
from modulo_gemini import riquadri
from modulo_gemini.prompt import costruisciPrompt
from modulo_gemini.servizio_gemini import ServizioGemini, ErroreAnalisi, analizzaConRiprova
from modulo_preventivo.archivio import Archivio, CasoConfermato
from modulo_preventivo.listino_tempario import ListinoTempario

MAX_FOTO = 5   # RU-01: da 1 a 5 foto per analisi


class Analisi:
    """Un'analisi completa: da 1 a 5 foto della stessa auto."""

    def __init__(self, listinoTempario: ListinoTempario, archivio: Archivio):
        self.data = date.today()
        self.totale = 0.0
        self.foto = []
        # una lista di danni per ogni foto: danniPerFoto[0] sono i danni della prima foto
        self.danniPerFoto = []
        # le foto con i riquadri disegnati, nello stesso ordine
        self.fotoConRiquadri = []
        self.messaggioErrore = ""

        # gli "attrezzi" che servono per l'analisi, i costi e i casi simili
        self.servizioGemini = ServizioGemini()
        self.listinoTempario = listinoTempario
        self.archivio = archivio

    def caricaFoto(self, foto: list[Foto]):
        """Carica le foto da analizzare (da 1 a 5) e cancella i risultati di prima."""
        if len(foto) < 1 or len(foto) > MAX_FOTO:
            raise ValueError(f"Servono da 1 a {MAX_FOTO} foto, ne sono arrivate {len(foto)}.")
        self.foto = foto
        self.danniPerFoto = []
        self.fotoConRiquadri = []
        self.totale = 0.0

    def avviaAnalisi(self) -> bool:
        """Manda le foto a Gemini una alla volta, poi calcola costi, riquadri e totale.
        Ritorna False se qualcosa va storto, con il motivo in messaggioErrore."""
        # cancello i risultati di prima
        self.danniPerFoto = []
        self.fotoConRiquadri = []
        self.totale = 0.0
        self.messaggioErrore = ""

        if not self.foto:
            self.messaggioErrore = "Non c'è nessuna foto: caricane almeno una e riprova."
            return False

        prompt = costruisciPrompt()
        risultati = []
        try:
            for foto in self.foto:
                foto.ridimensiona()   # se è già abbastanza piccola non cambia niente
                risultati.append(analizzaConRiprova(self.servizioGemini, foto, prompt))
        except ErroreAnalisi as errore:
            # se una foto fallisce non tengo niente: meglio nessun preventivo che uno a metà
            self.messaggioErrore = str(errore)
            return False

        self.danniPerFoto = risultati
        for danni in self.danniPerFoto:
            for danno in danni:
                self.stimaDanno(danno)
        self.disegnaRiquadri()
        self.calcolaTotale()
        return True

    def disegnaRiquadri(self):
        """Prepara per ogni foto una copia con i riquadri numerati (RS-17).
        I numeri continuano da una foto all'altra."""
        self.fotoConRiquadri = []
        numero = 1
        for foto, danni in zip(self.foto, self.danniPerFoto):
            immagine = riquadri.disegnaRiquadri(foto.immagineCoperta, danni, numero)
            self.fotoConRiquadri.append(immagine)
            numero += len(danni)

    def stimaDanno(self, danno: Danno):
        """Calcola il costo di un danno e lo confronta con i casi simili dell'archivio."""
        # cerco le ore di lavoro; il prezzo del ricambio serve solo se il danno è grave (RS-22)
        danno.voceTempario = self.listinoTempario.trova_voce_tempario(danno.parte, danno.tipo, danno.gravita)
        if danno.gravita == "grave":
            danno.voceListino = self.listinoTempario.trova_voce_listino(danno.parte)

        # se manca una voce il danno resta "non stimabile" e non ha un costo (RS-25)
        if danno.isStimabile():
            danno.calcolaCosto(self.listinoTempario.tariffaOraria)

        # casi simili: stessa parte, stesso tipo e stessa gravità (RS-27)
        casi = self.archivio.cercaCasiSimili(danno.parte, danno.tipo, danno.gravita)
        danno.confrontaConCasiSimili(casi)

    def calcolaTotale(self) -> float:
        """Somma i costi dei danni di tutte le foto, senza quelli non stimabili (RS-24, RS-25)."""
        self.totale = 0.0   # riparto da zero, così non sommo due volte
        for danni in self.danniPerFoto:
            for danno in danni:
                if danno.isStimabile():
                    self.totale += danno.costoStimato
        return self.totale

    def conferma(self):
        """Salva nell'archivio un caso per ogni danno, senza foto (RS-32, RS-34)."""
        momento = datetime.now().strftime("%Y-%m-%d %H:%M")
        for danni in self.danniPerFoto:
            for danno in danni:
                caso = CasoConfermato(
                    data=momento,
                    parte=danno.parte,
                    tipo=danno.tipo,
                    gravita=danno.gravita,
                    confidenza=danno.confidenza,
                    costoStimato=danno.costoStimato,       # None se non stimabile
                    costoEffettivo=danno.costoEffettivo,   # None se l'utente non lo scrive
                )
                self.archivio.salvaCaso(caso)
        # svuoto l'analisi: se si preme due volte Conferma non salvo due volte
        self.svuota()

    def scarta(self):
        """Butta via l'analisi senza salvare niente (RS-35)."""
        self.svuota()

    def svuota(self):
        """Toglie foto, danni e totale: l'analisi torna come appena creata."""
        self.foto = []
        self.danniPerFoto = []
        self.fotoConRiquadri = []
        self.totale = 0.0
        self.messaggioErrore = ""
