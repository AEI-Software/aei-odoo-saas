# -*- coding: utf-8 -*-
"""One free trial per company (HU-12)."""

import re

from odoo import api, fields, models

# Personal mail providers say nothing about the company behind an address.
FREE_MAIL_DOMAINS = frozenset({
    'gmail.com', 'googlemail.com', 'hotmail.com', 'outlook.com', 'live.com', 'yahoo.com',
    'icloud.com', 'me.com', 'proton.me', 'protonmail.com',
})


class SaasInstanceTrialLimit(models.Model):
    """Remember which company a trial belongs to, so it cannot be repeated."""

    _inherit = 'saas.instance'

    is_trial = fields.Boolean(string='Free trial', copy=False, index=True)
    trial_company_key = fields.Char(
        string='Trial company key', copy=False, index=True,
        help='Identity of the company that used its free trial: NIT, else e-mail domain, else partner.',
    )

    @api.model
    def _saas_trial_key(self, partner):
        """Return the identity of the company behind ``partner``.

        Order: NIT (digits and letters only), corporate e-mail domain, commercial partner.
        """
        commercial = partner.commercial_partner_id
        vat = re.sub(r'[^0-9A-Za-z]', '', commercial.vat or partner.vat or '').upper()
        if vat:
            return f'nit:{vat}'
        domain = (partner.email or '').rpartition('@')[2].strip().lower()
        if domain and domain not in FREE_MAIL_DOMAINS:
            return f'mail:{domain}'
        return f'partner:{commercial.id}'

    @api.model
    def _saas_trial_used(self, partner):
        """Return True when the company of ``partner`` already had a free trial (even a deleted one)."""
        key = self._saas_trial_key(partner)
        return bool(self.sudo().with_context(active_test=False).search_count(
            [('is_trial', '=', True), ('trial_company_key', '=', key)],
        ))
