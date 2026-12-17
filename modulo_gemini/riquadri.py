"""Disegno dei riquadri numerati sui danni trovati nella foto."""


def convertiInPixel(riquadro, larghezza, altezza):
    #Converte un riquadro di Gemini (scala 0-1000) in pixel della foto.
    ymin, xmin, ymax, xmax = riquadro

    # Proporzione: valore / 1000 = pixel / dimensione della foto.
    # Le x si calcolano sulla larghezza, le y sull'altezza.
    sinistra = int(xmin * larghezza / 1000)
    alto = int(ymin * altezza / 1000)
    destra = int(xmax * larghezza / 1000)
    basso = int(ymax * altezza / 1000)

    # l'ordine cambia, Pillow vuole prima la x e poi la y.
    return [sinistra, alto, destra, basso]