# Sub-agent: odoo_k8s_saas (core)

Follow the root [AGENTS.md](../../AGENTS.md) workflow (SDD question, TDD, quality gate).
This file adds the rules specific to this module.

## Owns
- `saas.instance`: tenant record and its state machine
  `draft → provisioning → ready → suspended → pending_delete → error → deleted`.
- Sync with Kubernetes through the portal API (`PORTAL_URL`, `PORTAL_KEY` env vars).
- Product fields that drive provisioning (`odoo_version`, `custom_image`,
  `install_modules`, `addons_repos_json`) and the `Odoo-SaaS` product category.

## Does not own
- Billing, subscriptions, checkout: `odoo_k8s_saas_subscription`.
- Anything public-facing: `aei_website`.

## Invariants
- This is the **lowest** layer. It must never import or depend on the subscription,
  support or website modules.
- State changes go through the state machine, never by writing `state` ad hoc.
- Never repair a tenant with `kubectl`. The record would desync from the cluster.
- Never hardcode the portal URL or key. Keep reading them from the environment.

## TDD focus (write these tests first)
- Valid and invalid state transitions.
- Provisioning call builds the right payload for each plan (mock the portal HTTP call).
- The reconcile cron handles an unreachable portal without raising. Locally it logs a
  DNS warning because there is no portal; that is expected, not a bug.

## Key files
- `models/saas_instance.py`, `models/product.py`, `models/saas_sale.py`
- `data/product_category.xml`, `data/ir_cron.xml`


## Structure (root `AGENTS.md`: size, models layout, comments, names)
Legacy that breaks the rules (frozen, may not grow; split when you touch it, tests first):
- `models/saas_instance.py` (644 lines), `models/saas_sale.py` (272 lines).
- `data/mail_template_branding_override.xml` (349 lines).
- Loose files directly in `models/`: `saas_instance.py`, `product.py`, `saas_sale.py`.

Target layout (proposed from the current method groups):
```
models/instance/   instance_fields.py       fields and constraints
                   provisioning_actions.py  provision, upgrade, stop, resume
                   deletion_actions.py      request delete, delete, pending-delete cron
                   config_actions.py        fetch/save config, logs, patch addons
                   status_sync.py           check status, reconcile cron, orphan DB cleanup
models/product/    product_template.py
models/billing/    invoice_provisioning.py  payment state, provision when paid
                   tenant_naming.py         category check and tenant id generation
data/mail/         one file per mail template
```

## Environment names (HU-12)

- The subdomain comes from the **company** name, never the person's: `saas_instance_name` on the order
  line (typed at checkout), then `partner.company_name`, then the commercial partner, then the contact
  (`models/naming/instance_naming.py::_saas_company_name`). Both billing and subscription generators
  call `saas.instance._saas_build_tenant_id`, which cleans accents, caps at 48 characters and resolves
  collisions (`-<subscription code>`, then `-2`, `-3`...).
- Reserved names (`admin`, `stg`, `portal`, `kube-*`...) live in `tools/tenant_names.py`, repeated in
  `portal/k8s_utils/reserved.py`; a test fails if the two lists differ. `odoo-admin` is production.
- The plan key `enterprise` is shown to people as **Advanced**.
- Tests: tag `saas_naming` (Odoo) and `portal/tests` (run from `portal/` with `pytest --import-mode=importlib`).
- `_saas_start_environment()` runs after the commit (`cr.postcommit`, own cursor): a rolled-back invoice can no
  longer leave an orphan namespace, and the portal call no longer holds the accounting transaction. Tests run it
  inline; use context `saas_defer_start=True` to test the deferral.
- Portal (`portal/`): `GET /instances/{id}` answers `ready` / `provisioning` / `stopped` / `error` and 404 when the
  namespace is gone; `POST /instances` takes a Postgres advisory lock per name (HTTP 409 if busy) and drops any
  half-created role/database on failure. Tests: `cd portal && pytest --import-mode=importlib tests`.

## Memory (Engram)
Follow the root `AGENTS.md` memory rules. Topic key prefix: `saas-core/odoo_k8s_saas-`.
Save: state-machine decisions, provisioning payload gotchas, portal API behavior.
