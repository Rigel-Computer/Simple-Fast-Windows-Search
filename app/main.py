# =============================================================================
# Internal Search – main.py
# =============================================================================
# Webserver auf Basis FastAPI.
#   GET  /          → index.html ausliefern
#   POST /search    → Suche ausführen, Ergebnisse als HTML zurückgeben
#   POST /stop      → Laufende Suche abbrechen (lazy stop)
#   GET  /style.css → Stylesheet ausliefern
# =============================================================================

from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse, FileResponse
from pathlib import Path
import uvicorn

from searcher import search, stop_event

app = FastAPI(title="Internal Search", version="1.0.0")

BASE_DIR = Path(__file__).parent


# ---------------------------------------------------------------------------
# Statische Dateien
# ---------------------------------------------------------------------------

@app.get("/", response_class=FileResponse)
async def index():
    return FileResponse(BASE_DIR / "templates" / "index.html")

@app.get("/style.css", response_class=FileResponse)
async def css():
    return FileResponse(BASE_DIR / "templates" / "style.css", media_type="text/css")


# ---------------------------------------------------------------------------
# Stop
# ---------------------------------------------------------------------------

@app.post("/stop")
async def stop():
    stop_event.set()
    return {"status": "stopping"}


# ---------------------------------------------------------------------------
# Suche
# ---------------------------------------------------------------------------

def _hits_html(hits: list, hit_count: int, stopped: bool = False) -> str:
    header = ""
    if stopped:
        header = f'<div class="result-header"><span class="stopped">⏹ Abgebrochen – {hit_count} Treffer bis dahin</span></div>'
    elif not hits:
        return '<div class="result-header"><span class="no-results">Keine Treffer gefunden</span></div>'
    else:
        header = f'<div class="result-header"><span class="count">{hit_count} Treffer</span></div>'

    parts = [header]

    for hit in hits:
        kwic_html = ""
        if hit.kwic:
            items = ""
            for snippet in hit.kwic:
                highlighted = snippet.replace(">>>", '<span class="kwic-match">').replace("<<<", "</span>")
                items += f'<div class="kwic-item">{highlighted}</div>'
            kwic_html = f'<div class="kwic-list">{items}</div>'

        parts.append(f"""
        <div class="hit">
          <div class="hit-header"><span class="hit-filename">{hit.filename}</span></div>
          <div class="hit-path">{hit.filepath}</div>
          {kwic_html}
        </div>""")

    return "\n".join(parts)


@app.post("/search", response_class=HTMLResponse)
async def run_search(
    title_query:   str = Form(default=""),
    content_query: str = Form(default=""),
):
    title   = title_query.strip()   or None
    content = content_query.strip() or None

    if not title and not content:
        return HTMLResponse('<div class="error">⚠ Bitte mindestens einen Suchbegriff eingeben.</div>', status_code=400)

    hits = search(title, content)
    stopped = stop_event.is_set()
    return HTMLResponse(_hits_html(hits, len(hits), stopped))


# ---------------------------------------------------------------------------
# Einstiegspunkt
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8181, reload=False)
