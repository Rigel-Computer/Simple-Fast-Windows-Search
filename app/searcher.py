# =============================================================================
# Internal Search – searcher.py
# =============================================================================
# Kerlogik der Dateisuche:
#   1. Verzeichnisbaum traversieren, Ausschlusslisten anwenden
#   2. Titelfilter (optional) – nur Dateien mit passendem Namen weiterreichen
#   3. Textextraktion (.txt / .md direkt, .pdf via pypdf)
#   4. Inhaltssuche mit KWIC-Ausgabe (10 Wörter vor/nach Treffer)
#
# Parallelisierung via ThreadPoolExecutor – sinnvoll da PDF-Parsing I/O+CPU
# Stop-Mechanismus: threading.Event – lazy stop nach aktueller Datei
# =============================================================================

import os
import threading
from datetime import datetime
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass, field

import pypdf


# ---------------------------------------------------------------------------
# Konfiguration – wird aus Umgebungsvariablen geladen (siehe compose.yml)
# ---------------------------------------------------------------------------

SEARCH_ROOT = Path(os.environ.get("SEARCH_ROOT", "/search-root"))

EXCLUDE_DIRS = set(
    os.environ.get(
        "EXCLUDE_DIRS",
        "AppData,Windows,Program Files,Program Files (x86),node_modules,.git,venv,.venv,"
        "Temp,Cache,Thumbnails,$RECYCLE.BIN,System Volume Information"
    ).split(",")
)

ALLOWED_EXTENSIONS = set(
    os.environ.get("ALLOWED_EXTENSIONS", ".pdf,.md,.txt").split(",")
)

MAX_FILE_SIZE = int(os.environ.get("MAX_FILE_SIZE", 102400))   # 100 KB
MIN_FILE_SIZE = int(os.environ.get("MIN_FILE_SIZE", 3072))     # 3 KB

KWIC_WORDS = 10  # Wörter vor und nach dem Treffer

# ---------------------------------------------------------------------------
# Stop-Event – wird von main.py gesetzt und hier geprüft
# ---------------------------------------------------------------------------

stop_event = threading.Event()

_status: dict = {"phase": "idle", "current_dir": "", "files_found": 0, "files_done": 0}


# ---------------------------------------------------------------------------
# Datenstruktur für einen einzelnen Treffer
# ---------------------------------------------------------------------------

@dataclass
class SearchHit:
    filepath: str           # Vollständiger Pfad
    filename: str           # Nur Dateiname
    match_type: str         # "title", "content", oder "both"
    mtime: str = ""         # Änderungsdatum (YYYY-MM-DD)
    kwic: list[str] = field(default_factory=list)  # KWIC-Snippets


# ---------------------------------------------------------------------------
# Hilfsfunktionen
# ---------------------------------------------------------------------------

def _extract_text(filepath: Path) -> str:
    """
    Extrahiert den Textinhalt einer Datei.
    .txt / .md → direkt lesen
    .pdf       → pypdf
    Gibt leeren String zurück bei Fehler oder Größe außerhalb der Grenzen.
    """
    try:
        size = filepath.stat().st_size
        if size < MIN_FILE_SIZE or size > MAX_FILE_SIZE:
            return ""

        ext = filepath.suffix.lower()

        if ext in (".txt", ".md"):
            return filepath.read_text(encoding="utf-8", errors="ignore")

        if ext == ".pdf":
            reader = pypdf.PdfReader(str(filepath))
            return " ".join(
                page.extract_text() or "" for page in reader.pages
            )

    except Exception:
        return ""

    return ""


def _build_kwic(text: str, keyword: str, context: int = KWIC_WORDS) -> list[str]:
    """
    Findet alle Vorkommen von keyword im Text und gibt KWIC-Snippets zurück.
    Groß-/Kleinschreibung wird ignoriert.
    """
    words = text.split()
    keyword_lower = keyword.lower()
    snippets = []

    for i, word in enumerate(words):
        if keyword_lower in word.lower():
            start = max(0, i - context)
            end   = min(len(words), i + context + 1)
            before = " ".join(words[start:i])
            after  = " ".join(words[i + 1:end])
            snippets.append(f"{before} >>> {words[i]} <<< {after}".strip())

    return snippets


# ---------------------------------------------------------------------------
# Haupt-Suchfunktion
# ---------------------------------------------------------------------------

def collect_files(title_query: str | None) -> list[Path]:
    """
    Traversiert den Suchpfad und gibt alle passenden Dateien zurück.
    Schließt aus:
      - Verzeichnisse auf der EXCLUDE_DIRS-Liste
      - Alle Verzeichnisse die mit Punkt beginnen (.git, .claude, .venv ...)
    """
    results = []
    title_lower = title_query.lower() if title_query else None

    for dirpath, dirs, files in os.walk(SEARCH_ROOT):
        _status["current_dir"] = dirpath
        # Punkt-Verzeichnisse und Ausschlussliste – in-place filtern
        dirs[:] = [
            d for d in dirs
            if not d.startswith('.')
            and d not in EXCLUDE_DIRS
        ]

        for filename in files:
            filepath = Path(dirpath) / filename

            if filepath.suffix.lower() not in ALLOWED_EXTENSIONS:
                continue

            if title_lower and title_lower not in filename.lower():
                continue

            results.append(filepath)

    return results


def search(title_query: str | None, content_query: str | None) -> list[SearchHit]:
    """
    Führt die zweistufige Suche durch:
      1. Dateien sammeln (mit optionalem Titelfilter)
      2. Inhaltssuche parallel auf gefilterten Dateien

    Prüft nach jeder Datei ob stop_event gesetzt wurde (lazy stop).
    """
    stop_event.clear()
    _status.update({"phase": "collecting", "current_dir": "", "files_found": 0, "files_done": 0})
    files = collect_files(title_query)
    _status["files_found"] = len(files)
    _status["phase"] = "processing"

    # Kein Inhalts-Suchbegriff → nur Titelmatches zurückgeben
    if not content_query:
        _status["phase"] = "done"
        return [
            SearchHit(
                filepath=str(f),
                filename=f.name,
                match_type="title",
                mtime=datetime.fromtimestamp(f.stat().st_mtime).strftime("%Y-%m-%d"),
            )
            for f in files
        ]

    hits = []
    content_lower = content_query.lower()

    def process(filepath: Path) -> SearchHit | None:
        # Lazy stop: nach jeder Datei prüfen
        if stop_event.is_set():
            return None
        _status["current_dir"] = str(filepath.parent)
        text = _extract_text(filepath)
        _status["files_done"] += 1
        if not text or content_lower not in text.lower():
            return None
        kwic = _build_kwic(text, content_query)
        match_type = "both" if title_query else "content"
        return SearchHit(
            filepath=str(filepath),
            filename=filepath.name,
            match_type=match_type,
            mtime=datetime.fromtimestamp(filepath.stat().st_mtime).strftime("%Y-%m-%d"),
            kwic=kwic,
        )

    with ThreadPoolExecutor(max_workers=6) as executor:
        futures = {executor.submit(process, f): f for f in files}
        for future in as_completed(futures):
            if stop_event.is_set():
                # Noch laufende Futures nicht mehr abwarten
                executor.shutdown(wait=False, cancel_futures=True)
                break
            result = future.result()
            if result:
                hits.append(result)

    _status["phase"] = "done"
    return hits
