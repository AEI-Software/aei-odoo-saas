# SDD: HU-16 (Técnico) — Protección de la plataforma y aislamiento entre ambientes

- **Objetivo:** cerrar las brechas reales de seguridad y aislamiento en el aprovisionador (`portal/`), los módulos de Odoo (`addons/`), los manifiestos de Kubernetes (`k8s/`), la infraestructura (`infra/`) y el repositorio público, garantizando defensa en profundidad antes de lanzar `v1.0`.
- **Ámbito técnico:** `portal/`, `addons/odoo_k8s_saas`, `addons/odoo_k8s_saas_subscription`, `addons/odoo_k8s_saas_support`, `addons/payment_qr_ganadero`, `addons/payment_qr_mercantil` (retiro), `addons/aei_website`, `k8s/`, `infra/` y `.github/`.
- **Estado:** código, manifiestos y pruebas cerrados (`21/12/2026`); `payment_qr_mercantil` desinstalado en Staging (`25/12/2026`, quedando `payment_qr_ganadero` como único proveedor activo); pendiente operación en servidores vivos (rotación de claves PG, Grafana, Odoo `ADMIN_PASSWD` y Cloudflare `TUNNEL_TOKEN`, y separación física de Producción en `HU-24`).
- **Base de alcance (`v1.0`):** solo los 8 criterios aprobados en el backlog oficial (`docs/specs/v1-recorte-de-alcance.md`). Queda fuera el inventario formal de complementos externos (`BACKLOG_V1_1_FUTURO`) y la provisión física del servidor nuevo de Producción (`HU-24`).

---

## 1. Modelo de Amenazas (Security Threat Model)

### Resumen del componente
La plataforma AEI Software expone un sitio público + portal de clientes (`aei_website` / Odoo 18), recibe webhooks bancarios (`payment_qr_ganadero`) y administra ambientes multi-tenant en K3s a través de un aprovisionador interno FastAPI (`portal/`) con acceso a Kubernetes y PostgreSQL.

### Puntos de entrada y entradas no confiables
| Punto de entrada | Tipo | ¿Confiable? | Validación actual |
| :--- | :--- | :---: | :--- |
| `portal/` `/api/v1/instances/*` | HTTP interno (`X-API-Key`) | Parcial (servicio interno) | `tenant_id` reservado validado en 11 rutas; faltan listas blancas para `install_modules`, `custom_image`, `odoo_version`, `addons_repos`, `storage_gi`, `plan`, `odoo_conf` y `lines`. |
| `portal/` `/docs`, `/metrics`, `/metrics/tenants`, `/readyz` | HTTP público vía Ingress `portal.aeisoftware.com` | No | Sin autenticación; `/metrics/tenants` dispara llamadas a K8s; `/readyz` filtra excepciones. |
| Odoo RPC (`call_kw`) sobre `saas.instance`, `payment.provider`, `sale.subscription.line` | HTTP autenticado (usuario interno o cliente portal) | No | Usuarios internos leen secretos y disparan acciones hacia `portal/`; clientes portal leen `sale.subscription.line` ajenas. |
| `GET/POST /ticket/close` (`helpdesk_mgmt`) | HTTP autenticado (cliente portal) | No | Sin verificación de dueño ni método `POST` obligatorio (cualquier cliente puede cerrar un ticket ajeno). |
| `/contactus/submit`, `/web/login`, `/web/session/authenticate`, `/payment/qr_ganadero/*` | HTTP público Internet | No | Middlewares Traefik definidos pero no conectados a los Ingress; `/web/session/authenticate` falta en Cloudflare y Traefik. |

### Fronteras de confianza y supuestos de autenticación
- **Portal API ↔ Odoo:** autenticación por cabecera `X-API-Key` (hoy con valor por defecto `"changeme"` y comparación simple `!=`).
- **Staging ↔ Producción:** deben estar completamente aislados en RBAC, red, credenciales y modo de simulación (`AEI_BANK_SIMULATION=0` en Producción, `1` en Staging). Hoy comparten `ClusterRoleBinding` y los tenants aceptan tráfico `:8069` desde ambos namespaces.
- **Cliente A ↔ Cliente B:** cada cliente solo puede leer/operar sus propias suscripciones, líneas, ambientes y tickets en Odoo, y su pod en K3s no puede alcanzar otros tenants, la API de Kubernetes ni metadatos internos.

### Rutas de datos sensibles y acciones privilegiadas
| Activo / Acción | Ubicación actual | Riesgo verificado |
| :--- | :--- | :--- |
| `db_password` / `admin_passwd` de tenants | `portal/k8s_utils/manifests.py:139-161` (`ConfigMap/odoo-conf`) y `GET /config` | Almacenados en `ConfigMap` plano y devueltos por API; `k8s/06-odoo-admin.yaml:127` imprime `odoo.conf` a logs. |
| `GIT_TOKEN` | `portal/k8s_utils/manifests.py:264-274` | Embebido en URL de `git clone`, impreso a stdout/logs y enviado a cualquier URL `github.com`. |
| Inyección shell en `install_modules` | `portal/k8s_utils/manifests.py:193,365` | Interpolado sin validar dentro de `/bin/sh -c` en `odoo-init`. |
| Secretos en Odoo (`admin_password`, `odoo_conf`, `pod_logs`, 8 campos `qr_ganadero_*`, nota chatter `support_password`) | `saas_instance.py:60,72,76,242`, `provider_fields.py:40-89` | Sin `groups='base.group_system'`; accesibles por cualquier `base.group_user` vía RPC. |
| 11 métodos `action_*` hacia `portal/` + `action_send_credentials_email` | `addons/odoo_k8s_saas/models/saas_instance.py:115-634` | Ejecutan `DELETE`/`POST`/`PUT` al aprovisionador antes de validar acceso de escritura/administración en Odoo. |
| Contraseñas en repositorio público | `docs/wiki/Roadmap-Audit-v3-P0.md:71,74`, `docs/wiki/Operational-Runbook.md:229`, `infra/install-monitoring.sh:17`, `03-setup-pgbouncer.sh:51` | Expuestas en HEAD e historial; `gitleaks` corre con `--no-git` y excluye `docs/` e `infra/`. |

### Áreas prioritarias de revisión (disposición de hallazgos)
Todos los hallazgos listados en la tabla anterior se clasifican como **Verdaderos Positivos (True Positive)** críticos o altos y se remedian en las 4 fases de este plan.

---

## 2. Estado verificado vs. brechas a cerrar (4 fases de ejecución)

Lo que **ya está cumplido** (verificado en auditoría del `21/12/2026`, no se rehace):
- Nombres reservados (`admin`, `stg`, `kube-*`, 31 nombres) ya están bloqueados con HTTP `422` en las 11 rutas parametrizadas de `portal/routers/instances.py`.
- `credentials_token_hash` y `credentials_token_expires` ya tienen `groups='base.group_system'`.
- `sale.subscription` y `helpdesk.ticket` ya restringen lectura de portal; `saas.instance` y `saas.support.log` no exponen ACL al portal; rutas públicas de QR ya validan dueño o `access_token` (`HU-11B`).
- Ningún módulo depende de `payment_qr_mercantil` ni importa código de ese módulo.
- `manualBanco.md` ya no existe en el repositorio.

### Fase 1 — Endurecimiento de `portal/` (API, manifiestos de tenants e higiene de imagen)

| Cambio | Archivo(s) | Qué resuelve |
| :--- | :--- | :--- |
| Validación estricta y listas blancas | `portal/k8s_utils/validators.py` *(nuevo)*, `portal/routers/instances.py` | Validar `tenant_id` (slug + no reservado) en todas las rutas; `install_modules` solo `^[a-z][a-z0-9_]{0,62}$` por módulo; `odoo_version` en lista blanca (`18.0`); `custom_image` solo registros permitidos (`ghcr.io/aei-software/...`, `odoo:18.0-...`) y prohibir `:latest`; `addons_repos` solo HTTPS `github.com/AEI-Software/...`, rama segura (`^[A-Za-z0-9._/-]+$` sin `..`), `--` en `git clone`; `storage_gi` acotado (`5..500`); `plan` en `PLAN_RESOURCES`; `lines` en `1..2000`; `odoo_conf` bloqueando sobreescritura de claves protegidas (`db_host`, `db_port`, `db_user`, `db_password`, `admin_passwd`, `list_db`, `dbfilter`). |
| Protección de `gc.py` y `list_released_pvs` | `portal/routers/gc.py`, `portal/k8s_utils/client.py` | Incluir `odoo_admin` y `odoo_stg` en `_PROTECTED_DBS`, llamar `is_reserved()`, escapar `_` en `LIKE 'odoo\_%' ESCAPE '\'`, y excluir explícitamente namespaces protegidos. |
| Autenticación fail-closed y cierre de diagnóstico | `portal/main.py` | Eliminar valor por defecto `"changeme"` de `API_KEY` (fallar al arrancar si falta o es débil fuera de tests), comparar con `hmac.compare_digest`; deshabilitar `/docs`, `/redoc`, `/openapi.json` salvo `PORTAL_ENABLE_DOCS=1`; exigir `verify_key` en `/metrics` y `/metrics/tenants`; redactar errores internos en `/readyz` y en todos los HTTP `500` de `instances.py` y `gc.py` (devolver mensaje genérico y registrar detalle en logs). |
| Secretos de tenants y `clone-addons` sin `root` ni fuga de `GIT_TOKEN` | `portal/k8s_utils/manifests.py`, `portal/routers/instances.py` | Guardar `odoo.conf` en un `Secret` (`odoo-conf`, modo `0400`) en lugar de `ConfigMap`; redactar `db_password`/`admin_passwd` en `GET /{tenant_id}/config`; reemplazar `clone-addons` `root`+`apk add` por imagen `alpine/git:2.47.2` non-root usando header/env seguro sin imprimir `GIT_TOKEN` y solo para `github.com/AEI-Software/`; agregar `REVOKE ALL ON DATABASE ... FROM PUBLIC` en `_create_pg_user()`. |
| Endurecimiento de pods y `NetworkPolicy` de tenants | `portal/k8s_utils/manifests.py` | `automountServiceAccountToken: false`; `allowPrivilegeEscalation: false` y `capabilities: {drop: ["ALL"]}` en todos los contenedores; `NetworkPolicy` con `podSelector` en ingress (Traefik y solo `PORTAL_NAMESPACE` del entorno, no ambos `aeisoftware`+`staging`) y `except:` en egress `:443` bloqueando `10.0.0.0/8`, `172.16.0.0/12`, `192.168.0.0/16`, `169.254.169.254/32` y API K8s. |
| Higiene de imagen Docker | `portal/.dockerignore` *(nuevo)*, `portal/_debug_user_sync.py` *(eliminar)* | Eliminar script de depuración `_debug_user_sync.py` y excluir `tests/`, `__pycache__/`, `.env*`, `*.md` de la imagen de `portal/`. |

### Fase 2 — Endurecimiento de Odoo (`addons/`): ACLs, `ir.rule`, bloqueo de simulación y retiro de Mercantil

| Cambio | Archivo(s) | Qué resuelve |
| :--- | :--- | :--- |
| Proteger secretos y acciones en `saas.instance` | `addons/odoo_k8s_saas/models/instance/instance_security.py` *(nuevo)*, `addons/odoo_k8s_saas/models/saas_instance.py`, `views/saas_instance_views.xml` | Restringir con `groups='base.group_system'` a nivel de modelo los campos `admin_password`, `odoo_conf`, `pod_logs` y nuevo campo `support_password` (eliminando el `message_post` en texto plano del chatter en `saas_instance.py:242`, reduciendo el tamaño del archivo heredado); exigir permiso real (`check_access('write')` / `base.group_system`) ANTES de ejecutar llamadas HTTP en los 11 métodos `action_*` que llaman a `portal/` y en `action_send_credentials_email`. |
| Proteger credenciales bancarias y bloquear `state='test'` en Producción | `addons/payment_qr_ganadero/models/provider/provider_fields.py`, `models/simulator/provider_simulation.py`, `addons/aei_website/models/checkout/checkout_done.py` | Agregar `groups='base.group_system'` a los 8 campos secretos/caché de Banco Ganadero en `payment.provider`; agregar `@api.constrains('state')` que impide guardar `qr_ganadero` en `state='test'` cuando `AEI_BANK_SIMULATION=0`; verificar `_qr_ganadero_simulation_allowed()` antes de exponer `demo_password` en `checkout_done.py`. |
| Cerrar fuga cross-tenant de portal en suscripciones y soporte | `addons/odoo_k8s_saas_subscription/security/ir_rules.xml`, `addons/odoo_k8s_saas_support/controllers/ticket_security.py` *(nuevo)*, `addons/odoo_k8s_saas_support/security/support_security.xml` *(nuevo)* | Agregar `ir.rule` de portal sobre `sale.subscription.line` (`[('subscription_id.partner_id', 'child_of', [user.partner_id.id])]`); restringir cierre por cierre de suscripción cuando un vendedor sin permiso de instancia cierra; en `odoo_k8s_saas_support`, sobrescribir `/ticket/close` exigiendo `POST` + verificación de dueño (`_document_check_access`) y corregir el ACL excesivo de `helpdesk.ticket.stage` para `base.group_public` (`perm_write=False`), sin tocar `external_addons/`. |
| Retirar `payment_qr_mercantil` | `addons/payment_qr_mercantil/` *(eliminar)*, `.github/scripts/structure_baseline.json`, `AGENTS.md`, `CLAUDE.md`, `k8s/prod/06-odoo-admin-cloud.yaml` | Eliminar el módulo obsoleto del repositorio y de `structure_baseline.json`. *(En bases existentes con el módulo instalado, desinstalar antes de retirar en despliegue; se verifica en local/Staging.)* |

### Fase 3 — Manifiestos K3s, RBAC, NetworkPolicy, tasa de peticiones y `infra/postgres-ha/`

| Cambio | Archivo(s) | Qué resuelve |
| :--- | :--- | :--- |
| RBAC separado por entorno y mínimo privilegio | `k8s/04-rbac.yaml`, `k8s/07-staging.yaml`, `k8s/09-gc-cronjob.yaml`, `k8s/backup/10-rbac.yaml` | Separar el rol de Staging del de Producción (Staging no puede operar sobre `odoo-admin`, `aeisoftware`, `kube-system`, `cloudflare`, `backup-system`); quitar `serviceAccountName: saas-portal` del CronJob `pv-gc` (solo hace `curl` HTTP); acotar `backup-runner` sin `pods/exec` global innecesario. |
| Hardening de Deployments y `AEI_BANK_SIMULATION` | `k8s/05-portal.yaml`, `k8s/06-odoo-admin.yaml`, `k8s/prod/06-odoo-admin-cloud.yaml`, `k8s/07-staging.yaml` | Fijar `AEI_BANK_SIMULATION="0"` en Producción (`06-odoo-admin*.yaml`) y `"1"` en Staging (`07-staging.yaml`); fijar `PORTAL_NAMESPACE` (`aeisoftware` vs `staging`); eliminar `cat /etc/odoo/odoo.conf` en initContainers (`06-odoo-admin*.yaml`); activar `securityContext` (`runAsNonRoot: true`, `allowPrivilegeEscalation: false`, `capabilities.drop: [ALL]`) y fijar tag `alpine/git:2.47.2`; eliminar clave duplicada `imagePullPolicy` en `05-portal.yaml`. |
| Corrección de `NetworkPolicy` | `k8s/06b-odoo-admin-netpol.yaml`, `k8s/00-network-policy.yaml`, `k8s/prod/07-network-policies.yaml`, `k8s/07-staging.yaml` | Corregir bug `app: odoo` → `app: odoo-admin` en `06b-odoo-admin-netpol.yaml` (y agregar egress `:443` con exclusión privada); agregar `except` de redes privadas/metadata/API K8s en egress `:443`; contemplar namespace `traefik` junto a `kube-system`; agregar `NetworkPolicy` para `staging`. |
| Rate-limit perimetral completo | `k8s/03-traefik-middleware.yaml`, `k8s/06-odoo-admin.yaml`, `k8s/prod/06-odoo-admin-cloud.yaml`, `k8s/07-staging.yaml`, `infra/apply-cf-security-rules.sh` | Crear middleware Traefik `auth-ratelimit` para `/web/login` y `/web/session/authenticate`; conectar `contact-ratelimit`, `qr-bank-ratelimit` y `auth-ratelimit` en Ingress dedicados por ruta; incluir `/web/session/authenticate` y soporte de `www.aeisoftware.com` en `infra/apply-cf-security-rules.sh`. |
| Endurecimiento de scripts `infra/postgres-ha/` | `infra/postgres-ha/01-setup-etcd.sh`, `02-setup-patroni.sh`, `03-setup-pgbouncer.sh`, `04-setup-haproxy.sh` | Restringir `pg_hba` a rangos internos + `hostssl` (`ssl: 'on'`), autenticar Patroni REST API (`:8008`) y vincular a red interna, desactivar `stats admin if TRUE` en HAProxy (`:7000`) y exigir variables obligatorias sin contraseñas por defecto (`REPLICATOR_PASSWORD`), añadir `chmod 600/640` a configs sensibles y TLS interno en etcd/PgBouncer *(listo para aplicar en `HU-24`)*. |

### Fase 4 — Higiene del repositorio público, rotación de claves y `gitleaks`

| Cambio | Archivo(s) | Qué resuelve |
| :--- | :--- | :--- |
| Permisos locales y `.gitignore` | `.secrets.env` (`chmod 600`), `.gitignore` | Proteger `.secrets.env` local (`0600`) y añadir patrones `*.pem`, `*.key`, `*kubeconfig*`, `*.dump`, `*_debug_*.py`. |
| Depuración de secretos en docs y scripts | `docs/wiki/Roadmap-Audit-v3-P0.md`, `docs/wiki/Operational-Runbook.md`, `infra/install-monitoring.sh`, `dev-setup.sh` | Reemplazar las contraseñas reales/default por marcadores `<REDACTED_ROTATED>` o variables de entorno obligatorias. |
| Activar `gitleaks` real sobre historial sin puntos ciegos | `.gitleaks.toml`, `.gitleaksignore` *(nuevo)*, `.github/workflows/ci-cd.yml` | Quitar `--no-git` en `ci-cd.yml:65`, fijar `aquasec/trivy:0.58.1` (sin `:latest`), quitar `^docs/.*` e `^infra/.*` de `.gitleaks.toml` y listar en `.gitleaksignore` únicamente las huellas de los commits históricos cuyas claves ya fueron rotadas (así cualquier secreto nuevo en `docs/` o `infra/` bloquea CI inmediatamente sin reescribir historial git destructivamente). |
| **Acción operativa externa (Ronald en servidores vivos)** | Staging / laboratorio actual (`cruzoil`) y futuro servidor `HU-24` | Rotar en los servidores vivos la contraseña de PostgreSQL (`odoo`) y la de Grafana expuestas en los 3 commits históricos (`f571946`, `f6abd20`, `662b3d3`) y confirmar que la clave anterior devuelve error de autenticación. **Este criterio no se marca `[x]` hasta confirmar la rotación viva.** |

---

## 3. Escenarios de aceptación (Given / When / Then)

```gherkin
Escenario: El aprovisionador rechaza nombres reservados e inyecciones de comandos
  Dado que alguien autenticado con la API key llama al aprovisionador
  Cuando solicita eliminar "admin" o crear un ambiente con install_modules="base; id" o custom_image="evil/img:latest"
  Entonces el aprovisionador responde HTTP 422 y no crea ni modifica ningún recurso en K3s ni PostgreSQL

Escenario: Las pantallas de diagnóstico no son públicas y los errores no filtran detalles internos
  Dado que un usuario sin API key intenta abrir /docs, /openapi.json, /metrics o /metrics/tenants en el aprovisionador
  Cuando envía la solicitud HTTP
  Entonces /docs y /openapi.json no están disponibles (404) y /metrics exige autenticación válida (401)

Escenario: Un usuario interno sin permisos de administrador no puede leer secretos ni operar ambientes
  Dado que un usuario interno pertenece solo a base.group_user (sin base.group_system)
  Cuando intenta leer admin_password, odoo_conf, pod_logs o las claves de Banco Ganadero, o invoca action_delete / action_stop
  Entonces Odoo bloquea la lectura y las acciones con AccessError antes de realizar ninguna llamada HTTP al aprovisionador

Escenario: Un cliente del portal no puede leer suscripciones ni cerrar tickets de otro cliente
  Dado que existen el Cliente A y el Cliente B con suscripciones, líneas y tickets propios
  Cuando el Cliente A consulta sale.subscription.line o intenta cerrar un ticket del Cliente B vía /ticket/close
  Entonces no recibe ningún registro del Cliente B y el cierre del ticket ajeno es rechazado

Escenario: En Producción no se puede activar el modo prueba o simulación de pago
  Dado que la variable de entorno AEI_BANK_SIMULATION está en "0"
  Cuando un administrador intenta guardar el proveedor QR Banco Ganadero en estado "test"
  Entonces el sistema rechaza el cambio con ValidationError y tampoco expone contraseñas de demostración
```

---

## 4. Plan de Verificación (Verification Plan)

### Pruebas automatizadas TDD (Red → Green → Refactor)
1. **`portal/tests/`:**
   - `test_reserved_routes.py`: cubrir las 12 rutas parametrizadas (incluyendo `upgrade`, `PUT/PATCH config`, `backup`).
   - `test_input_validation.py` *(nuevo)*: inyección shell en `install_modules`, `:latest` / registro no permitido en `custom_image`, `odoo_version`, `addons_repos` (URL ajena, opción `-`, traversal `..`), `storage_gi` fuera de rango, `plan` inválido, claves protegidas en `odoo_conf`, `lines` fuera de rango.
   - `test_security_hardening.py` *(nuevo)*: `API_KEY` fail-closed + `compare_digest`, `/docs` y `/openapi.json` deshabilitados, `/metrics` protegido, `Secret/odoo-conf` en lugar de `ConfigMap`, `GET /config` redactado, `clone-addons` sin `root` ni `GIT_TOKEN` en stdout, `NetworkPolicy` con `except:` privados y `PORTAL_NAMESPACE` aislado, `REVOKE ALL ON DATABASE ... FROM PUBLIC`, `gc.py` con `odoo_admin`/`odoo_stg` protegidos y `LIKE` escapado.
2. **Odoo (`aei_test` en K3s local, sin red):**
   - `addons/odoo_k8s_saas/tests/test_instance_security.py` *(nuevo)*: `base.group_user` bloqueado al leer `admin_password`/`odoo_conf`/`pod_logs`/`support_password` y bloqueado al invocar `action_provision`/`action_stop`/`action_delete`/`action_save_config`/`action_send_credentials_email` (verificando con mock que `requests` no recibe 0 llamadas); `base.group_system` sí opera normalmente.
   - `addons/odoo_k8s_saas_subscription/tests/test_portal_isolation.py` *(nuevo)*: Cliente A no puede leer `sale.subscription` ni `sale.subscription.line` ni `saas.instance` del Cliente B.
   - `addons/odoo_k8s_saas_support/tests/test_ticket_security.py` *(nuevo)*: Cliente A no puede cerrar ticket del Cliente B vía `/ticket/close` y `base.group_public` no puede escribir en `helpdesk.ticket.stage`.
   - `addons/payment_qr_ganadero/tests/test_provider_security.py` *(nuevo)*: `base.group_user` bloqueado al leer las 8 credenciales bancarias; `AEI_BANK_SIMULATION=0` rechaza `state='test'` en `write()`/`create()` y bloquea `demo_password`.

### Automated Security Check
- **Security Scanner:** ejecutar `flake8`, `bandit -r addons/ portal/`, `python3 .github/scripts/structure_gate.py` (0 violaciones nuevas) y validación sintáctica de manifiestos YAML (`k8s/`). Confirmar cumplimiento de las reglas de `mandatory-secure-web-skills` (sin secretos por defecto, `hmac.compare_digest`, sin inyección shell/SQL, validación por lista blanca, fail-closed, sin fugas en logs/errores).
- **Security Audit:** al completar la implementación, revisar todos los archivos nuevos y modificados y documentar hallazgos y remediaciones aplicadas junto con lo que queda pendiente de ejecución viva en servidor (rotación de claves PG/Grafana y aplicación de manifiestos en `HU-24`).

---

## 5. Criterios de aceptación (trazables a HU-16)

- [x] Fase 1 cerrada (`21/12/2026`): `portal/` valida todas las entradas por lista blanca (`validators.py`), bloquea reservados en las 12 rutas y `gc.py`/`list_released_pvs`, usa `API_KEY` fail-closed + `hmac.compare_digest`, cierra `/docs`/`/redoc`/`/openapi.json` y protege `/metrics`, almacena `odoo.conf` en `Secret` (`0440`) y redacta `GET /config`, migra `clone-addons` a `alpine/git:2.47.2` non-root con `GIT_ASKPASS` sin fuga de `GIT_TOKEN`, agrega `REVOKE ALL ON DATABASE ... FROM PUBLIC`, endurece `NetworkPolicy`, elimina `_debug_user_sync.py`, añade `portal/.dockerignore` y pasa `49/49` pruebas en `portal/tests/`.
- [x] Fase 2 cerrada (`21/12/2026`): `groups='base.group_system'` en secretos de `saas.instance` (`instance_security.py`, eliminando `support_password` del chatter) y `payment.provider` (8 campos), guardias de permisos en los 12 métodos sensibles de `saas.instance` y `_saas_close_instances`, `ir.rule` de portal en `sale.subscription.line`, `/ticket/close` blindado con `POST`+CSRF+propiedad y revocación de escritura pública en `helpdesk.ticket.stage`, `AEI_BANK_SIMULATION=0` bloqueando `state='test'` y `demo_password`, retiro completo de `addons/payment_qr_mercantil/` (y línea base reducida de 76 a 63) y `18/18` nuevas pruebas de seguridad en verde (`405/406` en la regresión de los 6 módulos; única falla previa `TestPricingPage` de `HU-18`).
- [x] Fase 3 cerrada (`21/12/2026`): RBAC separado Staging vs Producción, `automountServiceAccountToken: false` y `securityContext` en Deployments/CronJobs, `AEI_BANK_SIMULATION=0` en Producción y `1` en Staging, eliminación de `cat /etc/odoo/odoo.conf`, pin de `alpine/git:2.47.2`, corrección de `NetworkPolicy` (`app: odoo-admin`, `except:` privados/metadata, `traefik` y `staging`), rate-limit Traefik (`contact-ratelimit`, `auth-ratelimit`, `qr-bank-ratelimit`) conectado a Ingress + `/web/session/authenticate` en Cloudflare, y endurecimiento de `infra/postgres-ha/01..04`. Verificado con `yaml.safe_load_all` (29/29 YAML sin claves duplicadas) y `bash -n` (5/5 scripts).
- [x] Fase 4 (código) cerrada (`21/12/2026`): `.secrets.env` en `0600`, `.gitignore` ampliado, contraseñas depuradas en 6 docs/scripts (`Roadmap-Audit-v3-P0.md`, `Operational-Runbook.md`, `Home.md`, `Production-Cloud-Environment.md`, `Roadmap-Hardening.md`, `install-monitoring.sh`, `dev-setup.sh`), `.gitleaks.toml` sin excluir `docs/` ni `infra/` (con `[allowlist].commits` solo para los 7 commits históricos) y `ci-cd.yml` sin `--no-git` y con `aquasec/trivy:0.58.1`.
- [ ] Fase 4 (operación viva — Ronald): rotar en servidores activos las claves expuestas en el historial (PostgreSQL `DB_PASSWORD`, Grafana, Odoo `ADMIN_PASSWD` y Cloudflare `TUNNEL_TOKEN` de `8879dca`/`7beade4`/`f138899`), verificar que las anteriores fallan, confirmar el escaneo `gitleaks` en verde en GitHub Actions y completar la separación física de BD Staging/Producción (`HU-24`). *(`payment_qr_mercantil` ya fue desinstalado en Staging el `25/12/2026`.)*

### Resumen de Auditoría de Seguridad (Automated Security Check — `21/12/2026`)
- **`portal/tests/`:** `49/49 OK` (`0.67s`).
- **Odoo (`aei_test`, 6 módulos):** `406` ejecutadas — `18/18` nuevas pruebas de seguridad HU-16 en verde; `0` errores; única falla preexistente conocida (`TestPricingPage`, `HU-18`).
- **`flake8 --select=E9,F63,F7,F82 portal/ addons/`:** `0` errores.
- **`bandit -r portal/ addons/ -ll` (excluyendo `tests/`):** `0` hallazgos Medium/High.
- **`python3 .github/scripts/structure_gate.py`:** `0` violaciones nuevas (`63` congeladas, bajó desde `76`).
- **YAML / TOML / Bash:** `29/29` manifiestos YAML válidos sin claves duplicadas; `.gitleaks.toml` válido; `7/7` scripts bash sin errores de sintaxis.
- **No verificado en vivo (pendiente de despliegue/operación):** `kubectl apply` en clúster vivo, `gitleaks` en CI (no instalado localmente), rotación viva de claves PG/Grafana, `apply-cf-security-rules.sh` contra Cloudflare y `infra/postgres-ha/` en `HU-24`.

---

## 6. Fuera de alcance

- Inventario documental de complementos externos (`BACKLOG_V1_1_FUTURO`).
- Provisión del servidor físico/cloud de Producción y aplicación viva de `infra/postgres-ha/` (`HU-24`).
- Refactorización completa de los archivos heredados (`saas_instance.py`, `sale_subscription.py`, `portal/routers/instances.py`) más allá de no hacerlos crecer (`HU-18B`).
