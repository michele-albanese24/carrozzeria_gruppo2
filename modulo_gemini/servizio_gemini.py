import os

from dotenv import load_dotenv
from google import genai
from pydantic import ValidationError

from modelli import RispostaGemini


class ServizioGemini:
    def __init__(self):
        # nome fisso del modello, da confermare con il gruppo
        self.modello = "gemini-3.8-flash"
        # il collegamento con Gemini si crea solo quando serve (vedi creaClient)
        self.client = None

    def creaClient(self):
        # se il collegamento esiste già non lo rifaccio
        if self.client is not None:
            return self.client

        # legge il file .env e mette la chiave tra le variabili del programma
        load_dotenv()
        chiave = os.getenv("GEMINI_API_KEY")

        if not chiave or chiave == "scrivi-qui-la-chiave":
            raise ValueError(
                "Manca la chiave di Gemini. Scrivila nel file .env "
                "alla riga GEMINI_API_KEY e riavvia il programma."
            )

        self.client = genai.Client(api_key=chiave)
        return self.client

    def controllaFormato(self, risposta):
        # vero se la risposta rispetta le regole di RispostaGemini, falso altrimenti
        try:
            RispostaGemini.model_validate_json(risposta)
            return True
        except ValidationError:
            return False