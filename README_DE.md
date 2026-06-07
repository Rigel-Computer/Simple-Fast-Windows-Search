# Internal Search

Lokales Suchwerkzeug für selbst erstellte Dateien auf Windows – läuft als Docker-Container mit Read-Only-Zugriff auf die Festplatte.

Suche nach **Dateititel** und/oder **Dateiinhalt** mit KWIC-Ausgabe _(Keyword in Context: 10 Wörter vor und nach dem Treffer)_.

---

## Features

- **Titelsuche** – Dateinamen durchsuchen (optional)
- **Inhaltssuche** – Volltext in `.pdf`, `.md` und `.txt`
- **KWIC-Ausgabe** – Treffer mit je 10 Wörtern Kontext
- **Zweistufige Logik** – Titelfilter zuerst, Inhaltssuche nur bei Treffern
- **Änderungsdatum** – jeder Treffer zeigt das Datum der letzten Änderung
- **Ergebnisse sortieren** – per Klick nach Datum (neueste zuerst, Standard), Name oder Pfad
- **Export als Markdown** – Ergebnisliste als `.md`-Tabelle herunterladen; Dateiname kodiert Suchbegriffe und Datum (z.B. `Search_for_'rechnung'_and_'2025'_07.06.26.md`)
- **Fortschrittsanzeige** – aktueller Ordner und Datei-Zähler während der Suche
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

# Konfiguration wählen und kopieren (siehe Abschnitt "Konfiguration"):
copy .env.example .env              # Standard: Windows-Systemordner
# copy .env.devops.example .env.devops  # Entwicklung/CMS: + Frameworks, TYPO3, WordPress …

# Container bauen und starten
docker compose up --build
```

Browser öffnen: [http://localhost:8181](http://localhost:8181)

> **Hinweis:** Die `docker-compose.yml` enthält `pull_policy: build`, damit Docker das Image lokal baut.
> Ohne diesen Eintrag schlägt der Start mit `pull access denied for internal-search-app` fehl,
> weil Docker versucht das Image aus einem Registry zu pullen statt es lokal zu bauen.

---

## Verwendung

### Titelsuche (optional)

Wird ein Begriff im Titelfeld eingegeben, werden **nur Dateien durchsucht, deren Name diesen Begriff enthält**. Bleibt das Feld leer, wird der Titel ignoriert und alle Dateien werden auf den Inhalt geprüft.

### Inhaltssuche

Der Suchbegriff wird im Volltext der gefilterten Dateien gesucht.

### Ausgabe

Für jeden Treffer:

- Dateiname und Änderungsdatum
- Vollständiger Pfad
- KWIC: 10 Wörter vor dem Treffer – **[TREFFER]** – 10 Wörter danach

Die Ergebnisse erscheinen automatisch nach Datum sortiert (neueste oben). Über die Buttons **Datum / Name / Pfad** lässt sich die Sortierung jederzeit ändern.

Mit **⬇ Export .md** wird die aktuelle Liste als Markdown-Tabelle heruntergeladen. Der Dateiname spiegelt die Suchabfrage wider:

```
Search_for_'[Titel]'_and_'[Begriff]'_TT.MM.JJ.md   ← beide Felder
Search_for_'[Titel]'_TT.MM.JJ.md                    ← nur Titel
Search_for_'[Begriff]'_TT.MM.JJ.md                  ← nur Inhalt
```

---

## Sicherheit

### Read-Only Mount

`C:\` wird mit dem `:ro`-Flag in den Container eingebunden:

```yaml
volumes:
   - C:\:/search-root:ro
```

Schreib- und Löschoperationen werden auf **Kernel-Ebene durch die Docker-Runtime blockiert** – unabhängig vom Anwendungscode.

### Kein Root

Der Container-Prozess läuft als `appuser` ohne Systemrechte. Selbst bei einer Schwachstelle in der Anwendung hat der Prozess keine erhöhten Berechtigungen.

---

## Konfiguration

### Konfigurations-Preset wählen

Zwei vorgefertigte Vorlagen stehen bereit:

| Datei | Inhalt | Für wen |
| ----- | ------ | ------- |
| `.env.example` | Windows-Systemordner | Normale Nutzer |
| `.env.devops.example` | Windows + Frameworks, TYPO3, WordPress, Python, C++, Go … | Entwickler / CMS |

Gewünschte Vorlage kopieren:

```bash
copy .env.example .env
# oder
copy .env.devops.example .env.devops
```

Dann in `docker-compose.yml` die passende Zeile einkommentieren – **immer nur eine**:

```yaml
env_file:
   - .env          # Standard
   # - .env.devops # Entwicklung
```

> **Wichtig:** Beide Vorlagen definieren `EXCLUDE_DIRS`. Werden beide Zeilen gleichzeitig aktiviert, überschreibt die zweite den Wert der ersten – eigene Ergänzungen in der ersten Datei gehen verloren.

### Variablen

| Variable             | Standard              | Beschreibung                           |
| -------------------- | --------------------- | -------------------------------------- |
| `SEARCH_ROOT`        | `/search-root`        | Suchpfad im Container                  |
| `EXCLUDE_DIRS`       | `AppData,Windows,...` | Ignorierte Verzeichnisse (kommagetrennt) |
| `ALLOWED_EXTENSIONS` | `.pdf,.md,.txt`       | Erlaubte Dateitypen                    |
| `MIN_FILE_SIZE`      | `3072`                | Min. Dateigröße in Bytes (3 KB)        |
| `MAX_FILE_SIZE`      | `102400`              | Max. Dateigröße in Bytes (100 KB)      |

Punkt-Verzeichnisse (`.git`, `.vs`, `.venv` …) werden unabhängig von `EXCLUDE_DIRS` automatisch ausgeschlossen.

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
├── Dockerfile               # Container-Definition, non-root User
├── docker-compose.yml       # Orchestrierung, Read-Only Mount
├── .env.example             # Preset: Windows-Systemordner
├── .env.devops.example      # Preset: + Frameworks, TYPO3, WordPress, Python …
├── README.md                # Englische Version
├── README_DE.md             # Diese Datei
├── requirements.txt         # Python-Abhängigkeiten
└── app/
    ├── main.py              # Webserver (FastAPI)
    ├── searcher.py          # Such-Logik & KWIC
    └── templates/
        ├── index.html       # Webfrontend
        └── style.css        # Stylesheet (Winter Pine)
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
