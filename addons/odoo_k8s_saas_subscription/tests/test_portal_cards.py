# -*- coding: utf-8 -*-
"""HU-14: the customer portal home (/my) has AEI hero, icons, grid and profile card, not stock Odoo."""

import secrets

from lxml import html

from odoo.modules.module import get_manifest
from odoo.tests import HttpCase, new_test_user, tagged
from odoo.tools import file_open

CARD_CSS = 'odoo_k8s_saas_subscription/static/src/css/portal_cards.css'
SUB_ICON = 'odoo_k8s_saas_subscription/static/src/img/subscription_icon.svg'
CARD_XPATH = '//div[contains(@class, "o_portal_index_card")]/a'


@tagged('post_install', '-at_install')
class TestPortalHomeCards(HttpCase):
    """Every card on /my uses AEI classes and icon capsules, with AEI hero and profile card."""

    def setUp(self):
        """Log in as a portal customer."""
        super().setUp()
        secret = secrets.token_urlsafe(12)
        new_test_user(
            self.env, login='card_owner', password=secret,
            name='Ana Comercial', groups='base.group_portal',
        )
        self.authenticate('card_owner', secret)

    def _home_tree(self):
        """Return the parsed HTML tree of /my."""
        for cookie in self.opener.cookies:
            cookie.secure = False
        response = self.url_open('/my')
        self.assertEqual(response.status_code, 200)
        return html.fromstring(response.content)

    def test_every_card_uses_aei_class_and_icon_capsule_without_stock_drawings(self):
        """Cards use aei-portal-card and AEI icon capsules instead of Odoo linear SVG drawings."""
        tree = self._home_tree()
        cards = tree.xpath(CARD_XPATH)
        self.assertTrue(cards, 'the portal home shows no cards')
        for card in cards:
            classes = card.get('class', '').split()
            self.assertIn('aei-portal-card', classes, card.get('title'))
            self.assertNotIn('bg-100', classes, card.get('title'))
            self.assertNotIn('rounded', classes, card.get('title'))
            self.assertFalse(
                card.xpath('.//div[contains(@class, "o_portal_icon")]//img'),
                'stock Odoo SVG drawing still rendered on card %s' % card.get('title'),
            )
            self.assertTrue(
                card.xpath('.//span[contains(@class, "aei-portal-icon-box")]/i'),
                'AEI icon capsule missing on card %s' % card.get('title'),
            )

    def test_subscriptions_card_is_branded_and_featured(self):
        """The Subscriptions card is marked as featured so it leads the portal grid."""
        cards = self._home_tree().xpath(CARD_XPATH)
        by_title = {card.get('title'): card.get('class', '').split() for card in cards}
        self.assertIn('aei-portal-card', by_title.get('Suscripciones', []))
        self.assertIn('aei-portal-card--featured', by_title.get('Suscripciones', []))

    def test_portal_home_renders_aei_hero_and_profile_card(self):
        """The home page displays the AEI greeting hero and wraps user details in an AEI profile card."""
        tree = self._home_tree()
        hero = tree.xpath('//div[contains(@class, "aei-portal-hero")]')
        self.assertTrue(hero, 'AEI portal hero missing on /my')
        hero_text = ' '.join(hero[0].text_content().split())
        self.assertIn('Portal de clientes', hero_text)
        self.assertIn('Ana', hero_text)
        profile = tree.xpath('//div[contains(@class, "aei-portal-profile-card")]')
        self.assertTrue(profile, 'AEI profile card missing on /my sidebar')
        self.assertIn('Editar información', ' '.join(profile[0].text_content().split()))


@tagged('post_install', '-at_install')
class TestPortalCardStyles(HttpCase):
    """The card stylesheet uses AEI tokens, unified grid and overrides Bootstrap utilities."""

    def _css(self):
        """Return the contents of portal_cards.css."""
        with file_open(CARD_CSS) as handle:
            return handle.read()

    def test_the_card_stylesheet_uses_aei_colors_fonts_and_unified_grid(self):
        """Stylesheet sets AEI colors, fonts and display:contents so categories share one balanced grid."""
        css = self._css()
        for token in ('.aei-portal-card', 'var(--aei-midnight)', 'Plus Jakarta Sans', 'Inter', 'display: contents'):
            self.assertIn(token, css)

    def test_the_card_stylesheet_beats_the_bootstrap_utilities(self):
        """Title weight and description opacity override Bootstrap !important utilities."""
        css = self._css()
        self.assertIn('font-weight: 600 !important', css)
        self.assertIn('opacity: 1 !important', css)

    def test_the_card_stylesheet_is_loaded_with_the_portal(self):
        """portal_cards.css is registered in web.assets_frontend."""
        manifest = get_manifest('odoo_k8s_saas_subscription')
        self.assertIn(CARD_CSS, manifest['assets']['web.assets_frontend'])

    def test_subscription_icon_svg_has_no_legacy_odoo_purple(self):
        """The fallback SVG icon uses AEI colors and explicit dimensions, never #875A7B."""
        with file_open(SUB_ICON) as handle:
            svg = handle.read()
        self.assertNotIn('#875A7B', svg.upper())
        self.assertIn('width=', svg)
