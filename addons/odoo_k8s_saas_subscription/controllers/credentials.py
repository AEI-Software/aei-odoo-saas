# -*- coding: utf-8 -*-
"""Page that shows the admin password once, to the customer who owns the environment (HU-13)."""

from odoo import http
from odoo.http import request

PAGE_CONFIRM = 'odoo_k8s_saas_subscription.credentials_confirm'
PAGE_REVEAL = 'odoo_k8s_saas_subscription.credentials_reveal'
ROUTE = '/my/environment/credentials/<string:token>'


class SaasCredentialsController(http.Controller):
    """Two steps on purpose: opening the link only asks, so a mail scanner cannot burn it."""

    @http.route(ROUTE, type='http', auth='user', website=True, methods=['GET'], sitemap=False)
    def credentials_confirm(self, token, **_kw):
        """Ask the logged-in owner to confirm; the link is not consumed by a plain visit."""
        instance = request.env['saas.instance']._saas_find_by_credentials_token(token, request.env.user.partner_id)
        return request.render(PAGE_CONFIRM, {'valid': bool(instance), 'url': instance.url if instance else ''})

    @http.route(ROUTE, type='http', auth='user', website=True, methods=['POST'], sitemap=False)
    def credentials_reveal(self, token, **_kw):
        """Show the password and burn the link (CSRF protected). Every refusal looks the same."""
        password = request.env['saas.instance']._saas_consume_credentials(token, request.env.user.partner_id)
        response = request.render(PAGE_REVEAL, {'valid': bool(password), 'password': password or ''})
        response.headers['Cache-Control'] = 'no-store'
        return response
