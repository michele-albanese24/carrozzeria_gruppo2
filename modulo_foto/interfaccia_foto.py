"""
Parti della pagina Streamlit del modulo foto, da usare in app.py e in prova_foto.py.
- mostraCaricamentoFoto(): caricamento, anteprima, rettangoli neri; restituisce le foto pronte.
- mostraAvvisoPrivacy(): avviso che le foto vanno a Gemini (RS-07), una volta per sessione.
"""

import math

import streamlit as st
from streamlit_drawable_canvas import st_canvas

from modulo_foto.foto import Foto

MAX_FOTO = 5               # RU-01: da 1 a 5 foto per analisi
LARGHEZZA_DISEGNO = 600    # larghezza massima della foto sullo schermo, quando ci si disegna sopra


def mostraCaricamentoFoto() -> list[Foto]:
    """Mostra il caricamento delle foto e restituisce la lista delle Foto pronte per Gemini
    (controllate, coperte e ridimensionate). Le foto sbagliate restano fuori dalla lista."""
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
        return []  # nessuna foto pronta finché non sono al massimo 5

    fotoPronte = []
    for numero, file in enumerate(fileCaricati):
        st.divider()
        st.subheader(f"Foto {numero + 1}: {file.name}")

        foto = Foto(file.name, file.getvalue())
        if not foto.controllaFoto():
            st.error(foto.messaggioErrore)
            continue  # questa foto non va bene: passo alla successiva

        # l'anteprima (RS-03) è la foto nel riquadro su cui si disegna
        # file_id è diverso per ogni file caricato, anche se carico due volte la stessa foto
        rettangoli = mostraRettangoli(foto, file.file_id)

        # Preparo la foto come verrà inviata a Gemini: rettangoli neri e lato massimo 1600 pixel
        for x, y, larghezza, altezza in rettangoli:
            foto.copriArea(x, y, larghezza, altezza)
        foto.copriAree()
        foto.ridimensiona()

        larghezzaFinale, altezzaFinale = foto.immagineCoperta.size
        st.image(
            foto.immagineCoperta,
            caption=f"Come verrà inviata a Gemini ({larghezzaFinale}x{altezzaFinale} pixel)",
            width=500,
        )
        fotoPronte.append(foto)

    return fotoPronte


def mostraRettangoli(foto: Foto, codiceFile: str) -> list:
    """Mostra la foto in un riquadro su cui si disegnano i rettangoli col mouse (RU-03, RU-04).
    Restituisce la lista dei rettangoli (x, y, larghezza, altezza) in pixel della foto originale."""
    larghezzaFoto, altezzaFoto = foto.immagine.size

    # Sullo schermo la foto è più piccola: larga al massimo LARGHEZZA_DISEGNO pixel, stesse proporzioni
    larghezzaSchermo = min(larghezzaFoto, LARGHEZZA_DISEGNO)
    altezzaSchermo = round(larghezzaSchermo * altezzaFoto / larghezzaFoto)
    # quanti pixel della foto vera vale un pixel dello schermo (es. 4000 / 600 = 6,67)
    scalaX = larghezzaFoto / larghezzaSchermo
    scalaY = altezzaFoto / altezzaSchermo

    st.caption(
        "Copri la targa o un'altra parte: tieni premuto il mouse e trascina per disegnare un rettangolo. "
        "Per cancellare usa i pulsanti sopra la foto (freccia indietro = togli l'ultimo, cestino = togli tutti)."
    )
    # La libreria ricorda da sola i rettangoli tra un clic e l'altro, grazie a key
    disegno = st_canvas(
        fill_color="rgba(0, 0, 0, 0.6)",   # nero un po' trasparente: si vede cosa si copre
        stroke_width=1,
        stroke_color="red",
        background_image=foto.immagine.resize((larghezzaSchermo, altezzaSchermo)),  # copia piccola, in memoria
        drawing_mode="rect",
        width=larghezzaSchermo,
        height=altezzaSchermo,
        key=f"disegno_{codiceFile}",
    )
    return rettangoliDalDisegno(disegno.json_data, scalaX, scalaY)


def rettangoliDalDisegno(datiDisegno: dict | None, scalaX: float, scalaY: float) -> list:
    """Trasforma i rettangoli disegnati (in pixel dello schermo) in rettangoli
    (x, y, larghezza, altezza) in pixel della foto originale."""
    if not datiDisegno:
        return []  # non è stato disegnato ancora niente

    rettangoli = []
    for oggetto in datiDisegno.get("objects", []):
        # la libreria scrive "Rect" (le versioni vecchie "rect"): con lower() vanno bene tutte e due
        if oggetto.get("type", "").lower() != "rect":
            continue  # considero solo i rettangoli
        # se l'utente allarga un rettangolo tirando l'angolo, la libreria
        # non cambia width/height ma scaleX/scaleY: le misure vere sono il prodotto
        larghezzaSchermo = oggetto["width"] * oggetto.get("scaleX", 1)
        altezzaSchermo = oggetto["height"] * oggetto.get("scaleY", 1)

        # con la matita il rettangolo si può anche ruotare: copro il rettangolo dritto
        # che contiene tutti e 4 gli angoli, così copro un po' di più ma mai di meno
        angoli = angoliDelRettangolo(
            oggetto["left"], oggetto["top"], larghezzaSchermo, altezzaSchermo, oggetto.get("angle", 0)
        )
        tutteLeX = [x for x, y in angoli]
        tutteLeY = [y for x, y in angoli]

        # floor arrotonda in giù e ceil in su: il rettangolo non diventa mai più piccolo.
        # max(0, ...) taglia la parte di rettangolo che esce dal bordo sinistro o alto
        sinistra = max(0, math.floor(min(tutteLeX) * scalaX))
        alto = max(0, math.floor(min(tutteLeY) * scalaY))
        destra = math.ceil(max(tutteLeX) * scalaX)
        basso = math.ceil(max(tutteLeY) * scalaY)
        rettangoli.append((sinistra, alto, destra - sinistra, basso - alto))
    return rettangoli


def angoliDelRettangolo(x: float, y: float, larghezza: float, altezza: float, gradi: float) -> list:
    """Restituisce i 4 angoli (x, y) di un rettangolo ruotato di tot gradi in senso orario.
    La libreria lo fa girare intorno al suo angolo in alto a sinistra, cioè il punto (x, y)."""
    radianti = math.radians(gradi)   # seno e coseno in Python vogliono i radianti
    coseno = math.cos(radianti)
    seno = math.sin(radianti)

    angoli = []
    for dx, dy in [(0, 0), (larghezza, 0), (0, altezza), (larghezza, altezza)]:
        # formula della rotazione di un punto; con 0 gradi il punto resta dov'è
        angoli.append((x + dx * coseno - dy * seno, y + dx * seno + dy * coseno))
    return angoli


def mostraAvvisoPrivacy() -> bool:
    """RS-07: prima del primo invio della sessione avvisa che le foto vanno a Gemini.
    Restituisce True se l'utente ha già dato l'ok, False se l'avviso è ancora sullo schermo."""
    # il "segno" resta in session_state per tutta la sessione: l'avviso si vede una volta sola
    if st.session_state.get("avvisoPrivacyVisto", False):
        return True

    st.warning(
        "Attenzione: per l'analisi le foto vengono inviate a Gemini, un servizio esterno di Google. "
        "Viene inviata solo la versione con i rettangoli neri, rimpicciolita. "
        "Le foto non vengono salvate su questo computer."
    )
    if st.button("Ho capito, continua", key="okAvvisoPrivacy"):
        st.session_state["avvisoPrivacyVisto"] = True
        st.rerun()  # rileggo la pagina: l'avviso sparisce
    return False
