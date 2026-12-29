#!/bin/bash
# =============================================================================
# 01-setup-etcd.sh — Configura etcd en un nodo del clúster
#
# Variables de entorno requeridas:
#   NODE_NAME          — Nombre del nodo (pg-node1, pg-node2, pg-node3)
#   NODE_IP            — IP interna del nodo (192.168.0.x)
#   ETCD_CLUSTER_TOKEN — Token único de bootstrap del clúster (sin valor por defecto)
#
# Variables opcionales TLS (generación de certificados en HU-24):
#   ETCD_CERT_FILE       — Certificado TLS del servidor/cliente
#   ETCD_KEY_FILE        — Llave privada TLS del servidor/cliente
#   ETCD_CA_FILE         — CA confiable para clientes
#   ETCD_PEER_CERT_FILE  — Certificado TLS para comunicación entre peers (default: ETCD_CERT_FILE)
#   ETCD_PEER_KEY_FILE   — Llave TLS para peers (default: ETCD_KEY_FILE)
#   ETCD_PEER_CA_FILE    — CA confiable para peers (default: ETCD_CA_FILE)
#
# Se ejecuta en cada VM vía SSH desde deploy-all.sh
# =============================================================================
set -euo pipefail

echo "══════════════════════════════════════════════════"
echo "  01-setup-etcd.sh — Configurando etcd"
echo "  Nodo: ${NODE_NAME} (${NODE_IP})"
echo "══════════════════════════════════════════════════"

# ─── Validar variables ──────────────────────────────────────────────────────
: "${NODE_NAME:?ERROR: NODE_NAME no definido}"
: "${NODE_IP:?ERROR: NODE_IP no definido}"
: "${ETCD_CLUSTER_TOKEN:?ERROR: ETCD_CLUSTER_TOKEN no definido}"

# ─── Configuración del clúster ──────────────────────────────────────────────
CLUSTER_TOKEN="${ETCD_CLUSTER_TOKEN}"

# IPs internas de los 3 nodos (192.168.0.x)
NODE1_IP="192.168.0.127"
NODE2_IP="192.168.0.186"
NODE3_IP="192.168.0.226"

# TLS interno (activar proporcionando certs en HU-24)
TLS_ENABLED=false
SCHEME="http"
TLS_BLOCK=""
if [ -n "${ETCD_CERT_FILE:-}" ] && [ -n "${ETCD_KEY_FILE:-}" ] && [ -n "${ETCD_CA_FILE:-}" ]; then
  TLS_ENABLED=true
  SCHEME="https"
  PEER_CERT_FILE="${ETCD_PEER_CERT_FILE:-${ETCD_CERT_FILE}}"
  PEER_KEY_FILE="${ETCD_PEER_KEY_FILE:-${ETCD_KEY_FILE}}"
  PEER_CA_FILE="${ETCD_PEER_CA_FILE:-${ETCD_CA_FILE}}"
  TLS_BLOCK=$(cat <<TLS
# Transport security (HU-24)
client-transport-security:
  cert-file: '${ETCD_CERT_FILE}'
  key-file: '${ETCD_KEY_FILE}'
  trusted-ca-file: '${ETCD_CA_FILE}'
  client-cert-auth: true

peer-transport-security:
  cert-file: '${PEER_CERT_FILE}'
  key-file: '${PEER_KEY_FILE}'
  trusted-ca-file: '${PEER_CA_FILE}'
  client-cert-auth: true
TLS
)
else
  echo "  ⚠️  TLS de etcd no configurado (ETCD_CERT_FILE/KEY/CA ausentes); usando ${SCHEME} solo en ${NODE_IP} hasta HU-24."
fi

INITIAL_CLUSTER="pg-node1=${SCHEME}://${NODE1_IP}:2380,pg-node2=${SCHEME}://${NODE2_IP}:2380,pg-node3=${SCHEME}://${NODE3_IP}:2380"

# ─── Crear archivo de configuración de etcd ─────────────────────────────────
echo "→ Creando configuración de etcd (TLS=${TLS_ENABLED})..."

cat > /etc/etcd.conf.yml <<EOF
# etcd configuration for ${NODE_NAME}
name: '${NODE_NAME}'
data-dir: /var/lib/etcd

# Cluster communication (strictly bound to internal node IP)
initial-advertise-peer-urls: ${SCHEME}://${NODE_IP}:2380
listen-peer-urls: ${SCHEME}://${NODE_IP}:2380

# Client access (strictly bound to internal node IP and loopback)
advertise-client-urls: ${SCHEME}://${NODE_IP}:2379
listen-client-urls: ${SCHEME}://${NODE_IP}:2379,${SCHEME}://127.0.0.1:2379

# Bootstrap
initial-cluster-token: '${CLUSTER_TOKEN}'
initial-cluster: '${INITIAL_CLUSTER}'
initial-cluster-state: 'new'

${TLS_BLOCK}

# Performance tuning
heartbeat-interval: 1000
election-timeout: 5000

# Snapshots
snapshot-count: 10000
max-snapshots: 5
max-wals: 5

# Quotas
quota-backend-bytes: 2147483648  # 2GB

# Logging
log-level: info
logger: zap
EOF

chown etcd:etcd /etc/etcd.conf.yml
chmod 600 /etc/etcd.conf.yml

# ─── Limpiar datos previos si existen ────────────────────────────────────────
if [ -d /var/lib/etcd/member ]; then
  echo "→ Limpiando datos etcd previos..."
  rm -rf /var/lib/etcd/member
fi

# ─── Crear servicio systemd ─────────────────────────────────────────────────
echo "→ Creando servicio systemd para etcd..."

cat > /etc/systemd/system/etcd.service <<'UNIT'
[Unit]
Description=etcd distributed key-value store
Documentation=https://etcd.io/docs/
After=network-online.target
Wants=network-online.target

[Service]
Type=exec
User=etcd
Group=etcd
EnvironmentFile=-/etc/default/etcd
ExecStart=/usr/local/bin/etcd --config-file=/etc/etcd.conf.yml
Restart=always
RestartSec=10s
LimitNOFILE=65536
TimeoutStartSec=30

[Install]
WantedBy=multi-user.target
UNIT

# ─── Iniciar etcd ───────────────────────────────────────────────────────────
echo "→ Iniciando etcd..."
systemctl daemon-reload
systemctl enable etcd
systemctl start etcd

# NO verificar health aquí: etcd necesita quórum (2/3 nodos).
# Si verificamos aquí, el nodo 1 bloqueará hasta que 2 y 3 estén corriendo.
# La verificación de quórum se hace desde deploy-all.sh después de lanzar los 3 nodos.
echo "  etcd iniciado. Esperando a que los demás nodos se unan para formar quórum..."
sleep 3

# Verificar solo que el proceso arrancó (no que tenga quórum)
if systemctl is-active --quiet etcd; then
  echo "  ✅ Proceso etcd activo en ${NODE_NAME}"
else
  echo "  ❌ etcd no pudo iniciar. Revisa: journalctl -u etcd -n 30"
  exit 1
fi

echo ""
echo "══════════════════════════════════════════════════"
echo "  ✅ etcd configurado y activo en ${NODE_NAME}"
echo "  (quórum se verificará desde deploy-all.sh)"
echo "══════════════════════════════════════════════════"
