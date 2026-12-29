"""
interfaccia_preventivo.py - Componenti Streamlit per mostrare il preventivo e i casi simili.
"""

from datetime import datetime
from typing import Optional

import streamlit as st

from modelli import Danno
from modulo_preventivo.archivio import Archivio, CasoConfermato


def _formatta_euro(valore: float) -> str:
    """Formatta un importo in euro con 2 decimali solo per la visualizzazione."""
    return f"{valore:.2f} €"


def calcola_totale_stimabile(danni: list[Danno]) -> float:
    """Somma il costo stimato dei soli danni stimabili (senza arrotondare)."""
    totale = 0.0
    for danno in danni:
        if danno.isStimabile() and danno.costoStimato is not None:
            totale += danno.costoStimato
    return totale


def _prepara_riga_preventivo(
    danno: Danno, tariffa_oraria: float, fonte_tariffa: str
) -> dict[str, str]:
    """Trasforma un Danno in una riga leggibile per la tabella del preventivo."""
    if danno.voceTempario is not None:
        ore_testo = f"{danno.voceTempario.ore:.1f} h"
        fonte_ore = danno.voceTempario.fonte
    else:
        ore_testo = "Non trovato"
        fonte_ore = "mancante"

    if danno.gravita != "grave":
        ricambio_testo = _formatta_euro(0.0)
        fonte_ricambio = "non richiesto"
    elif danno.voceListino is not None:
        ricambio_testo = _formatta_euro(danno.voceListino.prezzoRicambio)
        fonte_ricambio = danno.voceListino.fonte
    else:
        ricambio_testo = "Non trovato"
        fonte_ricambio = "mancante"

    if danno.isStimabile() and danno.costoStimato is not None:
        costo_testo = _formatta_euro(danno.costoStimato)
    else:
        costo_testo = "Non stimabile"

    fonti = (
        f"Tempario: {fonte_ore} | "
        f"Ricambio: {fonte_ricambio} | "
        f"Tariffa: {fonte_tariffa}"
    )

    return {
        "Parte": danno.parte,
        "Tipo": danno.tipo,
        "Gravità": danno.gravita,
        "Ricambio": ricambio_testo,
        "Ore": ore_testo,
        "Tariffa": f"{tariffa_oraria:.2f} €/h",
        "Costo stimato": costo_testo,
        "Fonti": fonti,
    }


def mostra_preventivo(
    danni: list[Danno], tariffa_oraria: float, fonte_tariffa: str
) -> float:
    """Mostra la tabella dei costi, il totale stimabile e gli avvisi necessari."""
    st.subheader("Preventivo indicativo")

    if not danni:
        st.info("Nessun danno da stimare.")
        return 0.0

    righe = [
        _prepara_riga_preventivo(danno, tariffa_oraria, fonte_tariffa)
        for danno in danni
    ]
    st.dataframe(righe, hide_index=True)

    non_stimabili = [d for d in danni if not d.isStimabile()]
    if non_stimabili:
        elenco = ", ".join(
            f"{d.parte} ({d.tipo}, {d.gravita})" for d in non_stimabili
        )
        st.warning(
            "Alcuni danni risultano **non stimabili** perché mancano nel listino "
            f"o nel tempario e sono stati esclusi dal totale: {elenco}."
        )

    totale = calcola_totale_stimabile(danni)
    col_totale, col_nota = st.columns([1, 2])
    with col_totale:
        st.metric("Totale stimabile", _formatta_euro(totale))
    with col_nota:
        st.info(
            "Preventivo indicativo: non sostituisce la valutazione di un "
            "perito o di un'officina."
        )

    return totale


def mostra_casi_simili(danni: list[Danno]) -> None:
    """Mostra per ogni danno il numero di casi simili, la media e la differenza."""
    st.subheader("Confronto con i casi simili")

    if not danni:
        st.info("Nessun danno da confrontare.")
        return

    righe = []
    for danno in danni:
        if danno.numeroCasiSimili == 0 or danno.mediaCasiSimili is None:
            media_testo = "Nessun caso simile in archivio"
            differenza_testo = "—"
        else:
            media_testo = _formatta_euro(danno.mediaCasiSimili)
            if danno.costoStimato is not None:
                differenza = danno.costoStimato - danno.mediaCasiSimili
                differenza_testo = f"{differenza:+.2f} €"
            else:
                differenza_testo = "Non stimabile"

        righe.append(
            {
                "Parte": danno.parte,
                "Tipo": danno.tipo,
                "Gravità": danno.gravita,
                "Casi simili": danno.numeroCasiSimili,
                "Media archivio": media_testo,
                "Differenza (stima - media)": differenza_testo,
            }
        )

    st.dataframe(righe, hide_index=True)


def _analizza_costo_inserito(testo: str) -> Optional[float]:
    """Converte il testo facoltativo in numero; None se lasciato vuoto."""
    testo_pulito = testo.strip()
    if not testo_pulito:
        return None
    try:
        return float(testo_pulito.replace(",", "."))
    except ValueError as errore:
        raise ValueError(
            "Inserisci un numero valido (es. 480 o 480,50)."
        ) from errore


def mostra_conferma_e_scarta(danni: list[Danno], archivio: Archivio) -> None:
    """Mostra il costo effettivo facoltativo e i pulsanti Conferma e Scarta."""
    st.subheader("Conferma o scarta l'analisi")

    if not danni:
        return

    st.caption(
        "Puoi inserire il costo effettivo sostenuto in officina (facoltativo, "
        "maggiore di zero) prima di confermare."
    )

    testi_costi: list[str] = []
    for indice, danno in enumerate(danni):
        etichetta = (
            f"Costo effettivo (€) — {danno.parte} "
            f"({danno.tipo}, {danno.gravita})"
        )
        valore = st.text_input(
            etichetta,
            key=f"costo_effettivo_{indice}",
            placeholder="Facoltativo, es. 480,00",
        )
        testi_costi.append(valore)

    col_conferma, col_scarta = st.columns(2)
    conferma_premuto = col_conferma.button(
        "Conferma e salva in archivio", type="primary"
    )
    scarta_premuto = col_scarta.button("Scarta")

    if conferma_premuto:
        for indice, danno in enumerate(danni):
            danno.costoEffettivo = None
            try:
                costo = _analizza_costo_inserito(testi_costi[indice])
            except ValueError as errore:
                st.error(f"Errore per {danno.parte}: {errore}")
                return

            if costo is not None and not danno.inserisciCostoEffettivo(costo):
                st.error(
                    f"Errore per {danno.parte}: il costo effettivo deve "
                    "essere maggiore di zero."
                )
                return

        data_iso = datetime.now().strftime("%Y-%m-%d %H:%M")
        for danno in danni:
            caso = CasoConfermato(
                data=data_iso,
                parte=danno.parte,
                tipo=danno.tipo,
                gravita=danno.gravita,
                confidenza=danno.confidenza,
                costoStimato=danno.costoStimato,
                costoEffettivo=danno.costoEffettivo,
            )
            archivio.salvaCaso(caso)

        st.session_state["messaggio_preventivo"] = (
            "success",
            f"Analisi confermata: salvati {len(danni)} casi in archivio.",
        )
        st.rerun()

    if scarta_premuto:
        st.session_state["messaggio_preventivo"] = (
            "info",
            "Analisi scartata: nessun caso è stato salvato in archivio.",
        )
        st.rerun()

    messaggio = st.session_state.pop("messaggio_preventivo", None)
    if messaggio is not None:
        tipo_msg, testo_msg = messaggio
        if tipo_msg == "success":
            st.success(testo_msg)
        else:
            st.info(testo_msg)


def mostra_archivio(archivio: Archivio) -> None:
    """Mostra l'elenco dei casi dal piu' recente ed elimina solo dopo conferma."""
    st.subheader("Archivio dei casi confermati")

    messaggio = st.session_state.pop("messaggio_archivio", None)
    if messaggio is not None:
        st.success(messaggio)

    casi = archivio.elencaCasi()
    if not casi:
        st.info("Nessun caso presente in archivio.")
        return

    righe = []
    for caso in casi:
        stimato = (
            _formatta_euro(caso.costoStimato)
            if caso.costoStimato is not None
            else "Non stimabile"
        )
        effettivo = (
            _formatta_euro(caso.costoEffettivo)
            if caso.costoEffettivo is not None
            else "—"
        )
        righe.append(
            {
                "ID": caso.id,
                "Data": caso.data,
                "Parte": caso.parte,
                "Tipo": caso.tipo,
                "Gravità": caso.gravita,
                "Confidenza": f"{caso.confidenza}%",
                "Costo stimato": stimato,
                "Costo effettivo": effettivo,
            }
        )

    st.dataframe(righe, hide_index=True)

    st.divider()
    st.markdown("**Elimina un caso dall'archivio**")
    etichette = {
        f"#{c.id} — {c.data} — {c.parte} ({c.tipo}, {c.gravita})": c
        for c in casi
    }
    scelta = st.selectbox(
        "Seleziona il caso da eliminare",
        options=list(etichette.keys()),
    )
    caso_selezionato = etichette[scelta]

    if st.button("Elimina caso selezionato"):
        st.session_state["conferma_elimina_id"] = caso_selezionato.id

    if st.session_state.get("conferma_elimina_id") == caso_selezionato.id:
        st.warning(
            f"Confermi di voler eliminare definitivamente il caso #{caso_selezionato.id} "
            f"({caso_selezionato.parte}, {caso_selezionato.tipo}, {caso_selezionato.gravita})?"
        )
        col_si, col_no = st.columns(2)
        if col_si.button("Sì, elimina definitivamente", type="primary"):
            archivio.eliminaCaso(caso_selezionato)
            st.session_state.pop("conferma_elimina_id", None)
            st.session_state["messaggio_archivio"] = (
                f"Caso #{caso_selezionato.id} eliminato dall'archivio."
            )
            st.rerun()
        if col_no.button("Annulla"):
            st.session_state.pop("conferma_elimina_id", None)
            st.rerun()
