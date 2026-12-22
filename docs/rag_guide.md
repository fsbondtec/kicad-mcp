# Datasheet RAG Guide

This guide explains the Retrieval-Augmented Generation (RAG) pipeline that lets Claude search your component datasheets for technical information.

## Overview

The RAG pipeline automatically:
1. Scans all your KiCad schematics for datasheet URLs
2. Downloads the referenced PDFs
3. Converts them to searchable markdown with extracted images
4. Indexes the content in a FAISS vector index backed by a SQLite database

Once indexed, Claude can call `search_datasheets` to retrieve relevant excerpts for any technical question about your components.

## MCP Tools

| Tool | Description |
|------|-------------|
| `search_datasheets(query, k=4)` | Semantic search over all indexed datasheets.  |
| `read_local_image(image_path)` | Loads an image extracted from a datasheet for visual inspection (diagrams, pinouts, timing charts). |
| `update_datasheet_db(action="start")` | Starts the index build as a separate background process (`kicad-mcp --update-db`) that keeps running when the server restarts (and when the client closes, if the client lets child processes leave its job object). `action="status"` reports `running`, `done`, `error` or `aborted` with the phase and `done`/`total` datasheets. |

### Example prompts

```
What is the I2C address configuration for U3?
What is the maximum output current of the voltage regulator?
Show me the pinout of the STM32 in my schematic.
```

If a search result contains a `[Referenzbild (...): path]` marker, Claude will call `read_local_image` to display the referenced diagram.

## How the Pipeline Works

```
KiCad Schematics (.kicad_sch)
    ↓
[1] Collect datasheet URLs from symbol Datasheet properties
    ↓
[2] Download PDFs  →  {DATA_DIR}/datasheets/
    ↓
[3] Convert PDF → Markdown  →  {DATA_DIR}/markdown/
                  Extract images  →  {DATA_DIR}/markdown/img/
    ↓
[4] Split markdown into chunks (1000 chars, 100 overlap)
    Filter boilerplate sections (copyright, revision history, …)
    Annotate useful images as [Referenzbild] markers
    ↓
[5] Embed chunks with nomic-ai/nomic-embed-text-v1.5
    Store vectors  →  {RAG_CACHE_DIR}/kicad_index.faiss
    Store text + metadata  →  {RAG_CACHE_DIR}/kicad_data.db
```

The pipeline does not run on its own: build the index once after installing (last installer page, or see [Manually Re-indexing](#manually-re-indexing)) and update it after adding projects or parts. Each run downloads and embeds only new or changed datasheets. Until the index exists, the search answers with *"RAG index not found"*.

## File Storage

| Path | Contents |
|------|----------|
| `{DATA_DIR}/datasheets/` | Downloaded PDF datasheets |
| `{DATA_DIR}/markdown/` | Converted markdown files (one per PDF) |
| `{DATA_DIR}/markdown/img/` | Images extracted from PDFs |
| `{RAG_CACHE_DIR}/kicad_index.faiss` | FAISS vector index |
| `{RAG_CACHE_DIR}/kicad_data.db` | SQLite database with chunk text and metadata |

`DATA_DIR` and `RAG_CACHE_DIR` are set in `kicad-mcp.json` and default to `data` and `rag_cache` next to `kicad-mcp.exe` (or in the repository folder when run from source), see the [Configuration Guide](configuration.md). The datasheet URLs are collected from the projects in `KICAD_USER_DIR`, `SEARCH_PATHS` and, for the Claude Desktop extension, the project folder chosen in its settings. If none are found, the build status lists the searched folders.

## Manually Re-indexing

To build the index for the first time, or to update it after adding projects or parts:

- From the AI assistant: ask it to run the `update_datasheet_db` tool (recommended for the Claude Desktop extension; its `server\kicad-mcp.exe --update-db` uses the same configuration and database)
- Installed exe: start menu *KiCad MCP > Update datasheet database* (runs `update_db.bat` next to `kicad-mcp.exe`), or run `kicad-mcp.exe --update-db`
- From source: `uv run kicad-mcp --update-db`

This runs the complete pipeline but processes only datasheets whose content has changed since the last run (hash-based diffing). Index and database are saved after every datasheet, so an aborted build continues where it stopped. Only one build runs at a time, across all server instances and the start menu entry (`{RAG_CACHE_DIR}/update.lock`); progress is in `{RAG_CACHE_DIR}/update_status.json`, the output of a build started by the tool in `{RAG_CACHE_DIR}/update.log`. For a full rebuild, delete `DATA_DIR` and `RAG_CACHE_DIR` first.

## Network Access

Building the index downloads the datasheets from the URLs in your schematics' *Datasheet* fields. On the first run, the embedding model `nomic-ai/nomic-embed-text-v1.5` (about 550 MB) is downloaded from Hugging Face into its local cache; it runs with `trust_remote_code`, i.e. it executes model code published in that repository. The search itself runs locally; your queries and datasheets are not sent anywhere.

## Image Filtering

Not every image extracted from a PDF is useful. The pipeline keeps an image only if:
- File size ≥ 3 KB (filters out spacers and icons)
- Dimensions ≥ 150 × 150 px
- Aspect ratio between 0.25 and 4.0 (excludes banners and thin dividers)

