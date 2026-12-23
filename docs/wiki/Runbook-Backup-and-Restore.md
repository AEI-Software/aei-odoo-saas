# Runbook: Backup y Restore

> **Actualizado:** 2026-12-21 (HU-17: respaldos cifrados verificables)  
> **Relacionado:** [Roadmap: Production Readiness 100 Tenants](Roadmap-Production-Readiness-100-Tenants.md) · [Operational Runbook](Operational-Runbook.md)

---

## Arquitectura de backups

```
capa 1  pgBackRest (físico/PITR)
        PostgreSQL 16 (archive_command) → S3 externo HTTPS (repo1-s3-verify-tls=y)
        bucket: $S3_BUCKET, path: /odoo-saas-ha
        Cifrado: aes-256-cbc en repositorio
        Full Domingos 02:00 AM, Diff Lun-Sáb 02:00 AM (BOT)
        Retención: full=4, diff=14, archive=4 full

capa 2  pg_dump lógico + roles globales (CronJob K8s pg-logical-dump)
        bucket: $S3_BUCKET, paths:
          - /globals/YYYY-MM-DD.sql.enc        (pg_dumpall --globals-only)
          - /pgdump/<db>/YYYY-MM-DD.dump.enc   (pg_dump -Fc -Z6 validado con pg_restore --list)
        Diario 03:30 AM, fuente: réplica HAProxy :5001
        Cifrado cliente: OpenSSL AES-256-CBC PBKDF2 SHA-256 (600 000 iteraciones)
        Retención: 7 daily, 4 weekly (domingo), 3 monthly (día 01)

capa 3  Filestore Odoo (CronJob K8s filestore-dump)
        Ruta real: /var/lib/odoo/filestore
        bucket: $S3_BUCKET, path: /filestore/<db>/YYYY-MM-DD.tgz.enc
        Diario 04:00 AM, vía kubectl exec (pod activo) o pod auxiliar read-only non-root
        (backup-fs-reader, busybox:1.36) para clientes suspendidos con PVC intacto
        Cifrado cliente: OpenSSL AES-256-CBC PBKDF2 SHA-256 (600 000 iteraciones)
        Retención: 7 daily, 4 weekly (domingo)
```

> **Fuente única de verdad:** los scripts viven en `infra/backup/` (`pg-dump-all.sh`, `filestore-dump-all.sh`, `prune-s3.sh`, `restore-drill.sh`) y se sincronizan de forma exacta en `k8s/backup/20-configmap-scripts.yaml` (verificado por `infra/backup/tests/test_backup_scripts.py`).  
> **Transporte y cifrado:** todos los scripts exigen `S3_ENDPOINT` con `https://`, verifican TLS por defecto (`S3_VERIFY_TLS=true`), fallan cerrado si falta `BACKUP_ENCRYPTION_KEY` (mínimo 24 caracteres) y verifican el tamaño remoto con `s3api head-object` tras cada subida.  
> **RBAC mínimo:** `ClusterRole/backup-runner` solo tiene `namespaces: [get, list]`. Los permisos `pods`, `pods/exec` y `persistentvolumeclaims` están acotados por namespace con `Role/backup-filestore-runner` en `odoo-admin` y en cada namespace `odoo-<tenant>`.

---

## 1. Estado y verificación de backups

### pgBackRest (capa 1)

```bash
# Desde cualquier nodo PG
ssh ubuntu@10.40.2.182   # pg-node1 (replica)
ssh ubuntu@10.40.2.174   # pg-node2 (leader actual)
ssh ubuntu@10.40.2.193   # pg-node3 (replica)

# Estado de la stanza
sudo -u postgres pgbackrest --stanza=odoo-saas info

# Verificar salud del stanza + archiving
sudo -u postgres pgbackrest --stanza=odoo-saas check

# Estado del WAL archiving en el líder
sudo -u postgres psql -c "SELECT archived_count, failed_count, last_archived_time, last_failed_time FROM pg_stat_archiver;"

# Ver log de cron de backups
sudo tail -50 /var/log/pgbackrest/cron.log
```

### pg_dump, globals y filestore (capas 2 y 3)

```bash
# Ver últimas ejecuciones de CronJobs
kubectl -n backup-system get cronjob
kubectl -n backup-system get jobs --sort-by=.status.startTime | tail -10

# Ver logs del último job pg_dump
kubectl -n backup-system logs -l app=pg-logical-dump --tail=50

# Ver logs del último job filestore
kubectl -n backup-system logs -l app=filestore-dump --tail=50

# Listar respaldos cifrados en S3 externo (con TLS verificado)
aws --endpoint-url "$S3_ENDPOINT" \
  s3 ls "s3://${S3_BUCKET}/globals/" --recursive | tail -20
aws --endpoint-url "$S3_ENDPOINT" \
  s3 ls "s3://${S3_BUCKET}/pgdump/" --recursive | tail -20
aws --endpoint-url "$S3_ENDPOINT" \
  s3 ls "s3://${S3_BUCKET}/filestore/" --recursive | tail -20
```

---

## 2. Backup self-service vía Portal API (Capa 4)

El endpoint `GET /api/v1/instances/{tenant_id}/backup` genera y descarga un ZIP completo (DB + filestore) de un tenant sin parar el pod. Usa `kubectl exec` para ejecutar `dump_db` dentro del pod del tenant, evitando la restricción `list_db=False` de Odoo 18.

**Cuándo usar:** backup puntual a petición de un cliente o antes de una migración.

```bash
# Descargar backup de un tenant
curl -s "https://portal.aeisoftware.com/api/v1/instances/<tenant_id>/backup" \
  -H "X-API-Key: $API_KEY" \
  -o "backup-<tenant_id>-$(date +%Y%m%d).zip"

# Staging
curl -s "https://portal-stg.aeisoftware.com/api/v1/instances/<tenant_id>/backup" \
  -H "X-API-Key: $STAGING_API_KEY" \
  -o "backup-<tenant_id>-$(date +%Y%m%d).zip"
```

---

## 3. Simulacro automatizado de restauración (`infra/backup/restore-drill.sh`)

Script para ejecutar la verificación integral (descarga desde S3 con TLS verificado, descifrado AES-256, restauración en una base temporal sin tocar la base viva, validación de tablas/usuarios y archivos del filestore, limpieza y cálculo de `RTO_SECONDS` y `RPO_HOURS`):

```bash
TARGET_DB="odoo_<tenant_id>" \
BACKUP_DATE="2026-12-21" \
S3_ENDPOINT="https://<endpoint-s3>" \
S3_BUCKET="<bucket>" \
AWS_ACCESS_KEY_ID="$AWS_ACCESS_KEY_ID" \
AWS_SECRET_ACCESS_KEY="$AWS_SECRET_ACCESS_KEY" \
BACKUP_ENCRYPTION_KEY="$BACKUP_ENCRYPTION_KEY" \
POSTGRES_HOST="postgres.aeisoftware.svc.cluster.local" \
POSTGRES_PORT="5000" \
PGPASSWORD="$PGPASSWORD" \
  bash infra/backup/restore-drill.sh
```

La salida reporta:
- `RESTORE_TABLES`, `RESTORE_USERS`, `RESTORE_FILES`
- `RTO_SECONDS` (tiempo total de descarga, descifrado, restauración y verificación)
- `RPO_HOURS` (antigüedad del volcado medida desde `LastModified` en S3)

---

## 4. Restaurar UN tenant desde pg_dump + globals cifrados

**Cuándo usar:** restaurar datos de un tenant específico sin afectar el cluster (o en un PostgreSQL limpio aplicando `globals.sql`). RPO: hasta 24h.

```bash
DB="odoo_<tenant_id>"
DATE="2026-12-21"

# 1. Descargar artefactos cifrados (sin --no-verify-ssl)
aws --endpoint-url "$S3_ENDPOINT" \
  s3 cp "s3://${S3_BUCKET}/globals/${DATE}.sql.enc" /tmp/globals.sql.enc
aws --endpoint-url "$S3_ENDPOINT" \
  s3 cp "s3://${S3_BUCKET}/pgdump/${DB}/${DATE}.dump.enc" /tmp/restore.dump.enc

# 2. Descifrar con OpenSSL usando la clave por variable de entorno
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 \
  -pass env:BACKUP_ENCRYPTION_KEY \
  -in /tmp/globals.sql.enc -out /tmp/globals.sql
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 \
  -pass env:BACKUP_ENCRYPTION_KEY \
  -in /tmp/restore.dump.enc -out /tmp/restore.dump

# 3. Validar integridad antes de restaurar
pg_restore --list /tmp/restore.dump >/dev/null

# 4. Solo en un cluster PostgreSQL nuevo: restaurar roles/permisos globales
psql -h postgres.aeisoftware.svc.cluster.local -p 5000 -U postgres \
  -f /tmp/globals.sql

# 5. Restaurar en una DB temporal y validar datos
psql -h postgres.aeisoftware.svc.cluster.local -p 5000 -U postgres \
  -c "CREATE DATABASE ${DB}_restore OWNER \"odoo-<tenant_id>\";"
pg_restore -h postgres.aeisoftware.svc.cluster.local -p 5000 -U postgres \
  -d "${DB}_restore" -Fc --no-owner --role="odoo-<tenant_id>" /tmp/restore.dump
psql -h postgres.aeisoftware.svc.cluster.local -p 5000 -U postgres \
  -d "${DB}_restore" -c "SELECT COUNT(*) FROM res_users WHERE active;"

# 6. Si OK: cambiar de base (detener el pod Odoo primero)
kubectl -n "odoo-<tenant_id>" scale deployment odoo --replicas=0
psql -h postgres.aeisoftware.svc.cluster.local -p 5000 -U postgres \
  -c "DROP DATABASE ${DB};" \
  -c "ALTER DATABASE ${DB}_restore RENAME TO ${DB};"
kubectl -n "odoo-<tenant_id>" scale deployment odoo --replicas=1

# 7. Limpiar archivos temporales descifrados
rm -f /tmp/globals.sql.enc /tmp/globals.sql /tmp/restore.dump.enc /tmp/restore.dump
```

---

## 5. Restaurar filestore de un tenant

**Cuándo usar:** recuperación de archivos adjuntos (`ir.attachment`) perdidos o corruptos. La ruta real de datos en todos los despliegues es `/var/lib/odoo/filestore`.

```bash
DATE="2026-12-21"
TENANT_ID="<tenant_id>"
DB="odoo_${TENANT_ID}"

# 1. Descargar y descifrar el filestore
aws --endpoint-url "$S3_ENDPOINT" \
  s3 cp "s3://${S3_BUCKET}/filestore/${DB}/${DATE}.tgz.enc" /tmp/fs.tgz.enc
openssl enc -d -aes-256-cbc -pbkdf2 -iter 600000 -md sha256 \
  -pass env:BACKUP_ENCRYPTION_KEY \
  -in /tmp/fs.tgz.enc -out /tmp/fs.tgz
tar -tzf /tmp/fs.tgz >/dev/null

# 2. Detener el pod Odoo del tenant para liberar el PVC RWO
kubectl -n "odoo-${TENANT_ID}" scale deployment odoo --replicas=0

# 3. Restaurar el archivo en /var/lib/odoo/filestore usando un pod temporal
kubectl -n "odoo-${TENANT_ID}" run restore-fs --rm -it --restart=Never \
  --image=busybox:1.36 \
  --overrides='{"spec":{"automountServiceAccountToken":false,"securityContext":{"runAsNonRoot":true,"runAsUser":101,"fsGroup":101},"volumes":[{"name":"data","persistentVolumeClaim":{"claimName":"odoo-data"}}],"containers":[{"name":"restore-fs","image":"busybox:1.36","command":["sh"],"stdin":true,"tty":true,"securityContext":{"allowPrivilegeEscalation":false,"capabilities":{"drop":["ALL"]}},"volumeMounts":[{"name":"data","mountPath":"/var/lib/odoo"}]}]}}' \
  -- sh
# Dentro del pod (o copiando /tmp/fs.tgz vía kubectl cp):
# mkdir -p /var/lib/odoo/filestore
# tar -xzf /tmp/fs.tgz -C /var/lib/odoo/filestore

# 4. Reiniciar Odoo y limpiar archivos temporales
kubectl -n "odoo-${TENANT_ID}" scale deployment odoo --replicas=1
rm -f /tmp/fs.tgz.enc /tmp/fs.tgz
```

---

## 6. Clientes suspendidos (`replicas=0`)

Cuando un cliente está suspendido por mora (`replicas=0`) y conserva su PVC `odoo-data`:
- `pg-dump-all.sh` respalda igualmente su base en PostgreSQL y los roles globales (`globals/`).
- `filestore-dump-all.sh` detecta la ausencia de un pod `Running`, verifica la existencia del PVC, levanta un pod efímero `backup-fs-reader` (`busybox:1.36`, `runAsNonRoot: true`, `runAsUser: 101`, `readOnly: true`, `automountServiceAccountToken: false`), archiva `/var/lib/odoo/filestore`, valida `gzip -t`, cifra, sube a S3 verificando `head-object` y **elimina el pod auxiliar incluso si ocurre un error**.

---

## 7. PITR full-cluster con pgBackRest (RTO ~15 min)

**Cuándo usar:** corrupción masiva de datos, rollback de migración fallida, recuperación ante desastre. Afecta **todos** los tenants del cluster.

> ⚠️ Requiere parar Patroni en todos los nodos. Planificar ventana de mantenimiento.

```bash
TARGET="2026-12-21 02:00:00+00"  # usar timestamp en UTC

for HOST in 10.40.2.182 10.40.2.174 10.40.2.193; do
  ssh ubuntu@$HOST "sudo systemctl stop patroni"
done

ssh ubuntu@10.40.2.182 "sudo rm -rf /var/lib/postgresql/16/patroni"

ssh ubuntu@10.40.2.182 "
  sudo -u postgres pgbackrest \
    --stanza=odoo-saas \
    --delta \
    --type=time \
    \"--target=${TARGET}\" \
    --target-action=promote \
    restore
"

ssh ubuntu@10.40.2.182 "sudo systemctl start patroni"
ssh ubuntu@10.40.2.182 "sudo patronictl -c /etc/patroni/patroni.yml list"

for HOST in 10.40.2.174 10.40.2.193; do
  ssh ubuntu@$HOST "sudo systemctl start patroni"
done

ssh ubuntu@10.40.2.182 "sudo patronictl -c /etc/patroni/patroni.yml list"
```

---

## 8. Disparar backup manual

```bash
# pg_dump + globals manual inmediato
kubectl -n backup-system create job --from=cronjob/pg-logical-dump \
  "manual-pg-$(date +%s)"

# filestore manual inmediato
kubectl -n backup-system create job --from=cronjob/filestore-dump \
  "manual-fs-$(date +%s)"

# Seguir logs en tiempo real
kubectl -n backup-system logs -f \
  "$(kubectl -n backup-system get pod -l app=pg-logical-dump \
     --sort-by=.metadata.creationTimestamp -o name | tail -1)"
```

---

## 9. Troubleshooting

| Síntoma | Diagnóstico | Solución |
|---|---|---|
| `BACKUP_ENCRYPTION_KEY must be at least 24 characters` | Clave faltante o corta en `backup-s3-secret` | Definir clave aleatoria >= 24 chars en el Secret |
| `S3_ENDPOINT uses insecure http://` | Endpoint sin HTTPS | Usar endpoint S3 HTTPS externo (o `S3_ALLOW_INSECURE_HTTP=1` solo en laboratorio aislado) |
| `Filestore path /var/lib/odoo/filestore not found` | Pod o PVC sin carpeta de filestore | Revisar `data_dir` en `odoo.conf` y montaje de PVC en `/var/lib/odoo` |
| `Remote size mismatch` | Subida truncada o error de red con S3 | Revisar logs del job y conectividad/cuota en el bucket S3 externo |
| Pod `backup-fs-reader` huérfano | Terminación abrupta (`SIGKILL`) antes del `trap` | Verificar `kubectl -n <ns> delete pod backup-fs-reader` y permisos `Role/backup-filestore-runner` |
| `pg_stat_archiver.failed_count` sube | Error de conectividad/credenciales S3 en `pgbackrest.conf` | Revisar `sudo -u postgres pgbackrest --stanza=odoo-saas check` y logs en `/var/log/pgbackrest/` |

---

## 10. Registro de Simulacro de Restauración #1

**Estado:** Pendiente de ejecución en vivo en Staging (`HU-24` — requiere bucket S3 externo y `BACKUP_ENCRYPTION_KEY` cargados en `backup-s3-secret`).

| Fecha | Cliente de prueba | Tamaño BD/Filestore | RTO medido | RPO medido | Resultado |
| :--- | :--- | :--- | :--- | :--- | :--- |
| *Pendiente (Staging / HU-24)* | *Por definir* | *Por medir* | *Por medir (`RTO_SECONDS`)* | *Por medir (`RPO_HOURS`)* | *Pendiente* |

Los resultados históricos de simulacros previos se documentan en [Restore Drill Hito 3](Restore-Drill-Hito-3.md).

**Frecuencia recomendada:** mensual.
