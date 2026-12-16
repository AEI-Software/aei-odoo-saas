# -*- coding: utf-8 -*-
"""Keeps on the order line the company name the customer typed at checkout."""

from odoo import fields, models


class SaleOrderLineInstanceName(models.Model):
    """Add the customer's company name to the sale order line that buys an environment."""

    _inherit = 'sale.order.line'

    saas_instance_name = fields.Char(
        string='Environment name',
        copy=False,
        help='Company name entered at checkout. The environment subdomain is built from it.',
    )
