# -*- coding: utf-8 -*-
"""Single entry point that starts an environment and tells the customer about it (HU-12)."""

import logging

from odoo import fields, models

_logger = logging.getLogger(__name__)

PREPARING_TEMPLATE = 'odoo_k8s_saas.mail_template_instance_provisioned'


class SaasInstanceStart(models.Model):
    """Provision once and send the "environment in preparation" e-mail once."""

    _inherit = 'saas.instance'

    preparing_mail_sent = fields.Boolean(
        string='Preparation e-mail sent', copy=False, readonly=True,
        help='The customer already received the "your environment is being prepared" e-mail.',
    )

    def _saas_start_environment(self):
        """Provision each draft or failed environment and e-mail the customer once.

        Every way of buying an environment (paid invoice, free trial) goes through
        here, so none of them forgets the e-mail or provisions twice. A failure is
        logged and never raised: the caller's accounting must not depend on the portal.
        """
        for instance in self:
            if instance.state in ('draft', 'error'):
                try:
                    instance.action_provision()
                except Exception:  # noqa: BLE001 - the portal may be down; the cron retries
                    _logger.exception('SaaS: no se pudo iniciar el ambiente %s', instance.tenant_id)
                    continue
            if instance.state in ('provisioning', 'ready') and not instance.preparing_mail_sent:
                instance._saas_send_preparing_email()

    def _saas_send_preparing_email(self):
        """Send the preparation e-mail; mark it sent only when it really went out."""
        self.ensure_one()
        template = self.env.ref(PREPARING_TEMPLATE, raise_if_not_found=False)
        if not template:
            return
        try:
            template.send_mail(self.id, force_send=True)
        except Exception:  # noqa: BLE001 - a mail failure must not undo the environment
            _logger.exception('SaaS: no se pudo enviar el correo de preparación de %s', self.tenant_id)
            return
        self.sudo().preparing_mail_sent = True
