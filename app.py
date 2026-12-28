# interfaccia finale di CarrozzerIA
# avvio, dalla cartella principale: streamlit run app.py

import streamlit as st

from analisi import Analisi
from modulo_foto.interfaccia_foto import mostraAvvisoPrivacy, mostraCaricamentoFoto
from modulo_gemini.interfaccia_risultati import mostraAvvisi, mostraDanni
from modulo_preventivo.archivio import Archivio
from modulo_preventivo.interfaccia_preventivo import (
    mostra_archivio,
    mostra_casi_simili,
    mostra_conferma_e_scarta,
    mostra_preventivo,
)
from modulo_preventivo.listino_tempario import ListinoTempario

# il titolo: una fascia verde con il nome dell'app
TITOLO = """
<div style="background: #1E4D3B; color: white; border-radius: 8px; padding: 20px 26px;">
  <h1 style="color: white; margin: 0; padding: 0; font-family: 'Palatino Linotype', Palatino, serif;">CarrozzerIA</h1>
  <p style="margin: 4px 0 0 0;">Dalle foto del danno al preventivo indicativo</p>
</div>
"""

# Streamlit scrive il riquadro di caricamento in inglese e con il suo limite di 200 MB:
# metto la scritta in italiano e nascondo il limite, il nostro (10 MB) è già scritto sopra
STILE = """
<style>
[data-testid="stFileUploaderDropzoneInstructions"] { display: none; }
[data-testid="stFileUploaderDropzone"] button p { font-size: 0; }
[data-testid="stFileUploaderDropzone"] button p::after { content: "Scegli le foto"; font-size: 1rem; }
</style>
"""

# dopo l'analisi la pagina resterebbe a metà: la riporto in cima, dove ci sono i danni
TORNA_IN_CIMA = """
<script>document.querySelector('[data-testid="stMain"]').scrollTo(0, 0);</script>
"""


def mostraNuovaAnalisi(listino, archivio):
    # primo passo: foto, avviso privacy (RS-07) e pulsante Analizza (RU-05)
    fotoPronte = mostraCaricamentoFoto()
    if not fotoPronte:
        return

    st.divider()
    if not mostraAvvisoPrivacy():
        return

    if st.button("Analizza", type="primary"):
        analisi = Analisi(listino, archivio)
        analisi.caricaFoto(fotoPronte)
        with st.spinner("Analisi in corso: può servire fino a mezzo minuto."):
            riuscita = analisi.avviaAnalisi()

        if riuscita:
            # la tengo in memoria, altrimenti al prossimo clic sparisce
            st.session_state.analisi = analisi
            st.session_state.appenaFinita = True
            st.rerun()
        # le foto restano caricate: si può premere di nuovo Analizza (RS-12)
        st.error(analisi.messaggioErrore)


def mostraRisultati(analisi, listino, archivio):
    # secondo passo: danni, preventivo, casi simili, conferma
    if st.session_state.pop("appenaFinita", False):
        st.html(TORNA_IN_CIMA, unsafe_allow_javascript=True)

    st.subheader("Danni trovati")
    tuttiIDanni = []
    for immagine, danni in zip(analisi.fotoConRiquadri, analisi.danniPerFoto):
        colonnaFoto, colonnaDanni = st.columns([3, 2])
        colonnaFoto.image(immagine)
        with colonnaDanni:
            if not danni:
                st.write("Nessun danno in questa foto.")
            for danno in danni:
                tuttiIDanni.append(danno)
                # i numeri continuano da una foto all'altra, come sui riquadri
                mostraDanni([danno], len(tuttiIDanni))
                if danno.gravita == "grave":
                    st.badge("Da sostituire", color="red")

    mostraAvvisi(tuttiIDanni)

    if not tuttiIDanni:
        # non c'è niente da confermare: si può solo ricominciare
        if st.button("Analizza altre foto"):
            st.session_state.analisi = None
            st.rerun()
        return

    st.divider()
    mostra_preventivo(tuttiIDanni, listino.tariffaOraria, listino.fonteTariffa)
    mostra_casi_simili(tuttiIDanni)
    st.divider()
    mostra_conferma_e_scarta(tuttiIDanni, archivio)


if "analisi" not in st.session_state:
    st.session_state.analisi = None

# dopo Conferma o Scarta la pagina del preventivo lascia qui un messaggio:
# vuol dire che l'analisi è finita e si ricomincia da capo
messaggio = st.session_state.pop("messaggio_preventivo", None)
if messaggio:
    st.session_state.analisi = None

# con i risultati la pagina è larga, così la foto sta accanto ai danni
larghezza = "wide" if st.session_state.analisi else "centered"
st.set_page_config(page_title="CarrozzerIA", layout=larghezza)
st.html(STILE)
st.html(TITOLO)

listino = ListinoTempario()
archivio = Archivio()

sezioneAnalisi, sezioneArchivio = st.tabs(["Nuova analisi", "Archivio"])

with sezioneAnalisi:
    if messaggio:
        tipo, testo = messaggio
        if tipo == "success":
            st.success(testo)
        else:
            st.info(testo)

    if st.session_state.analisi:
        mostraRisultati(st.session_state.analisi, listino, archivio)
    else:
        mostraNuovaAnalisi(listino, archivio)

with sezioneArchivio:
    mostra_archivio(archivio)
