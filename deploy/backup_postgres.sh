#!/usr/bin/env bash
set -euo pipefail

# Automated PostgreSQL Backup Script (run daily via cron)
BACKUP_DIR="${BACKUP_DIR:-/var/backups/exam_cell_portal}"
DB_NAME="${DB_NAME:-exam_cell_db}"
DB_USER="${DB_USER:-examcell_user}"
RETENTION_DAYS="${RETENTION_DAYS:-30}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"
BACKUP_FILE="${BACKUP_DIR}/${DB_NAME}_${TIMESTAMP}.sql.gz"

mkdir -p "${BACKUP_DIR}"
chmod 700 "${BACKUP_DIR}"

pg_dump -U "${DB_USER}" -F p "${DB_NAME}" | gzip -9 > "${BACKUP_FILE}"
sha256sum "${BACKUP_FILE}" > "${BACKUP_FILE}.sha256"

# Prune old backups
find "${BACKUP_DIR}" -name "${DB_NAME}_*.sql.gz*" -mtime +"${RETENTION_DAYS}" -delete

echo "Backup completed: ${BACKUP_FILE}"
