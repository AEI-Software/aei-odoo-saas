# -*- coding: utf-8 -*-
"""Provider in test mode: Points 4 and 5 answered from the payment ledger, with failure scenarios."""

import logging
import os
from datetime import timezone

from odoo import _, api, fields, models
from odoo.exceptions import ValidationError

from ..provider.bank_formats import BOLIVIA_TZ, is_valid_ddmmyyyy
from .bank_simulator import STATE_CANCELLED, STATE_PAID, STATE_REGISTERED, SimulatedBank

_logger = logging.getLogger(__name__)

_OFF_VALUES = ('0', 'false', 'no', 'off')
_STATE_BY_TX = {'done': STATE_PAID, 'cancel': STATE_CANCELLED, 'error': STATE_CANCELLED}
_LEDGER_LIMIT = 500
_UNKNOWN_ORDER_STATE = 5


def _bolivia(naive_utc):
    """Convert a naive UTC datetime (Odoo's storage) to Bolivia local time."""
    return naive_utc.replace(tzinfo=timezone.utc).astimezone(BOLIVIA_TZ)


class PaymentProviderGanaderoSimulation(models.Model):
    """Simulation settings and replies of the Banco Ganadero provider in test mode."""

    _inherit = 'payment.provider'

    qr_ganadero_sim_scenario = fields.Selection(
        [
            ('ok', 'Normal'),
            ('cancelled', 'QR anulado'),
            ('expired', 'QR vencido'),
            ('unknown_state', 'Estado desconocido (5)'),
            ('bank_error', 'Error del banco (COD002)'),
            ('timeout', 'Banco sin respuesta'),
        ],
        string='Escenario del simulador',
        default='ok',
        help='Solo en modo Prueba: qué respuesta da el banco simulado al consultar estado u órdenes.',
    )

    @staticmethod
    def _qr_ganadero_simulation_allowed():
        """Return False when the environment forbids simulation (AEI_BANK_SIMULATION=0 in production)."""
        return os.environ.get('AEI_BANK_SIMULATION', '1').strip().lower() not in _OFF_VALUES

    def _qr_ganadero_ensure_simulation(self):
        """Raise when this environment must never simulate bank payments."""
        if not self._qr_ganadero_simulation_allowed():
            raise ValidationError(_('QR Banco Ganadero: la simulación está bloqueada en este ambiente.'))

    @api.constrains('state', 'code')
    def _check_qr_ganadero_simulation_state(self):
        """Prevent saving qr_ganadero in test mode when AEI_BANK_SIMULATION forbids it."""
        for provider in self:
            if provider.code == 'qr_ganadero' and provider.state == 'test':
                provider._qr_ganadero_ensure_simulation()

    def _qr_ganadero_sim_bank(self, qr_id=None):
        """Build a SimulatedBank from this provider's transactions (one qrId, or the latest ones)."""
        domain = [('provider_id', '=', self.id), ('qr_ganadero_qr_id', '!=', False)]
        if qr_id:
            domain.append(('qr_ganadero_qr_id', '=', qr_id))
        txs = self.env['payment.transaction'].sudo().search(domain, order='id desc', limit=_LEDGER_LIMIT)
        return SimulatedBank.from_ledger([self._qr_ganadero_ledger_entry(tx) for tx in txs])

    @staticmethod
    def _qr_ganadero_ledger_entry(tx):
        """Translate one payment.transaction into the bank's view of the order."""
        entry = {
            'qr_id': tx.qr_ganadero_qr_id,
            'amount': tx.amount,
            'currency': tx.currency_id.name or 'BOB',
            'gloss': tx.reference,
            'state': _STATE_BY_TX.get(tx.state, STATE_REGISTERED),
            'created': _bolivia(fields.Datetime.to_datetime(tx.create_date)).strftime('%d%m%Y'),
        }
        if entry['state'] == STATE_PAID:
            number = tx.qr_ganadero_transaction_id or ''
            pay_date = tx.qr_ganadero_pay_date or ''
            paid_at = _bolivia(fields.Datetime.to_datetime(tx.last_state_change or tx.create_date))
            entry.update(
                tx_number=int(number) if number.isdigit() else 900000000 + tx.id,
                payday=pay_date if is_valid_ddmmyyyy(pay_date) else paid_at.strftime('%d%m%Y'),
                payhour=paid_at.strftime('%H:%M:%S'),
            )
        return entry

    def _qr_ganadero_sim_status(self, qr_id):
        """Point 5 in test mode: ledger state, altered by the selected failure scenario."""
        self._qr_ganadero_ensure_simulation()
        scenario = self.qr_ganadero_sim_scenario or 'ok'
        if scenario == 'timeout':
            _logger.warning('QR Banco Ganadero [SIM]: el banco simulado no responde a /status.')
            return {}
        if scenario == 'bank_error':
            return {'result': 'COD002', 'message': 'Parámetros fuera del formato establecido'}
        reply = self._qr_ganadero_sim_bank(qr_id).status_reply(qr_id)
        if reply['result'] == 'COD000' and scenario in ('cancelled', 'expired', 'unknown_state'):
            reply['orderState'] = _UNKNOWN_ORDER_STATE if scenario == 'unknown_state' else STATE_CANCELLED
        return reply

    def _qr_ganadero_sim_transactions(self, start_date, end_date):
        """Point 4 in test mode: orders of the range from the ledger; failures raise like the real call."""
        self._qr_ganadero_ensure_simulation()
        scenario = self.qr_ganadero_sim_scenario or 'ok'
        if scenario == 'timeout':
            raise ValidationError(_('Error de comunicación con Banco Ganadero en /transactions.'))
        if scenario == 'bank_error':
            raise ValidationError(_('QR Banco Ganadero (COD002): Parámetros fuera del formato establecido'))
        reply = self._qr_ganadero_sim_bank().orders_reply(start_date, end_date)
        if reply['result'] != 'COD000':
            raise ValidationError(_('QR Banco Ganadero (%s): %s') % (reply['result'], reply['message']))
        return reply
