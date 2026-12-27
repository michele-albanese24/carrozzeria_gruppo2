"""
archivio.py - Gestione dell'archivio locale dei casi confermati con SQLite.
Salva solo i dati dei danni (mai foto ne' riquadri).
"""

from dataclasses import dataclass
import sqlite3
from typing import Optional


@dataclass
class CasoConfermato:
    """Rappresenta un singolo danno confermato e salvato in archivio."""

    data: str
    parte: str
    tipo: str
    gravita: str
    confidenza: int
    costoStimato: Optional[float] = None
    costoEffettivo: Optional[float] = None
    id: Optional[int] = None


class Archivio:
    """Gestisce lettura, salvataggio ed eliminazione dei casi in SQLite."""

    def __init__(self, percorso_db: str = "archivio.db") -> None:
        self.percorso_db = percorso_db
        self._crea_tabella()

    def _connetti(self) -> sqlite3.Connection:
        """Apre una connessione al database SQLite."""
        connessione = sqlite3.connect(self.percorso_db)
        connessione.row_factory = sqlite3.Row
        return connessione

    @staticmethod
    def _riga_a_caso(riga: sqlite3.Row) -> CasoConfermato:
        """Trasforma una riga di SQLite in un oggetto CasoConfermato."""
        return CasoConfermato(
            id=riga["id"],
            data=riga["data"],
            parte=riga["parte"],
            tipo=riga["tipo"],
            gravita=riga["gravita"],
            confidenza=riga["confidenza"],
            costoStimato=riga["costoStimato"],
            costoEffettivo=riga["costoEffettivo"],
        )

    def _crea_tabella(self) -> None:
        """Crea la tabella casi_confermati se non esiste ancora."""
        connessione = self._connetti()
        try:
            connessione.execute(
                """
                CREATE TABLE IF NOT EXISTS casi_confermati (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    data TEXT NOT NULL,
                    parte TEXT NOT NULL,
                    tipo TEXT NOT NULL,
                    gravita TEXT NOT NULL,
                    confidenza INTEGER NOT NULL,
                    costoStimato REAL,
                    costoEffettivo REAL
                )
                """
            )
            connessione.commit()
        finally:
            connessione.close()

    def salvaCaso(self, c: CasoConfermato) -> bool:
        """Salva un CasoConfermato nel database e aggiorna il suo id."""
        connessione = self._connetti()
        try:
            cursore = connessione.execute(
                """
                INSERT INTO casi_confermati (
                    data, parte, tipo, gravita, confidenza,
                    costoStimato, costoEffettivo
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    c.data,
                    c.parte,
                    c.tipo,
                    c.gravita,
                    c.confidenza,
                    c.costoStimato,
                    c.costoEffettivo,
                ),
            )
            connessione.commit()
            c.id = cursore.lastrowid
            return True
        finally:
            connessione.close()

    def _leggi_casi(
        self, clausola_where: str = "", parametri: tuple = ()
    ) -> list[CasoConfermato]:
        """Esegue una SELECT ordinata dal piu' recente, con filtro opzionale."""
        query = """
            SELECT id, data, parte, tipo, gravita, confidenza,
                   costoStimato, costoEffettivo
            FROM casi_confermati
        """
        if clausola_where:
            query += f" WHERE {clausola_where}"
        query += " ORDER BY data DESC, id DESC"

        connessione = self._connetti()
        try:
            righe = connessione.execute(query, parametri).fetchall()
            return [self._riga_a_caso(riga) for riga in righe]
        finally:
            connessione.close()

    def elencaCasi(self) -> list[CasoConfermato]:
        """Restituisce tutti i casi salvati, ordinati dal piu' recente."""
        return self._leggi_casi()

    def cercaCasiSimili(
        self, parte: str, tipo: str, gravita: str
    ) -> list[CasoConfermato]:
        """Cerca i casi in archivio con stessa parte, stesso tipo e stessa gravita'."""
        return self._leggi_casi(
            "parte = ? AND tipo = ? AND gravita = ?",
            (parte, tipo, gravita),
        )

    def eliminaCaso(self, c: CasoConfermato) -> bool:
        """Elimina il caso indicato dal database usando il suo id."""
        if c.id is None:
            return False

        connessione = self._connetti()
        try:
            cursore = connessione.execute(
                "DELETE FROM casi_confermati WHERE id = ?",
                (c.id,),
            )
            connessione.commit()
            return cursore.rowcount > 0
        finally:
            connessione.close()
