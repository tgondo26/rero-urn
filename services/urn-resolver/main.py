"""
URN:NBN:ID Resolver Service
============================
Layanan resolusi URN:NBN:ID — menerima permintaan URN dan melakukan
redirect ke URL target (dokumen di RERO-ILS atau URL lainnya).

Mengikuti standar:
  - RFC 2141: URN Syntax
  - RFC 3986: URI Generic Syntax
  - ISO 2146: Registration of Bibliographic Resources

Fitur:
  - HTTP 301/302 redirect ke URL target
  - Content negotiation (HTML vs JSON/RDF)
  - Pencatatan log resolusi
  - Mendukung format: urn:nbn:id:xxx dan nbn:id:xxx (shortform)

Author: tgondo26
"""

from datetime import datetime
import logging
import os
from typing import Optional

import asyncpg
from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import RedirectResponse, HTMLResponse, JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

URN_PREFIX = os.getenv("URN_PREFIX", "urn:nbn:id")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://urn:urn_secret@urn-db/urn_nbn")
RERO_ILS_BASE_URL = os.getenv("RERO_ILS_BASE_URL", "http://localhost")
RESOLVER_BASE_URL = os.getenv("RESOLVER_BASE_URL", "http://localhost/resolver")

DB_DSN = DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

db_pool: Optional[asyncpg.Pool] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global db_pool
    db_pool = await asyncpg.create_pool(DB_DSN, min_size=2, max_size=10)
    logger.info("URN Resolver Service ready.")
    yield
    await db_pool.close()


# ---------------------------------------------------------------------------
# FastAPI App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="URN:NBN:ID Resolver",
    description=(
        "Layanan resolusi URN:NBN:ID. Menerima URN dan me-redirect ke "
        "URL dokumen yang terdaftar di registry."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def normalize_urn(raw: str) -> str:
    """
    Normalisasi berbagai format input URN ke bentuk standar.

    Input yang diterima:
      - urn:nbn:id:pnri-abc12345        (format lengkap)
      - nbn:id:pnri-abc12345            (tanpa 'urn:')
      - pnri-abc12345                   (hanya suffix)
    """
    raw = raw.strip().lower()
    if raw.startswith("urn:nbn:"):
        return raw
    if raw.startswith("nbn:"):
        return f"urn:{raw}"
    # Asumsikan hanya suffix
    return f"{URN_PREFIX}:{raw}"


async def log_resolution(urn: str, resolved_to: str, ip: str, user_agent: str):
    """Catat setiap resolusi ke tabel log."""
    try:
        async with db_pool.acquire() as conn:
            await conn.execute(
                """
                INSERT INTO urn_resolution_log (urn, resolved_to, resolver_ip, user_agent)
                VALUES ($1, $2, $3, $4)
                """,
                urn, resolved_to, ip, user_agent
            )
    except Exception as e:
        logger.error(f"Gagal log resolusi: {e}")


def html_not_found(urn: str) -> HTMLResponse:
    """Halaman HTML untuk URN yang tidak ditemukan."""
    content = f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8">
  <title>URN Tidak Ditemukan</title>
  <style>
    body {{ font-family: Georgia, serif; max-width: 700px; margin: 80px auto; color: #333; }}
    h1 {{ color: #c0392b; }}
    code {{ background: #f4f4f4; padding: 2px 6px; border-radius: 3px; }}
    .footer {{ margin-top: 40px; font-size: 0.85em; color: #999; }}
  </style>
</head>
<body>
  <h1>404 — URN Tidak Ditemukan</h1>
  <p>URN <code>{urn}</code> tidak terdaftar dalam sistem.</p>
  <p>Kemungkinan penyebab:</p>
  <ul>
    <li>URN belum didaftarkan</li>
    <li>URN salah ketik atau format tidak valid</li>
    <li>Sumber daya telah dihapus</li>
  </ul>
  <p>Silakan hubungi perpustakaan untuk informasi lebih lanjut.</p>
  <div class="footer">URN:NBN:ID Resolver &mdash; {RESOLVER_BASE_URL}</div>
</body>
</html>"""
    return HTMLResponse(content=content, status_code=404)


def html_metadata(row: dict) -> HTMLResponse:
    """Halaman HTML metadata untuk content negotiation."""
    urn = row["urn"]
    content = f"""<!DOCTYPE html>
<html lang="id">
<head>
  <meta charset="UTF-8">
  <meta name="DC.identifier" content="{urn}">
  <meta name="DC.title" content="{row.get('title','') or ''}">
  <meta name="DC.creator" content="{row.get('creator','') or ''}">
  <meta name="DC.publisher" content="{row.get('publisher','') or ''}">
  <meta name="DC.date" content="{row.get('publication_date','') or ''}">
  <meta name="DC.type" content="{row.get('resource_type','text')}">
  <title>URN: {urn}</title>
  <style>
    body {{ font-family: Arial, sans-serif; max-width: 800px; margin: 60px auto; color: #222; }}
    table {{ width: 100%; border-collapse: collapse; margin: 20px 0; }}
    td, th {{ border: 1px solid #ddd; padding: 10px; text-align: left; }}
    th {{ background: #f0f0f0; width: 200px; }}
    a {{ color: #2980b9; }}
    .urn-badge {{ background: #2c3e50; color: white; padding: 8px 14px;
                  border-radius: 4px; font-family: monospace; font-size: 1.1em; }}
    .footer {{ margin-top: 40px; font-size: 0.8em; color: #999; }}
  </style>
</head>
<body>
  <h1>Metadata Sumber Daya</h1>
  <p><span class="urn-badge">{urn}</span></p>
  <table>
    <tr><th>URN</th><td><code>{urn}</code></td></tr>
    <tr><th>Judul</th><td>{row.get('title','') or '-'}</td></tr>
    <tr><th>Pencipta/Pengarang</th><td>{row.get('creator','') or '-'}</td></tr>
    <tr><th>Penerbit</th><td>{row.get('publisher','') or '-'}</td></tr>
    <tr><th>Tanggal Terbit</th><td>{row.get('publication_date','') or '-'}</td></tr>
    <tr><th>Jenis Sumber Daya</th><td>{row.get('resource_type','text')}</td></tr>
    <tr><th>Status</th><td>{row.get('status','active')}</td></tr>
    <tr><th>Tanggal Dicetak</th><td>{row.get('minted_at','')}</td></tr>
    <tr><th>URL Target</th><td><a href="{row['target_url']}">{row['target_url']}</a></td></tr>
  </table>
  <p><a href="{row['target_url']}">→ Akses Dokumen</a></p>
  <div class="footer">URN:NBN:ID Resolver &mdash; {RESOLVER_BASE_URL}</div>
</body>
</html>"""
    return HTMLResponse(content=content, status_code=200)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health", tags=["System"])
async def health():
    return {"status": "ok", "service": "urn-resolver"}


@app.get("/resolver/{urn:path}", tags=["Resolver"])
async def resolve_urn(urn: str, request: Request, metadata: bool = False):
    """
    Resolusi URN:NBN:ID.

    - Redirect 302 ke URL target secara default
    - ?metadata=true → tampilkan halaman metadata HTML
    - Accept: application/json → kembalikan JSON
    - Accept: application/rdf+xml → kembalikan metadata JSON-LD

    Format URN yang diterima:
      /resolver/urn:nbn:id:pnri-abc12345
      /resolver/nbn:id:pnri-abc12345
      /resolver/pnri-abc12345
    """
    normalized = normalize_urn(urn)
    logger.info(f"Resolusi: {urn} → {normalized}")

    async with db_pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT * FROM urn_registry WHERE urn = $1 AND status = 'active'", normalized
        )

    if not row:
        accept = request.headers.get("accept", "")
        if "application/json" in accept:
            raise HTTPException(status_code=404, detail=f"URN tidak ditemukan: {normalized}")
        return html_not_found(normalized)

    row_dict = dict(row)
    target = row_dict["target_url"]

    # Log resolusi di background
    ip = request.client.host if request.client else "unknown"
    user_agent = request.headers.get("user-agent", "")

    accept = request.headers.get("accept", "")

    # Content negotiation
    if metadata or "text/html" in accept and "application/json" not in accept:
        if metadata:
            await log_resolution(normalized, target, ip, user_agent)
            return html_metadata(row_dict)

    if "application/json" in accept or "application/ld+json" in accept:
        await log_resolution(normalized, target, ip, user_agent)
        return JSONResponse({
            "@context": {
                "dc": "http://purl.org/dc/elements/1.1/",
                "schema": "https://schema.org/",
                "urn": str(normalized),
            },
            "urn": normalized,
            "dc:title": row_dict.get("title"),
            "dc:creator": row_dict.get("creator"),
            "dc:publisher": row_dict.get("publisher"),
            "dc:date": row_dict.get("publication_date"),
            "dc:type": row_dict.get("resource_type"),
            "dc:identifier": normalized,
            "schema:url": target,
            "minted_at": str(row_dict.get("minted_at", "")),
            "status": row_dict.get("status"),
        })

    await log_resolution(normalized, target, ip, user_agent)
    return RedirectResponse(url=target, status_code=302)


@app.get("/check/{urn:path}", tags=["Resolver"])
async def check_urn(urn: str):
    """Check status URN tanpa melakukan redirect."""
    normalized = normalize_urn(urn)
    async with db_pool.acquire() as conn:
        row = await conn.fetchrow(
            "SELECT urn, status, target_url, minted_at FROM urn_registry WHERE urn = $1",
            normalized
        )
    if not row:
        return JSONResponse({"exists": False, "urn": normalized}, status_code=404)
    return {"exists": True, **dict(row)}
