# =============================================================================
# Internal Search – Dockerfile
# =============================================================================
# Zweck:
#   Lokales Suchwerkzeug für selbst erstellte Dateien (.pdf, .md, .txt)
#   auf einer Windows-SSD. Suche nach Dateititel und/oder Dateiinhalt
#   mit KWIC-Ausgabe (10 Wörter vor/nach dem Treffer).
#
# Sicherheit:
#   - Kein Root-Zugriff: Anwendung läuft als unprivilegierter User "appuser"
#   - Dateisystem wird ausschließlich READ-ONLY gemountet (siehe compose.yml)
#   - Kein Schreiben, kein Löschen möglich – weder durch App noch durch User
#
# Verwendung:
#   Wird automatisch gebaut beim ersten "docker compose up --build"
#   Image kann nach erfolgreicher Suche gelöscht werden:
#     docker rmi internal-search
#   Beim nächsten Start wird es automatisch neu gebaut.
# =============================================================================

FROM python:3.12-slim

# Metadaten
LABEL maintainer="internal-search"
LABEL description="Lokale Dateisuche – Titel & Inhalt – Read-Only"

# Arbeitsverzeichnis im Container
WORKDIR /app

# System-Dependencies für PDF-Parsing
RUN apt-get update && apt-get install -y --no-install-recommends \
    libmupdf-dev \
    && rm -rf /var/lib/apt/lists/*

# Python-Abhängigkeiten zuerst kopieren (Docker Layer Caching)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Anwendungscode kopieren
COPY app/ .

# -----------------------------------------------------------------------
# Sicherheit: Unprivilegierter User – kein Root im Container
# Analog zu "node" User in Node.js-Containern
# -----------------------------------------------------------------------
RUN useradd --system --no-create-home --shell /bin/false appuser
USER appuser

# Port der Webanwendung
EXPOSE 8181

# Startbefehl
CMD ["python", "main.py"]
