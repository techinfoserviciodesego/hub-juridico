"""Versión del sistema y texto del pie de página.

VERSION debe coincidir con la última etiqueta de git (`git tag -a vX.Y.Z`): se sube junto con
cada commit nuevo (regla de versiones del CLAUDE.md). En Cloud Run no hay .git, por eso vive aquí.
"""

from __future__ import annotations

from datetime import date

VERSION = "0.1.0"

# Ventana de novedades (comun.novedades): la ve cada usuario al entrar, la primera vez después de
# un despliegue. Antes de desplegar cambios visibles, reescribir NOVEDADES (solo lo más importante,
# en palabras del usuario) y poner en NOVEDADES_VERSION la versión nueva; si no cambia, no vuelve a salir.
# Siempre las mismas tres secciones, en este orden, y en cada una lo más importante primero: la
# primera línea de todas sale destacada. Una sección sin cambios se deja vacía y no se muestra.
NOVEDADES_VERSION = "0.1.0"
NOVEDADES = {
    "Novedades": [
        "**Consulta de clientes:** escribe el nombre o la clave de un cliente y ve al momento si tiene "
        "saldo en cobranza vigente o un caso en Jurídico, con una indicación de si puedes darle servicio.",
    ],
    "Mejorado": [],
    "Corregido": [],
}


def copyright() -> str:
    return f"© {date.today().year} DESEGO. Uso interno."
