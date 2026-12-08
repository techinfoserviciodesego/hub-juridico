"""Consulta de clientes: buscador tipo Google y, al elegir un cliente, su tarjeta con el semáforo.

Solo lectura. Lo usan las sucursales (piloto: Hermosillo) antes de dar un servicio.
"""

from __future__ import annotations

import pandas as pd
import streamlit as st

from hub.datos import reglas, transformacion as tf
from hub.ui.comun import _secreto, datos, fondo_aurora, kpis, pista_y_fuente, sin_markdown

d = datos()
SUCURSAL = _secreto("SUCURSAL")  # vacío = todas

ETIQUETA_APARTADO = {"vigente": "Cobranza vigente", "juridico": "Cobranza jurídica"}


def pesos(x: float) -> str:
    return f"${x:,.2f}"


@st.cache_data
def _sugerencias(actualizado) -> dict[str, str]:
    """Texto que se ve en la lista → llave del cliente. `actualizado` solo es la llave de la caché."""
    c = datos().clientes
    return {
        f"{n} · {', '.join(cs[:2])}" if cs else n: llave
        for n, cs, llave in zip(c["cliente"], c["claves"], c["llave"])
    }


def _elegido() -> None:
    v = st.session_state.get("busca")
    if v:
        st.session_state["consulta"] = v
    st.session_state["busca"] = None


sugerencias = _sugerencias(d.actualizado)

with st.container(key="hero"):
    fondo_aurora()
    with st.container(key="centro"):
        st.title("Consulta de clientes")
        st.caption("Antes de dar un servicio, revisa si el cliente tiene adeudo en cobranza o un caso en Jurídico.")
        with st.container(key="inicio-form"):
            st.selectbox(
                "Cliente", list(sugerencias), index=None, key="busca", accept_new_options=True,
                placeholder="Escribe el nombre o la clave del cliente", label_visibility="collapsed",
                on_change=_elegido, width="stretch",
            )
        st.caption("Las coincidencias aparecen al escribir · Enter busca lo escrito")


def tarjeta(cli: pd.Series) -> None:
    color, mensaje = cli["semaforo"], cli["mensaje"]
    regs = d.registros[d.registros["llave"] == cli["llave"]]
    with st.container(key="detalle"):
        with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
            st.subheader(sin_markdown(cli["cliente"]))
            st.badge(reglas.TITULO[color], color=reglas.COLOR[color], icon=reglas.ICONO[color])
        if cli["claves"] or cli["sucursales"]:
            st.caption(" · ".join(x for x in (", ".join(cli["claves"]), ", ".join(cli["sucursales"])) if x))
        getattr(st, {"verde": "success", "amarillo": "warning", "rojo": "error"}[color])(mensaje)

        izq, der = st.columns(2, gap="large")
        for col, apartado in ((izq, "vigente"), (der, "juridico")):
            sub = regs[regs["apartado"] == apartado]
            with col:
                st.markdown(f"**{ETIQUETA_APARTADO[apartado]}**")
                if sub.empty:
                    st.caption("Sin registros.")
                    continue
                st.metric("Saldo", pesos(sub["saldo"].sum()))
                if apartado == "vigente":
                    st.markdown(f"Prioridad: **{sin_markdown(', '.join(sorted(set(sub['etapa']) - {''})) or '—')}**  \n"
                                f"Estado: **{sin_markdown(', '.join(sorted(set(sub['estado']) - {''})) or '—')}**")
                else:
                    st.markdown(f"Estatus: **{sin_markdown(', '.join(sorted(set(sub['etapa']) - {''})) or '—')}**  \n"
                                f"Documentos: **{len(sub)}**")
        with st.expander("Ver registros", icon=":material/list:"):
            st.dataframe(
                pd.DataFrame({
                    "Apartado": regs["apartado"].map(ETIQUETA_APARTADO),
                    "Clave": regs["clave"],
                    "Etapa": regs["etapa"].where(regs["etapa"] != "", "—"),
                    "Vencimiento": regs["vencimiento"],
                    "Saldo": regs["saldo"],
                    "Notion": regs["url"],
                }),
                hide_index=True, width="stretch",
                column_config={
                    "Vencimiento": st.column_config.DateColumn(format="DD/MM/YYYY"),
                    "Saldo": st.column_config.NumberColumn(format="dollar"),
                    "Notion": st.column_config.LinkColumn("Notion", display_text="Abrir ↗"),
                },
            )


consulta = st.session_state.get("consulta")
if consulta:
    if consulta in sugerencias:
        elegidos = d.clientes[d.clientes["llave"] == sugerencias[consulta]]
    else:
        elegidos = tf.buscar(d.clientes, consulta)
    with st.container(horizontal=True, vertical_alignment="center"):
        st.markdown(f"Resultado para **{sin_markdown(consulta)}**")
        if st.button("Limpiar", icon=":material/close:", type="tertiary"):
            st.session_state.pop("consulta", None)
            st.rerun()
    if elegidos.empty:
        color, mensaje = reglas.SIN_ADEUDO
        st.success(f"**{reglas.TITULO[color]}.** {mensaje}", icon=reglas.ICONO[color])
        st.caption("Si el nombre está escrito distinto en Notion, prueba con una parte del nombre o con la clave.")
    else:
        if len(elegidos) > 1:
            st.caption(f"{len(elegidos)} clientes coinciden. Del de mayor saldo al de menor.")
        for _, cli in elegidos.head(5).iterrows():
            tarjeta(cli)
        if len(elegidos) > 5:
            st.caption("Hay más coincidencias: escribe más letras del nombre para encontrarlo.")

# ---------------------------------------------------------------------------
# Lista corta de la sucursal
# ---------------------------------------------------------------------------
lista = tf.de_sucursal(d.clientes, SUCURSAL)
st.subheader(f"Clientes con adeudo · {SUCURSAL}" if SUCURSAL else "Clientes con adeudo")
kpis([
    ("Clientes", len(lista)),
    ("En Jurídico", int(lista["apartados"].map(lambda a: "juridico" in a).sum())),
    ("Requieren autorización", int((lista["semaforo"] == reglas.ROJO).sum())),
])
st.dataframe(
    pd.DataFrame({
        "Cliente": lista["cliente"],
        "Apartado": lista["apartados"].map(lambda a: " y ".join(ETIQUETA_APARTADO[x] for x in a)),
        "Saldo": lista["saldo_total"],
        "Servicio": lista["semaforo"].map(lambda c: {"verde": "🟢", "amarillo": "🟡", "rojo": "🔴"}[c] + " " + reglas.TITULO[c]),
    }),
    hide_index=True, width="stretch",
    column_config={"Saldo": st.column_config.NumberColumn(format="dollar")},
)
pista = None
if SUCURSAL and not (d.registros.loc[d.registros["apartado"] == "vigente", "sucursal"] != "").any():
    pista = ("La cobranza vigente todavía no tiene sucursal en Notion: por ahora esta lista solo muestra "
             "la cobranza jurídica. El buscador sí encuentra a todos.")
pista_y_fuente(pista, "cobranza")
