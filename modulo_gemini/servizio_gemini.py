from pydantic import ValidationError
from modelli import RispostaGemini


class ServizioGemini:
    def __init__(self):
        # nome fisso del modello; lo verifichiamo nella documentazione al passo 4
        self.modello = "gemini-3.5-flash"

    def controllaFormato(self, risposta):
        # vero se la risposta rispetta le regole di RispostaGemini, falso altrimenti
        try:
            RispostaGemini.model_validate_json(risposta)
            return True
        except ValidationError:
            return False