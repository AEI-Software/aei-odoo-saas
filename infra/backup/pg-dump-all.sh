#!/usr/bin/env bash
# pg-dump-all.sh — Encrypted logical backup of PostgreSQL globals and Odoo databases.
# Runs against the HAProxy replica endpoint (:5001) by default to avoid load on primary.
# Required env vars:
#   PGPASSWORD            — PostgreSQL password
#   AWS_ACCESS_KEY_ID     — S3 access key
#   AWS_SECRET_ACCESS_KEY — S3 secret key
#   S3_ENDPOINT           — HTTPS S3 endpoint URL
#   S3_BUCKET             — Destination S3 bucket name
#   BACKUP_ENCRYPTION_KEY — Passphrase (>= 24 chars) for AES-256-CBC PBKDF2 encryption
# Optional env vars:
#   POSTGRES_HOST         — Default: postgres.aeisoftware.svc.cluster.local
#   POSTGRES_PORT         — Default: 5001
#   POSTGRES_USER         — Default: postgres
#   S3_VERIFY_TLS         — "true" (default) or "false"
#   S3_ALLOW_INSECURE_HTTP — "1" allows http:// S3_ENDPOINT for isolated labs only
#   BACKUP_DATE           — YYYY-MM-DD override (default: UTC today)
set -euo pipefail

HOST="${POSTGRES_HOST:-postgres.aeisoftware.svc.cluster.local}"
PORT="${POSTGRES_PORT:-5001}"
PGUSER="${POSTGRES_USER:-postgres}"
S3_VERIFY_TLS="${S3_VERIFY_TLS:-true}"
S3_ALLOW_INSECURE_HTTP="${S3_ALLOW_INSECURE_HTTP:-0}"
DATE="${BACKUP_DATE:-$(date -u +%Y-%m-%d)}"
ERRORS=0

fail() {
  echo "[ERROR] $*" >&2
  exit 1
}

validate_env() {
  : "${PGPASSWORD:?ERROR: PGPASSWORD is required}"
  : "${AWS_ACCESS_KEY_ID:?ERROR: AWS_ACCESS_KEY_ID is required}"
  : "${AWS_SECRET_ACCESS_KEY:?ERROR: AWS_SECRET_ACCESS_KEY is required}"
  : "${S3_ENDPOINT:?ERROR: S3_ENDPOINT is required}"
  : "${S3_BUCKET:?ERROR: S3_BUCKET is required}"
  : "${BACKUP_ENCRYPTION_KEY:?ERROR: BACKUP_ENCRYPTION_KEY is required}"

  if [ "${#BACKUP_ENCRYPTION_KEY}" -lt 24 ]; then
    fail "BACKUP_ENCRYPTION_KEY must be at least 24 characters"
  fi

  case "$S3_ENDPOINT" in
    https://*) ;;
    http://*)
      if [ "$S3_ALLOW_INSECURE_HTTP" != "1" ]; then
        fail "S3_ENDPOINT uses insecure http:// without S3_ALLOW_INSECURE_HTTP=1"
      fi
      ;;
    *)
      fail "S3_ENDPOINT must start with https:// (or http:// with S3_ALLOW_INSECURE_HTTP=1)"
      ;;
  esac

  case "$S3_VERIFY_TLS" in
    true|false) ;;
    *) fail "S3_VERIFY_TLS must be 'true' or 'false'" ;;
  esac

  if ! [[ "$DATE" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
    fail "BACKUP_DATE must match YYYY-MM-DD"
  fi
}

encrypt_file() {
  local src="$1"
  local dst="$2"
  openssl enc -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 -salt \
    -pass env:BACKUP_ENCRYPTION_KEY -in "$src" -out "$dst"
}

verify_remote_size() {
  local key="$1"
  local local_file="$2"
  local local_size remote_size

  local_size=$(wc -c < "$local_file" | tr -d '[:space:]')
  if [ "$local_size" -le 0 ]; then
    echo "[ERROR] Encrypted archive is empty: $key" >&2
    return 1
  fi

  remote_size=$(aws "${AWS_ARGS[@]}" s3api head-object \
    --bucket "$S3_BUCKET" --key "$key" \
    --query ContentLength --output text | tr -d '[:space:]')
  if ! [[ "$remote_size" =~ ^[0-9]+$ ]] || [ "$remote_size" -ne "$local_size" ]; then
    echo "[ERROR] Remote size mismatch for s3://${S3_BUCKET}/${key} (local=${local_size}, remote=${remote_size:-empty})" >&2
    return 1
  fi
}

backup_globals() {
  local globals_sql="${WORKDIR}/globals.sql"
  local globals_enc="${WORKDIR}/globals.sql.enc"
  local key="globals/${DATE}.sql.enc"

  echo "[$(date -u +%H:%M:%SZ)] Dumping PostgreSQL globals..."
  if ! pg_dumpall -h "$HOST" -p "$PORT" -U "$PGUSER" --globals-only > "$globals_sql"; then
    echo "[ERROR] pg_dumpall --globals-only failed" >&2
    ERRORS=$((ERRORS + 1))
    rm -f "$globals_sql" "$globals_enc"
    return 0
  fi

  if [ ! -s "$globals_sql" ]; then
    echo "[ERROR] pg_dumpall --globals-only produced an empty file" >&2
    ERRORS=$((ERRORS + 1))
    rm -f "$globals_sql" "$globals_enc"
    return 0
  fi

  if ! encrypt_file "$globals_sql" "$globals_enc"; then
    echo "[ERROR] Failed to encrypt PostgreSQL globals dump" >&2
    ERRORS=$((ERRORS + 1))
    rm -f "$globals_sql" "$globals_enc"
    return 0
  fi

  if ! aws "${AWS_ARGS[@]}" s3 cp "$globals_enc" "s3://${S3_BUCKET}/${key}" >/dev/null \
    || ! verify_remote_size "$key" "$globals_enc"; then
    echo "[ERROR] Failed to upload or verify ${key}" >&2
    ERRORS=$((ERRORS + 1))
  else
    echo "[$(date -u +%H:%M:%SZ)]   OK s3://${S3_BUCKET}/${key}"
  fi

  rm -f "$globals_sql" "$globals_enc"
}

backup_database() {
  local db="$1"
  local dump_file="${WORKDIR}/${db}.dump"
  local enc_file="${WORKDIR}/${db}.dump.enc"
  local key="pgdump/${db}/${DATE}.dump.enc"

  if ! [[ "$db" =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ ]]; then
    echo "[ERROR] Refusing unsafe database identifier: ${db}" >&2
    ERRORS=$((ERRORS + 1))
    return 0
  fi

  echo "[$(date -u +%H:%M:%SZ)] Dumping ${db}..."
  if ! pg_dump -h "$HOST" -p "$PORT" -U "$PGUSER" -Fc -Z6 -d "$db" -f "$dump_file"; then
    echo "[ERROR] pg_dump failed for ${db}" >&2
    ERRORS=$((ERRORS + 1))
    rm -f "$dump_file" "$enc_file"
    return 0
  fi

  if [ ! -s "$dump_file" ]; then
    echo "[ERROR] pg_dump produced an empty file for ${db}" >&2
    ERRORS=$((ERRORS + 1))
    rm -f "$dump_file" "$enc_file"
    return 0
  fi

  if ! pg_restore --list "$dump_file" >/dev/null; then
    echo "[ERROR] pg_restore --list validation failed for ${db}" >&2
    ERRORS=$((ERRORS + 1))
    rm -f "$dump_file" "$enc_file"
    return 0
  fi

  if ! encrypt_file "$dump_file" "$enc_file"; then
    echo "[ERROR] Encryption failed for ${db}" >&2
    ERRORS=$((ERRORS + 1))
    rm -f "$dump_file" "$enc_file"
    return 0
  fi

  if ! aws "${AWS_ARGS[@]}" s3 cp "$enc_file" "s3://${S3_BUCKET}/${key}" >/dev/null \
    || ! verify_remote_size "$key" "$enc_file"; then
    echo "[ERROR] Failed to upload or verify ${key}" >&2
    ERRORS=$((ERRORS + 1))
  else
    echo "[$(date -u +%H:%M:%SZ)]   OK s3://${S3_BUCKET}/${key}"
  fi

  rm -f "$dump_file" "$enc_file"
}

validate_env

AWS_ARGS=(--endpoint-url "$S3_ENDPOINT")
if [ "$S3_VERIFY_TLS" = "false" ]; then
  AWS_ARGS+=(--no-verify-ssl)
fi

WORKDIR=$(mktemp -d "${TMPDIR:-/tmp}/aei-backup.XXXXXX")
trap 'rm -rf "$WORKDIR"' EXIT

echo "[$(date -u +%H:%M:%SZ)] Starting encrypted pg logical dump — date=${DATE}"

if ! command -v aws >/dev/null 2>&1; then
  echo "[$(date -u +%H:%M:%SZ)] Installing aws-cli..."
  apk add --no-cache aws-cli --quiet
fi

backup_globals

QUERY=$(cat <<'SQL'
SELECT datname FROM pg_database
WHERE (datname = 'admin' OR datname LIKE 'odoo\_%' ESCAPE '\')
  AND datistemplate = false
ORDER BY datname;
SQL
)

if ! DBS=$(psql -h "$HOST" -p "$PORT" -U "$PGUSER" -tAc "$QUERY"); then
  fail "Cannot connect to PostgreSQL at ${HOST}:${PORT}"
fi

if [ -z "$(printf '%s' "$DBS" | tr -d '[:space:]')" ]; then
  fail "No databases found matching admin or odoo_*"
fi

while IFS= read -r DB; do
  DB="$(printf '%s' "$DB" | tr -d '[:space:]')"
  [ -z "$DB" ] && continue
  backup_database "$DB"
done <<< "$DBS"

echo "[$(date -u +%H:%M:%SZ)] Done. Errors: ${ERRORS}"
if [ "$ERRORS" -gt 0 ]; then
  exit 1
fi
