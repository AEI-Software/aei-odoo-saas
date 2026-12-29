#!/usr/bin/env bash
# filestore-dump-all.sh — Encrypted backup of Odoo filestores to S3.
# Streams from /var/lib/odoo/filestore via kubectl exec for active pods, and spawns
# a hardened read-only non-root helper pod for suspended tenants with an intact PVC.
# Required env vars:
#   AWS_ACCESS_KEY_ID     — S3 access key
#   AWS_SECRET_ACCESS_KEY — S3 secret key
#   S3_ENDPOINT           — HTTPS S3 endpoint URL
#   S3_BUCKET             — Destination S3 bucket name
#   BACKUP_ENCRYPTION_KEY — Passphrase (>= 24 chars) for AES-256-CBC PBKDF2 encryption
# Optional env vars:
#   FILESTORE_BASE         — Default: /var/lib/odoo/filestore
#   S3_VERIFY_TLS          — "true" (default) or "false"
#   S3_ALLOW_INSECURE_HTTP — "1" allows http:// S3_ENDPOINT for isolated labs only
#   BACKUP_DATE            — YYYY-MM-DD override (default: UTC today)
set -euo pipefail

DATE="${BACKUP_DATE:-$(date -u +%Y-%m-%d)}"
FILESTORE_BASE="${FILESTORE_BASE:-/var/lib/odoo/filestore}"
S3_VERIFY_TLS="${S3_VERIFY_TLS:-true}"
S3_ALLOW_INSECURE_HTTP="${S3_ALLOW_INSECURE_HTTP:-0}"
HELPER_POD_NAME="backup-fs-reader"
ACTIVE_HELPER_NS=""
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

cleanup() {
  if [ -n "$ACTIVE_HELPER_NS" ]; then
    kubectl -n "$ACTIVE_HELPER_NS" delete pod "$HELPER_POD_NAME" --ignore-not-found >/dev/null 2>&1 || true
    ACTIVE_HELPER_NS=""
  fi
  rm -rf "$WORKDIR"
}

delete_helper_pod() {
  local ns="$1"
  kubectl -n "$ns" delete pod "$HELPER_POD_NAME" --ignore-not-found >/dev/null 2>&1 || true
  ACTIVE_HELPER_NS=""
}

spawn_helper_pod() {
  local ns="$1"
  local pvc_name="$2"

  ACTIVE_HELPER_NS="$ns"
  kubectl -n "$ns" delete pod "$HELPER_POD_NAME" --ignore-not-found --wait=true >/dev/null 2>&1 || true
  cat <<EOF | kubectl -n "$ns" create -f - >/dev/null
apiVersion: v1
kind: Pod
metadata:
  name: ${HELPER_POD_NAME}
  namespace: ${ns}
  labels:
    app: ${HELPER_POD_NAME}
    managed-by: backup-runner
spec:
  restartPolicy: Never
  automountServiceAccountToken: false
  securityContext:
    runAsNonRoot: true
    runAsUser: 101
    fsGroup: 101
  containers:
    - name: reader
      image: busybox:1.36
      command: ["sh", "-c", "sleep 3600"]
      securityContext:
        allowPrivilegeEscalation: false
        readOnlyRootFilesystem: true
        capabilities:
          drop: ["ALL"]
      volumeMounts:
        - name: odoo-data
          mountPath: /var/lib/odoo
          readOnly: true
  volumes:
    - name: odoo-data
      persistentVolumeClaim:
        claimName: ${pvc_name}
        readOnly: true
EOF

  kubectl -n "$ns" wait --for=condition=Ready "pod/${HELPER_POD_NAME}" --timeout=120s >/dev/null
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

backup_namespace() {
  local ns="$1"
  local selector="$2"
  local db="$3"
  local pvc_name="$4"
  local pod=""
  local used_helper=0
  local rc=0
  local tgz_file="${WORKDIR}/${db}.tgz"
  local enc_file="${WORKDIR}/${db}.tgz.enc"
  local key="filestore/${db}/${DATE}.tgz.enc"

  if ! [[ "$ns" =~ ^[a-z0-9-]+$ ]] || ! [[ "$db" =~ ^[a-zA-Z0-9][a-zA-Z0-9_-]*$ ]]; then
    echo "[ERROR] Refusing unsafe namespace/db identifier: ns=${ns} db=${db}" >&2
    ERRORS=$((ERRORS + 1))
    return 0
  fi

  echo "[$(date -u +%H:%M:%SZ)] Backing up ${ns} filestore (db=${db})..."
  pod=$(kubectl -n "$ns" get pod -l "$selector" --field-selector=status.phase=Running \
    -o jsonpath='{.items[0].metadata.name}' 2>/dev/null || true)

  if [ -z "$pod" ]; then
    if kubectl -n "$ns" get pvc "$pvc_name" >/dev/null 2>&1; then
      echo "[$(date -u +%H:%M:%SZ)]   No running pod in ${ns}; spawning read-only helper pod for PVC ${pvc_name}"
      if ! spawn_helper_pod "$ns" "$pvc_name"; then
        echo "[ERROR] Failed to start helper pod in ${ns}" >&2
        delete_helper_pod "$ns"
        ERRORS=$((ERRORS + 1))
        return 0
      fi
      pod="$HELPER_POD_NAME"
      used_helper=1
    else
      echo "[ERROR] No running pod and no PVC ${pvc_name} found in ${ns}" >&2
      ERRORS=$((ERRORS + 1))
      return 0
    fi
  fi

  if ! kubectl -n "$ns" exec "$pod" -- test -d "$FILESTORE_BASE" 2>/dev/null; then
    echo "[ERROR] Filestore path ${FILESTORE_BASE} not found in ${ns}/${pod}" >&2
    rc=1
  elif ! kubectl -n "$ns" exec "$pod" -- tar czf - -C "$FILESTORE_BASE" . > "$tgz_file"; then
    echo "[ERROR] tar failed for ${ns}/${pod}" >&2
    rc=1
  elif [ ! -s "$tgz_file" ] || ! gzip -t "$tgz_file"; then
    echo "[ERROR] Archive empty or corrupt for ${ns}/${pod}" >&2
    rc=1
  elif ! encrypt_file "$tgz_file" "$enc_file"; then
    echo "[ERROR] Encryption failed for ${ns}" >&2
    rc=1
  elif ! aws "${AWS_ARGS[@]}" s3 cp "$enc_file" "s3://${S3_BUCKET}/${key}" >/dev/null \
    || ! verify_remote_size "$key" "$enc_file"; then
    echo "[ERROR] Upload or verification failed for ${key}" >&2
    rc=1
  else
    echo "[$(date -u +%H:%M:%SZ)]   OK s3://${S3_BUCKET}/${key}"
  fi

  rm -f "$tgz_file" "$enc_file"
  if [ "$used_helper" -eq 1 ]; then
    delete_helper_pod "$ns"
  fi
  if [ "$rc" -ne 0 ]; then
    ERRORS=$((ERRORS + 1))
  fi
}

validate_env

AWS_ARGS=(--endpoint-url "$S3_ENDPOINT")
if [ "$S3_VERIFY_TLS" = "false" ]; then
  AWS_ARGS+=(--no-verify-ssl)
fi

WORKDIR=$(mktemp -d "${TMPDIR:-/tmp}/aei-backup.XXXXXX")
trap cleanup EXIT

echo "[$(date -u +%H:%M:%SZ)] Starting encrypted filestore dump — date=${DATE}"

backup_namespace "odoo-admin" "app=odoo-admin" "admin" "odoo-admin-data"

if ! NAMESPACES=$(kubectl get ns -l managed-by=saas-portal -o jsonpath='{.items[*].metadata.name}'); then
  echo "[ERROR] Failed to enumerate tenant namespaces" >&2
  ERRORS=$((ERRORS + 1))
else
  for NS in $NAMESPACES; do
    TENANT_ID="${NS#odoo-}"
    DB="odoo_${TENANT_ID}"
    backup_namespace "$NS" "app=odoo" "$DB" "odoo-data"
  done
fi

echo "[$(date -u +%H:%M:%SZ)] Done. Errors: ${ERRORS}"
if [ "$ERRORS" -gt 0 ]; then
  exit 1
fi
