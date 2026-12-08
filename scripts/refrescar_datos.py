"""Lee Notion y deja la copia fresca en .cache (para el Cloud Run Job que corre cada ~5 h).

Así la primera persona del día no espera los 20-30 s de la lectura completa.
Token: NOTION_TOKEN_<ENTORNO> o NOTION_TOKEN, como variable o dentro de /secrets/secrets.toml
(el mismo secreto que usa la app) o de .streamlit/secrets.toml. Entorno: NOTION_ENTORNO.

Uso local:  .venv\\Scripts\\python scripts\\refrescar_datos.py
"""

from __future__ import annotations

import os
import sys
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from hub.datos import carga  # noqa: E402
from hub.datos.notion import claves_token  # noqa: E402

ARCHIVOS_SECRETOS = [Path("/secrets/secrets.toml"), RAIZ / ".streamlit" / "secrets.toml"]


def leer(clave: str) -> str:
    if os.environ.get(clave, "").strip():
        return os.environ[clave].strip()
    for archivo in ARCHIVOS_SECRETOS:
        if archivo.exists():
            valor = (tomllib.loads(archivo.read_text(encoding="utf-8")).get(clave) or "").strip()
            if valor:
                return valor
    return ""


def main() -> int:
    entorno = (leer("NOTION_ENTORNO") or "produccion").lower()
    claves = claves_token(entorno)
    token = next((t for t in map(leer, claves) if t), "")
    if not token:
        print(f"No hay {' ni '.join(claves)}: no se refrescó nada.")
        return 1
    d = carga.cargar(token, entorno=entorno, forzar=True)
    print(f"Listo: {len(d.registros)} registros, {len(d.clientes)} clientes ({entorno}).")
    return 0


if __name__ == "__main__":
    sys.exit(main())
