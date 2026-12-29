# calcola le metriche e mette le tabelle nella relazione, al posto dei [DA COMPLETARE].
# Si lancia dalla cartella principale, dopo aver risolto i disaccordi:
#   python -m valutazione.completa_relazione
# Si può rilanciare quante volte si vuole: riscrive solo le tabelle.

import pandas as pd

from valutazione import metriche
from valutazione.metriche import CARTELLA

RELAZIONE = CARTELLA / "relazione_valutazione.md"
TABELLE = CARTELLA / "tabelle"


def leggi(file):
    return pd.read_csv(file, sep=";", decimal=",")


def numero(x):
    # 0.752 diventa "0,75"
    return "-" if pd.isna(x) else f"{x:.2f}".replace(".", ",")


def percento(x):
    return "-" if pd.isna(x) else f"{x * 100:.0f}%"


def tabella(intestazione, righe):
    # una tabella in Markdown
    testo = ["| " + " | ".join(intestazione) + " |", "|" + "---|" * len(intestazione)]
    testo += ["| " + " | ".join(str(v) for v in riga) + " |" for riga in righe]
    return "\n".join(testo)


def sostituisci(testo, nome, nuovo):
    # cambia solo quello che sta tra i due marcatori
    inizio, fine = f"<!-- inizio {nome} -->", f"<!-- fine {nome} -->"
    prima, resto = testo.split(inizio)
    dopo = resto.split(fine)[1]
    return prima + inizio + "\n" + nuovo + "\n" + fine + dopo


def tabellaKappa():
    r = leggi(TABELLE / "accordo.csv").iloc[0]
    righe = [["Danni segnati da entrambi", int(r["danni_in_comune"])]]
    for colonna in r.index:
        if colonna.startswith("solo_"):
            righe.append([f"Danni segnati solo da {colonna[5:]}", int(r[colonna])])
    righe += [
        ["Kappa sulla parte", numero(r["kappa_parte"])],
        ["Kappa sul tipo", numero(r["kappa_tipo"])],
        ["Kappa pesato sulla gravità", numero(r["kappa_gravita"])],
    ]
    return tabella(["Misura", "Valore"], righe)


def tabellaPrecisione(foto):
    p = leggi(TABELLE / "finali" / "precisione_richiamo.csv")
    principale = [[r.tipo, numero(r.precisione), numero(r.richiamo), numero(r.f1)]
                  for r in p[p.soglia == 0.5].itertuples()]
    errori = leggi(TABELLE / "finali" / "errori.csv")
    tutti = p[p.tipo == "tutti"].set_index("soglia")
    soglie = []
    for r in errori.itertuples():
        t = tutti.loc[r.soglia]
        soglie.append([numero(r.soglia), numero(t.precisione), numero(t.richiamo), numero(t.f1),
                       f"{r.allucinazioni} ({percento(r.quota_allucinazioni)})", r.tipo_sbagliato,
                       percento(r.parte_giusta), percento(r.gravita_giusta)])
    return "\n\n".join([
        f"Foto confrontate: {foto} su 70.",
        "Per tipo di danno, con soglia 0,5:",
        tabella(["Tipo", "Precisione", "Richiamo", "F1"], principale),
        "Confronto tra le due soglie (parte e gravità giuste sono contate sui danni giusti):",
        tabella(["Soglia IoU", "Precisione", "Richiamo", "F1", "Allucinazioni", "Tipo sbagliato",
                 "Parte giusta", "Gravità giusta"], soglie),
    ])


def tabellaConfidenza():
    c = leggi(TABELLE / "finali" / "confidenza.csv")
    righe = [[r.fascia, r.danni, f"{r.confidenza_media:.0f}", percento(r.quota_giusti)]
             for r in c.itertuples()]
    return tabella(["Confidenza dichiarata", "Danni", "Media", "Giusti (soglia 0,5)"], righe)


def main():
    finali = metriche.leggiAnnotazioni("finali")
    if finali is None:
        print("Manca annotazioni/finali.csv: lancia prima valutazione.accordo.")
        return

    metriche.main()   # ricalcolo, così le tabelle sono aggiornate

    testo = RELAZIONE.read_text(encoding="utf-8")
    if (TABELLE / "accordo.csv").exists():
        testo = sostituisci(testo, "kappa", tabellaKappa())
    else:
        print("\nManca tabelle/accordo.csv: la tabella del kappa resta vuota.")
    testo = sostituisci(testo, "precisione", tabellaPrecisione(len(finali)))
    testo = sostituisci(testo, "confidenza", tabellaConfidenza())
    RELAZIONE.write_text(testo, encoding="utf-8")

    print("\nRelazione completata.")
    if len(finali) < 70:
        print(f"ATTENZIONE: in finali.csv ci sono solo {len(finali)} foto su 70. "
              "Risolvete tutti i disaccordi e rilancia.")


if __name__ == "__main__":
    main()
