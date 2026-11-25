"""Builds the RAG index: datasheets of the KiCad projects -> markdown -> FAISS + SQLite."""
import sys
import hashlib
import sqlite3
import json
import faiss
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer

from kicad_mcp.utils.chunking_utils import chunk_file
from kicad_mcp.utils.get_datasheets import run_pipeline

from kicad_mcp.config import DATA_DIR, RAG_CACHE_DIR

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

def sync_database():
    """Run the full datasheet pipeline and sync the FAISS index and SQLite DB.

    Only re-embeds markdown files whose content hash has changed since the last run.
    Removes index entries for markdown files that no longer exist.
    """
    print("=== Pipeline: PDF → Markdown ===", file=sys.stderr)
    run_pipeline() 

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
        return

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
        conn.commit()
        faiss.write_index(index, str(FAISS_FILE))

    updated_count = 0

    for md_path in md_files:
        source_name = md_path.stem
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
            conn.commit()
            faiss.write_index(index, str(FAISS_FILE))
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

        # commit DB and FAISS every file 
        conn.commit()
        faiss.write_index(index, str(FAISS_FILE))
        updated_count += 1

    conn.close()
    print(f"sync completed: {updated_count} file(s) updated", file=sys.stderr)
