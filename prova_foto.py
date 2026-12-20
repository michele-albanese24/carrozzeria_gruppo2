"""
Pagina di prova del modulo foto. Non chiama Gemini.
Si avvia dalla cartella principale del progetto con:
    streamlit run prova_foto.py
"""

import streamlit as st

from modulo_foto.foto import Foto

MAX_FOTO = 5   # RU-01: da 1 a 5 foto per analisi

st.title("Prova del modulo foto")
st.write(
    "Carica da 1 a 5 foto dell'auto (JPEG o PNG, massimo 10 MB ciascuna). "
    "Per togliere una foto premi la X accanto al suo nome."
)

# Streamlit tiene i file caricati in memoria: niente viene salvato su disco
fileCaricati = st.file_uploader("Foto dell'auto", accept_multiple_files=True)

if len(fileCaricati) > MAX_FOTO:
    st.error(
        f"Hai caricato {len(fileCaricati)} foto: il massimo è {MAX_FOTO}. "
        "Togli quelle in più con la X."
    )
    st.stop()  # fermo la pagina qui finché non sono al massimo 5

for numero, file in enumerate(fileCaricati):
    st.divider()
    st.subheader(f"Foto {numero + 1}: {file.name}")

    foto = Foto(file.name, file.getvalue())
    if not foto.controllaFoto():
        st.error(foto.messaggioErrore)
        continue  # passo alla foto successiva

    larghezzaFoto, altezzaFoto = foto.immagine.size
    st.image(foto.immagine, caption=f"Anteprima ({larghezzaFoto}x{altezzaFoto} pixel)", width=500)

    # Streamlit rilegge tutta la pagina a ogni clic: i rettangoli li ricordo
    # in st.session_state, altrimenti sparirebbero ogni volta
    chiave = f"aree_{file.name}_{file.size}"
    if chiave not in st.session_state:
        st.session_state[chiave] = []
    rettangoli = st.session_state[chiave]

    # Per ora il rettangolo si scrive con i numeri: il disegno col mouse arriva dopo
    with st.expander("Copri la targa o un'altra parte"):
        colonna1, colonna2, colonna3, colonna4 = st.columns(4)
        x = colonna1.number_input("x", 0, larghezzaFoto - 1, 0, key=f"x_{chiave}")
        y = colonna2.number_input("y", 0, altezzaFoto - 1, 0, key=f"y_{chiave}")
        larghezza = colonna3.number_input("larghezza", 1, larghezzaFoto, 100, key=f"l_{chiave}")
        altezza = colonna4.number_input("altezza", 1, altezzaFoto, 50, key=f"a_{chiave}")

        if st.button("Aggiungi rettangolo", key=f"aggiungi_{chiave}"):
            rettangoli.append((x, y, larghezza, altezza))

        for posizione, (rx, ry, rl, ra) in enumerate(rettangoli):
            testo, bottone = st.columns([3, 1])
            testo.write(f"Rettangolo {posizione + 1}: x={rx}, y={ry}, {rl}x{ra} pixel")
            if bottone.button("Rimuovi", key=f"rimuovi_{posizione}_{chiave}"):
                rettangoli.pop(posizione)
                st.rerun()  # rileggo la pagina per aggiornare l'elenco

    # Preparo la foto come verrà inviata a Gemini: rettangoli neri e lato massimo 1600 pixel
    for rx, ry, rl, ra in rettangoli:
        foto.copriArea(rx, ry, rl, ra)
    foto.copriAree()
    foto.ridimensiona()

    larghezzaFinale, altezzaFinale = foto.immagineCoperta.size
    st.image(
        foto.immagineCoperta,
        caption=f"Come verrà inviata a Gemini ({larghezzaFinale}x{altezzaFinale} pixel)",
        width=500,
    )
