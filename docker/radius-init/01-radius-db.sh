#!/bin/sh
# Runs once, on first init of the `db` container's data volume (standard postgres
# docker-entrypoint-initdb.d behaviour). Creates the separate `radius` role + database
# that apps/*/config/settings/base.py wires up as the `radius` DB alias
# (common.db_router.RadiusRouter keeps Django migrations off it; it's written with raw
# SQL only, see integrations/radius/provisioner.py), then loads the FreeRADIUS SQL schema
# into it. Vars come from .env via docker-compose's `env_file: .env` on the `db` service.
set -e

RADIUS_DB_NAME="${RADIUS_DB_NAME:-radius}"
RADIUS_DB_USER="${RADIUS_DB_USER:-radius}"
RADIUS_DB_PASSWORD="${RADIUS_DB_PASSWORD:-radius}"

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$POSTGRES_DB" <<-EOSQL
    CREATE ROLE "$RADIUS_DB_USER" LOGIN PASSWORD '$RADIUS_DB_PASSWORD';
    CREATE DATABASE "$RADIUS_DB_NAME" OWNER "$RADIUS_DB_USER";
EOSQL

psql -v ON_ERROR_STOP=1 --username "$POSTGRES_USER" --dbname "$RADIUS_DB_NAME" \
    -f /docker-entrypoint-initdb.d/radius-schema/radius-schema.sql
