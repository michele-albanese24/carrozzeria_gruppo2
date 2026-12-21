import streamlit as st
from PIL import Image

from modelli import Danno
from modulo_gemini.interfaccia_risultati import (
    mostraFotoConRiquadri,
    mostraDanni,
    mostraAvvisi,
)

st.title("Prova del modulo Gemini")

# foto grigia e danni inventati, per provare la grafica senza chiamare Gemini
foto = Image.new("RGB", (800, 600), "gray")
danni = [
    Danno(parte="cofano", tipo="graffio", gravita="lieve", riquadro=[100, 200, 500, 600], confidenza=90),
    Danno(parte="tetto", tipo="crepa", gravita="grave", riquadro=[550, 600, 900, 950], confidenza=40),
]

mostraFotoConRiquadri(foto, danni)
mostraDanni(danni)
mostraAvvisi(danni)
