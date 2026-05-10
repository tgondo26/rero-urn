# Panduan Instalasi — RERO-ILS + URN:NBN:ID Stack

Panduan ini mencakup instalasi lengkap di **Windows 10/11** dan **Ubuntu 20.04/22.04/24.04 LTS**.

---

## Daftar Isi

- [Persyaratan Sistem](#persyaratan-sistem)
- [Instalasi di Windows](#instalasi-di-windows)
  - [1. Install WSL2](#1-install-wsl2)
  - [2. Install Docker Desktop](#2-install-docker-desktop)
  - [3. Install Git dan Tools](#3-install-git-dan-tools)
  - [4. Clone Project](#4-clone-project-windows)
  - [5. Konfigurasi .env](#5-konfigurasi-env-windows)
  - [6. Jalankan Stack](#6-jalankan-stack-windows)
  - [7. Verifikasi](#7-verifikasi-windows)
  - [Troubleshooting Windows](#troubleshooting-windows)
- [Instalasi di Ubuntu](#instalasi-di-ubuntu)
  - [1. Update Sistem](#1-update-sistem)
  - [2. Install Docker Engine](#2-install-docker-engine)
  - [3. Install Docker Compose](#3-install-docker-compose)
  - [4. Install Git dan Tools](#4-install-git-dan-tools-ubuntu)
  - [5. Clone Project](#5-clone-project-ubuntu)
  - [6. Konfigurasi .env](#6-konfigurasi-env-ubuntu)
  - [7. Jalankan Stack](#7-jalankan-stack-ubuntu)
  - [8. Verifikasi](#8-verifikasi-ubuntu)
  - [9. Setup Systemd (Autostart)](#9-setup-systemd-autostart)
  - [Troubleshooting Ubuntu](#troubleshooting-ubuntu)
- [Konfigurasi URN:NBN:ID](#konfigurasi-urnnbnid)
- [Akses Layanan](#akses-layanan)
- [Perintah Manajemen](#perintah-manajemen)

---

## Persyaratan Sistem

| Komponen | Minimum | Rekomendasi |
|---|---|---|
| CPU | 4 core | 8 core |
| RAM | 8 GB | 16 GB |
| Disk | 20 GB SSD | 50 GB SSD |
| OS Windows | Windows 10 21H2+ / Windows 11 | Windows 11 |
| OS Ubuntu | Ubuntu 20.04 LTS | Ubuntu 22.04 / 24.04 LTS |
| Docker | 24.0+ | latest |
| Docker Compose | v2.0+ | latest |
| Python | 3.10+ | 3.11 |
| Git | 2.30+ | latest |

> **Catatan Elasticsearch**: Membutuhkan minimal **4 GB RAM tersedia** untuk container ES. Jika RAM kurang, kurangi `ES_JAVA_OPTS` di `docker-compose.yml`.

---

## Instalasi di Windows

### 1. Install WSL2

WSL2 (Windows Subsystem for Linux) **sangat direkomendasikan** untuk performa Docker yang optimal.

Buka **PowerShell sebagai Administrator**:

```powershell
# Enable WSL2
wsl --install

# Set default ke WSL2
wsl --set-default-version 2

# Install Ubuntu 22.04 di WSL2
wsl --install -d Ubuntu-22.04
```

Restart komputer setelah proses selesai. Saat pertama kali masuk Ubuntu, buat username dan password WSL.

Verifikasi:
```powershell
wsl --list --verbose
# Hasilnya harus menunjukkan Ubuntu-22.04 dengan VERSION 2
```

### 2. Install Docker Desktop

1. Download **Docker Desktop for Windows** dari:
   👉 https://www.docker.com/products/docker-desktop/

2. Jalankan installer, pastikan centang:
   - ✅ **Use WSL 2 instead of Hyper-V**
   - ✅ **Add shortcut to desktop**

3. Setelah install, buka Docker Desktop → **Settings**:
   - **General** → centang ✅ *Use the WSL 2 based engine*
   - **Resources → WSL Integration** → aktifkan untuk **Ubuntu-22.04**
   - **Resources → Memory** → set minimal **6 GB**

4. Klik **Apply & Restart**

Verifikasi di PowerShell atau WSL terminal:
```bash
docker --version
docker compose version
```

### 3. Install Git dan Tools

Di **Windows** (PowerShell):
```powershell
# Install Winget jika belum ada (Windows 11 sudah built-in)
# Install Git
winget install Git.Git

# Install Python
winget install Python.Python.3.11

# Install Windows Terminal (direkomendasikan)
winget install Microsoft.WindowsTerminal
```

Di **WSL2 Ubuntu** (direkomendasikan untuk menjalankan project):
```bash
sudo apt update && sudo apt install -y git python3 python3-pip curl wget
```

### 4. Clone Project (Windows)

**Gunakan WSL2 terminal** untuk langkah selanjutnya — lebih stabil dan cepat daripada PowerShell untuk Docker.

Buka **Windows Terminal** → pilih **Ubuntu-22.04**:

```bash
# Buat direktori kerja di home WSL2 (BUKAN di /mnt/c/ — lebih lambat)
mkdir -p ~/projects && cd ~/projects

# Clone repository
git clone https://github.com/tgondo26/project-rero-urn-nbn.git
cd project-rero-urn-nbn

# Beri permission pada script manajemen
chmod +x scripts/manage.sh scripts/mint_bulk.py
```

> ⚠️ **Penting**: Jangan simpan project di `/mnt/c/` (drive Windows). Gunakan home directory WSL2 (`~/`) untuk performa maksimal.

### 5. Konfigurasi .env (Windows)

```bash
# Salin template
cp .env.example .env

# Edit dengan nano (di WSL2)
nano .env
```

Atau edit dengan **VS Code** (jika terinstall):
```bash
code .env
```

Sesuaikan nilai berikut:

```env
# Namespace perpustakaan Anda (koordinasi dengan perpustakaan nasional)
NAMESPACE_CODE=pnri

# Prefix URN sesuai negara
URN_PREFIX=urn:nbn:id

# Password — WAJIB diganti sebelum production!
POSTGRES_PASSWORD=password_kuat_db_rero
MEF_POSTGRES_PASSWORD=password_kuat_db_mef
URN_POSTGRES_PASSWORD=password_kuat_db_urn
RABBITMQ_PASSWORD=password_kuat_rabbitmq

# API Key untuk URN Minting
URN_API_KEY=api_key_rahasia_panjang

# URL publik (untuk development bisa localhost)
RERO_ILS_PUBLIC_URL=http://localhost
RESOLVER_PUBLIC_URL=http://localhost/resolver
```

### 6. Jalankan Stack (Windows)

Dari **WSL2 terminal** di direktori project:

```bash
# Build semua Docker image (pertama kali: ~10-20 menit)
docker compose build

# Jalankan semua service
docker compose up -d

# Pantau proses startup (Ctrl+C untuk keluar dari log)
docker compose logs -f
```

Atau gunakan script manajemen:
```bash
./scripts/manage.sh start
```

### 7. Verifikasi (Windows)

```bash
# Cek semua container berjalan
docker compose ps

# Health check services
curl http://localhost/urn-api/health
curl http://localhost:8081/health
```

Buka browser di Windows:
- RERO-ILS UI: http://localhost
- URN Minting API Docs: http://localhost/urn-api/docs
- RabbitMQ Management: http://localhost:15672

---

### Troubleshooting Windows

**❌ `docker: command not found` di WSL2**
```bash
# Pastikan Docker Desktop WSL Integration aktif
# Docker Desktop → Settings → Resources → WSL Integration → Ubuntu-22.04 ✅
```

**❌ Elasticsearch gagal start (`max virtual memory areas` error)**

Di PowerShell (sebagai Administrator):
```powershell
# Buka file WSL config
notepad "$env:USERPROFILE\.wslconfig"
```
Tambahkan:
```ini
[wsl2]
kernelCommandLine = sysctl.vm.max_map_count=262144
```
Restart WSL: `wsl --shutdown` lalu buka kembali terminal WSL.

**❌ Port sudah dipakai**
```bash
# Cek port yang konflik
netstat -ano | findstr :5432    # PowerShell
# Ganti port di docker-compose.yml jika perlu
```

**❌ Volume mount error (path Windows)**

Pastikan path di `docker-compose.yml` menggunakan format Linux (otomatis di WSL2). Jangan jalankan `docker compose` dari PowerShell langsung — selalu dari WSL2 terminal.

**❌ Performa lambat**

Pastikan project ada di filesystem WSL2 (`~/`) bukan di `/mnt/c/`. Ini perbedaan performa yang signifikan.

---

## Instalasi di Ubuntu

### 1. Update Sistem

```bash
sudo apt update && sudo apt upgrade -y
sudo apt install -y ca-certificates curl gnupg lsb-release software-properties-common
```

### 2. Install Docker Engine

```bash
# Tambah Docker GPG key
sudo install -m 0755 -d /etc/apt/keyrings
curl -fsSL https://download.docker.com/linux/ubuntu/gpg | \
    sudo gpg --dearmor -o /etc/apt/keyrings/docker.gpg
sudo chmod a+r /etc/apt/keyrings/docker.gpg

# Tambah repository Docker
echo \
  "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.gpg] \
  https://download.docker.com/linux/ubuntu \
  $(lsb_release -cs) stable" | \
  sudo tee /etc/apt/sources.list.d/docker.list > /dev/null

# Install Docker Engine
sudo apt update
sudo apt install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin

# Aktifkan dan start Docker
sudo systemctl enable docker
sudo systemctl start docker

# Tambah user ke grup docker (agar tidak perlu sudo)
sudo usermod -aG docker $USER

# Apply perubahan grup (atau logout & login ulang)
newgrp docker
```

Verifikasi:
```bash
docker --version
# Docker version 25.x.x, build xxxxx

docker run hello-world
```

### 3. Install Docker Compose

```bash
# Install Docker Compose plugin (v2 — recommended)
sudo apt install -y docker-compose-plugin

# Verifikasi
docker compose version
# Docker Compose version v2.x.x
```

Jika versi lama (v1) masih terinstall:
```bash
# Hapus versi lama
sudo apt remove docker-compose

# Install versi baru
sudo curl -SL "https://github.com/docker/compose/releases/latest/download/docker-compose-linux-$(uname -m)" \
    -o /usr/local/bin/docker-compose
sudo chmod +x /usr/local/bin/docker-compose
```

### 4. Install Git dan Tools (Ubuntu)

```bash
sudo apt install -y \
    git \
    python3 \
    python3-pip \
    python3-venv \
    curl \
    wget \
    nano \
    htop \
    net-tools \
    openssl

# Verifikasi
git --version
python3 --version
```

### 5. Clone Project (Ubuntu)

```bash
# Buat direktori kerja
mkdir -p ~/projects && cd ~/projects

# Clone repository
git clone https://github.com/tgondo26/project-rero-urn-nbn.git
cd project-rero-urn-nbn

# Beri permission pada script
chmod +x scripts/manage.sh scripts/mint_bulk.py
```

### 6. Konfigurasi .env (Ubuntu)

```bash
# Salin template
cp .env.example .env

# Generate secret keys otomatis
sed -i "s/change_me_very_long_random_secret_key_here/$(openssl rand -hex 32)/" .env
sed -i "s/change_me_mef_secret_key/$(openssl rand -hex 32)/" .env
sed -i "s/change_me_urn_api_key_secret/$(openssl rand -hex 24)/" .env

# Edit manual untuk password dan namespace
nano .env
```

Konfigurasi penting di `.env`:

```env
# === WAJIB DIKONFIGURASI ===

# Namespace perpustakaan (koordinasi dengan perpustakaan nasional)
NAMESPACE_CODE=pnri                    # contoh: pnri, ugm, ui, dll

# Password database — GANTI dengan password kuat!
POSTGRES_PASSWORD=GantiDenganPasswordKuat123!
MEF_POSTGRES_PASSWORD=GantiPasswordMEF456!
URN_POSTGRES_PASSWORD=GantiPasswordURN789!
RABBITMQ_PASSWORD=GantiPasswordMQ012!

# URL publik (sesuaikan dengan domain Anda)
RERO_ILS_PUBLIC_URL=http://localhost          # production: https://domain.anda
RESOLVER_PUBLIC_URL=http://localhost/resolver  # production: https://domain.anda/resolver

# === OPSIONAL ===
FLASK_ENV=development   # ganti ke production untuk deployment
```

#### Konfigurasi vm.max_map_count untuk Elasticsearch

Elasticsearch membutuhkan setting kernel khusus:

```bash
# Temporary (hilang setelah reboot)
sudo sysctl -w vm.max_map_count=262144

# Permanent (persisten setelah reboot) — WAJIB untuk production
echo "vm.max_map_count=262144" | sudo tee -a /etc/sysctl.conf
sudo sysctl -p
```

Verifikasi:
```bash
cat /proc/sys/vm/max_map_count
# Harus menampilkan: 262144
```

### 7. Jalankan Stack (Ubuntu)

```bash
# Menggunakan script manajemen
./scripts/manage.sh start

# ATAU langsung dengan docker compose
docker compose up -d

# Pantau log startup (Elasticsearch butuh ~30-60 detik)
docker compose logs -f

# Tunggu semua container healthy
watch -n 3 docker compose ps
```

Output yang diharapkan (semua `healthy`):
```
NAME                  STATUS
rero_postgres         running (healthy)
rero_elasticsearch    running (healthy)
rero_redis            running (healthy)
rero_rabbitmq         running (healthy)
rero_mef_postgres     running (healthy)
rero_mef_elasticsearch running (healthy)
rero_urn_postgres     running (healthy)
rero_ils_app          running (healthy)
rero_ils_ui           running
rero_mef_app          running (healthy)
rero_urn_minting      running (healthy)
rero_urn_resolver     running (healthy)
rero_nginx            running
```

### 8. Verifikasi (Ubuntu)

```bash
# Cek semua service
docker compose ps

# Health check individual
curl -s http://localhost/urn-api/health | python3 -m json.tool
curl -s http://localhost:8081/health | python3 -m json.tool

# Test mint URN pertama
source .env
curl -s -X POST http://localhost/urn-api/mint \
    -H "Content-Type: application/json" \
    -H "X-Api-Key: $URN_API_KEY" \
    -d '{
        "document_pid": "test-001",
        "target_url": "http://localhost/documents/test-001",
        "title": "Dokumen Test Pertama",
        "creator": "Nama Pengarang",
        "publisher": "Perpustakaan Test",
        "publication_date": "2024"
    }' | python3 -m json.tool

# Test resolver
curl -v http://localhost/resolver/urn:nbn:id:pnri-xxxxxxxx
```

### 9. Setup Systemd (Autostart)

Agar stack otomatis berjalan saat server reboot:

```bash
# Buat file service systemd
sudo nano /etc/systemd/system/rero-stack.service
```

Isi file:
```ini
[Unit]
Description=RERO-ILS + URN:NBN:ID Docker Stack
Requires=docker.service
After=docker.service network-online.target
Wants=network-online.target

[Service]
Type=oneshot
RemainAfterExit=yes
WorkingDirectory=/home/preservasi/projects/project-rero-urn-nbn
ExecStart=/usr/bin/docker compose up -d
ExecStop=/usr/bin/docker compose down
TimeoutStartSec=300
User=preservasi
Group=preservasi

[Install]
WantedBy=multi-user.target
```

> Ganti `preservasi` dengan username Ubuntu Anda.

```bash
# Aktifkan service
sudo systemctl daemon-reload
sudo systemctl enable rero-stack.service
sudo systemctl start rero-stack.service

# Cek status
sudo systemctl status rero-stack.service
```

---

### Troubleshooting Ubuntu

**❌ Elasticsearch gagal start**
```bash
# Cek error log
docker compose logs elasticsearch

# Paling umum: vm.max_map_count terlalu kecil
sudo sysctl -w vm.max_map_count=262144

# Jika RAM terbatas, kurangi heap ES di docker-compose.yml:
# "ES_JAVA_OPTS=-Xms256m -Xmx256m"
```

**❌ Permission denied pada Docker**
```bash
# Pastikan user sudah di grup docker
groups $USER | grep docker

# Jika belum:
sudo usermod -aG docker $USER
newgrp docker
# Atau logout dan login ulang
```

**❌ Port 80 sudah dipakai (Apache/Nginx lain)**
```bash
# Cek service yang memakai port 80
sudo ss -tlnp | grep :80
sudo systemctl stop apache2   # atau nginx
sudo systemctl disable apache2

# Atau ganti port di docker-compose.yml:
# ports:
#   - "8888:80"   # akses via http://localhost:8888
```

**❌ Container URN Minting / Resolver gagal connect ke DB**
```bash
# Cek database sudah ready
docker compose logs urn-db

# Restart service setelah DB siap
docker compose restart urn-minting urn-resolver
```

**❌ `docker compose` not found (Ubuntu lama)**
```bash
# Cek versi
docker-compose --version   # v1, pakai tanda hubung

# Untuk v1, ganti semua perintah:
docker-compose up -d       # bukan: docker compose up -d
```

**❌ Build gagal karena network/timeout**
```bash
# Retry dengan --no-cache
docker compose build --no-cache

# Atau build service satu per satu
docker compose build urn-minting
docker compose build urn-resolver
```

---

## Konfigurasi URN:NBN:ID

### Format URN yang Dihasilkan

```
urn:nbn:id:<namespace>-<hash8char>

Contoh:
  urn:nbn:id:pnri-a1b2c3d4    ← Perpustakaan Nasional RI
  urn:nbn:id:ugm-e5f6g7h8     ← Universitas Gadjah Mada
  urn:nbn:id:ui-i9j0k1l2      ← Universitas Indonesia
```

### Mendapatkan Namespace Resmi

Untuk penggunaan produksi, namespace harus didaftarkan ke **otoritas nasional**. Di Indonesia, koordinasikan dengan **Perpustakaan Nasional RI (PNRI)** selaku Registration Authority untuk URN:NBN:ID.

Referensi:
- ISO 2146 — Registration of Bibliographic Resources
- IFLA Guidelines for National Bibliographies
- RFC 3188 — Using National Bibliography Numbers as URNs

### Konfigurasi Namespace di .env

```env
# Contoh namespace berbagai institusi
NAMESPACE_CODE=pnri     # Perpustakaan Nasional RI
# NAMESPACE_CODE=ugm    # Universitas Gadjah Mada
# NAMESPACE_CODE=ui     # Universitas Indonesia
# NAMESPACE_CODE=ipb    # Institut Pertanian Bogor
```

---

## Akses Layanan

Setelah stack berjalan, akses via browser atau API:

| Layanan | URL | Keterangan |
|---|---|---|
| RERO-ILS UI | http://localhost | Frontend Angular |
| RERO-ILS API | http://localhost/api/ | REST API backend |
| URN Minting API | http://localhost/urn-api/ | API minting URN |
| URN Minting Docs | http://localhost/urn-api/docs | Swagger UI |
| URN Resolver | http://localhost/resolver/{urn} | Resolusi publik |
| RERO-MEF | http://localhost/mef/ | Entity File API |
| RabbitMQ Dashboard | http://localhost:15672 | user: `rero` |
| Elasticsearch | http://localhost:9200 | Direct ES API |

---

## Perintah Manajemen

### Menggunakan Script (Linux/WSL2)

```bash
./scripts/manage.sh start         # Jalankan stack
./scripts/manage.sh stop          # Hentikan stack
./scripts/manage.sh restart       # Restart stack
./scripts/manage.sh status        # Lihat status container
./scripts/manage.sh logs          # Semua log
./scripts/manage.sh logs urn-minting  # Log service tertentu
./scripts/manage.sh backup        # Backup semua database
./scripts/manage.sh mint-urn      # Mint URN manual (interaktif)
./scripts/manage.sh test-resolver # Test resolusi URN
```

### Docker Compose Langsung

```bash
# Start / Stop
docker compose up -d
docker compose down

# Restart satu service
docker compose restart urn-minting

# Lihat log real-time
docker compose logs -f urn-resolver

# Masuk ke container
docker compose exec urn-minting bash
docker compose exec db psql -U rero rero_ils

# Hapus semua data (hati-hati!)
docker compose down -v
```

### Bulk Minting dari CSV

```bash
# Buat file data.csv dengan format:
# document_pid,target_url,title,creator,publisher,publication_date,resource_type

# Jalankan bulk minting
python3 scripts/mint_bulk.py \
    --file data.csv \
    --api-url http://localhost/urn-api \
    --api-key $URN_API_KEY \
    --output hasil_minting.json

# Dry run (simulasi tanpa minting sungguhan)
python3 scripts/mint_bulk.py \
    --file data.csv \
    --api-url http://localhost/urn-api \
    --api-key $URN_API_KEY \
    --dry-run
```

---

## Perbedaan Windows vs Ubuntu — Ringkasan

| Aspek | Windows (WSL2) | Ubuntu Native |
|---|---|---|
| Docker Engine | Docker Desktop | Docker Engine CE |
| Terminal | WSL2 (Ubuntu) | Bash/Zsh native |
| Lokasi project | `~/projects/` di WSL2 | `~/projects/` |
| `vm.max_map_count` | Via `.wslconfig` | Via `/etc/sysctl.conf` |
| Autostart | Docker Desktop startup | Systemd service |
| Performa I/O | Baik (jika di WSL2 FS) | Optimal |
| Script `manage.sh` | Di WSL2 terminal | Langsung |
| Port akses | `localhost` dari Windows | `localhost` |

---

*Panduan ini disusun untuk RERO-ILS + URN:NBN:ID Stack — tgondo26*
*Terakhir diperbarui: Mei 2026*
