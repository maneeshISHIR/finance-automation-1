#!/usr/bin/env bash
set -euo pipefail

# Back up both Postgres databases used by this project:
# - finance   (business data)
# - superset  (dashboards/charts metadata)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
BACKUP_DIR="${REPO_ROOT}/backups"
CONTAINER_NAME="postgres"

POSTGRES_USER="${POSTGRES_USER:-postgres}"
TIMESTAMP="$(date +%Y%m%d_%H%M%S)"

mkdir -p "${BACKUP_DIR}"

if ! docker ps --format '{{.Names}}' | grep -Fx "${CONTAINER_NAME}" >/dev/null; then
  echo "Error: container '${CONTAINER_NAME}' is not running."
  echo "Start Docker services first: ./shell-files/start-docker.sh"
  exit 1
fi

backup_one_db() {
  local db_name="$1"
  local out_file="${BACKUP_DIR}/${db_name}_${TIMESTAMP}.sql.gz"
  echo "Backing up '${db_name}' -> ${out_file}"
  docker exec "${CONTAINER_NAME}" pg_dump -U "${POSTGRES_USER}" -d "${db_name}" --clean --if-exists | gzip > "${out_file}"
}

backup_one_db "finance"
backup_one_db "superset"

echo
echo "Backup complete."
echo "Files saved under: ${BACKUP_DIR}"
