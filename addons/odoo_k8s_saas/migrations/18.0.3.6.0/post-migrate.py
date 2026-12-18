"""post-migrate.py — 18.0.3.6.0

The credentials e-mail printed the admin password in plain text. It now carries a one-use link
(HU-13). The record lives in a noupdate="1" data file, so a normal -u never rewrites it on existing
databases; the stock password row and the stock security paragraph are replaced here.

Only text that still matches the stock wording is replaced, so a template edited by hand is left alone.
"""
import logging
import re

logger = logging.getLogger(__name__)

_PASSWORD_ROW = re.compile(
    r"(<td[^>]*>Contraseña:</td>\s*)<td[^>]*>\s*<code[^>]*>\s*<t t-out=\"object\.admin_password or ''\"\s*/>\s*</code>\s*</td>",
    re.S,
)
_LINK_CELL = (
    '<td style="padding: 8px;"><a t-attf-href="{{ ctx.get(\'credentials_url\') or '
    '(object.get_base_url() + \'/my\') }}" style="color: #6C63FF; font-weight: bold;">'
    'Ver mi contraseña (enlace de un solo uso)</a></td>'
)
_OLD_NOTE = "Cambia esta contraseña en tu primer ingreso"
_NEW_NOTE = (
    "Por tu seguridad la contraseña no viaja por correo: el enlace funciona una sola vez, vence en 7 días "
    "y pide iniciar sesión con tu cuenta. Cámbiala en tu primer ingreso"
)


def migrate(cr, version):
    """Rewrite the stock password row and note in every installed language of the credentials e-mail."""
    from odoo import api, SUPERUSER_ID

    env = api.Environment(cr, SUPERUSER_ID, {})
    record = env.ref("odoo_k8s_saas.email_template_saas_credentials", raise_if_not_found=False)
    if not record:
        return
    langs = ["en_US"] + [code for code, _name in env["res.lang"].get_installed() if code != "en_US"]
    for lang in langs:
        localized = record.with_context(lang=lang)
        old = str(localized.body_html or "")
        new = _PASSWORD_ROW.sub(lambda m: m.group(1) + _LINK_CELL, old).replace(_OLD_NOTE, _NEW_NOTE)
        if new != old:
            localized.write({"body_html": new})
            logger.info("post-migrate 18.0.3.6.0: credentials e-mail (%s) no longer prints the password", lang)
