#!/usr/bin/env bash
# prune-s3.sh — Enforce S3 retention policy across pgdump/, globals/, and filestore/.
#   pgdump/:    7 daily, 4 weekly (Sunday), 3 monthly (1st of month)
#   globals/:   7 daily, 4 weekly (Sunday), 3 monthly (1st of month)
#   filestore/: 7 daily, 4 weekly (Sunday)
# Supports encrypted (.dump.enc, .sql.enc, .tgz.enc) and legacy (.dump, .tgz, .sql) keys.
# Required env vars:
#   AWS_ACCESS_KEY_ID     — S3 access key
#   AWS_SECRET_ACCESS_KEY — S3 secret key
#   S3_ENDPOINT           — HTTPS S3 endpoint URL
#   S3_BUCKET             — Destination S3 bucket name
# Optional env vars:
#   S3_VERIFY_TLS          — "true" (default) or "false"
#   S3_ALLOW_INSECURE_HTTP — "1" allows http:// S3_ENDPOINT for isolated labs only
#   BACKUP_DATE            — YYYY-MM-DD reference date override (default: UTC today)
set -euo pipefail

S3_VERIFY_TLS="${S3_VERIFY_TLS:-true}"
S3_ALLOW_INSECURE_HTTP="${S3_ALLOW_INSECURE_HTTP:-0}"
TODAY="${BACKUP_DATE:-$(date -u +%Y-%m-%d)}"
ERRORS=0

fail() {
  echo "[ERROR] $*" >&2
  exit 1
}

validate_env() {
  : "${AWS_ACCESS_KEY_ID:?ERROR: AWS_ACCESS_KEY_ID is required}"
  : "${AWS_SECRET_ACCESS_KEY:?ERROR: AWS_SECRET_ACCESS_KEY is required}"
  : "${S3_ENDPOINT:?ERROR: S3_ENDPOINT is required}"
  : "${S3_BUCKET:?ERROR: S3_BUCKET is required}"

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

  if ! [[ "$TODAY" =~ ^[0-9]{4}-[0-9]{2}-[0-9]{2}$ ]]; then
    fail "BACKUP_DATE must match YYYY-MM-DD"
  fi
}

to_epoch() {
  local d="$1"
  date -u -d "$d" +%s 2>/dev/null || date -u -j -f "%Y-%m-%d" "$d" +%s
}

day_of_week() {
  local d="$1"
  date -u -d "$d" +%u 2>/dev/null || date -u -j -f "%Y-%m-%d" "$d" +%u
}

prune_prefix() {
  local prefix="$1"
  local daily_keep="${2:-7}"
  local weekly_keep="${3:-4}"
  local monthly_keep="${4:-3}"
  local list_output keys today_epoch key filename base file_date file_epoch diff dow weeks dom months

  if ! list_output=$(aws "${AWS_ARGS[@]}" s3 ls "s3://${S3_BUCKET}/${prefix}" --recursive); then
    echo "[ERROR] Failed to list s3://${S3_BUCKET}/${prefix}" >&2
    ERRORS=$((ERRORS + 1))
    return 0
  fi

  keys=$(printf '%s\n' "$list_output" \
    | awk '{print $4}' \
    | grep -E '[0-9]{4}-[0-9]{2}-[0-9]{2}\.(dump|tgz|sql)(\.enc)?$' \
    | sort || true)

  if [ -z "$keys" ]; then
    return 0
  fi

  today_epoch=$(to_epoch "$TODAY")

  while IFS= read -r key; do
    [ -z "$key" ] && continue
    filename=$(basename "$key")
    base="${filename%.enc}"
    file_date="${base%.*}"

    file_epoch=$(to_epoch "$file_date")
    diff=$(( (today_epoch - file_epoch) / 86400 ))

    if [ "$diff" -lt 0 ] || [ "$diff" -le "$daily_keep" ]; then
      continue
    fi

    dow=$(day_of_week "$file_date")
    weeks=$(( diff / 7 ))
    if [ "$dow" = "7" ] && [ "$weeks" -le "$weekly_keep" ]; then
      continue
    fi

    dom="${file_date##*-}"
    months=$(( diff / 30 ))
    if [ "$monthly_keep" -gt 0 ] && [ "$dom" = "01" ] && [ "$months" -le "$monthly_keep" ]; then
      continue
    fi

    echo "  Deleting s3://${S3_BUCKET}/${key} (age=${diff}d)"
    if ! aws "${AWS_ARGS[@]}" s3 rm "s3://${S3_BUCKET}/${key}" >/dev/null; then
      echo "[ERROR] Failed to delete s3://${S3_BUCKET}/${key}" >&2
      ERRORS=$((ERRORS + 1))
    fi
  done <<< "$keys"
}

validate_env

AWS_ARGS=(--endpoint-url "$S3_ENDPOINT")
if [ "$S3_VERIFY_TLS" = "false" ]; then
  AWS_ARGS+=(--no-verify-ssl)
fi

echo "[$(date -u +%H:%M:%SZ)] Starting S3 prune (ref=${TODAY})..."

echo "Pruning pgdump/ (7d daily, 4 weekly, 3 monthly)..."
prune_prefix "pgdump/" 7 4 3

echo "Pruning globals/ (7d daily, 4 weekly, 3 monthly)..."
prune_prefix "globals/" 7 4 3

echo "Pruning filestore/ (7d daily, 4 weekly)..."
prune_prefix "filestore/" 7 4 0

echo "[$(date -u +%H:%M:%SZ)] Prune complete. Errors: ${ERRORS}"
if [ "$ERRORS" -gt 0 ]; then
  exit 1
fi
