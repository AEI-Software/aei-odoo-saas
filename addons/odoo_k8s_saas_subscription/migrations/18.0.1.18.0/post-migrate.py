"""18.0.1.18.0 — the e-mails tell the same deadlines the system applies (HU-15).

The reminders go out on day +1, +3 and the suspension on day +5, counted in calendar days from the
due date of the unpaid renewal invoice. The templates live in noupdate data, so a normal update
never rewrites them on an existing database. Only the stock phrases are replaced, so a text edited
by hand is left alone.
"""
import logging
import re

logger = logging.getLogger(__name__)

# (template xml id, field, regular expression of the old phrase, new phrase)
_RULES = (
    ("odoo_k8s_saas_subscription.email_template_dunning_level1", "body_html",
     r"próximos 3 días", "próximos 4 días"),
    ("odoo_k8s_saas_subscription.email_template_dunning_level2", "subject",
     r"suspendida mañana", "suspendida en 2 días"),
    ("odoo_k8s_saas_subscription.email_template_dunning_level2", "body_html",
     r"más de 3 días con pago pendiente", "más de 3 días con pago vencido"),
    ("odoo_k8s_saas_subscription.email_template_dunning_level2", "body_html",
     r"Si no regularizas el pago hoy,", "Si no regularizas el pago,"),
    ("odoo_k8s_saas_subscription.email_template_dunning_level2", "body_html",
     r"suspendida mañana", "suspendida en 2 días"),
    ("odoo_k8s_saas_subscription.email_template_dunning_level2", "body_html",
     r"será bloqueado en menos de 24 horas\.", "será bloqueado dentro de 2 días si no se regulariza el pago."),
    ("odoo_k8s_saas_subscription.email_template_renewal_invoice", "body_html",
     r"dentro de 5 días hábiles, el servicio podría ser\s+suspendido temporalmente hasta regularizar el pago\.",
     "dentro de 5 días calendario después de la fecha límite, el servicio se suspende hasta regularizar el pago."),
)


def migrate(cr, version):
    """Rewrite the stock phrases in every installed language of each template."""
    from odoo import SUPERUSER_ID, api

    env = api.Environment(cr, SUPERUSER_ID, {})
    langs = ["en_US"] + [code for code, _name in env["res.lang"].get_installed() if code != "en_US"]
    for xmlid, field_name, old, new in _RULES:
        template = env.ref(xmlid, raise_if_not_found=False)
        for lang in langs if template else ():
            localized = template.with_context(lang=lang)
            current = str(localized[field_name] or "")
            # A lambda keeps backslashes in the new text from being read as group references.
            updated = re.sub(old, lambda _match, text=new: text, current)
            if updated != current:
                localized.write({field_name: updated})
                logger.info("post-migrate 18.0.1.18.0: %s.%s (%s) updated", xmlid, field_name, lang)
