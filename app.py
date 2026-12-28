# interfaccia finale di CarrozzerIA
# avvio, dalla cartella principale: streamlit run app.py

import streamlit as st

from analisi import Analisi
from modulo_foto.interfaccia_foto import mostraAvvisoPrivacy, mostraCaricamentoFoto
from modulo_gemini.interfaccia_risultati import mostraAvvisi, mostraDanni
from modulo_preventivo.archivio import Archivio
from modulo_preventivo.listino_tempario import ListinoTempario


def improntaFoto(foto):
    # cambia se cambiano le foto o i rettangoli neri
    return [hash(f.immagineCoperta.tobytes()) for f in foto]


def mostraRisultati(analisi):
    numero = 1   # i numeri continuano da una foto all'altra, come sui riquadri
    for posizione, (immagine, danni) in enumerate(zip(analisi.fotoConRiquadri, analisi.danniPerFoto), start=1):
        st.subheader(f"Risultati della foto {posizione}")
        st.image(immagine, alt=f"Foto {posizione} con i danni numerati")
        mostraDanni(danni, numero)
        numero += len(danni)

    # gli avvisi una volta sola, contando i danni di tutte le foto
    tuttiIDanni = [danno for danni in analisi.danniPerFoto for danno in danni]
    mostraAvvisi(tuttiIDanni)


st.set_page_config(page_title="CarrozzerIA")
st.title("CarrozzerIA")

# l'analisi si crea una volta sola e resta in memoria tra un clic e l'altro
if "analisi" not in st.session_state:
    st.session_state.analisi = Analisi(ListinoTempario(), Archivio())
analisi = st.session_state.analisi

sezioneAnalisi, sezioneArchivio = st.tabs(["Nuova analisi", "Archivio"])

with sezioneAnalisi:
    fotoPronte = mostraCaricamentoFoto()

    # il pulsante compare solo dopo l'ok all'avviso privacy (RS-07)
    if fotoPronte and mostraAvvisoPrivacy():
        impronta = improntaFoto(fotoPronte)

        if st.button("Analizza", type="primary"):
            analisi.caricaFoto(fotoPronte)
            with st.spinner("Analisi in corso..."):
                riuscita = analisi.avviaAnalisi()
            if riuscita:
                st.session_state.improntaAnalizzata = impronta
            else:
                st.session_state.improntaAnalizzata = None
                st.error(analisi.messaggioErrore)

        # i risultati si vedono solo se sono proprio di queste foto
        if st.session_state.get("improntaAnalizzata") == impronta:
            mostraRisultati(analisi)

with sezioneArchivio:
    st.info("Qui comparirà l'archivio dei casi confermati.")
