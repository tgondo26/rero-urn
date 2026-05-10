#!/usr/bin/env bash
# =============================================================================
# RERO-ILS + URN:NBN:ID Stack - Setup & Management Script
# Platform: Fedora Linux
# Author: tgondo26
# =============================================================================

set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"
COMPOSE_FILE="$PROJECT_DIR/docker-compose.yml"
ENV_FILE="$PROJECT_DIR/.env"

# ANSI colors
RED='\033[0;31m'; GREEN='\033[0;32m'; YELLOW='\033[1;33m'
BLUE='\033[0;34m'; CYAN='\033[0;36m'; NC='\033[0m'

log()    { echo -e "${GREEN}[✓]${NC} $*"; }
warn()   { echo -e "${YELLOW}[!]${NC} $*"; }
error()  { echo -e "${RED}[✗]${NC} $*" >&2; }
header() { echo -e "\n${CYAN}━━━ $* ━━━${NC}"; }

usage() {
cat <<EOF
${CYAN}RERO-ILS + URN:NBN:ID Stack Manager${NC}

Penggunaan: $0 <command>

Commands:
  setup         Persiapan awal: cek dependensi, buat .env, buat direktori
  start         Jalankan seluruh stack
  stop          Hentikan seluruh stack
  restart       Restart seluruh stack
  status        Tampilkan status semua container
  logs [svc]    Tampilkan log (opsional: nama service)
  build         Build ulang semua image Docker
  mint-urn      Mint URN:NBN:ID baru secara manual
  test-resolver Test resolusi URN
  backup        Backup semua database
  fedora-deps   Install dependensi sistem di Fedora
  help          Tampilkan bantuan ini
EOF
}

check_deps() {
    header "Cek Dependensi"
    local missing=()
    for cmd in docker docker-compose curl git; do
        if command -v "$cmd" &>/dev/null; then
            log "$cmd tersedia ($(command -v $cmd))"
        else
            error "$cmd tidak ditemukan"
            missing+=("$cmd")
        fi
    done
    [[ ${#missing[@]} -gt 0 ]] && {
        error "Dependensi berikut belum terinstall: ${missing[*]}"
        warn "Jalankan: $0 fedora-deps"
        exit 1
    }
}

fedora_deps() {
    header "Install Dependensi Fedora"
    sudo dnf update -y
    sudo dnf install -y docker docker-compose git curl wget

    # Docker rootless setup
    sudo systemctl enable --now docker
    sudo usermod -aG docker "$USER"

    log "Dependensi terinstall. Silakan logout & login ulang untuk grup docker."
}

setup_env() {
    header "Setup Environment"
    if [[ -f "$ENV_FILE" ]]; then
        warn ".env sudah ada. Buat backup dan skip."
        cp "$ENV_FILE" "$ENV_FILE.bak.$(date +%Y%m%d_%H%M%S)"
        return
    fi
    cp "$PROJECT_DIR/.env.example" "$ENV_FILE"
    log ".env dibuat dari template."
    warn "Edit $ENV_FILE dan set password & konfigurasi sebelum menjalankan stack!"

    # Generate random secret keys
    sed -i "s/change_me_very_long_random_secret_key_here/$(openssl rand -hex 32)/" "$ENV_FILE"
    sed -i "s/change_me_mef_secret_key/$(openssl rand -hex 32)/" "$ENV_FILE"
    sed -i "s/change_me_urn_api_key_secret/$(openssl rand -hex 24)/" "$ENV_FILE"
    log "Secret keys di-generate secara acak."
}

setup() {
    header "Setup Project RERO-ILS + URN:NBN:ID"
    check_deps
    setup_env
    mkdir -p "$PROJECT_DIR/docker/postgres"
    log "Direktori siap."
    warn "Langkah selanjutnya:"
    echo "  1. Edit $ENV_FILE — set URN_PREFIX, NAMESPACE_CODE, password"
    echo "  2. Jalankan: $0 build"
    echo "  3. Jalankan: $0 start"
}

start_stack() {
    header "Menjalankan Stack"
    [[ ! -f "$ENV_FILE" ]] && { error ".env tidak ditemukan. Jalankan: $0 setup"; exit 1; }
    docker-compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" up -d
    echo ""
    log "Stack berjalan. Endpoints:"
    echo "  RERO-ILS UI   → http://localhost"
    echo "  RERO-ILS API  → http://localhost/api/"
    echo "  RERO-MEF      → http://localhost/mef/"
    echo "  URN Minting   → http://localhost/urn-api/"
    echo "  URN Resolver  → http://localhost/resolver/<urn>"
    echo "  RabbitMQ Mgmt → http://localhost:15672"
}

stop_stack() {
    header "Menghentikan Stack"
    docker-compose -f "$COMPOSE_FILE" down
    log "Stack dihentikan."
}

restart_stack() {
    stop_stack
    start_stack
}

show_status() {
    header "Status Container"
    docker-compose -f "$COMPOSE_FILE" ps
}

show_logs() {
    local service="${1:-}"
    if [[ -n "$service" ]]; then
        docker-compose -f "$COMPOSE_FILE" logs -f "$service"
    else
        docker-compose -f "$COMPOSE_FILE" logs -f
    fi
}

build_images() {
    header "Build Docker Images"
    docker-compose -f "$COMPOSE_FILE" --env-file "$ENV_FILE" build --no-cache
    log "Build selesai."
}

mint_urn() {
    header "Mint URN:NBN:ID Manual"
    source "$ENV_FILE" 2>/dev/null || true

    read -p "Document PID (contoh: doc-001): " DOC_PID
    read -p "Target URL dokumen: " TARGET_URL
    read -p "Judul dokumen: " TITLE
    read -p "Pengarang: " CREATOR

    local API_URL="http://localhost/urn-api/mint"
    local PAYLOAD
    PAYLOAD=$(cat <<EOF
{
  "document_pid": "$DOC_PID",
  "target_url": "$TARGET_URL",
  "title": "$TITLE",
  "creator": "$CREATOR"
}
EOF
)
    echo "Mengirim request ke $API_URL..."
    curl -s -X POST "$API_URL" \
        -H "Content-Type: application/json" \
        -H "X-Api-Key: ${URN_API_KEY:-change_me}" \
        -d "$PAYLOAD" | python3 -m json.tool
}

test_resolver() {
    header "Test URN Resolver"
    read -p "Masukkan URN (contoh: urn:nbn:id:pnri-abc12345): " URN
    echo ""
    echo "--- Test redirect (curl -L) ---"
    curl -v -L "http://localhost/resolver/$URN" 2>&1 | head -30
    echo ""
    echo "--- Test JSON response ---"
    curl -s -H "Accept: application/json" "http://localhost/resolver/$URN" | python3 -m json.tool
}

backup_dbs() {
    header "Backup Database"
    local BACKUP_DIR="$PROJECT_DIR/backups/$(date +%Y%m%d_%H%M%S)"
    mkdir -p "$BACKUP_DIR"

    source "$ENV_FILE" 2>/dev/null || true

    docker-compose -f "$COMPOSE_FILE" exec -T db \
        pg_dump -U "${POSTGRES_USER:-rero}" "${POSTGRES_DB:-rero_ils}" \
        > "$BACKUP_DIR/rero_ils.sql"
    log "Backup RERO-ILS: $BACKUP_DIR/rero_ils.sql"

    docker-compose -f "$COMPOSE_FILE" exec -T urn-db \
        pg_dump -U "${URN_POSTGRES_USER:-urn}" "${URN_POSTGRES_DB:-urn_nbn}" \
        > "$BACKUP_DIR/urn_nbn.sql"
    log "Backup URN DB: $BACKUP_DIR/urn_nbn.sql"

    log "Backup selesai → $BACKUP_DIR"
}

case "${1:-help}" in
    setup)         setup ;;
    start)         start_stack ;;
    stop)          stop_stack ;;
    restart)       restart_stack ;;
    status)        show_status ;;
    logs)          show_logs "${2:-}" ;;
    build)         build_images ;;
    mint-urn)      mint_urn ;;
    test-resolver) test_resolver ;;
    backup)        backup_dbs ;;
    fedora-deps)   fedora_deps ;;
    help|*)        usage ;;
esac
