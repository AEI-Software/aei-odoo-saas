# SDD: HU-17 (Técnico) — Respaldos verificables de cada cliente y simulacro de restauración

- **Objetivo:** corregir los fallos silenciosos del sistema actual de respaldos (ruta de filestore errónea, falta de `pipefail`, omisión de clientes suspendidos, ausencia de `pg_dumpall --globals-only`, transporte sin TLS verificado y archivos sin cifrar en reposo) y dejar listo el procedimiento automatizado y verificable para el **Simulacro de Restauración #1**.
- **Ámbito técnico:** `infra/backup/` *(nuevo — fuente única de verdad de scripts, pruebas y simulacro)*, `k8s/backup/`, `portal/k8s_utils/manifests.py` (RBAC por namespace de tenant para `backup-runner`), `infra/postgres-ha/05-setup-pgbackrest.sh` y `docs/wiki/Runbook-Backup-and-Restore.md`.
- **Estado:** código, manifiestos, RBAC por namespace y pruebas cerrados (`21/12/2026`); pendiente operación externa (bucket S3 externo independiente y ejecución en vivo del Simulacro de Restauración #1 en Staging / `HU-24`).
- **Base de alcance (`v1.0`):** solo los 4 criterios aprobados en `docs/specs/v1-recorte-de-alcance.md`. Quedan fuera de esta historia el botón de descarga self-service desde el portal (`BACKLOG_V1_1_FUTURO`) y las alertas de respaldo fallido (`HU-25`).

---

## 1. Diagnóstico verificado en código (qué falla hoy)

| Área | Fallo verificado hoy | Impacto real |
| :--- | :--- | :--- |
| **Ruta de filestore (`k8s/backup/20-configmap-scripts.yaml:73`)** | Apunta a `/var/lib/odoo/.local/share/Odoo/filestore`, mientras que todos los despliegues (`manifests.py:163`, `06-odoo-admin.yaml:51`, `07-staging.yaml:72`) configuran `data_dir = /var/lib/odoo` (ruta real: `/var/lib/odoo/filestore`). | Cada respaldo nocturno de adjuntos no encuentra la carpeta, escribe `[WARN] skipping` y **termina con código `0` (falso éxito)** sin respaldar nada. |
| **Falta de `pipefail` y validación de integridad (`20-configmap-scripts.yaml:13,46,69,86,118`)** | Usa `#!/bin/sh` con `set -eu` (sin `pipefail`) y hace `pg_dump \| aws s3 cp -` / `kubectl exec tar \| aws s3 cp -`. | Si `pg_dump`, `kubectl exec` o `tar` falla a mitad del flujo, `aws s3 cp` devuelve `0` y guarda un respaldo vacío o corrupto como válido. |
| **Clientes suspendidos ignorados (`filestore-dump-all.sh:104-109`)** | Si un cliente está suspendido (`replicas=0`), `get pod` devuelve vacío y el script lo salta silenciosamente. | Un cliente suspendido por mora (`HU-15`) pierde respaldo de sus adjuntos justo durante su período de retención. |
| **Falta `pg_dumpall --globals-only`** | `pg-dump-all.sh` solo respalda bases `admin` y `odoo_*`, nunca roles ni permisos globales. | Restaurar en un PostgreSQL nuevo falla al no existir los roles `odoo-<tenant>` ni sus permisos. |
| **Tránsito y reposo sin cifrado real (`20-configmap-scripts.yaml:51,87,121,150,174`, `05-setup-pgbackrest.sh:56`)** | Todos los `aws s3` fuerzan `--no-verify-ssl` y suben `.dump`/`.tgz` sin cifrar; `05-setup-pgbackrest.sh` fuerza `repo1-s3-verify-tls=n` y un proxy local `stunnel` HTTP. | Los datos de los clientes viajan sin validación TLS y quedan expuestos en texto plano en el bucket S3. |
| **RBAC excesivo en `backup-runner` (`k8s/backup/10-rbac.yaml`)** | `ClusterRole/backup-runner` otorga `pods/exec` a nivel de todo el clúster. | Un compromiso de `backup-runner` podría ejecutar comandos en namespaces críticos ajenos a los tenants. |

---

## 2. Modelo de Amenazas (Security Threat Model)

- **Activos críticos:** bases de datos de todos los clientes (`admin`, `odoo_*`), roles PostgreSQL (`globals`), archivos adjuntos (`filestore`), clave de cifrado (`BACKUP_ENCRYPTION_KEY`) y credenciales S3 (`AWS_ACCESS_KEY_ID` / `AWS_SECRET_ACCESS_KEY`).
- **Fronteras de confianza:**
  - `backup-system` → PostgreSQL (solo lectura/dump, `PGPASSWORD` vía K8s Secret).
  - `backup-system` → namespaces de clientes `odoo-*` y `odoo-admin` (RBAC estrictamente acotado por `Role`/`RoleBinding` en cada namespace de tenant; `ClusterRole` solo mantiene `namespaces: [get, list]`).
  - `backup-system` → almacenamiento S3 externo independiente (HTTPS obligatorio con verificación TLS por defecto; cifrado en cliente AES-256-CBC + PBKDF2 SHA-256 antes de subir).
- **Controles obligatorios (`mandatory-secure-web-skills`):**
  - Fail-closed si falta `BACKUP_ENCRYPTION_KEY` (mínimo 24 caracteres), `S3_ENDPOINT` o `S3_BUCKET`, o si `S3_ENDPOINT` usa `http://` sin habilitación explícita de laboratorio (`S3_ALLOW_INSECURE_HTTP=1`).
  - Sin secretos en argumentos CLI visibles en `ps` (`openssl -pass env:BACKUP_ENCRYPTION_KEY`), sin claves en logs ni en el repositorio.
  - Pod auxiliar para clientes suspendidos siempre `readOnly: true`, `runAsNonRoot: true`, `runAsUser: 101`, `allowPrivilegeEscalation: false`, `capabilities.drop: ["ALL"]`, `automountServiceAccountToken: false`, con eliminación garantizada mediante `trap`.

---

## 3. Diseño de solución (3 bloques de código + 1 operativo externo)

### Bloque 1 — Scripts de respaldo verificables y cifrados (`infra/backup/` → sincronizados a `k8s/backup/20-configmap-scripts.yaml`)

| Archivo | Responsabilidad |
| :--- | :--- |
| `infra/backup/pg-dump-all.sh` | `#!/usr/bin/env bash` con `set -euo pipefail`. Valida env vars (`PGPASSWORD`, `S3_ENDPOINT` HTTPS, `S3_BUCKET`, `BACKUP_ENCRYPTION_KEY` >= 24 chars). Ejecuta `pg_dumpall --globals-only` a archivo temporal, valida tamaño > 0, cifra con OpenSSL AES-256-CBC (`-pbkdf2 -iter 600000 -md sha256`), sube a `globals/YYYY-MM-DD.sql.enc` con TLS verificado y valida tamaño remoto (`s3api head-object`). Luego respalda cada base (`admin` + `odoo\_%` con `ESCAPE '\'`), valida con `pg_restore --list` y tamaño > 0 antes de cifrar y subir a `pgdump/<db>/YYYY-MM-DD.dump.enc`, y verifica tamaño remoto. Falla explícitamente (`exit != 0`) si no hay bases o si cualquier paso falla. |
| `infra/backup/filestore-dump-all.sh` | `#!/usr/bin/env bash` con `set -euo pipefail`. Usa la ruta real `FILESTORE_BASE="/var/lib/odoo/filestore"`. Si existe un pod `Running`, verifica `test -d "$FILESTORE_BASE"`, genera `.tgz` en disco temporal, valida `gzip -t` y tamaño > 0, cifra a `.tgz.enc`, sube con TLS verificado y comprueba `head-object`. **Si el cliente está suspendido (`replicas=0`, sin pod activo) pero tiene PVC `odoo-data`**, levanta un pod efímero `readOnly` non-root en ese namespace (limpiado siempre con `trap`), respalda `/var/lib/odoo/filestore` y lo elimina. Si falta la carpeta o falla algún cliente, suma `ERRORS` y termina con código distinto de `0` (nunca falso éxito). |
| `infra/backup/prune-s3.sh` | `#!/usr/bin/env bash` con `set -euo pipefail`. Aplica retención verificable sobre `pgdump/` (7 diarios, 4 semanales, 3 mensuales), `globals/` (7 diarios, 4 semanales, 3 mensuales) y `filestore/` (7 diarios, 4 semanales) soportando objetos `.dump.enc`, `.sql.enc`, `.tgz.enc` (y formatos heredados). TLS verificado por defecto y conteo real de errores (elimina `\|\| true`). |
| `infra/backup/restore-drill.sh` | Script ejecutable para el **Simulacro de Restauración #1**: descarga `globals` + `pgdump/<db>` + `filestore/<db>` desde S3 externo, descifra con `BACKUP_ENCRYPTION_KEY`, restaura la BD en una base temporal verificando tablas/usuarios/adjuntos y restaura el filestore verificando archivos reales, midiendo y reportando **RTO** (tiempo total) y **RPO** (antigüedad del respaldo). |

### Bloque 2 — Manifiestos K8s, RBAC por namespace y `pgBackRest` S3 externo

| Archivo | Cambio |
| :--- | :--- |
| `k8s/backup/20-configmap-scripts.yaml` | Contiene la copia exacta de `pg-dump-all.sh`, `filestore-dump-all.sh` y `prune-s3.sh` (cubierta por test de paridad para evitar desvíos). |
| `k8s/backup/30-cronjob-pgdump.yaml`, `31-cronjob-filestore.yaml`, `32-cronjob-prune.yaml` | Fijar `postgres:16.4-alpine` (sin tag flotante); ejecutar con `/bin/bash`; inyectar `BACKUP_ENCRYPTION_KEY` (y opcionales `POSTGRES_HOST`, `POSTGRES_PORT`, `S3_VERIFY_TLS="true"`, `AWS_CA_BUNDLE`) desde `backup-s3-secret`; añadir volumen `emptyDir` en `/tmp` para archivos temporales cifrados con límite controlado. |
| `k8s/backup/10-rbac.yaml`, `k8s/06-odoo-admin.yaml`, `k8s/prod/06-odoo-admin-cloud.yaml`, `portal/k8s_utils/manifests.py` | Reducir `ClusterRole/backup-runner` a `namespaces: [get, list]` únicamente. Crear `Role/backup-filestore-runner` + `RoleBinding` exclusivamente dentro de `odoo-admin` y de cada namespace `odoo-<tenant>` generado por `portal/` (`pods: [get, list, create, delete]`, `pods/exec: [create]`, `persistentvolumeclaims: [get]`). |
| `infra/postgres-ha/05-setup-pgbackrest.sh` | Soportar repositorio S3 externo con HTTPS directo y **`repo1-s3-verify-tls=y`** por defecto (manteniendo compatibilidad explícita con stunnel solo si se activa `USE_LOCAL_STUNNEL=true`). |
| `docs/wiki/Runbook-Backup-and-Restore.md` | Corregir ruta real `/var/lib/odoo/filestore`, eliminar `--no-verify-ssl`, documentar descifrado AES-256 + `globals`, y agregar registro del **Simulacro de Restauración #1** (RTO/RPO medidos). |

### Bloque 3 — Operativo externo (Staging / servidor de Producción `HU-24`)
- Configurar bucket S3 externo independiente (fuera del clúster principal, p. ej. Cloudflare R2 / Backblaze B2 / AWS S3) con `BACKUP_ENCRYPTION_KEY` en `backup-s3-secret`.
- Ejecutar en vivo `infra/backup/restore-drill.sh` contra un cliente de prueba real y registrar en `docs/wiki/Runbook-Backup-and-Restore.md` el **RTO** y **RPO** reales medidos (evidencia para cerrar el criterio 4 y pasar la prueba #7 de `HU-22`).

---

## 4. Escenarios de aceptación (Given / When / Then)

```gherkin
Escenario: El respaldo de filestore falla de forma visible si falta la ruta real
  Dado que un ambiente de cliente no tiene el directorio /var/lib/odoo/filestore
  Cuando corre filestore-dump-all.sh
  Entonces el script termina con código de salida distinto de 0 y no sube ningún archivo vacío a S3

Escenario: Un fallo en pg_dump o tar nunca registra un respaldo válido
  Dado que pg_dump falla o entrega un volcado truncado
  Cuando corre pg-dump-all.sh
  Entonces el error se propaga (pipefail + validación pg_restore --list), no se sube objeto a S3 y el proceso termina con error

Escenario: Un cliente suspendido sigue recibiendo respaldo de base de datos y adjuntos
  Dado que un cliente tiene su Deployment escalado a 0 (sin pod Running) y su PVC odoo-data intacto
  Cuando corren pg-dump-all.sh y filestore-dump-all.sh
  Entonces se respaldan sus datos en PostgreSQL, los roles globales (pg_dumpall --globals-only) y su filestore mediante pod auxiliar read-only non-root que se elimina al finalizar

Escenario: Los respaldos viajan con TLS verificado y se guardan cifrados
  Dado que S3_ENDPOINT usa HTTPS y BACKUP_ENCRYPTION_KEY está configurado
  Cuando corren los respaldos y luego restore-drill.sh
  Entonces aws nunca usa --no-verify-ssl, los objetos en S3 quedan cifrados (.enc) y restore-drill.sh los descifra y valida su restauración intacta midiendo RTO y RPO
```

---

## 5. Plan de Verificación (Verification Plan)

### Pruebas automatizadas TDD (Red → Green → Refactor)
1. **`infra/backup/tests/test_backup_scripts.py` *(nuevo)*:**
   - Ejecuta `pg-dump-all.sh`, `filestore-dump-all.sh`, `prune-s3.sh` y `restore-drill.sh` con OpenSSL/tar/gzip reales y stubs locales de `psql`, `pg_dump`, `pg_dumpall`, `pg_restore`, `kubectl` y `aws`:
     - Fail-closed ante clave faltante/débil o `S3_ENDPOINT` HTTP sin override.
     - Éxito completo: `globals/*.sql.enc` + `pgdump/*/*.dump.enc` + `filestore/*/*.tgz.enc` cifrados y verificados con `head-object`, sin `--no-verify-ssl`.
     - Falla visible ante error de `pg_dump`, volcado vacío, ruta `/var/lib/odoo/filestore` inexistente o error de `tar`/`aws`.
     - Cliente suspendido (sin pod Running, PVC presente): crea pod `readOnly` non-root, respalda `/var/lib/odoo/filestore` y borra el pod auxiliar incluso si falla el upload.
     - `prune-s3.sh` respeta retención 7d / 4w / 3m en `pgdump/`, `globals/` y `filestore/` sobre `.enc` y reporta fallos al borrar.
     - `restore-drill.sh` descarga, descifra, restaura y reporta RTO y RPO reales.
     - Paridad exacta entre `infra/backup/*.sh` y `k8s/backup/20-configmap-scripts.yaml`.
2. **`portal/tests/test_security_hardening.py`:**
   - Verificar que `all_manifests()` incluye `Role/backup-filestore-runner` + `RoleBinding/backup-filestore-runner` acotados al namespace `odoo-<tenant>`.

### Automated Security Check
- **Security Scanner:** `bash -n` sobre todos los scripts `infra/backup/*.sh` e `infra/postgres-ha/05-setup-pgbackrest.sh`; validación YAML con detección de claves duplicadas sobre todo `k8s/`; `flake8` + `bandit` sobre `portal/` e `infra/backup/tests/`; suite completa `portal/tests/`.
- **Security Audit:** revisar ausencia de secretos en CLI/logs, verificación TLS activa por defecto, RBAC mínimo sin `pods/exec` cluster-wide y dejar documentado lo que requiere ejecución viva (bucket S3 externo + Simulacro #1 real).

---

## 6. Criterios de aceptación (trazables a HU-17)

- [x] Scripts en `infra/backup/` y `k8s/backup/20-configmap-scripts.yaml` usan `/var/lib/odoo/filestore`, `set -euo pipefail`, validación de integridad (`pg_restore --list`, `gzip -t`, `head-object`) y falla visible ante cualquier error (`21/12/2026`).
- [x] Respaldos incluyen clientes suspendidos (pod auxiliar `readOnly` non-root vía `kubectl create -f -` con `Role`/`RoleBinding` por namespace en `odoo-admin` y `portal/k8s_utils/manifests.py`), soporte para nombres de BD con guiones (`odoo_<slug>`), `pg_dumpall --globals-only` y retención verificada en `prune-s3.sh` (`21/12/2026`).
- [x] Transporte TLS verificado por defecto (sin `--no-verify-ssl`, rechazo fail-closed de `http://`) y cifrado cliente AES-256-CBC PBKDF2 SHA-256 en reposo (`.enc`) en CronJobs y `05-setup-pgbackrest.sh` (`21/12/2026`).
- [x] `infra/backup/restore-drill.sh`, `docs/wiki/Runbook-Backup-and-Restore.md` actualizado y suites TDD en verde (`18/18` en `infra/backup/tests/`, `51/51` en `portal/tests/`, `flake8`/`bandit`/`bash -n` limpios y `29` YAML / `111` documentos sin claves duplicadas, `21/12/2026`).
- [ ] **Pendiente operativo externo (Ronald / `HU-24`):** configurar bucket S3 externo independiente (con `BACKUP_ENCRYPTION_KEY` en `backup-s3-secret`) y ejecutar en vivo `infra/backup/restore-drill.sh` registrando RTO/RPO reales en `Runbook-Backup-and-Restore.md`. *(Se mantiene `HU-17` en `[~]` hasta completar esta ejecución en vivo.)*

---

## 7. Fuera de alcance

- Botón de descarga de respaldo desde el portal del cliente (`BACKLOG_V1_1_FUTURO`).
- Alertas automáticas por correo ante respaldo fallido o > 26 h (`HU-25`).
