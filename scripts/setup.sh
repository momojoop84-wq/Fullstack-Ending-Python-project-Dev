#!/usr/bin/env bash
# Installe les dépendances et (re)crée les tables. Efface les données existantes.
set -euo pipefail
cd "$(dirname "$0")/.."

[ -f backend/.env ] || { cp backend/.env.example backend/.env
  echo "backend/.env créé : renseignez-le puis relancez."; exit 1; }
set -a; . backend/.env; set +a

python3 -m venv backend/venv
backend/venv/bin/pip install -r backend/requirements.txt

read -r -p "Recréer les tables de '$DB_NAME' (les données seront effacées) ? [o/N] " rep
[ "$rep" = "o" ] || exit 0
PGPASSWORD="$DB_PASS" psql -v ON_ERROR_STOP=1 -h "$DB_HOST" -p "$DB_PORT" -U "$DB_USER" \
  -d "$DB_NAME" -f database/schema.sql
