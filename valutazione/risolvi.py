# pagina per risolvere insieme i disaccordi tra le annotazioni di Alessandro e Michele
# (la usano loro due: chi ha scritto il prompt non decide)
# avvio, dalla cartella principale: streamlit run valutazione/risolvi.py

import csv
import sys
from pathlib import Path
from typing import get_args

import streamlit as st
from PIL import Image, ImageDraw, ImageFont, ImageOps

cartella = Path(__file__).parent
sys.path.append(str(cartella.parent))   # così trovo modelli.py

from modelli import CRITERI_GRAVITA, Gravita, Parte, Tipo
from valutazione.accordo import CAMPI, SOGLIA_ACCORDO, confronta
from valutazione.metriche import abbina, leggiAnnotazioni

PRIMO, SECONDO = "alessandro", "michele"
COORDINATE = ["ymin", "xmin", "ymax", "xmax"]
COLONNE = ["foto"] + CAMPI + COORDINATE
# in decisioni.csv resta scritto cosa si è deciso per ogni disaccordo
DECISIONI = cartella / "annotazioni" / "decisioni.csv"
FINALI = cartella / "annotazioni" / "finali.csv"

BLU, ARANCIONE, VERDE = "#0057ff", "#ff8000", "#00c853"


def trovaCasi(primo, secondo):
    # un caso è (nome del caso, foto, danno di Alessandro, danno di Michele).
    # Se uno dei due non ha visto il danno, al suo posto c'è None
    casi = []
    for foto in sorted(set(primo) & set(secondo)):
        a, b = primo[foto], secondo[foto]
        coppie = abbina(a, b, SOGLIA_ACCORDO, stessoTipo=False)

        trovati = [(a[i], b[j]) for i, j in coppie if any(a[i][c] != b[j][c] for c in CAMPI)]
        trovati += [(d, None) for i, d in enumerate(a) if i not in [x for x, y in coppie]]
        trovati += [(None, d) for j, d in enumerate(b) if j not in [y for x, y in coppie]]

        for x, y in trovati:
            nome = f"{foto} {x['riquadro'] if x else '-'} {y['riquadro'] if y else '-'}"
            casi.append((nome, foto, x, y))
    return casi


def leggi(file):
    if not file.exists():
        return []
    with open(file, encoding="utf-8") as f:
        return list(csv.DictReader(f, delimiter=";"))


def scrivi(file, colonne, righe):
    try:
        with open(file, "w", newline="", encoding="utf-8") as f:
            scrittore = csv.DictWriter(f, fieldnames=colonne, delimiter=";", extrasaction="ignore")
            scrittore.writeheader()
            scrittore.writerows(righe)
    except PermissionError:
        st.error(f"Non riesco a salvare {file.name}: se è aperto in Excel, chiudilo e riprova.")
        return False
    return True


def righeFinali(concordi, decisioni):
    # danni su cui erano già d'accordo, più quelli tenuti dopo la discussione
    righe = [dict(zip(COLONNE, riga)) for riga in concordi]
    righe += [d for d in decisioni if d["parte"]]
    return sorted(righe, key=lambda r: r["foto"])


def comeTesto(riga):
    return tuple(str(riga[c]) for c in COLONNE)


def salva(concordi, decisioni):
    # se in finali.csv ci sono righe che non vengono da qui, non le cancello
    attese = {comeTesto(r) for r in righeFinali(concordi, leggi(DECISIONI))}
    if any(comeTesto(r) not in attese for r in leggi(FINALI)):
        st.error("finali.csv contiene danni aggiunti o corretti fuori da questa pagina: "
                 "non lo sovrascrivo. Controllatelo prima di continuare.")
        return
    if scrivi(DECISIONI, ["caso", "scelta"] + COLONNE, decisioni):
        scrivi(FINALI, COLONNE, righeFinali(concordi, decisioni))


def decidi(concordi, caso, foto, scelta, danno):
    # danno = None vuol dire "non è un danno"
    decisioni = [d for d in leggi(DECISIONI) if d["caso"] != caso]
    nuova = {"caso": caso, "scelta": scelta, "foto": foto, **{c: "" for c in COLONNE[1:]}}
    if danno:
        nuova.update({c: danno[c] for c in CAMPI})
        nuova.update(zip(COORDINATE, danno["riquadro"]))
    salva(concordi, decisioni + [nuova])


def decidiVoci(concordi, caso, foto, riquadro):
    danno = {c: st.session_state[f"{c}_{caso}"] for c in CAMPI}
    danno["riquadro"] = riquadro
    decidi(concordi, caso, foto, "voci scelte insieme", danno)


def annulla(concordi):
    salva(concordi, leggi(DECISIONI)[:-1])


def disegna(immagine, riquadri):
    # riquadri = lista di (riquadro 0-1000, colore, scritta)
    copia = immagine.copy()
    penna = ImageDraw.Draw(copia)
    larghezza, altezza = copia.size
    spessore = max(3, larghezza // 300)
    carattere = ImageFont.load_default(size=max(18, larghezza // 40))
    for (ymin, xmin, ymax, xmax), colore, scritta in riquadri:
        punti = [xmin * larghezza / 1000, ymin * altezza / 1000,
                 xmax * larghezza / 1000, ymax * altezza / 1000]
        penna.rectangle(punti, outline=colore, width=spessore)
        # la A in alto a sinistra e la M in basso a destra, così non si coprono
        if scritta == "M":
            posto, ancora = (punti[2] - spessore, punti[3] - spessore), "rd"
        else:
            posto, ancora = (punti[0] + 2 * spessore, punti[1] + spessore), "la"
        penna.text(posto, scritta, fill=colore, font=carattere, anchor=ancora,
                   stroke_width=2, stroke_fill="black")
    return copia


def ingrandisci(immagine, riquadri):
    # ritaglio la zona dei riquadri, con un po' di bordo attorno
    larghezza, altezza = immagine.size
    sinistra = min(q[1] for q in riquadri) * larghezza / 1000
    alto = min(q[0] for q in riquadri) * altezza / 1000
    destra = max(q[3] for q in riquadri) * larghezza / 1000
    basso = max(q[2] for q in riquadri) * altezza / 1000
    bordo = max(80, 0.3 * max(destra - sinistra, basso - alto))
    return immagine.crop((int(max(0, sinistra - bordo)), int(max(0, alto - bordo)),
                          int(min(larghezza, destra + bordo)), int(min(altezza, basso + bordo))))


st.set_page_config(page_title="Disaccordi tra annotatori", layout="wide")

primo, secondo = leggiAnnotazioni(PRIMO), leggiAnnotazioni(SECONDO)
if primo is None or secondo is None:
    st.error("Manca uno dei due file di annotazioni. Fate prima git pull.")
    st.stop()

concordi = confronta(primo, secondo, PRIMO, SECONDO)[2]
casi = trovaCasi(primo, secondo)
decisioni = leggi(DECISIONI)
decisi = {d["caso"] for d in decisioni}
daFare = [c for c in casi if c[0] not in decisi]

st.sidebar.progress(1 - len(daFare) / max(1, len(casi)), text=f"Decisi {len(casi) - len(daFare)} di {len(casi)}")
st.sidebar.button("Annulla l'ultima decisione", on_click=annulla, args=(concordi,), disabled=not decisioni)
st.sidebar.subheader("Gravità")
for nome, criterio in CRITERI_GRAVITA.items():
    st.sidebar.caption(f"**{nome}**: {criterio}")

if not daFare:
    st.success("Tutti i disaccordi sono risolti e finali.csv è completo.")
    conDanni = {r["foto"] for r in righeFinali(concordi, decisioni)}
    vuote = sorted(set(primo) & set(secondo) - conDanni)
    if vuote:
        st.warning(f"Queste foto sono rimaste senza danni, ricontrollatele: {', '.join(vuote)}")
    st.stop()

caso, foto, a, m = daFare[0]

file = cartella / "foto" / "scelte" / foto
if not file.exists():
    st.error("Mancano le foto. Eseguite prima scegli_foto.py e poi seleziona_foto.py.")
    st.stop()

# stessa preparazione di annota.py
immagine = ImageOps.exif_transpose(Image.open(file)).convert("RGB")
immagine.thumbnail((1600, 1600))

presenti = []
if a:
    presenti.append((a["riquadro"], BLU, "A"))
if m:
    presenti.append((m["riquadro"], ARANCIONE, "M"))
accettati = [([int(r[c]) for c in COORDINATE], VERDE, "ok")
             for r in righeFinali(concordi, decisioni) if r["foto"] == foto]
disegnata = disegna(immagine, accettati + presenti)

st.subheader(f"Foto {foto}: caso {len(casi) - len(daFare) + 1} di {len(casi)}")
colonnaFoto, colonnaScelta = st.columns([3, 2])

with colonnaFoto:
    st.image(disegnata, width="stretch", alt=f"Foto {foto} con i riquadri dei due annotatori")
    if accettati:
        st.caption("In verde i danni già accettati per questa foto. Se il danno di adesso è "
                   "uno di quelli, scartatelo: altrimenti viene contato due volte.")

with colonnaScelta:
    st.image(ingrandisci(disegnata, [q for q, colore, scritta in presenti]), width="stretch",
             alt="Ingrandimento della zona da decidere")
    for titolo, danno in (("Alessandro (A, blu)", a), ("Michele (M, arancione)", m)):
        testo = ", ".join(danno[c] for c in CAMPI) if danno else "non ha segnato niente"
        st.write(f"**{titolo}:** {testo}")

    if a and m:
        st.button("Ha ragione Alessandro", on_click=decidi, args=(concordi, caso, foto, PRIMO, a))
        st.button("Ha ragione Michele", on_click=decidi, args=(concordi, caso, foto, SECONDO, m))
        st.button("Non è un danno", on_click=decidi, args=(concordi, caso, foto, "scartato", None))
        riquadro = [(x + y) // 2 for x, y in zip(a["riquadro"], m["riquadro"])]
    else:
        danno = a or m
        st.button("È un danno: tenetelo", on_click=decidi,
                  args=(concordi, caso, foto, PRIMO if a else SECONDO, danno))
        st.button("Scartatelo", on_click=decidi, args=(concordi, caso, foto, "scartato", None))
        riquadro = danno["riquadro"]

    with st.expander("Nessuna risposta va bene: scegliamo noi le voci"):
        for campo, etichetta, valori in (("parte", "Parte", Parte), ("tipo", "Tipo", Tipo),
                                         ("gravita", "Gravità", Gravita)):
            opzioni = list(get_args(valori))
            # se i due sono d'accordo su questa voce la propongo già
            comune = (a or m)[campo] if not (a and m) or a[campo] == m[campo] else None
            st.selectbox(etichetta, opzioni, key=f"{campo}_{caso}", placeholder="Scegliete",
                         index=opzioni.index(comune) if comune else None)
        st.button("Salva queste voci", on_click=decidiVoci, args=(concordi, caso, foto, riquadro),
                  disabled=not all(st.session_state[f"{c}_{caso}"] for c in CAMPI))
