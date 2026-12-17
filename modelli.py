"""
modelli.py - IL CONTRATTO COMUNE tra i tre moduli di CarrozzerIA.

Questo file e' condiviso da tutto il gruppo:
- contiene le liste dei valori ammessi (parti, tipi di danno, gravita');
- contiene il formato della risposta di Gemini (DannoGemini, RispostaGemini);
- contiene la classe Danno, usata da tutti i moduli.

Si modifica SOLO dopo averne parlato nel gruppo.
Unica eccezione: i metodi della classe Danno, che implementa Alessandro
(modulo preventivo) nel suo branch.

I nomi seguono il diagramma delle classi consegnato (docs/uml/classi.puml).
"""

from typing import Literal, Optional

from pydantic import BaseModel, Field

# ---------------------------------------------------------------------------
# Valori ammessi (dai requisiti consegnati il 18 novembre 2026)
# Non ricopiare queste liste altrove: importale da qui.
# ---------------------------------------------------------------------------

Parte = Literal[
    "paraurti anteriore", "paraurti posteriore", "cofano",
    "portellone posteriore", "parafango anteriore", "parafango posteriore",
    "portiera anteriore", "portiera posteriore", "specchietto retrovisore",
    "faro anteriore", "fanale posteriore", "parabrezza", "lunotto",
    "finestrino laterale", "tetto", "cerchio", "pneumatico",
]

Tipo = Literal[
    "ammaccatura", "graffio", "crepa", "vetro rotto", "faro rotto",
    "pneumatico a terra",
]

Gravita = Literal["lieve", "moderato", "grave"]

# Criteri di gravita': da usare IDENTICI nel prompt e nelle annotazioni.
CRITERI_GRAVITA = {
    "lieve": "piccoli graffi o ammaccature che non alterano in maniera "
             "significativa la sicurezza o l'estetica dell'auto",
    "moderato": "grandi ammaccature o il danneggiamento di piu' componenti",
    "grave": "danni strutturali o meccanici che compromettono la sicurezza "
             "e il valore dell'auto in maniera significativa",
}

SOGLIA_CONFIDENZA_BASSA = 50  # sotto questo valore: avviso "da controllare"


# ---------------------------------------------------------------------------
# Formato della risposta di Gemini (modulo gemini)
# riquadro = [ymin, xmin, ymax, xmax] in scala 0-1000, come lo restituisce
# Gemini. Si converte in pixel solo quando si disegna sulla foto.
# ---------------------------------------------------------------------------

class DannoGemini(BaseModel):
    parte: Parte
    tipo: Tipo
    gravita: Gravita
    riquadro: list[int] = Field(min_length=4, max_length=4)
    confidenza: int = Field(ge=0, le=100)


class RispostaGemini(BaseModel):
    danni: list[DannoGemini]


# ---------------------------------------------------------------------------
# Classe Danno (diagramma delle classi)
# La crea il modulo gemini a partire da un DannoGemini.
# I metodi li implementa il modulo preventivo.
# ---------------------------------------------------------------------------

class Danno(BaseModel):
    parte: Parte
    tipo: Tipo
    gravita: Gravita
    riquadro: list[int] = Field(min_length=4, max_length=4)
    confidenza: int = Field(ge=0, le=100)
    costoStimato: Optional[float] = None
    costoEffettivo: Optional[float] = None
    numeroCasiSimili: int = 0
    mediaCasiSimili: Optional[float] = None
    # collegamenti 0..1 con listino e tempario (None = non trovato)
    voceListino: Optional[object] = None
    voceTempario: Optional[object] = None

    @classmethod
    def daGemini(cls, d: DannoGemini) -> "Danno":
        """Crea un Danno a partire da un danno restituito da Gemini."""
        return cls(**d.model_dump())

    # --- Metodi da implementare: modulo preventivo (Alessandro) ---

    def calcolaCosto(self, tariffaOraria: float) -> float:
        """C = R + H x T, con R = 0 se la gravita' non e' grave."""
        if not self.isStimabile():
            raise ValueError(
                f"Danno non stimabile ({self.parte}, {self.tipo}, {self.gravita}): "
                "manca una voce nel tempario o nel listino."
            )

        ore = self.voceTempario.ore
        ricambio = self.voceListino.prezzoRicambio if self.gravita == "grave" else 0.0
        costo = ricambio + ore * tariffaOraria
        self.costoStimato = costo
        return costo

    def isStimabile(self) -> bool:
        """Vero se il danno ha le voci necessarie in listino e tempario."""
        if self.voceTempario is None:
            return False
        if self.gravita == "grave" and self.voceListino is None:
            return False
        return True

    def confrontaConCasiSimili(self, casi: list) -> float:
        """Aggiorna numero e media dei casi simili, restituisce la differenza."""
        costi = []
        for caso in casi:
            # RS-29: usa il costo effettivo se presente, altrimenti quello stimato.
            costo = (
                caso.costoEffettivo
                if caso.costoEffettivo is not None
                else caso.costoStimato
            )
            if costo is not None:
                costi.append(costo)

        self.numeroCasiSimili = len(costi)
        if not costi:
            self.mediaCasiSimili = None
            return 0.0

        self.mediaCasiSimili = sum(costi) / len(costi)
        if self.costoStimato is None:
            return 0.0
        return self.costoStimato - self.mediaCasiSimili

    def inserisciCostoEffettivo(self, costo: float) -> bool:
        """Accetta il costo reale solo se maggiore di zero."""
        if costo <= 0:
            return False
        self.costoEffettivo = float(costo)
        return True
