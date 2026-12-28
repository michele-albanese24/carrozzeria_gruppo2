"""Disegno dei riquadri numerati sui danni trovati nella foto."""
from PIL import ImageDraw

def convertiInPixel(riquadro, larghezza, altezza):
    #Converte un riquadro di Gemini (scala 0-1000) in pixel della foto.
    ymin, xmin, ymax, xmax = riquadro

    # se Gemini scambia gli angoli li rimetto in ordine, altrimenti Pillow dà errore
    ymin, ymax = min(ymin, ymax), max(ymin, ymax)
    xmin, xmax = min(xmin, xmax), max(xmin, xmax)

    # Proporzione: valore / 1000 = pixel / dimensione della foto.
    # Le x si calcolano sulla larghezza, le y sull'altezza.
    sinistra = int(xmin * larghezza / 1000)
    alto = int(ymin * altezza / 1000)
    destra = int(xmax * larghezza / 1000)
    basso = int(ymax * altezza / 1000)

    # l'ordine cambia, Pillow vuole prima la x e poi la y.
    return [sinistra, alto, destra, basso]

def disegnaRiquadri(immagine, danni, primoNumero=1):
    # lavoro su una copia, così la foto originale resta pulita
    copia = immagine.copy()
    disegno = ImageDraw.Draw(copia)
    numero = primoNumero

    for danno in danni:
        rettangolo = convertiInPixel(danno.riquadro, copia.width, copia.height)
        sinistra, alto = rettangolo[0], rettangolo[1]

        disegno.rectangle(rettangolo, outline="red", width=4)
        # quadratino pieno nell'angolo, con dentro il numero del danno
        disegno.rectangle([sinistra, alto, sinistra + 40, alto + 40], fill="red")
        disegno.text((sinistra + 20, alto + 20), str(numero), fill="white", font_size=28, anchor="mm")
        numero = numero + 1

    return copia