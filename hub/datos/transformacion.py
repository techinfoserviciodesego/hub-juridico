"""Páginas de Notion → una sola tabla de registros de cobranza (vigente + jurídica) y vista por cliente."""

from __future__ import annotations

import re
import unicodedata

import pandas as pd

from . import reglas
from .notion import propiedades

# Nombres de campo ya recortados (notion.propiedades quita los espacios de ' Saldo Total ').
CAMPOS_VIGENTE = {
    "clave": "Título", "cliente": "Cliente", "saldo": "Saldo Total", "etapa": "Prioridad",
    "estado": "Estado", "morosidad": "Estatus morosidad", "vencimiento": "Vencimiento",
    "sucursal": "Sucursal",  # todavía no existe: llegará con la carga semanal de antigüedad de saldos
}
CAMPOS_JURIDICO = {
    "clave": "Clave", "cliente": "Cliente", "saldo": "Saldo Total", "etapa": "Estatus",
    "vencimiento": "Fecha de Vencimiento", "sucursal": "Zona",
}
# Solo se muestra la cobranza vigente que sigue en el último archivo semanal.
MOROSIDAD_VISIBLE = "Vigente"

COLUMNAS = ["apartado", "cliente", "llave", "clave", "saldo", "etapa", "estado", "vencimiento",
            "sucursal", "url", "semaforo", "mensaje"]


def normalizar(texto) -> str:
    """Minúsculas, sin acentos ni signos: así 'Clínica Veterinaria S.A.' = 'clinica veterinaria s a'."""
    if not texto or not isinstance(texto, str):
        return ""
    texto = unicodedata.normalize("NFKD", texto)
    texto = "".join(ch for ch in texto if not unicodedata.combining(ch)).lower()
    return " ".join(re.sub(r"[^a-z0-9]+", " ", texto).split())


def _fila(pagina: dict, campos: dict, apartado: str) -> dict | None:
    p = propiedades(pagina)
    cliente = (p.get(campos["cliente"]) or p.get(campos["clave"]) or "").strip()
    if not cliente:
        return None
    etapa, estado = p.get(campos["etapa"]), p.get(campos.get("estado", ""))
    color, mensaje = reglas.regla(apartado, etapa, estado)
    return {
        "apartado": apartado,
        "cliente": cliente,
        "llave": normalizar(cliente),
        "clave": p.get(campos["clave"]) or "",
        "saldo": float(p.get(campos["saldo"]) or 0),
        "etapa": etapa or "",
        "estado": estado or "",
        "vencimiento": p.get(campos["vencimiento"]),
        "sucursal": p.get(campos["sucursal"]) or "",
        "url": pagina.get("url"),
        "semaforo": color,
        "mensaje": mensaje,
    }


def registros_df(vigente: list[dict], juridico: list[dict]) -> pd.DataFrame:
    filas = []
    for pg in vigente:
        if propiedades(pg).get(CAMPOS_VIGENTE["morosidad"]) != MOROSIDAD_VISIBLE:
            continue
        if (f := _fila(pg, CAMPOS_VIGENTE, "vigente")) is not None:
            filas.append(f)
    for pg in juridico:
        if (f := _fila(pg, CAMPOS_JURIDICO, "juridico")) is not None:
            filas.append(f)
    df = pd.DataFrame(filas, columns=COLUMNAS)
    df["vencimiento"] = pd.to_datetime(df["vencimiento"], errors="coerce")
    df["saldo"] = df["saldo"].astype(float)
    return df


def _nombre(nombres: pd.Series) -> str:
    """El nombre más repetido; si empatan, el que no está todo en mayúsculas (se lee mejor)."""
    cuenta = nombres.value_counts()
    return min(cuenta.index, key=lambda n: (-cuenta[n], n.isupper(), n))


def clientes_df(registros: pd.DataFrame) -> pd.DataFrame:
    """Una fila por cliente: saldos por apartado, semáforo (el peor de sus registros) y sucursales.

    Las dos tablas no comparten un número de cliente, así que se unen por nombre normalizado.
    """
    columnas = ["llave", "cliente", "claves", "sucursales", "saldo_vigente", "saldo_juridico",
                "saldo_total", "apartados", "prioridades", "estatus_juridico", "semaforo", "mensaje", "registros"]
    if registros.empty:
        return pd.DataFrame(columns=columnas)
    filas = []
    for llave, g in registros.groupby("llave", sort=False):
        # Jurídico al final: con empate de color, su mensaje gana (es el que manda).
        g = g.sort_values("apartado", key=lambda s: s.eq("juridico"))
        color, mensaje = reglas.peor(list(zip(g["semaforo"], g["mensaje"])))
        sv = g.loc[g["apartado"] == "vigente", "saldo"].sum()
        sj = g.loc[g["apartado"] == "juridico", "saldo"].sum()
        filas.append({
            "llave": llave,
            "cliente": _nombre(g["cliente"]),
            "claves": sorted({c for c in g["clave"] if c}),
            "sucursales": sorted({s for s in g["sucursal"] if s}),
            "saldo_vigente": sv,
            "saldo_juridico": sj,
            "saldo_total": sv + sj,
            "apartados": [a for a in ("vigente", "juridico") if (g["apartado"] == a).any()],
            "prioridades": sorted({e for e in g.loc[g["apartado"] == "vigente", "etapa"] if e}),
            "estatus_juridico": sorted({e for e in g.loc[g["apartado"] == "juridico", "etapa"] if e}),
            "semaforo": color,
            "mensaje": mensaje,
            "registros": len(g),
        })
    return pd.DataFrame(filas, columns=columnas).sort_values("saldo_total", ascending=False, ignore_index=True)


def buscar(clientes: pd.DataFrame, texto: str, limite: int = 20) -> pd.DataFrame:
    """Clientes cuyo nombre o clave tiene todas las palabras buscadas; primero los que empiezan igual."""
    q = normalizar(texto)
    if not q or clientes.empty:
        return clientes.iloc[0:0]
    pajar = clientes["llave"] + " " + clientes["claves"].map(lambda cs: " ".join(normalizar(c) for c in cs))
    m = pd.Series(True, index=clientes.index)
    for palabra in q.split():
        m &= pajar.str.contains(palabra, regex=False)
    hallados = clientes[m].assign(_empieza=~clientes.loc[m, "llave"].str.startswith(q))
    return hallados.sort_values(["_empieza", "saldo_total"], ascending=[True, False]).drop(columns="_empieza").head(limite)


def de_sucursal(clientes: pd.DataFrame, sucursal: str | None) -> pd.DataFrame:
    """Clientes con algún registro en la sucursal (vacío = todos)."""
    if not sucursal:
        return clientes
    s = normalizar(sucursal)
    return clientes[clientes["sucursales"].map(lambda xs: any(normalizar(x) == s for x in xs))]
