# -*- coding: utf-8 -*-
"""Database guarantee that a Banco Ganadero qrId belongs to exactly one transaction."""

import logging

from odoo import models

_logger = logging.getLogger(__name__)

_INDEX_NAME = 'payment_transaction_qr_ganadero_qr_id_uniq'


class PaymentTransactionGanaderoQrIdUniqueness(models.Model):
    """Add a partial unique index: transactions without a qrId may repeat, real ids may not."""

    _inherit = 'payment.transaction'

    def init(self):
        """Create the partial unique index; a pre-existing duplicate only logs a warning instead of blocking the upgrade."""
        super().init()
        try:
            with self.env.cr.savepoint():
                self.env.cr.execute(
                    f'CREATE UNIQUE INDEX IF NOT EXISTS {_INDEX_NAME} '
                    'ON payment_transaction (qr_ganadero_qr_id) '
                    "WHERE qr_ganadero_qr_id IS NOT NULL AND qr_ganadero_qr_id <> ''"
                )
        except Exception:
            _logger.warning(
                'QR Banco Ganadero: no se pudo crear el índice único de qrId '
                '(hay qrId duplicados); corregir los duplicados y actualizar el módulo.'
            )
