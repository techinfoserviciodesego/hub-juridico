# HUB Jurídico DESEGO para Google Cloud Run (ver README: "Desplegar en Cloud Run").
# Imagen base fija por digest (consultado el 2 dic 2026). Para recibir parches del sistema hay que
# cambiarlo: es el docker-content-digest actual de python:3.13-slim en Docker Hub.
FROM python:3.13-slim@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7

# Hora de México: "Leído de Notion a las…" y la vigencia de la copia (6 h) usan la hora local.
RUN apt-get update && apt-get install -y --no-install-recommends tzdata \
    && rm -rf /var/lib/apt/lists/*
ENV TZ=America/Mexico_City \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1

WORKDIR /app
# Versiones exactas en requirements.txt (pendiente: bloquear con hashes como en el HUB de servicios).
COPY requirements.txt .
RUN pip install pip==26.2.2 && pip install --only-binary=:all: -r requirements.txt

COPY .streamlit/config.toml .streamlit/config.toml
COPY assets assets
COPY hub hub
COPY paginas paginas
COPY static static
COPY scripts/refrescar_datos.py scripts/refrescar_datos.py
COPY app.py .

# Usuario sin privilegios; .cache es la copia en disco de los datos de Notion
# (en Cloud Run se monta ahí un bucket para que sobreviva a los reinicios).
RUN useradd --create-home app && mkdir .cache && chown -R app:app /app
USER app

# Los secretos (token de Notion y [auth]) NO van en la imagen: Cloud Run monta
# /secrets/secrets.toml desde Secret Manager y Streamlit lo lee desde la config global.
# Fuera de /app/.streamlit para no tapar el config.toml (tema).
RUN mkdir -p /home/app/.streamlit \
    && printf '[secrets]\nfiles = ["/secrets/secrets.toml"]\n' > /home/app/.streamlit/config.toml

# Cloud Run manda el puerto en $PORT (8080 por defecto).
EXPOSE 8080
CMD streamlit run app.py --server.port=${PORT:-8080} --server.address=0.0.0.0
