# -*- coding: utf-8 -*-
"""Match environments to the order line that bought them (HU-12)."""

from odoo import api, models


class SaasInstanceLineMatching(models.Model):
    """One order line, one environment: lookups and values shared by every provisioning path."""

    _inherit = 'saas.instance'

    @api.model
    def _saas_find_for_line(self, order, line):
        """Return the live environment of ``line``, or an empty recordset.

        Environments created before lines were tracked have no line; they are
        taken as belonging to any line of their order so they are never duplicated.
        """
        domain = [('sale_order_id', '=', order.id), ('state', '!=', 'deleted')]
        if 'sale_order_line_id' in self._fields:
            domain.append(('sale_order_line_id', 'in', [line.id, False]))
        return self.search(domain, limit=1)

    @api.model
    def _saas_line_vals(self, line):
        """Return the values that tie a new environment to ``line``."""
        if 'sale_order_line_id' in self._fields:
            return {'sale_order_line_id': line.id}
        return {}
