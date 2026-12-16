# -*- coding: utf-8 -*-
"""Source of the tenant name, collision handling and reserved names for saas.instance."""

from odoo import _, api, models
from odoo.exceptions import ValidationError

from ...tools import tenant_names


class SaasInstanceNaming(models.Model):
    """Build tenant ids from the company name and refuse platform-reserved names."""

    _inherit = 'saas.instance'

    @api.model
    def _saas_company_name(self, partner, order_line=None):
        """Return the name an environment is named after.

        Order of preference: the name typed at checkout, the partner's company name,
        its commercial (company) partner, then the contact's own name.
        """
        typed = (order_line.saas_instance_name if order_line else '') or ''
        candidates = (
            typed,
            partner.company_name,
            partner.commercial_partner_id.name if partner.commercial_partner_id != partner else '',
            partner.name,
        )
        return next((name.strip() for name in candidates if name and name.strip()), '')

    @api.model
    def _saas_build_tenant_id(self, company_name, suffix_hint=''):
        """Return a free, valid, non-reserved tenant id for ``company_name``.

        Deleted instances count as taken: ``tenant_id`` is unique across all of them.
        """
        def is_taken(candidate):
            """Tell whether any instance, even a deleted one, already uses ``candidate``."""
            return bool(self.sudo().with_context(active_test=False).search_count(
                [('tenant_id', '=', candidate)],
            ))
        return tenant_names.build_tenant_id(company_name, is_taken, suffix_hint)

    @api.constrains('tenant_id')
    def _check_tenant_id_not_reserved(self):
        """Refuse names such as ``admin`` or ``stg`` that map to platform namespaces."""
        for record in self:
            if tenant_names.is_reserved(record.tenant_id):
                raise ValidationError(
                    _("The name '%s' is reserved by the platform. Choose a different one.") % record.tenant_id,
                )
