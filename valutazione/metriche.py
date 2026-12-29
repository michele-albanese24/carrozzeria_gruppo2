# confronta le risposte di Gemini con le annotazioni fatte a mano.
# Si lancia dalla cartella principale del progetto:
#   python -m valutazione.metriche            usa annotazioni/finali.csv
#   python -m valutazione.metriche michele    usa annotazioni/michele.csv
# Le tabelle finiscono nella cartella valutazione/tabelle.

import csv
import json
import sys
from itertools import combinations
from pathlib import Path
from typing import get_args

import pandas as pd

from modelli import Tipo

CARTELLA = Path(__file__).parent
# 0,5 è la soglia principale; 0,3 per i danni sottili (scelte prima di vedere i risultati)
SOGLIE = [0.5, 0.3]


def area(r):
    # r è [ymin, xmin, ymax, xmax]
    return (r[2] - r[0]) * (r[3] - r[1])


def calcolaIoU(a, b):
    # parte in comune divisa per la superficie totale coperta dai due riquadri
    alto = max(0, min(a[2], b[2]) - max(a[0], b[0]))
    largo = max(0, min(a[3], b[3]) - max(a[1], b[1]))
    comune = alto * largo
    unione = area(a) + area(b) - comune
    if unione <= 0:
        return 0
    return comune / unione


def abbina(previsti, veri, soglia, stessoTipo=True):
    # restituisce le coppie (posizione in previsti, posizione in veri).
    # Si parte dai danni più sicuri, e ogni danno vero si può usare una volta sola
    ordine = sorted(range(len(previsti)), key=lambda i: -previsti[i].get("confidenza", 0))
    liberi = list(range(len(veri)))
    coppie = []
    for i in ordine:
        previsto = previsti[i]
        candidati = [j for j in liberi if not stessoTipo or veri[j]["tipo"] == previsto["tipo"]]
        if not candidati:
            continue
        migliore = max(candidati, key=lambda j: calcolaIoU(previsto["riquadro"], veri[j]["riquadro"]))
        if calcolaIoU(previsto["riquadro"], veri[migliore]["riquadro"]) >= soglia:
            coppie.append((i, migliore))
            liberi.remove(migliore)
    return coppie


def leggiAnnotazioni(nome):
    # un dizionario: per ogni foto, la lista dei danni segnati a mano
    file = CARTELLA / "annotazioni" / f"{nome}.csv"
    if not file.exists():
        return None
    danni = {}
    with open(file, encoding="utf-8") as f:
        for riga in csv.DictReader(f, delimiter=";"):
            danni.setdefault(riga["foto"], []).append({
                "parte": riga["parte"],
                "tipo": riga["tipo"],
                "gravita": riga["gravita"],
                "riquadro": [int(riga[c]) for c in ("ymin", "xmin", "ymax", "xmax")],
            })
    return danni


def leggiRisposte():
    # per ogni foto, le liste dei danni delle tre prove
    with open(CARTELLA / "foto_scelte.csv", encoding="utf-8") as f:
        nomi = [riga["foto"] for riga in csv.DictReader(f, delimiter=";")]
    risposte = {}
    for nome in nomi:
        prove = []
        for file in sorted((CARTELLA / "risultati").glob(f"{nome[:-4]}_*.json")):
            ultima = json.loads(file.read_text(encoding="utf-8"))["chiamate"][-1]
            # se anche il secondo tentativo è sbagliato, l'app non mostra danni
            danni = json.loads(ultima["risposta"])["danni"] if ultima["formato_valido"] else []
            prove.append(danni)
        if prove:
            risposte[nome] = prove
    return risposte


def concordanza(a, b):
    # quanto si somigliano due prove della stessa foto: 1 uguali, 0 niente in comune
    if not a and not b:
        return 1.0
    return 2 * len(abbina(a, b, 0.5)) / (len(a) + len(b))


def tabellaVariabilita(risposte):
    righe = []
    for foto, prove in risposte.items():
        valori = [concordanza(a, b) for a, b in combinations(prove, 2)]
        etichette = [sorted((d["parte"], d["tipo"], d["gravita"]) for d in p) for p in prove]
        righe.append({
            "foto": foto,
            "danni_per_prova": " ".join(str(len(p)) for p in prove),
            "concordanza": sum(valori) / len(valori) if valori else None,
            "stesse_etichette": all(e == etichette[0] for e in etichette),
        })
    return pd.DataFrame(righe)


def tabellaPrecisione(risposte, veri):
    # sommo giusti, sbagliati e mancati di tutte le foto e di tutte le prove
    righe = []
    for soglia in SOGLIE:
        for tipo in list(get_args(Tipo)) + ["tutti"]:
            tp = fp = fn = 0
            for foto, annotati in veri.items():
                v = [d for d in annotati if tipo in ("tutti", d["tipo"])]
                for prova in risposte[foto]:
                    p = [d for d in prova if tipo in ("tutti", d["tipo"])]
                    giusti = len(abbina(p, v, soglia))
                    tp += giusti
                    fp += len(p) - giusti
                    fn += len(v) - giusti
            righe.append({
                "soglia": soglia,
                "tipo": tipo,
                "giusti": tp,
                "in_piu": fp,
                "mancati": fn,
                "precisione": tp / (tp + fp) if tp + fp else None,
                "richiamo": tp / (tp + fn) if tp + fn else None,
                "f1": 2 * tp / (2 * tp + fp + fn) if tp + fp + fn else None,
            })
    return pd.DataFrame(righe)


def tabellaErrori(risposte, veri):
    righe = []
    for soglia in SOGLIE:
        segnalati = giusti = tipoSbagliato = allucinazioni = parte = gravita = 0
        for foto, v in veri.items():
            for p in risposte[foto]:
                coppie = abbina(p, v, soglia)
                segnalati += len(p)
                giusti += len(coppie)
                parte += sum(p[i]["parte"] == v[j]["parte"] for i, j in coppie)
                gravita += sum(p[i]["gravita"] == v[j]["gravita"] for i, j in coppie)

                # tra quelli rimasti: c'è un danno vero in quel punto ma di un altro tipo?
                usatiP = [i for i, j in coppie]
                usatiV = [j for i, j in coppie]
                restoP = [d for i, d in enumerate(p) if i not in usatiP]
                restoV = [d for j, d in enumerate(v) if j not in usatiV]
                altroTipo = len(abbina(restoP, restoV, soglia, stessoTipo=False))
                tipoSbagliato += altroTipo
                # se lì non c'è nessun danno, Gemini se l'è inventato
                allucinazioni += len(restoP) - altroTipo
        righe.append({
            "soglia": soglia,
            "segnalati": segnalati,
            "giusti": giusti,
            "tipo_sbagliato": tipoSbagliato,
            "allucinazioni": allucinazioni,
            "quota_allucinazioni": allucinazioni / segnalati if segnalati else None,
            "parte_giusta": parte / giusti if giusti else None,
            "gravita_giusta": gravita / giusti if giusti else None,
        })
    return pd.DataFrame(righe)


def tabellaConfidenza(risposte, veri):
    # per ogni danno segnalato: quanto si diceva sicuro, e se aveva ragione (soglia 0,5)
    danni = []
    for foto, v in veri.items():
        for p in risposte[foto]:
            giusti = [i for i, j in abbina(p, v, 0.5)]
            for i, d in enumerate(p):
                danni.append({"confidenza": d["confidenza"], "giusto": i in giusti})
    tabella = pd.DataFrame(danni, columns=["confidenza", "giusto"])
    tabella["fascia"] = pd.cut(tabella["confidenza"], bins=[-1, 49, 69, 79, 89, 100],
                               labels=["0-49", "50-69", "70-79", "80-89", "90-100"])
    return tabella.groupby("fascia", observed=True).agg(
        danni=("giusto", "size"),
        confidenza_media=("confidenza", "mean"),
        quota_giusti=("giusto", "mean"),
    ).reset_index()


def salva(tabella, file, stampa=True):
    file.parent.mkdir(parents=True, exist_ok=True)
    # punto e virgola e virgola decimale, così si apre bene con Excel in italiano
    tabella.round(3).to_csv(file, sep=";", decimal=",", index=False)
    if stampa:
        print(f"\n{file.stem.upper()}")
        print(tabella.round(3).to_string(index=False))


def main():
    riferimento = sys.argv[1] if len(sys.argv) > 1 else "finali"
    tabelle = CARTELLA / "tabelle"
    risposte = leggiRisposte()

    # la variabilità non ha bisogno delle annotazioni
    variabilita = tabellaVariabilita(risposte)
    salva(variabilita, tabelle / "variabilita.csv", stampa=False)
    print(f"Foto analizzate: {len(risposte)}")
    print(f"Concordanza media tra le prove: {variabilita['concordanza'].mean():.3f}")
    print(f"Foto con le stesse parti, tipi e gravità in tutte le prove: {variabilita['stesse_etichette'].sum()}")

    annotazioni = leggiAnnotazioni(riferimento)
    if annotazioni is None:
        print(f"\nManca annotazioni/{riferimento}.csv: per ora ho calcolato solo la variabilità.")
        return

    # considero solo le foto già annotate
    veri = {foto: danni for foto, danni in annotazioni.items() if foto in risposte}
    print(f"\nConfronto con {riferimento}.csv: foto annotate {len(veri)} su {len(risposte)}")
    if not veri:
        return

    salva(tabellaPrecisione(risposte, veri), tabelle / riferimento / "precisione_richiamo.csv")
    salva(tabellaErrori(risposte, veri), tabelle / riferimento / "errori.csv")
    salva(tabellaConfidenza(risposte, veri), tabelle / riferimento / "confidenza.csv")


if __name__ == "__main__":
    main()
