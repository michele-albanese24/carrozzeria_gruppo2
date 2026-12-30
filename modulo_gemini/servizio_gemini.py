import os
import io
from datetime import datetime
from google.genai import types
from google.genai import errors
from dotenv import load_dotenv
from google import genai
from pydantic import ValidationError

from modelli import Danno, RispostaGemini


class ErroreAnalisi(Exception):
    # errore con un messaggio in italiano, pronto da mostrare all'utente
    pass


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
            raise ErroreAnalisi(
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


def analizzaConRiprova(servizio, foto, prompt):
    # prova al massimo 2 volte: la seconda solo se il formato della risposta è sbagliato
    for tentativo in range(2):
        try:
            risposta = servizio.analizza(foto, prompt)
        except ErroreAnalisi:
            # ha già un messaggio in italiano (per esempio la chiave mancante)
            raise
        except errors.APIError as e:
            # Gemini ha risposto con un errore: il codice dice qual è la causa
            # per una chiave sbagliata o scaduta Gemini risponde 400, con scritto "API key"
            if e.code in (401, 403) or (e.code == 400 and "API key" in str(e.message)):
                causa = "La chiave di Gemini non è valida o non ha i permessi. Controlla il file .env."
            elif e.code == 429:
                causa = "Troppe richieste a Gemini in poco tempo. Aspetta un minuto e riprova."
            else:
                causa = f"Gemini ha restituito un errore (codice {e.code}). Riprova tra qualche minuto."
            raise ErroreAnalisi(causa + " Le foto sono state mantenute.") from e
        except Exception as e:
            # qualunque altro errore durante l'invio: di solito è la connessione
            raise ErroreAnalisi(
                "Non riesco a collegarmi a Gemini. Controlla la connessione a internet "
                "e riprova. Le foto sono state mantenute."
            ) from e

        if servizio.controllaFormato(risposta):
            dati = RispostaGemini.model_validate_json(risposta)
            return [Danno.daGemini(d) for d in dati.danni]

    raise ErroreAnalisi(
        "Gemini ha risposto in un formato non valido anche al secondo tentativo. "
        "Le foto sono state mantenute: premi di nuovo Analizza."
    )