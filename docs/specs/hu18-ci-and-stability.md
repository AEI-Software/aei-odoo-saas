# SDD: HU-18 (Técnico) — Pruebas automáticas continuas y estabilidad ante alta demanda

- **Objetivo:** asegurar que cada cambio en el código ejecute automáticamente las pruebas reales de Odoo, `portal/`, respaldos y JS en CI, que las revisiones de seguridad bloqueen cambios inseguros, que toda la suite del sitio público (incluida `/pricing`) pase en verde y que cada cliente tenga límites estrictos de conexiones a PostgreSQL y de memoria/tiempo para no saturar el servicio compartido.
- **Ámbito técnico:** `.github/workflows/ci-cd.yml`, `.github/workflows/ci.yaml`, `.github/scripts/security_gate.sh`, `addons/aei_website/tests/test_pricing_page.py`, `portal/k8s_utils/manifests.py`, `portal/routers/instances.py`, `portal/tests/`, `k8s/06-odoo-admin.yaml`, `k8s/prod/06-odoo-admin-cloud.yaml`, `k8s/07-staging.yaml`.
- **Estado:** código, workflows y pruebas locales cerrados (`21/12/2026`, `497/497` pruebas en verde); pendiente confirmar la primera corrida real en verde en GitHub Actions al abrir el PR.
- **Base de alcance (`v1.0`):** solo los 5 criterios aprobados en `docs/specs/v1-recorte-de-alcance.md`. Quedan fuera las pruebas base de todos los módulos, sondas adicionales de salud y la unificación de manifiestos por entorno (`BACKLOG_V1_1_FUTURO`).

---

## 1. Diagnóstico verificado en código

| Criterio | Estado inicial verificado | Solución |
| :--- | :--- | :--- |
| **1. Pruebas automáticas bloqueantes en CI** | `ci-cd.yml` solo valida sintaxis, Flake8 y `structure_gate.py`; no ejecuta `portal/tests/` (51), `infra/backup/tests/` (18), pruebas JS `node --test` (3 archivos) ni pruebas Odoo (406). `ci.yaml` publica imágenes sin esperar a `ci-cd.yml` ni escanearlas antes del push. | Agregar jobs bloqueantes `unit-tests` (`portal/tests/`, `infra/backup/tests/`, `node --test`) y `odoo-tests` (PostgreSQL 16 + Odoo 18 descartable corriendo los 6 módulos propios) en `ci-cd.yml`. Hacer que `ci.yaml` espere el éxito de `ci-cd.yml` (`workflow_run`) y ejecute `trivy image` bloqueante antes de pushear a GHCR. |
| **2. Controles de seguridad bloqueantes** | `gitleaks` (con historial), `bandit` y `security_gate.sh` bloquean, pero `pip-audit`, `semgrep` y `trivy config` tienen `continue-on-error: true`. `security_gate.sh` usa `find -maxdepth 3` y puede falsamente fallar con `.secrets.env` local ignorado por git. | Quitar `continue-on-error: true` en `pip-audit`, `semgrep` (`--error` en severidad alta) y `trivy config` (`--exit-code 1` en `CRITICAL,HIGH`, ignorando explícitamente solo `k8s/dev/`). Migrar el chequeo de secretos rastreados en `security_gate.sh` a `git ls-files` en cualquier profundidad. Fijar top-level `permissions: contents: read` en `ci.yaml` y añadir versión explícita en Actions. |
| **3. Pruebas del sitio público en verde** | `TestPricingPage.test_pricing_page_uses_own_chrome_and_renders_heading` falla (`405/406`) porque busca `<header id="top" class="d-none">`, pero `pricing_page.xml` usa `no_header=True` y Odoo 18 omite `<header id="top">` del DOM. | Corregir el assert para validar la ausencia de `<header id="top">` (y presencia de `.aei-site-header` y `.aei-footer`), logrando **`406/406` en verde**. |
| **4. Límite de conexiones BD (`db_maxconn`) y memoria/tiempo por cliente** | `PLAN_RESOURCES` y `odoo_conf_secret_manifest()` en `portal/k8s_utils/manifests.py` omiten `db_maxconn`, `limit_memory_soft`, `limit_memory_hard`, `limit_time_cpu` y `limit_time_real`; `_create_pg_user()` no fija `CONNECTION LIMIT` en PostgreSQL; `06-odoo-admin*.yaml` y `07-staging.yaml` omiten `db_maxconn`. | Definir límites por plan coherentes con HAProxy (`200` conexiones) y los límites RAM de cada pod (`starter`: `db_maxconn=8`, PG `CONNECTION LIMIT 16`; `pro`: `db_maxconn=12`, PG `CONNECTION LIMIT 32`; `enterprise`: `db_maxconn=16`, PG `CONNECTION LIMIT 48`), más `limit_memory_soft/hard` y `limit_time_cpu/real` en `odoo.conf` y actualización del `CONNECTION LIMIT` al cambiar de plan (`PATCH /upgrade`). Fijar `db_maxconn` en `odoo-admin` (`32`) y `odoo-stg` (`16`). |
| **5. `gc.py` nunca toca bases del sistema** | Ya corregido en `HU-16` (`_PROTECTED_DBS` incluye `admin`, `staging`, `odoo_admin`, `odoo_stg`, `postgres`, `template0/1`; `is_reserved()` activo; `LIKE 'odoo\_%' ESCAPE '\'`). | Agregar prueba TDD sobre `DELETE /api/v1/gc/dbs?dry_run=false` confirmando `0` sentencias `DROP DATABASE`/`DROP ROLE` sobre bases del sistema o reservadas. |

---

## 2. Tabla de límites por plan (`PLAN_RESOURCES`)

| Plan | `workers` | `cron_threads` | `db_maxconn` (Odoo) | PG `CONNECTION LIMIT` | `limit_memory_soft` | `limit_memory_hard` | `limit_time_cpu` / `real` | RAM pod |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| `starter` | 2 | 1 | `8` | `16` | `512 MiB` (`536870912`) | `750 MiB` (`786432000`) | `120 s` / `240 s` | `512Mi–1Gi` |
| `pro` | 4 | 1 | `12` | `32` | `768 MiB` (`805306368`) | `1024 MiB` (`1073741824`) | `120 s` / `240 s` | `1Gi–2Gi` |
| `enterprise` (Advanced) | 8 | 1 | `16` | `48` | `1024 MiB` (`1073741824`) | `1536 MiB` (`1610612736`) | `180 s` / `360 s` | `2Gi–4Gi` |

---

## 3. Escenarios de aceptación (Given / When / Then)

```gherkin
Escenario: Un cambio que rompe una prueba de Odoo, portal o respaldos bloquea la integración
  Dado que se abre un Pull Request hacia main o 18.0
  Cuando corre el flujo CI/CD
  Entonces se ejecutan automáticamente las pruebas de portal, respaldos, JS y los 6 módulos de Odoo junto con Gitleaks, Bandit, pip-audit, Semgrep y Trivy sin continue-on-error
  Y cualquier falla impide aprobar el cambio y evita publicar imágenes en GHCR

Escenario: Todas las pruebas del sitio público pasan en verde
  Dado que la página /pricing oculta el encabezado nativo con no_header=True
  Cuando corre la suite completa de los 6 módulos de Odoo
  Entonces TestPricingPage valida la ausencia de <header id="top"> y la presencia del cromo AEI, cerrando 406/406 en verde

Escenario: Cada cliente nace con límites estrictos de conexiones y memoria
  Dado que se aprovisiona un ambiente en plan Starter, Pro o Advanced
  Cuando el aprovisionador genera el Secret odoo-conf y crea el rol/BD en PostgreSQL
  Entonces odoo.conf incluye db_maxconn, limit_memory_soft, limit_memory_hard, limit_time_cpu y limit_time_real acordes al plan
  Y PostgreSQL aplica CONNECTION LIMIT sobre el rol y la base de datos del cliente

Escenario: La limpieza de bases huérfanas nunca elimina bases protegidas o reservadas
  Dado que PostgreSQL contiene admin, staging, odoo_admin, odoo_stg, odoo_portal y una base huérfana real odoo_cliente-viejo
  Cuando se ejecuta DELETE /api/v1/gc/dbs?dry_run=false
  Entonces solo elimina odoo_cliente-viejo y nunca ejecuta DROP sobre ninguna base protegida ni reservada
```

---

## 4. Plan de Verificación (Verification Plan)

1. **Pruebas TDD locales:**
   - `portal/tests/`: pruebas nuevas de `db_maxconn`, `limit_memory_*`, `limit_time_*`, PG `CONNECTION LIMIT` en create/upgrade y `DELETE /api/v1/gc/dbs` contra bases protegidas/reservadas.
   - `addons/aei_website/tests/test_pricing_page.py`: correr suite completa de los 6 módulos en `aei_test` confirmando **`406 / 406` (0 fallas, 0 errores)**.
   - `infra/backup/tests/`: **`18 / 18`**.
   - Pruebas JS (`node --test`): los 3 archivos `.test.mjs` en verde.
2. **Automated Security & Quality Gate:**
   - `bash .github/scripts/security_gate.sh`
   - `flake8 --select=E9,F63,F7,F82 portal/ addons/ infra/backup/tests/`
   - `bandit -r portal/ addons/ -ll` (excluyendo tests)
   - `python3 .github/scripts/structure_gate.py`
   - Validación YAML (`yaml.safe_load_all` con detección de claves duplicadas) sobre `.github/workflows/*.yml` y `k8s/**/*.yaml`.
3. **Verificación externa pendiente (al subir PR a GitHub):**
   - Confirmar la primera corrida real en verde en GitHub Actions (`ci-cd.yml` y `ci.yaml` encadenado).

---

## 5. Criterios de aceptación (trazables a HU-18)

- [x] `ci-cd.yml` configurado con jobs bloqueantes `unit-tests` (`portal/tests/`, `infra/backup/tests/`, JS `node --test`) y `odoo-tests` (PostgreSQL 16 + Odoo 18 corriendo los 6 módulos propios); `ci.yaml` encadenado vía `workflow_run` y con escaneo bloqueante `aquasec/trivy:0.58.1 image` antes de publicar en GHCR (`21/12/2026`, YAML validado sin claves duplicadas).
- [x] `pip-audit`, `semgrep` (`--severity ERROR --error`) y `trivy config` (`--exit-code 1`, excluyendo solo `k8s/dev` y `external_addons`) sin `continue-on-error: true`; `gitleaks` revisa historial y `security_gate.sh` audita archivos rastreados a cualquier profundidad (`21/12/2026`, `Security gate PASSED`).
- [x] `TestPricingPage` corregido (`assertFalse(tree.xpath('//header[@id="top"]'))`) y suite completa de los 6 módulos de Odoo en **`406/406` en verde (0 fallas, 0 errores)** (`21/12/2026`).
- [x] `db_maxconn`, `limit_memory_soft/hard`, `limit_time_cpu/real` y PostgreSQL `CONNECTION LIMIT` (en alta y upgrade) implementados y cubiertos por pruebas en `portal/` (`62/62` en verde), más `db_maxconn` fijado en `odoo-admin` (`32`) y `odoo-stg` (`16`) (`21/12/2026`).
- [x] `gc.py` verificado con pruebas de `GET` y `DELETE` protegiendo bases del sistema (`admin`, `staging`, `odoo_admin`, `odoo_stg`) y nombres reservados (`21/12/2026`).
- [ ] **Verificación en vivo en GitHub Actions:** confirmar corrida verde en el primer PR/push a GitHub (`ci-cd.yml` + `ci.yaml`). *(Se mantiene `HU-18` en `[~]` hasta confirmar la corrida real en GitHub Actions.)*
