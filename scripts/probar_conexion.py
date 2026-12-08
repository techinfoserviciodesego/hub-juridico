"""Prueba la conexión con Notion sin abrir la app.

Uso:  .venv\\Scripts\\python scripts\\probar_conexion.py

Lee el token (NOTION_TOKEN_PRODUCCION o NOTION_TOKEN) de variables de entorno o de .streamlit/secrets.toml (nunca lo imprime). Para cada base revisa que la integración tenga acceso y que existan
los campos que usa el Hub.
"""

from __future__ import annotations

import os
import sys
import tomllib
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(RAIZ))

from hub.datos.notion import ClienteNotion, claves_token, explicar_error, fuentes  # noqa: E402

from hub.datos.notion import limpiar_nombre  # noqa: E402

# Campos necesarios de cada base (nombres ya recortados).
ESPERADOS = {
    "vigente": ["Título", "Cliente", "Saldo Total", "Prioridad", "Estado", "Estatus morosidad", "Vencimiento"],
    "juridico": ["Clave", "Cliente", "Saldo Total", "Estatus", "Fecha de Vencimiento", "Zona"],
}
# Útiles pero no indispensables (solo se avisa).
OPCIONALES = {"vigente": ["Sucursal"], "juridico": []}


def _faltan(campos: list, nombres: set[str]) -> list[str]:
    faltan = []
    for c in campos:
        opciones = c if isinstance(c, list) else [c]
        if not any(o in nombres for o in opciones):
            faltan.append(" / ".join(opciones))
    return faltan


def leer(clave: str) -> str | None:
    if os.environ.get(clave, "").strip():
        return os.environ[clave].strip()
    archivo = RAIZ / ".streamlit" / "secrets.toml"
    if archivo.exists():
        return (tomllib.loads(archivo.read_text(encoding="utf-8")).get(clave) or "").strip() or None
    return None


def main() -> int:
    sys.stdout.reconfigure(encoding="utf-8")
    entorno = (leer("NOTION_ENTORNO") or "produccion").lower()
    claves = claves_token(entorno)
    token = next((t for t in map(leer, claves) if t), None)
    if not token:
        print(f"✗ No hay token. Pégalo en .streamlit/secrets.toml ({claves[0]} = \"ntn_...\").")
        return 1
    print(f"Token encontrado (termina en …{token[-4:]}). Entorno: {entorno}\n")

    cliente = ClienteNotion(token)
    todo_bien = True
    for llave, ds in fuentes(entorno).items():
        try:
            esquema = cliente.data_source(ds)
        except Exception as e:  # noqa: BLE001
            print(f"✗ {llave}: {explicar_error(e, detalle_tecnico=True)}")
            todo_bien = False
            continue
        titulo = "".join(t.get("plain_text", "") for t in esquema.get("title", []))
        nombres = {limpiar_nombre(n) for n in esquema.get("properties", {})}
        faltan = _faltan(ESPERADOS[llave], nombres)
        opcionales = _faltan(OPCIONALES[llave], nombres)
        print(f"✓ {llave}: «{titulo}» · {len(nombres)} campos")
        if faltan:
            todo_bien = False
            print(f"   ✗ Faltan campos necesarios: {', '.join(faltan)}")
        if opcionales:
            print(f"   · Sin estos campos opcionales (la columna saldrá vacía): {', '.join(opcionales)}")

    print("\nListo: la app ya puede leer Notion." if todo_bien else "\nHay pendientes (ver arriba).")
    return 0 if todo_bien else 1


if __name__ == "__main__":
    sys.exit(main())
