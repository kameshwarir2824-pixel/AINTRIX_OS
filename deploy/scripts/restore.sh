#!/usr/bin/env bash
# ==============================================================================
# AINTRIX OS - Disaster Recovery Restore Script
# ==============================================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "${SCRIPT_DIR}/../.." && pwd)"

if [ -f "${ROOT_DIR}/.env" ]; then
    source "${ROOT_DIR}/.env"
fi

SITE_NAME="${AINTRIX_SITE_NAME:-aintrix.localhost}"

if [ $# -lt 1 ]; then
    echo "Usage: $0 <path_to_backup_directory>"
    echo "Example: $0 deploy/backups/20261125_120000"
    exit 1
fi

TARGET_DIR="$1"

if [ ! -d "${TARGET_DIR}" ]; then
    echo "[ERROR] Directory ${TARGET_DIR} does not exist." >&2
    exit 1
fi

echo "==============================================================================="
echo "   AINTRIX OS - Disaster Recovery Restore Process"
echo "   Target Site:    ${SITE_NAME}"
echo "   Source Archive: ${TARGET_DIR}"
echo "==============================================================================="

# Verify SHA256 manifest if present
if [ -f "${TARGET_DIR}/manifest.sha256" ]; then
    echo "[*] Verifying archive checksums..."
    (cd "${TARGET_DIR}" && sha256sum -c manifest.sha256)
    echo "[+] Checksums verified."
fi

# Locate database and file archives
SQL_FILE=$(find "${TARGET_DIR}" -name "*-database.sql.gz" | head -n 1)
PUBLIC_FILES=$(find "${TARGET_DIR}" -name "*-files.tar" | head -n 1)
PRIVATE_FILES=$(find "${TARGET_DIR}" -name "*-private-files.tar" | head -n 1)

if [ -z "${SQL_FILE}" ]; then
    echo "[ERROR] No database SQL archive (*-database.sql.gz) found in ${TARGET_DIR}." >&2
    exit 1
fi

echo "[*] Staging backup files to container..."
docker compose cp "${SQL_FILE}" backend:/tmp/restore-database.sql.gz
[ -n "${PUBLIC_FILES}" ] && docker compose cp "${PUBLIC_FILES}" backend:/tmp/restore-files.tar
[ -n "${PRIVATE_FILES}" ] && docker compose cp "${PRIVATE_FILES}" backend:/tmp/restore-private-files.tar

echo "[*] Executing Frappe restore..."
RESTORE_CMD="bench --site ${SITE_NAME} restore /tmp/restore-database.sql.gz --db-root-password \"${DB_ROOT_PASSWORD}\""

if [ -n "${PUBLIC_FILES}" ]; then
    RESTORE_CMD="${RESTORE_CMD} --with-public-files /tmp/restore-files.tar"
fi

if [ -n "${PRIVATE_FILES}" ]; then
    RESTORE_CMD="${RESTORE_CMD} --with-private-files /tmp/restore-private-files.tar"
fi

docker compose exec -T backend bash -c "${RESTORE_CMD}"

echo "[*] Running database migrations..."
docker compose exec backend bench --site "${SITE_NAME}" migrate

echo "[*] Restarting backend workers..."
docker compose restart backend queue-short queue-default queue-long scheduler

echo "[SUCCESS] Site ${SITE_NAME} restored successfully from ${TARGET_DIR}."
