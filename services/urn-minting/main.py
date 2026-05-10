"""
URN:NBN:ID Minting Service
==========================
FastAPI application untuk minting (pendaftaran) URN:NBN:ID bagi dokumen
di sistem RERO-ILS. Mengikuti standar RFC 2141 (URN Syntax) dan
implementasi NBN (National Bibliography Number).

Integrasi:
  - RERO-ILS: menerima webhook saat dokumen dipublikasi
  - PostgreSQL: menyimpan registry URN ↔ URL mapping
  - Resolver: memberi tahu resolver tentang URN baru

Author: tgondo26
"""

import hashlib
import secrets
import re
from datetime import datetime, timezone
from typing import Optional

import asyncpg
from fastapi import FastAPI, HTTPException, Depends, Header, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from pydantic import BaseModel, HttpUrl, validator
from contextlib import asynccontextmanager
import httpx
import logging
import os

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

URN_PREFIX = os.getenv("URN_PREFIX", "urn:nbn:id")
NAMESPACE_CODE = os.getenv("NAMESPACE_CODE", "YOUR_NAMESPACE")
DATABASE_URL = os.getenv("DATABASE_URL", "postgresql+asyncpg://urn:urn_secret@urn-db/urn_nbn")
API_SECRET_KEY = os.getenv("API_SECRET_KEY", "change_me")
RERO_ILS_CALLBACK_URL = os.getenv("RERO_ILS_CALLBACK_URL", "")

# Convert SQLAlchemy URL to asyncpg format
DB_DSN = DATABASE_URL.replace("postgresql+asyncpg://", "postgresql://")

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Database pool
# ---------------------------------------------------------------------------

db_pool: Optional[asyncpg.Pool] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global db_pool
    logger.info("Connecting to database...")
    db_pool = await asyncpg.create_pool(DB_DSN, min_size=2, max_size=10)
    await init_db()
    logger.info("URN Minting Service ready.")
    yield
    await db_pool.close()
    logger.info("Database pool closed.")


async def init_db():
    async with db_pool.acquire() as conn:
        await conn.execute("""
            CREATE TABLE IF NOT EXISTS urn_registry (
                id SERIAL PRIMARY KEY,
                urn TEXT UNIQUE NOT NULL,
                document_pid TEXT UNIQUE NOT NULL,
                target_url TEXT NOT NULL,
                title TEXT,
                creator TEXT,
                publisher TEXT,
                publication_date TEXT,
                resource_type TEXT DEFAULT 'text',
                status TEXT DEFAULT 'active',
                minted_at TIMESTAMPTZ DEFAULT NOW(),
                updated_at TIMESTAMPTZ DEFAULT NOW(),
                metadata JSONB DEFAULT '{}'
            );

            CREATE TABLE IF NOT EXISTS urn_resolution_log (
                id SERIAL PRIMARY KEY,
                urn TEXT NOT NULL,
                resolved_to TEXT NOT NULL,
                resolver_ip TEXT,
                user_agent TEXT,
                resolved_at TIMESTAMPTZ DEFAULT NOW()
            );

            CREATE INDEX IF NOT EXISTS idx_urn ON urn_registry(urn);
            CREATE INDEX IF NOT EXISTS idx_doc_pid ON urn_registry(document_pid);
        """)


async def get_db():
    async with db_pool.acquire() as conn:
        yield conn


# ---------------------------------------------------------------------------
# Security
# ---------------------------------------------------------------------------

async def verify_api_key(x_api_key: str = Header(...)):
    if x_api_key != API_SECRET_KEY:
        raise HTTPException(status_code=401, detail="Invalid API Key")
    return x_api_key


# ---------------------------------------------------------------------------
# Models (Pydantic)
# ---------------------------------------------------------------------------

class MintRequest(BaseModel):
    """Request body untuk minting URN baru."""
    document_pid: str           # PID dokumen di RERO-ILS
    target_url: str             # URL target dokumen
    title: Optional[str] = None
    creator: Optional[str] = None
    publisher: Optional[str] = None
    publication_date: Optional[str] = None
    resource_type: Optional[str] = "text"
    metadata: Optional[dict] = {}

    @validator("document_pid")
    def validate_pid(cls, v):
        if not re.match(r"^[a-zA-Z0-9_\-]+$", v):
            raise ValueError("document_pid harus alphanumeric")
        return v

    @validator("target_url")
    def validate_url(cls, v):
        if not v.startswith(("http://", "https://")):
            raise ValueError("target_url harus diawali http:// atau https://")
        return v


class URNRecord(BaseModel):
    urn: str
    document_pid: str
    target_url: str
    title: Optional[str]
    creator: Optional[str]
    publisher: Optional[str]
    publication_date: Optional[str]
    resource_type: str
    status: str
    minted_at: datetime
    updated_at: datetime
    metadata: dict


class UpdateRequest(BaseModel):
    target_url: Optional[str] = None
    title: Optional[str] = None
    status: Optional[str] = None
    metadata: Optional[dict] = None


# ---------------------------------------------------------------------------
# URN Generation
# ---------------------------------------------------------------------------

def generate_urn(document_pid: str) -> str:
    """
    Generate URN:NBN:ID menggunakan format:
    urn:nbn:<country>:<namespace>-<checksum>

    Format mengikuti praktik perpustakaan nasional (DNB, KB, dll).
    Suffix dibuat dari hash PID dokumen untuk determinism + uniqueness.
    """
    # Buat suffix 8 karakter dari hash SHA-256 PID
    pid_hash = hashlib.sha256(document_pid.encode()).hexdigest()[:8]
    suffix = f"{NAMESPACE_CODE.lower()}-{pid_hash}"
    return f"{URN_PREFIX}:{suffix}"


def generate_unique_urn(document_pid: str, attempt: int = 0) -> str:
    """Generate URN dengan fallback jika collision."""
    if attempt == 0:
        return generate_urn(document_pid)
    # Tambahkan random suffix jika terjadi collision
    rand = secrets.token_hex(4)
    pid_hash = hashlib.sha256(f"{document_pid}{rand}".encode()).hexdigest()[:8]
    return f"{URN_PREFIX}:{NAMESPACE_CODE.lower()}-{pid_hash}"


# ---------------------------------------------------------------------------
# Background Tasks
# ---------------------------------------------------------------------------

async def notify_rero_ils(document_pid: str, urn: str):
    """Kirim callback ke RERO-ILS dengan URN yang baru dicetak."""
    if not RERO_ILS_CALLBACK_URL:
        return
    url = RERO_ILS_CALLBACK_URL.format(doc_pid=document_pid)
    payload = {"urn": urn, "minted_at": datetime.now(timezone.utc).isoformat()}
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.patch(url, json=payload)
            logger.info(f"RERO-ILS callback {document_pid}: HTTP {resp.status_code}")
    except Exception as e:
        logger.error(f"RERO-ILS callback gagal untuk {document_pid}: {e}")


# ---------------------------------------------------------------------------
# FastAPI App
# ---------------------------------------------------------------------------

app = FastAPI(
    title="URN:NBN:ID Minting Service",
    description=(
        "Layanan minting dan manajemen URN:NBN:ID untuk sistem perpustakaan. "
        "Terintegrasi dengan RERO-ILS dan mengikuti standar RFC 2141."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------

@app.get("/health", tags=["System"])
async def health():
    return {"status": "ok", "service": "urn-minting", "urn_prefix": URN_PREFIX}


@app.post("/api/v1/urn/mint", response_model=URNRecord, tags=["URN Minting"])
async def mint_urn(
    req: MintRequest,
    background_tasks: BackgroundTasks,
    db=Depends(get_db),
    _=Depends(verify_api_key),
):
    """
    Mint (cetak) URN:NBN:ID baru untuk sebuah dokumen.

    - Mengecek duplikasi berdasarkan document_pid
    - Menghasilkan URN deterministik dari PID
    - Menyimpan ke registry dan mengirim callback ke RERO-ILS
    """
    # Cek apakah dokumen sudah punya URN
    existing = await db.fetchrow(
        "SELECT urn FROM urn_registry WHERE document_pid = $1", req.document_pid
    )
    if existing:
        raise HTTPException(
            status_code=409,
            detail=f"Dokumen {req.document_pid} sudah memiliki URN: {existing['urn']}"
        )

    # Generate URN (retry jika collision)
    for attempt in range(3):
        urn = generate_unique_urn(req.document_pid, attempt)
        collision = await db.fetchrow("SELECT id FROM urn_registry WHERE urn = $1", urn)
        if not collision:
            break
    else:
        raise HTTPException(status_code=500, detail="Gagal generate URN unik setelah 3 percobaan")

    import json
    row = await db.fetchrow(
        """
        INSERT INTO urn_registry
            (urn, document_pid, target_url, title, creator, publisher,
             publication_date, resource_type, metadata)
        VALUES ($1,$2,$3,$4,$5,$6,$7,$8,$9)
        RETURNING *
        """,
        urn, req.document_pid, req.target_url, req.title, req.creator,
        req.publisher, req.publication_date, req.resource_type,
        json.dumps(req.metadata or {}),
    )

    logger.info(f"URN dicetak: {urn} → {req.target_url}")
    background_tasks.add_task(notify_rero_ils, req.document_pid, urn)

    return dict(row)


@app.get("/api/v1/urn/{urn:path}", response_model=URNRecord, tags=["URN Registry"])
async def get_urn(urn: str, db=Depends(get_db)):
    """Ambil detail record URN dari registry."""
    row = await db.fetchrow("SELECT * FROM urn_registry WHERE urn = $1", urn)
    if not row:
        raise HTTPException(status_code=404, detail=f"URN tidak ditemukan: {urn}")
    return dict(row)


@app.get("/api/v1/document/{document_pid}", response_model=URNRecord, tags=["URN Registry"])
async def get_urn_by_pid(document_pid: str, db=Depends(get_db)):
    """Ambil URN berdasarkan PID dokumen RERO-ILS."""
    row = await db.fetchrow(
        "SELECT * FROM urn_registry WHERE document_pid = $1", document_pid
    )
    if not row:
        raise HTTPException(status_code=404, detail=f"Tidak ada URN untuk dokumen: {document_pid}")
    return dict(row)


@app.patch("/api/v1/urn/{urn:path}", tags=["URN Management"])
async def update_urn(
    urn: str,
    req: UpdateRequest,
    db=Depends(get_db),
    _=Depends(verify_api_key),
):
    """Update URL target atau metadata URN yang sudah ada."""
    import json
    existing = await db.fetchrow("SELECT id FROM urn_registry WHERE urn = $1", urn)
    if not existing:
        raise HTTPException(status_code=404, detail=f"URN tidak ditemukan: {urn}")

    updates, values, idx = [], [], 1
    if req.target_url:
        updates.append(f"target_url = ${idx}"); values.append(req.target_url); idx += 1
    if req.title:
        updates.append(f"title = ${idx}"); values.append(req.title); idx += 1
    if req.status:
        updates.append(f"status = ${idx}"); values.append(req.status); idx += 1
    if req.metadata:
        updates.append(f"metadata = ${idx}"); values.append(json.dumps(req.metadata)); idx += 1

    if not updates:
        raise HTTPException(status_code=400, detail="Tidak ada field yang diupdate")

    updates.append(f"updated_at = NOW()")
    values.append(urn)
    query = f"UPDATE urn_registry SET {', '.join(updates)} WHERE urn = ${idx} RETURNING *"
    row = await db.fetchrow(query, *values)
    return dict(row)


@app.get("/api/v1/stats", tags=["System"])
async def stats(db=Depends(get_db), _=Depends(verify_api_key)):
    """Statistik registry URN."""
    total = await db.fetchval("SELECT COUNT(*) FROM urn_registry")
    active = await db.fetchval("SELECT COUNT(*) FROM urn_registry WHERE status = 'active'")
    resolutions = await db.fetchval("SELECT COUNT(*) FROM urn_resolution_log")
    return {
        "total_urns": total,
        "active_urns": active,
        "total_resolutions": resolutions,
        "namespace": NAMESPACE_CODE,
        "urn_prefix": URN_PREFIX,
    }


@app.get("/api/v1/urns", tags=["URN Registry"])
async def list_urns(
    limit: int = 20,
    offset: int = 0,
    status: Optional[str] = None,
    db=Depends(get_db),
    _=Depends(verify_api_key),
):
    """List semua URN dengan pagination."""
    where = "WHERE status = $3" if status else ""
    args = [limit, offset] + ([status] if status else [])
    rows = await db.fetch(
        f"SELECT * FROM urn_registry {where} ORDER BY minted_at DESC LIMIT $1 OFFSET $2",
        *args
    )
    return {"items": [dict(r) for r in rows], "limit": limit, "offset": offset}
