#!/usr/bin/env bash
# ==============================================================================
# AINTRIX OS - Production Host Initialization & Bootstrap Script
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"

echo "==============================================================================="
echo "   AINTRIX OS - Host Environment Setup & Provisioning"
echo "==============================================================================="
echo "Working directory: ${ROOT_DIR}"
echo ""

# 1. Prerequisite verification
command -v docker >/dev/null 2>&1 || { echo "[ERROR] Docker is not installed. Please install Docker Engine 24.0+." >&2; exit 1; }
docker compose version >/dev/null 2>&1 || { echo "[ERROR] Docker Compose v2 is required." >&2; exit 1; }

# 2. Environment Configuration
if [ ! -f "${ROOT_DIR}/.env" ]; then
    echo "[*] Creating .env from .env.example with secure generated credentials..."
    cp "${ROOT_DIR}/.env.example" "${ROOT_DIR}/.env"

    # Generate secure random passwords
    GEN_DB_ROOT=$(openssl rand -hex 16)
    GEN_DB_PASS=$(openssl rand -hex 16)
    GEN_ADMIN_PASS=$(openssl rand -base64 18 | tr -dc 'a-zA-Z0-9' | head -c 16)
    GEN_SECRET_KEY=$(openssl rand -hex 32)

    # Replace placeholders in .env
    sed -i "s/change_this_db_root_password_here/${GEN_DB_ROOT}/g" "${ROOT_DIR}/.env"
    sed -i "s/change_this_db_user_password_here/${GEN_DB_PASS}/g" "${ROOT_DIR}/.env"
    sed -i "s/change_this_to_a_strong_password_here/${GEN_ADMIN_PASS}/g" "${ROOT_DIR}/.env"
    sed -i "s/generate_a_random_32_byte_secret_key_here/${GEN_SECRET_KEY}/g" "${ROOT_DIR}/.env"

    chmod 600 "${ROOT_DIR}/.env"
    echo "[+] Generated new .env file with randomized credentials."
else
    echo "[+] Existing .env file found. Preserving current configuration."
fi

# Load variables
source "${ROOT_DIR}/.env"

# 3. Directory Structure Creation
echo "[*] Creating persistent host mount directories..."
mkdir -p "${ROOT_DIR}/deploy/backups"
mkdir -p "${ROOT_DIR}/deploy/logs"
mkdir -p "${ROOT_DIR}/deploy/ssl"

# 4. Container Build & Startup
echo "[*] Building application containers..."
cd "${ROOT_DIR}"
docker compose build

echo "[*] Starting databases and supporting services..."
docker compose up -d db redis-cache redis-queue

echo "[*] Waiting for database healthcheck..."
docker compose up -d configurator

echo "[*] Starting all application services..."
docker compose up -d

echo ""
echo "==============================================================================="
echo "   [SUCCESS] AINTRIX OS Services Are Running!"
echo "==============================================================================="
echo "   Site URL:       http://localhost:${AINTRIX_HTTP_PORT:-80} (or http://${AINTRIX_DOMAIN})"
echo "   Site Name:      ${AINTRIX_SITE_NAME}"
echo "   Administrator:  Administrator"
echo "   Password:       (View in ${ROOT_DIR}/.env)"
echo ""
echo "   To provision a brand new site run:"
echo "     docker compose exec backend bench new-site ${AINTRIX_SITE_NAME} \\"
echo "       --admin-password \"${ADMIN_PASSWORD}\" \\"
echo "       --db-root-password \"${DB_ROOT_PASSWORD}\" \\"
echo "       --install-app erpnext \\"
echo "       --install-app aintrix_os"
echo "==============================================================================="
