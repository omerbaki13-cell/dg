import os
import re
import secrets
import tempfile
from functools import lru_cache

from fastapi import FastAPI, Header, HTTPException, Query, Request
from fastapi.responses import RedirectResponse
from supabase import create_client

BUCKET = os.environ.get("SUPABASE_BUCKET", "files")
API_KEY = os.environ.get("API_KEY", "")
MAX_BYTES = int(os.environ.get("MAX_MB", "100")) * 1024 * 1024
SIGNED_URL_TTL = 300  # saniye

app = FastAPI(title="dg")


@lru_cache
def sb():
    return create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])


def check_key(key):
    if API_KEY and not secrets.compare_digest(key or "", API_KEY):
        raise HTTPException(401, "Geçersiz API anahtarı")


def get_row(code):
    res = sb().table("files").select("*").eq("code", code).limit(1).execute()
    if not res.data:
        raise HTTPException(404, "Dosya bulunamadı")
    return res.data[0]


@app.get("/health")
def health():
    return {"ok": True}


@app.put("/upload")
async def upload(request: Request, name: str = Query(..., max_length=255),
                 x_api_key: str | None = Header(default=None)):
    check_key(x_api_key)
    name = re.sub(r"[\\/\x00-\x1f]", "_", name).strip() or "dosya"
    code = secrets.token_urlsafe(6)
    token = secrets.token_urlsafe(16)
    size = 0
    with tempfile.NamedTemporaryFile() as tmp:
        async for chunk in request.stream():
            size += len(chunk)
            if size > MAX_BYTES:
                raise HTTPException(413, f"Dosya çok büyük (max {MAX_BYTES // 1024 // 1024} MB)")
            tmp.write(chunk)
        tmp.flush()
        if size == 0:
            raise HTTPException(400, "Boş dosya")
        sb().storage.from_(BUCKET).upload(
            path=code, file=tmp.name,
            file_options={"content-type": "application/octet-stream"},
        )
    sb().table("files").insert(
        {"code": code, "name": name, "size": size, "delete_token": token}
    ).execute()
    return {"code": code, "name": name, "size": size, "delete_token": token}


@app.get("/info/{code}")
def info(code: str):
    r = get_row(code)
    return {"code": r["code"], "name": r["name"], "size": r["size"], "created_at": r["created_at"]}


@app.get("/f/{code}")
def download(code: str):
    r = get_row(code)
    res = sb().storage.from_(BUCKET).create_signed_url(
        code, SIGNED_URL_TTL, {"download": r["name"]}
    )
    url = res.get("signedURL") or res.get("signedUrl") if isinstance(res, dict) else getattr(res, "signed_url", None)
    if not url:
        raise HTTPException(500, "İndirme bağlantısı oluşturulamadı")
    return RedirectResponse(url)


@app.delete("/f/{code}")
def delete(code: str, token: str = Query(...)):
    r = get_row(code)
    if not secrets.compare_digest(token, r["delete_token"]):
        raise HTTPException(403, "Silme anahtarı yanlış")
    sb().storage.from_(BUCKET).remove([code])
    sb().table("files").delete().eq("code", code).execute()
    return {"deleted": code}
