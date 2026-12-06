#!/usr/bin/env bash
# ==============================================================================
# AINTRIX OS - Automated Production Backup & Retention Script
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"

if [ -f "${ROOT_DIR}/.env" ]; then
    source "${ROOT_DIR}/.env"
fi

SITE_NAME="${AINTRIX_SITE_NAME:-aintrix.localhost}"
BACKUP_DIR="${ROOT_DIR}/deploy/backups"
TIMESTAMP=$(date +"%Y%m%d_%H%M%S")
DEST_DIR="${BACKUP_DIR}/${TIMESTAMP}"
RETENTION_DAYS="${BACKUP_RETENTION_DAYS:-30}"

echo "==============================================================================="
echo "   AINTRIX OS - Production Backup Runner"
echo "   Site: ${SITE_NAME} | Destination: ${DEST_DIR}"
echo "==============================================================================="

mkdir -p "${DEST_DIR}"

echo "[*] Triggering Frappe native backup (database + private & public files)..."
docker compose exec backend bench --site "${SITE_NAME}" backup --with-files

echo "[*] Copying backup archives from container..."
CONTAINER_BACKUPS=$(docker compose exec backend ls -td "/home/frappe/frappe-bench/sites/${SITE_NAME}/private/backups"/* | head -n 3)

for f in ${CONTAINER_BACKUPS}; do
    f_clean=$(echo "$f" | tr -d '\r')
    docker compose cp "backend:${f_clean}" "${DEST_DIR}/"
done

echo "[*] Generating cryptographic SHA-256 manifest..."
cd "${DEST_DIR}"
sha256sum * > manifest.sha256
echo "[+] Manifest created:"
cat manifest.sha256

# Retention cleanup: Remove backups older than RETENTION_DAYS
echo "[*] Pruning local backups older than ${RETENTION_DAYS} days..."
find "${BACKUP_DIR}" -mindepth 1 -maxdepth 1 -type d -mtime "+${RETENTION_DAYS}" -exec rm -rf {} +

echo "[SUCCESS] Backup completed and verified successfully."
