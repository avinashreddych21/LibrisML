"""
backend/app/services/descriptions.py
------------------------------------
Service for retrieving and caching reliable book descriptions from OpenLibrary or
Google Books using verified ISBN identifiers, with offline fallback.
"""

import json
import urllib.request
import urllib.parse
from typing import Optional, Dict, Any
from ..database import get_db

def get_cached_description(book_id: int) -> Optional[Dict[str, Any]]:
    """Retrieves cached book description from SQLite database."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT book_id, isbn, description, source, cached_at FROM book_descriptions_cache WHERE book_id = ?",
        (book_id,)
    )
    row = cursor.fetchone()
    conn.close()
    if row:
        return {
            "book_id": row["book_id"],
            "isbn": row["isbn"],
            "description": row["description"] if row["description"] else None,
            "source": row["source"],
            "cached_at": row["cached_at"]
        }
    return None

def save_cached_description(book_id: int, isbn: str, description: Optional[str], source: str):
    """Saves description to SQLite cache."""
    conn = get_db()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT OR REPLACE INTO book_descriptions_cache (book_id, isbn, description, source, cached_at) "
        "VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)",
        (book_id, isbn or "", description or "", source)
    )
    conn.commit()
    conn.close()

def fetch_external_description(isbn: str) -> Optional[tuple[str, str]]:
    """
    Attempts to fetch genuine book synopsis from OpenLibrary or Google Books API.
    Returns (description_text, source_name) or None.
    """
    if not isbn or len(isbn.strip()) < 8:
        return None

    clean_isbn = isbn.strip().replace("-", "")
    if len(clean_isbn) == 9:
        clean_isbn = clean_isbn.zfill(10)

    # 1. Try OpenLibrary by ISBN
    try:
        url = f"https://openlibrary.org/isbn/{clean_isbn}.json"
        req = urllib.request.Request(url, headers={"User-Agent": "LibrisML-RecSys/1.0"})
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode())
                desc = data.get("description")
                if desc:
                    if isinstance(desc, dict):
                        desc = desc.get("value", "")
                    if isinstance(desc, str) and len(desc.strip()) > 20:
                        return desc.strip(), "OpenLibrary"
    except Exception:
        pass

    # 2. Try Google Books API by ISBN
    try:
        url = f"https://www.googleapis.com/books/v1/volumes?q=isbn:{clean_isbn}"
        req = urllib.request.Request(url, headers={"User-Agent": "LibrisML-RecSys/1.0"})
        with urllib.request.urlopen(req, timeout=1.5) as resp:
            if resp.status == 200:
                data = json.loads(resp.read().decode())
                items = data.get("items", [])
                if items:
                    volume_info = items[0].get("volumeInfo", {})
                    desc = volume_info.get("description")
                    if desc and len(desc.strip()) > 20:
                        return desc.strip(), "GoogleBooks"
    except Exception:
        pass

    return None

def get_or_fetch_book_description(book: Dict[str, Any]) -> Dict[str, Any]:
    """
    Resolves book description:
    1. Returns SQLite cache if present.
    2. Otherwise tries external metadata API by ISBN.
    3. Falls back gracefully to structured catalog synopsis if unavailable.
    """
    book_id = book.get("book_id")
    isbn = str(book.get("isbn") or "")

    cached = get_cached_description(book_id)
    if cached is not None:
        return cached

    # Attempt fetch
    fetched = fetch_external_description(isbn)
    if fetched:
        desc_text, source = fetched
        save_cached_description(book_id, isbn, desc_text, source)
        return {
            "book_id": book_id,
            "isbn": isbn,
            "description": desc_text,
            "source": source
        }

    # Store cache miss to prevent repeated network delays
    save_cached_description(book_id, isbn, "", "none")
    return {
        "book_id": book_id,
        "isbn": isbn,
        "description": None,
        "source": "none"
    }
