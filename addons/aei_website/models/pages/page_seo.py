"""Brand-neutral SEO metadata for the public pages (no Odoo wording in link previews).

The title, description and keywords of a page decide what Google and chat apps such as
WhatsApp show when the link is shared. Odoo keeps them in the database, so a value typed once
in staging would never reach production. This module versions the defaults instead.
"""
from odoo import api, models

# url -> SEO values. Spanish, because the audience is the Bolivian market.
SEO_COPY = {
    "/": {
        "website_meta_title": "AEI Software — ERP en la nube para empresas bolivianas",
        "website_meta_description": (
            "Tu sistema ERP funcionando hoy: facturación electrónica SIAT incluida, "
            "pagos con QR y soporte local en Bolivia. Planes todo incluido."
        ),
        "website_meta_keywords": (
            "erp bolivia, facturación siat, erp en la nube, "
            "sistema de gestión empresarial, erp pymes bolivia"
        ),
    },
    "/pricing": {
        "website_meta_title": "Planes y precios — AEI Software",
        "website_meta_description": (
            "Compara los planes todo incluido de AEI Software: facturación electrónica SIAT, "
            "pagos con QR y soporte local en Bolivia."
        ),
        "website_meta_keywords": "planes erp bolivia, precios erp, facturación siat, erp en la nube",
    },
    "/contactus": {
        "website_meta_title": "Contáctanos — AEI Software",
        "website_meta_description": (
            "Escríbenos por el formulario o WhatsApp. "
            "Atención 100% en línea, respuesta rápida en horario boliviano."
        ),
        "website_meta_keywords": "contacto aei software, erp bolivia contacto, whatsapp aei",
    },
}
# /pricing is a controller route, not a website.page: its SEO lives on this template.
PRICING_VIEW_KEY = "aei_website.pricing_page"
BRAND_WORD = "odoo"
SOURCE_LANG = "en_US"


class WebsitePageSeo(models.Model):
    """Applies the brand-neutral SEO defaults without overwriting a marketing edit."""

    _inherit = "website.page"

    @api.model
    def aei_apply_seo_defaults(self):
        """Fill empty SEO fields and replace the ones that name Odoo, in every language.

        Text written by marketing that does not mention Odoo is left untouched, so this can
        run on every module upgrade.
        """
        for url, copy in SEO_COPY.items():
            for view in self._aei_seo_views(url):
                for field_name, default in copy.items():
                    self._aei_fill_seo_field(view, field_name, default)

    @api.model
    def _aei_seo_views(self, url):
        """Return every view (generic and per-website copy) that carries the SEO of a URL."""
        if url == "/pricing":
            views = self.env["ir.ui.view"].with_context(active_test=False)
            return views.search([("key", "=", PRICING_VIEW_KEY)])
        pages = self.with_context(active_test=False).search([("url", "=", url)])
        return pages.view_id

    @api.model
    def _aei_installed_languages(self):
        """Language codes to check, the source language first so translations fall back to it."""
        codes = [code for code, _name in self.env["res.lang"].get_installed()]
        return [SOURCE_LANG] + [code for code in codes if code != SOURCE_LANG]

    @api.model
    def _aei_fill_seo_field(self, view, field_name, default):
        """Write the default in each language where the field is empty or names Odoo."""
        for lang in self._aei_installed_languages():
            scoped = view.with_context(lang=lang)
            current = (scoped[field_name] or "").strip()
            if not current or BRAND_WORD in current.lower():
                scoped.write({field_name: default})
