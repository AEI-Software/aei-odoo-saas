"""post-migrate.py — 18.0.3.4.0

Removes the Odoo brand name from the customer-facing records of this module that live in
noupdate="1" data files, so a normal -u never rewrites them on existing databases:

  - the credentials e-mail template,
  - the "Instancia en Preparación" e-mail template (loaded for the first time in this version),
  - the SaaS product category name.

Only the stock phrases below are replaced, so text edited by hand is left untouched.
"""
import logging

logger = logging.getLogger(__name__)

_RULES = (
    ("instancia de Odoo", "instancia AEI"),
    ("sistema Odoo", "sistema AEI"),
    ("Sistema Odoo", "Sistema AEI"),
    ("servicio Odoo SaaS", "servicio AEI Software SaaS"),
    ("Odoo-SaaS", "AEI Software SaaS"),
)

_TARGETS = (
    ("odoo_k8s_saas.email_template_saas_credentials", ("subject", "body_html")),
    ("odoo_k8s_saas.mail_template_instance_provisioned", ("subject", "body_html")),
    ("odoo_k8s_saas.product_category_odoo_saas", ("name",)),
)


def _rewrite(text):
    """Apply the branding rules to a text value, returning it unchanged when it is empty."""
    if not text:
        return text
    for old, new in _RULES:
        text = text.replace(old, new)
    return text


def migrate(cr, version):
    """Rewrite stock phrases in every installed language of each target record."""
    from odoo import api, SUPERUSER_ID

    env = api.Environment(cr, SUPERUSER_ID, {})
    langs = ["en_US"] + [code for code, _name in env["res.lang"].get_installed() if code != "en_US"]
    for xmlid, field_names in _TARGETS:
        record = env.ref(xmlid, raise_if_not_found=False)
        if not record:
            continue
        for lang in langs:
            localized = record.with_context(lang=lang)
            vals = {}
            for field_name in field_names:
                old = localized[field_name]
                new = _rewrite(old)
                if new != old:
                    vals[field_name] = new
            if vals:
                localized.write(vals)
                logger.info("post-migrate 18.0.3.4.0: %s (%s) branding updated", xmlid, lang)
