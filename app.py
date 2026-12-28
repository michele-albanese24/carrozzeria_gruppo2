# interfaccia finale di CarrozzerIA
# avvio, dalla cartella principale: streamlit run app.py

import streamlit as st

from modulo_foto.interfaccia_foto import mostraCaricamentoFoto

st.set_page_config(page_title="CarrozzerIA")
st.title("CarrozzerIA")

sezioneAnalisi, sezioneArchivio = st.tabs(["Nuova analisi", "Archivio"])

with sezioneAnalisi:
    fotoPronte = mostraCaricamentoFoto()

with sezioneArchivio:
    st.info("Qui comparirà l'archivio dei casi confermati.")
