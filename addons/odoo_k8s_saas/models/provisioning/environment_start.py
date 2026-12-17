# -*- coding: utf-8 -*-
"""Single entry point that starts an environment and tells the customer about it (HU-12)."""

import logging

from odoo import SUPERUSER_ID, api, fields, models
from odoo.modules import module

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
        """Start each draft or failed environment, after the current transaction commits.

        Every way of buying an environment (paid invoice, free trial) goes through here.
        The portal call and the e-mail wait for the commit, so a rollback of the accounting
        can no longer leave a Kubernetes namespace without its Odoo record, and a slow portal
        no longer holds the invoice transaction open. Tests (and ``saas_defer_start=False``)
        run it at once.
        """
        if not self:
            return
        if self._saas_defer_start():
            self._saas_schedule_after_commit(self.ids)
        else:
            self._saas_start_now()

    def _saas_defer_start(self):
        """Return True when the start must wait for the commit."""
        forced = self.env.context.get('saas_defer_start')
        if forced is not None:
            return bool(forced)
        return not (module.current_test or self.env.registry.in_test_mode())

    def _saas_schedule_after_commit(self, ids):
        """Run ``_saas_start_now`` for ``ids`` in a new transaction once this one commits."""
        self.env.cr.postcommit.add(self._saas_after_commit_callback(ids))

    def _saas_after_commit_callback(self, ids):
        """Return the function that starts ``ids`` with its own cursor, after the commit."""
        registry = self.env.registry

        def start_after_commit():
            """Open a fresh transaction (the original one is closed) and start the environments."""
            with registry.cursor() as cr:
                env = api.Environment(cr, SUPERUSER_ID, {})
                env['saas.instance'].browse(ids).exists()._saas_start_now()

        return start_after_commit

    def _saas_start_now(self):
        """Provision each draft or failed environment and e-mail the customer once.

        A failure is logged and never raised: the caller must not depend on the portal.
        """
        for instance in self:
            if instance.state in ('draft', 'error'):
                try:
                    instance.action_provision()
                except Exception:  # noqa: BLE001 - the portal may be down; it can be retried by hand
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
