# -*- coding: utf-8 -*-
"""HU-11B: who may see or change a QR payment from the public routes."""

from odoo import models
from odoo.tools import consteq, hmac as hmac_tool


class PaymentTransactionQrAccess(models.Model):
    """Signed access token and owner check for the public QR routes."""

    _inherit = 'payment.transaction'

    def _qr_ganadero_access_token(self):
        """Return the signed token that proves its holder started this payment."""
        self.ensure_one()
        return self._qr_ganadero_sign(self.reference, self.amount, self.partner_id.id)

    def _qr_ganadero_sign(self, *values):
        """Sign ``values`` like Odoo's payment utils, but without needing an HTTP request.

        The cron and the tests build tokens outside a request, where
        ``odoo.addons.payment.utils`` has no ``request`` to read the environment from.
        """
        token_str = '|'.join(str(value) for value in values)
        return hmac_tool(self.env(su=True), 'generate_access_token', token_str)

    def _qr_ganadero_find_authorized(self, reference, access_token, user):
        """Return the QR transaction of ``reference`` only if the caller may use it.

        The caller is authorized with a valid signed token, or as the logged-in
        customer the payment belongs to. Anything else returns an empty recordset,
        so callers answer identically for "missing", "unknown" and "not yours".
        """
        if not reference:
            return self.browse()
        tx = self.sudo().search(
            [('reference', '=', reference), ('provider_code', '=', 'qr_ganadero')],
            limit=1,
        )
        if not tx:
            return tx
        if access_token and consteq(str(access_token), tx._qr_ganadero_access_token()):
            return tx
        is_owner = (
            user and not user._is_public() and tx.partner_id
            and tx.partner_id == user.partner_id
        )
        return tx if is_owner else self.browse()
