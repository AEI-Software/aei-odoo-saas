# -*- coding: utf-8 -*-
"""The admin password never travels by e-mail: the customer opens a one-use link (HU-13)."""

import hashlib
import secrets
from datetime import timedelta

from odoo import fields, models

# How long the e-mailed link stays valid.
CREDENTIALS_LINK_DAYS = 7


def _hash(token):
    """Return the digest stored instead of the token, so a database leak gives no usable link."""
    return hashlib.sha256(token.encode()).hexdigest()


class SaasInstanceCredentialsLink(models.Model):
    """One-use link that shows the admin password to the customer who owns the environment."""

    _inherit = 'saas.instance'

    credentials_token_hash = fields.Char(copy=False, index=True, groups='base.group_system')
    credentials_token_expires = fields.Datetime(copy=False, groups='base.group_system')
    demo_password_shown = fields.Boolean(
        string='Demo password shown', copy=False,
        help='The demo confirmation screen already displayed the password once.',
    )

    def _saas_issue_credentials_url(self):
        """Create a fresh one-use link (replacing any older one) and return it in full."""
        self.ensure_one()
        token = secrets.token_urlsafe(32)
        self.sudo().write({
            'credentials_token_hash': _hash(token),
            'credentials_token_expires': fields.Datetime.now() + timedelta(days=CREDENTIALS_LINK_DAYS),
        })
        return f'{self.get_base_url()}/my/environment/credentials/{token}'

    def _saas_find_by_credentials_token(self, token, partner):
        """Return the environment of ``partner`` that a still valid ``token`` opens, or an empty recordset."""
        instance = self.sudo().search([('credentials_token_hash', '=', _hash(token or ''))], limit=1)
        owner = instance.partner_id.commercial_partner_id
        if not instance or owner != partner.commercial_partner_id:
            return self.browse()
        if not instance.credentials_token_expires or instance.credentials_token_expires < fields.Datetime.now():
            return self.browse()
        return instance

    def _saas_consume_credentials(self, token, partner):
        """Return the admin password once: the link is burnt as soon as it is used."""
        instance = self._saas_find_by_credentials_token(token, partner)
        if not instance:
            return None
        instance.write({'credentials_token_hash': False, 'credentials_token_expires': False})
        return instance.admin_password or None

    def _saas_demo_password_once(self):
        """Return the password the first time the demo confirmation screen asks, then never again."""
        self.ensure_one()
        if self.demo_password_shown or not self.admin_password:
            return ''
        self.sudo().demo_password_shown = True
        return self.admin_password
