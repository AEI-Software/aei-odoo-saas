"""post-migrate.py — 18.0.3.5.0

The "environment in preparation" e-mail lives in a noupdate="1" data file, so a normal -u never
rewrites it on existing databases. It printed the technical plan key («Enterprise»); it now prints
the plan name the customer knows (``plan_label``, «Advanced»).

Only the stock expression below is replaced, so text edited by hand is left untouched.
"""
import logging

logger = logging.getLogger(__name__)

_RULES = (
    ("(object.plan or 'starter').capitalize()", "(object.plan_label or 'Starter')"),
)
_TARGETS = (
    ("odoo_k8s_saas.mail_template_instance_provisioned", ("body_html",)),
)


def migrate(cr, version):
    """Rewrite the stock expression in every installed language of each target record."""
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
                old = str(localized[field_name] or "")
                new = old
                for before, after in _RULES:
                    new = new.replace(before, after)
                if new != old:
                    vals[field_name] = new
            if vals:
                localized.write(vals)
                logger.info("post-migrate 18.0.3.5.0: %s (%s) plan name updated", xmlid, lang)
