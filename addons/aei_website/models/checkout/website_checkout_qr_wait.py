"""HU-11B: values that let Step 3 wait safely for a QR payment, and renew an expired QR."""
from odoo import fields, models

# How long Step 3 keeps waiting for a QR before offering a new one (seconds).
# It is a screen deadline only: the bank keeps the QR payable until its own expiration date,
# and a payment made after the screen gave up is still confirmed by the background check.
QR_UI_VALIDITY_S = 1800


class WebsiteCheckoutQrWait(models.Model):
    """Signed token, screen deadline and QR renewal for the checkout wizard."""

    _inherit = "website"

    def _aei_qr_wait_values(self, tx):
        """Return the data the browser needs to poll ``tx``: its signed token and seconds left."""
        age = (fields.Datetime.now() - (tx.create_date or fields.Datetime.now())).total_seconds()
        return {
            "access_token": tx._qr_ganadero_access_token(),
            "expires_in": max(0, int(QR_UI_VALIDITY_S - age)),
        }

    def _aei_cancel_open_qr(self, partner, session):
        """Cancel the open QR of the session's order so a new one can be issued.

        The bank is asked once more first: a customer who paid at the last second must
        not lose that payment, so a QR the bank reports as paid is kept as it is.
        """
        order = self._aei_get_session_order(partner, session)
        if not order:
            return
        open_txs = self.env["payment.transaction"].sudo().search([
            ("sale_order_ids", "in", order.ids),
            ("provider_code", "=", "qr_ganadero"),
            ("state", "in", ["draft", "pending"]),
        ])
        for tx in open_txs:
            tx._qr_ganadero_poll_one()
            if tx.state in ("draft", "pending"):
                tx._set_canceled()
