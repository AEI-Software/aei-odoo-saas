"""post-migrate.py — 18.0.1.16.0

The dunning and renewal e-mails used #875A7B, the purple of the platform vendor, instead of the
accent of AEI Software (#6C63FF, the one every other customer e-mail uses). The records live in
noupdate="1" data files, so a normal -u never rewrites them on existing databases.
"""
import logging

logger = logging.getLogger(__name__)

_TARGETS = (
    "odoo_k8s_saas_subscription.email_template_dunning_level1",
    "odoo_k8s_saas_subscription.email_template_dunning_level2",
    "odoo_k8s_saas_subscription.email_template_dunning_level3",
    "odoo_k8s_saas_subscription.email_template_renewal_invoice",
)
_OLD, _NEW = "#875A7B", "#6C63FF"


def migrate(cr, version):
    """Swap the colour in every installed language of each target e-mail."""
    from odoo import api, SUPERUSER_ID

    env = api.Environment(cr, SUPERUSER_ID, {})
    langs = ["en_US"] + [code for code, _name in env["res.lang"].get_installed() if code != "en_US"]
    for xmlid in _TARGETS:
        record = env.ref(xmlid, raise_if_not_found=False)
        if not record:
            continue
        for lang in langs:
            localized = record.with_context(lang=lang)
            old = str(localized.body_html or "")
            new = old.replace(_OLD, _NEW)
            if new != old:
                localized.write({"body_html": new})
                logger.info("post-migrate 18.0.1.16.0: %s (%s) uses the AEI accent", xmlid, lang)
