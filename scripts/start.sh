#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/../backend"
exec venv/bin/uvicorn main:app --reload
