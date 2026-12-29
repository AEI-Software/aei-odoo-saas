#!/usr/bin/env bash
# restore-drill.sh — Automated Restore Drill verification for encrypted S3 backups.
# Downloads globals, pgdump/<TARGET_DB>, and filestore/<TARGET_DB>, decrypts with
# OpenSSL AES-256-CBC PBKDF2, restores into a temporary DB and temp directory,
# verifies data integrity, cleans up temporary resources, and reports RTO and RPO.
# Required env vars:
#   TARGET_DB             — Database name to verify (e.g. odoo_acme or admin)
#   PGPASSWORD            — PostgreSQL password
#   AWS_ACCESS_KEY_ID     — S3 access key
#   AWS_SECRET_ACCESS_KEY — S3 secret key
#   S3_ENDPOINT           — HTTPS S3 endpoint URL
#   S3_BUCKET             — Source S3 bucket name
#   BACKUP_ENCRYPTION_KEY — Passphrase (>= 24 chars) used during backup encryption
# Optional env vars:
#   BACKUP_DATE            — YYYY-MM-DD backup date (default: UTC today)
#   POSTGRES_HOST          — Default: postgres.aeisoftware.svc.cluster.local
#   POSTGRES_PORT          — Default: 5000
#   POSTGRES_USER          — Default: postgres
#   RESTORE_DB             — Temp DB name (default: <TARGET_DB>_drill)
#   KEEP_RESTORE_DB        — "1" keeps temp DB after verification (default: "0")
#   S3_VERIFY_TLS          — "true" (default) or "false"
#   S3_ALLOW_INSECURE_HTTP — "1" allows http:// S3_ENDPOINT for isolated labs only
set -euo pipefail

START_EPOCH=$(date -u +%s)
HOST="${POSTGRES_HOST:-postgres.aeisoftware.svc.cluster.local}"
PORT="${POSTGRES_PORT:-5000}"
PGUSER="${POSTGRES_USER:-postgres}"
DATE="${BACKUP_DATE:-$(date -u +%Y-%m-%d)}"
S3_VERIFY_TLS="${S3_VERIFY_TLS:-true}"
S3_ALLOW_INSECURE_HTTP="${S3_ALLOW_INSECURE_HTTP:-0}"
KEEP_RESTORE_DB="${KEEP_RESTORE_DB:-0}"
DB_CREATED=0

fail() {
  echo "[ERROR] $*" >&2
  exit 1
}

validate_env() {
  : "${TARGET_DB:?ERROR: TARGET_DB is required}"
  : "${PGPASSWORD:?ERROR: PGPASSWORD is required}"
  : "${AWS_ACCESS_KEY_ID:?ERROR: AWS_ACCESS_KEY_ID is required}"
  : "${AWS_SECRET_ACCESS_KEY:?ERROR: AWS_SECRET_ACCESS_KEY is required}"
  : "${S3_ENDPOINT:?ERROR: S3_ENDPOINT is required}"
  : "${S3_BUCKET:?ERROR: S3_BUCKET is required}"
  : "${BACKUP_ENCRYPTION_KEY:?ERROR: BACKUP_ENCRYPTION_KEY is required}"

  RESTORE_DB="${RESTORE_DB:-${TARGET_DB}_drill}"

  if [ "${#BACKUP_ENCRYPTION_KEY}" -lt 24 ]; then
    fail "BACKUP_ENCRYPTION_KEY must be at least 24 characters"
  fi

  if ! [[ "$TARGET_DB" =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ ]] || ! [[ "$RESTORE_DB" =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ ]]; then
    fail "TARGET_DB and RESTORE_DB must be valid database identifiers"
  fi

  if [ "$RESTORE_DB" = "$TARGET_DB" ]; then
    fail "RESTORE_DB must differ from TARGET_DB to avoid overwriting live data"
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

cleanup() {
  if [ "$DB_CREATED" -eq 1 ] && [ "$KEEP_RESTORE_DB" != "1" ]; then
    psql -h "$HOST" -p "$PORT" -U "$PGUSER" -d postgres -v ON_ERROR_STOP=1 \
      -c "DROP DATABASE IF EXISTS \"${RESTORE_DB}\";" >/dev/null 2>&1 || true
  fi
  rm -rf "$WORKDIR"
}

decrypt_file() {
  local src="$1"
  local dst="$2"
  openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 \
    -pass env:BACKUP_ENCRYPTION_KEY -in "$src" -out "$dst"
}

compute_rpo_hours() {
  local dump_key="$1"
  local last_mod="" obj_epoch=""

  last_mod=$(aws "${AWS_ARGS[@]}" s3api head-object \
    --bucket "$S3_BUCKET" --key "$dump_key" \
    --query LastModified --output text 2>/dev/null | tr -d '\r\n' || true)

  if [ -n "$last_mod" ] && [ "$last_mod" != "None" ]; then
    obj_epoch=$(date -u -d "$last_mod" +%s 2>/dev/null || true)
  fi

  if [ -z "$obj_epoch" ]; then
    obj_epoch=$(date -u -d "${DATE}T00:00:00Z" +%s 2>/dev/null \
      || date -u -j -f "%Y-%m-%dT%H:%M:%SZ" "${DATE}T00:00:00Z" +%s)
  fi

  awk -v s="$START_EPOCH" -v o="$obj_epoch" \
    'BEGIN { d = s - o; if (d < 0) d = 0; printf "%.2f", d / 3600 }'
}

validate_env

AWS_ARGS=(--endpoint-url "$S3_ENDPOINT")
if [ "$S3_VERIFY_TLS" = "false" ]; then
  AWS_ARGS+=(--no-verify-ssl)
fi

WORKDIR=$(mktemp -d "${TMPDIR:-/tmp}/aei-restore-drill.XXXXXX")
trap cleanup EXIT

GLOBALS_KEY="globals/${DATE}.sql.enc"
DUMP_KEY="pgdump/${TARGET_DB}/${DATE}.dump.enc"
FS_KEY="filestore/${TARGET_DB}/${DATE}.tgz.enc"

GLOBALS_ENC="${WORKDIR}/globals.sql.enc"
DUMP_ENC="${WORKDIR}/db.dump.enc"
FS_ENC="${WORKDIR}/fs.tgz.enc"
GLOBALS_SQL="${WORKDIR}/globals.sql"
DUMP_FILE="${WORKDIR}/db.dump"
FS_TGZ="${WORKDIR}/fs.tgz"
FS_OUT="${WORKDIR}/filestore_restored"

echo "[$(date -u +%H:%M:%SZ)] Starting restore drill for ${TARGET_DB} (${DATE})..."

aws "${AWS_ARGS[@]}" s3 cp "s3://${S3_BUCKET}/${GLOBALS_KEY}" "$GLOBALS_ENC" >/dev/null
aws "${AWS_ARGS[@]}" s3 cp "s3://${S3_BUCKET}/${DUMP_KEY}" "$DUMP_ENC" >/dev/null
aws "${AWS_ARGS[@]}" s3 cp "s3://${S3_BUCKET}/${FS_KEY}" "$FS_ENC" >/dev/null

RPO_HOURS=$(compute_rpo_hours "$DUMP_KEY")

decrypt_file "$GLOBALS_ENC" "$GLOBALS_SQL"
decrypt_file "$DUMP_ENC" "$DUMP_FILE"
decrypt_file "$FS_ENC" "$FS_TGZ"

[ -s "$GLOBALS_SQL" ] || fail "Decrypted globals.sql is empty"
[ -s "$DUMP_FILE" ] || fail "Decrypted database dump is empty"
[ -s "$FS_TGZ" ] || fail "Decrypted filestore archive is empty"

pg_restore --list "$DUMP_FILE" >/dev/null
tar -tzf "$FS_TGZ" >/dev/null

psql -h "$HOST" -p "$PORT" -U "$PGUSER" -d postgres -v ON_ERROR_STOP=1 \
  -c "DROP DATABASE IF EXISTS \"${RESTORE_DB}\";" >/dev/null
psql -h "$HOST" -p "$PORT" -U "$PGUSER" -d postgres -v ON_ERROR_STOP=1 \
  -c "CREATE DATABASE \"${RESTORE_DB}\";" >/dev/null
DB_CREATED=1

pg_restore -h "$HOST" -p "$PORT" -U "$PGUSER" -d "$RESTORE_DB" \
  --no-owner --exit-on-error "$DUMP_FILE" >/dev/null

TABLE_COUNT=$(psql -h "$HOST" -p "$PORT" -U "$PGUSER" -d "$RESTORE_DB" -tAc \
  "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';" | tr -d '[:space:]')
USER_COUNT=$(psql -h "$HOST" -p "$PORT" -U "$PGUSER" -d "$RESTORE_DB" -tAc \
  "SELECT COUNT(*) FROM res_users;" | tr -d '[:space:]')

if ! [[ "$TABLE_COUNT" =~ ^[0-9]+$ ]] || [ "$TABLE_COUNT" -le 0 ]; then
  fail "Restored database has no public tables (TABLE_COUNT=${TABLE_COUNT:-empty})"
fi
if ! [[ "$USER_COUNT" =~ ^[0-9]+$ ]] || [ "$USER_COUNT" -le 0 ]; then
  fail "Restored database has no res_users rows (USER_COUNT=${USER_COUNT:-empty})"
fi

mkdir -p "$FS_OUT"
tar -xzf "$FS_TGZ" -C "$FS_OUT"
FILE_COUNT=$(find "$FS_OUT" -type f | wc -l | tr -d '[:space:]')
if ! [[ "$FILE_COUNT" =~ ^[0-9]+$ ]] || [ "$FILE_COUNT" -le 0 ]; then
  fail "Restored filestore contains no files"
fi

END_EPOCH=$(date -u +%s)
RTO_SECONDS=$((END_EPOCH - START_EPOCH))

echo "[OK] Restore drill succeeded for ${TARGET_DB} (${DATE})"
echo "RESTORE_TABLES=${TABLE_COUNT}"
echo "RESTORE_USERS=${USER_COUNT}"
echo "RESTORE_FILES=${FILE_COUNT}"
echo "RTO_SECONDS=${RTO_SECONDS}"
echo "RPO_HOURS=${RPO_HOURS}"
