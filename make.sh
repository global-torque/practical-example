#!/usr/bin/env sh
set -eu

if [ -f .env ]; then
  set -a
  . ./.env
  set +a
fi

DB_DATABASE="${DB_DATABASE:-torque_practical_example}"
DB_HOST="${DB_HOST:-localhost}"
DB_PASSWORD="${DB_PASSWORD:-postgres}"
DB_PORT="${DB_PORT:-5432}"
DB_USER="${DB_USER:-postgres}"

case "${1:-}" in
  run-dev)
    PGPASSWORD="$DB_PASSWORD" psql \
      -h "$DB_HOST" \
      -p "$DB_PORT" \
      -U "$DB_USER" \
      -d "$DB_DATABASE" \
      -f etc/schema.sql
    exec python -u -m app
    ;;
  test)
    python -m pytest
    ;;
  lint)
    python -m ruff check .
    ;;
  *)
    echo "Usage: ./make.sh {run-dev|test|lint}" >&2
    exit 1
    ;;
esac
