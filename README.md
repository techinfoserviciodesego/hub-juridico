# HUB Jurídico — DESEGO

Consulta de **solo lectura** para las sucursales (piloto: Hermosillo). Antes de dar un servicio, se
busca al cliente y se ve si tiene adeudo en **cobranza vigente** o un caso en **cobranza jurídica**,
con un semáforo que indica si puede darse servicio.

Fuentes en Notion (la integración solo tiene acceso a estas dos):

| Apartado | Base | Data source |
|---|---|---|
| Cobranza vigente | Estatus Clientes Cobranza (solo `Estatus morosidad = Vigente`) | `3e29ebab-ae70-808f-9751-000bc17ddb03` |
| Cobranza jurídica | Clientes Mayores > 6 Meses (dentro de «RAR: Jurídico») | `3099ebab-ae70-809f-849a-000b9e1f4f49` |

Las dos bases no comparten un número de cliente: se unen por **nombre normalizado** (sin acentos,
mayúsculas ni signos).

## Correr en la computadora

```powershell
python -m venv .venv
.venv\Scripts\pip install -r requirements-dev.txt
copy .streamlit\secrets.toml.example .streamlit\secrets.toml   # y pega el token en NOTION_TOKEN
.venv\Scripts\python scripts\probar_conexion.py                   # revisa acceso y campos
.venv\Scripts\streamlit run app.py
```

Sin token, la app abre con **datos de ejemplo** (`hub/datos/demo.py`). No tiene inicio de sesión:
cualquiera que abra la dirección ve los datos.

Pruebas: `.venv\Scripts\python -m pytest`

## Estructura (la misma del HUB de servicios)

```
app.py                  entrada: estilos, barra superior, pie y la vista
paginas/consulta.py     buscador + tarjeta del cliente + lista de la sucursal
hub/datos/notion.py     API de Notion (solo lectura) y conversión de propiedades
hub/datos/transformacion.py  páginas → registros → una fila por cliente; búsqueda
hub/datos/reglas.py     semáforo de servicio (PRELIMINAR, por confirmar con Jurídico)
hub/datos/carga.py      lectura con copia en disco (.cache/, 6 h) o datos de ejemplo
hub/ui/comun.py         estilos, barra, carga, novedades, pie
hub/version.py          versión y ventana de novedades
scripts/                probar_conexion.py · refrescar_datos.py
```

## Desplegar en Cloud Run

Igual que el HUB de servicios: `gcloud builds submit --config cloudbuild.yaml` (imagen
`hub-juridico`) y el `secrets.toml` (token) montado desde Secret Manager en
`/secrets/secrets.toml`. **Ojo:** sin inicio de sesión, el servicio no debe quedar público
(`--no-allow-unauthenticated` o acceso solo desde la red de DESEGO). `SUCURSAL` puede ir como variable (`env.yaml.example`).
