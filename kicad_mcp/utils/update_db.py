"""Builds the RAG index: datasheets of the KiCad projects -> markdown -> FAISS + SQLite."""
import sys
import time
import hashlib
import traceback
import sqlite3
import json
import faiss
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer

from kicad_mcp.utils.chunking_utils import chunk_file
from kicad_mcp.utils.get_datasheets import run_pipeline

from kicad_mcp.config import ADDITIONAL_SEARCH_PATHS, CONFIG_FILE, DATA_DIR, KICAD_USER_DIR, RAG_CACHE_DIR
from kicad_mcp.utils import db_status

MARKDOWN_DIR  = Path(DATA_DIR) / "markdown"
CACHE_DIR     = Path(RAG_CACHE_DIR)
DB_FILE       = CACHE_DIR / "kicad_data.db"
FAISS_FILE    = CACHE_DIR / "kicad_index.faiss"

def get_file_hash(path: Path) -> str:
    """Return the MD5 hash of a file, used to detect content changes between runs."""
    return hashlib.md5(path.read_bytes()).hexdigest()

def init_system():
    """Create the cache directory, SQLite schema, and an empty FAISS index if they don't exist yet."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    
    conn = sqlite3.connect(DB_FILE)
    conn.execute("""
        CREATE TABLE IF NOT EXISTS chunks (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            source TEXT,
            file_hash TEXT,
            content TEXT,
            metadata TEXT
        )
    """)
    conn.commit()
    conn.close()

    if not FAISS_FILE.exists():
        # 768 dimensions for nomic-embed-text, L2 normalization = Cosine Similarity
        base_index = faiss.IndexFlatIP(768)
        index = faiss.IndexIDMap(base_index)
        faiss.write_index(index, str(FAISS_FILE))

def sync_database() -> int:
    """Run the full datasheet pipeline and sync the FAISS index and SQLite DB.

    Only re-embeds markdown files whose content hash has changed since the last run.
    Removes index entries for markdown files that no longer exist.
    Returns the number of datasheet URLs found in the projects.
    """
    print("=== Pipeline: PDF → Markdown ===", file=sys.stderr)
    db_status.write_status(phase="downloading and converting datasheets")
    found = run_pipeline()

    print("start faiss + sql Lite", file=sys.stderr)
    init_system()

    mapping_file = Path(DATA_DIR) / "datasheets" / "url_mapping.json"
    url_mapping = {}
    if mapping_file.exists():
        with open(mapping_file, "r", encoding="utf-8") as f:
            url_mapping = json.load(f)
    
    md_files = list(MARKDOWN_DIR.glob("*.md"))
    if not md_files:
        print("No markdown files found.", file=sys.stderr)
        return found

    model = SentenceTransformer("nomic-ai/nomic-embed-text-v1.5", trust_remote_code=True)
    index = faiss.read_index(str(FAISS_FILE))
    conn = sqlite3.connect(DB_FILE)
    cursor = conn.cursor()

    # remove DB + FAISS entries for markdown files that no longer exist
    existing_stems = {p.stem for p in md_files}
    cursor.execute("SELECT DISTINCT source FROM chunks")
    db_sources = {row[0] for row in cursor.fetchall()}

    for removed in db_sources - existing_stems:
        print(f"removed (MD deleted): {removed}...", file=sys.stderr)
        cursor.execute("SELECT id FROM chunks WHERE source = ?", (removed,))
        ids_to_delete = [r[0] for r in cursor.fetchall()]
        if ids_to_delete:
            index.remove_ids(np.array(ids_to_delete, dtype=np.int64))
        cursor.execute("DELETE FROM chunks WHERE source = ?", (removed,))
        faiss.write_index(index, str(FAISS_FILE))
        conn.commit()

    updated_count = 0

    for i, md_path in enumerate(md_files, 1):
        source_name = md_path.stem
        db_status.write_status(phase="embedding", done=i - 1, total=len(md_files), current=source_name)
        current_hash = get_file_hash(md_path)

        cursor.execute("SELECT file_hash FROM chunks WHERE source = ? LIMIT 1", (source_name,))
        row = cursor.fetchone()
        stored_hash = row[0] if row else None

        if stored_hash == current_hash:
            continue  # unchanged

        # delete stale entries before re-embedding
        if stored_hash:
            print(f"update {source_name}...", file=sys.stderr)
            cursor.execute("SELECT id FROM chunks WHERE source = ?", (source_name,))
            ids_to_delete = [r[0] for r in cursor.fetchall()]
            if ids_to_delete:
                index.remove_ids(np.array(ids_to_delete, dtype=np.int64))
            cursor.execute("DELETE FROM chunks WHERE source = ?", (source_name,))
            faiss.write_index(index, str(FAISS_FILE))
            conn.commit()
        else:
            print(f"new datasheet: {source_name}...", file=sys.stderr)

        chunks = chunk_file(md_path)
        if not chunks:
            continue

        texts_to_embed = []
        db_ids = []
        pdf_url = url_mapping.get(source_name, "")

        for c in chunks:
            c.metadata["url"] = pdf_url
            cursor.execute("""
                INSERT INTO chunks (source, file_hash, content, metadata)
                VALUES (?, ?, ?, ?)
            """, (source_name, current_hash, c.page_content, json.dumps(c.metadata)))
            db_ids.append(cursor.lastrowid)
            header = (
                c.metadata.get("Header 2") or
                c.metadata.get("Header 1") or
                c.metadata.get("header") or
                ""
            )
            texts_to_embed.append(f"search_document: Section: {header} | {c.page_content}")

        embeddings = model.encode(texts_to_embed, show_progress_bar=True).astype("float32")
        faiss.normalize_L2(embeddings)
        index.add_with_ids(embeddings, np.array(db_ids, dtype=np.int64))

        # save after every file, so an aborted build continues here; FAISS first (see above)
        faiss.write_index(index, str(FAISS_FILE))
        conn.commit()
        updated_count += 1

    conn.close()
    print(f"sync completed: {updated_count} file(s) updated", file=sys.stderr)
    return found


def run_update(lock=None) -> int:
    """Build the index unless another build is running; record progress and result in the status file.

    lock: already acquired lock file (main.py takes it before the slow imports and marks the start),
    else it is taken here.
    """
    if lock is None:
        lock = db_status.acquire_lock(wait=5)
        if lock is None:
            print("A datasheet index build is already running.", file=sys.stderr)
            return 1
        db_status.mark_started()
    now = lambda: time.strftime("%Y-%m-%d %H:%M:%S")
    try:
        folders = ", ".join([KICAD_USER_DIR, *ADDITIONAL_SEARCH_PATHS])
        print(f"Config: {CONFIG_FILE}\nSearched folders: {folders}", file=sys.stderr)
        if sync_database():
            message = "Datasheet index updated."
        else:
            message = (f"No datasheets found in the KiCad projects. Searched folders: {folders}. "
                       f"Check the project folders in {CONFIG_FILE}")
            print(message, file=sys.stderr)
        db_status.write_status(state="done", phase="", current="", message=message,
                               finished=now())
        return 0
    except Exception as e:
        traceback.print_exc(file=sys.stderr)
        db_status.write_status(state="error", message=f"{type(e).__name__}: {e}", finished=now())
        return 1
    finally:
        lock.release()
