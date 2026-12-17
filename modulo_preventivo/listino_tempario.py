"""
listino_tempario.py - Lettura di tariffa oraria, listino ricambi e tempario dai file CSV.
"""

import csv
from dataclasses import dataclass
from typing import Optional


@dataclass
class VoceListino:
    """Rappresenta una riga del listino ricambi (parte, prezzo e fonte)."""

    parte: str
    prezzoRicambio: float
    fonte: str


@dataclass
class VoceTempario:
    """Rappresenta una riga del tempario (parte, tipo, gravita', ore e fonte)."""

    parte: str
    tipo: str
    gravita: str
    ore: float
    fonte: str


def _converti_numero(testo: str) -> float:
    """Converte un testo con punto o virgola decimale in un numero decimale (float)."""
    testo_pulito = testo.strip().replace(",", ".")
    return float(testo_pulito)


def _leggi_righe_csv(percorso: str) -> list[dict[str, str]]:
    """Apre un file CSV separato da ';' e restituisce tutte le righe."""
    with open(percorso, mode="r", encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file, delimiter=";"))


def leggi_tariffa(percorso: str = "dati/tariffa.csv") -> tuple[float, str]:
    """Legge tariffa oraria (euro/ora) e fonte dal file CSV della tariffa."""
    for riga in _leggi_righe_csv(percorso):
        tariffa = _converti_numero(riga["tariffaOraria"])
        fonte = riga["fonte"].strip()
        return tariffa, fonte

    raise ValueError(
        f"Il file '{percorso}' non contiene nessuna tariffa oraria."
    )


def leggi_listino(percorso: str = "dati/listino.csv") -> list[VoceListino]:
    """Legge tutte le voci dei ricambi dal file CSV del listino."""
    voci = []
    for riga in _leggi_righe_csv(percorso):
        voce = VoceListino(
            parte=riga["parte"].strip(),
            prezzoRicambio=_converti_numero(riga["prezzoRicambio"]),
            fonte=riga["fonte"].strip(),
        )
        voci.append(voce)
    return voci


def leggi_tempario(percorso: str = "dati/tempario.csv") -> list[VoceTempario]:
    """Legge tutte le voci delle ore di lavoro dal file CSV del tempario."""
    voci = []
    for riga in _leggi_righe_csv(percorso):
        voce = VoceTempario(
            parte=riga["parte"].strip(),
            tipo=riga["tipo"].strip(),
            gravita=riga["gravita"].strip(),
            ore=_converti_numero(riga["ore"]),
            fonte=riga["fonte"].strip(),
        )
        voci.append(voce)
    return voci


class ListinoTempario:
    """Raccoglie tariffa, listino e tempario e verifica se un danno e' stimabile."""

    def __init__(
        self,
        percorso_tariffa: str = "dati/tariffa.csv",
        percorso_listino: str = "dati/listino.csv",
        percorso_tempario: str = "dati/tempario.csv",
    ) -> None:
        self.tariffaOraria, self.fonteTariffa = leggi_tariffa(percorso_tariffa)
        self.vociListino: list[VoceListino] = leggi_listino(percorso_listino)
        self.vociTempario: list[VoceTempario] = leggi_tempario(percorso_tempario)

    def trova_voce_listino(self, parte: str) -> Optional[VoceListino]:
        """Cerca la voce del listino per la parte indicata; None se manca."""
        for voce in self.vociListino:
            if voce.parte == parte:
                return voce
        return None

    def trova_voce_tempario(
        self, parte: str, tipo: str, gravita: str
    ) -> Optional[VoceTempario]:
        """Cerca la voce del tempario per parte, tipo e gravita'; None se manca."""
        for voce in self.vociTempario:
            if (
                voce.parte == parte
                and voce.tipo == tipo
                and voce.gravita == gravita
            ):
                return voce
        return None

    def leggi(self, parte: str, tipo: str, gravita: str) -> bool:
        """Restituisce True se il danno e' stimabile con i dati disponibili."""
        if self.trova_voce_tempario(parte, tipo, gravita) is None:
            return False

        # Il ricambio serve solo se il danno e' grave; per lieve e moderato vale 0.
        if gravita == "grave" and self.trova_voce_listino(parte) is None:
            return False

        return True
