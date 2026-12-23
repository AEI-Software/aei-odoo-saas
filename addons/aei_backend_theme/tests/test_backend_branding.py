# -*- coding: utf-8 -*-
"""Tests for aei_backend_theme: white-label identity, white sidebar, and SCSS compilation."""

from pathlib import Path
from lxml import html

from odoo.tests import HttpCase, TransactionCase, tagged

_MODULE_ROOT = Path(__file__).resolve().parents[1]


@tagged('post_install', '-at_install')
class TestBackendBranding(TransactionCase):
    """Verify idempotent backend white-label defaults on database records."""

    def test_apply_backend_branding_renames_default_bot_and_preserves_custom_name(self):
        """Default system bot is renamed to Asistente AEI with avatar; custom names are preserved."""
        bot = self.env.ref('base.partner_root').sudo()
        bot.write({'name': 'OdooBot', 'image_1920': False})

        changed = self.env['res.company'].aei_apply_backend_branding()
        self.assertTrue(changed)
        self.assertEqual(bot.name, 'Asistente AEI')
        self.assertTrue(bot.image_1920)

        # Running again is idempotent and preserves any custom rename.
        bot.write({'name': 'Soporte Interno'})
        self.assertFalse(self.env['res.company'].aei_apply_backend_branding())
        self.assertEqual(bot.name, 'Soporte Interno')


@tagged('post_install', '-at_install')
class TestBackendThemeHttp(HttpCase):
    """Verify compiled backend CSS/JS bundles, favicon, title, and sidebar template."""

    def test_web_layout_renders_aei_favicon_and_title_without_odoo(self):
        """Authenticated backend HTML serves AEI favicon and never defaults title to Odoo."""
        company = self.env.company.sudo()
        if 'favicon' in company._fields:
            company.favicon = False
        self.authenticate('admin', 'admin')
        resp = self.url_open('/odoo')
        self.assertEqual(resp.status_code, 200)
        tree = html.fromstring(resp.content)
        title = (tree.xpath('string(//head/title)') or '').strip()
        self.assertEqual(title, 'AEI Software')
        icons = tree.xpath('//head/link[@rel="shortcut icon"]/@href')
        self.assertEqual(icons, ['/aei_backend_theme/static/src/img/aei-favicon.png'])

        icon_resp = self.url_open('/aei_backend_theme/static/src/img/aei-favicon.png')
        self.assertEqual(icon_resp.status_code, 200)
        self.assertTrue(icon_resp.content.startswith(b'\x89PNG'))

    def test_backend_assets_bundle_compiles_with_white_sidebar_and_local_fonts(self):
        """web.assets_backend compiles cleanly with AEI Light tokens and zero external font CDNs."""
        self.authenticate('admin', 'admin')
        resp = self.url_open('/odoo')
        self.assertEqual(resp.status_code, 200)
        tree = html.fromstring(resp.content)
        css_links = tree.xpath('//head/link[@rel="stylesheet"]/@href')
        backend_css = [
            href for href in css_links
            if 'web.assets_web' in href or 'web.assets_backend' in href
        ]
        self.assertTrue(backend_css, f'backend stylesheet link missing in {css_links}')

        css_resp = self.url_open(backend_css[0])
        self.assertEqual(css_resp.status_code, 200)
        css_text = css_resp.text
        self.assertNotIn('SassError', css_text)
        self.assertNotIn('fonts.googleapis.com', css_text)
        self.assertIn('--aei-bt-canvas', css_text)
        self.assertIn('.aei_sidebar_brand', css_text)
        self.assertIn('/aei_backend_theme/static/src/fonts/plus-jakarta-sans-600.ttf', css_text)

    def test_appsbar_template_and_branding_script_keep_icons_and_strip_odoo_links(self):
        """Sidebar moves brand to top without touching module icons; JS strips external Odoo items."""
        appsbar_xml = (_MODULE_ROOT / 'static/src/webclient/sidebar/aei_appsbar.xml').read_text(encoding='utf-8')
        self.assertIn('t-inherit="muk_web_appsbar.AppsBar"', appsbar_xml)
        self.assertIn('aei_sidebar_brand', appsbar_xml)
        self.assertIn('mk_apps_sidebar_logo', appsbar_xml)
        self.assertNotIn('Your logo', appsbar_xml)

        branding_js = (_MODULE_ROOT / 'static/src/webclient/branding/aei_webclient_branding.js').read_text(
            encoding='utf-8'
        )
        self.assertIn('"AEI Software"', branding_js)
        for key in ('"documentation"', '"support"', '"odoo_account"'):
            self.assertIn(key, branding_js)
        self.assertNotIn('innerHTML', branding_js)
