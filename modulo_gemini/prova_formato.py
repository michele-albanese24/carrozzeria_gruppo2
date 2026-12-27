from modulo_gemini.servizio_gemini import ServizioGemini

servizio = ServizioGemini()

# risposte inventate: alcune giuste, altre sbagliate
casi = {
    "giusta": '{"danni": [{"parte": "cofano", "tipo": "graffio", "gravita": "lieve", "riquadro": [100, 200, 500, 600], "confidenza": 90}]}',
    "nessun danno": '{"danni": []}',
    "parte inventata": '{"danni": [{"parte": "ruota", "tipo": "graffio", "gravita": "lieve", "riquadro": [1, 2, 3, 4], "confidenza": 90}]}',
    "confidenza 150": '{"danni": [{"parte": "cofano", "tipo": "graffio", "gravita": "lieve", "riquadro": [1, 2, 3, 4], "confidenza": 150}]}',
    "riquadro con 3 numeri": '{"danni": [{"parte": "cofano", "tipo": "graffio", "gravita": "lieve", "riquadro": [1, 2, 3], "confidenza": 90}]}',
    "testo non JSON": "Ho trovato un graffio sul cofano",
}

for nome, risposta in casi.items():
    print(nome, "->", servizio.controllaFormato(risposta))