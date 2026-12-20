import os
import io
from datetime import datetime
from google.genai import types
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
        self.ultimaChiamata = None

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

    def analizza(self, foto, prompt):
        # prima il collegamento: se manca la chiave ci fermiamo subito
        client = self.creaClient()

        # la foto coperta diventa un file JPEG tenuto solo in memoria
        memoria = io.BytesIO()
        foto.immagineCoperta.convert("RGB").save(memoria, format="JPEG", quality=90)
        immagine = types.Part.from_bytes(data=memoria.getvalue(), mime_type="image/jpeg")

        # chiedo una risposta JSON fatta come RispostaGemini
        risposta = client.models.generate_content(
            model=self.modello,
            contents=[prompt, immagine],
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                response_schema=RispostaGemini,
            ),
        )

        # mi segno i dati della chiamata: serviranno per la valutazione
        uso = risposta.usage_metadata
        self.ultimaChiamata = {
            "data": datetime.now().isoformat(),
            "modello": self.modello,
            "prompt": prompt,
            "risposta": risposta.text,
            "token_ingresso": uso.prompt_token_count,
            "token_uscita": uso.candidates_token_count,
            "token_ragionamento": uso.thoughts_token_count,
        }
        return risposta.text

    def controllaFormato(self, risposta):
        # vero se la risposta rispetta le regole di RispostaGemini, falso altrimenti
        try:
            RispostaGemini.model_validate_json(risposta)
            return True
        except ValidationError:
            return False