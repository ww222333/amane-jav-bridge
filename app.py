import os

import httpx
from fastapi import FastAPI, HTTPException

AMANE = os.environ.get("AMANE_URL", "http://192.168.1.4:8000").rstrip("/")
TOKEN = os.environ.get("AMANE_TOKEN", "").strip()

app = FastAPI(title="Amane → Jav custom source bridge")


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

    return {
        "code": hit.get("number") or code,
        "title": hit.get("title") or "",
        "actors": hit.get("actors") or [],
        "studio": hit.get("studio") or "",
        "series": hit.get("series") or "",
        "release": hit.get("release") or "",
        "tags": hit.get("tags") or [],
        "plot": hit.get("plot") or "",
    }
