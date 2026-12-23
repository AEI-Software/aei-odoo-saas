# -*- coding: utf-8 -*-
"""HU-14: the Helpdesk Tickets card on /my uses Spanish AEI labels instead of hardcoded English."""

import secrets

from lxml import html

from odoo.tests import HttpCase, new_test_user, tagged


@tagged('post_install', '-at_install')
class TestPortalTicketsCard(HttpCase):
    """The Tickets entry injected by helpdesk_mgmt renders in Spanish on /my."""

    def setUp(self):
        """Log in as a portal customer."""
        super().setUp()
        secret = secrets.token_urlsafe(12)
        new_test_user(
            self.env, login='ticket_card_owner', password=secret,
            name='Carlos Soporte', groups='base.group_portal',
        )
        self.authenticate('ticket_card_owner', secret)

    def test_tickets_card_and_new_button_are_in_spanish(self):
        """The Tickets card shows Spanish copy and button label instead of hardcoded English."""
        for cookie in self.opener.cookies:
            cookie.secure = False
        response = self.url_open('/my')
        self.assertEqual(response.status_code, 200)
        tree = html.fromstring(response.content)
        cards = tree.xpath('//div[contains(@class, "o_portal_index_card")]/a[@href="/my/tickets"]')
        self.assertTrue(cards, 'Tickets card not found on /my')
        text = ' '.join(cards[0].text_content().split())
        self.assertNotIn('Follow and comment your helpdesk tickets', text)
        self.assertIn('Soporte técnico', text)
        self.assertIn('Nuevo', text)
