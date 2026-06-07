# Internal Search

A local file search tool for Windows – runs as a Docker container with read-only access to your drive.

Search by **filename** and/or **file content** with KWIC output _(Keyword in Context: 10 words before and after each match)_.

---

## Features

- **Title search** – filter by filename (optional)
- **Content search** – full-text search in `.pdf`, `.md`, and `.txt` files
- **KWIC output** – each match shown with 10 words of surrounding context
- **Two-stage logic** – title filter runs first; content search only on matching files
- **Modification date** – last-modified date shown for every result
- **Sort results** – sort by date (newest first, default), filename, or path with one click
- **Export as Markdown** – download results as a `.md` table; filename reflects the search terms and export date (e.g. `Search_for_'rechnung'_and_'2025'_07.06.26.md`)
- **Live progress** – current directory and file count shown during search
- **Web frontend** – runs in the browser at `http://localhost:8181`
- **Read-only** – no write or delete access to your file system possible
- **No root** – container runs as an unprivileged user

---

## Requirements

- [Docker Desktop for Windows](https://www.docker.com/products/docker-desktop/)
- Docker Compose (included in Docker Desktop)

---

## Quick Start

```bash
# Clone the repository
git clone https://github.com/<your-name>/internal-search.git
cd internal-search

# Choose and copy a configuration preset (see Configuration section):
copy .env.example .env              # Standard: Windows system folders
# copy .env.devops.example .env.devops  # Development/CMS: + frameworks, TYPO3, WordPress …

# Build and start the container
docker compose up --build
```

Open your browser: [http://localhost:8181](http://localhost:8181)

> **Note:** The `docker-compose.yml` includes `pull_policy: build` to force a local build.
> Without it, Docker fails with `pull access denied for internal-search-app` on first run
> because it tries to pull the image from a registry instead of building it locally.

---

## Usage

### Title search (optional)

If a term is entered in the title field, **only files whose name contains that term** will be searched for content. Leave it empty to search all files regardless of name.

### Content search

The search term is matched against the full text of all filtered files.

### Output

For each match:

- Filename and last-modified date
- Full path
- KWIC: 10 words before the match – **[MATCH]** – 10 words after

Results are sorted by modification date (newest first) by default. Use the **Datum / Name / Pfad** buttons to re-sort at any time.

Click **⬇ Export .md** to download the current result list as a Markdown table. The filename encodes what was searched and when:

```
Search_for_'[title]'_and_'[content]'_DD.MM.YY.md   ← both fields
Search_for_'[title]'_DD.MM.YY.md                    ← title only
Search_for_'[content]'_DD.MM.YY.md                  ← content only
```

---

## Security

### Read-Only Mount

`C:\` is mounted into the container with the `:ro` flag:

```yaml
volumes:
   - C:\:/search-root:ro
```

Write and delete operations are **blocked at kernel level by the Docker runtime** – independent of the application code.

### No Root

The container process runs as `appuser` without system privileges. Even in the event of an application vulnerability, the process has no elevated permissions.

---

## Configuration

### Choose a preset

Two ready-to-use configuration presets are available:

| File | Contents | For whom |
| ---- | -------- | -------- |
| `.env.example` | Windows system folders | Regular users |
| `.env.devops.example` | Windows + frameworks, TYPO3, WordPress, Python, C++, Go … | Developers / CMS |

Copy the desired preset:

```bash
copy .env.example .env
# or
copy .env.devops.example .env.devops
```

Then uncomment the matching line in `docker-compose.yml` — **only one at a time**:

```yaml
env_file:
   - .env          # Standard
   # - .env.devops # Development
```

> **Important:** Both presets define `EXCLUDE_DIRS`. If both lines are active simultaneously, the second overrides the first — any custom entries in the first file will be silently lost.

### Variables

| Variable             | Default               | Description                           |
| -------------------- | --------------------- | ------------------------------------- |
| `SEARCH_ROOT`        | `/search-root`        | Search path inside the container      |
| `EXCLUDE_DIRS`       | `AppData,Windows,...` | Directories to skip (comma-separated) |
| `ALLOWED_EXTENSIONS` | `.pdf,.md,.txt`       | Permitted file types                  |
| `MIN_FILE_SIZE`      | `3072`                | Min file size in bytes (3 KB)         |
| `MAX_FILE_SIZE`      | `102400`              | Max file size in bytes (100 KB)       |

Dot-directories (`.git`, `.vs`, `.venv` …) are always excluded automatically, regardless of `EXCLUDE_DIRS`.

---

## Managing the Image

```bash
# Stop the container
docker compose down

# Remove the image (once the search is done and no longer needed)
docker rmi internal-search-app

# Next start will rebuild automatically
docker compose up --build
```

---

## Project Structure

```
internal-search/
├── Dockerfile               # Container definition, non-root user
├── docker-compose.yml       # Orchestration, read-only mount
├── .env.example             # Preset: Windows system folders
├── .env.devops.example      # Preset: + frameworks, TYPO3, WordPress, Python …
├── README.md                # This file (English)
├── README_DE.md             # German version
├── requirements.txt         # Python dependencies
└── app/
    ├── main.py              # Web server (FastAPI)
    ├── searcher.py          # Search logic & KWIC
    └── templates/
        ├── index.html       # Web frontend
        └── style.css        # Stylesheet (Winter Pine)
```

---

## Tech Stack

- **Python 3.12** – runtime
- **FastAPI** – web framework
- **pypdf** – PDF text extraction
- **ThreadPoolExecutor** – parallel file parsing
- Docker with read-only bind mount

---

## A Note on Language

This project was developed in German – including all code comments and documentation. Since anyone can translate both text and code comments into any language within seconds using generative AI, maintaining a parallel English-commented codebase was considered unnecessary overhead. The German version (`README_DE.md`) is the primary reference.

---

## License

MIT
