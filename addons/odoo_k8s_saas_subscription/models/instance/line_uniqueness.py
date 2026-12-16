# -*- coding: utf-8 -*-
"""Database guarantee: an order line has at most one live environment (HU-12)."""

import logging

from odoo import models

_logger = logging.getLogger(__name__)

_INDEX_NAME = 'saas_instance_order_line_live_uniq'


class SaasInstanceLineUniqueness(models.Model):
    """Add a partial unique index so a race can never create two environments for one line."""

    _inherit = 'saas.instance'

    def init(self):
        """Create the index; pre-existing duplicates only log a warning instead of blocking the upgrade."""
        super().init()
        try:
            with self.env.cr.savepoint():
                self.env.cr.execute(
                    f'CREATE UNIQUE INDEX IF NOT EXISTS {_INDEX_NAME} '
                    'ON saas_instance (sale_order_line_id) '
                    "WHERE sale_order_line_id IS NOT NULL AND state <> 'deleted'"
                )
        except Exception:  # noqa: BLE001 - never block an upgrade on legacy data
            _logger.warning(
                'SaaS: no se pudo crear el índice único por línea de pedido '
                '(hay ambientes duplicados); corregirlos y actualizar el módulo.'
            )
