"""Read Amane SQLite directly and expose /amane/{code}.json for custom sources."""

from __future__ import annotations

import json
import os
import sqlite3
from pathlib import Path
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from fastapi import FastAPI, HTTPException

DATA_DIR = Path(os.environ.get("AMANE_DATA_DIR", "/amane-data")).expanduser()
DB_PATH = Path(
    os.environ.get("AMANE_DB_PATH", str(DATA_DIR / "amane.db"))
).expanduser()
# Used only to absolutize /api/resources/... image paths for external consumers.
PUBLIC_URL = os.environ.get("AMANE_PUBLIC_URL", os.environ.get("AMANE_URL", "")).rstrip(
    "/"
)
IMAGE_TOKEN = os.environ.get("AMANE_IMAGE_TOKEN", "").strip()
if not IMAGE_TOKEN:
    token_file = DATA_DIR / "image_token"
    if token_file.is_file():
        IMAGE_TOKEN = token_file.read_text(encoding="utf-8").strip()

app = FastAPI(title="Amane DB → custom source bridge")

_JSON_LIST_COLS = frozenset({"actors", "tags", "directors", "poster_urls", "thumb_urls", "trailer_urls", "locked_fields"})
_JSON_DICT_COLS = frozenset(
    {"extrafanart_urls", "scores", "external_ids", "source_urls", "field_sources", "raw"}
)


def _connect() -> sqlite3.Connection:
    if not DB_PATH.is_file():
        raise HTTPException(500, f"Amane database not found: {DB_PATH}")
    # Read-only URI; safe alongside Amane's WAL writer.
    uri = f"file:{DB_PATH.as_posix()}?mode=ro"
    conn = sqlite3.connect(uri, uri=True, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _loads_json(value: object, default):
    if value is None or value == "":
        return default
    if isinstance(value, (list, dict)):
        return value
    try:
        return json.loads(str(value))
    except (TypeError, ValueError, json.JSONDecodeError):
        return default


def _public_media_url(value: object) -> str:
    raw = str(value or "").strip()
    if not raw:
        return ""
    if raw.startswith("/") and PUBLIC_URL:
        raw = f"{PUBLIC_URL}{raw}"
    if not IMAGE_TOKEN or not PUBLIC_URL:
        return raw
    parts = urlsplit(raw)
    if not parts.path.startswith("/api/resources"):
        return raw
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query.setdefault("token", IMAGE_TOKEN)
    return urlunsplit(
        (parts.scheme or "http", parts.netloc or urlsplit(PUBLIC_URL).netloc, parts.path, urlencode(query), parts.fragment)
    )


def _url_list(values: object) -> list[str]:
    if not isinstance(values, list):
        return []
    out: list[str] = []
    for item in values:
        url = _public_media_url(item)
        if url and url not in out:
            out.append(url)
    return out


def _first_url(*groups: object) -> str:
    for group in groups:
        if isinstance(group, list):
            for item in group:
                url = _public_media_url(item)
                if url:
                    return url
        else:
            url = _public_media_url(group)
            if url:
                return url
    return ""


def _row_to_payload(row: sqlite3.Row) -> dict:
    data = {key: row[key] for key in row.keys()}
    for key in _JSON_LIST_COLS:
        data[key] = _loads_json(data.get(key), [])
    for key in _JSON_DICT_COLS:
        data[key] = _loads_json(data.get(key), {})

    poster_urls = _url_list(data.get("poster_urls"))
    thumb_urls = _url_list(data.get("thumb_urls"))
    trailer_urls = _url_list(data.get("trailer_urls"))
    extrafanart_map = data.get("extrafanart_urls") or {}
    extrafanart: list[str] = []
    if isinstance(extrafanart_map, dict) and extrafanart_map:
        first = next(iter(extrafanart_map.values()))
        extrafanart = _url_list(first if isinstance(first, list) else [])

    cover = _first_url(thumb_urls, poster_urls)
    poster = _first_url(poster_urls, thumb_urls)
    number = str(data.get("number") or "")

    # Flat fields for custom-source JSON path mapping. Extra DB columns stay available too.
    return {
        "code": number,
        "number": number,
        "title": data.get("title") or "",
        "actors": data.get("actors") or [],
        "studio": data.get("studio") or "",
        "publisher": data.get("publisher") or "",
        "series": data.get("series") or "",
        "release": data.get("release") or "",
        "runtime": data.get("runtime"),
        "tags": data.get("tags") or [],
        "directors": data.get("directors") or [],
        "plot": data.get("plot") or "",
        "content_type": data.get("content_type") or "",
        "episode_count": data.get("episode_count"),
        "cover": cover,
        "poster": poster,
        "thumb": cover,
        "poster_url": poster,
        "thumb_url": cover,
        "poster_urls": poster_urls,
        "thumb_urls": thumb_urls,
        "trailer_urls": trailer_urls,
        "extrafanart": extrafanart,
        "scores": data.get("scores") or {},
        "external_ids": data.get("external_ids") or {},
        "source_urls": data.get("source_urls") or {},
        "id": data.get("id"),
    }


def _lookup(code: str) -> dict:
    with _connect() as conn:
        row = conn.execute(
            """
            SELECT *
            FROM metadata
            WHERE number = ? COLLATE NOCASE
            LIMIT 1
            """,
            (code,),
        ).fetchone()
        if row is None:
            # Fallback: exact title match (manju often uses title as number).
            row = conn.execute(
                """
                SELECT *
                FROM metadata
                WHERE title = ? COLLATE NOCASE
                LIMIT 1
                """,
                (code,),
            ).fetchone()
    if row is None:
        raise HTTPException(404, f"not found: {code}")
    return _row_to_payload(row)


@app.get("/health")
async def health() -> dict:
    return {
        "status": "ok",
        "db": str(DB_PATH),
        "db_exists": DB_PATH.is_file(),
        "public_url": PUBLIC_URL or None,
        "image_token": bool(IMAGE_TOKEN),
    }


@app.get("/amane/fields")
async def fields() -> dict:
    """List metadata columns so custom sources know what JSON paths exist."""
    with _connect() as conn:
        cols = [r[1] for r in conn.execute("PRAGMA table_info(metadata)").fetchall()]
    return {
        "table": "metadata",
        "columns": cols,
        "mapped": [
            "code",
            "number",
            "title",
            "actors",
            "studio",
            "publisher",
            "series",
            "release",
            "runtime",
            "tags",
            "directors",
            "plot",
            "content_type",
            "episode_count",
            "cover",
            "poster",
            "thumb",
            "poster_url",
            "thumb_url",
            "poster_urls",
            "thumb_urls",
            "trailer_urls",
            "extrafanart",
            "scores",
            "external_ids",
            "source_urls",
            "id",
        ],
    }


@app.get("/amane/{code}.json")
async def by_code(code: str) -> dict:
    return _lookup(code)
