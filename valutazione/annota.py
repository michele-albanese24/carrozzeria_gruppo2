# pagina per segnare a mano i danni sulle 70 foto
# avvio, dalla cartella principale: streamlit run valutazione/annota.py

import base64
import csv
import io
import sys
from pathlib import Path
from types import SimpleNamespace
from typing import get_args

import streamlit as st
from PIL import Image, ImageOps

cartella = Path(__file__).parent
sys.path.append(str(cartella.parent))   # così trovo modelli.py e modulo_gemini

from modelli import CRITERI_GRAVITA, Gravita, Parte, Tipo
from modulo_gemini.riquadri import disegnaRiquadri

# "finali" sono le annotazioni decise insieme dopo aver risolto i disaccordi
ANNOTATORI = ["alessandro", "giulio", "michele", "finali"]
COLONNE = ["foto", "parte", "tipo", "gravita", "ymin", "xmin", "ymax", "xmax"]

# componente fatto in casa: Streamlit non ha un modo per disegnare sulle foto.
# Il JavaScript segue il mouse e manda a Python il riquadro in scala 0-1000.
HTML = """
<div id="area">
  <img id="foto" alt="Foto da annotare" draggable="false">
  <div id="nuovo"></div>
</div>
"""

CSS = """
#area { position: relative; display: inline-block; max-width: 100%;
        cursor: crosshair; touch-action: none; user-select: none; }
#foto { display: block; max-width: 100%; max-height: 75vh; }
#nuovo { position: absolute; display: none; pointer-events: none;
         border: 3px solid cyan; box-shadow: 0 0 0 1px black; }
"""

JS = """
export default function ({ data, parentElement, setStateValue }) {
  const area = parentElement.querySelector("#area")
  const foto = parentElement.querySelector("#foto")
  const nuovo = parentElement.querySelector("#nuovo")
  let inizio = null

  // posizione del mouse sulla foto, da 0 a 1000
  const punto = (e) => {
    const r = area.getBoundingClientRect()
    const limita = (v) => Math.round(Math.min(Math.max(v, 0), 1) * 1000)
    return [limita((e.clientY - r.top) / r.height), limita((e.clientX - r.left) / r.width)]
  }

  // [ymin, xmin, ymax, xmax] a partire da due angoli qualsiasi
  const riquadro = (a, b) => [
    Math.min(a[0], b[0]), Math.min(a[1], b[1]),
    Math.max(a[0], b[0]), Math.max(a[1], b[1]),
  ]

  const mostra = (q) => {
    nuovo.style.display = q ? "block" : "none"
    if (!q) return
    nuovo.style.top = q[0] / 10 + "%"
    nuovo.style.left = q[1] / 10 + "%"
    nuovo.style.height = (q[2] - q[0]) / 10 + "%"
    nuovo.style.width = (q[3] - q[1]) / 10 + "%"
  }

  foto.src = data.immagine
  mostra(data.riquadro)

  area.onpointerdown = (e) => {
    e.preventDefault()
    area.setPointerCapture(e.pointerId)
    inizio = punto(e)
  }
  area.onpointermove = (e) => {
    if (inizio) mostra(riquadro(inizio, punto(e)))
  }
  area.onpointerup = (e) => {
    if (!inizio) return
    const q = riquadro(inizio, punto(e))
    inizio = null
    // un semplice clic non è un riquadro
    if (q[2] - q[0] < 5 || q[3] - q[1] < 5) return mostra(null)
    setStateValue("riquadro", q)
  }
}
"""

disegno = st.components.v2.component("disegna_riquadro", html=HTML, css=CSS, js=JS)


def leggi(file):
    if not file.exists():
        return []
    with open(file, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def salva(file, righe):
    try:
        with open(file, "w", newline="", encoding="utf-8") as f:
            scrittore = csv.DictWriter(f, fieldnames=COLONNE, delimiter=";")
            scrittore.writeheader()
            scrittore.writerows(righe)
    except PermissionError:
        st.error(f"Non riesco a salvare {file.name}: se è aperto in Excel, chiudilo e riprova.")
        return False
    return True


def svuota():
    # campi vuoti e riquadro cancellato, pronti per il danno successivo
    st.session_state.parte = None
    st.session_state.tipo = None
    st.session_state.gravita = None
    st.session_state.correzione = None
    st.session_state.contatore += 1


def cancella_riquadro():
    # con un contatore nuovo il componente riparte senza riquadro
    st.session_state.contatore += 1


def aggiungi(file, foto, riquadro, posizione=None):
    # con una posizione corregge quella riga, altrimenti ne aggiunge una nuova
    ymin, xmin, ymax, xmax = riquadro
    riga = {
        "foto": foto,
        "parte": st.session_state.parte,
        "tipo": st.session_state.tipo,
        "gravita": st.session_state.gravita,
        "ymin": ymin, "xmin": xmin, "ymax": ymax, "xmax": xmax,
    }
    righe = leggi(file)
    if posizione is None:
        righe.append(riga)
    else:
        righe[posizione] = riga
    if salva(file, righe):
        svuota()


def correggi(annotatore, posizione, riga):
    # rimetto nei campi il danno già salvato: il file cambia solo con "Salva correzione"
    svuota()
    st.session_state.parte = riga["parte"]
    st.session_state.tipo = riga["tipo"]
    st.session_state.gravita = riga["gravita"]
    st.session_state.correzione = (annotatore, posizione)


def elimina(file, posizione):
    righe = leggi(file)
    del righe[posizione]
    salva(file, righe)


def sposta(elenco, passo):
    posizione = elenco.index(st.session_state.foto)
    st.session_state.foto = elenco[(posizione + passo) % len(elenco)]


def vai_a(foto):
    st.session_state.foto = foto


st.set_page_config(page_title="Annotazione foto", layout="wide")
st.session_state.setdefault("contatore", 0)
st.session_state.setdefault("correzione", None)

annotatore = st.sidebar.selectbox("Chi sei?", ANNOTATORI, index=None, placeholder="Scegli il tuo nome")
if annotatore is None:
    st.info("Scegli il tuo nome nella barra a sinistra per cominciare.")
    st.stop()

scelte = [riga["foto"] for riga in leggi(cartella / "foto_scelte.csv")]
cartella_scelte = cartella / "foto" / "scelte"
if not scelte or not all((cartella_scelte / nome).exists() for nome in scelte):
    st.error("Mancano le foto. Esegui prima scegli_foto.py e poi seleziona_foto.py.")
    st.stop()

file = cartella / "annotazioni" / f"{annotatore}.csv"
righe = leggi(file)
annotate = {riga["foto"] for riga in righe}
da_fare = [nome for nome in scelte if nome not in annotate]

st.sidebar.progress(1 - len(da_fare) / len(scelte), text=f"Annotate {len(scelte) - len(da_fare)} di {len(scelte)}")
if st.session_state.get("foto") not in scelte:
    st.session_state.foto = da_fare[0] if da_fare else scelte[0]
foto = st.sidebar.selectbox("Foto", scelte, key="foto")

with st.sidebar.container(horizontal=True):
    st.button("Precedente", on_click=sposta, args=(scelte, -1))
    st.button("Successiva", on_click=sposta, args=(scelte, 1))
if da_fare:
    st.sidebar.button("Prima da fare", on_click=vai_a, args=(da_fare[0],))

st.sidebar.subheader("Gravità")
for nome, criterio in CRITERI_GRAVITA.items():
    st.sidebar.caption(f"**{nome}**: {criterio}")

# danni già salvati per questa foto, con la loro posizione nel file
salvati = [(posizione, riga) for posizione, riga in enumerate(righe) if riga["foto"] == foto]

# se cambio foto o persona, la correzione lasciata a metà si chiude senza salvare
if st.session_state.correzione and st.session_state.correzione not in [(annotatore, p) for p, _ in salvati]:
    svuota()
in_correzione = st.session_state.correzione[1] if st.session_state.correzione else None

# stessa preparazione dell'app: foto raddrizzata e al massimo 1600 pixel
immagine = ImageOps.exif_transpose(Image.open(cartella_scelte / foto)).convert("RGB")
immagine.thumbnail((1600, 1600))
riquadri = {p: [int(r[c]) for c in ("ymin", "xmin", "ymax", "xmax")] for p, r in salvati}
danni = [SimpleNamespace(riquadro=q) for q in riquadri.values()]
memoria = io.BytesIO()
disegnaRiquadri(immagine, danni).save(memoria, format="JPEG", quality=90)
indirizzo = "data:image/jpeg;base64," + base64.b64encode(memoria.getvalue()).decode()

colonna_foto, colonna_danno = st.columns([5, 2])

with colonna_foto:
    # la chiave cambia a ogni foto e a ogni salvataggio: il riquadro riparte vuoto
    chiave = f"disegno_{foto}_{st.session_state.contatore}"
    riquadro = st.session_state.get(chiave, {}).get("riquadro") or riquadri.get(in_correzione)
    risultato = disegno(key=chiave, data={"immagine": indirizzo, "riquadro": riquadro},
                        on_riquadro_change=lambda: None)
    riquadro = risultato.riquadro or riquadri.get(in_correzione)

with colonna_danno:
    st.subheader("Nuovo danno" if in_correzione is None else "Correggi il danno")
    if riquadro:
        st.caption("Riquadro sbagliato? Trascina di nuovo sulla foto: il nuovo sostituisce quello azzurro.")
    else:
        st.caption("Trascina il mouse sulla foto attorno al danno.")
    parte = st.selectbox("Parte", get_args(Parte), index=None, key="parte", placeholder="Scegli la parte")
    tipo = st.selectbox("Tipo", get_args(Tipo), index=None, key="tipo", placeholder="Scegli il tipo")
    gravita = st.radio("Gravità", get_args(Gravita), index=None, key="gravita")
    st.button("Aggiungi danno" if in_correzione is None else "Salva correzione", type="primary",
              on_click=aggiungi, args=(file, foto, riquadro, in_correzione),
              disabled=not (riquadro and parte and tipo and gravita))
    if in_correzione is not None:
        st.button("Annulla", on_click=svuota)
    elif riquadro:
        st.button("Cancella riquadro", on_click=cancella_riquadro)

    st.subheader(f"Salvati: {len(salvati)}")
    for numero, (posizione, riga) in enumerate(salvati, start=1):
        st.write(f"{numero}. {riga['parte']}, {riga['tipo']}, {riga['gravita']}")
        with st.container(horizontal=True):
            st.button(f"Correggi il {numero}", key=f"correggi_{posizione}", on_click=correggi,
                      args=(annotatore, posizione, riga), disabled=in_correzione is not None)
            st.button(f"Elimina il {numero}", key=f"elimina_{posizione}", on_click=elimina,
                      args=(file, posizione), disabled=in_correzione is not None)
