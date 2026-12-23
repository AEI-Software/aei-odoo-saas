"""White label of the stock system e-mails: no Odoo name, no odoo.com link (HU-19).

The templates live in noupdate data of other modules, so an upgrade never rewrites them. They are
changed here, once, for every installed language: on a fresh install (post_init_hook) and on an
existing database (migration). Running it twice changes nothing.
"""
import logging
import re

from .system_mail_bodies import INVITE_BODY, INVITE_SUBJECT

logger = logging.getLogger(__name__)

BRAND = "AEI Software"
BRAND_URL = "https://www.aeisoftware.com"
BRAND_BLUE = "#3978f3"

# The stock invitation is mostly marketing copy about Odoo, so it is replaced by an AEI text.
REPLACED_TEMPLATES = {
    "auth_signup.set_password_email": {"subject": INVITE_SUBJECT, "body_html": INVITE_BODY},
}

# These only need the brand marks changed; the rest of their text stays as it is.
SCRUBBED_TEMPLATES = (
    "auth_signup.mail_template_user_signup_account_created",
    "auth_signup.mail_template_data_unregistered_users",
    "portal.mail_template_data_portal_welcome",
    "auth_totp_mail.mail_template_totp_invite",
    "website_profile.validation_email",
    "gamification.email_template_badge_received",
)

_ODOO_LINK = re.compile(r"<a\b[^>]*href=\"[^\"]*odoo\.com[^\"]*\"[^>]*>.*?</a>", re.S | re.I)
_ODOO_WORD = re.compile(r"\bOdoo\b")
_STOCK_PURPLE = re.compile(r"#875a7b", re.I)
_BRAND_LINK = f'<a target="_blank" href="{BRAND_URL}" style="color: {BRAND_BLUE};">{BRAND}</a>'


def scrub(text):
    """Return the text with Odoo links, the Odoo name and the stock purple replaced by AEI's."""
    if not text:
        return text
    # str() first: Markup.replace() would HTML-escape the arguments.
    text = _ODOO_LINK.sub(lambda _match: _BRAND_LINK, str(text))
    text = text.replace("OdooBot", f"Equipo {BRAND}")
    text = _ODOO_WORD.sub(BRAND, text)
    return _STOCK_PURPLE.sub(BRAND_BLUE, text)


def _installed_languages(env):
    """Return the codes of every installed language, the source one first."""
    codes = [code for code, _name in env["res.lang"].get_installed()]
    return ["en_US"] + [code for code in codes if code != "en_US"]


def apply_system_mail_branding(env):
    """Rewrite the stock system templates for every installed language."""
    langs = _installed_languages(env)
    for xmlid, values in REPLACED_TEMPLATES.items():
        template = env.ref(xmlid, raise_if_not_found=False)
        for lang in langs if template else ():
            template.with_context(lang=lang).write(values)
        if template:
            logger.info("system mail branding: %s replaced by the AEI text", xmlid)
    for xmlid in SCRUBBED_TEMPLATES:
        template = env.ref(xmlid, raise_if_not_found=False)
        for lang in langs if template else ():
            localized = template.with_context(lang=lang)
            values = {}
            for field_name in ("subject", "body_html"):
                old = localized[field_name]
                new = scrub(old)
                if new != str(old or ""):
                    values[field_name] = new
            if values:
                localized.write(values)
                logger.info("system mail branding: %s (%s) scrubbed", xmlid, lang)
