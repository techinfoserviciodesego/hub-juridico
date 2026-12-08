"""HUB Jurídico — DESEGO.

Consulta de solo lectura para sucursales: ¿el cliente tiene adeudo en cobranza vigente o un caso
en Jurídico? Une las bases de Notion «Estatus Clientes Cobranza» y «Clientes Mayores > 6 Meses».

Ejecutar:  streamlit run app.py
"""

import streamlit as st

from hub.ui.acceso import puerta
from hub.ui.comun import (
    barra_superior,
    cerrar_por_inactividad,
    estilos,
    novedades,
    pantalla_sesion_cerrada,
    pie,
)

st.set_page_config(page_title="HUB Jurídico DESEGO", page_icon=":material/gavel:", layout="wide")
estilos()
cerrar_por_inactividad()  # pestaña sin uso → se sale de la página y Cloud Run deja de facturar
pantalla_sesion_cerrada()  # si se cerró sesión, solo se ve la tarjeta de salida
puerta()  # con [auth] configurado: login de Microsoft 365 y candado @desego.com

vistas = [st.Page("paginas/consulta.py", title="Consulta de clientes", icon=":material/search:", default=True)]
paginas = st.navigation(vistas, position="hidden")
barra_superior()
pie()  # se dibuja antes que la vista (CSS lo manda al final): así sale aunque la vista termine con st.stop()
novedades()  # ventana con lo nuevo, la primera vez que se entra después de un despliegue
paginas.run()
