# -*- coding: utf-8 -*-
"""Simulated Banco Ganadero QR Empresarial v1.17.4: same JSON formats, same failures, no network.

Pure Python (no database). Two uses:
* tests replace ``requests.Session.post`` with ``SimulatedBank.post`` to walk the real token and
  transport code (5-minute token, HTTP 401/500, timeouts);
* the provider in test mode builds one from its own payments (``from_ledger``) to answer /status
  and /transactions.

Assumptions not yet confirmed by the bank are listed in docs/specs/hu20-bank-simulator.md.
"""

import re
import time
from datetime import datetime

import requests

from ..provider.bank_formats import BOLIVIA_TZ, is_valid_ddmmyyyy, token_expiry
from .bank_wire import PNG_B64, SimulatedReply, bolivia_date, is_date_past, issue_sim_token

TOKEN_TTL_S = 300
STATE_REGISTERED, STATE_PAID, STATE_CANCELLED = 1, 2, 3
_GLOSS_OK = re.compile(r'[A-Za-z0-9 ]*')


class SimulatedBank:
    """In-memory bank: orders, tokens, a movable clock and queued failures."""

    def __init__(self, username='SIMUSER', password='SIMPASS', api_key='SIMKEY'):
        """Create an empty bank that accepts one collector login."""
        self._creds = (username, password, api_key)
        self.orders = {}
        self.calls = []
        self._offset = 0.0
        self._counter = 0
        self._failures = {}
        self._tokens = set()

    @classmethod
    def from_ledger(cls, entries):
        """Build a bank whose orders are the given dicts (qr_id, amount, currency, gloss, state, ...)."""
        bank = cls()
        for entry in entries:
            bank.orders[entry['qr_id']] = dict(entry)
        return bank

    # ── clock ────────────────────────────────────────────────────────────
    def now(self):
        """Return the simulated epoch (real time plus any advance)."""
        return time.time() + self._offset

    def advance(self, seconds):
        """Move the simulated clock forward."""
        self._offset += seconds

    def today(self):
        """Return today's Bolivia date as ddmmyyyy."""
        return bolivia_date(self.now())

    # ── scripting the bank ───────────────────────────────────────────────
    def pay(self, qr_id, tx_number=None):
        """Mark an active order as paid by a customer; reject expired or cancelled QRs."""
        order = self.orders[qr_id]
        state = self._effective_state(order)
        if state != STATE_REGISTERED:
            raise ValueError(f'QR {qr_id} cannot be paid in state {state}')
        self._counter += 1
        moment = datetime.fromtimestamp(self.now(), BOLIVIA_TZ)
        order.update(
            state=STATE_PAID, tx_number=tx_number or 900000000 + self._counter,
            payday=moment.strftime('%d%m%Y'), payhour=moment.strftime('%H:%M:%S'),
        )

    def cancel(self, qr_id):
        """Mark an order as cancelled (anulado)."""
        self.orders[qr_id]['state'] = STATE_CANCELLED

    def expire(self, qr_id):
        """Expire a QR by setting its expirationDate to yesterday in Bolivia (paid QRs stay paid)."""
        self.orders[qr_id]['expiration'] = bolivia_date(self.now(), -1)

    def _effective_state(self, order):
        """Return STATE_CANCELLED when a registered QR has passed its expirationDate."""
        if order['state'] == STATE_REGISTERED and is_date_past(order.get('expiration'), self.today()):
            return STATE_CANCELLED
        return order['state']

    def force_state(self, qr_id, state):
        """Force any orderState, e.g. 5 to reproduce an unknown value."""
        self.orders[qr_id]['state'] = state

    def fail_next(self, endpoint, http_status):
        """Answer the next call to the endpoint with the given HTTP error, once."""
        self._failures.setdefault(endpoint, []).append(http_status)

    def timeout_next(self, endpoint):
        """Make the next call to the endpoint time out, once."""
        self._failures.setdefault(endpoint, []).append('timeout')

    # ── HTTP entry point (requests.Session.post replacement) ─────────────
    def post(self, url, headers=None, json=None, timeout=None, verify=True, **_kwargs):
        """Handle one POST to /qrcode/<endpoint> and return a response-like object."""
        endpoint = url.rstrip('/').rsplit('/', 1)[-1]
        self.calls.append({'endpoint': endpoint, 'payload': json, 'headers': headers or {}})
        queued = self._failures.get(endpoint)
        if queued:
            failure = queued.pop(0)
            if failure == 'timeout':
                raise requests.exceptions.ReadTimeout('simulated bank timeout')
            return SimulatedReply(failure, {})
        handler = getattr(self, f'_handle_{endpoint}', None)
        if handler is None:
            return SimulatedReply(404, {})
        return SimulatedReply(*handler(headers or {}, json or {}))

    # ── reply builders (shared with the provider's test mode) ────────────
    def status_reply(self, qr_id):
        """Point 5 reply for one order."""
        order = self.orders.get(qr_id)
        if not order:
            return {'result': 'COD002', 'message': 'QR no encontrado'}
        state = self._effective_state(order)
        paid = state == STATE_PAID
        return {
            'result': 'COD000', 'message': 'Resultado satisfactorio', 'orderState': state,
            'payday': order.get('payday', '') if paid else '',
            'payHour': order.get('payhour', '') if paid else '',
            'transactionNumber': order.get('tx_number', 0) if paid else 0,
        }

    def orders_reply(self, start_date, end_date):
        """Point 4 reply: the orders created inside the date range."""
        if not (is_valid_ddmmyyyy(start_date) and is_valid_ddmmyyyy(end_date)):
            return {'result': 'COD002', 'message': 'Parámetros fuera del formato establecido'}
        start, end = (datetime.strptime(d, '%d%m%Y') for d in (start_date, end_date))
        listed = [
            self._order_row(qr_id, order) for qr_id, order in self.orders.items()
            if start <= datetime.strptime(order.get('created') or self.today(), '%d%m%Y') <= end
        ]
        return {'result': 'COD000', 'message': 'Resultado satisfactorio', 'orders': listed}

    def _order_row(self, qr_id, order):
        """One entry of the /transactions list (schema assumed, see the spec)."""
        status = self.status_reply(qr_id)
        return {
            'qrId': qr_id, 'orderState': status['orderState'], 'amount': order['amount'],
            'currency': order.get('currency', 'BOB'), 'gloss': order.get('gloss', ''),
            'payday': status['payday'], 'payHour': status['payHour'],
            'transactionNumber': status['transactionNumber'],
        }

    # ── endpoints ────────────────────────────────────────────────────────
    def _authorized(self, headers):
        """True when the Bearer token was issued by this bank and has not expired."""
        token = (headers.get('Authorization') or '').removeprefix('Bearer ').strip()
        return token in self._tokens and token_expiry(token, 0) > self.now()

    def _handle_access(self, headers, payload):
        """Point 2: issue a 5-minute token for the collector login."""
        username, password, api_key = self._creds
        creds_ok = (payload.get('userName'), payload.get('password')) == (username, password)
        if headers.get('X-Api-Key') != api_key or not creds_ok:
            return 200, {'result': 'COD001', 'message': 'Credenciales inválidas'}
        self._counter += 1
        token = issue_sim_token(self.now() + TOKEN_TTL_S, self._counter)
        self._tokens.add(token)
        return 200, {'result': 'COD000', 'message': 'Resultado satisfactorio', 'token': token}

    def _handle_collections(self, headers, payload):
        """Point 3: create an order; a hyphen in the gloss makes the real bank answer HTTP 500."""
        if not self._authorized(headers):
            return 401, {}
        if not _GLOSS_OK.fullmatch(str(payload.get('gloss', ''))):
            return 500, {}
        amount = payload.get('amount')
        valid = (
            isinstance(amount, (int, float)) and amount > 0
            and payload.get('currency') in ('BOB', 'USD')
            and is_valid_ddmmyyyy(payload.get('expirationDate'))
        )
        if not valid:
            return 200, {'result': 'COD002', 'message': 'Parámetros fuera del formato establecido'}
        self._counter += 1
        qr_id = f'SIM{self._counter:010d}'
        self.orders[qr_id] = {
            'qr_id': qr_id, 'amount': float(amount), 'currency': payload['currency'],
            'gloss': payload.get('gloss', ''), 'state': STATE_REGISTERED,
            'created': self.today(), 'expiration': payload['expirationDate'],
        }
        return 200, {'result': 'COD000', 'message': 'Resultado satisfactorio', 'qrId': qr_id, 'qrImage': PNG_B64}

    def _handle_status(self, headers, payload):
        """Point 5: order state."""
        if not self._authorized(headers):
            return 401, {}
        return 200, self.status_reply(payload.get('qrId'))

    def _handle_transactions(self, headers, payload):
        """Point 4: orders of a date range."""
        if not self._authorized(headers):
            return 401, {}
        return 200, self.orders_reply(payload.get('startDate'), payload.get('endDate'))
