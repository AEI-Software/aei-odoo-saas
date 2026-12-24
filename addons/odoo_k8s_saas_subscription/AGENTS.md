# Sub-agent: odoo_k8s_saas_subscription (bridge)

Follow the root [AGENTS.md](../../AGENTS.md) workflow (SDD question, TDD, quality gate).
This file adds the rules specific to this module.

## Owns
- The bridge between OCA subscriptions and tenant provisioning: stage and template
  changes trigger provision, upgrade and suspend.
- Checkout customizations (B2B address form, cart warning) and the customer portal
  (`/my/...` instance pages).
- Billing crons: dunning, renewal, closed-subscription grace period, user-count sync.
- Subscription templates for the three plans (starter, pro, enterprise).

## Does not own
- Tenant lifecycle and K8s calls: `odoo_k8s_saas`.
- Marketing pages and the landing page: `aei_website`.
- Payment providers: `payment_qr_*`.

## Invariants
- Depends on `odoo_k8s_saas`; never the other way around.
- `auto_install` is `True`: installing its dependencies installs it too. Keep that in mind
  before adding a dependency.
- Schema or data changes: bump the manifest version and add a script under `migrations/`.
- Webhook and portal controllers must authenticate the caller and check ownership:
  a customer sees only their own instances (`security/ir_rules.xml`).

## TDD focus (write these tests first)
- Stage change → correct provisioning action (mock the call into `odoo_k8s_saas`).
- Plan upgrade and downgrade map to the right plan resources.
- Record rules: customer A cannot read customer B's instance.
- Dunning levels fire on the right day and suspension on the right day.
- Extra-user billing line when users exceed `included_users`.

## Key files
- `models/sale_subscription.py`, `models/sale_order.py`, `models/saas_instance.py`
- `controllers/portal.py`, `controllers/webhook.py`, `controllers/website_sale_guard.py`
- `security/ir_rules.xml`, `data/subscription_templates.xml`, `migrations/`


## Structure (root `AGENTS.md`: size, models layout, comments, names)
Legacy that breaks the rules (frozen, may not grow; split when you touch it, tests first):
- `models/sale_subscription.py` (621 lines; the lifecycle blocks of HU-15 already moved out).
- `views/subscription_portal_templates.xml` (681 lines).
- `controllers/portal.py` (363 lines).
- Loose files directly in `models/`: `sale_order.py`, `saas_instance.py`,
  `sale_subscription_template.py`, `sale_subscription.py`.

Target layout (proposed from the current method groups):
```
models/subscription/  subscription_fields.py   computed fields and portal URL
                      portal_actions.py        cancel, upgrade, reprovision
                      lifecycle_hooks.py       the write() hook: stage and template changes
                      dunning.py               reminder emails, suspend-overdue cron
                      closed_sync.py           closed-subscription grace-period cron
                      user_billing.py          user-count sync and extra-user line crons
models/order/         sale_order.py
models/instance/      saas_instance.py
models/template/      sale_subscription_template.py
views/portal/         one file per page: list, detail, plan change, backup
controllers/portal/   subscription_list.py, subscription_detail.py, plan_change.py, backup.py
```

## Subscription lifecycle rules (HU-15)

- **One clock for the overdue sequence:** the due date of an unpaid, posted renewal invoice
  (`account.move` with `subscription_id`). Never `recurring_next_date`: invoicing moves it before the
  customer pays. Days (calendar): `+1` reminder, `+3` final warning, `+5` suspension, `7` days of data
  retention after closing. The numbers live in `models/subscription/dunning.py`; the e-mails, the plan
  terms and `/terms` repeat them and tests compare them with those constants. Change one, change all.
- **Paying reactivates:** `models/billing/renewal_payment.py` resumes only environments suspended by this
  sequence (`dunning_level >= 3`), only if no other invoice is overdue and the subscription is not closed,
  clears the reminders and sends `email_template_saas_reactivated`.
- **Cancelling keeps the paid period:** `action_portal_cancel()` sets `cancel_at_period_end` when the period
  is paid and nothing is unpaid; `_saas_process_renewal()` (daily cron) closes it on the renewal date
  without invoicing. Otherwise it closes at once.
- **Grace period:** system parameter `saas.grace_period_days` (default 7). A wrong value keeps the last valid
  one (`saas.grace_period_days.last_valid`), then `SAAS_GRACE_PERIOD_DAYS`, then 7.
- **Closing is per environment:** each failure is logged and isolated; environments still in
  `draft`/`provisioning` are only stamped with `closed_date`.
- Tests: tag `saas_lifecycle`, fixtures in `tests/lifecycle_fixtures.py` (never touch the portal or SMTP).

## Environment start rules (HU-12)

- One entry point: `saas.instance._saas_start_environment()` (in `odoo_k8s_saas`) provisions once and sends
  the "environment in preparation" e-mail once. Billing (`saas_sale.py`) and this module both call it.
- Stage "In Progress" never creates an environment for a **paid** order: it is created when its invoice is
  paid. Only a free trial (order total zero, `trial/trial_rule.py`) may start one from here, and only if its
  company has not had a trial before (`is_trial`, `trial_company_key`: NIT, else e-mail domain, else partner).
- One live environment per order line (partial unique index in `models/instance/line_uniqueness.py`).
- Tests: tag `saas_provision`.

## Memory (Engram)
Follow the root `AGENTS.md` memory rules. Topic key prefix: `billing/odoo_k8s_saas_subscription-`.
Save: lifecycle and dunning decisions, migration gotchas, checkout and portal behavior.
