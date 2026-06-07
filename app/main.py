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
from html import escape
from pathlib import Path
from starlette.concurrency import run_in_threadpool
import uvicorn

from searcher import search, stop_event, _status, SEARCH_ROOT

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


@app.get("/status")
async def get_status():
    s = dict(_status)
    prefix = str(SEARCH_ROOT)
    if s["current_dir"].startswith(prefix):
        s["current_dir"] = s["current_dir"][len(prefix):] or "/"
    return s


# ---------------------------------------------------------------------------
# Suche
# ---------------------------------------------------------------------------

def _hits_html(hits: list, hit_count: int, stopped: bool = False) -> str:
    export_btn = '<button class="btn-export" onclick="exportMd()">⬇ Export .md</button>'

    if stopped:
        header = f'<div class="result-header"><span class="stopped">⏹ Abgebrochen – {hit_count} Treffer bis dahin</span>{export_btn}</div>'
    elif not hits:
        return '<div class="result-header"><span class="no-results">Keine Treffer gefunden</span></div>'
    else:
        header = f'<div class="result-header"><span class="count">{hit_count} Treffer</span>{export_btn}</div>'

    sort_controls = (
        '<div class="sort-controls">'
        '<span class="sort-label">Sortieren:</span>'
        '<button class="btn-sort" data-sort="date" onclick="sortHits(this,\'date\')">Datum</button>'
        '<button class="btn-sort" data-sort="name" onclick="sortHits(this,\'name\')">Name</button>'
        '<button class="btn-sort" data-sort="path" onclick="sortHits(this,\'path\')">Pfad</button>'
        '</div>'
    )

    parts = [header, sort_controls]

    for hit in hits:
        kwic_html = ""
        if hit.kwic:
            items = ""
            for snippet in hit.kwic:
                highlighted = snippet.replace(">>>", '<span class="kwic-match">').replace("<<<", "</span>")
                items += f'<div class="kwic-item">{highlighted}</div>'
            kwic_html = f'<div class="kwic-list">{items}</div>'

        safe_filename = escape(hit.filename)
        safe_filepath = escape(hit.filepath)

        parts.append(f"""
        <div class="hit" data-filename="{safe_filename}" data-filepath="{safe_filepath}" data-mtime="{hit.mtime}">
          <div class="hit-header">
            <span class="hit-filename">{safe_filename}</span>
            <span class="hit-mtime">{hit.mtime}</span>
          </div>
          <div class="hit-path">{safe_filepath}</div>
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

    hits = await run_in_threadpool(search, title, content)
    stopped = stop_event.is_set()
    return HTMLResponse(_hits_html(hits, len(hits), stopped))


# ---------------------------------------------------------------------------
# Einstiegspunkt
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8181, reload=False)
