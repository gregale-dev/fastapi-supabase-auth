import os
from urllib.parse import urlsplit

import httpx
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import JSONResponse

app = FastAPI()
NO_STORE = {"Cache-Control": "private, no-store"}


def fail(status: int, detail: str) -> HTTPException:
    headers = dict(NO_STORE)
    if status == 401:
        headers["WWW-Authenticate"] = "Bearer"
    return HTTPException(status, detail, headers=headers)


def get_client() -> httpx.AsyncClient:
    url = os.environ.get("SUPABASE_URL", "").rstrip("/")
    key = os.environ.get("SUPABASE_PUBLISHABLE_KEY", "")
    parsed = urlsplit(url)
    if (parsed.scheme != "https" or not parsed.hostname or parsed.username
            or parsed.password or parsed.path or parsed.query or parsed.fragment
            or not key.startswith("sb_publishable_")):
        raise fail(500, "Set the Supabase HTTPS project URL and publishable key")
    return httpx.AsyncClient(
        base_url=url, headers={"apikey": key}, timeout=5.0, follow_redirects=False
    )


@app.get("/healthz")
async def health():
    return {"status": "ok"}


@app.get("/my-notes")
async def my_notes(authorization: str | None = Header(default=None)):
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token or len(token) > 8192 or any(c.isspace() for c in token):
        raise fail(401, "A Supabase user access token is required")
    headers = {"Authorization": f"Bearer {token}"}

    try:
        async with get_client() as client:
            user = await client.get("/auth/v1/user", headers=headers)
            if user.status_code in {401, 403}:
                raise fail(401, "Invalid or expired Supabase user access token")
            if user.status_code != 200 or not isinstance(user.json().get("id"), str):
                raise fail(502, "Supabase Auth did not return a user")
            rows = await client.get(
                "/rest/v1/gregale_guide_notes",
                headers=headers,
                params={"select": "title", "order": "id.asc", "limit": "20"},
            )
            if rows.status_code != 200:
                raise fail(502, "Supabase Data API could not read the guide table")
            data = rows.json()
            if not isinstance(data, list):
                raise fail(502, "The notes query did not return a list")
    except (httpx.RequestError, ValueError, AttributeError):
        raise fail(502, "Could not read Supabase") from None

    return JSONResponse({"notes": data}, headers=NO_STORE)
