"""
Pagina di prova del modulo foto. Non chiama Gemini.
Si avvia dalla cartella principale del progetto con:
    streamlit run prova_foto.py
"""

import streamlit as st

from modulo_foto.interfaccia_foto import mostraAvvisoPrivacy, mostraCaricamentoFoto

st.title("Prova del modulo foto")

fotoPronte = mostraCaricamentoFoto()

st.divider()
st.write(f"Foto pronte da inviare: {len(fotoPronte)}")

# Come farà app.py: prima l'avviso privacy, solo dopo l'ok si può avviare l'analisi
if fotoPronte and mostraAvvisoPrivacy():
    st.success("Avviso confermato. Nell'app vera qui comparirà il pulsante per avviare l'analisi.")
