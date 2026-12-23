# Sub-agent: payment_qr_ganadero

Follow the root [AGENTS.md](../../AGENTS.md) workflow (SDD question, TDD, quality gate).
This file adds the rules specific to this module.

## Owns
- QR Empresarial v1.17.4 payment provider for Banco Ganadero (`code = 'qr_ganadero'`):
  - Outbound API consumption: Point 2 (`/qrcode/access`), Point 3 (`/qrcode/collections`),
    Point 4 (`/qrcode/transactions`), and Point 5 (`/qrcode/status`).
  - Inbound webhooks exposed to Banco Ganadero: Point 6 (`POST /payment/qr_ganadero/login`)
    and Point 7 (`POST /payment/qr_ganadero/payments`) with Point 8 response codes
    (`COD000`, `COD001`, `COD002`, `COD003`).
  - Test/Demo mode (`state == 'test'`) with SVG QR generation and payment simulation. Demo mode
    **never calls the bank**: to test against the bank QA environment use `state == 'enabled'`
    with the QA base URL (see `docs/specs/payment-qr-ganadero-bank-testing.md`).
  - 3-second frontend status polling and 2-minute fallback cron (`_cron_qr_ganadero_poll_pending`).
    Both use the single safe check `tx._qr_ganadero_poll_one()` (`models/transaction/status_sync.py`):
    claim (atomic UPDATE, 10 s throttle in UTC) -> commit -> ask the bank with no DB lock -> apply the
    answer in a savepoint -> post-process at once. The cron only checks `enabled` providers, the last
    24 h, in batches of 50 (least recently checked first). Unexpected answers and communication
    failures are appended to `qr_ganadero_event_log` (visible on the transaction form). The first bank
    `transactionId`/`payDate` is never overwritten. Spec: `docs/specs/hu11a-status-sync.md`.
    The status route also post-processes a confirmed transaction (`_post_process`), like Odoo's own poll.
  - Diagnostics for the bank certification: "Probar conexión" (`models/provider/connection_check.py`)
    and the "Generar QR de prueba" wizard (`models/diagnostics/test_qr_wizard.py`), which creates a
    standalone pending transaction with no sale order (no invoice, subscription or tenant).
  - A rejected QR generation puts the transaction in `error` and is logged with the bank code only.

## Configuration
- Every bank value (base URL, apiKey, user, password, account reference) lives on the provider
  record and is entered from Odoo. Never in code, data files, tests or docs.
- Base URL is the host plus environment prefix (QA: `https://api.bg.com.bo/bgqa`); the module
  appends `/ws-servicio-codigo-qr-empresas/service/v1/qrcode/<point>`.

## Invariants & Security Rules
- **Server-to-server CSRF exceptions (documented per root `AGENTS.md`):**
  - `POST /payment/qr_ganadero/login` (`controllers/bank_webhook.py`): uses `csrf=False` because
    Banco Ganadero is an external server. Authenticates caller with alphanumeric `userName` and
    `password` verified via `hmac.compare_digest` and issues an HS256-signed JWT with expiration.
  - `POST /payment/qr_ganadero/payments` (`controllers/bank_webhook.py`): uses `csrf=False`
    because Banco Ganadero posts JSON with `Authorization: Bearer <jwt>`. Verified via strict
    HS256 signature and `exp` check. Must be **idempotent** on `qrId` (repeated notification
    returns `COD000` without double confirmation).
- The simulate route (`/payment/qr_ganadero/simulate`) only works when `provider.state == 'test'`.
- **Bank simulator (HU-20):** `models/simulator/bank_simulator.py` is the pure `SimulatedBank` (tests swap
  `requests.Session.post` for `bank.post`; tracks `expirationDate` in Bolivia time, supports `expire()` and
  rejects `pay()` on expired/cancelled QRs); in test mode `/status` and `/transactions` answer from the
  payment ledger (`provider_simulation.py`) with a failure scenario selectable on the provider (`ok`,
  `cancelled`, `expired`, `unknown_state`, `bank_error`, `timeout`). Setting `AEI_BANK_SIMULATION=0`
  (production) blocks every simulated reply and the simulate route. Test tags: `bank_sim` (verified in
  simulation) and `bank_real` (certified against the bank, skipped until QA credentials exist).
  Spec: `docs/specs/hu20-bank-simulator.md`.
- `/login` and `/payments` only answer while the provider is `enabled` (never in demo `test` mode),
  are rate-limited per address (`controllers/bank_rate_limit.py`, plus Traefik `qr-bank-ratelimit`
  and the Cloudflare rule) and log every rejected attempt without credentials or tokens.
- `/payments` locks the transaction row before confirming; cancelled or errored transactions are
  never confirmed and a different `transactionId` on a closed payment only logs a warning.
- Outbound calls go through `models/provider/bank_http_client.py` (shared session, 3 s connect /
  8 s read). The bank token lives 5 minutes: cache it by its `exp` claim and renew once on HTTP 401/500.
- `gloss` is sanitized to letters, digits and spaces; dates use the Bolivia calendar; a `qrId` is
  unique per transaction (partial unique index).
- **Public QR routes (HU-11B):** `/payment/qr_ganadero/display`, `/status` and `/simulate` only serve the
  payment's owner (logged in, `tx.partner_id == user.partner_id`) or the holder of its signed
  `access_token` (`models/transaction/access.py`, same HMAC format as Odoo's payment utils but usable
  outside a request). Every refusal is the same answer (`not available`; `/display` redirects to
  `/payment/status`), so a stranger cannot tell a missing reference from someone else's. Browser
  scripts only follow local paths (`/x`, never `//host`).
- Never log tokens, API keys, passwords, or JWT secrets.
- Every file under `addons/payment_qr_ganadero/` must stay under 200 lines (hard cap 250) and
  keep models inside logic sub-folders (`models/provider/`, `models/transaction/`,
  `models/payment_method/`).

## Memory (Engram)
Follow the root `AGENTS.md` memory rules. Topic key prefix: `payments/payment_qr_ganadero-`.

