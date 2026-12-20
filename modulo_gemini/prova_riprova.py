from types import SimpleNamespace

from google.genai import errors
from PIL import Image

from modulo_gemini.servizio_gemini import ServizioGemini, ErroreAnalisi, analizzaConRiprova

GIUSTA = '{"danni": [{"parte": "cofano", "tipo": "graffio", "gravita": "lieve", "riquadro": [100, 200, 500, 600], "confidenza": 90}]}'
SBAGLIATA = "Ho trovato un graffio sul cofano"

foto = SimpleNamespace(immagineCoperta=Image.new("RGB", (100, 100)))


class ServizioFinto:
    # al posto di Gemini restituisce, una alla volta, le risposte che gli diamo
    def __init__(self, risposte):
        self.risposte = list(risposte)
        self.chiamate = 0
        self.vero = ServizioGemini()  # per riusare il vero controllaFormato

    def analizza(self, foto, prompt):
        self.chiamate = self.chiamate + 1
        risposta = self.risposte.pop(0)
        if isinstance(risposta, Exception):
            raise risposta
        return risposta

    def controllaFormato(self, risposta):
        return self.vero.controllaFormato(risposta)


def prova(nome, risposte):
    servizio = ServizioFinto(risposte)
    try:
        danni = analizzaConRiprova(servizio, foto, "prompt")
        print(nome, "->", len(danni), "danni,", servizio.chiamate, "chiamate")
    except ErroreAnalisi as e:
        print(nome, "-> ERRORE:", e, "|", servizio.chiamate, "chiamate")


prova("giusta subito", [GIUSTA])
prova("sbagliata e poi giusta", [SBAGLIATA, GIUSTA])
prova("sbagliata due volte", [SBAGLIATA, SBAGLIATA])
prova("errore 429 di Gemini", [errors.ClientError(429, {"error": {"message": "troppe richieste"}})])
prova("chiave non valida", [errors.ClientError(403, {"error": {"message": "chiave"}})])
prova("niente connessione", [ConnectionError("rete assente")])