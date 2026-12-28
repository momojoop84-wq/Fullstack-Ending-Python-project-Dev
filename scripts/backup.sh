#!/usr/bin/env bash
# Sauvegarde la base dans sauvegardes/
set -euo pipefail
cd "$(dirname "$0")/.."
set -a; . backend/.env; set +a
mkdir -p sauvegardes
fichier="sauvegardes/${DB_NAME}_$(date +%Y%m%d_%H%M%S).sql"
PGPASSWORD="$DB_PASS" pg_dump -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" "$DB_NAME" > "$fichier"
echo "Sauvegarde : $fichier"
