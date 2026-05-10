# RERO-ILS + URN:NBN:ID — Docker Stack

Setup lengkap **RERO-ILS**, **RERO-ILS-UI**, **RERO-MEF**, aplikasi **minting URN:NBN:ID**, dan **resolver** dengan Docker Compose orchestration, dirancang untuk berjalan di **Fedora Linux**.

```
┌─────────────────────────────────────────────────────────────────┐
│                        NGINX Reverse Proxy                      │
│  :80 / :443                                                     │
└────┬──────────────┬──────────────┬──────────────┬──────────────┘
     │              │              │              │
     ▼              ▼              ▼              ▼
┌─────────┐  ┌──────────┐  ┌───────────┐  ┌───────────┐
│RERO-ILS │  │RERO-ILS  │  │  URN      │  │   URN     │
│ Backend │  │   UI     │  │ Minting   │  │ Resolver  │
│ (Flask/ │  │(Angular) │  │(FastAPI)  │  │(FastAPI)  │
│Invenio) │  │          │  │           │  │           │
└────┬────┘  └──────────┘  └─────┬─────┘  └─────┬─────┘
     │                            │              │
     ▼                            ▼              ▼
┌─────────┐              ┌──────────────────────────┐
│RERO-MEF │              │     URN PostgreSQL DB     │
│(Entity  │              │   (urn_registry +         │
│  File)  │              │    resolution_log)        │
└─────────┘              └──────────────────────────┘
     │
     ▼
┌──────────────────────────────────────────────────┐
│ Infrastructure: PostgreSQL · ES · Redis · MQ     │
└──────────────────────────────────────────────────┘
```

## Komponen

| Service | Deskripsi | Port |
|---|---|---|
| `rero-ils` | Backend ILS berbasis Invenio/Flask | 5000 |
| `rero-ils-ui` | Frontend Angular | 4200 → :80 |
| `rero-mef` | Multilingual Entity File server | 5001 |
| `urn-minting` | FastAPI: minting URN:NBN:ID baru | 8080 |
| `urn-resolver` | FastAPI: resolusi URN ke URL | 8081 |
| `nginx` | Reverse proxy & SSL termination | 80/443 |
| `db` | PostgreSQL untuk RERO-ILS | 5432 |
| `elasticsearch` | Elasticsearch untuk RERO-ILS | 9200 |
| `redis` | Cache & Celery backend | 6379 |
| `rabbitmq` | Message broker Celery | 5672/15672 |
| `mef-db` | PostgreSQL untuk MEF | — |
| `urn-db` | PostgreSQL untuk URN registry | — |

## Prasyarat

- Fedora Linux 38+
- Docker Engine 24+
- Docker Compose v2+
- RAM minimal 8GB (rekomendasi 16GB)
- Disk minimal 20GB

### Install dependensi di Fedora

```bash
./scripts/manage.sh fedora-deps
```

## Cara Penggunaan

### 1. Clone & Setup

```bash
git clone https://github.com/tgondo26/project-rero-urn-nbn.git
cd project-rero-urn-nbn
./scripts/manage.sh setup
```

### 2. Konfigurasi `.env`

```bash
nano .env
```

Wajib dikonfigurasi:

```env
# Namespace dari perpustakaan nasional
NAMESPACE_CODE=pnri          # contoh: Perpustakaan Nasional RI

# URN Prefix
URN_PREFIX=urn:nbn:id

# Password database (gunakan yang kuat)
POSTGRES_PASSWORD=...
URN_POSTGRES_PASSWORD=...

# URL publik
RERO_ILS_PUBLIC_URL=https://katalog.perpusnas.go.id
RESOLVER_PUBLIC_URL=https://katalog.perpusnas.go.id/resolver
```

### 3. Build & Jalankan

```bash
./scripts/manage.sh build
./scripts/manage.sh start
```

### 4. Cek Status

```bash
./scripts/manage.sh status
./scripts/manage.sh logs urn-minting
```

## URN:NBN:ID — Workflow

### Mint URN Baru (API)

```bash
curl -X POST http://localhost/urn-api/mint \
  -H "Content-Type: application/json" \
  -H "X-Api-Key: YOUR_API_KEY" \
  -d '{
    "document_pid": "doc-12345",
    "target_url": "https://katalog.perpusnas.go.id/documents/doc-12345",
    "title": "Sejarah Nusantara",
    "creator": "Sutan Takdir Alisjahbana",
    "publisher": "Perpustakaan Nasional RI",
    "publication_date": "2024",
    "resource_type": "text"
  }'
```

Respons:
```json
{
  "urn": "urn:nbn:id:pnri-a1b2c3d4",
  "document_pid": "doc-12345",
  "target_url": "https://...",
  "minted_at": "2024-05-10T08:00:00Z",
  "status": "active"
}
```

### Resolusi URN

```bash
# Browser/HTTP redirect
curl -L http://localhost/resolver/urn:nbn:id:pnri-a1b2c3d4

# Metadata JSON
curl -H "Accept: application/json" \
     http://localhost/resolver/urn:nbn:id:pnri-a1b2c3d4

# Metadata JSON-LD / Dublin Core
curl -H "Accept: application/ld+json" \
     http://localhost/resolver/urn:nbn:id:pnri-a1b2c3d4
```

### Bulk Minting dari CSV

```bash
# Buat file data.csv:
# document_pid,target_url,title,creator,publisher,publication_date
# doc-001,https://...,Judul,Pengarang,Penerbit,2024

python3 scripts/mint_bulk.py \
  --file data.csv \
  --api-url http://localhost/urn-api \
  --api-key YOUR_KEY \
  --output hasil.json
```

## API Endpoints

### URN Minting Service (`/urn-api/`)

| Method | Path | Deskripsi |
|---|---|---|
| `POST` | `/mint` | Mint URN baru |
| `GET` | `/urn/{urn}` | Detail URN |
| `GET` | `/document/{pid}` | URN berdasarkan PID |
| `PATCH` | `/urn/{urn}` | Update URL target |
| `GET` | `/urns` | List semua URN |
| `GET` | `/stats` | Statistik registry |
| `GET` | `/docs` | Swagger UI |

### URN Resolver (`/resolver/`)

| Method | Path | Deskripsi |
|---|---|---|
| `GET` | `/resolver/{urn}` | Resolve → redirect |
| `GET` | `/resolver/{urn}?metadata=true` | Halaman metadata |
| `GET` | `/check/{urn}` | Check status URN |

## Backup

```bash
./scripts/manage.sh backup
# Backup disimpan di: ./backups/<timestamp>/
```

## Standar yang Diikuti

- **RFC 2141**: URN Syntax
- **RFC 3986**: URI Generic Syntax  
- **ISO 2146**: Registration authorities for bibliographic resources
- **Dublin Core**: Metadata dalam respons JSON-LD
- **NBN**: National Bibliography Number standard

## Referensi

- [RERO+ GitHub](https://github.com/rero)
- [RERO-ILS Documentation](https://ils.test.rero.ch/)
- [RFC 2141 — URN Syntax](https://tools.ietf.org/html/rfc2141)
- [DNB URN Service](https://www.dnb.de/urn)
- [Invenio Framework](https://inveniosoftware.org/)

## Lisensi

AGPL-3.0 — sesuai lisensi RERO-ILS upstream.

---

*Dikembangkan untuk integrasi sistem perpustakaan nasional Indonesia dengan standar URN:NBN internasional.*
