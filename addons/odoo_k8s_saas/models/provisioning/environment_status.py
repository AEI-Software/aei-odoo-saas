# -*- coding: utf-8 -*-
"""How the Odoo record of an environment follows what the portal reports (HU-12)."""

import logging

from odoo import models

_logger = logging.getLogger(__name__)

# What the portal can report for an environment, and the Odoo state it leads to.
# ``not_ready`` is the old word for "running but not ready", still accepted.
_TRANSITIONS = {
    'ready': {'provisioning': 'ready', 'error': 'ready'},
    'stopped': {'provisioning': 'suspended', 'ready': 'suspended', 'error': 'suspended'},
    'provisioning': {'ready': 'error'},
    'not_ready': {'ready': 'error'},
    'error': {'provisioning': 'error', 'ready': 'error'},
}


def next_state(current, reported):
    """Return the state an environment must move to, or None when it stays as it is.

    ``current`` is the Odoo state and ``reported`` the portal word (``ready``,
    ``provisioning``, ``stopped``, ``error``). States the portal cannot change
    (draft, suspended by hand, pending delete, deleted) are never returned.
    """
    return _TRANSITIONS.get(reported, {}).get(current)


class SaasInstanceStatus(models.Model):
    """Lets the reconciliation cron move an environment to the state the portal reports."""

    _inherit = "saas.instance"

    def _saas_follow_portal(self, reported):
        """Move this environment to the state that matches the portal word reported.

        The credentials e-mail goes out only when the environment first becomes ready.
        """
        self.ensure_one()
        previous = self.state
        new_state = next_state(previous, reported)
        if not new_state:
            return
        message = "The environment is not healthy in K8s - check logs in the portal."
        self.write({"state": new_state, "error_msg": message if new_state == "error" else False})
        if previous == "provisioning" and new_state == "ready":
            self.action_send_credentials_email()
        _logger.info("_cron_reconcile_all: %s %s -> %s", self.tenant_id, previous, new_state)
