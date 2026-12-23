# -*- coding: utf-8 -*-
"""Idempotent backend white-label setup: system assistant identity and avatar."""

import base64
import logging

from odoo import api, models
from odoo.tools.misc import file_open

_logger = logging.getLogger(__name__)

_DEFAULT_BOT_NAMES = frozenset({'odoobot', 'odoo bot'})
_AEI_ASSISTANT_NAME = 'Asistente AEI'
_AVATAR_RESOURCE = 'aei_backend_theme/static/src/img/aei-assistant-avatar.png'
_FAVICON_URL = '/aei_backend_theme/static/src/img/aei-favicon.png'


class ResCompanyBackendBranding(models.Model):
    """Apply safe, idempotent AEI Software white-label defaults to backend records."""

    _inherit = 'res.company'

    @api.model
    def aei_backend_favicon_url(self):
        """Return the company's uploaded favicon URL or the bundled AEI hexagonal favicon."""
        company = self.env.company.sudo()
        if 'favicon' in company._fields and company.favicon:
            return f'/web/image/res.company/{company.id}/favicon'
        return _FAVICON_URL

    @api.model
    def aei_apply_backend_branding(self):
        """Rename the default system bot to Asistente AEI and assign the AEI avatar."""
        bot_partner = self.env.ref('base.partner_root', raise_if_not_found=False)
        if not bot_partner:
            return False
        current_name = (bot_partner.sudo().name or '').strip().lower()
        if current_name not in _DEFAULT_BOT_NAMES:
            return False
        vals = {'name': _AEI_ASSISTANT_NAME}
        avatar_b64 = self._aei_load_assistant_avatar()
        if avatar_b64:
            vals['image_1920'] = avatar_b64
        bot_partner.sudo().write(vals)
        _logger.info('AEI Backend Theme: system assistant renamed to %s.', _AEI_ASSISTANT_NAME)
        return True

    @staticmethod
    def _aei_load_assistant_avatar():
        """Read the bundled AEI assistant avatar PNG as base64 bytes, or return None if missing."""
        try:
            with file_open(_AVATAR_RESOURCE, 'rb') as handle:
                return base64.b64encode(handle.read())
        except OSError:
            _logger.warning('AEI Backend Theme: assistant avatar asset not found at %s.', _AVATAR_RESOURCE)
            return None
