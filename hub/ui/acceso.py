"""Inicio de sesión con Microsoft 365 (Entra ID) y candado de dominio @desego.com.

Se activa solo si hay sección [auth] en secrets.toml; sin ella la app abre como antes.
"""

from __future__ import annotations

import json
import os
import re
import time

import streamlit as st

from hub import version

DOMINIO = "@desego.com"
HORAS_SESION = 7 * 24  # 1 semana; la cookie de Streamlit dura 30 días: pasado esto se vuelve a validar con Microsoft


def correo_valido(correo: str | None) -> bool:
    """True solo si el correo termina exactamente en @desego.com (sin importar mayúsculas)."""
    return bool(correo) and correo.strip().lower().endswith(DOMINIO)


_ID_INQUILINO = re.compile(r"microsoftonline\.com/([0-9a-f]{8}(?:-[0-9a-f]{4}){3}-[0-9a-f]{12})/", re.I)


def inquilino_valido(tid, url_metadata: str | None) -> bool:
    """True si la cuenta es del inquilino de DESEGO (el ID que trae `server_metadata_url`).
    Si la dirección no trae un ID no hay con qué comparar y solo queda el candado de dominio."""
    m = _ID_INQUILINO.search(url_metadata or "")
    return not m or str(tid or "").lower() == m[1].lower()


def sesion_vencida(iat) -> bool:
    """True si el inicio de sesión (`iat` de Microsoft, en segundos) ya tiene más de HORAS_SESION
    o no trae fecha."""
    return not iat or time.time() - float(iat) > HORAS_SESION * 3600


def auth_configurado() -> bool:
    try:
        return "auth" in st.secrets
    except Exception:  # sin secrets.toml
        return False


def correo_usuario() -> str:
    # Entra no siempre manda `email`; `preferred_username` trae el correo de la cuenta.
    return (st.user.get("email") or st.user.get("preferred_username") or "").strip()


def nombre_usuario() -> str:
    return st.user.get("name") or correo_usuario()


def auditar(accion: str, id_cliente: str) -> None:
    """Deja en los logs quién hizo una escritura en Notion (allá solo se ve a la integración).
    Es un renglón JSON: Cloud Logging le pone la hora y permite filtrar por sus campos."""
    usuario = correo_usuario() if auth_configurado() else "sin sesión"
    print(json.dumps({"severity": "NOTICE", "message": f"auditoria: {accion}", "accion": accion,
                      "usuario": usuario, "cliente": id_cliente}), flush=True)


def pagina(titulo: str, texto: str, boton: str, accion, *, microsoft: bool = True, nota: str = "") -> None:
    """Página de acceso a pantalla dividida: a la izquierda el panel azul de bienvenida y a la
    derecha el título de la pantalla y un solo botón.

    Es la pantalla de entrada, la de "acceso no permitido" y la de "cerraste sesión": el panel
    azul es siempre el mismo. `microsoft` pone el logo de Microsoft en el botón (solo cuando el
    botón inicia sesión). Detiene la página (st.stop) después de dibujarse.
    """
    with st.container(key="acceso", horizontal=True, vertical_alignment="top"):
        with st.container(key="acceso-izq"):
            st.image("assets/logo-blanco.png", width=160)  # logo en tinta blanca
            st.title("Hola, bienvenido al HUB Jurídico")
            st.markdown(
                "Antes de dar un servicio, revisa si el cliente tiene saldo pendiente en "
                "cobranza o un caso en Jurídico."
            )
            st.caption(f"{version.copyright()} · Versión {version.VERSION}")
        with st.container(key="acceso-der"):
            with st.container(key="acceso-form"):
                st.markdown(f"## {titulo}")
                st.caption(texto)
                if st.button(boton, key="login-ms" if microsoft else "login-salir", width="stretch"):
                    accion()
                if nota:
                    st.caption(nota)
    st.stop()


def puerta() -> None:
    """Se llama en app.py antes de dibujar la app: sin sesión válida, solo se ve la página de acceso."""
    if not auth_configurado():
        if os.environ.get("K_SERVICE"):  # Cloud Run: sin [auth] quedarían a la vista los datos reales
            st.error("El HUB Jurídico no está disponible: falta configurar el inicio de sesión. Avisa a Sistemas y Automatizaciones.")
            st.stop()
        return
    if not st.user.is_logged_in:
        pagina("La situación de cobranza de tus clientes, en un solo lugar",
               "Entra con tu cuenta de Microsoft 365 de DESEGO.",
               "Continuar con Microsoft 365", st.login,
               nota=f"Solo pueden entrar cuentas {DOMINIO}.")
    url_metadata = st.secrets["auth"].get("server_metadata_url")
    if not correo_valido(correo_usuario()) or not inquilino_valido(st.user.get("tid"), url_metadata):
        pagina("Acceso no permitido", f"Solo pueden entrar cuentas {DOMINIO}.",
               "Cerrar sesión", st.logout, microsoft=False)
    if sesion_vencida(st.user.get("iat")):
        # st.login con sesión abierta pide una nueva a Microsoft: una cuenta dada de baja ya no pasa.
        pagina("Tu sesión caducó", "Vuelve a entrar con tu cuenta de Microsoft 365 de DESEGO.",
               "Continuar con Microsoft 365", st.login)
