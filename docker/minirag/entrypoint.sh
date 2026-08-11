#!/bin/bash
set -e

echo "=== MiniRAG Entrypoint Initialization ==="

PG_HOST="${POSTGRES_HOST:-pgvector}"
PG_PORT="5432"

echo "Waiting for PostgreSQL database at ${PG_HOST}:${PG_PORT}..."
until nc -z "${PG_HOST}" "${PG_PORT}"; do
  echo "PostgreSQL is unavailable - sleeping 2s..."
  sleep 2
done
echo "PostgreSQL is ready and accepting connections!"

echo "Running database migrations..."
cd /app/models/db_schemes/minirag/
alembic upgrade head
cd /app

echo "Database migrations complete. Launching application process..."
exec "$@"