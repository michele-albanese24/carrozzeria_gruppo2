"""
prova_preventivo.py - Pagina di prova isolata per il modulo Preventivo e archivio.
Avvio dalla cartella principale: streamlit run prova_preventivo.py
"""

import streamlit as st

from analisi import Analisi
from modelli import Danno
from modulo_preventivo.archivio import Archivio
from modulo_preventivo.interfaccia_preventivo import (
    mostra_archivio,
    mostra_casi_simili,
    mostra_conferma_e_scarta,
    mostra_preventivo,
)
from modulo_preventivo.listino_tempario import ListinoTempario


def crea_danni_di_prova(listino_tempario: ListinoTempario) -> list[Danno]:
    """Crea alcuni danni finti (senza Gemini) e calcola i costi quando possibile."""
    danni = [
        Danno(
            parte="paraurti anteriore",
            tipo="graffio",
            gravita="lieve",
            riquadro=[100, 120, 300, 400],
            confidenza=92,
        ),
        Danno(
            parte="paraurti anteriore",
            tipo="ammaccatura",
            gravita="grave",
            riquadro=[400, 150, 700, 500],
            confidenza=85,
        ),
        Danno(
            parte="tetto",
            tipo="ammaccatura",
            gravita="grave",
            riquadro=[50, 200, 180, 600],
            confidenza=78,
        ),
    ]

    for danno in danni:
        danno.voceTempario = listino_tempario.trova_voce_tempario(
            danno.parte, danno.tipo, danno.gravita
        )
        if danno.gravita == "grave":
            danno.voceListino = listino_tempario.trova_voce_listino(danno.parte)

        if danno.isStimabile():
            danno.calcolaCosto(listino_tempario.tariffaOraria)

    return danni


def main() -> None:
    st.set_page_config(
        page_title="Prova Preventivo - CarrozzerIA",
        layout="wide",
    )
    st.title("Prova modulo Preventivo e archivio")
    st.caption(
        "Pagina di test con danni finti (senza Gemini) e dati di prova dai CSV."
    )

    listino_tempario = ListinoTempario()
    archivio = Archivio()

    danni = crea_danni_di_prova(listino_tempario)
    for danno in danni:
        casi_simili = archivio.cercaCasiSimili(
            danno.parte, danno.tipo, danno.gravita
        )
        danno.confrontaConCasiSimili(casi_simili)

    # i pulsanti Conferma e Scarta lavorano sull'analisi: qui ci metto i danni finti
    analisi = Analisi(listino_tempario, archivio)
    analisi.danniPerFoto = [danni]

    tab_preventivo, tab_archivio = st.tabs(["Preventivo", "Archivio"])

    with tab_preventivo:
        mostra_preventivo(
            danni, listino_tempario.tariffaOraria, listino_tempario.fonteTariffa
        )
        mostra_casi_simili(danni)
        mostra_conferma_e_scarta(danni, analisi)

    with tab_archivio:
        mostra_archivio(archivio)


if __name__ == "__main__":
    main()
