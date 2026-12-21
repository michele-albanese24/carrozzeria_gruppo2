import streamlit as st

from modelli import SOGLIA_CONFIDENZA_BASSA
from modulo_gemini.riquadri import disegnaRiquadri


def mostraFotoConRiquadri(immagine, danni, primoNumero=1):
    # la foto con i riquadri numerati disegnati sopra (se ci sono danni)
    if len(danni) > 0:
        immagine = disegnaRiquadri(immagine, danni, primoNumero)
    st.image(immagine)


def mostraDanni(danni, primoNumero=1):
    # elenco dei danni: i numeri sono gli stessi dei riquadri sulla foto
    numero = primoNumero
    for danno in danni:
        st.markdown(f"**{numero}. {danno.parte} - {danno.tipo}**")
        st.write(f"Gravità: {danno.gravita} | Confidenza: {danno.confidenza}%")

        # RS-18: avviso se Gemini non è molto sicuro
        if danno.confidenza < SOGLIA_CONFIDENZA_BASSA:
            st.warning("Confidenza bassa: controlla questo danno con attenzione.")

        numero = numero + 1


def mostraAvvisi(danni):
    # RS-19: nessun danno trovato
    if len(danni) == 0:
        st.success("Nessun danno rilevato.")

    # RS-21: se c'è almeno un danno grave, consiglio l'officina
    ci_sono_gravi = False
    for danno in danni:
        if danno.gravita == "grave":
            ci_sono_gravi = True
    if ci_sono_gravi:
        st.error("C'è almeno un danno grave: ti consigliamo di rivolgerti a un'officina.")

    # RS-20: dico sempre che il risultato viene da un modello di IA
    st.info("Questi risultati sono prodotti da un modello di intelligenza artificiale e sono indicativi.")