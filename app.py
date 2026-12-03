import os
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx
from fastapi import FastAPI, HTTPException

AMANE = os.environ.get("AMANE_URL", "http://192.168.1.4:8000").rstrip("/")
TOKEN = os.environ.get("AMANE_TOKEN", "").strip()
IMAGE_TOKEN = os.environ.get("AMANE_IMAGE_TOKEN", "").strip()

app = FastAPI(title="Amane → Jav custom source bridge")


def _public_media_url(value: object) -> str:
    """Turn Amane resource paths into absolute URLs; attach image token when set."""
    raw = str(value or "").strip()
    if not raw:
        return ""
    if raw.startswith("/"):
        raw = f"{AMANE}{raw}"
    if not IMAGE_TOKEN:
        return raw
    parts = urlsplit(raw)
    if not parts.path.startswith("/api/resources"):
        return raw
    query = dict(parse_qsl(parts.query, keep_blank_values=True))
    query.setdefault("token", IMAGE_TOKEN)
    return urlunsplit(
        (parts.scheme, parts.netloc, parts.path, urlencode(query), parts.fragment)
    )


def _first_url(*candidates: object) -> str:
    for item in candidates:
        if isinstance(item, list):
            for entry in item:
                url = _public_media_url(entry)
                if url:
                    return url
            continue
        url = _public_media_url(item)
        if url:
            return url
    return ""


def _url_list(value: object) -> list[str]:
    if not isinstance(value, list):
        return []
    out: list[str] = []
    for item in value:
        url = _public_media_url(item)
        if url and url not in out:
            out.append(url)
    return out


@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/amane/{code}.json")
async def by_code(code: str) -> dict:
    if not TOKEN:
        raise HTTPException(500, "AMANE_TOKEN is not set")

    async with httpx.AsyncClient(timeout=20.0) as client:
        r = await client.get(
            f"{AMANE}/api/metadata",
            params={"search": code, "limit": 50},
            headers={"Authorization": f"Bearer {TOKEN}"},
        )
        if r.status_code != 200:
            raise HTTPException(r.status_code, r.text)

        items = r.json().get("items") or []
        needle = code.upper()
        hit = next((i for i in items if (i.get("number") or "").upper() == needle), None)
        if hit is None:
            raise HTTPException(404, f"not found: {code}")

        # Detail has the same media fields; refresh if list row is thin.
        metadata_id = hit.get("id")
        if metadata_id is not None:
            detail = await client.get(
                f"{AMANE}/api/metadata/{metadata_id}",
                headers={"Authorization": f"Bearer {TOKEN}"},
            )
            if detail.status_code == 200:
                hit = detail.json()

    cover = _first_url(
        hit.get("thumb_url"),
        hit.get("thumb_urls"),
        hit.get("poster_url"),
        hit.get("poster_urls"),
    )
    poster = _first_url(
        hit.get("poster_url"),
        hit.get("poster_urls"),
        hit.get("thumb_url"),
        hit.get("thumb_urls"),
    )
    return {
        "code": hit.get("number") or code,
        "title": hit.get("title") or "",
        "actors": hit.get("actors") or [],
        "studio": hit.get("studio") or "",
        "series": hit.get("series") or "",
        "release": hit.get("release") or "",
        "tags": hit.get("tags") or [],
        "plot": hit.get("plot") or "",
        "cover": cover,
        "poster": poster,
        "thumb": cover,
        "poster_url": poster,
        "thumb_url": cover,
        "poster_urls": _url_list(hit.get("poster_urls")),
        "thumb_urls": _url_list(hit.get("thumb_urls")),
        "extrafanart": _url_list(hit.get("extrafanart") or hit.get("extrafanart_urls")),
    }
