import json
import logging
import sqlite3
import threading
from pathlib import Path

from kicad_mcp.config import RAG_CACHE_DIR

CACHE_DIR     = Path(RAG_CACHE_DIR)
DB_FILE       = CACHE_DIR / "kicad_data.db"
FAISS_FILE    = CACHE_DIR / "kicad_index.faiss"


faiss = None
SentenceTransformer = None

_model = None
_index = None
_index_mtime = None
_load_lock = threading.Lock()
_ready = threading.Event()
_ready.set()  # cleared only while a preload is running


def _import_libs():
    global faiss, SentenceTransformer
    if faiss is None:
        import faiss as _faiss
        faiss = _faiss
    if SentenceTransformer is None:
        from sentence_transformers import SentenceTransformer as _SentenceTransformer
        SentenceTransformer = _SentenceTransformer


def _load():
    """Load the embedding model on first call; (re)load the FAISS index whenever the file changed,
    e.g. by a build running in another process."""
    global _model, _index, _index_mtime

    if not FAISS_FILE.exists() or not DB_FILE.exists():
        raise FileNotFoundError(
            "RAG index not found. Build it with the update_datasheet_db tool, "
            "update_db.bat next to kicad-mcp.exe or 'kicad-mcp.exe --update-db'."
        )
    with _load_lock: 
        _import_libs()
        mtime = FAISS_FILE.stat().st_mtime
        if _index is not None and mtime == _index_mtime:
            return

        if _model is None:
            _model = SentenceTransformer("nomic-ai/nomic-embed-text-v1.5", trust_remote_code=True)
        try:
            _index = faiss.read_index(str(FAISS_FILE))
            _index_mtime = mtime
        except RuntimeError:
            if _index is None:  # file is being written right now and there is no older index
                raise


def _preload():
    try:
        _load()
        logging.info("Datasheet search loaded")
    except Exception as e:  
        logging.warning(f"Preloading the datasheet search failed: {e}")
    finally:
        _ready.set()


def start_preload() -> bool:
    """Load model and index in a background thread if an index exists. Returns True if started."""
    if not FAISS_FILE.exists() or not DB_FILE.exists():
        return False
    _ready.clear()
    threading.Thread(target=_preload, name="datasheet-search-preload", daemon=True).start()
    return True


def is_ready() -> bool:
    """False while the preload thread is still loading."""
    return _ready.is_set()


def search(query: str, top_k: int = 4) -> list[tuple[str, float]]:
    """Return the top_k most relevant datasheet chunks for the given query, with scores."""
    _load()

    q_emb = _model.encode(
        [f"search_query: {query}"],
        show_progress_bar=False
    ).astype("float32")
    # L2-normalize so IndexFlatIP computes cosine similarity instead of raw dot product
    faiss.normalize_L2(q_emb)

    scores, ids = _index.search(q_emb, top_k)
    # FAISS returns -1 for slots where fewer than top_k results exist
    found_ids = [i for i in ids[0].tolist() if i != -1]
    if not found_ids:
        return []

    with sqlite3.connect(DB_FILE) as conn:
        placeholders = ",".join("?" * len(found_ids))
        rows = conn.execute(
            f"SELECT id, content, metadata FROM chunks WHERE id IN ({placeholders})",
            found_ids
        ).fetchall()

    db_rows = {
        row[0]: {"content": row[1], "metadata": json.loads(row[2])}
        for row in rows
    }


    results = []
    for score, chunk_id in zip(scores[0], found_ids):
        if chunk_id not in db_rows:
            continue
        meta   = db_rows[chunk_id]["metadata"]
        source = meta.get("source", "")

        web_url = meta.get("url", "")
        path = web_url if web_url else ""
    
        results.append({
            "text":    db_rows[chunk_id]["content"],
            "score":   float(score),
            "source":  source,
            "path":    path,
            "section": meta.get("Header 2") or meta.get("Header 1") or "",
            "images":  meta.get("images", []),
        })
    return results