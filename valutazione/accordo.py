# confronta le annotazioni di due persone: kappa di Cohen e lista dei disaccordi.
# Si lancia dalla cartella principale del progetto:
#   python -m valutazione.accordo alessandro michele

import csv
import sys
from typing import get_args

import pandas as pd
from sklearn.metrics import cohen_kappa_score

from modelli import Gravita
from valutazione.metriche import CARTELLA, abbina, leggiAnnotazioni, salva

# per dire "è lo stesso danno" basta una sovrapposizione di 0,3:
# poi le etichette si confrontano a parte
SOGLIA_ACCORDO = 0.3
CAMPI = ["parte", "tipo", "gravita"]


def descrivi(danno):
    return ", ".join(danno[c] for c in CAMPI)


def confronta(primo, secondo, nome1, nome2):
    coppieTrovate, disaccordi, concordi = [], [], []
    solo1 = solo2 = 0
    # solo le foto che hanno annotato tutti e due
    for foto in sorted(set(primo) & set(secondo)):
        a, b = primo[foto], secondo[foto]
        coppie = abbina(a, b, SOGLIA_ACCORDO, stessoTipo=False)

        for i, j in coppie:
            coppieTrovate.append((a[i], b[j]))
            if all(a[i][c] == b[j][c] for c in CAMPI):
                # d'accordo: nel riquadro finale faccio la media dei due
                riquadro = [(x + y) // 2 for x, y in zip(a[i]["riquadro"], b[j]["riquadro"])]
                concordi.append([foto] + [a[i][c] for c in CAMPI] + riquadro)
            else:
                disaccordi.append({"foto": foto, "problema": "etichette diverse",
                                   nome1: descrivi(a[i]), nome2: descrivi(b[j])})

        # danni visti da uno solo dei due
        for i, danno in enumerate(a):
            if i not in [x for x, y in coppie]:
                solo1 += 1
                disaccordi.append({"foto": foto, "problema": f"solo {nome1}",
                                   nome1: descrivi(danno), nome2: ""})
        for j, danno in enumerate(b):
            if j not in [y for x, y in coppie]:
                solo2 += 1
                disaccordi.append({"foto": foto, "problema": f"solo {nome2}",
                                   nome1: "", nome2: descrivi(danno)})

    return coppieTrovate, disaccordi, concordi, solo1, solo2


def calcolaKappa(coppie, campo):
    primo = [a[campo] for a, b in coppie]
    secondo = [b[campo] for a, b in coppie]
    if campo == "gravita":
        # la gravità è ordinata: lieve-grave è un errore peggiore di lieve-moderato
        return cohen_kappa_score(primo, secondo, labels=list(get_args(Gravita)), weights="linear")
    return cohen_kappa_score(primo, secondo)


def scriviFinali(concordi):
    # parto dai danni su cui sono d'accordo; gli altri si aggiungono con annota.py
    file = CARTELLA / "annotazioni" / "finali.csv"
    if file.exists():
        print("\nfinali.csv esiste già: non lo tocco.")
        return
    with open(file, "w", newline="", encoding="utf-8") as f:
        scrittore = csv.writer(f, delimiter=";")
        scrittore.writerow(["foto"] + CAMPI + ["ymin", "xmin", "ymax", "xmax"])
        scrittore.writerows(concordi)
    print(f"\nHo creato finali.csv con i {len(concordi)} danni concordi.")


def main():
    if len(sys.argv) != 3:
        sys.exit("Scrivi i due annotatori, per esempio: python -m valutazione.accordo alessandro michele")
    nome1, nome2 = sys.argv[1], sys.argv[2]
    primo, secondo = leggiAnnotazioni(nome1), leggiAnnotazioni(nome2)
    if primo is None or secondo is None:
        sys.exit("Manca uno dei due file nella cartella valutazione/annotazioni.")

    coppie, disaccordi, concordi, solo1, solo2 = confronta(primo, secondo, nome1, nome2)
    print(f"Foto annotate da tutti e due: {len(set(primo) & set(secondo))}")
    if not coppie:
        sys.exit("Non c'è nessun danno segnato da tutti e due nello stesso punto.")

    tabella = pd.DataFrame([{
        "danni_in_comune": len(coppie),
        f"solo_{nome1}": solo1,
        f"solo_{nome2}": solo2,
        "kappa_parte": calcolaKappa(coppie, "parte"),
        "kappa_tipo": calcolaKappa(coppie, "tipo"),
        "kappa_gravita": calcolaKappa(coppie, "gravita"),
    }])
    salva(tabella, CARTELLA / "tabelle" / "accordo.csv")
    salva(pd.DataFrame(disaccordi, columns=["foto", "problema", nome1, nome2]),
          CARTELLA / "tabelle" / "disaccordi.csv", stampa=False)
    print(f"\nDisaccordi da risolvere insieme: {len(disaccordi)} (vedi tabelle/disaccordi.csv)")
    scriviFinali(concordi)


if __name__ == "__main__":
    main()
