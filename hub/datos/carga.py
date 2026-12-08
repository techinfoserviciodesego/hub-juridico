"""Punto único de carga de datos para la interfaz.

- Con token de Notion: lee las 2 bases y guarda una copia en disco (.cache/) para no volver a
  bajar todo en cada reinicio.
- Sin token: usa los datos de ejemplo (demo.py) con la misma estructura.
"""

from __future__ import annotations

import json
import logging
import threading
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import pandas as pd

from . import demo, transformacion as tf
from .notion import ClienteNotion, fuentes

log = logging.getLogger("hub.carga")

CACHE_DIR = Path(__file__).resolve().parents[2] / ".cache"
# Subir este número cuando cambie la transformación de datos: así la copia en disco vieja se
# ignora y se vuelve a leer Notion.
# v2: columnas prioridades y estatus_juridico en la vista por cliente (filtros, v0.1.2).
VERSION_CACHE = 2


@dataclass
class Datos:
    registros: pd.DataFrame  # un renglón por registro de Notion (vigente o jurídico)
    clientes: pd.DataFrame  # un renglón por cliente (tf.clientes_df)
    origen: str  # "notion" o "demo"
    actualizado: datetime
    entorno: str = ""


def _construir(paginas: dict[str, list[dict]], origen: str, entorno: str = "") -> Datos:
    registros = tf.registros_df(paginas["vigente"], paginas["juridico"])
    return Datos(registros, tf.clientes_df(registros), origen, datetime.now(), entorno)


def _ruta_cache(entorno: str) -> Path:
    return CACHE_DIR / f"datos_{entorno}_v{VERSION_CACHE}.json"


# La copia es JSON y no pickle: leer un pickle ejecuta lo que traiga.
def _guardar(d: Datos) -> None:
    if d.origen != "notion":
        return
    destino = _ruta_cache(d.entorno)
    temporal = destino.with_suffix(f".{threading.get_ident()}.tmp")
    texto = json.dumps({
        "registros": d.registros.to_json(orient="records", date_format="iso"),
        "origen": d.origen, "entorno": d.entorno, "actualizado": d.actualizado.isoformat(),
    }, ensure_ascii=False)
    try:
        destino.parent.mkdir(exist_ok=True)
        temporal.write_text(texto, encoding="utf-8")
        temporal.replace(destino)  # se renombra al final: nadie lee una copia a medias
    except OSError:
        log.warning("No se pudo guardar la copia en disco.", exc_info=True)


def _leer_cache(ruta: Path) -> Datos:
    crudo = json.loads(ruta.read_text(encoding="utf-8"))
    from io import StringIO

    registros = pd.read_json(StringIO(crudo["registros"]), orient="records", dtype={"clave": str, "sucursal": str})
    registros = registros.reindex(columns=tf.COLUMNAS)
    registros["vencimiento"] = pd.to_datetime(registros["vencimiento"], errors="coerce", utc=True).dt.tz_localize(None)
    for c in ("cliente", "llave", "clave", "etapa", "estado", "sucursal", "url"):
        registros[c] = registros[c].fillna("").astype(str)
    return Datos(registros, tf.clientes_df(registros), crudo["origen"],
                 datetime.fromisoformat(crudo["actualizado"]), crudo.get("entorno", ""))


def _leer_notion(token: str, entorno: str) -> dict[str, list[dict]]:
    cliente = ClienteNotion(token)
    return {llave: list(cliente.consultar(ds)) for llave, ds in fuentes(entorno).items()}


def cargar(
    token: str | None,
    entorno: str = "produccion",
    max_edad: timedelta = timedelta(hours=6),
    forzar: bool = False,
) -> Datos:
    if not token:
        return _construir(demo.generar(), "demo")

    cache = _ruta_cache(entorno)
    if not forzar and cache.exists():
        try:
            datos = _leer_cache(cache)
            if datos.origen == "notion" and datetime.now() - datos.actualizado < max_edad:
                return datos
        except Exception:  # copia dañada: se vuelve a leer Notion
            log.warning("La copia en disco no se pudo leer; se vuelve a leer Notion.", exc_info=True)

    datos = _construir(_leer_notion(token, entorno), "notion", entorno)
    _guardar(datos)
    return datos
