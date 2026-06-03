# Internal Search

Lokales Suchwerkzeug für selbst erstellte Dateien auf Windows – läuft als Docker-Container mit Read-Only-Zugriff auf die Festplatte.

Suche nach **Dateititel** und/oder **Dateiinhalt** mit KWIC-Ausgabe *(Keyword in Context: 10 Wörter vor und nach dem Treffer)*.

---

## Features

- **Titelsuche** – Dateinamen durchsuchen (optional)
- **Inhaltssuche** – Volltext in `.pdf`, `.md` und `.txt`
- **KWIC-Ausgabe** – Treffer mit je 10 Wörtern Kontext
- **Zweistufige Logik** – Titelfilter zuerst, Inhaltssuche nur bei Treffern
- **Webfrontend** – läuft im Browser unter `http://localhost:8181`
- **Read-Only** – kein Schreib- oder Löschzugriff auf die Festplatte möglich
- **Kein Root** – Container läuft als unprivilegierter User

---

## Voraussetzungen

- [Docker Desktop für Windows](https://www.docker.com/products/docker-desktop/)
- Docker Compose (in Docker Desktop enthalten)

---

## Schnellstart

```bash
# Repository klonen
git clone https://github.com/<dein-name>/internal-search.git
cd internal-search

# Container bauen und starten
docker compose up --build
```

Browser öffnen: [http://localhost:8181](http://localhost:8181)

---

## Verwendung

### Titelsuche (optional)
Wird ein Begriff im Titelfeld eingegeben, werden **nur Dateien durchsucht, deren Name diesen Begriff enthält**. Bleibt das Feld leer, wird der Titel ignoriert und alle Dateien werden auf den Inhalt geprüft.

### Inhaltssuche
Der Suchbegriff wird im Volltext der gefilterten Dateien gesucht.

### Ausgabe
Für jeden Treffer:
- Dateiname
- Vollständiger Pfad
- KWIC: 10 Wörter vor dem Treffer – **[TREFFER]** – 10 Wörter danach

---

## Sicherheit

### Read-Only Mount
`C:\` wird mit dem `:ro`-Flag in den Container eingebunden:

```yaml
volumes:
  - type: bind
    source: C:\
    target: /search-root
    read_only: true
```

Schreib- und Löschoperationen werden auf **Kernel-Ebene durch die Docker-Runtime blockiert** – unabhängig vom Anwendungscode.

### Kein Root
Der Container-Prozess läuft als `appuser` ohne Systemrechte. Selbst bei einer Schwachstelle in der Anwendung hat der Prozess keine erhöhten Berechtigungen.

---

## Konfiguration

Alle Einstellungen in `docker-compose.yml` unter `environment`:

| Variable | Standard | Beschreibung |
|---|---|---|
| `SEARCH_ROOT` | `/search-root` | Suchpfad im Container |
| `EXCLUDE_DIRS` | `AppData,Windows,...` | Ignorierte Verzeichnisse |
| `ALLOWED_EXTENSIONS` | `.pdf,.md,.txt` | Erlaubte Dateitypen |
| `MAX_FILE_SIZE` | `102400` | Max. Dateigröße in Bytes (100 KB) |

---

## Image verwalten

```bash
# Container stoppen
docker compose down

# Image entfernen (nach erfolgreicher Suche nicht mehr nötig)
docker rmi internal-search-app

# Beim nächsten Start wird automatisch neu gebaut
docker compose up --build
```

---

## Projektstruktur

```
internal-search/
├── Dockerfile            # Container-Definition, non-root User
├── docker-compose.yml    # Orchestrierung, Read-Only Mount
├── README.md             # Diese Datei
├── requirements.txt      # Python-Abhängigkeiten
└── app/
    ├── main.py           # Webserver (FastAPI)
    ├── searcher.py       # Such-Logik & KWIC
    └── templates/
        └── index.html    # Webfrontend
```

---

## Technologie

- **Python 3.12** – Laufzeitumgebung
- **FastAPI** – Webframework
- **pypdf** – PDF-Textextraktion
- **ThreadPoolExecutor** – paralleles Datei-Parsing
- Docker mit Read-Only Bind Mount

---

## Lizenz

MIT
