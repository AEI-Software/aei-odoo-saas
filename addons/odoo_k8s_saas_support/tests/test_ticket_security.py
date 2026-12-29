# -*- coding: utf-8 -*-
"""HU-16: portal ticket isolation, CSRF-protected POST /ticket/close, and stage ACL fix."""

import secrets

from lxml import html

from odoo.exceptions import AccessError
from odoo.tests import HttpCase, TransactionCase, new_test_user, tagged


def _setup_helpdesk_fixtures(env):
    """Create open/closed stages, a team, two portal customers, and one ticket per customer."""
    team = env['helpdesk.ticket.team'].create({
        'name': 'HU16 Support Team',
        'show_in_portal': True,
    })
    stage_open = env['helpdesk.ticket.stage'].create({
        'name': 'HU16 Open',
        'sequence': 1,
        'close_from_portal': False,
        'team_ids': [(4, team.id)],
    })
    stage_closed = env['helpdesk.ticket.stage'].create({
        'name': 'HU16 Closed',
        'sequence': 99,
        'close_from_portal': True,
        'closed': True,
        'team_ids': [(4, team.id)],
    })
    pw_a = secrets.token_urlsafe(12)
    user_a = new_test_user(
        env, login='ticket_a_hu16', password=pw_a, name='Customer A', groups='base.group_portal',
    )
    user_b = new_test_user(
        env, login='ticket_b_hu16', name='Customer B', groups='base.group_portal',
    )
    ticket_a = env['helpdesk.ticket'].create({
        'name': 'Ticket A',
        'description': 'Owned by A',
        'partner_id': user_a.partner_id.id,
        'team_id': team.id,
        'stage_id': stage_open.id,
    })
    ticket_b = env['helpdesk.ticket'].create({
        'name': 'Ticket B',
        'description': 'Owned by B',
        'partner_id': user_b.partner_id.id,
        'team_id': team.id,
        'stage_id': stage_open.id,
    })
    return {
        'stage_open': stage_open,
        'stage_closed': stage_closed,
        'user_a': user_a,
        'pw_a': pw_a,
        'user_b': user_b,
        'ticket_a': ticket_a,
        'ticket_b': ticket_b,
    }


@tagged('post_install', '-at_install', 'saas_security')
class TestTicketSecurityOrm(TransactionCase):
    """Verify portal isolation on tickets/logs and read-only stage access for public users."""

    def setUp(self):
        """Provision helpdesk fixtures and a support time log for Customer B."""
        super().setUp()
        self.fx = _setup_helpdesk_fixtures(self.env)
        self.log_b = self.env['saas.support.log'].create({
            'name': 'Customer B log',
            'ticket_id': self.fx['ticket_b'].id,
            'hours': 1.5,
        })

    def test_customer_a_cannot_read_customer_b_ticket_or_support_log(self):
        """Portal user A cannot read Customer B's ticket or any support log."""
        user_a = self.fx['user_a']
        ticket_b = self.fx['ticket_b']
        self.assertFalse(self.env['helpdesk.ticket'].with_user(user_a).search([('id', '=', ticket_b.id)]))
        with self.assertRaises(AccessError):
            ticket_b.with_user(user_a).read(['name'])
        with self.assertRaises(AccessError):
            self.log_b.with_user(user_a).read(['name'])

    def test_public_user_cannot_write_helpdesk_stage(self):
        """base.group_public cannot modify helpdesk.ticket.stage records."""
        public_user = self.env.ref('base.public_user')
        with self.assertRaises(AccessError):
            self.fx['stage_open'].with_user(public_user).write({'name': 'Tampered'})


@tagged('post_install', '-at_install', 'saas_security')
class TestTicketCloseHttp(HttpCase):
    """Verify /ticket/close enforces CSRF-protected POST and strict ownership."""

    def setUp(self):
        """Provision tickets and authenticate as Customer A."""
        super().setUp()
        self.fx = _setup_helpdesk_fixtures(self.env)
        self.authenticate('ticket_a_hu16', self.fx['pw_a'])
        for cookie in self.opener.cookies:
            cookie.secure = False

    def _fetch_csrf_from_ticket_page(self, ticket_id):
        """Open Customer A's ticket page and return the close form's method and CSRF token."""
        response = self.url_open(f'/my/ticket/{ticket_id}')
        self.assertEqual(response.status_code, 200)
        tree = html.fromstring(response.content)
        forms = tree.xpath("//div[@name='ticket_close_buttons']//form[@action='/ticket/close']")
        self.assertTrue(forms, 'Close form not found on portal ticket page')
        method = (forms[0].get('method') or '').upper()
        tokens = forms[0].xpath(".//input[@name='csrf_token']/@value")
        self.assertTrue(tokens, 'CSRF token missing in close form')
        return method, tokens[0]

    def test_get_ticket_close_is_rejected(self):
        """GET /ticket/close must be rejected and leave Customer B's ticket open."""
        ticket_b = self.fx['ticket_b']
        stage_closed = self.fx['stage_closed']
        resp = self.url_open(f'/ticket/close?ticket_id={ticket_b.id}&stage_id={stage_closed.id}')
        self.assertEqual(resp.status_code, 405)
        self.assertEqual(ticket_b.stage_id, self.fx['stage_open'])

    def test_customer_a_cannot_close_customer_b_ticket(self):
        """POST /ticket/close on Customer B's ticket is rejected with 403 and leaves it open."""
        method, csrf_token = self._fetch_csrf_from_ticket_page(self.fx['ticket_a'].id)
        self.assertEqual(method, 'POST')
        ticket_b = self.fx['ticket_b']
        resp = self.url_open(
            '/ticket/close',
            data={
                'csrf_token': csrf_token,
                'ticket_id': str(ticket_b.id),
                'stage_id': str(self.fx['stage_closed'].id),
            },
        )
        self.assertEqual(resp.status_code, 403)
        ticket_b.invalidate_recordset(['stage_id'])
        self.assertEqual(ticket_b.stage_id, self.fx['stage_open'])

    def test_customer_a_can_close_own_ticket_with_post_and_csrf(self):
        """POST /ticket/close with valid CSRF closes Customer A's own ticket."""
        ticket_a = self.fx['ticket_a']
        method, csrf_token = self._fetch_csrf_from_ticket_page(ticket_a.id)
        self.assertEqual(method, 'POST')
        resp = self.url_open(
            '/ticket/close',
            data={
                'csrf_token': csrf_token,
                'ticket_id': str(ticket_a.id),
                'stage_id': str(self.fx['stage_closed'].id),
            },
        )
        self.assertEqual(resp.status_code, 200)
        ticket_a.invalidate_recordset(['stage_id'])
        self.assertEqual(ticket_a.stage_id, self.fx['stage_closed'])
