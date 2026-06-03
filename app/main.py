# =============================================================================
# Internal Search – main.py
# =============================================================================
# Webserver auf Basis FastAPI.
# Stellt zwei Endpunkte bereit:
#   GET  /          → Webfrontend (HTML via f-string, kein Template-Engine)
#   POST /search    → Führt Suche aus, gibt Ergebnisse als HTML zurück
# =============================================================================

from fastapi import FastAPI, Form
from fastapi.responses import HTMLResponse
import uvicorn

from searcher import search

app = FastAPI(title="Internal Search", version="1.0.0")


# ---------------------------------------------------------------------------
# HTML-Bausteine
# ---------------------------------------------------------------------------


def _page(body: str, title_val: str = "", content_val: str = "") -> str:
    return f"""<!DOCTYPE html>
<html lang="de">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Internal Search</title>
  <style>
    @import url('https://fonts.googleapis.com/css2?family=IBM+Plex+Mono:wght@400;600&family=IBM+Plex+Sans:wght@300;400;600&display=swap');
    :root {{
      --bg:#0f1117; --surface:#1a1d27; --border:#2e3244;
      --accent:#4f9eff; --accent-dim:#1e3a5f;
      --text:#d0d4e8; --text-dim:#6b7194;
      --error:#ff5f5f; --success:#4fcc8a;
      --mono:'IBM Plex Mono',monospace; --sans:'IBM Plex Sans',sans-serif;
    }}
    *,*::before,*::after{{box-sizing:border-box;margin:0;padding:0}}
    body{{background:var(--bg);color:var(--text);font-family:var(--sans);font-size:15px;line-height:1.6;min-height:100vh;padding:2rem 1rem}}
    header{{max-width:800px;margin:0 auto 2.5rem;border-bottom:1px solid var(--border);padding-bottom:1.25rem;display:flex;align-items:baseline;gap:1rem}}
    header h1{{font-family:var(--mono);font-size:1.1rem;font-weight:600;color:var(--accent);letter-spacing:.05em}}
    header span{{font-family:var(--mono);font-size:.75rem;color:var(--text-dim)}}
    .form{{max-width:800px;margin:0 auto 2rem;display:grid;gap:1rem}}
    .field{{display:flex;flex-direction:column;gap:.35rem}}
    .field label{{font-family:var(--mono);font-size:.7rem;color:var(--text-dim);letter-spacing:.08em;text-transform:uppercase}}
    .field label em{{font-style:normal;color:var(--accent);margin-left:.5rem;font-size:.65rem}}
    .field input{{background:var(--surface);border:1px solid var(--border);color:var(--text);font-family:var(--mono);font-size:.95rem;padding:.65rem .9rem;border-radius:4px;outline:none;transition:border-color .15s}}
    .field input:focus{{border-color:var(--accent)}}
    .field input::placeholder{{color:var(--text-dim);opacity:.6}}
    .btn{{background:var(--accent);color:#0f1117;font-family:var(--mono);font-size:.85rem;font-weight:600;letter-spacing:.06em;border:none;padding:.7rem 1.5rem;border-radius:4px;cursor:pointer;justify-self:start}}
    .btn:hover{{opacity:.85}}
    .error{{max-width:800px;margin:0 auto 1.5rem;background:rgba(255,95,95,.08);border:1px solid rgba(255,95,95,.3);color:var(--error);font-family:var(--mono);font-size:.85rem;padding:.65rem .9rem;border-radius:4px}}
    .result-header{{max-width:800px;margin:0 auto 1.25rem;font-family:var(--mono);font-size:.8rem;color:var(--text-dim)}}
    .count{{color:var(--success);font-weight:600}}
    .no-results{{color:var(--error)}}
    .hit{{max-width:800px;margin:0 auto 1rem;background:#141720;border:1px solid var(--border);border-radius:6px;overflow:hidden}}
    .hit-header{{background:var(--surface);padding:.6rem 1rem;display:flex;align-items:center;gap:.75rem;border-bottom:1px solid var(--border)}}
    .hit-filename{{font-family:var(--mono);font-size:.9rem;font-weight:600;color:var(--accent)}}
    .hit-path{{padding:.5rem 1rem;font-family:var(--mono);font-size:.72rem;color:var(--text-dim);word-break:break-all;border-bottom:1px solid var(--border)}}
    .kwic-list{{padding:.75rem 1rem;display:flex;flex-direction:column;gap:.5rem}}
    .kwic-item{{font-family:var(--mono);font-size:.82rem;color:var(--text-dim);line-height:1.5}}
    .kwic-match{{color:#4f9eff;font-weight:600;background:rgba(79,158,255,.1);padding:0 .15rem;border-radius:2px}}
    .empty{{max-width:800px;margin:3rem auto;text-align:center;color:var(--text-dim);font-family:var(--mono);font-size:.85rem}}
  </style>
</head>
<body>
  <header>
    <h1>⌕ INTERNAL SEARCH</h1>
    <span>.pdf · .md · .txt · read-only</span>
  </header>
  <form class="form" method="post" action="/search">
    <div class="field">
      <label>Dateititel <em>optional – leer lassen = alle Dateien</em></label>
      <input type="text" name="title_query" placeholder="z.B. rechnung, notiz, protokoll …" value="{title_val}" autocomplete="off" spellcheck="false">
    </div>
    <div class="field">
      <label>Inhalt / Suchbegriff</label>
      <input type="text" name="content_query" placeholder="z.B. Projektname, Begriff, Datum …" value="{content_val}" autocomplete="off" spellcheck="false">
    </div>
    <button type="submit" class="btn">SUCHEN</button>
  </form>
  {body}
</body>
</html>"""


def _hits_html(hits: list, hit_count: int) -> str:
    if not hits:
        return '<div class="result-header"><span class="no-results">Keine Treffer gefunden</span></div>'

    parts = [
        f'<div class="result-header"><span class="count">{hit_count} Treffer</span></div>'
    ]

    for hit in hits:
        kwic_html = ""
        if hit.kwic:
            items = ""
            for snippet in hit.kwic:
                # >>> Treffer <<< hervorheben
                highlighted = snippet.replace(
                    ">>>", '<span class="kwic-match">'
                ).replace("<<<", "</span>")
                items += f'<div class="kwic-item">{highlighted}</div>'
            kwic_html = f'<div class="kwic-list">{items}</div>'

        parts.append(f"""
        <div class="hit">
          <div class="hit-header"><span class="hit-filename">{hit.filename}</span></div>
          <div class="hit-path">{hit.filepath}</div>
          {kwic_html}
        </div>""")

    return "\n".join(parts)


# ---------------------------------------------------------------------------
# Endpunkte
# ---------------------------------------------------------------------------


@app.get("/", response_class=HTMLResponse)
async def index():
    return _page('<div class="empty">Suchbegriff eingeben und loslegen.</div>')


@app.post("/search", response_class=HTMLResponse)
async def run_search(
    title_query: str = Form(default=""),
    content_query: str = Form(default=""),
):
    title = title_query.strip() or None
    content = content_query.strip() or None

    if not title and not content:
        return _page(
            '<div class="error">⚠ Bitte mindestens einen Suchbegriff eingeben.</div>',
            title_query,
            content_query,
        )

    hits = search(title, content)
    return _page(_hits_html(hits, len(hits)), title_query, content_query)


# ---------------------------------------------------------------------------
# Einstiegspunkt
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8181, reload=False)
