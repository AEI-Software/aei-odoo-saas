"""post-migrate.py — 18.0.1.15.0

The customer sees the plan as «Advanced», not as the technical key «enterprise». The records below
live in noupdate="1" data files, so a normal -u never rewrites them on existing databases:

  - the dunning e-mails printed the technical key; they now print ``plan_label``,
  - the contract template of the top plan was called «SaaS Enterprise (Monthly)» and its terms
    said «PLAN ENTERPRISE».

Only the stock text below is replaced, so text edited by hand is left untouched.
"""
import logging

logger = logging.getLogger(__name__)

_MAIL_RULES = (
    ("(object.plan or 'starter').capitalize()", "(object.plan_label or 'Starter')"),
    ("(object.plan or 'SaaS').capitalize()", "(object.plan_label or 'SaaS')"),
)
_CONTRACT_RULES = (
    ("SaaS Enterprise (Monthly)", "SaaS Advanced (Monthly)"),
    ("PLAN ENTERPRISE (AEI Software)", "PLAN ADVANCED (AEI Software)"),
)
_TARGETS = (
    ("odoo_k8s_saas_subscription.email_template_dunning_level1", ("body_html",), _MAIL_RULES),
    ("odoo_k8s_saas_subscription.email_template_dunning_level2", ("body_html",), _MAIL_RULES),
    ("odoo_k8s_saas_subscription.email_template_dunning_level3", ("body_html",), _MAIL_RULES),
    ("odoo_k8s_saas_subscription.subscription_template_saas_enterprise", ("name", "description"), _CONTRACT_RULES),
)


def migrate(cr, version):
    """Rewrite the stock text in every installed language of each target record."""
    from odoo import api, SUPERUSER_ID

    env = api.Environment(cr, SUPERUSER_ID, {})
    langs = ["en_US"] + [code for code, _name in env["res.lang"].get_installed() if code != "en_US"]
    for xmlid, field_names, rules in _TARGETS:
        record = env.ref(xmlid, raise_if_not_found=False)
        if not record:
            continue
        for lang in langs:
            localized = record.with_context(lang=lang)
            vals = {}
            for field_name in field_names:
                old = str(localized[field_name] or "")
                new = old
                for before, after in rules:
                    new = new.replace(before, after)
                if new != old:
                    vals[field_name] = new
            if vals:
                localized.write(vals)
                logger.info("post-migrate 18.0.1.15.0: %s (%s) plan name updated", xmlid, lang)
