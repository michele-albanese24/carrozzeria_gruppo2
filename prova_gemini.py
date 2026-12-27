from types import SimpleNamespace

import streamlit as st
from PIL import Image, ImageOps

from modulo_gemini.interfaccia_risultati import (
    mostraFotoConRiquadri,
    mostraDanni,
    mostraAvvisi,
)
from modulo_gemini.prompt import costruisciPrompt
from modulo_gemini.servizio_gemini import ServizioGemini, ErroreAnalisi, analizzaConRiprova


def preparaFoto(file_caricato):
    # raddrizza la foto del telefono e la riduce a massimo 1600 pixel (RNF-02)
    foto = ImageOps.exif_transpose(Image.open(file_caricato)).convert("RGB")
    foto.thumbnail((1600, 1600))

    # copio solo i pixel, così i dati nascosti (per esempio il GPS) non partono
    pulita = Image.new("RGB", foto.size)
    pulita.paste(foto)
    return pulita


st.title("Prova del modulo Gemini")
st.warning("Usa solo foto senza targhe e senza persone: questa pagina di prova non le copre.")

file_caricato = st.file_uploader("Scegli una foto", type=["jpg", "jpeg", "png"])

if file_caricato is not None:
    foto = preparaFoto(file_caricato)

    # si spende solo quando si preme il pulsante
    if st.button("Analizza (chiamata a pagamento)"):
        st.session_state.risultato = None
        servizio = ServizioGemini()
        try:
            with st.spinner("Analisi in corso..."):
                danni = analizzaConRiprova(
                    servizio, SimpleNamespace(immagineCoperta=foto), costruisciPrompt()
                )
            # salvo il risultato, altrimenti al prossimo clic sparisce
            st.session_state.risultato = {
                "file": file_caricato.file_id,
                "danni": danni,
                "chiamata": servizio.ultimaChiamata,
            }
        except ErroreAnalisi as e:
            st.error(str(e))
            if e.__cause__ is not None:
                st.caption(f"Dettaglio tecnico: {e.__cause__}")

    risultato = st.session_state.get("risultato")

    if risultato is None or risultato["file"] != file_caricato.file_id:
        st.image(foto)
    else:
        mostraFotoConRiquadri(foto, risultato["danni"])
        mostraDanni(risultato["danni"])
        mostraAvvisi(risultato["danni"])

        chiamata = risultato["chiamata"]
        ingresso = chiamata["token_ingresso"] or 0
        uscita = (chiamata["token_uscita"] or 0) + (chiamata["token_ragionamento"] or 0)
        # prezzi in dollari per milione di token, validi fino al 31/12/2026
        costo = (ingresso * 0.75 + uscita * 3.75) / 1_000_000

        st.subheader("Dati della chiamata")
        st.write(f"Token in ingresso: {ingresso} | in uscita: {uscita}")
        st.write(f"Costo stimato: {costo:.4f} dollari")
        st.code(chiamata["risposta"], language="json")