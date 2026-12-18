"""Public contact form validation, header sanitization, and honest mail delivery for /contactus."""
import logging
import re

from markupsafe import Markup, escape

from odoo import api, models

_logger = logging.getLogger(__name__)

EMAIL_PATTERN = re.compile(r"^[^@\s\"'<>?&]+@[^@\s\"'<>?&]+\.[^@\s\"'<>?&]{2,}$")
FIELD_MAX_LENGTHS = {
    "name": 120,
    "phone": 40,
    "email_from": 150,
    "company": 120,
    "rubro": 60,
    "rubro_other": 80,
    "subject": 180,
    "description": 4000,
}
SINGLE_LINE_FIELDS = ("name", "phone", "email_from", "company", "rubro", "rubro_other", "subject")
RUBRO_OPTIONS = (
    ("commerce", "Comercial"),
    ("import", "Importadora / Distribuidora"),
    ("services", "Servicios"),
    ("industry", "Industrial / Manufactura"),
    ("construction", "Construcción"),
    ("other", "Otro"),
)
RUBRO_LABELS = dict(RUBRO_OPTIONS)
RUBRO_BY_LABEL = {label.lower(): key for key, label in RUBRO_OPTIONS}

DEFAULT_CONTACT_RECIPIENT = "ebendek@ribentek.com"
DEFAULT_CONTACT_SENDER = "AEI Software <info@aeisoftware.com>"
CONTACT_RECIPIENT_PARAM = "aei_website.contact_recipient"


class WebsiteContact(models.Model):
    """Validates untrusted /contactus submissions and delivers a sanitized mail.mail record."""

    _inherit = "website"

    def submit_aei_contact_form(self, payload):
        """Validate submitted contact fields, queue mail.mail, and attempt immediate SMTP delivery.

        Returns ``(ok, cleaned_values)``. When an active outgoing mail server fails to
        deliver, keeps the failed ``mail.mail`` visible in the queue (``auto_delete=False``),
        marks ``cleaned["_error"] = "delivery"`` and returns ``(False, cleaned)``.
        """
        self.ensure_one()
        raw_payload = payload or {}
        cleaned = self._clean_contact_payload(raw_payload)
        if raw_payload.get("website_url"):
            # Honeypot triggered by automated bots: silently succeed without queuing mail.
            return True, cleaned
        if not self._is_valid_contact_payload(cleaned, raw_payload):
            return False, cleaned

        rubro_label = RUBRO_LABELS.get(cleaned["rubro"], "")
        if cleaned["rubro"] == "other" and cleaned.get("rubro_other"):
            rubro_label = f"{rubro_label} ({cleaned['rubro_other']})"
        subject = cleaned["subject"] or (
            f"Consulta comercial — {rubro_label}" if rubro_label else "Consulta comercial"
        )
        recipient = self._aei_contact_recipient()
        sender = self._aei_contact_sender()
        body_html = self._build_contact_mail_body(cleaned, subject, rubro_label)
        mail = self.env["mail.mail"].sudo().create(
            {
                "subject": f"[Contacto AEI] {subject}",
                "email_from": sender,
                "reply_to": cleaned["email_from"],
                "email_to": recipient,
                "body_html": body_html,
                "auto_delete": False,
            }
        )
        if not self._deliver_contact_mail(mail):
            cleaned["_error"] = "delivery"
            return False, cleaned
        return True, cleaned

    @api.model
    def aei_contact_rubro_options(self):
        """Return the allow-listed (value, Spanish label) tuples for the /contactus rubro select."""
        return RUBRO_OPTIONS

    @api.model
    def aei_public_contact_email(self):
        """Return the primary validated contact email for public mailto links."""
        primary = self._aei_contact_recipient().split(",")[0].strip()
        return primary or DEFAULT_CONTACT_RECIPIENT

    def _aei_contact_recipient(self):
        """Return the validated commercial recipient address(es) from ir.config_parameter."""
        raw = self.env["ir.config_parameter"].sudo().get_param(CONTACT_RECIPIENT_PARAM) or ""
        addresses = [item.strip() for item in raw.split(",") if item.strip()]
        if addresses and all(EMAIL_PATTERN.fullmatch(item) for item in addresses):
            return ", ".join(addresses)
        return DEFAULT_CONTACT_RECIPIENT

    def _aei_contact_sender(self):
        """Return a corporate email_from sender (never the visitor's own address)."""
        if self.company_id.email:
            return self.company_id.email_formatted
        params = self.env["ir.config_parameter"].sudo()
        default_from = (params.get_param("mail.default.from") or "").strip()
        catchall_domain = (params.get_param("mail.catchall.domain") or "").strip()
        if default_from and EMAIL_PATTERN.fullmatch(default_from):
            return default_from
        if default_from and catchall_domain and "@" not in default_from:
            candidate = f"{default_from}@{catchall_domain}"
            if EMAIL_PATTERN.fullmatch(candidate):
                return candidate
        return DEFAULT_CONTACT_SENDER

    def _deliver_contact_mail(self, mail):
        """Send immediately when an active outgoing mail server exists; flag delivery failures."""
        has_smtp = bool(self.env["ir.mail_server"].sudo().search_count([("active", "=", True)]))
        if not has_smtp:
            _logger.warning(
                "AEI contact: mail #%s queued without an active outgoing ir.mail_server", mail.id
            )
            return True
        mail.send(raise_exception=False)
        mail.invalidate_recordset(["state", "failure_type"])
        if mail.state == "exception":
            _logger.error(
                "AEI contact: delivery failed for mail #%s (%s); kept in queue for review",
                mail.id,
                mail.failure_type or "smtp_error",
            )
            return False
        return True

    def _clean_contact_payload(self, payload):
        """Normalize candidate string inputs and resolve Spanish rubro labels to canonical keys."""
        cleaned = {}
        for key in FIELD_MAX_LENGTHS:
            raw = payload.get(key, "")
            cleaned[key] = raw.strip() if isinstance(raw, str) else ""
        rubro_raw = cleaned["rubro"]
        if rubro_raw:
            lower = rubro_raw.lower()
            if lower in RUBRO_LABELS:
                cleaned["rubro"] = lower
            elif lower in RUBRO_BY_LABEL:
                cleaned["rubro"] = RUBRO_BY_LABEL[lower]
        return cleaned

    def _is_valid_contact_payload(self, cleaned, raw_payload):
        """Enforce required fields, allow-listed lengths, rubro allowlist, and anti-CRLF checks."""
        for required_key in ("name", "email_from", "rubro", "description"):
            if not cleaned.get(required_key):
                return False
        for key in SINGLE_LINE_FIELDS:
            raw_val = raw_payload.get(key, "")
            if isinstance(raw_val, str) and ("\r" in raw_val or "\n" in raw_val):
                return False
        for key, max_len in FIELD_MAX_LENGTHS.items():
            if len(cleaned.get(key, "")) > max_len:
                return False
        if cleaned["rubro"] not in RUBRO_LABELS:
            return False
        if cleaned["rubro"] == "other" and not cleaned.get("rubro_other"):
            return False
        if not EMAIL_PATTERN.fullmatch(cleaned["email_from"]):
            return False
        return True

    def _build_contact_mail_body(self, cleaned, subject, rubro_label):
        """Build an HTML-escaped mail body from validated visitor inputs."""
        return Markup(
            "<div>"
            "<p><strong>Nueva consulta desde el sitio web de AEI Software</strong></p>"
            "<ul>"
            "<li><strong>Nombre:</strong> {name}</li>"
            "<li><strong>Correo:</strong> {email}</li>"
            "<li><strong>Teléfono:</strong> {phone}</li>"
            "<li><strong>Empresa:</strong> {company}</li>"
            "<li><strong>Rubro:</strong> {rubro}</li>"
            "<li><strong>Asunto:</strong> {subject}</li>"
            "</ul>"
            "<p><strong>Mensaje:</strong></p>"
            "<p>{description}</p>"
            "</div>"
        ).format(
            name=escape(cleaned["name"]),
            email=escape(cleaned["email_from"]),
            phone=escape(cleaned["phone"] or "—"),
            company=escape(cleaned["company"] or "—"),
            rubro=escape(rubro_label or "—"),
            subject=escape(subject),
            description=escape(cleaned["description"]).replace("\n", Markup("<br/>")),
        )
