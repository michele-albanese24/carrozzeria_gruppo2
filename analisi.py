"""
Classe Analisi (come nel diagramma delle classi): unisce i tre moduli.
Tiene insieme le foto, i danni trovati in ogni foto e il totale del preventivo.
"""

from datetime import date

from modelli import Danno
from modulo_foto.foto import Foto
from modulo_preventivo.archivio import Archivio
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

        # gli "attrezzi" che servono per i costi e per i casi simili
        self.listinoTempario = listinoTempario
        self.archivio = archivio

    def caricaFoto(self, foto: list[Foto]):
        """Carica le foto da analizzare (da 1 a 5) e cancella i risultati di prima."""
        if len(foto) < 1 or len(foto) > MAX_FOTO:
            raise ValueError(f"Servono da 1 a {MAX_FOTO} foto, ne sono arrivate {len(foto)}.")
        self.foto = foto
        self.danniPerFoto = []
        self.totale = 0.0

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
