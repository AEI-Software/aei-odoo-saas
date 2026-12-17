"""post-migrate.py — 18.0.1.14.0

Removes the Odoo and Banco Mercantil wording from the customer-facing records of this module
that live in noupdate="1" data files, so a normal -u never rewrites them on existing databases:

  - the three dunning e-mail templates and the renewal invoice e-mail template,
  - the terms and conditions of the three subscription plan templates.

Only the stock phrases below are replaced, so text edited by hand is left untouched.
"""
import logging

logger = logging.getLogger(__name__)

_RULES = (
    ("Servicio SaaS de Odoo 18 Community gestionado por AEI Software",
     "Servicio SaaS de gestión empresarial gestionado por AEI Software"),
    ("módulos oficiales de Odoo Community disponibles", "módulos oficiales disponibles de la plataforma"),
    ("El servicio se presta sobre Odoo 18 Community.",
     "El servicio se presta sobre la versión vigente de la plataforma AEI Software."),
    ("pagadera por QR (Banco Mercantil)", "pagadera por QR Empresarial (Banco Ganadero)"),
    ("instancia de Odoo", "instancia AEI"),
    ("sistema Odoo", "sistema AEI"),
    ("servicio Odoo SaaS", "servicio AEI Software SaaS"),
)

_MAIL_FIELDS = ("subject", "body_html")
_TARGETS = (
    ("odoo_k8s_saas_subscription.email_template_dunning_level1", _MAIL_FIELDS),
    ("odoo_k8s_saas_subscription.email_template_dunning_level2", _MAIL_FIELDS),
    ("odoo_k8s_saas_subscription.email_template_dunning_level3", _MAIL_FIELDS),
    ("odoo_k8s_saas_subscription.email_template_renewal_invoice", _MAIL_FIELDS),
    ("odoo_k8s_saas_subscription.subscription_template_saas_starter", ("description",)),
    ("odoo_k8s_saas_subscription.subscription_template_saas_pro", ("description",)),
    ("odoo_k8s_saas_subscription.subscription_template_saas_enterprise", ("description",)),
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
                logger.info("post-migrate 18.0.1.14.0: %s (%s) branding updated", xmlid, lang)
