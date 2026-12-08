"""Consulta de clientes: buscador, filtros, tabla y panel lateral del cliente (como Prospección del HUB de servicios).

Solo lectura. Lo usan las sucursales (piloto: Hermosillo) antes de dar un servicio.
"""

from __future__ import annotations

import html

import pandas as pd
import streamlit as st

from hub.datos import reglas, transformacion as tf
from hub.ui.comun import _secreto, datos, encabezado, kpis, pista_y_fuente, sin_markdown

d = datos()
cl = d.clientes

ETIQUETA_APARTADO = {"vigente": "Cobranza vigente", "juridico": "Cobranza jurídica"}
SEMAFOROS = [reglas.ROJO, reglas.AMARILLO, reglas.VERDE]
PUNTO = {reglas.VERDE: "🟢", reglas.AMARILLO: "🟡", reglas.ROJO: "🔴"}
ALTO_TABLA = 480  # ≈ 11 filas; con más, la tabla se desplaza por dentro


def pesos(x: float) -> str:
    return f"${x:,.2f}"


def semaforo_txt(c: str) -> str:
    return f"{PUNTO[c]} {reglas.TITULO[c]}"


encabezado(
    "Consulta de clientes",
    "Antes de dar un servicio, revisa si el cliente tiene adeudo en cobranza o un caso en Jurídico.",
    d,
)

# ---------------------------------------------------------------------------
# Filtros (propuesta: pocos y a la vista)
# ---------------------------------------------------------------------------


@st.cache_data
def _sugerencias(actualizado) -> dict[str, str]:
    """Texto de la lista → llave del cliente. `actualizado` solo es la llave de la caché."""
    c = datos().clientes
    return {f"{n} · {', '.join(cs[:2])}" if cs else n: llave for n, cs, llave in zip(c["cliente"], c["claves"], c["llave"])}


sugerencias = _sugerencias(d.actualizado)
sucursales = sorted({s for xs in cl["sucursales"] for s in xs})
estatus_j = sorted({e for xs in cl["estatus_juridico"] for e in xs})
if "f_sucursal" not in st.session_state:  # la sucursal del secreto es el valor inicial
    st.session_state["f_sucursal"] = [s for s in sucursales if tf.normalizar(s) == tf.normalizar(_secreto("SUCURSAL"))]

panel = st.container(key="filtros")
c1, c2, c3 = panel.columns([1.8, 1.2, 1.4])
elegido = c1.selectbox(
    "Cliente", list(sugerencias), index=None, accept_new_options=True, placeholder="Nombre o clave", key="f_cliente",
    help="Escribe y elige una sugerencia para abrirlo a la derecha, o Enter para filtrar la tabla por ese texto.",
)
suc_sel = c2.multiselect("Sucursal", sucursales, placeholder="Todas", key="f_sucursal")
est_sel = c3.multiselect("Estatus jurídico", estatus_j, placeholder="Todos", key="f_estatus")
fila = panel.container(horizontal=True, vertical_alignment="bottom", gap="medium")
apa_sel = fila.pills("Apartado", list(ETIQUETA_APARTADO), selection_mode="multi", key="f_apartado",
                     format_func=ETIQUETA_APARTADO.get)
sem_sel = fila.pills("Servicio", SEMAFOROS, selection_mode="multi", key="f_semaforo", format_func=semaforo_txt)

m = pd.Series(True, index=cl.index)
if elegido and elegido not in sugerencias:  # texto libre: filtra la tabla
    m &= cl.index.isin(tf.buscar(cl, elegido, limite=len(cl)).index)
if suc_sel:
    sel = {tf.normalizar(s) for s in suc_sel}
    m &= cl["sucursales"].map(lambda xs: any(tf.normalizar(x) in sel for x in xs))
if est_sel:
    m &= cl["estatus_juridico"].map(lambda xs: bool(set(est_sel) & set(xs)))
if apa_sel:
    m &= cl["apartados"].map(lambda xs: bool(set(apa_sel) & set(xs)))
if sem_sel:
    m &= cl["semaforo"].isin(sem_sel)
f = cl[m].reset_index(drop=True)

activos = {
    "Cliente": [elegido.split(" · ")[0]] if elegido else [],
    "Sucursal": suc_sel, "Estatus jurídico": est_sel,
    "Apartado": [ETIQUETA_APARTADO[a] for a in apa_sel], "Servicio": [reglas.TITULO[s] for s in sem_sel],
}
activos = {k: v for k, v in activos.items() if v}


def _limpiar() -> None:
    for k in ("f_cliente", "f_estatus", "f_apartado", "f_semaforo"):
        st.session_state.pop(k, None)
    st.session_state["f_sucursal"] = []


if activos:
    chips = "".join(f'<span class="chip-filtro"><b>{html.escape(k)}</b> {html.escape(", ".join(v))}</span>'
                    for k, v in activos.items())
    with panel.container(horizontal=True, vertical_alignment="center", gap="small", key="f_activos"):
        st.html(f'<div class="chips-filtro" role="status">{chips}</div>')
        st.button("Limpiar filtros", type="tertiary", icon=":material/filter_alt_off:", on_click=_limpiar)

kpis([
    ("Clientes", len(f)),
    ("En Jurídico", int(f["apartados"].map(lambda a: "juridico" in a).sum())),
    ("Requieren autorización", int((f["semaforo"] == reglas.ROJO).sum())),
    ("Saldo total", pesos(f["saldo_total"].sum())),
])

# ---------------------------------------------------------------------------
# Clientes abiertos en el panel (pestañas)
# ---------------------------------------------------------------------------
abiertos: list[str] = st.session_state.setdefault("abiertos", [])


def abrir(llave: str) -> None:
    if llave not in abiertos:
        abiertos.append(llave)
    st.session_state["activo"] = llave


def cerrar(llave: str) -> None:
    if llave in abiertos:
        abiertos.remove(llave)
    if st.session_state.get("activo") == llave:
        st.session_state["activo"] = abiertos[-1] if abiertos else None


# Elegir una sugerencia del buscador abre al cliente (una vez por elección).
if elegido in sugerencias and st.session_state.get("_ultimo_elegido") != elegido:
    abrir(sugerencias[elegido])
st.session_state["_ultimo_elegido"] = elegido

izq, der = st.columns([1.5, 1], gap="medium")

with izq:
    tabla = pd.DataFrame({
        " ": f["semaforo"].map(PUNTO),
        "Cliente": f["cliente"],
        "Apartado": f["apartados"].map(lambda a: "Vigente y Jurídica" if len(a) == 2 else
                                       {"vigente": "Vigente", "juridico": "Jurídica"}[a[0]]),
        "Etapa": [", ".join(p + j) or "—" for p, j in zip(f["prioridades"], f["estatus_juridico"])],
        "Saldo": f["saldo_total"],
    })
    # La llave cambia con los filtros: así la selección no apunta a filas de otra tabla.
    firma = abs(hash(tuple(sorted((k, tuple(v)) for k, v in activos.items()))))
    evento = st.dataframe(
        tabla, hide_index=True, width="stretch", key=f"tabla_{firma}",
        height=min(ALTO_TABLA, 42 + 36 * max(len(tabla), 1)),
        on_select="rerun", selection_mode="multi-row",
        column_config={
            " ": st.column_config.TextColumn(" ", width=34, help="🔴 Requiere autorización · 🟡 Servicio con condiciones · 🟢 Puede darse servicio"),
            "Cliente": st.column_config.TextColumn(width="medium"),
            "Etapa": st.column_config.TextColumn(help="Prioridad de cobranza vigente y/o Estatus jurídico."),
            "Saldo": st.column_config.NumberColumn(format="dollar"),
        },
    )
    # Solo cuenta lo recién marcado: así, cerrar una pestaña no la vuelve a abrir.
    marcadas = {f["llave"].iat[i] for i in evento.selection.rows if i < len(f)}
    for llave in marcadas - st.session_state.get("_marcadas", set()):
        abrir(llave)
    st.session_state["_marcadas"] = marcadas
    pista = None if abiertos else ":material/touch_app: Selecciona uno o varios clientes para ver su detalle a la derecha."
    if suc_sel and not (d.registros.loc[d.registros["apartado"] == "vigente", "sucursal"] != "").any():
        pista = (pista + " " if pista else "") + ("La cobranza vigente aún no tiene sucursal en Notion: "
                                                  "con el filtro de sucursal solo salen casos de Jurídico.")
    pista_y_fuente(pista, "cobranza")


def detalle(cli: pd.Series) -> None:
    color = cli["semaforo"]
    regs = d.registros[d.registros["llave"] == cli["llave"]]
    with st.container(horizontal=True, vertical_alignment="center", horizontal_alignment="distribute"):
        st.subheader(sin_markdown(cli["cliente"]))
        st.badge(reglas.TITULO[color], color=reglas.COLOR[color], icon=reglas.ICONO[color])
    extra = " · ".join(x for x in (", ".join(cli["claves"]), ", ".join(cli["sucursales"])) if x)
    if extra:
        st.caption(sin_markdown(extra))
    getattr(st, {"verde": "success", "amarillo": "warning", "rojo": "error"}[color])(cli["mensaje"])
    for apartado in ("vigente", "juridico"):
        sub = regs[regs["apartado"] == apartado]
        st.markdown(f"**{ETIQUETA_APARTADO[apartado]}**")
        if sub.empty:
            st.caption("Sin registros.")
            continue
        a, b = st.columns(2)
        a.metric("Saldo", pesos(sub["saldo"].sum()))
        if apartado == "vigente":
            b.metric("Prioridad", ", ".join(sorted(set(sub["etapa"]) - {""})) or "—")
            st.caption("Estado: " + sin_markdown(", ".join(sorted(set(sub["estado"]) - {""})) or "—"))
        else:
            b.metric("Documentos", len(sub))
            st.caption("Estatus: " + sin_markdown(", ".join(sorted(set(sub["etapa"]) - {""})) or "—"))
    with st.expander("Ver registros", icon=":material/list:"):
        st.dataframe(
            pd.DataFrame({
                "Apartado": regs["apartado"].map(ETIQUETA_APARTADO), "Clave": regs["clave"],
                "Etapa": regs["etapa"].where(regs["etapa"] != "", "—"), "Vencimiento": regs["vencimiento"],
                "Saldo": regs["saldo"], "Notion": regs["url"],
            }),
            hide_index=True, width="stretch",
            column_config={
                "Vencimiento": st.column_config.DateColumn(format="DD/MM/YYYY"),
                "Saldo": st.column_config.NumberColumn(format="dollar"),
                "Notion": st.column_config.LinkColumn("Notion", display_text="Abrir ↗"),
            },
        )


with der:
    llaves = set(cl["llave"])
    vivos = [k for k in abiertos if k in llaves]
    if not vivos:
        st.container(key="panel-vacio")  # el CSS esconde la columna y la tabla usa todo el ancho
    else:
        activo = st.session_state.get("activo")
        if activo not in vivos:
            activo = st.session_state["activo"] = vivos[-1]
        with st.container(key="panel-cliente"):
            with st.container(key="pestanas", horizontal=True, gap=None):
                for i, k in enumerate(vivos):
                    nombre = cl.loc[cl["llave"] == k, "cliente"].iat[0]
                    corto = nombre if len(nombre) <= 22 else nombre[:20] + "…"
                    with st.container(key=f"pestana_{'on' if k == activo else 'off'}_{i}", horizontal=True, gap=None):
                        if st.button(corto, key=f"ver_{i}", type="tertiary", help=nombre):
                            st.session_state["activo"] = k
                            st.rerun()
                        if st.button("✕", key=f"quitar_{i}", type="tertiary", help=f"Cerrar {nombre}"):
                            cerrar(k)
                            st.rerun()
            detalle(cl[cl["llave"] == activo].iloc[0])
